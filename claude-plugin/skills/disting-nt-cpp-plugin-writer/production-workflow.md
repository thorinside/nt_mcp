# Production workflow for disting NT C++ plugins

Use this workflow for both new plugins and changes to released plugins. It separates implementation evidence from release evidence so that a successful local build is never mistaken for a successful player release.

## 1. Establish the release baseline

Before editing:

```bash
git status --short --branch
git submodule status
git log -5 --oneline
```

Record:

- the current release/tag and intended version change;
- the pinned `distingNT_API` commit and the API version returned by `pluginEntry()`;
- the minimum firmware claimed in the README;
- current parameter indices, specification indices, factory GUID, and preset serialization format;
- current build, test, static-analysis, packaging, and release commands;
- which behaviors have native, nt_emu, and physical-hardware evidence.

Do not update the API submodule casually during feature work. Review upstream API changes and compatibility separately.

## 2. Write observable contracts

Describe the behavior a player can observe before choosing implementation details. An instrument contract normally includes:

- maximum voices and exact ownership of each voice slot;
- MIDI channel filtering, duplicate-note policy, sustain behavior, reuse order, and stealing order;
- gate rise/fall thresholds and whether held gates react to configuration changes;
- pitch conversion, transpose/offset order, clamp range, and Nyquist protection;
- sample-and-hold capture timing;
- behavior on voice-count decreases, routing changes, retrigger during Release, and panic;
- whether an output limiter affects the plugin contribution or the final shared bus;
- defaults that keep an existing preset silent, MIDI-only, or backwards-compatible.

Turn these contracts into tests. Do not let an implementation accident become the specification.

## 3. Prefer the smallest useful control surface

Add a dedicated input when the signal needs audio-rate processing or independent per-voice timing. Examples include an audio input, a gate edge, or one pitch CV per voice.

For ordinary parameter modulation—tone, motion, resonance, envelope times, macro controls—prefer the disting NT host mapping system. Extra raw CV parameters:

- consume UI and routing space;
- expand the preset compatibility surface;
- duplicate host functionality;
- create more bus-validation and documentation work.

Derived buses are different: if `Gate input` plus `Count` implies pitch buses, expose the gate and count parameters and declare every implied pitch bus to the host. Do not add one visible pitch-input parameter per voice merely to make the routing explicit.

## 4. Preserve preset compatibility

Released parameter and specification ordering is persistent data.

- Append new parameters to the underlying parameter array.
- Put appended parameters on the semantically correct page by referencing their indices from that page's array.
- Do not insert a parameter into the middle merely to make the source declaration resemble the UI.
- Keep defaults compatible. A new CV/gate system should commonly default to `None`/count zero so an old MIDI preset continues to behave as MIDI-only.
- If serialization changes, support old data or explicitly version and migrate it.
- Add tests for factory defaults, parameter indices, page membership, and old-preset construction.

## 5. Implement real-time state transitions deliberately

Clicks usually come from discontinuities in state, not from the nominal DSP formula.

### Voice stealing

Do not immediately reset an audible oscillator, filter, and envelope for a new note. Queue the pending note, apply a short fixed safety fade to the old voice, then reset and start the new state when the fade completes. A useful deterministic reuse order is:

1. silent/free voice;
2. oldest key-up voice already in Release;
3. oldest sustain-held voice;
4. oldest physically held voice.

The safety fade is not the player's Release parameter. Keep those concepts and documentation separate.

### Retrigger during an audible release tail

If the same logical voice is gated again while its Release tail remains audible, resume it in place:

- update or capture pitch according to tracking/S&H mode;
- set the gate state and cancel any safety fade;
- do not reset phase, filter history, or envelope output to zero.

This avoids both a discontinuity and an artificial delay. Test tracked and sample-and-hold paths.

### Reconfiguration

When a voice count or routing parameter removes or reassigns a sounding slot, fade it over a short fixed interval before clearing it. When count increases under an already-high gate, wait for a fresh rising edge; otherwise editing a setup parameter unexpectedly sounds new notes.

When partition boundaries move, retain the same logical voices where possible. Never reinterpret a sounding state as a different gate group or MIDI owner without a safe transition.

## 6. Verification layers

### Native behavior tests

Prefer a deterministic test binary over relying exclusively on audio listening. Useful cases include:

- factory/specification/default/page layout;
- bus-number conversion and highest legal derived bus;
- V/Oct anchors and octave ratios across positive and negative voltages;
- semitone and octave offsets;
- gate hysteresis and no retrigger in the dead band;
- tracking versus sample-and-hold pitch;
- count increase under high gate and count decrease during a note;
- non-overlapping group partitions and MIDI-only remainder;
- MIDI allocation/stealing/sustain/duplicate-note behavior;
- retrigger continuity and maximum sample-to-sample discontinuity;
- panic from realtime Stop/System Reset and CC 120/123;
- release completion, silence, finite output, and worst-case polyphony.

### Compiler and analysis

Run the strictest supported warnings. Then run relevant static analysis with the real includes and defines. Review findings manually; embedded false positives exist, but unexplained findings are not a release state.

### ARM artifact inspection

At minimum:

```bash
make clean
make hardware inspect
arm-none-eabi-size -A plugins/my_plugin.o
arm-none-eabi-nm -S --size-sort -C plugins/my_plugin.o
```

Confirm:

- ELF32, little-endian, ARM;
- type `REL` (relocatable), not an executable/shared desktop binary;
- global `pluginEntry` is defined;
- the undefined-symbol set contains only host/runtime symbols understood by the module;
- sections and requested SRAM/DRAM/DTC/ITC are plausible for the target firmware;
- hardware compilation includes `-fPIC`.

Do not use a stale fixed byte limit as the release decision. Firmware 1.16 increased available plugin program memory; inspect the target firmware and the actual object.

### nt_emu and physical hardware

Use nt_emu for fast routing, UI, and interactive behavior checks. Use the physical module for release-critical timing, loading, MIDI/CV routing, and sound checks when available. Report these separately:

- native tests: pass/fail;
- ARM inspection: pass/fail;
- nt_emu: what was exercised;
- hardware: what was exercised by whom.

“Build passed” is not “hardware tested.” “Ready” is not proof that MIDI or CV reached the plugin.

## 7. Documentation follows development

Update documentation in the same change that introduces or alters behavior. The player guide should state:

- what the plugin is for;
- minimum compatible firmware and why;
- installation path `/programs/plug-ins/<plugin>.o` and scan/load behavior;
- every control's default, range, units, and interaction with other controls;
- exact gate/CV bus derivation and ownership;
- S&H behavior, pitch anchor, transpose/offset order, and panic behavior;
- output/Add-mode behavior and any limiting;
- practical patches and troubleshooting.

Keep `ntpush`, compiler setup, tests, and release commands out of the public player guide. Put those in contributor/developer documentation.

## 8. Fact-check gate

Perform this after code and docs have converged, before tagging.

### Build a claim inventory

Search every player-visible document and release note for:

- versions, dates, bus counts, limits, ranges, defaults, thresholds, units, paths, MIDI messages, and file names;
- words such as “all,” “always,” “never,” “only,” “exact,” and “supports”;
- claims about compatibility, voice behavior, voltage/frequency, and release artifacts.

### Classify each claim

| Claim type | Source of truth |
| --- | --- |
| parameter name/index/default/range/page | parameter definitions plus tests |
| gate, allocation, S&H, panic, click behavior | implementation plus behavioral tests |
| DSP formula or pitch anchor | implementation plus numeric tests |
| archive name/layout/symbols | workflow plus downloaded release artifact |
| API/firmware/bus count/install behavior | official Expert Sleepers API, firmware notes, and matching manual |
| supported platforms/tool versions | current primary vendor documentation or CI evidence |

Fix the code, test, or documentation when they disagree—do not simply pick the easiest text to change.

### High-risk wording checks

- “MIDI all stop” is ambiguous. Name the actual consumed messages.
- “C3/C4” is convention-dependent. State MIDI note and frequency.
- “limited to ±5 V” must say whether the plugin contribution or the final Add-mode bus is limited.
- “all MIDI” must say whether it means channel voice, channel mode, realtime, or system messages.
- “release fade” must distinguish the envelope Release control from an internal de-click fade.
- “N CV inputs” must say whether `N` counts the gate bus, pitch buses, or both.

Optionally keep `docs/FACT_CHECK.md` as a dated audit record with the release commit, primary sources, checked claims, and any accepted uncertainty.

## 9. Release gate

Before asking for approval to tag:

- [ ] intended version bump matches the change;
- [ ] working tree is clean except for the reviewed release changes;
- [ ] API/firmware minimum is verified from primary sources;
- [ ] native tests pass;
- [ ] static analysis is clean or findings are justified;
- [ ] hardware build and object inspection pass;
- [ ] docs and fact-check are current for the release commit;
- [ ] release workflow syntax and placeholders are verified;
- [ ] local archive has exactly `programs/plug-ins/<plugin>.o`;
- [ ] live testing evidence and its limits are stated;
- [ ] explicit production-release approval has been obtained.

Then commit and push the release commit, create the annotated or lightweight tag according to the repository convention, and push that tag.

## 10. Verify the published release

Do not stop at a green local build or a pushed tag.

1. Watch the GitHub Actions run to success or capture the exact failure.
2. Verify the GitHub Release exists for the intended tag and commit.
3. Download the release archive into a fresh temporary directory.
4. Record a SHA-256 digest.
5. List the archive and reject extra nesting or missing SD-card directories.
6. Extract and inspect the shipped `.o` with `readelf`/`nm`, including `pluginEntry`.
7. Compare the shipped object digest with the workflow artifact or locally reproduced build when reproducibility is expected.
8. Report automated evidence separately from the player's physical-module test.

For a documentation-only follow-up, update, verify, commit, and push the docs. Do not create a new version tag unless the project explicitly wants one.

## Primary sources to re-check at release time

- [Official disting NT C++ API](https://github.com/expertsleepersltd/distingNT_API)
- [Official firmware updates](https://www.expert-sleepers.co.uk/distingNTfirmwareupdates.html)
- The user manual linked beside the target firmware on the firmware page

As of the verified 2026-08 baseline, API v13 declares 12 input, 8 output, and 44 aux buses, and firmware 1.15 introduced API v13. These facts are deliberately dated so a future release agent knows to re-check them.
