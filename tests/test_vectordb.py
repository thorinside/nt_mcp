"""Tests for VectorDB dimension detection and bundle validation."""

from __future__ import annotations

import gzip
import json
from pathlib import Path

import pytest

from nt_mcp.storage.models import CodeChunk
from nt_mcp.storage.vectordb import VectorDB


def _make_chunk(chunk_id: str = "c1") -> CodeChunk:
    return CodeChunk(
        chunk_id=chunk_id,
        plugin_id="p",
        plugin_name="P",
        author="a",
        guid="GUID",
        category="",
        language="cpp",
        repo_url="",
        file_path="f.cpp",
        chunk_type="full_file",
        content="void f() {}",
        start_line=1,
        end_line=1,
    )


def test_collection_dimension_empty_returns_none(tmp_path: Path) -> None:
    db = VectorDB(path=str(tmp_path / "chromadb"))
    assert db.collection_dimension() is None


def test_collection_dimension_matches_upsert(tmp_path: Path) -> None:
    db = VectorDB(path=str(tmp_path / "chromadb"))
    embedding = [0.1] * 1536
    db.upsert([_make_chunk()], [embedding])
    assert db.collection_dimension() == 1536


def test_import_index_rejects_wrong_dim_bundle(tmp_path: Path) -> None:
    db = VectorDB(path=str(tmp_path / "chromadb"))
    # Seed with one 1536-dim row so we can verify it's preserved on rejection.
    db.upsert([_make_chunk("seed")], [[0.1] * 1536])
    assert db.collection_dimension() == 1536

    bundle_path = tmp_path / "wrong-dim-bundle.json.gz"
    bundle = {
        "version": 1,
        "count": 1,
        "ids": ["x"],
        "embeddings": [[0.2] * 384],
        "metadatas": [{"plugin_id": "p", "chunk_type": "full_file"}],
        "documents": ["doc"],
    }
    with gzip.open(bundle_path, "wt", encoding="utf-8") as f:
        json.dump(bundle, f)

    with pytest.raises(ValueError, match="384"):
        db.import_index(bundle_path)

    # Existing collection is untouched.
    assert db.collection_dimension() == 1536
    assert db.get_by_id("seed") is not None
