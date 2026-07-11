"""Tests for MCP tool handlers."""

from __future__ import annotations

import pytest

from nt_mcp.storage.models import CodeChunk
from nt_mcp.storage.searchdb import SearchDB
from nt_mcp.tools.implementation import get_implementation
from nt_mcp.tools.patterns import list_patterns
from nt_mcp.tools.search import search_plugins


@pytest.fixture
def test_db(tmp_path) -> SearchDB:
    """Create a temporary full-text index for testing."""
    return SearchDB(path=str(tmp_path / "search.db"))


@pytest.fixture
def populated_db(test_db: SearchDB) -> SearchDB:
    """DB with some test chunks."""
    chunks = [
        CodeChunk(
            chunk_id="chunk-1",
            plugin_id="plugin-a",
            plugin_name="Plugin A",
            author="author-a",
            guid="PlAa",
            category="Effect",
            language="cpp",
            repo_url="https://github.com/test/plugin-a",
            file_path="plugin.cpp",
            chunk_type="lifecycle",
            content="void step(float* in, float* out, int n) { /* filter */ }",
            start_line=10,
            end_line=20,
            callbacks_implemented=["step"],
            api_calls=[],
            dsp_techniques=["filter"],
            pattern_tags=["dsp_filter"],
        ),
        CodeChunk(
            chunk_id="chunk-2",
            plugin_id="plugin-a",
            plugin_name="Plugin A",
            author="author-a",
            guid="PlAa",
            category="Effect",
            language="cpp",
            repo_url="https://github.com/test/plugin-a",
            file_path="plugin.cpp",
            chunk_type="full_file",
            content="// full file\n" * 50,
            start_line=1,
            end_line=50,
            callbacks_implemented=["step"],
            api_calls=[],
            dsp_techniques=["filter"],
            pattern_tags=["dsp_filter"],
        ),
        CodeChunk(
            chunk_id="chunk-3",
            plugin_id="plugin-b",
            plugin_name="Plugin B",
            author="author-b",
            guid="PlBb",
            category="Generator",
            language="lua",
            repo_url="https://github.com/test/plugin-b",
            file_path="plugin.lua",
            chunk_type="init",
            content="function init()\n  -- midi setup\nend",
            start_line=1,
            end_line=3,
            callbacks_implemented=[],
            api_calls=[],
            dsp_techniques=["oscillator"],
            pattern_tags=["midi_handling"],
        ),
    ]
    test_db.upsert(chunks)
    return test_db


def test_get_implementation_found(populated_db: SearchDB) -> None:
    result = get_implementation(populated_db, "chunk-1", context_lines=5)
    assert result is not None
    assert result["chunk"]["chunk_id"] == "chunk-1"
    assert result["chunk"]["plugin_name"] == "Plugin A"


def test_get_implementation_not_found(populated_db: SearchDB) -> None:
    result = get_implementation(populated_db, "nonexistent")
    assert result is None


def test_list_patterns_summary(populated_db: SearchDB) -> None:
    result = list_patterns(populated_db)
    assert "pattern_types" in result
    assert "dsp_filter" in result["pattern_types"]


def test_list_patterns_by_type(populated_db: SearchDB) -> None:
    result = list_patterns(populated_db, pattern_type="dsp_filter")
    assert result["pattern_type"] == "dsp_filter"
    assert result["count"] >= 1


def test_list_patterns_invalid_type(populated_db: SearchDB) -> None:
    result = list_patterns(populated_db, pattern_type="invalid_type")
    assert "error" in result


def test_db_stats(populated_db: SearchDB) -> None:
    stats = populated_db.stats()
    assert stats["total_chunks"] == 3
    assert stats["num_plugins"] == 2


def test_search_uses_code_and_metadata(populated_db: SearchDB) -> None:
    results = search_plugins(populated_db, "audio filter step")
    assert results
    assert results[0].chunk_id == "chunk-1"


def test_search_excludes_full_files_by_default(populated_db: SearchDB) -> None:
    results = search_plugins(populated_db, "full file")
    assert all(result.chunk_type != "full_file" for result in results)


def test_search_applies_language_and_dsp_filters(populated_db: SearchDB) -> None:
    results = search_plugins(
        populated_db,
        "setup",
        language="lua",
        dsp_techniques=["oscillator"],
    )
    assert [result.chunk_id for result in results] == ["chunk-3"]
