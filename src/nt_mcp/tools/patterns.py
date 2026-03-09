"""list_patterns tool — browse by pattern type."""

from __future__ import annotations

from nt_mcp.storage.vectordb import VectorDB


VALID_PATTERN_TYPES = [
    "midi_handling",
    "wavetable_access",
    "parameter_mapping",
    "custom_ui",
    "sample_playback",
    "audio_routing",
    "cv_processing",
    "dsp_filter",
    "dsp_delay",
    "dsp_reverb",
    "dsp_oscillator",
]


def list_patterns(
    db: VectorDB,
    pattern_type: str | None = None,
    limit: int = 10,
) -> dict:
    """List patterns, optionally filtered by type.

    Without pattern_type: returns summary with counts per type.
    With pattern_type: returns example chunks matching that pattern.
    """
    if pattern_type is None:
        return _pattern_summary(db)

    if pattern_type not in VALID_PATTERN_TYPES:
        return {
            "error": f"Invalid pattern_type. Valid types: {VALID_PATTERN_TYPES}",
        }

    # Query chunks using boolean metadata field
    results = db._collection.get(
        where={f"has_{pattern_type}": True},
        limit=limit,
        include=["documents", "metadatas"],
    )

    examples = []
    for i, chunk_id in enumerate(results["ids"]):
        meta = results["metadatas"][i]
        examples.append({
            "chunk_id": chunk_id,
            "plugin_name": meta.get("plugin_name", ""),
            "author": meta.get("author", ""),
            "file_path": meta.get("file_path", ""),
            "chunk_type": meta.get("chunk_type", ""),
            "language": meta.get("language", ""),
            "content": results["documents"][i],
            "start_line": meta.get("start_line", 0),
            "end_line": meta.get("end_line", 0),
        })

    return {
        "pattern_type": pattern_type,
        "count": len(examples),
        "examples": examples,
    }


def _pattern_summary(db: VectorDB) -> dict:
    """Return counts per pattern type."""
    summary = {}
    for pt in VALID_PATTERN_TYPES:
        try:
            results = db._collection.get(
                where={f"has_{pt}": True},
                limit=10000,
                include=[],
            )
            summary[pt] = len(results["ids"])
        except Exception:
            summary[pt] = 0

    return {
        "pattern_types": summary,
        "total_patterns": sum(summary.values()),
    }
