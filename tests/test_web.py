"""Tests for landing-page distribution helpers."""

from __future__ import annotations

import io
import tarfile

from nt_mcp.web import build_plugin_archive, install_script, landing_html


def test_landing_mentions_mcp_endpoint() -> None:
    html = landing_html("https://example.test")
    assert "https://example.test/mcp" in html
    assert "disting-nt-toolkit" in html
    assert "npx skills add thorinside/nt_mcp --skill disting-nt-cpp-plugin-writer" in html


def test_install_script_uses_base_url() -> None:
    script = install_script("https://example.test/")
    assert "https://example.test" in script
    assert "/skills/disting-nt-toolkit.tar.gz" in script
    assert "claude plugin marketplace add thorinside/nt_mcp --sparse .claude-plugin claude-plugin" in script
    assert 'claude plugin install "disting-nt-toolkit@nt-mcp"' in script
    assert 'claude mcp add --transport http --scope user nt-mcp "$BASE_URL/mcp"' in script


def test_plugin_archive_contains_manifest_and_skills() -> None:
    archive_bytes = build_plugin_archive()
    with tarfile.open(fileobj=io.BytesIO(archive_bytes), mode="r:gz") as archive:
        names = set(archive.getnames())
        memory = archive.extractfile('disting-nt-toolkit/skills/disting-nt-cpp-plugin-writer/memory-budgeting.md').read().decode()
        skill = archive.extractfile('disting-nt-toolkit/skills/disting-nt-cpp-plugin-writer/SKILL.md').read().decode()
        assert '_NT_DRAM_SECTION' in memory and '.text.nt_dram' in memory
        assert '_NT_DRAM_SECTION' in skill
        assert 'R_ARM_GOT_BREL' in memory and 'R_ARM_ABS32' in memory
        assert 'R_ARM_GOT_BREL' in skill

    assert "disting-nt-toolkit/.claude-plugin/plugin.json" in names
    assert "disting-nt-toolkit/.mcp.json" in names
    assert "disting-nt-toolkit/skills/disting-nt-cpp-plugin-writer/SKILL.md" in names
    assert "disting-nt-toolkit/skills/disting-nt-cpp-plugin-writer/memory-budgeting.md" in names
    assert "disting-nt-toolkit/skills/disting-nt-cpp-plugin-writer/production-workflow.md" in names
    assert "disting-nt-toolkit/skills/disting-nt-cpp-plugin-writer/polyphonic-cv-gate.md" in names
    assert "disting-nt-toolkit/skills/disting-nt-cpp-plugin-writer/templates/release.yaml" in names
    assert "disting-nt-toolkit/skills/disting-nt-lua-scripter/SKILL.md" in names
    assert "disting-nt-toolkit/commands/disting-plugin.md" in names
