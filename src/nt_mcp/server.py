"""FastMCP server with tool handlers."""

from __future__ import annotations

from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings
from starlette.requests import Request
from starlette.responses import HTMLResponse, PlainTextResponse, Response

from nt_mcp import web
from nt_mcp.config import settings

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
    stateless_http=True,
    transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False),
)

_db: VectorDB | None = None


def _base_url(request: Request) -> str:
    """Return the public base URL, respecting reverse-proxy headers."""
    forwarded_proto = request.headers.get("x-forwarded-proto")
    forwarded_host = request.headers.get("x-forwarded-host")
    proto = forwarded_proto or request.url.scheme
    host = forwarded_host or request.headers.get("host") or request.url.netloc
    return f"{proto}://{host}".rstrip("/")


@mcp.custom_route("/", methods=["GET"], include_in_schema=False)
async def landing_page(request: Request) -> HTMLResponse:
    """Human-facing landing page for the hosted MCP server."""
    return HTMLResponse(web.landing_html(_base_url(request)))


@mcp.custom_route("/install.sh", methods=["GET"], include_in_schema=False)
async def install_script(request: Request) -> PlainTextResponse:
    """Shell installer for the packaged Claude Code plugin."""
    return PlainTextResponse(web.install_script(_base_url(request)), media_type="text/x-shellscript")


@mcp.custom_route("/skills/disting-nt-toolkit.tar.gz", methods=["GET"], include_in_schema=False)
async def plugin_archive(_: Request) -> Response:
    """Downloadable Claude Code plugin bundle."""
    archive = web.build_plugin_archive()
    return Response(
        archive,
        media_type="application/gzip",
        headers={"Content-Disposition": 'attachment; filename="disting-nt-toolkit.tar.gz"'},
    )


@mcp.custom_route("/health", methods=["GET"], include_in_schema=False)
async def health(_: Request) -> PlainTextResponse:
    return PlainTextResponse("ok")


def _get_db() -> VectorDB:
    global _db
    if _db is None:
        _db = VectorDB()
    return _db


def _dimension_mismatch_error(db: VectorDB) -> str | None:
    """Return an operator-facing error when query embeddings won't match the index."""
    actual = db.collection_dimension()
    if actual is None or actual == settings.embedding_dimensions:
        return None
    return (
        f"Index dimension mismatch: collection 'nt_plugins' has dimension {actual}, "
        f"but EMBEDDING_DIMENSIONS={settings.embedding_dimensions}. "
        "Re-import a matching OpenAI embedding bundle with: nt-mcp import-index <bundle>"
    )


@mcp.tool()
def search_plugins(
    query: str,
    top_k: int = 5,
    category: str | None = None,
    language: str | None = None,
    api_functions: list[str] | None = None,
    dsp_techniques: list[str] | None = None,
    include_full_file: bool = False,
) -> list[dict]:
    """Search community Disting NT plugin code by semantic similarity.

    Returns targeted code chunks (functions, parameter definitions, factory structs).
    Full-file and readme chunks are excluded by default for better result quality.

    Args:
        query: Natural language description of what you're looking for
        top_k: Number of results to return (default 5)
        category: Filter by plugin category
        language: Filter by language: "cpp" or "lua"
        api_functions: Filter by factory callbacks (e.g. ["step", "draw"]) or
            NT extern functions (e.g. ["NT_drawText", "NT_setParameterRange"]).
            Uses OR semantics — matches chunks using ANY of the listed functions.
        dsp_techniques: Filter by DSP techniques (e.g. ["filter", "delay"])
        include_full_file: Include full_file and readme chunks (default False)
    """
    if not query or not query.strip():
        return [{"error": "query must be a non-empty string"}]
    top_k = max(1, min(top_k, 50))
    db = _get_db()
    dimension_error = _dimension_mismatch_error(db)
    if dimension_error:
        return [{"error": dimension_error}]
    results = _search_plugins(
        db, query, top_k, category, language, api_functions, dsp_techniques, include_full_file,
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
            dsp_filter, dsp_delay, dsp_reverb, dsp_oscillator,
            cb_step, cb_draw, cb_construct, cb_parameterChanged,
            cb_midiMessage, cb_midiRealtime, cb_customUi,
            cb_serialise, cb_deserialise, cb_midiSysEx
        limit: Max examples to return (default 10)
    """
    limit = max(1, min(limit, 100))
    return _list_patterns(_get_db(), pattern_type, limit)
