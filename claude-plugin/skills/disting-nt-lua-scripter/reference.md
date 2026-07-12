<objective>
Disting NT Lua Scripting Manual v1.17 — Complete API Reference

Source: Expert Sleepers Disting NT Lua scripting manual v1.17
Bus architecture cross-check: Expert Sleepers Disting NT user manual v1.17
Last Updated: 2026-07-12
Lua Version: 5.4.6
</objective>

<environment>
<lua_version>
- Version: Lua 5.4.6
- Single Global Instance: All scripts share one Lua environment
- Global Variables: Accessible across all scripts (use with caution)
</lua_version>

<library_support>
```lua
require 'complex'
-- Search path: /programs/lua/?;/programs/lua/?.lua;/programs/lua/lib/?;/programs/lua/lib/?.lua
-- Recommended library location: /programs/lua/lib/
```
</library_support>

<display_specifications>
- Resolution: 256×64 pixels
- Origin: (0,0) at top left
- Colors: 16 shades (0=off, 15=fully lit)
</display_specifications>
</environment>

<script_structure>
<basic_anatomy>
```lua
-- Script Name (first comment line)
-- Description (second comment line, can use --[[ ]] for multi-line)

-- Local variables and functions (script-scoped)
local myState = 0

return {
    name = 'Script Name',
    author = 'Author Name',

    init = function(self)
        -- Initialize and return configuration
        return {
            inputs = 2,
            outputs = 2,
            parameters = { ... }
        }
    end,

    step = function(self, dt, inputs)
        -- Called every 1ms
        -- Return table of output voltages
        return { voltage1, voltage2 }
    end,

    -- Optional callbacks
    trigger = function(self, input) end,
    gate = function(self, input, rising) end,
    draw = function(self) end,
    ui = function(self) return false end,
    serialise = function(self) return {} end,
    midiMessage = function(self, message) end
}
```
</basic_anatomy>

<self_table>
The `self` table:
- Contains the returned table from script execution
- `self.author`, `self.name` accessible within functions
- `self.parameters` array (read-only, use setParameter to modify)
- `self.algorithmIndex` - algorithm index in preset (system-added)
- `self.parameterOffset` - offset for system parameters (system-added)
- `self.state` - loaded serialization data (available before init)
</self_table>
</script_structure>

<callbacks_reference>
<init_callback>
Called once when script is loaded.

Returns table with configuration:
```lua
return {
    inputs = 2,                    -- Integer or type array
    outputs = { kStepped, kLinear }, -- Integer or type array
    inputNames = { "Clock", "Reset" },  -- Optional
    outputNames = { "CV", "Gate" },     -- Optional
    parameters = { ... },          -- Optional parameter definitions
    midi = { ... }                 -- Optional MIDI configuration
}
```

Input/Output Ranges: 0-64 buses. Current hardware has 64 logical buses: 12
input, 8 output, and 44 aux. Bus-indexed APIs therefore use indices 0-63.

Important documentation discrepancy: the v1.17 Lua scripting booklet still
says 0-28 in this section. That sentence is stale relative to the current
firmware architecture documented in the v1.17 user manual. Do not reduce
current scripts or emulators to 28 buses based on that sentence.
</init_callback>

<step_callback>
Called every 1ms for audio/CV processing.

Parameters:
- `self` - script table
- `dt` - time delta in seconds (typically 0.001)
- `inputs` - 1-based array of bus voltages

Returns table of output voltages (sparse updates allowed):
```lua
-- Full update
return { 5.0, -2.5 }

-- Sparse update (only second output)
local outs = {}
outs[2] = voltage
return outs
```
</step_callback>

<trigger_callback>
Called when a trigger input fires (more efficient than polling in step).

Parameters:
- `self` - script table
- `input` - which input triggered (1-based index)

Returns: Table of output voltages (same as step)

Configuration in init:
```lua
inputs = { kTrigger, kTrigger }  -- Mark inputs as triggers
```
</trigger_callback>

<gate_callback>
Called when a gate input changes state.

Parameters:
- `self` - script table
- `input` - which input changed (1-based index)
- `rising` - `true` if gate opened, `false` if closed

Returns: Table of output voltages (same as step)

Configuration in init:
```lua
inputs = { kGate }  -- Mark input as gate
```
</gate_callback>

<draw_callback>
Called at 30fps for custom display rendering.

Parameters:
- `self` - script table

Returns:
- `false` or `nil` - Standard parameter line drawn at top
- `true` - Suppress standard parameter line

Important: Only call drawing functions from within `draw()`.
</draw_callback>

<ui_callback>
Determines whether to use custom UI.

Returns:
- `false` or `nil` - Use standard 3-pot UI
- `true` - Use custom UI handlers

Custom UI Handlers (when returning true):
```lua
-- Pot handlers
pot1Turn = function(self, x) end,  -- x in [0.0, 1.0]
pot2Turn = function(self, x) end,
pot3Turn = function(self, x) end,

-- Encoder handlers
encoder1Turn = function(self, dir) end,  -- dir: +1 or -1
encoder2Turn = function(self, dir) end,

-- Button handlers
pot3Push = function(self) end,
pot3Release = function(self) end,
encoder2Push = function(self) end,
encoder2Release = function(self) end,

-- Setup pots (return array of positions 0.0-1.0)
setupUi = function(self)
    return { 0.5, 0.3, 0.7 }  -- pot1, pot2, pot3 positions
end
```
</ui_callback>

<serialise_callback>
Saves custom state to preset files.

Returns: JSON-friendly table (numbers, strings, booleans, tables, arrays)

```lua
serialise = function(self)
    return {
        myValue = 42,
        myArray = { 1, 2, 3 },
        myObject = { x = 10, y = 20 }
    }
end
```

Loading: Serialized data available as `self.state` before `init()` is called.
</serialise_callback>

<midi_message_callback>
Called when MIDI message is received (requires MIDI configuration).

Parameters:
- `self` - script table
- `message` - array of MIDI bytes

Configuration in init:
```lua
midi = {
    channelParameter = 2,  -- Index of parameter for channel selection
    messages = { "note", "cc", "bend", "aftertouch", "poly pressure", "program change" }
}
```

Example:
```lua
midiMessage = function(self, message)
    if message[1] == 0x90 then  -- Note On
        local note = message[2]
        local velocity = message[3]
        -- Process...
    end
end
```
</midi_message_callback>
</callbacks_reference>

<input_output_configuration>
<input_types>
```lua
-- As integer (all CV inputs)
inputs = 4

-- As type array
inputs = { kCV, kTrigger, kGate, kCV }
```

Input Types:
- `kCV` - Standard CV input (polled in step)
- `kTrigger` - Trigger detection (calls trigger callback)
- `kGate` - Gate detection (calls gate callback)
</input_types>

<output_types>
```lua
-- As integer (all stepped outputs)
outputs = 2

-- As type array
outputs = { kStepped, kLinear }
```

Output Types:
- `kStepped` - Updates only on step() calls (gates, triggers)
- `kLinear` - Linearly interpolated between updates (smooth CV)
</output_types>

<custom_names>
```lua
return {
    inputs = { kCV, kTrigger, kGate },
    inputNames = { [2]="Trigger input" },  -- Sparse table, others use defaults
    outputs = 2,
    outputNames = { "X output", "Y output" }  -- Full array
}
```
</custom_names>
</input_output_configuration>

<parameters>
<numeric_parameters>
Integer parameters:
```lua
{ "Parameter Name", min, max, default, unit }
```

Example:
```lua
{ "Attack", 500, 300000, 25000, kMs }
```

Units:
- `kNone`
- `kDb`
- `kDb_minInf`
- `kPercent`
- `kHz`
- `kSemitones`
- `kCents`
- `kMs`
- `kSeconds`
- `kFrames`
- `kMIDINote`
- `kMillivolts`
- `kVolts`
- `kBPM`
</numeric_parameters>

<scaled_numeric_parameters>
Float parameters with scaling:
```lua
{ "Parameter Name", min, max, default, unit, scale }
```

Scales:
- `kBy10` - Values divided by 10
- `kBy100` - Values divided by 100
- `kBy1000` - Values divided by 1000

Example:
```lua
{ "Max Y", -100, 100, 100, kVolts, kBy10 }  -- Default is 10.0V
```
</scaled_numeric_parameters>

<enum_parameters>
```lua
{ "Parameter Name", { "Option1", "Option2", "Option3" }, defaultIndex }
```

Example:
```lua
{ "Mode", { "Linear", "Exponential" }, 1 }  -- 1-based index
{ "Edges", { "Bounce", "Warp" }, 1 }
```
</enum_parameters>

<accessing_parameters>
```lua
-- Read parameter value
local attack = self.parameters[1]  -- Script-relative indexing
local mode = self.parameters[5]    -- For enum, returns 1-based index

-- Set parameter value
setParameter(alg, self.parameterOffset + 1, newValue)
```

Parameter Indexing:
- `self.parameters[]` - Script-defined parameters only (1-based)
- Global functions use system parameter indexing (includes routing params)
- `self.parameterOffset` - Offset between the two numbering systems
</accessing_parameters>
</parameters>

<drawing_api>
<coordinate_system>
- Resolution: 256×64 pixels
- Origin: (0, 0) at top left
- Colors: 0-15 (0=off, 15=fully lit)
</coordinate_system>

<lines_and_shapes>
```lua
drawLine(x1, y1, x2, y2, color)               -- Integer coordinates
drawSmoothLine(x1, y1, x2, y2, color)        -- Float coordinates, antialiased
drawBox(x1, y1, x2, y2, color)               -- Unfilled rectangle
drawSmoothBox(x1, y1, x2, y2, color)         -- Float coordinates, unfilled
drawRectangle(x1, y1, x2, y2, color)         -- Filled rectangle
drawCircle(centerX, centerY, radius, color)   -- Integer coordinates
drawSmoothCircle(centerX, centerY, radius, color)  -- Float, antialiased
```

`drawLine`, `drawBox`, `drawRectangle`, and `drawCircle` convert coordinates
to integers before drawing. Use the `drawSmooth*` variants when fractional
coordinates are intentional. `drawSmoothBox` appears in the v1.17 manual's
global-function listing and official examples, though it is omitted from the
alphabetical function documentation.
</lines_and_shapes>

<text_drawing>
```lua
drawText(x, y, "text")                        -- Default: color=15, left-aligned
drawText(x, y, "text", color)                 -- Specify color
drawText(x, y, "text", color, "centre")       -- Center-aligned
drawText(x, y, "text", color, "right")        -- Right-aligned

drawTinyText(x, y, "text")                    -- 3×5 pixel font
drawTinyText(x, y, "text", color)
drawTinyText(x, y, "text", color, "centre")
```

Note: y coordinate specifies text baseline.
</text_drawing>

<helper_functions>
```lua
drawStandardParameterLine()                   -- Top line showing current parameter
drawParameterLine(alg, param, yOffset)        -- Specific parameter at y offset
drawAlgorithmUI(algIndex)                     -- Draw algorithm's custom GUI
```
</helper_functions>
</drawing_api>

<utility_functions>
<algorithm_functions>
```lua
findAlgorithm("Algorithm Name")               -- Returns algorithm index(es)
getAlgorithmCount()                           -- Returns number of algorithms
getAlgorithmName(algIndex)                    -- Returns algorithm name
getCurrentAlgorithm()                         -- Returns current algorithm index
```

`findAlgorithm` and `findParameter` return one Lua return value per match, not
a table. Assign one result normally, or capture multiple results explicitly:

```lua
local first, second = findAlgorithm("LFO")
local speed1, speed2 = findParameter(first, "Speed")
```
</algorithm_functions>

<parameter_functions>
```lua
findParameter(algIndex, "Parameter Name")     -- Returns parameter index(es)
getParameter(algIndex, paramIndex)            -- Get parameter value
getParameterCount(algIndex)                   -- Returns number of parameters
getParameterName(algIndex, paramIndex)        -- Returns parameter name
getCurrentParameter(algIndex)                 -- Returns current parameter index

setParameter(algIndex, paramIndex, value)     -- Set parameter value
setParameter(algIndex, paramIndex, value, focus)  -- focus optional (default: true)
setParameterNormalized(algIndex, paramIndex, normalized)  -- normalized in [0.0, 1.0]

focusParameter(algIndex, paramIndex)          -- Set current parameter (for UI)
```
</parameter_functions>

<ui_functions>
```lua
standardPot1Turn(value)  -- Perform standard pot1 function
standardPot2Turn(value)  -- Perform standard pot2 function
standardPot3Turn(value)  -- Perform standard pot3 function
```
</ui_functions>

<global_functions>
```lua
getBusVoltage(algIndex, busIndex)             -- Get bus voltage at algorithm input
                                              -- algIndex: 0 to numAlgorithms (zero-based)
                                              -- busIndex: zero-based bus index

getCpuCycleCount()                            -- Returns 32-bit cycle counter (600MHz)
                                              -- Overflows every ~7 seconds

getFirmwareVersion()                          -- Returns 4 values: major, minor, point (integers),
                                              -- and full version string

exit()                                        -- Exit UI script, return to normal UI

setDisplayMode(mode)                          -- Set display mode
-- Modes: "overview", "meters", "parameters", "ui", "algorithm", "menu"
```
</global_functions>

<midi_functions>
```lua
sendMIDI(destinations, byte1)                 -- 1-byte message
sendMIDI(destinations, byte1, byte2)          -- 2-byte message
sendMIDI(destinations, byte1, byte2, byte3)   -- 3-byte message

-- Destinations (bitmask):
-- 0x1 = MIDI breakout
-- 0x2 = Select Bus
-- 0x4 = USB
-- 0x8 = Internal
```
</midi_functions>

<i2c_functions>
```lua
sendI2CCommand(address, byte1, byte2, ...)    -- Send I2C command (bytes as args)
sendI2CCommand(address, { byte1, byte2, ... })  -- Or bytes in a table

sendI2CGetter(address, numResponseBytes, byte1, byte2, ...)  -- Send I2C getter
sendI2CGetter(address, numResponseBytes, { byte1, byte2, ... })  -- Or bytes in a table
-- Returns: array of response bytes
```
</i2c_functions>
</utility_functions>

<ui_customization>
```lua
ui = function(self)
    return true  -- Enable custom UI
end,

-- Pot handlers (value in [0.0, 1.0])
pot1Turn = function(self, x)
    -- Handle pot 1 turning
end,

pot2Turn = function(self, x)
    -- Handle pot 2 turning
end,

pot3Turn = function(self, x)
    -- Handle pot 3 turning
end,

-- Encoder handlers (dir is +1 or -1)
encoder1Turn = function(self, dir)
    -- Handle encoder 1 turning
end,

encoder2Turn = function(self, dir)
    -- Handle encoder 2 turning
end,

-- Button press/release
pot1Push = function(self) end,
pot1Release = function(self) end,
pot2Push = function(self) end,
pot2Release = function(self) end,
pot3Push = function(self) end,
pot3Release = function(self) end,

encoder1Push = function(self) end,
encoder1Release = function(self) end,
encoder2Push = function(self) end,
encoder2Release = function(self) end,

-- Setup pot positions (return array of [0.0, 1.0])
setupUi = function(self)
    return { pot1Pos, pot2Pos, pot3Pos }
end
```
</ui_customization>

<standalone_ui_scripts>
Standalone UI scripts are not Lua Script algorithms. Their callbacks do not
receive `self`.

```lua
return {
    name = "Preset control",

    init = function()
        -- Return true on success or a string explaining why loading failed.
        return true
    end,

    pot3Turn = function(value)
        -- value is in [0.0, 1.0]
    end,

    encoder1Turn = function(direction)
        -- direction is +1 or -1
    end,

    button2Push = function()
        exit()
    end,

    draw = function()
        -- Standalone UI scripts own the whole display.
    end
}
```

Do not copy algorithm callback signatures such as `function(self, value)` into
a standalone UI script; the event value would be shifted into the wrong
argument.
</standalone_ui_scripts>

<midi_support>
<sending_midi>
```lua
-- Send Note On
sendMIDI(0x1, 0x90, 60, 127)  -- To MIDI breakout

-- Send to multiple destinations
local where = 0x1 | 0x4  -- MIDI breakout + USB
sendMIDI(where, 0x90, 60, 127)
```
</sending_midi>

<receiving_midi>
Configuration in init:
```lua
return {
    inputs = 1,
    outputs = 1,
    parameters = {
        { "MIDI channel", 0, 16, 0 }  -- 0 = off, 1-16 = MIDI channels
    },
    midi = {
        channelParameter = 1,  -- Index of channel selection parameter
        messages = { "note", "cc", "bend", "aftertouch", "poly pressure", "program change" }
    }
}
```

Handler:
```lua
midiMessage = function(self, message)
    if message[1] == 0x90 then      -- Note On
        local note = message[2]
        local velocity = message[3]
        -- Process...
    elseif message[1] == 0x80 then  -- Note Off
        -- Process...
    end
end
```
</receiving_midi>
</midi_support>

<serialization>
<saving_state>
```lua
serialise = function(self)
    return {
        -- Simple values
        counter = 42,
        mode = "exponential",
        active = true,

        -- Arrays
        sequence = { 1, 2, 3, 4, 5 },
        notes = { "C", "E", "G" },

        -- Objects
        position = { x = 10, y = 20 },

        -- Nested structures
        data = {
            values = { 1, 2, 3 },
            config = { a = "low", b = "high" }
        }
    }
end
```
</saving_state>

<loading_state>
```lua
init = function(self)
    -- Serialized data available as self.state
    if self.state then
        local counter = self.state.counter or 0
        local sequence = self.state.sequence or {}
        -- Process loaded state...
    end

    return { ... }
end
```
</loading_state>
</serialization>

<best_practices>
<memory_management>
```lua
-- ✅ Pre-allocate tables outside step()
local outputs = { 0, 0 }
local points = { {0,0}, {0,0}, {0,0} }

step = function(self, dt, inputs)
    -- Reuse pre-allocated tables
    outputs[1] = calculate()
    outputs[2] = calculate()
    return outputs
end

-- ❌ Avoid creating tables in step()
step = function(self, dt, inputs)
    return { calculate(), calculate() }  -- Creates garbage
end
```
</memory_management>

<efficient_updates>
```lua
-- ✅ Use sparse output updates
step = function(self, dt, inputs)
    local outs = {}
    if shouldUpdate then
        outs[2] = newValue  -- Only update when needed
    end
    return outs
end
```
</efficient_updates>

<triggers_and_gates>
```lua
-- ✅ Use hardware monitoring for efficiency
init = function(self)
    return {
        inputs = { kGate },  -- Let hardware monitor gate
        outputs = 1
    }
end,

gate = function(self, input, rising)
    if rising then
        -- Gate opened
    else
        -- Gate closed
    end
    return { gateValue }
end

-- ❌ Avoid polling in step() if possible
step = function(self, dt, inputs)
    if inputs[1] > 2.5 then  -- Manual gate detection (less efficient)
        -- ...
    end
end
```
</triggers_and_gates>

<state_management>
```lua
-- ✅ Use self table for persistent state
init = function(self)
    self.phase = 0
    self.counter = 0
    return { inputs = 1, outputs = 1 }
end,

step = function(self, dt, inputs)
    self.phase = self.phase + dt
    return { self.phase }
end

-- ⚠️ Script-local variables work too, but self is clearer
local phase = 0  -- Shared across all instances of this script
```
</state_management>

<drawing_optimization>
```lua
-- ✅ Update cached values only when changed
local cachedDisplay = nil
local lastValue = 0

draw = function(self)
    local currentValue = self.parameters[1]

    if currentValue ~= lastValue then
        cachedDisplay = formatValue(currentValue)
        lastValue = currentValue
    end

    drawText(10, 40, cachedDisplay)
end
```
</drawing_optimization>

<parameter_access>
```lua
-- ✅ Correct indexing
local scriptParam = self.parameters[1]  -- Script-defined param
setParameter(alg, self.parameterOffset + 1, value)  -- System param index

-- ✅ Use findParameter for clarity
init = function(self)
    self.attackParam = 1  -- Cache index
    return { ... }
end,

-- ✅ Read-only access via self.parameters
local attack = self.parameters[1]

-- ❌ Don't modify self.parameters directly
-- self.parameters[1] = 100  -- Wrong! Use setParameter()
```
</parameter_access>
</best_practices>

<common_patterns>
<clock_divider>
```lua
local counter = 0
local division = 4

gate = function(self, input, rising)
    if rising then
        counter = counter + 1
        if counter >= division then
            counter = 0
            return { 5 }  -- Output high
        end
    end
    return { 0 }
end
```
</clock_divider>

<envelope_generator>
```lua
local ATTACK, DECAY, SUSTAIN, RELEASE = 0, 1, 2, 3
local phase = -1
local envelope = 0
local timeInPhase = 0

gate = function(self, input, rising)
    if rising then
        phase = ATTACK
        timeInPhase = 0
    else
        phase = RELEASE
        timeInPhase = 0
    end
end,

step = function(self, dt, inputs)
    timeInPhase = timeInPhase + dt

    if phase == ATTACK then
        local attackTime = self.parameters[1] / 1000
        envelope = timeInPhase / attackTime
        if timeInPhase >= attackTime then
            phase = DECAY
            timeInPhase = 0
        end
    -- ... other phases
    end

    return { envelope * 10 }
end
```
</envelope_generator>

<sequencer>
```lua
local sequence = { 0, 3, 7, 12, 7, 3 }
local currentStep = 1

trigger = function(self, input)
    currentStep = currentStep + 1
    if currentStep > #sequence then
        currentStep = 1
    end

    local note = sequence[currentStep]
    local voltage = note / 12  -- Convert to V/Oct
    return { voltage, 5 }  -- V/Oct and gate
end
```
</sequencer>
</common_patterns>

<debugging>
<cpu_profiling>
```lua
local startCycles = getCpuCycleCount()
-- ... code to profile ...
local endCycles = getCpuCycleCount()
local elapsed = (endCycles - startCycles) & 0xffffffff
print("Cycles:", elapsed)
```
</cpu_profiling>

<lua_console_tool>
- Browser-based REPL via MIDI SysEx
- Test syntax and inspect globals
- Install scripts on-the-fly for rapid iteration
- Location: https://github.com/expertsleepersltd/distingNT/tree/main/tools
</lua_console_tool>
</debugging>

<limitations_and_notes>
1. Single Lua Instance: All scripts share global Lua state
2. Step Rate: Fixed at 1ms (1000Hz) in current firmware
3. Draw Rate: Fixed at 30fps in current firmware
4. Bus Count: 64 logical buses; scripts may declare 0-64 inputs and outputs,
   and bus-indexed APIs use 0-63
5. Display Only in draw(): Drawing functions only work inside draw() callback
6. Parameter Indexing: Two systems (script-relative and system-absolute) - use parameterOffset
</limitations_and_notes>

<compatibility_checks>
When validating a hardware emulator or host implementation against this API,
check behavior as well as function presence:

1. `step(self, dt, inputs)` runs at 1kHz with `dt` approximately `0.001`.
2. `draw(self)` runs at 30fps.
3. Sparse output tables update only the populated output indices.
4. `setParameter` and `setParameterNormalized` update the read-only
   `self.parameters` view; their optional `focus` argument defaults to true.
5. Text y coordinates are baselines; omitted shade is 15 and omitted alignment
   is left. Supported anchors are `"centre"` and `"right"`.
6. Integer primitives quantize coordinates; smooth primitives preserve floats.
7. Standalone UI callbacks do not receive `self`; algorithm callbacks do.
8. `getCpuCycleCount` behaves as a wrapping 32-bit 600MHz counter.
9. Both table and variadic byte forms of I2C commands/getters work.
10. Script I/O counts accept values through 64 and bus-indexed functions accept
    indices through 63; do not regress to the Lua booklet's stale 28-bus text.
</compatibility_checks>

<version_history>
v1.17 manual:
- Current verified reference baseline; Lua API surface is unchanged from v1.16.

v1.13:
- Added `getFirmwareVersion()`.

v1.11:
- Added Lua I2C commands and getters.

v1.10:
- Added algorithm/parameter discovery, display modes, text alignment, and
  `self.algorithmIndex`.

v1.8:
- Added `drawCircle()` and `drawSmoothCircle()`.
- Added the optional `focus` argument to `setParameter()` and
  `setParameterNormalized()`.
</version_history>

<references>
- Official Manual: [Disting NT Lua Scripting v1.17 PDF](https://www.expert-sleepers.co.uk/downloads/manuals/disting_NT_lua_scripting_1.17.pdf)
- Hardware Architecture: [Disting NT User Manual v1.17 PDF](https://www.expert-sleepers.co.uk/downloads/manuals/disting_NT_user_manual_1.17.pdf)
- GitHub Repository: https://github.com/expertsleepersltd/distingNT/
- Lua Examples: `/programs/lua/` on module
- Lua Documentation: https://www.lua.org/manual/5.4/

This reference is optimized for LLM use when writing Disting NT Lua scripts. All information is verified against manual version 1.17.
</references>
