---
description: Interactive wizard for creating or maintaining distingNT C++ plugins
arguments:
  - name: mode
    description: "Optional: 'new' to create plugin, 'maintain' to work on existing, or omit for menu"
    required: false
---

# DistingNT Plugin Development Wizard

<objective>
Guide the user through creating a new distingNT C++ plugin or loading context for maintaining an existing one.
</objective>

<context>
First, load the disting-nt-cpp-plugin-writer skill for full API reference:
</context>

<instructions>
## Step 1: Determine Mode

If `$ARGUMENTS` is provided:
- If "new" or "create": Go to Step 2 (New Plugin Wizard)
- If "maintain" or "existing": Go to Step 3 (Maintenance Mode)

Otherwise, present this menu using AskUserQuestion:

**What would you like to do?**
1. **Create new plugin** - Interactive wizard to scaffold a new distingNT plugin
2. **Maintain existing plugin** - Load context for working on an existing plugin

## Step 2: New Plugin Wizard

### 2a: Choose Complexity

Ask the user:
**What type of plugin wizard do you want?**
1. **Simple (Quick)** - Basic effect or generator, mono I/O, minimal features
2. **Advanced (Full)** - Multi-channel, MIDI, custom UI, specifications, the works

### 2b: Gather Basic Information

For BOTH simple and advanced:

```
Plugin name: [e.g., "Resonant Filter", "Dual VCO"]
Brief description: [one line]
Developer initials: [2 chars, e.g., "Ns" for nealsanche]
Plugin code: [2 chars, e.g., "Rf" for Resonant Filter]
Target directory: [where to create the plugin files]
```

### 2c: Simple Wizard Questions

For simple plugins, ask:

```
Plugin type: [Effect | Instrument | Utility]
Number of audio inputs: [1-4]
Number of audio outputs: [1-4]
Number of custom parameters: [0-10]
```

For each custom parameter:
```
Parameter name:
Type: [Percent | dB | Hz | Enum | Semitones | ms | Generic]
Range: [min-max]
Default:
(If Enum) Options: [comma-separated]
```

### 2d: Advanced Wizard Questions

For advanced plugins, ask ALL of the simple questions PLUS:

```
--- Multi-Channel ---
Use specifications for variable channels? [yes/no]
If yes, min/max channels: [1-16]

--- MIDI ---
Handle MIDI note messages? [yes/no]
Handle MIDI CC messages? [yes/no]
Handle MIDI realtime (clock/start/stop)? [yes/no]
Handle MIDI SysEx? [yes/no]

--- Display ---
Custom drawing? [yes/no]
If yes, what to display: [meters/waveform/text/custom graphics]

--- Custom UI ---
Custom pot/button handling? [yes/no]
If yes, which controls: [pot L/C/R, encoder L/R, buttons 1-4]

--- Memory ---
Need large delay buffers? [yes/no]
If yes, approximate size in KB:

--- State ---
Need JSON serialization for presets? [yes/no]
```

### 2e: Generate Plugin

Based on responses:

1. Read the appropriate template:
   - Simple: `${CLAUDE_PLUGIN_ROOT}/skills/disting-nt-cpp-plugin-writer/templates/simple-plugin.cpp`
   - Advanced: `${CLAUDE_PLUGIN_ROOT}/skills/disting-nt-cpp-plugin-writer/templates/advanced-plugin.cpp`

2. Generate customized code:
   - Replace `_pluginNameAlgorithm` with proper name (e.g., `_resonantFilterAlgorithm`)
   - Set GUID using NT_MULTICHAR with developer initials + plugin code
   - Set name and description
   - Generate parameter definitions based on user input
   - Generate parameter pages
   - Add/remove optional features (MIDI, custom UI, etc.)
   - Update calculateRequirements() with correct memory sizes

3. Generate Makefile if needed (copy from templates)

4. Create an MIT LICENSE file in the target directory:
   - Copyright holder: Neal Sanche
   - Use the current year
   - Standard MIT license text

5. Create files in target directory

6. Provide next steps:
   - How to build for testing (`make test`)
   - How to build for hardware (`make hardware`)
   - Link to testing.md for nt_emu workflow
   - Note that the MIT LICENSE has been included

## Step 3: Maintenance Mode

Ask the user:
```
Path to existing plugin directory or .cpp file:
```

Then:
1. Read the plugin source file(s)
2. Identify current features (MIDI, custom UI, specifications, etc.)
3. Load the skill context by invoking: `skill: "disting-nt-cpp-plugin-writer"`
4. Summarize what the plugin does
5. Ask what the user wants to work on

Offer common maintenance tasks:
- Add a new parameter
- Add MIDI handling
- Add custom drawing
- Add custom UI controls
- Fix a bug (describe the issue)
- Optimize performance
- Add JSON serialization

</instructions>

<templates>
Templates are located at:
- Simple: `${CLAUDE_PLUGIN_ROOT}/skills/disting-nt-cpp-plugin-writer/templates/simple-plugin.cpp`
- Advanced: `${CLAUDE_PLUGIN_ROOT}/skills/disting-nt-cpp-plugin-writer/templates/advanced-plugin.cpp`
- Makefile: `${CLAUDE_PLUGIN_ROOT}/skills/disting-nt-cpp-plugin-writer/templates/Makefile`
</templates>

<reference>
Full API documentation is in the skill:
- API Reference: `${CLAUDE_PLUGIN_ROOT}/skills/disting-nt-cpp-plugin-writer/reference.md`
- Examples: `${CLAUDE_PLUGIN_ROOT}/skills/disting-nt-cpp-plugin-writer/examples.md`
- Testing: `${CLAUDE_PLUGIN_ROOT}/skills/disting-nt-cpp-plugin-writer/testing.md`
- GUID Convention: `${CLAUDE_PLUGIN_ROOT}/skills/disting-nt-cpp-plugin-writer/GUID-CONVENTION.md`
</reference>

<success_criteria>
- New plugin compiles without errors
- All user-specified features are included
- GUID follows convention (developer initials + plugin code)
- Parameter definitions are correct
- Memory requirements are properly calculated
- User receives clear next steps for building/testing
</success_criteria>
