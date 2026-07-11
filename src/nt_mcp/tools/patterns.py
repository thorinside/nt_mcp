"""list_patterns tool — browse by pattern type."""

from __future__ import annotations

from nt_mcp.storage.searchdb import SearchDB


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


def list_patterns(
    db: SearchDB,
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

    examples = []
    for result in db.get_pattern_examples(pattern_type, limit):
        examples.append(
            {
                "chunk_id": result.chunk_id,
                "plugin_name": result.plugin_name,
                "author": result.author,
                "file_path": result.file_path,
                "chunk_type": result.chunk_type,
                "language": result.language,
                "content": result.content,
                "start_line": result.start_line,
                "end_line": result.end_line,
            }
        )

    return {
        "pattern_type": pattern_type,
        "count": len(examples),
        "examples": examples,
    }


def _pattern_summary(db: SearchDB) -> dict:
    """Return counts per pattern type."""
    summary = db.pattern_counts(VALID_PATTERN_TYPES)
    return {
        "pattern_types": summary,
        "total_patterns": sum(summary.values()),
    }
