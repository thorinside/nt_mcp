"""SQLite FTS5 storage and full-text search for indexed plugin code."""

from __future__ import annotations

import gzip
import json
import logging
import math
import re
import sqlite3
from pathlib import Path

from nt_mcp.config import settings
from nt_mcp.storage.models import CodeChunk, SearchResult

logger = logging.getLogger(__name__)

_SCHEMA_VERSION = 1
_CAMEL_BOUNDARY_1 = re.compile(r"([a-z0-9])([A-Z])")
_CAMEL_BOUNDARY_2 = re.compile(r"([A-Z]+)([A-Z][a-z])")
_IDENTIFIER_RE = re.compile(r"\b[A-Za-z_][A-Za-z0-9_]*\b")


class SearchDB:
    """Persistent code index backed by Python's built-in SQLite FTS5."""

    def __init__(self, path: str | None = None):
        self._path = Path(path or settings.search_db_path)
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self._path, timeout=30)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("PRAGMA busy_timeout = 30000")
        return conn

    def _initialize(self) -> None:
        try:
            with self._connect() as conn:
                conn.execute("PRAGMA journal_mode = WAL")
                conn.executescript(
                    """
                    CREATE TABLE IF NOT EXISTS index_meta (
                        key TEXT PRIMARY KEY,
                        value TEXT NOT NULL
                    );

                    CREATE TABLE IF NOT EXISTS chunks (
                        id INTEGER PRIMARY KEY,
                        chunk_id TEXT NOT NULL UNIQUE,
                        plugin_id TEXT NOT NULL,
                        plugin_name TEXT NOT NULL,
                        author TEXT NOT NULL,
                        guid TEXT NOT NULL,
                        category TEXT NOT NULL,
                        language TEXT NOT NULL,
                        repo_url TEXT NOT NULL,
                        file_path TEXT NOT NULL,
                        chunk_type TEXT NOT NULL,
                        content TEXT NOT NULL,
                        start_line INTEGER NOT NULL,
                        end_line INTEGER NOT NULL,
                        callbacks_implemented TEXT NOT NULL,
                        api_calls TEXT NOT NULL,
                        content_hash TEXT NOT NULL,
                        dsp_techniques TEXT NOT NULL,
                        pattern_tags TEXT NOT NULL
                    );

                    CREATE INDEX IF NOT EXISTS chunks_plugin_id_idx
                        ON chunks(plugin_id);
                    CREATE INDEX IF NOT EXISTS chunks_file_idx
                        ON chunks(plugin_id, file_path, chunk_type);
                    CREATE INDEX IF NOT EXISTS chunks_filter_idx
                        ON chunks(category, language, chunk_type);

                    CREATE TABLE IF NOT EXISTS chunk_terms (
                        chunk_rowid INTEGER NOT NULL REFERENCES chunks(id) ON DELETE CASCADE,
                        kind TEXT NOT NULL,
                        value TEXT NOT NULL,
                        PRIMARY KEY (chunk_rowid, kind, value)
                    );
                    CREATE INDEX IF NOT EXISTS chunk_terms_lookup_idx
                        ON chunk_terms(kind, value, chunk_rowid);

                    CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(
                        plugin_name,
                        metadata,
                        identifiers,
                        content,
                        tokenize='unicode61 remove_diacritics 2'
                    );
                    """
                )
                conn.execute(
                    "INSERT OR REPLACE INTO index_meta(key, value) VALUES ('schema_version', ?)",
                    (str(_SCHEMA_VERSION),),
                )
        except sqlite3.OperationalError as exc:
            if "fts5" in str(exc).lower():
                raise RuntimeError(
                    "This Python SQLite build does not include FTS5"
                ) from exc
            raise

    def upsert(self, chunks: list[CodeChunk]) -> int:
        """Insert or replace chunks and their searchable metadata."""
        if not chunks:
            return 0
        with self._connect() as conn:
            self._upsert_on_connection(conn, chunks)
        return len(chunks)

    def _upsert_on_connection(
        self,
        conn: sqlite3.Connection,
        chunks: list[CodeChunk],
    ) -> None:
        for chunk in chunks:
            existing = conn.execute(
                "SELECT id FROM chunks WHERE chunk_id = ?",
                (chunk.chunk_id,),
            ).fetchone()
            if existing is not None:
                rowid = int(existing["id"])
                conn.execute("DELETE FROM chunks_fts WHERE rowid = ?", (rowid,))
                conn.execute("DELETE FROM chunk_terms WHERE chunk_rowid = ?", (rowid,))
                conn.execute(
                    """
                    UPDATE chunks SET
                        plugin_id=?, plugin_name=?, author=?, guid=?, category=?,
                        language=?, repo_url=?, file_path=?, chunk_type=?, content=?,
                        start_line=?, end_line=?, callbacks_implemented=?, api_calls=?,
                        content_hash=?, dsp_techniques=?, pattern_tags=?
                    WHERE id=?
                    """,
                    (*_chunk_values(chunk), rowid),
                )
            else:
                cursor = conn.execute(
                    """
                    INSERT INTO chunks(
                        chunk_id, plugin_id, plugin_name, author, guid, category,
                        language, repo_url, file_path, chunk_type, content,
                        start_line, end_line, callbacks_implemented, api_calls,
                        content_hash, dsp_techniques, pattern_tags
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (chunk.chunk_id, *_chunk_values(chunk)),
                )
                rowid = int(cursor.lastrowid)

            metadata = " ".join(
                [
                    chunk.category,
                    chunk.language,
                    chunk.chunk_type,
                    *chunk.callbacks_implemented,
                    *chunk.api_calls,
                    *chunk.dsp_techniques,
                    *chunk.pattern_tags,
                ]
            )
            identifiers = " ".join(
                dict.fromkeys(
                    [
                        chunk.file_path,
                        *_IDENTIFIER_RE.findall(chunk.content),
                        *chunk.callbacks_implemented,
                        *chunk.api_calls,
                    ]
                )
            )
            conn.execute(
                "INSERT INTO chunks_fts(rowid, plugin_name, metadata, identifiers, content) "
                "VALUES (?, ?, ?, ?, ?)",
                (
                    rowid,
                    normalize_search_text(chunk.plugin_name),
                    normalize_search_text(metadata),
                    normalize_search_text(identifiers),
                    chunk.content,
                ),
            )
            self._insert_terms(conn, rowid, "callback", chunk.callbacks_implemented)
            self._insert_terms(conn, rowid, "api", chunk.api_calls)
            self._insert_terms(conn, rowid, "dsp", chunk.dsp_techniques)
            self._insert_terms(conn, rowid, "pattern", chunk.pattern_tags)

    @staticmethod
    def _insert_terms(
        conn: sqlite3.Connection,
        rowid: int,
        kind: str,
        values: list[str],
    ) -> None:
        conn.executemany(
            "INSERT OR IGNORE INTO chunk_terms(chunk_rowid, kind, value) VALUES (?, ?, ?)",
            [(rowid, kind, value) for value in values if value],
        )

    def search(
        self,
        match_query: str,
        top_k: int = 5,
        category: str | None = None,
        language: str | None = None,
        api_functions: list[str] | None = None,
        dsp_techniques: list[str] | None = None,
        include_full_file: bool = False,
    ) -> list[SearchResult]:
        """Run a weighted BM25 query with exact metadata filters."""
        if top_k < 1 or not match_query:
            return []

        clauses = ["chunks_fts MATCH ?"]
        params: list[object] = [match_query]
        if category:
            clauses.append("c.category = ?")
            params.append(category)
        if language:
            clauses.append("c.language = ?")
            params.append(language)
        if not include_full_file:
            clauses.append("c.chunk_type NOT IN ('full_file', 'readme')")
        if api_functions:
            placeholders = ",".join("?" for _ in api_functions)
            clauses.append(
                "EXISTS (SELECT 1 FROM chunk_terms t "
                "WHERE t.chunk_rowid=c.id AND t.kind IN ('callback','api') "
                f"AND t.value IN ({placeholders}))"
            )
            params.extend(api_functions)
        for technique in dsp_techniques or []:
            clauses.append(
                "EXISTS (SELECT 1 FROM chunk_terms t "
                "WHERE t.chunk_rowid=c.id AND t.kind='dsp' AND t.value=?)"
            )
            params.append(technique)

        params.append(top_k)
        sql = f"""
            SELECT c.*, bm25(chunks_fts, 8.0, 6.0, 3.0, 1.0) AS rank
            FROM chunks_fts
            JOIN chunks c ON c.id = chunks_fts.rowid
            WHERE {" AND ".join(clauses)}
            ORDER BY rank
            LIMIT ?
        """
        with self._connect() as conn:
            rows = conn.execute(sql, params).fetchall()
        return [_row_to_result(row, _bm25_score(float(row["rank"]))) for row in rows]

    def get_by_id(self, chunk_id: str) -> SearchResult | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM chunks WHERE chunk_id = ?", (chunk_id,)
            ).fetchone()
        return _row_to_result(row, 1.0) if row is not None else None

    def get_full_file(self, plugin_id: str, file_path: str) -> SearchResult | None:
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT * FROM chunks
                WHERE plugin_id = ? AND file_path = ? AND chunk_type = 'full_file'
                LIMIT 1
                """,
                (plugin_id, file_path),
            ).fetchone()
        return _row_to_result(row, 1.0) if row is not None else None

    def get_pattern_examples(self, pattern_type: str, limit: int) -> list[SearchResult]:
        kind, value = _pattern_term(pattern_type)
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT c.* FROM chunks c
                JOIN chunk_terms t ON t.chunk_rowid = c.id
                WHERE t.kind = ? AND t.value = ?
                ORDER BY c.plugin_name, c.file_path, c.start_line
                LIMIT ?
                """,
                (kind, value, limit),
            ).fetchall()
        return [_row_to_result(row, 1.0) for row in rows]

    def pattern_counts(self, pattern_types: list[str]) -> dict[str, int]:
        summary = {pattern_type: 0 for pattern_type in pattern_types}
        with self._connect() as conn:
            for pattern_type in pattern_types:
                kind, value = _pattern_term(pattern_type)
                row = conn.execute(
                    "SELECT COUNT(*) AS count FROM chunk_terms WHERE kind = ? AND value = ?",
                    (kind, value),
                ).fetchone()
                summary[pattern_type] = int(row["count"])
        return summary

    def clear(self) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM chunks_fts")
            conn.execute("DELETE FROM chunks")

    def delete_by_plugin(self, plugin_id: str) -> None:
        with self._connect() as conn:
            rowids = [
                int(row["id"])
                for row in conn.execute(
                    "SELECT id FROM chunks WHERE plugin_id = ?",
                    (plugin_id,),
                )
            ]
            conn.executemany(
                "DELETE FROM chunks_fts WHERE rowid = ?", [(rowid,) for rowid in rowids]
            )
            conn.execute("DELETE FROM chunks WHERE plugin_id = ?", (plugin_id,))

    def stats(self) -> dict:
        with self._connect() as conn:
            count = int(conn.execute("SELECT COUNT(*) FROM chunks").fetchone()[0])
            plugins = {
                row["plugin_id"]: int(row["count"])
                for row in conn.execute(
                    "SELECT plugin_id, COUNT(*) AS count FROM chunks GROUP BY plugin_id"
                )
            }
            chunk_types = {
                row["chunk_type"]: int(row["count"])
                for row in conn.execute(
                    "SELECT chunk_type, COUNT(*) AS count FROM chunks GROUP BY chunk_type"
                )
            }
            languages = {
                row["language"]: int(row["count"])
                for row in conn.execute(
                    "SELECT language, COUNT(*) AS count FROM chunks GROUP BY language"
                )
            }
        return {
            "total_chunks": count,
            "num_plugins": len(plugins),
            "plugins": plugins,
            "chunk_types": chunk_types,
            "languages": languages,
        }

    def export_index(self, output_path: Path) -> int:
        """Export text and metadata only; no vectors or API-derived data."""
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM chunks ORDER BY id").fetchall()
        if not rows:
            raise ValueError("Index is empty, nothing to export")

        bundle = {
            "version": 2,
            "count": len(rows),
            "ids": [row["chunk_id"] for row in rows],
            "metadatas": [_row_to_metadata(row) for row in rows],
            "documents": [row["content"] for row in rows],
        }
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with gzip.open(output_path, "wt", encoding="utf-8") as file:
            json.dump(bundle, file, separators=(",", ":"))
        logger.info("Exported %d chunks to %s", len(rows), output_path)
        return len(rows)

    def import_index(self, input_path: Path) -> int:
        """Import v2 text bundles or migrate legacy v1 embedding bundles."""
        with gzip.open(input_path, "rt", encoding="utf-8") as file:
            bundle = json.load(file)

        version = bundle.get("version", 0)
        if version not in (1, 2):
            raise ValueError(f"Unsupported bundle version: {version}")
        ids = bundle.get("ids", [])
        metadatas = bundle.get("metadatas", [])
        documents = bundle.get("documents", [])
        total = len(ids)
        if total == 0:
            raise ValueError("Bundle is empty, nothing to import")
        if not (len(metadatas) == len(documents) == total):
            raise ValueError(
                "Bundle arrays have mismatched length: "
                f"ids={total}, metadatas={len(metadatas)}, documents={len(documents)}"
            )

        chunks = [
            _metadata_to_chunk(chunk_id, metadata, document)
            for chunk_id, metadata, document in zip(
                ids, metadatas, documents, strict=True
            )
        ]
        with self._connect() as conn:
            conn.execute("DELETE FROM chunks_fts")
            conn.execute("DELETE FROM chunks")
            self._upsert_on_connection(conn, chunks)
        logger.info("Imported %d chunks from bundle version %d", total, version)
        return total


def normalize_search_text(text: str) -> str:
    """Split code identifiers into searchable words while preserving source text."""
    text = _CAMEL_BOUNDARY_2.sub(r"\1 \2", text or "")
    text = _CAMEL_BOUNDARY_1.sub(r"\1 \2", text)
    return text.replace("_", " ").replace("|", " ").lower()


def _chunk_values(chunk: CodeChunk) -> tuple[object, ...]:
    return (
        chunk.plugin_id or "",
        chunk.plugin_name or "",
        chunk.author or "",
        chunk.guid or "",
        chunk.category or "",
        chunk.language or "",
        chunk.repo_url or "",
        chunk.file_path or "",
        chunk.chunk_type or "",
        chunk.content,
        chunk.start_line,
        chunk.end_line,
        _join(chunk.callbacks_implemented),
        _join(chunk.api_calls),
        chunk.content_hash or "",
        _join(chunk.dsp_techniques),
        _join(chunk.pattern_tags),
    )


def _row_to_result(row: sqlite3.Row, score: float) -> SearchResult:
    repo_url = row["repo_url"]
    file_path = row["file_path"]
    start_line = int(row["start_line"])
    end_line = int(row["end_line"])
    return SearchResult(
        chunk_id=row["chunk_id"],
        plugin_id=row["plugin_id"],
        plugin_name=row["plugin_name"],
        author=row["author"],
        guid=row["guid"],
        category=row["category"],
        language=row["language"],
        repo_url=repo_url,
        file_path=file_path,
        chunk_type=row["chunk_type"],
        content=row["content"],
        start_line=start_line,
        end_line=end_line,
        callbacks_implemented=_split(row["callbacks_implemented"]),
        api_calls=_split(row["api_calls"]),
        content_hash=row["content_hash"],
        dsp_techniques=_split(row["dsp_techniques"]),
        pattern_tags=_split(row["pattern_tags"]),
        similarity_score=round(score, 4),
        github_link=SearchResult.make_github_link(
            repo_url, file_path, start_line, end_line
        ),
    )


def _row_to_metadata(row: sqlite3.Row) -> dict:
    return {
        "plugin_id": row["plugin_id"],
        "plugin_name": row["plugin_name"],
        "author": row["author"],
        "guid": row["guid"],
        "category": row["category"],
        "language": row["language"],
        "repo_url": row["repo_url"],
        "file_path": row["file_path"],
        "chunk_type": row["chunk_type"],
        "start_line": int(row["start_line"]),
        "end_line": int(row["end_line"]),
        "callbacks_implemented": row["callbacks_implemented"],
        "api_calls": row["api_calls"],
        "content_hash": row["content_hash"],
        "dsp_techniques": row["dsp_techniques"],
        "pattern_tags": row["pattern_tags"],
    }


def _metadata_to_chunk(chunk_id: str, metadata: dict, document: str) -> CodeChunk:
    return CodeChunk(
        chunk_id=chunk_id,
        plugin_id=str(metadata.get("plugin_id", "")),
        plugin_name=str(metadata.get("plugin_name", "")),
        author=str(metadata.get("author", "")),
        guid=str(metadata.get("guid", "")),
        category=str(metadata.get("category", "")),
        language=str(metadata.get("language", "")),
        repo_url=str(metadata.get("repo_url", "")),
        file_path=str(metadata.get("file_path", "")),
        chunk_type=str(metadata.get("chunk_type", "")),
        content=document,
        start_line=int(metadata.get("start_line", 0)),
        end_line=int(metadata.get("end_line", 0)),
        callbacks_implemented=_split(metadata.get("callbacks_implemented", "")),
        api_calls=_split(metadata.get("api_calls", "")),
        content_hash=str(metadata.get("content_hash", "")),
        dsp_techniques=_split(metadata.get("dsp_techniques", "")),
        pattern_tags=_split(metadata.get("pattern_tags", "")),
    )


def _pattern_term(pattern_type: str) -> tuple[str, str]:
    if pattern_type.startswith("cb_"):
        return "callback", pattern_type.removeprefix("cb_")
    return "pattern", pattern_type


def _bm25_score(rank: float) -> float:
    relevance = max(0.0, -rank)
    return relevance / (relevance + 20.0) if math.isfinite(relevance) else 0.0


def _join(values: list[str]) -> str:
    return "|".join(value for value in values if value)


def _split(value: str | None) -> list[str]:
    if not value or not isinstance(value, str):
        return []
    return [part for part in value.split("|") if part]
