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
# Each keyword triggers classification into a technique category.
# Keywords are matched case-insensitively against code content.
_DSP_KEYWORDS: dict[str, str] = {
    # --- Filters ---
    "filter": "filter",
    "lowpass": "filter",
    "highpass": "filter",
    "bandpass": "filter",
    "notch": "filter",
    "biquad": "filter",
    "svf": "filter",
    "iir": "filter",
    "fir": "filter",
    "butterworth": "filter",
    "chebyshev": "filter",
    "resonant": "filter",
    "cutoff": "filter",
    "moog": "filter",
    "ladder": "filter",
    "onepole": "filter",
    "twopole": "filter",
    "dcblock": "filter",
    "shelving": "filter",
    "peaking": "filter",
    "parametric": "filter",
    "equalizer": "filter",

    # --- Oscillators ---
    "oscillator": "oscillator",
    "osc": "oscillator",
    "sine": "oscillator",
    "sawtooth": "oscillator",
    "phasor": "oscillator",
    "triangle": "oscillator",
    "square": "oscillator",
    "pulse": "oscillator",
    "vco": "oscillator",
    "waveform": "oscillator",
    "antialias": "oscillator",
    "polyblep": "oscillator",
    "minblep": "oscillator",
    "blep": "oscillator",
    "supersaw": "oscillator",
    "unison": "oscillator",

    # --- Wavetable ---
    "wavetable": "wavetable",
    "mipmap": "wavetable",
    "wavemorph": "wavetable",
    "morphing": "wavetable",

    # --- FM synthesis ---
    "fmsynthesis": "fm_synthesis",
    "fmsynth": "fm_synthesis",
    "modulator": "fm_synthesis",
    "carrier": "fm_synthesis",
    "modindex": "fm_synthesis",
    "fmratio": "fm_synthesis",
    "operator": "fm_synthesis",

    # --- Additive synthesis ---
    "additive": "additive_synthesis",
    "harmonic": "additive_synthesis",
    "partial": "additive_synthesis",
    "overtone": "additive_synthesis",
    "resynthesis": "additive_synthesis",

    # --- Subtractive synthesis ---
    "subtractive": "subtractive_synthesis",

    # --- Granular synthesis ---
    "granular": "granular",
    "grain": "granular",
    "grains": "granular",
    "grainsize": "granular",
    "grainwindow": "granular",
    "scatter": "granular",
    "spray": "granular",
    "cloud": "granular",
    "clouds": "granular",
    "microloop": "granular",
    "microsound": "granular",
    "drifter": "granular",
    "poisson": "granular",
    "timestretch": "granular",

    # --- Physical modeling ---
    "karplus": "physical_modeling",
    "karplusstrong": "physical_modeling",
    "waveguide": "physical_modeling",
    "pluck": "physical_modeling",
    "string": "physical_modeling",
    "membrane": "physical_modeling",
    "resonator": "physical_modeling",
    "modal": "physical_modeling",
    "exciter": "physical_modeling",
    "bow": "physical_modeling",
    "blow": "physical_modeling",
    "stiffness": "physical_modeling",
    "damping": "physical_modeling",

    # --- Delay ---
    "delay": "delay",
    "delayline": "delay",
    "echo": "delay",
    "tapdelay": "delay",
    "multitap": "delay",
    "pingpong": "delay",
    "feedback": "delay",
    "feedforward": "delay",
    "circular_buffer": "delay",
    "ringbuffer": "delay",

    # --- Reverb ---
    "reverb": "reverb",
    "allpass": "reverb",
    "comb": "reverb",
    "diffusion": "reverb",
    "freeverb": "reverb",
    "schroeder": "reverb",
    "dattorro": "reverb",
    "plateverb": "reverb",
    "shimmer": "reverb",
    "impulseresponse": "reverb",

    # --- Chorus / Flanger / Phaser ---
    "chorus": "chorus",
    "flanger": "flanger",
    "phaser": "phaser",
    "ensemble": "chorus",
    "bucket_brigade": "chorus",
    "bbd": "chorus",

    # --- Dynamics ---
    "compressor": "dynamics",
    "limiter": "dynamics",
    "expander": "dynamics",
    "noisegate": "dynamics",
    "sidechain": "dynamics",
    "rms": "dynamics",
    "peakdetect": "dynamics",
    "gainreduction": "dynamics",
    "makeupgain": "dynamics",
    "softknee": "dynamics",
    "hardknee": "dynamics",
    "attack": "dynamics",
    "release": "dynamics",

    # --- Envelope ---
    "envelope": "envelope",
    "adsr": "envelope",
    "ahdsr": "envelope",
    "decay": "envelope",
    "sustain": "envelope",
    "envfollower": "envelope",
    "envelopefollower": "envelope",
    "transient": "envelope",

    # --- Modulation ---
    "lfo": "modulation",
    "modulation": "modulation",
    "tremolo": "modulation",
    "vibrato": "modulation",
    "autopan": "modulation",
    "ringmod": "modulation",
    "ringmodulation": "modulation",
    "amplitudemod": "modulation",

    # --- Distortion / Waveshaping ---
    "distortion": "distortion",
    "saturation": "distortion",
    "waveshaper": "distortion",
    "wavefolder": "distortion",
    "wavefolding": "distortion",
    "overdrive": "distortion",
    "clipper": "distortion",
    "softclip": "distortion",
    "hardclip": "distortion",
    "tanh": "distortion",
    "bitcrush": "distortion",
    "bitcrusher": "distortion",
    "downsample": "distortion",
    "decimate": "distortion",
    "lofi": "distortion",
    "rectify": "distortion",
    "foldback": "distortion",

    # --- Spectral / FFT ---
    "fft": "spectral",
    "ifft": "spectral",
    "convolution": "spectral",
    "stft": "spectral",
    "spectral": "spectral",
    "vocoder": "spectral",
    "phasevocoder": "spectral",
    "frequency_domain": "spectral",
    "bin": "spectral",
    "window_function": "spectral",
    "hann": "spectral",
    "hamming": "spectral",

    # --- Pitch shifting / Tuning ---
    "pitchshift": "pitch_shifting",
    "pitchshifter": "pitch_shifting",
    "transpose": "pitch_shifting",
    "autotune": "pitch_shifting",
    "pitchcorrect": "pitch_shifting",
    "pitchtrack": "pitch_shifting",
    "pitchdetect": "pitch_shifting",

    # --- Sample playback ---
    "sample": "sample_playback",
    "sampler": "sample_playback",
    "playback": "sample_playback",
    "audiofile": "sample_playback",
    "looper": "sample_playback",
    "varispeed": "sample_playback",
    "scrub": "sample_playback",

    # --- Sequencer ---
    "sequencer": "sequencer",
    "stepseq": "sequencer",
    "arpeggio": "sequencer",
    "arpeggiator": "sequencer",
    "euclidean": "sequencer",
    "clockdivider": "sequencer",
    "clockmulti": "sequencer",

    # --- Quantizer ---
    "quantize": "quantizer",
    "quantizer": "quantizer",
    "scale": "quantizer",
    "chromatic": "quantizer",
    "microtonal": "quantizer",

    # --- Slew / Glide ---
    "slew": "slew",
    "glide": "slew",
    "portamento": "slew",
    "legato": "slew",
    "slewlimiter": "slew",
    "ramp": "slew",

    # --- Noise ---
    "whitenoise": "noise",
    "pinknoise": "noise",
    "brownnoise": "noise",
    "noise": "noise",
    "random": "noise",
    "stochastic": "noise",
    "jitter": "noise",

    # --- Spatial / Panning ---
    "panning": "spatial",
    "stereo": "spatial",
    "widener": "spatial",
    "midside": "spatial",
    "binaural": "spatial",
    "spatialization": "spatial",
    "crossfeed": "spatial",

    # --- Convolution ---
    "convolve": "convolution",
    "impulse_response": "convolution",
    "ir_loader": "convolution",
    "cabsim": "convolution",

    # --- Sample & Hold ---
    "sampleandhold": "sample_and_hold",
    "trackandhold": "sample_and_hold",
    "snh": "sample_and_hold",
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


_FACTORY_CALLBACKS = {
    "calculateStaticRequirements", "initialise",
    "calculateRequirements", "construct",
    "parameterChanged", "step", "draw",
    "midiRealtime", "midiMessage",
    "hasCustomUi", "customUi", "setupUi",
    "serialise", "deserialise", "midiSysEx",
    "parameterUiPrefix", "parameterString",
}

_EXTERN_FUNCTIONS = {
    "pluginEntry", "NT_setParameterRange", "NT_getCpuCycleCount",
    "NT_algorithmIndex", "NT_algorithmCount", "NT_getSlot",
    "NT_setParameterFromAudio", "NT_setParameterFromUi",
    "NT_setParameterGrayedOut", "NT_parameterOffset",
    "NT_updateParameterDefinition", "NT_drawText",
    "NT_drawShapeI", "NT_drawShapeF", "NT_intToString",
    "NT_floatToString", "NT_sendMidiByte",
    "NT_sendMidi2ByteMessage", "NT_sendMidi3ByteMessage",
    "NT_sendMidiSysEx",
}


def extract_callbacks_implemented(code: str) -> list[str]:
    """Find which factory callbacks this code implements (defines or assigns)."""
    found = []
    for cb in _FACTORY_CALLBACKS:
        # Match struct member assignment (.step = ...) or function definition (step(...))
        if re.search(rf'\.{cb}\s*=', code) or re.search(rf'\b{cb}\s*\(', code):
            found.append(cb)
    return sorted(found)


def extract_api_calls(code: str) -> list[str]:
    """Find which NT extern functions this code calls."""
    found = []
    for fn in _EXTERN_FUNCTIONS:
        if re.search(rf'\b{fn}\s*\(', code):
            found.append(fn)
    return sorted(found)


def extract_api_functions(code: str) -> list[str]:
    """Find NT API function calls in code. DEPRECATED: use extract_callbacks_implemented and extract_api_calls."""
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
