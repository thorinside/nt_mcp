"""Shared test fixtures."""

from __future__ import annotations

from pathlib import Path

import pytest

from nt_mcp.storage.models import PluginEntry


@pytest.fixture
def sample_plugin() -> PluginEntry:
    return PluginEntry(
        id="test-plugin",
        name="Test Plugin",
        author="tester",
        guid="TsPl",
        description="A test plugin",
        category="Effect",
        language="cpp",
        repo_url="https://github.com/test/test-plugin",
    )


@pytest.fixture
def sample_cpp_file(tmp_path: Path) -> Path:
    """Create a sample C++ plugin file."""
    code = '''
#include "nt.h"

static _NT_parameter parameters[] = {
    { .name = "Frequency", .type = NT_PARAMETER_TYPE_FLOAT, .min = 20, .max = 20000 },
    { .name = "Resonance", .type = NT_PARAMETER_TYPE_FLOAT, .min = 0, .max = 1 },
    { .name = NULL }
};

struct FilterAlgorithm : _NT_algorithm {
    float cutoff;
    float resonance;
    float state[2];

    void calculateRequirements(struct _NT_factory* factory) {
        factory->audio_inputs = 1;
        factory->audio_outputs = 1;
    }

    void construct() {
        cutoff = 1000.0f;
        resonance = 0.5f;
        state[0] = state[1] = 0.0f;
    }

    void parameterChanged(int index, float value) {
        if (index == 0) cutoff = value;
        if (index == 1) resonance = value;
    }

    void step(float* input, float* output, int numSamples) {
        for (int i = 0; i < numSamples; i++) {
            float f = 2.0f * sinf(3.14159f * cutoff / 48000.0f);
            float q = 1.0f - resonance;
            state[0] += f * (input[i] - state[0] - q * state[1]);
            state[1] += f * state[0];
            output[i] = state[1];
        }
    }
};

_NT_factory factory = {
    .name = "Test Filter",
    .guid = NT_MULTICHAR('T', 's', 'F', 'l'),
    .parameters = parameters,
};
'''
    plugin_dir = tmp_path / "test-plugin"
    plugin_dir.mkdir()
    cpp_file = plugin_dir / "plugin.cpp"
    cpp_file.write_text(code)
    return plugin_dir


@pytest.fixture
def sample_lua_file(tmp_path: Path) -> Path:
    """Create a sample Lua plugin file."""
    code = '''
function init()
    params = {
        { name = "Rate", min = 0.1, max = 10.0, default = 1.0 },
        { name = "Depth", min = 0, max = 100, default = 50 },
    }
    return { audio_inputs = 1, audio_outputs = 1 }
end

function gate(channel, state)
    if state then
        triggered = true
    end
end

function draw()
    drawRect(0, 0, 128, 64, NT_COLOUR_WHITE)
    drawText(10, 10, "LFO Rate: " .. params[1].value)
end

local function calculateLFO(phase, rate)
    return math.sin(phase * rate * 2 * math.pi)
end
'''
    plugin_dir = tmp_path / "test-lua-plugin"
    plugin_dir.mkdir()
    lua_file = plugin_dir / "plugin.lua"
    lua_file.write_text(code)
    return plugin_dir
