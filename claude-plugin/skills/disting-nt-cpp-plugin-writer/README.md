# Disting NT C++ Plugin Writer

A reusable agent skill for building, testing, documenting, and releasing Expert Sleepers disting NT C++ plugins.

The current verified baseline is API v13 with 64 logical buses (12 input, 8 output, 44 aux). Release work must re-check the pinned API and target firmware against official sources rather than treating that statement as timeless.

## What is included

- `SKILL.md` — operating instructions and release success criteria
- `production-workflow.md` — behavior contracts, preset compatibility, testing, documentation fact-check, release gate, and post-publish verification
- `polyphonic-cv-gate.md` — multiple gate groups, consecutive pitch buses, fixed voice ownership, S&H, V/Oct, MIDI coexistence, panic, and de-click transitions
- `reference.md` — API v13 callback and data-structure reference
- `examples.md` — DSP and API patterns
- `quick-start.md` — setup and first build
- `testing.md` — native, nt_emu, CI, and hardware test guidance
- `GUID-CONVENTION.md` — GUID allocation guidance
- `templates/` — simple/advanced source templates, Makefile, and release workflow

## Install with the Skills CLI

Install only this skill from GitHub:

```bash
npx skills add thorinside/nt_mcp --skill disting-nt-cpp-plugin-writer
```

Use the CLI's `--global`, `--agent`, `--copy`, and `--yes` options when you want a non-interactive, agent-specific global installation.

## Claude Code plugin installation

The same skill is included in the complete Disting NT Toolkit:

```bash
claude plugin marketplace add thorinside/nt_mcp --sparse .claude-plugin claude-plugin
claude plugin install disting-nt-toolkit@nt-mcp
```

## Core design guidance

- Keep the control surface small: gate/pitch deserve explicit per-voice routing; ordinary parameter modulation should use host mappings.
- Preserve released parameter indices by appending new parameters, then place them on the correct UI page through page index arrays.
- For poly CV, derive pitch bus `i` as `gateBus + i + 1` in one-based host numbering and declare the same derived routing to the host.
- Partition fixed voice memory by CV group, leaving only the unreserved suffix for MIDI.
- Separate logical retrigger from voice reassignment: retrigger Release tails in place; fade before stealing or reconfiguring a sounding slot.
- Reset all owned musical/controller state on promised panic messages and require fresh CV edges after panic.
- Update player docs with the behavior, then fact-check numeric/behavioral claims against code/tests and platform claims against primary sources before release.
- Verify the published archive and shipped ARM object after GitHub Actions completes.

## Release template

`templates/release.yaml` provides:

- manual build dispatch and tag-triggered release;
- Ubuntu ARM toolchain installation;
- recursive submodule checkout;
- hardware build and object inspection;
- exact `programs/plug-ins/<plugin>.o` archive layout;
- downloadable workflow artifact;
- GitHub Release creation only for `v*` tags.

Replace every `my_plugin` placeholder with the Makefile `PLUGIN_NAME`, validate the YAML, and test the workflow before the first production tag.

## Primary sources

- [Official disting NT C++ API](https://github.com/expertsleepersltd/distingNT_API)
- [Official firmware updates and matching manuals](https://www.expert-sleepers.co.uk/distingNTfirmwareupdates.html)

## License

MIT
