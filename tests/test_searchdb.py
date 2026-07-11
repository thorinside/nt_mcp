"""Tests for SQLite FTS5 storage and bundle migration."""

from __future__ import annotations

import gzip
import json
from pathlib import Path

import pytest

from nt_mcp.storage.models import CodeChunk
from nt_mcp.storage.searchdb import SearchDB, normalize_search_text


def _make_chunk(
    chunk_id: str = "c1", content: str = "void drawCustomUi() {}"
) -> CodeChunk:
    return CodeChunk(
        chunk_id=chunk_id,
        plugin_id="p",
        plugin_name="Test Plugin",
        author="a",
        guid="GUID",
        category="Effect",
        language="cpp",
        repo_url="https://github.com/test/plugin",
        file_path="f.cpp",
        chunk_type="lifecycle",
        content=content,
        start_line=1,
        end_line=1,
        callbacks_implemented=["draw"],
        api_calls=["NT_drawText"],
        dsp_techniques=["delay"],
        pattern_tags=["custom_ui"],
    )


def test_identifier_normalization_splits_code_names() -> None:
    assert (
        normalize_search_text("NT_drawText midiRealtime")
        == "nt draw text midi realtime"
    )


def test_upsert_search_retrieve_delete_and_stats(tmp_path: Path) -> None:
    db = SearchDB(path=str(tmp_path / "search.db"))
    db.upsert([_make_chunk()])

    assert db.stats()["total_chunks"] == 1
    assert db.get_by_id("c1") is not None
    assert db.search('"custom" AND "ui"')[0].chunk_id == "c1"
    assert db.search('"draw"', api_functions=["NT_drawText"])[0].chunk_id == "c1"
    assert db.search('"delay"', dsp_techniques=["delay"])[0].chunk_id == "c1"

    db.delete_by_plugin("p")
    assert db.stats()["total_chunks"] == 0


def test_upsert_replaces_fts_content(tmp_path: Path) -> None:
    db = SearchDB(path=str(tmp_path / "search.db"))
    db.upsert([_make_chunk(content="clocked delay")])
    db.upsert([_make_chunk(content="granular sampler")])

    assert db.search('"clocked"') == []
    assert db.search('"granular"')[0].chunk_id == "c1"


def test_export_import_round_trip_has_no_embeddings(tmp_path: Path) -> None:
    source = SearchDB(path=str(tmp_path / "source.db"))
    source.upsert([_make_chunk()])
    bundle_path = tmp_path / "bundle.json.gz"

    assert source.export_index(bundle_path) == 1
    with gzip.open(bundle_path, "rt", encoding="utf-8") as file:
        bundle = json.load(file)
    assert bundle["version"] == 2
    assert "embeddings" not in bundle

    target = SearchDB(path=str(tmp_path / "target.db"))
    assert target.import_index(bundle_path) == 1
    assert target.get_by_id("c1") is not None


def test_import_migrates_legacy_embedding_bundle(tmp_path: Path) -> None:
    bundle_path = tmp_path / "legacy.json.gz"
    chunk = _make_chunk()
    bundle = {
        "version": 1,
        "count": 1,
        "ids": [chunk.chunk_id],
        "embeddings": [[0.1, 0.2, 0.3]],
        "metadatas": [
            {
                "plugin_id": chunk.plugin_id,
                "plugin_name": chunk.plugin_name,
                "author": chunk.author,
                "guid": chunk.guid,
                "category": chunk.category,
                "language": chunk.language,
                "repo_url": chunk.repo_url,
                "file_path": chunk.file_path,
                "chunk_type": chunk.chunk_type,
                "start_line": chunk.start_line,
                "end_line": chunk.end_line,
                "callbacks_implemented": "draw",
                "api_calls": "NT_drawText",
                "content_hash": "hash",
                "dsp_techniques": "delay",
                "pattern_tags": "custom_ui",
            }
        ],
        "documents": [chunk.content],
    }
    with gzip.open(bundle_path, "wt", encoding="utf-8") as file:
        json.dump(bundle, file)

    db = SearchDB(path=str(tmp_path / "search.db"))
    assert db.import_index(bundle_path) == 1
    assert db.search('"custom" AND "ui"')[0].chunk_id == "c1"


def test_invalid_bundle_preserves_existing_index(tmp_path: Path) -> None:
    db = SearchDB(path=str(tmp_path / "search.db"))
    db.upsert([_make_chunk("seed")])
    bundle_path = tmp_path / "ragged.json.gz"
    with gzip.open(bundle_path, "wt", encoding="utf-8") as file:
        json.dump(
            {
                "version": 2,
                "ids": ["x", "y"],
                "metadatas": [{}],
                "documents": ["one", "two"],
            },
            file,
        )

    with pytest.raises(ValueError, match="length"):
        db.import_index(bundle_path)
    assert db.get_by_id("seed") is not None
