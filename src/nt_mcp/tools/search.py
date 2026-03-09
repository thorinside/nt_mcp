"""search_plugins tool implementation."""

from __future__ import annotations

from nt_mcp.indexing.embedder import embed_query
from nt_mcp.storage.models import SearchResult
from nt_mcp.storage.vectordb import VectorDB


def search_plugins(
    db: VectorDB,
    query: str,
    top_k: int = 5,
    category: str | None = None,
    language: str | None = None,
    api_functions: list[str] | None = None,
    dsp_techniques: list[str] | None = None,
) -> list[SearchResult]:
    """Semantic search over indexed plugin code."""
    embedding = embed_query(query)

    # Build ChromaDB where filter
    where = _build_where_filter(category, language, api_functions, dsp_techniques)

    return db.query(embedding, top_k=top_k, where=where)


def _build_where_filter(
    category: str | None,
    language: str | None,
    api_functions: list[str] | None,
    dsp_techniques: list[str] | None,
) -> dict | None:
    """Build ChromaDB metadata filter."""
    conditions = []

    if category:
        conditions.append({"category": category})
    if language:
        conditions.append({"language": language})

    # Use boolean metadata fields for filtering
    if api_functions:
        for func in api_functions:
            # API functions are stored as pipe-delimited; use boolean flags not available
            # Fall back to pipe-delimited string matching isn't supported in ChromaDB
            # For now, skip API function filtering (semantic search handles it)
            pass
    if dsp_techniques:
        for tech in dsp_techniques:
            conditions.append({f"has_dsp_{tech}": True})

    if not conditions:
        return None
    if len(conditions) == 1:
        return conditions[0]
    return {"$and": conditions}
