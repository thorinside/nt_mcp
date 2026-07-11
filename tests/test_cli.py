"""Tests for the CLI entry points."""

from __future__ import annotations

from click.testing import CliRunner

from nt_mcp.cli import cli


def test_serve_starts_without_an_embedding_configuration(monkeypatch) -> None:
    from nt_mcp import server as server_mod

    ran = {"called": False}

    def _noop_run(*args, **kwargs):
        ran["called"] = True

    monkeypatch.setattr(server_mod.mcp, "run", _noop_run)

    result = CliRunner().invoke(cli, ["serve"])

    assert result.exit_code == 0, result.output
    assert ran["called"] is True
