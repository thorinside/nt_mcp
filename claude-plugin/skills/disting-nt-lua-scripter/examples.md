<objective>
Working examples of Disting NT Lua scripts demonstrating key patterns and techniques.
</objective>

<lfo_example>
Basic LFO generating square and triangle waves.

```lua
return
{
	name = 'LFO'
,	author = 'Expert Sleepers Ltd'

,	init = function( self )
		self.t = 0.0
		return
		{
			inputs = 1
		,	outputs = { kStepped, kLinear }
		}
	end

,	step = function( self, dt, inputs )
		local f = 1 + inputs[1]
		local t = self.t + dt * f
		if t >= 1.0 then
			t = t - 1.0
		elseif t < 0.0 then
			t = t + 1.0
		end
		self.t = t
		local sqr = t > 0.5 and 5.0 or -5.0
		local tri = 20 * math.min( t, 1 - t ) - 5
		return { sqr, tri }
	end

}
```

Key Techniques:
- Frequency modulation via input 1
- Phase accumulator with wrapping
- Two output types: stepped (square) and linear (triangle)
- Pre-allocated state in `self.t`
</lfo_example>

<adsr_example>
Full ADSR envelope generator with minimal garbage collection.

```lua
------------------------------------------------
-- ADSR Envelope with Minimal GC
-------------------------------------------------
-- PHASE DEFINITIONS
local IDLE = -1
local ATTACK = 0
local DECAY = 1
local SUSTAIN = 2
local RELEASE = 3

-- CONSTANTS
local EXP_FACTOR = -5
local SUSTAIN_LINE_PX = 20 -- fixed horizontal length of the sustain segment

-- MODULE STATE
local gateState = false
local phase = IDLE
local envelope = 0
local timeInPhase = 0
local startLevel = 0
local modeIndex = 1 -- 1 = Linear, 2 = Exponential

-- Pre-allocated output table for step()
-- so we don't create a new table every step
local stepOutputs = {0}

-- Pre-allocated points table for draw()
-- (5 points: start baseline, attack peak, decay end, sustain end, release end)
local points = {{0, 0}, {0, 0}, {0, 0}, {0, 0}, {0, 0}}

-------------------------------------------------
-- ENVELOPE CALCULATION
-------------------------------------------------
local function calculateEnvelope(dt, attack, decay, sustain, release)
    timeInPhase = timeInPhase + dt

    if phase == ATTACK then
        if modeIndex == 2 then
            -- Exponential
            envelope = startLevel + (1 - startLevel) * (1 - math.exp(EXP_FACTOR * (timeInPhase / attack)))
        else
            -- Linear
            envelope = startLevel + (1 - startLevel) * (timeInPhase / attack)
        end

        if timeInPhase >= attack then
            envelope = 1
            timeInPhase = 0
            startLevel = 1
            phase = DECAY
        end

    elseif phase == DECAY then
        if modeIndex == 2 then
            -- Exponential decay
            envelope = sustain + (1 - sustain) * math.exp(EXP_FACTOR * (timeInPhase / decay))
        else
            -- Linear decay
            envelope = 1 - (timeInPhase / decay) * (1 - sustain)
        end

        if timeInPhase >= decay then
            envelope = sustain
            timeInPhase = 0
            startLevel = sustain
            phase = SUSTAIN
        end

    elseif phase == SUSTAIN then
        -- Constant sustain
        envelope = sustain

    elseif phase == RELEASE then
        if modeIndex == 2 then
            -- Exponential release
            envelope = startLevel * math.exp(EXP_FACTOR * (timeInPhase / release))
        else
            -- Linear release
            envelope = startLevel * (1 - timeInPhase / release)
        end

        if timeInPhase >= release then
            envelope = 0
            timeInPhase = 0
            startLevel = 0
            phase = IDLE
        end
    end

    return envelope
end

-------------------------------------------------
-- SCRIPT DEFINITION
-------------------------------------------------
return {
    name = "ADSR Envelope",
    author = "Your Name",

    init = function(self)
        return {
            inputs = {kGate},
            outputs = {kLinear},
            inputNames = {"Gate"},
            outputNames = {"Envelope"},
            parameters = {{"Attack", 500, 300000, 25000, kMs, kBy100},
                          {"Decay", 500, 300000, 10000, kMs, kBy100}, {"Sustain", 0, 100, 70, kPercent},
                          {"Release", 500, 300000, 50000, kMs, kBy100}, {"Mode", {"Linear", "Exponential"}, 1}}
        }
    end,

    gate = function(self, input, rising)
        if input == 1 then
            gateState = rising
            if rising then
                -- Begin Attack
                startLevel = envelope
                phase = ATTACK
                timeInPhase = 0
            else
                -- Begin Release
                startLevel = envelope
                phase = RELEASE
                timeInPhase = 0
            end
        end
    end,

    step = function(self, dt, inputs)
        local attack = self.parameters[1] / 1000
        local decay = self.parameters[2] / 1000
        local sustain = self.parameters[3] / 100
        local release = self.parameters[4] / 1000

        modeIndex = self.parameters[5] -- 1=Linear, 2=Exponential

        local env = calculateEnvelope(dt, attack, decay, sustain, release)

        -- Reuse the 'stepOutputs' table
        stepOutputs[1] = env * 10 -- 0-10V
        return stepOutputs
    end,

    draw = function(self)
        local width = 256
        local height = 64
        local headerHeight = 12
        local textHeight = 12
        local baselineY = height - 2
        local maxAmplitude = baselineY - headerHeight - textHeight

        -- Parameters
        local attack = self.parameters[1] / 1000
        local decay = self.parameters[2] / 1000
        local sustain = self.parameters[3] / 100
        local release = self.parameters[4] / 1000
        modeIndex = self.parameters[5] -- In case it's needed, though we only check 'phase' here

        local totalTime = attack + decay + release
        local availableWidth = (width - 20) - SUSTAIN_LINE_PX
        local scaleX = availableWidth / totalTime
        local scaleY = maxAmplitude

        -----------------------------------------
        -- Update the existing 'points' in place
        -----------------------------------------

        -- (1) Start: baseline
        points[1][1] = 10
        points[1][2] = baselineY

        -- (2) Attack peak
        local attackX = points[1][1] + (attack * scaleX)
        local attackY = baselineY - scaleY
        points[2][1] = attackX
        points[2][2] = attackY

        -- (3) Decay end => sustain start
        local decayX = points[2][1] + (decay * scaleX)
        local decayY = baselineY - (scaleY * sustain)
        points[3][1] = decayX
        points[3][2] = decayY

        -- (4) Sustain end => horizontal line
        points[4][1] = decayX + SUSTAIN_LINE_PX
        points[4][2] = decayY

        -- (5) Release end => back to baseline
        points[5][1] = points[4][1] + (release * scaleX)
        points[5][2] = baselineY

        -----------------------------------------
        -- Draw lines with highlighting
        -----------------------------------------
        --
        -- Lines:
        --  (1->2) Attack
        --  (2->3) Decay
        --  (3->4) Sustain
        --  (4->5) Release
        --
        for i = 1, 4 do
            local color = 7 -- default dim color

            if (i == 1 and phase == ATTACK) or (i == 2 and phase == DECAY) then
                color = 15
            elseif i == 3 and phase == SUSTAIN then
                color = 15
            elseif i == 4 and phase == RELEASE then
                color = 15
            end

            drawSmoothLine(points[i][1], points[i][2], points[i + 1][1], points[i + 1][2], color)
        end

        -----------------------------------------
        -- Label the segments near each endpoint
        -----------------------------------------
        -- Attack near points[2], Decay near points[3], etc.
        drawText(points[2][1], points[2][2] - 5, "A")
        drawText(points[3][1], points[3][2] - 5, "D")
        drawText(points[4][1], points[4][2] - 5, "S")
        drawText(points[5][1], points[5][2] - 5, "R")
    end
}
```

Key Techniques:
- Pre-allocated output tables to avoid GC
- Pre-allocated points array for drawing
- Gate callback for efficient trigger detection
- Custom draw() function with phase highlighting
- Linear and exponential curve options
- Proper state machine with phase transitions
</adsr_example>

<shift_register_example>
Sample and hold shift register with visual feedback.

```lua
local stack = {0, 0, 0, 0, 0, 0}
local gateHigh = false
local sampled = false

return {
    name = "ShiftRegister",
    author = "Thorinside",

    init = function(self)
        return {
            inputs = {kCV, kGate}, -- CV input and Gate/Trigger input
            outputs = 6, -- Number of output CV slots (stack size)
            inputNames = {"CV", "Gate"},
            outputNames = {"CV 1", "CV 2", "CV 3", "CV 4", "CV 5", "CV 6"},
            parameters = {}
        }
    end,

    gate = function(self, input, rising)
        if input == 2 then
            if rising then
                gateHigh = true
                sampled = false
            else
                gateHigh = false
            end
        end
    end,

    step = function(self, dt, inputs)
        if gateHigh and not sampled then
            -- Store the current sample value at the beginning of the stack
            table.insert(stack, 1, inputs[1]) -- Insert the new CV voltage at the start

            -- Keep only the last 6 samples
            while #stack > 6 do table.remove(stack) end -- Remove from the end if stack exceeds 6

            sampled = true
        end

        return stack
    end,

    draw = function(self)
        drawTinyText(128, 10, "Shift Register", 15, "centre")
        -- Display gate status at the top-left corner
        drawTinyText(225, 34, gateHigh and "GATE" or "")

        -- Define the stack visualization area
        local maxVoltage = 12 -- Maximum expected magnitude of CV voltage
        local zeroY = 32 -- Y-coordinate for zero voltage (mid-height for 64-pixel screen)
        local scale = 25 / maxVoltage -- Scale factor for visualization (fit within ±30 pixels)
        local blockWidth = 30 -- Width of each block
        local blockSpacing = 5 -- Space between blocks

        -- Start drawing the stack visualization
        for i = 1, 6 do
            local voltage = stack[i] or 0 -- Safely get the voltage, defaulting to 0 if nil
            local x1 = 10 + (i - 1) * (blockWidth + blockSpacing) -- Left of the block
            local x2 = x1 + blockWidth -- Right of the block

            -- Calculate the block height and Y-coordinates based on the voltage
            local blockHeight = math.abs(math.floor(voltage * scale)) -- Height proportional to voltage magnitude
            local y1, y2
            if voltage >= 0 then
                y1 = zeroY - blockHeight -- Positive voltage extends upward
                y2 = zeroY -- Bottom of the block is at the zero line
            else
                y1 = zeroY -- Top of the block is at the zero line
                y2 = zeroY + blockHeight -- Negative voltage extends downward
            end

            -- Ensure the block doesn't draw offscreen
            if x2 <= 256 and y2 <= 64 and y1 >= 0 then
                -- Draw the block background (for visibility)
                drawRectangle(x1, zeroY - 1, x2, zeroY + 1, 2) -- Zero line indicator

                -- Draw the voltage level as a filled block
                local brightness = math.floor(
                                       (math.abs(voltage) / maxVoltage) * 15)
                drawRectangle(x1, y1, x2, y2, brightness)
            end
        end
        return true -- Take over the screen
    end
}
```

Key Techniques:
- Shift register pattern with table.insert/remove
- Gate callback for sampling on rising edge
- Custom visualization showing voltage levels
- Bar graph rendering with positive/negative voltages
- Zero line reference
</shift_register_example>

<bouncy_example>
Bouncy ball physics simulation with MIDI and custom UI.

```lua
-- test that require works
require 'complex'
local c = complex.add( complex.i, complex.new( 10, 20 ) )

local time = 0
local f = 2 * math.pi
local x = 0
local y = 0
local dx = 5
local dy = 6.7
local bing = 0.0
local lastMessage = ''
local gateState = false

local toScreenX = function( x )
	return 1.0 + 2.5 * ( x + 10.0 )
end
local toScreenY = function( y )
	return 12.0 + 2.5 * ( 10.0 - y )
end

local lx = toScreenX( -10.0 )
local cx = toScreenX( 0.0 )
local rx = toScreenX( 10.0 )
local ty = toScreenY( 10.0 )
local cy = toScreenY( 0.0 )
local by = toScreenY( -10.0 )

-- allocate a table to return from step(), rather than allocating a new one on every call
local out = {}

return
{
	name = 'bouncy'
,	author = 'Expert Sleepers Ltd'

,	init = function( self )
		return
		{
			inputs = { kCV, kTrigger, kGate }		-- or inputs = integer if all CVs
		,	inputNames = { [2]="Trigger input" }
		,	outputs = 2
		,	outputNames = { "X output", "Y output" }
		,	parameters =
			{
				{ "Min X", -10, 10, -10, kVolts }			-- min, max, default, unit
			,	{ "Max X", -10, 10,  10, kVolts }
			,	{ "Min Y", -100, 100, -100, kVolts, kBy10 }	-- min, max, default, unit, scale
			,	{ "Max Y", -100, 100,  100, kVolts, kBy10 }
			,	{ "Edges", { "Bounce", "Warp" }, 1 }		-- enums, default
			,	{ "MIDI channel", 0, 16, 0 }
			}
		,	midi = { channelParameter = 6, messages = { "note", "cc", "bend", "aftertouch", "poly pressure", "program change" } }
		}
	end

,	trigger = function( self, input )
		if input == 2 then
			x = 0
			y = 0
		end
	end

,	gate = function( self, input, rising )
		if input == 3 then
			gateState = rising
		end
	end

,	step = function( self, dt, inputs )
		x = x + dx * dt
		y = y + dy * dt
		if dx < 0 and x < self.parameters[1] then
			if self.parameters[5] == 1 then
				dx = -dx
			else
				x = x - self.parameters[1] + self.parameters[2]
			end
		elseif dx > 0 and x > self.parameters[2] then
			if self.parameters[5] == 1 then
				dx = -dx
			else
				x = x - self.parameters[2] + self.parameters[1]
			end
		end
		if dy < 0 and y < self.parameters[3] then
			if self.parameters[5] == 1 then
				dy = -dy
			else
				y = y - self.parameters[3] + self.parameters[4]
			end
		elseif dy > 0 and y > self.parameters[4] then
			if self.parameters[5] == 1 then
				dy = -dy
			else
				y = y - self.parameters[4] + self.parameters[3]
			end
		end
		time = time + dt
		local t = f * time
		out[1] = x + math.sin( t )
		out[2] = y + inputs[1]
		return out
	end

,	midiMessage = function( self, message )
		if message[1] == 0x90 then
			lastMessage = "None on " .. message[2] .. " vel " .. message[3]
		elseif message[1] == 0x80 then
			lastMessage = "None off " .. message[2] .. " vel " .. message[3]
		end
	end

,	pot2Turn = function( self, x )
		local alg = self.algorithmIndex
		local p = self.parameterOffset + 1 + x * 3.5
		focusParameter( alg, p )
	end

,	pot3Turn = function( self, x )
		standardPot3Turn( x )
	end

, 	encoder1Turn = function( self, x )
		bing = 0.5
	end
, 	encoder2Turn = function( self, x )
		bing = 0.5
	end
, 	pot3Push = function( self )
		setDisplayMode( "overview" )
	end
, 	encoder2Push = function( self )
		setDisplayMode( "meters" )
	end

,	ui = function( self )
		return true
	end

,	draw = function( self )
		local alg = self.algorithmIndex
		local p = getCurrentParameter( alg ) - self.parameterOffset
		drawRectangle( cx, ty, cx, by, 1 )
		drawRectangle( lx, cy, rx, cy, 1 )
		local x1 = toScreenX( self.parameters[1] )
		local x2 = toScreenX( self.parameters[2] )
		local y1 = toScreenY( self.parameters[4] )
		local y2 = toScreenY( self.parameters[3] )
		drawRectangle( x1, y1, x2, y1, p == 4 and 15 or 2 )
		drawRectangle( x1, y2, x2, y2, p == 3 and 15 or 2 )
		drawRectangle( x1, y1, x1, y2, p == 1 and 15 or 2 )
		drawRectangle( x2, y1, x2, y2, p == 2 and 15 or 2 )
		local px = toScreenX( x )
		local py = toScreenY( y )
		drawSmoothBox( px-1.0, py-1.0, px+1.0, py+1.0, 15.0 )

		if bing > 0.0 then
			drawText( 100, 30, "bing!" )
			bing = bing - 0.03
		end

		drawText( 100, 40, gateState and "Open" or "Closed" )

		drawText( 100, 50, lastMessage )

		drawText( 100, 60, "Slot " .. alg )
	end

}
```

Key Techniques:
- Library loading with require
- Physics simulation (bouncing ball)
- Bounce vs warp edge modes
- MIDI message handling
- Custom UI with pot and encoder handlers
- Custom drawing with parameter highlighting
- Display mode switching
- Coordinate transformation functions
- Pre-allocated output table
</bouncy_example>

<common_techniques_summary>
All examples demonstrate:
1. Pre-allocated tables to avoid garbage collection
2. Efficient state management
3. Proper callback usage (gate, trigger, step)
4. Custom visualization patterns
5. Parameter configuration with units and scaling
6. Text shade and `"centre"`/`"right"` alignment anchors

Best practices shown:
- Use `self` table for state
- Pre-allocate output tables outside callbacks
- Use hardware gate/trigger detection when possible
- Cache frequently used values
- Cache derived display strings and geometry when source values change
- Use sparse output updates when applicable
</common_techniques_summary>
