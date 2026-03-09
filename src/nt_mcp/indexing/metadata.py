"""Extract API functions, DSP techniques, and pattern tags from code."""

from __future__ import annotations

import re


# NT API function patterns
_NT_API_RE = re.compile(r'\b(NT_\w+|nt_\w+)\b')

# Parameter macro patterns
_PARAM_MACRO_RE = re.compile(
    r'\b(NT_PARAMETER_\w+|_NT_parameter|NT_MULTICHAR)\b'
)

# DSP technique keywords → technique name
_DSP_KEYWORDS: dict[str, str] = {
    "filter": "filter",
    "lowpass": "filter",
    "highpass": "filter",
    "bandpass": "filter",
    "biquad": "filter",
    "svf": "filter",
    "iir": "filter",
    "fir": "filter",
    "oscillator": "oscillator",
    "osc": "oscillator",
    "sine": "oscillator",
    "sawtooth": "oscillator",
    "phasor": "oscillator",
    "wavetable": "wavetable",
    "mipmap": "wavetable",
    "delay": "delay",
    "delayline": "delay",
    "echo": "delay",
    "reverb": "reverb",
    "allpass": "reverb",
    "comb": "reverb",
    "chorus": "chorus",
    "flanger": "chorus",
    "phaser": "phaser",
    "compressor": "dynamics",
    "limiter": "dynamics",
    "gate": "dynamics",
    "envelope": "envelope",
    "adsr": "envelope",
    "lfo": "modulation",
    "modulation": "modulation",
    "distortion": "distortion",
    "saturation": "distortion",
    "waveshaper": "distortion",
    "fft": "spectral",
    "convolution": "spectral",
    "granular": "granular",
    "sample": "sample_playback",
    "sequencer": "sequencer",
    "quantize": "quantizer",
    "quantizer": "quantizer",
    "slew": "slew",
}

# Pattern tag classification
_PATTERN_INDICATORS: dict[str, list[str]] = {
    "midi_handling": ["midiNoteOn", "midiNoteOff", "midiCC", "midiPitchBend", "midi"],
    "wavetable_access": ["wavetable", "mipmap", "NT_wavetable", "getWavetable"],
    "parameter_mapping": ["parameterChanged", "_NT_parameter", "NT_PARAMETER", "mapParameter"],
    "custom_ui": ["draw", "drawPixel", "drawLine", "drawRect", "drawText", "NT_COLOUR"],
    "sample_playback": ["sample", "playback", "audioFile", "sampleRate"],
    "audio_routing": ["busIn", "busOut", "audioIn", "audioOut", "routing"],
    "cv_processing": ["cvIn", "cvOut", "gateIn", "gateOut", "triggerIn"],
    "dsp_filter": ["filter", "lowpass", "highpass", "bandpass", "biquad", "svf"],
    "dsp_delay": ["delay", "delayline", "echo", "feedback"],
    "dsp_reverb": ["reverb", "allpass", "comb", "diffusion"],
    "dsp_oscillator": ["oscillator", "phasor", "sine", "sawtooth", "waveform"],
}


def extract_api_functions(code: str) -> list[str]:
    """Find NT API function calls in code."""
    funcs = set()
    for m in _NT_API_RE.finditer(code):
        funcs.add(m.group(1))
    for m in _PARAM_MACRO_RE.finditer(code):
        funcs.add(m.group(1))
    return sorted(funcs)


def extract_dsp_techniques(code: str) -> list[str]:
    """Detect DSP techniques used in code."""
    code_lower = code.lower()
    techniques = set()
    for keyword, technique in _DSP_KEYWORDS.items():
        if keyword in code_lower:
            techniques.add(technique)
    return sorted(techniques)


def extract_pattern_tags(code: str) -> list[str]:
    """Classify code into pattern categories."""
    code_lower = code.lower()
    tags = set()
    for pattern, indicators in _PATTERN_INDICATORS.items():
        for indicator in indicators:
            if indicator.lower() in code_lower:
                tags.add(pattern)
                break
    return sorted(tags)
