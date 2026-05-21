"""ChromaDB wrapper for vector storage."""

from __future__ import annotations

import gzip
import json
import logging
from pathlib import Path

import chromadb
from chromadb.config import Settings as ChromaSettings

from nt_mcp.config import settings
from nt_mcp.storage.models import CodeChunk, SearchResult

logger = logging.getLogger(__name__)


COLLECTION_NAME = "nt_plugins"


class VectorDB:
    def __init__(self, path: str | None = None):
        self._path = path or settings.chromadb_path
        self._client = chromadb.PersistentClient(
            path=self._path,
            settings=ChromaSettings(anonymized_telemetry=False),
        )
        self.__collection = self._client.get_or_create_collection(
            name=COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
        )

    @property
    def _collection(self):
        """Access the ChromaDB collection, auto-refreshing if stale.

        After a rebuild (which deletes + recreates the collection), the old
        reference holds a stale UUID. Detect this and re-fetch transparently.
        """
        try:
            self.__collection.count()
        except Exception:
            self.__collection = self._client.get_or_create_collection(
                name=COLLECTION_NAME,
                metadata={"hnsw:space": "cosine"},
            )
        return self.__collection

    @_collection.setter
    def _collection(self, value):
        self.__collection = value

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
                callbacks_implemented=_split(meta.get("callbacks_implemented", "")),
                api_calls=_split(meta.get("api_calls", "")),
                content_hash=meta.get("content_hash", ""),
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
            callbacks_implemented=_split(meta.get("callbacks_implemented", "")),
            api_calls=_split(meta.get("api_calls", "")),
            content_hash=meta.get("content_hash", ""),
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
            callbacks_implemented=_split(meta.get("callbacks_implemented", "")),
            api_calls=_split(meta.get("api_calls", "")),
            content_hash=meta.get("content_hash", ""),
            dsp_techniques=_split(meta.get("dsp_techniques", "")),
            pattern_tags=_split(meta.get("pattern_tags", "")),
            similarity_score=1.0,
            github_link=SearchResult.make_github_link(repo_url, file_path, start_line, end_line),
        )

    def collection_dimension(self) -> int | None:
        """Return the embedding dimension recorded for the collection,
        or None if no dimension has been locked in yet.

        Chroma locks the embedding dim into the collection model on the first
        add, and that lock persists across row deletions (the HNSW index still
        expects that dimension). Read the recorded dim from the collection
        model rather than sampling a stored row, so we still detect the lock
        when the collection has been emptied. Falls back to sampling a row
        only if the model does not expose a dimension (older bundles, or
        unexpected backend behavior).
        """
        # Re-fetch the collection to pick up the locked dim — the cached
        # reference is populated at construction time and does not update
        # in place after the first add.
        try:
            model = self._client.get_collection(name=COLLECTION_NAME).get_model()
            dim = getattr(model, "dimension", None)
            if dim is not None:
                return int(dim)
        except Exception:
            pass
        res = self._collection.get(limit=1, include=["embeddings"])
        embeddings = res.get("embeddings")
        if embeddings is None or len(embeddings) == 0:
            return None
        first = embeddings[0]
        if hasattr(first, "shape") and getattr(first, "shape", ()):
            return int(first.shape[0])
        return len(first)

    def clear(self) -> None:
        """Delete all chunks from the collection."""
        self._client.delete_collection(COLLECTION_NAME)
        self._collection = self._client.get_or_create_collection(
            name=COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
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


    def export_index(self, output_path: Path, batch_size: int = 5000) -> int:
        """Export entire index (ids, embeddings, metadatas, documents) to a gzipped JSON file.

        Returns the number of chunks exported.
        """
        count = self._collection.count()
        if count == 0:
            raise ValueError("Index is empty, nothing to export")

        all_ids: list[str] = []
        all_embeddings: list[list[float]] = []
        all_metadatas: list[dict] = []
        all_documents: list[str] = []

        # Fetch in batches (ChromaDB get() can handle large limits but be safe)
        offset = 0
        while offset < count:
            results = self._collection.get(
                limit=batch_size,
                offset=offset,
                include=["embeddings", "metadatas", "documents"],
            )
            batch_ids = results["ids"]
            if not batch_ids:
                break
            all_ids.extend(batch_ids)
            for emb in results["embeddings"]:
                # numpy array → list
                all_embeddings.append(emb.tolist() if hasattr(emb, 'tolist') else list(emb))
            all_metadatas.extend(results["metadatas"])
            all_documents.extend(results["documents"])
            offset += len(batch_ids)
            logger.info("Exported %d / %d chunks", len(all_ids), count)

        bundle = {
            "version": 1,
            "count": len(all_ids),
            "ids": all_ids,
            "embeddings": all_embeddings,
            "metadatas": all_metadatas,
            "documents": all_documents,
        }

        output_path.parent.mkdir(parents=True, exist_ok=True)
        with gzip.open(output_path, "wt", encoding="utf-8") as f:
            json.dump(bundle, f)

        logger.info("Exported %d chunks to %s", len(all_ids), output_path)
        return len(all_ids)

    def import_index(self, input_path: Path, batch_size: int = 500) -> int:
        """Import index from a gzipped JSON bundle. Clears existing data first.

        Returns the number of chunks imported.
        """
        with gzip.open(input_path, "rt", encoding="utf-8") as f:
            bundle = json.load(f)

        version = bundle.get("version", 0)
        if version != 1:
            raise ValueError(f"Unsupported bundle version: {version}")

        ids = bundle["ids"]
        embeddings = bundle["embeddings"]
        metadatas = bundle["metadatas"]
        documents = bundle["documents"]
        total = len(ids)

        if total == 0:
            raise ValueError("Bundle is empty, nothing to import")

        if not (len(embeddings) == len(metadatas) == len(documents) == total):
            raise ValueError(
                f"Bundle arrays have mismatched length: "
                f"ids={total}, embeddings={len(embeddings)}, "
                f"metadatas={len(metadatas)}, documents={len(documents)}"
            )

        # Validate every embedding length matches the configured dim before
        # clearing — a mixed-dim bundle that passes a first-element-only
        # preflight would otherwise wipe the collection and then crash
        # mid-upsert.
        expected_dim = settings.embedding_dimensions
        for i, emb in enumerate(embeddings):
            emb_dim = len(emb)
            if emb_dim != expected_dim:
                raise ValueError(
                    f"Bundle embedding at index {i} has dimension {emb_dim}, "
                    f"expected {expected_dim} (EMBEDDING_DIMENSIONS). "
                    "Rebuild the bundle with the current embedder, or set "
                    "EMBEDDING_DIMENSIONS to match the bundle."
                )

        # Clear and re-import
        self.clear()

        for i in range(0, total, batch_size):
            end = min(i + batch_size, total)
            self._collection.upsert(
                ids=ids[i:end],
                embeddings=embeddings[i:end],
                documents=documents[i:end],
                metadatas=metadatas[i:end],
            )
            logger.info("Imported %d / %d chunks", end, total)

        logger.info("Imported %d chunks from %s", total, input_path)
        return total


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
        "callbacks_implemented": "|".join(chunk.callbacks_implemented) if chunk.callbacks_implemented else "",
        "api_calls": "|".join(chunk.api_calls) if chunk.api_calls else "",
        "content_hash": chunk.content_hash or "",
        "dsp_techniques": "|".join(chunk.dsp_techniques) if chunk.dsp_techniques else "",
        "pattern_tags": "|".join(chunk.pattern_tags) if chunk.pattern_tags else "",
    }
    # Boolean fields for callback filtering
    for cb in (chunk.callbacks_implemented or []):
        if cb:
            meta[f"has_cb_{cb}"] = True
    # Boolean fields for API call filtering
    for fn in (chunk.api_calls or []):
        if fn:
            meta[f"has_api_{fn}"] = True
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
