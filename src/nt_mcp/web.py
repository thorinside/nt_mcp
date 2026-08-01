"""Public landing page and Claude Code plugin distribution helpers."""

from __future__ import annotations

import tarfile
from io import BytesIO
from pathlib import Path


PLUGIN_NAME = "disting-nt-toolkit"


def repository_root() -> Path:
    """Best-effort repository/application root lookup."""
    candidates = [
        Path.cwd(),
        Path(__file__).resolve().parents[2],
        Path("/app"),
    ]
    for candidate in candidates:
        if (candidate / "claude-plugin").is_dir():
            return candidate
    return Path.cwd()


def plugin_dir() -> Path:
    path = repository_root() / "claude-plugin"
    if not path.is_dir():
        raise FileNotFoundError("claude-plugin directory is not available in this deployment")
    return path


def build_plugin_archive() -> bytes:
    """Return a .tar.gz containing the Claude Code plugin under a stable folder."""
    root = plugin_dir()
    buffer = BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:gz") as archive:
        for path in sorted(root.rglob("*")):
            if _should_skip(path):
                continue
            archive.add(path, arcname=Path(PLUGIN_NAME) / path.relative_to(root), recursive=False)
    buffer.seek(0)
    return buffer.getvalue()


def _should_skip(path: Path) -> bool:
    parts = set(path.parts)
    return bool(parts & {"__pycache__", ".DS_Store"}) or path.suffix in {".pyc", ".pyo"}


def install_script(base_url: str) -> str:
    base_url = base_url.rstrip("/")
    return INSTALL_SCRIPT.replace("__BASE_URL__", base_url)


def landing_html(base_url: str) -> str:
    base_url = base_url.rstrip("/")
    return LANDING_HTML.replace("__BASE_URL__", base_url)


INSTALL_SCRIPT = r'''#!/usr/bin/env bash
set -euo pipefail

BASE_URL="${NT_MCP_URL:-__BASE_URL__}"
TMP_DIR=""
cleanup() {
  if [ -n "$TMP_DIR" ]; then
    rm -rf "$TMP_DIR"
  fi
}
trap cleanup EXIT

configure_mcp() {
  if claude mcp get nt-mcp >/dev/null 2>&1; then
    printf 'MCP server nt-mcp is already configured.\n'
  elif claude mcp add --transport http --scope user nt-mcp "$BASE_URL/mcp"; then
    printf 'Configured MCP server nt-mcp at %s/mcp.\n' "$BASE_URL"
  else
    printf 'Could not configure the MCP server automatically. Run:\n'
    printf '  claude mcp add --transport http --scope user nt-mcp %s/mcp\n' "$BASE_URL"
  fi
}

if command -v claude >/dev/null 2>&1; then
  if claude plugin marketplace add thorinside/nt_mcp --sparse .claude-plugin claude-plugin; then
    claude plugin marketplace update nt-mcp >/dev/null 2>&1 || true
    printf '\nRegistered Claude Code marketplace: thorinside/nt_mcp\n'
  else
    printf '\nClaude plugin marketplace registration failed; falling back to direct skill copy.\n'
  fi

  if claude plugin install "disting-nt-toolkit@nt-mcp" || claude plugin enable "disting-nt-toolkit@nt-mcp"; then
    claude plugin update --scope user disting-nt-toolkit >/dev/null 2>&1 || true
    configure_mcp
    printf '\nInstalled Disting NT Toolkit through Claude Code plugin manager.\n'
    printf 'Restart Claude Code if the new skills do not appear immediately.\n'
    exit 0
  fi
  printf '\nClaude plugin manager install failed; falling back to direct skill copy.\n'
fi

TMP_DIR="$(mktemp -d)"
printf 'Downloading Disting NT Toolkit from %s\n' "$BASE_URL"
curl -fsSL "$BASE_URL/skills/disting-nt-toolkit.tar.gz" -o "$TMP_DIR/disting-nt-toolkit.tar.gz"
tar -xzf "$TMP_DIR/disting-nt-toolkit.tar.gz" -C "$TMP_DIR"
PLUGIN_DIR="$TMP_DIR/disting-nt-toolkit"

mkdir -p "$HOME/.claude/skills" "$HOME/.claude/commands"
cp -R "$PLUGIN_DIR/skills/"* "$HOME/.claude/skills/"
if [ -f "$PLUGIN_DIR/commands/disting-plugin.md" ]; then
  sed "s#\${CLAUDE_PLUGIN_ROOT}/skills#$HOME/.claude/skills#g" \
    "$PLUGIN_DIR/commands/disting-plugin.md" > "$HOME/.claude/commands/disting-plugin.md"
fi

if command -v claude >/dev/null 2>&1; then
  configure_mcp
fi

printf '\nInstalled skills directly into ~/.claude/skills and command into ~/.claude/commands.\n'
printf 'Restart Claude Code if the new skills do not appear immediately.\n'
'''


LANDING_HTML = r'''<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>nt-mcp — Disting NT Community Code Search</title>
  <meta name="description" content="Fast full-text search over community Expert Sleepers disting NT plugin code, plus Claude Code skills for building C++ plugins and Lua scripts." />
  <style>
    :root {
      --ink: #10110d;
      --paper: #f4efe2;
      --paper-2: #e8dec9;
      --panel: rgba(255, 250, 236, 0.78);
      --copper: #b45a2b;
      --hot: #ff4b1f;
      --acid: #c7ff44;
      --blue: #133d59;
      --muted: #656052;
      --line: rgba(16, 17, 13, 0.18);
      --shadow: 0 24px 80px rgba(30, 24, 13, 0.18);
    }
    * { box-sizing: border-box; }
    html { scroll-behavior: smooth; }
    body {
      margin: 0;
      color: var(--ink);
      background:
        radial-gradient(circle at 10% 0%, rgba(255, 75, 31, .18), transparent 24rem),
        radial-gradient(circle at 90% 12%, rgba(199, 255, 68, .22), transparent 20rem),
        linear-gradient(135deg, var(--paper), var(--paper-2));
      font-family: ui-serif, Georgia, Cambria, "Times New Roman", serif;
      line-height: 1.5;
      min-height: 100vh;
    }
    body::before {
      content: "";
      position: fixed;
      inset: 0;
      pointer-events: none;
      opacity: .28;
      background-image:
        linear-gradient(rgba(16,17,13,.05) 1px, transparent 1px),
        linear-gradient(90deg, rgba(16,17,13,.05) 1px, transparent 1px);
      background-size: 24px 24px;
      mask-image: linear-gradient(to bottom, black, transparent 75%);
    }
    a { color: inherit; text-decoration-thickness: .08em; text-underline-offset: .18em; }
    .shell { width: min(1160px, calc(100% - 32px)); margin: 0 auto; }
    header { padding: 28px 0 0; }
    nav {
      display: flex; justify-content: space-between; align-items: center; gap: 16px;
      border: 1px solid var(--line); border-radius: 999px; padding: 10px 12px 10px 18px;
      background: rgba(244, 239, 226, .62); backdrop-filter: blur(18px); box-shadow: 0 10px 40px rgba(35, 27, 12, .08);
    }
    .brand { display: flex; align-items: center; gap: 10px; font-weight: 900; letter-spacing: .08em; text-transform: uppercase; }
    .jack { width: 22px; height: 22px; border-radius: 50%; background: radial-gradient(circle, var(--ink) 0 32%, var(--acid) 33% 44%, var(--ink) 45% 52%, transparent 53%); border: 1px solid var(--ink); }
    .navlinks { display: flex; gap: 8px; flex-wrap: wrap; justify-content: flex-end; }
    .navlinks a, .pill {
      display: inline-flex; align-items: center; border: 1px solid var(--line); border-radius: 999px; padding: 8px 12px;
      background: rgba(255,255,255,.28); font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; font-size: 12px;
      text-decoration: none;
    }
    .hero { display: grid; grid-template-columns: 1.05fr .95fr; gap: 36px; align-items: center; padding: 70px 0 54px; }
    .kicker { color: var(--copper); font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; text-transform: uppercase; letter-spacing: .18em; font-size: 13px; font-weight: 800; }
    h1 { font-size: clamp(56px, 10vw, 132px); line-height: .82; margin: 14px 0 22px; letter-spacing: -.075em; max-width: 760px; }
    h1 span { color: var(--blue); font-style: italic; letter-spacing: -.09em; }
    .lede { font-size: clamp(20px, 2vw, 28px); max-width: 780px; color: #2d2a22; }
    .actions { display: flex; gap: 12px; flex-wrap: wrap; margin-top: 28px; }
    .button {
      border: 2px solid var(--ink); border-radius: 14px; padding: 14px 18px; font-weight: 900; text-decoration: none;
      background: var(--ink); color: var(--paper); box-shadow: 6px 6px 0 var(--hot); transform: translate(-3px, -3px); transition: .15s ease;
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    }
    .button:hover { transform: translate(0,0); box-shadow: 2px 2px 0 var(--hot); }
    .button.secondary { background: var(--paper); color: var(--ink); box-shadow: 6px 6px 0 var(--acid); }
    .module {
      position: relative; padding: 24px; border: 2px solid var(--ink); border-radius: 28px; background: linear-gradient(160deg, #27241d, #11120f); color: var(--paper);
      box-shadow: var(--shadow); min-height: 520px; overflow: hidden;
    }
    .module::before { content: ""; position: absolute; inset: 16px; border: 1px solid rgba(244,239,226,.24); border-radius: 20px; pointer-events: none; }
    .module h2 { margin: 8px 0 4px; font-size: 34px; line-height: 1; letter-spacing: -.04em; }
    .module p { color: rgba(244,239,226,.72); margin: 0 0 20px; }
    .jacks { display: grid; grid-template-columns: repeat(4, 1fr); gap: 18px; margin: 26px 0; }
    .socket { aspect-ratio: 1; border-radius: 50%; background: radial-gradient(circle, #070806 0 24%, #c8bea5 25% 39%, #060706 40% 48%, #2d2a22 49%); border: 2px solid rgba(244,239,226,.5); box-shadow: inset 0 0 18px #000, 0 8px 20px rgba(0,0,0,.25); }
    .meter { height: 12px; border-radius: 99px; background: linear-gradient(90deg, var(--acid) 0 62%, var(--hot) 62% 74%, rgba(244,239,226,.14) 74%); margin: 16px 0; box-shadow: 0 0 22px rgba(199,255,68,.25); }
    .screen { margin-top: 26px; border: 1px solid rgba(199,255,68,.45); border-radius: 14px; padding: 16px; background: #07100b; color: var(--acid); font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; font-size: 13px; min-height: 170px; }
    .screen div { margin: 5px 0; }
    section { padding: 34px 0; }
    .section-title { display:flex; align-items:end; justify-content:space-between; gap:18px; border-bottom:2px solid var(--ink); margin-bottom:20px; }
    .section-title h2 { font-size: clamp(34px, 5vw, 64px); line-height:.9; letter-spacing:-.055em; margin:0 0 12px; }
    .grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 18px; }
    .card { background: var(--panel); border: 1px solid var(--line); border-radius: 22px; padding: 22px; box-shadow: 0 14px 50px rgba(38,29,13,.08); backdrop-filter: blur(12px); }
    .card h3 { margin: 0 0 10px; font-size: 24px; line-height: 1.05; letter-spacing: -.03em; }
    .card p { color: var(--muted); margin: 0; }
    .code { position: relative; margin: 14px 0; border: 1px solid rgba(16,17,13,.28); border-radius: 18px; background: #10110d; color: #f8f1df; overflow: hidden; }
    .code pre { margin: 0; padding: 18px; overflow-x: auto; font-size: 13px; line-height: 1.55; font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; }
    .copy { position: absolute; top: 10px; right: 10px; border: 1px solid rgba(244,239,226,.3); color: var(--paper); background: rgba(244,239,226,.1); border-radius: 999px; padding: 6px 10px; cursor: pointer; }
    .split { display: grid; grid-template-columns: .85fr 1.15fr; gap: 22px; }
    .steps { counter-reset: step; display: grid; gap: 12px; }
    .step { counter-increment: step; display:grid; grid-template-columns: 42px 1fr; gap: 14px; align-items:start; padding: 18px; background: rgba(255,250,236,.62); border: 1px solid var(--line); border-radius: 18px; }
    .step::before { content: counter(step); width: 34px; height: 34px; display:grid; place-items:center; background: var(--hot); color: var(--paper); border-radius: 50%; font-weight:900; }
    .footer { padding: 50px 0 70px; color: var(--muted); font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; font-size: 13px; }
    @media (max-width: 860px) { .hero, .grid, .split { grid-template-columns: 1fr; } .module { min-height: auto; } nav { align-items:flex-start; border-radius:24px; flex-direction:column; } }
  </style>
</head>
<body>
  <header class="shell">
    <nav aria-label="primary">
      <div class="brand"><span class="jack"></span> nt-mcp</div>
      <div class="navlinks">
        <a href="#mcp">MCP</a><a href="#skills">Skills</a><a href="#install">Install</a><a href="/mcp">/mcp</a>
      </div>
    </nav>
  </header>

  <main class="shell">
    <section class="hero">
      <div>
        <div class="kicker">Expert Sleepers disting NT community memory</div>
        <h1>Patch cable for <span>code.</span></h1>
        <p class="lede">nt-mcp is a hosted Model Context Protocol server that lets Claude search real community Disting NT plugin code: DSP patterns, callbacks, API calls, Lua scripts, custom UI, MIDI, wavetable work, and more. Search runs on a local code-aware full-text index with no embedding API.</p>
        <div class="actions">
          <a class="button" href="#install">Install the Claude skills</a>
          <a class="button secondary" href="#mcp">Connect the MCP server</a>
        </div>
      </div>
      <aside class="module" aria-label="stylized eurorack module">
        <span class="pill">HTTPS / Streamable MCP</span>
        <h2>Disting NT<br/>Community Search</h2>
        <p>Fast, ranked full-text search over indexed community plugins.</p>
        <div class="jacks"><div class="socket"></div><div class="socket"></div><div class="socket"></div><div class="socket"></div></div>
        <div class="meter"></div>
        <div class="screen" aria-label="server capabilities">
          <div>&gt; search_plugins("wavetable morphing")</div>
          <div>&gt; get_implementation(chunk_id)</div>
          <div>&gt; list_patterns("midi_handling")</div>
          <div>&gt; skill: disting-nt-cpp-plugin-writer</div>
          <div>&gt; skill: disting-nt-lua-scripter</div>
        </div>
      </aside>
    </section>

    <section id="mcp">
      <div class="section-title"><h2>What the MCP server does</h2><span class="pill">__BASE_URL__/mcp</span></div>
      <div class="grid">
        <article class="card"><h3>Search by intent</h3><p>Ask for “clocked delay”, “custom drawing”, or “MIDI realtime” and get targeted chunks instead of full-file noise.</p></article>
        <article class="card"><h3>Open exact implementations</h3><p>Use returned chunk IDs to pull source with surrounding context and GitHub links.</p></article>
        <article class="card"><h3>Browse patterns</h3><p>Inspect common Disting NT idioms: callbacks, parameters, audio routing, CV processing, oscillators, filters, delays, and UI.</p></article>
      </div>
      <div class="code"><button class="copy">copy</button><pre><code>{
  "mcpServers": {
    "nt-mcp": {
      "url": "__BASE_URL__/mcp"
    }
  }
}</code></pre></div>
    </section>

    <section id="skills">
      <div class="section-title"><h2>Disting NT agent skills</h2><span class="pill">disting-nt-toolkit</span></div>
      <div class="grid">
        <article class="card"><h3>C++ plugin writer</h3><p>API v13 guidance, polyphonic CV/gate ownership, click-safe voice transitions, player-doc fact checking, ARM inspection, and verified release workflows.</p></article>
        <article class="card"><h3>Lua scripter</h3><p>Lua 5.4.6 control scripts for CV, gates, triggers, modulation, and practical 1000Hz Disting NT scripting patterns.</p></article>
        <article class="card"><h3>/disting-plugin wizard</h3><p>An interactive Claude Code command that scaffolds or maintains C++ plugins using the bundled templates.</p></article>
      </div>
    </section>

    <section id="install">
      <div class="section-title"><h2>Install and distribute</h2><span class="pill">plugin + marketplace ready</span></div>
      <div class="split">
        <div class="steps">
          <div class="step"><div><strong>Quick install from this site</strong><br/>Downloads the packaged plugin and installs it through Claude Code’s plugin manager when available.</div></div>
          <div class="step"><div><strong>Skills CLI</strong><br/>Install an individual skill from GitHub into Codex, Claude Code, or another supported agent.</div></div>
          <div class="step"><div><strong>Public repo path</strong><br/>This repository is a Claude Code marketplace that users can add directly.</div></div>
          <div class="step"><div><strong>Use both together</strong><br/>Install the skills, add the MCP server, then ask Claude to search examples while generating your plugin.</div></div>
        </div>
        <div>
          <div class="code"><button class="copy">copy</button><pre><code>npx skills add thorinside/nt_mcp --skill disting-nt-cpp-plugin-writer</code></pre></div>
          <div class="code"><button class="copy">copy</button><pre><code>curl -fsSL __BASE_URL__/install.sh | bash</code></pre></div>
          <div class="code"><button class="copy">copy</button><pre><code>claude plugin marketplace add thorinside/nt_mcp --sparse .claude-plugin claude-plugin
claude plugin install disting-nt-toolkit@nt-mcp
claude mcp add --transport http --scope user nt-mcp __BASE_URL__/mcp</code></pre></div>
          <div class="code"><button class="copy">copy</button><pre><code>curl -LO __BASE_URL__/skills/disting-nt-toolkit.tar.gz
tar -xzf disting-nt-toolkit.tar.gz
claude plugin validate disting-nt-toolkit</code></pre></div>
        </div>
      </div>
    </section>
  </main>

  <footer class="shell footer">
    nt-mcp runs on Fly.io. Built for Disting NT developers who would rather listen to oscillators than grep callback names.
  </footer>
  <script>
    document.querySelectorAll('.copy').forEach((button) => {
      button.addEventListener('click', async () => {
        const code = button.parentElement.querySelector('code').innerText;
        await navigator.clipboard.writeText(code);
        const old = button.innerText;
        button.innerText = 'copied';
        setTimeout(() => button.innerText = old, 900);
      });
    });
  </script>
</body>
</html>
'''
