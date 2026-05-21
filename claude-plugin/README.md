# Disting NT Toolkit for Claude Code

Claude Code plugin for Expert Sleepers disting NT development.

## What it includes

- `disting-nt-cpp-plugin-writer` — C++ plugin development skill with API v13 notes, DSP patterns, templates, MIDI, custom UI, and testing guidance.
- `disting-nt-lua-scripter` — Lua 5.4.6 control script skill for CV, gate, trigger, and modulation workflows.
- `/disting-plugin` — interactive wizard for creating or maintaining C++ disting NT plugins.

## Install from this marketplace repo

After this repository is public, install the plugin and hosted MCP from a shell:

```bash
claude plugin marketplace add thorinside/nt_mcp --sparse .claude-plugin claude-plugin
claude plugin install disting-nt-toolkit@nt-mcp
claude mcp add --transport http --scope user nt-mcp https://nt-mcp.fly.dev/mcp
```

If the repo is published under another GitHub owner/name, replace `thorinside/nt_mcp` with that repository.

## Direct install from the nt-mcp site

```bash
curl -fsSL https://nt-mcp.fly.dev/install.sh | bash
```

## Use with the MCP server

This plugin pairs well with the hosted MCP server:

```json
{
  "mcpServers": {
    "nt-mcp": {
      "type": "http",
      "url": "https://nt-mcp.fly.dev/mcp"
    }
  }
}
```

Ask Claude things like:

- "Create a simple disting NT waveshaper plugin."
- "Search community Disting NT plugins for wavetable interpolation."
- "Write a Disting NT Lua script that converts gates into clocked modulation."

## License

MIT
