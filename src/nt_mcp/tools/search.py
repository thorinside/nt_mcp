"""Ranked full-text search implementation."""

from __future__ import annotations

import re

from nt_mcp.storage.models import SearchResult
from nt_mcp.storage.searchdb import SearchDB, normalize_search_text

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
    db: SearchDB,
    query: str,
    top_k: int = 5,
    category: str | None = None,
    language: str | None = None,
    api_functions: list[str] | None = None,
    dsp_techniques: list[str] | None = None,
    include_full_file: bool = False,
) -> list[SearchResult]:
    """Full-text search over indexed plugin code and extracted metadata."""
    all_terms_query, any_terms_query = _build_match_queries(query)
    query_limit = top_k * 4
    raw_results = db.search(
        all_terms_query,
        top_k=query_limit,
        category=category,
        language=language,
        api_functions=api_functions,
        dsp_techniques=dsp_techniques,
        include_full_file=include_full_file,
    )
    # Reward results matching every concept in the request.
    for result in raw_results:
        result.similarity_score = min(1.0, result.similarity_score * 1.1 + 0.05)

    # Fill sparse all-term result sets with partial matches. Exact/all-term
    # results retain their score advantage when the two sets are merged.
    if len(raw_results) < query_limit and any_terms_query != all_terms_query:
        raw_results.extend(
            db.search(
                any_terms_query,
                top_k=query_limit,
                category=category,
                language=language,
                api_functions=api_functions,
                dsp_techniques=dsp_techniques,
                include_full_file=include_full_file,
            )
        )

    # Dedup by content_hash (keep highest raw similarity)
    deduped = _dedup_results(raw_results)

    # Apply boosts
    boosted = _apply_boosts(deduped)

    # Sort by boosted score descending, truncate to top_k
    boosted.sort(key=lambda r: r.similarity_score, reverse=True)
    return boosted[:top_k]


_QUERY_WORD_RE = re.compile(r"[a-z0-9]+")
_STOP_WORDS = {
    "a",
    "an",
    "and",
    "code",
    "example",
    "examples",
    "find",
    "for",
    "how",
    "implementation",
    "implement",
    "in",
    "of",
    "plugin",
    "show",
    "the",
    "to",
    "using",
    "with",
}
_ALIASES: dict[str, tuple[str, ...]] = {
    "serialize": ("serialize", "serialise", "serialization", "serialisation"),
    "serialise": ("serialize", "serialise", "serialization", "serialisation"),
    "deserialize": ("deserialize", "deserialise", "deserialization", "deserialisation"),
    "deserialise": ("deserialize", "deserialise", "deserialization", "deserialisation"),
    "drawing": ("drawing", "draw"),
    "drawn": ("drawn", "draw"),
    "clocked": ("clocked", "clock", "tempo", "sync"),
    "synchronised": ("synchronised", "synchronized", "sync"),
    "synchronized": ("synchronised", "synchronized", "sync"),
    "colour": ("colour", "color"),
    "color": ("colour", "color"),
}


def _build_match_queries(query: str) -> tuple[str, str]:
    """Create safe all-concepts and any-concept FTS5 queries."""
    normalized = normalize_search_text(query)
    terms: list[str] = []
    for term in _QUERY_WORD_RE.findall(normalized):
        if term not in _STOP_WORDS and term not in terms:
            terms.append(term)
    if not terms:
        terms = _QUERY_WORD_RE.findall(normalized)
    if not terms:
        return "", ""

    groups: list[str] = []
    all_alternatives: list[str] = []
    for term in terms[:16]:
        alternatives = tuple(dict.fromkeys(_ALIASES.get(term, (term,))))
        quoted = [f'"{alternative}"' for alternative in alternatives]
        groups.append(quoted[0] if len(quoted) == 1 else f"({' OR '.join(quoted)})")
        all_alternatives.extend(quoted)
    return " AND ".join(groups), " OR ".join(dict.fromkeys(all_alternatives))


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
