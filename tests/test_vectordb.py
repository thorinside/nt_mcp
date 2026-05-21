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


def test_collection_dimension_survives_row_deletion(tmp_path: Path) -> None:
    """After all rows are deleted, the collection still has a locked dimension.

    Chroma locks the embedding dim into the collection's model on first add,
    and that lock persists across row deletions (the HNSW index still expects
    that dimension). collection_dimension() must reflect this — otherwise a
    serve startup with a different EMBEDDING_DIMENSIONS would proceed and
    the first query would fail with a dim-mismatch error from Chroma.
    """
    db = VectorDB(path=str(tmp_path / "chromadb"))
    db.upsert([_make_chunk("seed")], [[0.1] * 384])
    assert db.collection_dimension() == 384

    db.delete_by_plugin("p")
    assert db.collection_dimension() == 384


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


def test_import_index_rejects_mixed_dim_bundle(tmp_path: Path) -> None:
    """A bundle whose first embedding matches but a later one doesn't must
    be rejected before clear() — otherwise we wipe the existing collection
    and then crash mid-upsert with no data left to recover from.
    """
    db = VectorDB(path=str(tmp_path / "chromadb"))
    db.upsert([_make_chunk("seed")], [[0.1] * 1536])
    assert db.collection_dimension() == 1536

    bundle_path = tmp_path / "mixed-dim-bundle.json.gz"
    bundle = {
        "version": 1,
        "count": 2,
        "ids": ["x", "y"],
        # first embedding is the expected 1536; second is the wrong 384
        "embeddings": [[0.2] * 1536, [0.3] * 384],
        "metadatas": [
            {"plugin_id": "p", "chunk_type": "full_file"},
            {"plugin_id": "p", "chunk_type": "full_file"},
        ],
        "documents": ["doc1", "doc2"],
    }
    with gzip.open(bundle_path, "wt", encoding="utf-8") as f:
        json.dump(bundle, f)

    with pytest.raises(ValueError, match="384"):
        db.import_index(bundle_path)

    # Existing collection is untouched.
    assert db.collection_dimension() == 1536
    assert db.get_by_id("seed") is not None


def test_import_index_rejects_mismatched_array_lengths(tmp_path: Path) -> None:
    """If ids/embeddings/metadatas/documents are out of sync, reject before
    clear() so we don't partially-import a corrupt bundle.
    """
    db = VectorDB(path=str(tmp_path / "chromadb"))
    db.upsert([_make_chunk("seed")], [[0.1] * 1536])

    bundle_path = tmp_path / "ragged-bundle.json.gz"
    bundle = {
        "version": 1,
        "count": 2,
        "ids": ["x", "y"],
        "embeddings": [[0.2] * 1536, [0.3] * 1536],
        "metadatas": [{"plugin_id": "p", "chunk_type": "full_file"}],
        "documents": ["doc1", "doc2"],
    }
    with gzip.open(bundle_path, "wt", encoding="utf-8") as f:
        json.dump(bundle, f)

    with pytest.raises(ValueError, match="length"):
        db.import_index(bundle_path)

    assert db.get_by_id("seed") is not None
