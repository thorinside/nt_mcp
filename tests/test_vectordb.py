"""Tests for VectorDB dimension detection and bundle validation."""

from __future__ import annotations

import gzip
import json
from pathlib import Path

import pytest

from nt_mcp.storage.vectordb import VectorDB


def test_collection_dimension_empty_returns_none(tmp_path: Path) -> None:
    db = VectorDB(path=str(tmp_path / "chromadb"))
    assert db.collection_dimension() is None
