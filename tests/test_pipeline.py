"""Tests for the indexing pipeline components."""

from __future__ import annotations

from nt_mcp.indexing.metadata import (
    extract_api_functions,
    extract_dsp_techniques,
    extract_pattern_tags,
)


def test_extract_api_functions() -> None:
    code = """
    NT_wavetable* wt = getWavetable(0);
    _NT_parameter params[] = { ... };
    NT_MULTICHAR('a', 'b', 'c', 'd');
    """
    funcs = extract_api_functions(code)
    assert "NT_wavetable" in funcs
    assert "_NT_parameter" in funcs
    assert "NT_MULTICHAR" in funcs


def test_extract_dsp_techniques() -> None:
    code = "Apply lowpass filter with resonance using biquad coefficients"
    techniques = extract_dsp_techniques(code)
    assert "filter" in techniques

    code2 = "Simple delay line with feedback and echo"
    techniques2 = extract_dsp_techniques(code2)
    assert "delay" in techniques2


def test_extract_pattern_tags() -> None:
    code = """
    void midiNoteOn(int note, int velocity) {
        // handle MIDI note
    }
    """
    tags = extract_pattern_tags(code)
    assert "midi_handling" in tags

    code2 = """
    void draw() {
        drawRect(0, 0, 128, 64, NT_COLOUR_WHITE);
    }
    """
    tags2 = extract_pattern_tags(code2)
    assert "custom_ui" in tags2


def test_extract_pattern_tags_parameter_mapping() -> None:
    code = """
    void parameterChanged(int index, float value) {
        _NT_parameter* p = &parameters[index];
    }
    """
    tags = extract_pattern_tags(code)
    assert "parameter_mapping" in tags
