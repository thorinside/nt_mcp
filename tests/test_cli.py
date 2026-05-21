"""Tests for the CLI entry points."""

from __future__ import annotations

from pathlib import Path

from click.testing import CliRunner

from nt_mcp.cli import cli
from nt_mcp.storage.models import CodeChunk
from nt_mcp.storage.vectordb import VectorDB


def _make_chunk(chunk_id: str = "seed") -> CodeChunk:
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


def _seed_db(path: Path, dim: int) -> VectorDB:
    db = VectorDB(path=str(path))
    db.upsert([_make_chunk()], [[0.1] * dim])
    return db


def test_serve_warns_and_proceeds_on_dimension_mismatch(tmp_path: Path, monkeypatch) -> None:
    """A collection locked at one dim with EMBEDDING_DIMENSIONS set to another
    should warn, but still start so health/web routes and import-index recovery work.
    """
    chroma_path = tmp_path / "chromadb"
    test_db = _seed_db(chroma_path, dim=384)
    assert test_db.collection_dimension() == 384

    from nt_mcp import server as server_mod
    from nt_mcp.config import settings as settings_mod

    monkeypatch.setattr(server_mod, "_get_db", lambda: test_db)
    monkeypatch.setattr(settings_mod, "embedding_dimensions", 1536)

    ran = {"called": False}

    def _noop_run(*args, **kwargs):
        ran["called"] = True

    monkeypatch.setattr(server_mod.mcp, "run", _noop_run)

    runner = CliRunner()
    result = runner.invoke(cli, ["serve"])

    assert result.exit_code == 0, result.output
    assert "dimension 384" in result.output
    assert "EMBEDDING_DIMENSIONS=1536" in result.output
    assert "import-index" in result.output
    assert ran["called"] is True


def test_serve_proceeds_when_dimension_matches(tmp_path: Path, monkeypatch) -> None:
    """When the collection dim matches EMBEDDING_DIMENSIONS, the guard lets
    serve fall through to mcp.run().
    """
    chroma_path = tmp_path / "chromadb"
    test_db = _seed_db(chroma_path, dim=1536)

    from nt_mcp import server as server_mod
    from nt_mcp.config import settings as settings_mod

    monkeypatch.setattr(server_mod, "_get_db", lambda: test_db)
    monkeypatch.setattr(settings_mod, "embedding_dimensions", 1536)

    ran = {"called": False}

    def _noop_run(*args, **kwargs):
        ran["called"] = True

    monkeypatch.setattr(server_mod.mcp, "run", _noop_run)

    runner = CliRunner()
    result = runner.invoke(cli, ["serve"])

    assert result.exit_code == 0, result.output
    assert ran["called"] is True


def test_serve_proceeds_on_empty_collection(tmp_path: Path, monkeypatch) -> None:
    """An empty collection has no locked dim; the guard must not block startup."""
    chroma_path = tmp_path / "chromadb"
    test_db = VectorDB(path=str(chroma_path))
    assert test_db.collection_dimension() is None

    from nt_mcp import server as server_mod
    from nt_mcp.config import settings as settings_mod

    monkeypatch.setattr(server_mod, "_get_db", lambda: test_db)
    monkeypatch.setattr(settings_mod, "embedding_dimensions", 1536)

    ran = {"called": False}

    def _noop_run(*args, **kwargs):
        ran["called"] = True

    monkeypatch.setattr(server_mod.mcp, "run", _noop_run)

    runner = CliRunner()
    result = runner.invoke(cli, ["serve"])

    assert result.exit_code == 0, result.output
    assert ran["called"] is True
