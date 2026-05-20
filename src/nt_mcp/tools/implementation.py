"""get_implementation tool — retrieve a chunk with surrounding context."""

from __future__ import annotations

from nt_mcp.storage.models import SearchResult
from nt_mcp.storage.vectordb import VectorDB


def get_implementation(
    db: VectorDB,
    chunk_id: str,
    context_lines: int = 10,
) -> dict | None:
    """Retrieve a chunk by ID, optionally with surrounding file context."""
    chunk = db.get_by_id(chunk_id)
    if chunk is None:
        return None

    result = {
        "chunk": chunk.model_dump(),
    }

    if context_lines > 0 and chunk.chunk_type != "full_file":
        full_file = db.get_full_file(chunk.plugin_id, chunk.file_path)
        if full_file:
            file_lines = full_file.content.split("\n")
            # Extract context around the chunk
            ctx_start = max(0, chunk.start_line - 1 - context_lines)
            ctx_end = min(len(file_lines), chunk.end_line + context_lines)
            context_content = "\n".join(file_lines[ctx_start:ctx_end])
            result["context"] = {
                "content": context_content,
                "start_line": ctx_start + 1,
                "end_line": ctx_end,
            }

    return result
