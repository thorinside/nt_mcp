"""FastMCP server with tool handlers."""

from __future__ import annotations

from mcp.server.fastmcp import FastMCP

from nt_mcp.storage.vectordb import VectorDB
from nt_mcp.tools.search import search_plugins as _search_plugins
from nt_mcp.tools.implementation import get_implementation as _get_implementation
from nt_mcp.tools.patterns import list_patterns as _list_patterns

mcp = FastMCP(
    "Disting NT Community RAG",
    instructions=(
        "Semantic search over Disting NT community plugin code. "
        "Use search_plugins to find implementations by description, "
        "get_implementation to retrieve full code with context, "
        "and list_patterns to browse common coding patterns."
    ),
)

_db: VectorDB | None = None


def _get_db() -> VectorDB:
    global _db
    if _db is None:
        _db = VectorDB()
    return _db


@mcp.tool()
def search_plugins(
    query: str,
    top_k: int = 5,
    category: str | None = None,
    language: str | None = None,
    api_functions: list[str] | None = None,
    dsp_techniques: list[str] | None = None,
) -> list[dict]:
    """Search community Disting NT plugin code by semantic similarity.

    Args:
        query: Natural language description of what you're looking for
        top_k: Number of results to return (default 5)
        category: Filter by plugin category
        language: Filter by language: "cpp" or "lua"
        api_functions: Filter by NT API functions used (e.g. ["NT_wavetable"])
        dsp_techniques: Filter by DSP techniques (e.g. ["filter", "delay"])
    """
    if not query or not query.strip():
        return [{"error": "query must be a non-empty string"}]
    top_k = max(1, min(top_k, 50))
    results = _search_plugins(
        _get_db(), query, top_k, category, language, api_functions, dsp_techniques,
    )
    return [r.model_dump() for r in results]


@mcp.tool()
def get_implementation(
    chunk_id: str,
    context_lines: int = 10,
) -> dict:
    """Retrieve a specific code chunk by ID with surrounding file context.

    Args:
        chunk_id: The chunk ID from a search result
        context_lines: Number of lines of surrounding context (default 10, 0 for none)
    """
    context_lines = max(0, min(context_lines, 500))
    result = _get_implementation(_get_db(), chunk_id, context_lines)
    if result is None:
        return {"error": f"Chunk not found: {chunk_id}"}
    return result


@mcp.tool()
def list_patterns(
    pattern_type: str | None = None,
    limit: int = 10,
) -> dict:
    """Browse common Disting NT coding patterns.

    Without pattern_type: returns summary with counts per pattern category.
    With pattern_type: returns example code chunks for that pattern.

    Args:
        pattern_type: One of: midi_handling, wavetable_access, parameter_mapping,
            custom_ui, sample_playback, audio_routing, cv_processing,
            dsp_filter, dsp_delay, dsp_reverb, dsp_oscillator
        limit: Max examples to return (default 10)
    """
    limit = max(1, min(limit, 100))
    return _list_patterns(_get_db(), pattern_type, limit)
