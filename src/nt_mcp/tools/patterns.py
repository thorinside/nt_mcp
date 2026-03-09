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
    # Callback pattern types
    "cb_step",
    "cb_draw",
    "cb_construct",
    "cb_parameterChanged",
    "cb_midiMessage",
    "cb_midiRealtime",
    "cb_customUi",
    "cb_serialise",
    "cb_deserialise",
    "cb_midiSysEx",
]


def _meta_key_for_pattern(pt: str) -> str:
    """Return the ChromaDB boolean metadata key for a pattern type."""
    if pt.startswith("cb_"):
        return f"has_cb_{pt.removeprefix('cb_')}"
    return f"has_{pt}"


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
    meta_key = _meta_key_for_pattern(pattern_type)
    results = db._collection.get(
        where={meta_key: True},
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
    """Return counts per pattern type using a single query."""
    count = db._collection.count()
    if count == 0:
        return {
            "pattern_types": {pt: 0 for pt in VALID_PATTERN_TYPES},
            "total_patterns": 0,
        }

    results = db._collection.get(limit=min(count, 15000), include=["metadatas"])
    summary = {pt: 0 for pt in VALID_PATTERN_TYPES}
    for meta in results["metadatas"]:
        for pt in VALID_PATTERN_TYPES:
            key = _meta_key_for_pattern(pt)
            if meta.get(key):
                summary[pt] += 1

    return {
        "pattern_types": summary,
        "total_patterns": sum(summary.values()),
    }
