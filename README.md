# nt-mcp

Disting NT community code-search MCP server. It uses a local SQLite FTS5 index
with BM25 ranking, so searching and rebuilding require no embedding API or API key.

## Hosted server

- Landing page: https://nt-mcp.fly.dev
- MCP endpoint: https://nt-mcp.fly.dev/mcp
- Claude Code skills installer: `curl -fsSL https://nt-mcp.fly.dev/install.sh | bash`

## Claude Code plugin packaging

This repo includes a distributable Claude Code plugin in `claude-plugin/` and a marketplace manifest in `.claude-plugin/marketplace.json`.

Users can install the skills and MCP from the public repository with:

```bash
claude plugin marketplace add thorinside/nt_mcp --sparse .claude-plugin claude-plugin
claude plugin install disting-nt-toolkit@nt-mcp
claude mcp add --transport http --scope user nt-mcp https://nt-mcp.fly.dev/mcp
```

If the GitHub repo lives under another owner/name, replace `thorinside/nt_mcp`.

## Install the agent skills with `npx skills`

Install the C++ plugin skill independently in Codex, Claude Code, or another supported agent:

```bash
npx skills add thorinside/nt_mcp --skill disting-nt-cpp-plugin-writer
```

The repository also contains `disting-nt-lua-scripter`; omit `--skill` to choose from all discovered skills.

## Local development

```bash
uv run nt-mcp serve --transport streamable-http
```

Then open http://127.0.0.1:8080/ and connect MCP clients to http://127.0.0.1:8080/mcp.
