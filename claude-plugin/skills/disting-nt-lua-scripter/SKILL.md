---
name: disting-nt-lua-scripter
description: Writes Lua 5.4.6 scripts for the Disting NT Eurorack module to process CV signals, gates, and triggers at 1000Hz. Use when working with Disting NT scripting, Lua control programs, Eurorack module programming, or CV/gate processing.
---

<objective>
Writes Lua 5.4.6 scripts for the Expert Sleepers Disting NT Eurorack module. Scripts process CV, gates, and triggers at 1000Hz control resolution, support MIDI I/O, custom 256x64 display rendering at 30fps, and state serialization to presets.

Disting NT Lua scripts run at control resolution (not audio rate). The `step` function executes at 1000Hz, `gate` and `trigger` functions respond to input events, and the `draw` function renders at 30fps.
</objective>

<quick_start>
Basic LFO script generating square and triangle waves:

```lua
return {
    name = 'LFO',
    author = 'Expert Sleepers Ltd',

    init = function(self)
        self.t = 0.0
        return {
            inputs = 1,
            outputs = { kStepped, kLinear }
        }
    end,

    step = function(self, dt, inputs)
        local f = 1 + inputs[1]
        self.t = (self.t + dt * f) % 1.0
        local sqr = self.t > 0.5 and 5.0 or -5.0
        local tri = 20 * math.min(self.t, 1 - self.t) - 5
        return { sqr, tri }
    end
}
```

The `step` function runs at 1000Hz. Input 1 modulates frequency. Output 1 is square wave (stepped), output 2 is triangle wave (linear interpolated).

All scripts must return a table with:
- `name` and `author` fields
- `init(self)` function that returns configuration
- `step(self, dt, inputs)` function that returns output voltages

Optional callbacks: `trigger`, `gate`, `draw`, `ui`, `serialise`, `midiMessage`
</quick_start>

<reference_guides>
**Complete API reference**: [reference.md](reference.md) - Callbacks, parameters, drawing API, MIDI, serialization, best practices (878 lines)
**Working examples**: [examples.md](examples.md) - LFO, ADSR, shift register, bouncy ball implementations (531 lines)
**Starter template**: [templates/template.lua](templates/template.lua) - Annotated template with all optional callbacks (226 lines)
</reference_guides>

<success_criteria>
Script successfully:
- Loads without Lua syntax errors
- Processes inputs at 1000Hz via step/trigger/gate callbacks
- Returns correct voltage ranges (typically -10V to +10V)
- Draws custom UI at 30fps if draw() implemented
- Serializes state correctly if serialise() implemented
- Uses pre-allocated tables to avoid garbage collection during step()
- Handles MIDI messages correctly if midiMessage() implemented
</success_criteria>
