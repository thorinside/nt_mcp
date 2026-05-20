"""Tests for the code chunker."""

from __future__ import annotations

from pathlib import Path

from nt_mcp.indexing.chunker import chunk_plugin
from nt_mcp.storage.models import PluginEntry


def test_cpp_chunking(sample_plugin: PluginEntry, sample_cpp_file: Path) -> None:
    """C++ file produces expected chunk types."""
    chunks = chunk_plugin(sample_plugin, sample_cpp_file)

    chunk_types = {c.chunk_type for c in chunks}
    assert "full_file" in chunk_types

    # Should find parameter definitions, lifecycle functions, etc.
    assert len(chunks) >= 2  # At least full_file + something

    # All chunks should have correct plugin metadata
    for c in chunks:
        assert c.plugin_id == "test-plugin"
        assert c.plugin_name == "Test Plugin"
        assert c.language == "cpp"


def test_lua_chunking(sample_lua_file: Path) -> None:
    """Lua file produces expected chunk types."""
    plugin = PluginEntry(
        id="test-lua",
        name="Test Lua",
        author="tester",
        guid="TsLu",
        category="Modulation",
        language="lua",
        repo_url="https://github.com/test/test-lua",
    )
    chunks = chunk_plugin(plugin, sample_lua_file)

    chunk_types = {c.chunk_type for c in chunks}
    assert "full_file" in chunk_types

    # Should find init, gate_handler, draw functions
    assert len(chunks) >= 2

    # Check function classification
    type_list = [c.chunk_type for c in chunks]
    assert "init" in type_list or "helper" in type_list


def test_chunk_metadata(sample_plugin: PluginEntry, sample_cpp_file: Path) -> None:
    """Chunks should have extracted metadata."""
    chunks = chunk_plugin(sample_plugin, sample_cpp_file)

    # Full file chunk should detect filter DSP technique
    full_file = [c for c in chunks if c.chunk_type == "full_file"][0]
    assert "filter" in full_file.dsp_techniques or len(full_file.callbacks_implemented) > 0 or len(full_file.api_calls) > 0

    # Should detect NT API usage (callbacks or API calls)
    has_api = any(c.callbacks_implemented or c.api_calls for c in chunks)
    assert has_api


def test_chunk_ids_are_deterministic(sample_plugin: PluginEntry, sample_cpp_file: Path) -> None:
    """Same input should produce same chunk IDs."""
    chunks1 = chunk_plugin(sample_plugin, sample_cpp_file)
    chunks2 = chunk_plugin(sample_plugin, sample_cpp_file)

    ids1 = sorted(c.chunk_id for c in chunks1)
    ids2 = sorted(c.chunk_id for c in chunks2)
    assert ids1 == ids2
