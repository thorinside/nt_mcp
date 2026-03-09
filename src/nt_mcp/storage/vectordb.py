"""ChromaDB wrapper for vector storage."""

from __future__ import annotations

import chromadb
from chromadb.config import Settings as ChromaSettings

from nt_mcp.config import settings
from nt_mcp.storage.models import CodeChunk, SearchResult


COLLECTION_NAME = "nt_plugins"


class VectorDB:
    def __init__(self, path: str | None = None):
        self._path = path or settings.chromadb_path
        self._client = chromadb.PersistentClient(
            path=self._path,
            settings=ChromaSettings(anonymized_telemetry=False),
        )
        self._collection = self._client.get_or_create_collection(
            name=COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
        )

    def upsert(self, chunks: list[CodeChunk], embeddings: list[list[float]]) -> int:
        """Upsert chunks with their embeddings. Returns count upserted."""
        if not chunks:
            return 0
        self._collection.upsert(
            ids=[c.chunk_id for c in chunks],
            embeddings=embeddings,
            documents=[c.content for c in chunks],
            metadatas=[_chunk_to_metadata(c) for c in chunks],
        )
        return len(chunks)

    def query(
        self,
        embedding: list[float],
        top_k: int = 5,
        where: dict | None = None,
    ) -> list[SearchResult]:
        """Semantic search. Returns ranked results."""
        if top_k < 1:
            return []
        kwargs: dict = {
            "query_embeddings": [embedding],
            "n_results": top_k,
            "include": ["documents", "metadatas", "distances"],
        }
        if where:
            kwargs["where"] = where
        results = self._collection.query(**kwargs)
        out: list[SearchResult] = []
        if not results["ids"] or not results["ids"][0]:
            return out
        for i, chunk_id in enumerate(results["ids"][0]):
            meta = results["metadatas"][0][i]
            content = results["documents"][0][i]
            distance = results["distances"][0][i]
            # ChromaDB cosine distance = 1 - similarity
            similarity = 1.0 - distance
            repo_url = meta.get("repo_url", "")
            file_path = meta.get("file_path", "")
            start_line = int(meta.get("start_line", 0))
            end_line = int(meta.get("end_line", 0))
            out.append(SearchResult(
                chunk_id=chunk_id,
                plugin_id=meta.get("plugin_id", ""),
                plugin_name=meta.get("plugin_name", ""),
                author=meta.get("author", ""),
                guid=meta.get("guid", ""),
                category=meta.get("category", ""),
                language=meta.get("language", ""),
                repo_url=repo_url,
                file_path=file_path,
                chunk_type=meta.get("chunk_type", ""),
                content=content,
                start_line=start_line,
                end_line=end_line,
                api_functions=_split(meta.get("api_functions", "")),
                dsp_techniques=_split(meta.get("dsp_techniques", "")),
                pattern_tags=_split(meta.get("pattern_tags", "")),
                similarity_score=round(similarity, 4),
                github_link=SearchResult.make_github_link(repo_url, file_path, start_line, end_line),
            ))
        return out

    def get_by_id(self, chunk_id: str) -> SearchResult | None:
        """Retrieve a single chunk by ID."""
        results = self._collection.get(
            ids=[chunk_id],
            include=["documents", "metadatas"],
        )
        if not results["ids"]:
            return None
        meta = results["metadatas"][0]
        content = results["documents"][0]
        repo_url = meta.get("repo_url", "")
        file_path = meta.get("file_path", "")
        start_line = int(meta.get("start_line", 0))
        end_line = int(meta.get("end_line", 0))
        return SearchResult(
            chunk_id=chunk_id,
            plugin_id=meta.get("plugin_id", ""),
            plugin_name=meta.get("plugin_name", ""),
            author=meta.get("author", ""),
            guid=meta.get("guid", ""),
            category=meta.get("category", ""),
            language=meta.get("language", ""),
            repo_url=repo_url,
            file_path=file_path,
            chunk_type=meta.get("chunk_type", ""),
            content=content,
            start_line=start_line,
            end_line=end_line,
            api_functions=_split(meta.get("api_functions", "")),
            dsp_techniques=_split(meta.get("dsp_techniques", "")),
            pattern_tags=_split(meta.get("pattern_tags", "")),
            similarity_score=1.0,
            github_link=SearchResult.make_github_link(repo_url, file_path, start_line, end_line),
        )

    def get_full_file(self, plugin_id: str, file_path: str) -> SearchResult | None:
        """Find the full_file chunk for a given plugin + file."""
        results = self._collection.get(
            where={"$and": [
                {"plugin_id": plugin_id},
                {"file_path": file_path},
                {"chunk_type": "full_file"},
            ]},
            include=["documents", "metadatas"],
        )
        if not results["ids"]:
            return None
        chunk_id = results["ids"][0]
        meta = results["metadatas"][0]
        content = results["documents"][0]
        repo_url = meta.get("repo_url", "")
        start_line = int(meta.get("start_line", 0))
        end_line = int(meta.get("end_line", 0))
        return SearchResult(
            chunk_id=chunk_id,
            plugin_id=meta.get("plugin_id", ""),
            plugin_name=meta.get("plugin_name", ""),
            author=meta.get("author", ""),
            guid=meta.get("guid", ""),
            category=meta.get("category", ""),
            language=meta.get("language", ""),
            repo_url=repo_url,
            file_path=file_path,
            chunk_type="full_file",
            content=content,
            start_line=start_line,
            end_line=end_line,
            api_functions=_split(meta.get("api_functions", "")),
            dsp_techniques=_split(meta.get("dsp_techniques", "")),
            pattern_tags=_split(meta.get("pattern_tags", "")),
            similarity_score=1.0,
            github_link=SearchResult.make_github_link(repo_url, file_path, start_line, end_line),
        )

    def delete_by_plugin(self, plugin_id: str) -> None:
        """Delete all chunks for a plugin."""
        self._collection.delete(where={"plugin_id": plugin_id})

    def stats(self) -> dict:
        """Return collection statistics."""
        count = self._collection.count()
        # Sample metadata to get plugin/type breakdowns
        if count == 0:
            return {"total_chunks": 0, "plugins": {}, "chunk_types": {}}
        sample_size = min(count, 10000)
        results = self._collection.get(
            limit=sample_size,
            include=["metadatas"],
        )
        plugins: dict[str, int] = {}
        chunk_types: dict[str, int] = {}
        languages: dict[str, int] = {}
        for meta in results["metadatas"]:
            pid = meta.get("plugin_id", "unknown")
            plugins[pid] = plugins.get(pid, 0) + 1
            ct = meta.get("chunk_type", "unknown")
            chunk_types[ct] = chunk_types.get(ct, 0) + 1
            lang = meta.get("language", "unknown")
            languages[lang] = languages.get(lang, 0) + 1
        return {
            "total_chunks": count,
            "num_plugins": len(plugins),
            "plugins": plugins,
            "chunk_types": chunk_types,
            "languages": languages,
        }


def _chunk_to_metadata(chunk: CodeChunk) -> dict:
    """Convert chunk to flat metadata dict for ChromaDB.

    ChromaDB metadata values must be str, int, float, or bool.
    Never None, never lists, never nested dicts.
    """
    meta = {
        "plugin_id": chunk.plugin_id or "",
        "plugin_name": chunk.plugin_name or "",
        "author": chunk.author or "",
        "guid": chunk.guid or "",
        "category": chunk.category or "",
        "language": chunk.language or "",
        "repo_url": chunk.repo_url or "",
        "file_path": chunk.file_path or "",
        "chunk_type": chunk.chunk_type or "",
        "start_line": chunk.start_line,
        "end_line": chunk.end_line,
        "api_functions": "|".join(chunk.api_functions) if chunk.api_functions else "",
        "dsp_techniques": "|".join(chunk.dsp_techniques) if chunk.dsp_techniques else "",
        "pattern_tags": "|".join(chunk.pattern_tags) if chunk.pattern_tags else "",
    }
    # Store each pattern tag as a boolean field for filtering
    for tag in (chunk.pattern_tags or []):
        if tag:
            meta[f"has_{tag}"] = True
    # Store each DSP technique as boolean for filtering
    for tech in (chunk.dsp_techniques or []):
        if tech:
            meta[f"has_dsp_{tech}"] = True
    return meta


def _split(val: str | None) -> list[str]:
    """Split pipe-delimited string back to list."""
    if not val or not isinstance(val, str):
        return []
    return [v for v in val.split("|") if v]
