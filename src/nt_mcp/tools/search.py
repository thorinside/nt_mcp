"""search_plugins tool implementation."""

from __future__ import annotations

from nt_mcp.indexing.embedder import embed_query
from nt_mcp.storage.models import SearchResult
from nt_mcp.storage.vectordb import VectorDB

# Chunk-type boost multipliers (applied to raw similarity)
_CHUNK_TYPE_BOOST = {
    "lifecycle": 1.15,
    "parameter_def": 1.10,
    "factory": 1.10,
    "algorithm": 1.05,
    "init": 1.10,
    "gate_handler": 1.05,
    "draw": 1.05,
    "dsp_helper": 1.0,
    "helper": 1.0,
}

_OFFICIAL_BOOST = 1.15


def search_plugins(
    db: VectorDB,
    query: str,
    top_k: int = 5,
    category: str | None = None,
    language: str | None = None,
    api_functions: list[str] | None = None,
    dsp_techniques: list[str] | None = None,
    include_full_file: bool = False,
) -> list[SearchResult]:
    """Semantic search over indexed plugin code."""
    embedding = embed_query(query)

    # Build ChromaDB where filter
    where = _build_where_filter(category, language, api_functions, dsp_techniques, include_full_file)

    # Over-fetch 4x for dedup + boost headroom
    raw_results = db.query(embedding, top_k=top_k * 4, where=where)

    # Dedup by content_hash (keep highest raw similarity)
    deduped = _dedup_results(raw_results)

    # Apply boosts
    boosted = _apply_boosts(deduped)

    # Sort by boosted score descending, truncate to top_k
    boosted.sort(key=lambda r: r.similarity_score, reverse=True)
    return boosted[:top_k]


def _build_where_filter(
    category: str | None,
    language: str | None,
    api_functions: list[str] | None,
    dsp_techniques: list[str] | None,
    include_full_file: bool,
) -> dict | None:
    """Build ChromaDB metadata filter."""
    conditions = []

    if category:
        conditions.append({"category": category})
    if language:
        conditions.append({"language": language})

    # Exclude full_file and readme by default
    if not include_full_file:
        conditions.append({"$and": [
            {"chunk_type": {"$ne": "full_file"}},
            {"chunk_type": {"$ne": "readme"}},
        ]})

    # Filter by API functions/callbacks using boolean metadata fields
    if api_functions:
        or_conditions = []
        for func in api_functions:
            or_conditions.append({f"has_cb_{func}": True})
            or_conditions.append({f"has_api_{func}": True})
        if or_conditions:
            conditions.append({"$or": or_conditions})

    if dsp_techniques:
        for tech in dsp_techniques:
            conditions.append({f"has_dsp_{tech}": True})

    if not conditions:
        return None
    if len(conditions) == 1:
        return conditions[0]
    return {"$and": conditions}


def _dedup_results(results: list[SearchResult]) -> list[SearchResult]:
    """Remove duplicate results by content_hash, keeping highest similarity."""
    seen: dict[str, SearchResult] = {}
    for r in results:
        key = r.content_hash if r.content_hash else r.chunk_id
        if key not in seen or r.similarity_score > seen[key].similarity_score:
            seen[key] = r
    return list(seen.values())


def _apply_boosts(results: list[SearchResult]) -> list[SearchResult]:
    """Apply chunk-type and official-example boosts, clamped to [0, 1]."""
    for r in results:
        boost = _CHUNK_TYPE_BOOST.get(r.chunk_type, 1.0)
        if r.plugin_id == "__official_examples__":
            boost *= _OFFICIAL_BOOST
        r.similarity_score = min(1.0, r.similarity_score * boost)
    return results
