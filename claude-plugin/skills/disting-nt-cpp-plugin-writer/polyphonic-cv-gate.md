# Polyphonic CV/gate design

This pattern supports multiple gate groups, consecutive per-voice pitch buses, MIDI sharing, sample-and-hold, dynamic voice counts, and click-safe transitions without dynamic allocation.

It is an architecture, not a copy-paste implementation. Adapt names and limits to the instrument, then lock the intended behavior in native tests.

## Player-facing routing model

Each group exposes only:

- `Gate input N` — one host bus, or `None`;
- `Gate N CV count` — number of pitch voices controlled by that gate;
- `Gate N sample & hold` — whether pitch is captured on the rising edge.

If the gate bus is host bus `G`, the group's pitch voice with zero-based ordinal `i` reads host bus:

```text
G + i + 1
```

Therefore a group with gate bus 5 and count 3 uses gate bus 5 and pitch buses 6, 7, and 8. Host bus parameters are one-based; the audio buffer is zero-based. Convert only when obtaining the buffer pointer:

```cpp
float* bus(float* busFrames, int numFrames, int hostBus) {
    if (hostBus < 1 || hostBus > kNT_lastBus)
        return nullptr;
    return busFrames + (hostBus - 1) * numFrames;
}
```

This convention prevents the classic bug where every pitch voice reads one bus or the first pitch voice reads the gate bus.

## Why no extra modulation inputs

Gate edges and per-voice pitch are inherently polyphonic signals, so dedicated routing is justified. Ordinary timbre and envelope controls are not. Leave additional tone/motion/resonance/release CV inputs out and let players map buses to those parameters with the host mapping system.

This keeps parameter count, pages, routing analysis, presets, tests, and documentation smaller while preserving modulation flexibility.

## Fixed ownership model

Use a fixed maximum voice array. Recompute ownership when setup parameters change:

```text
[group 1 CV voices][group 2 CV voices]...[group N CV voices][MIDI voices]
```

Rules:

- Groups reserve slots in stable group order.
- Each group's reservation length is its effective count.
- MIDI owns only the unreserved suffix.
- A source may allocate only inside its partition.
- Count and group changes may move boundaries, but sounding states cross those boundaries only through a deliberate fade/transfer policy.

Never let a CV group borrow another group's silent slot or let MIDI steal a CV-reserved voice. “Available” and “owned” are different concepts.

## Count bounds

The legal maximum for a group's count is the minimum of:

- the configured total voice ceiling;
- remaining voices after all other groups' reservations;
- remaining bus positions after the group's gate bus;
- the plugin's compile-time maximum count.

Conceptually:

```cpp
maxCount = min({
    configuredVoices - countsOfOtherGroups,
    kNT_lastBus - gateBus,
    kMaxGroupVoices
});
```

If the gate is `None`, choose and document whether count is forced to zero or merely inactive. A conservative setup UI forces the effective count to zero while retaining only valid stored state.

When a gate/count/voice-ceiling edit makes the current count illegal:

1. update only the edited or directly dependent value;
2. change the instance-owned parameter definition's `max`;
3. call `NT_updateParameterDefinition()` for that parameter;
4. synchronize the value with `NT_setParameterFromAudio()` or `NT_setParameterFromUi()` plus `NT_parameterOffset()` as required by callback context;
5. guard the callback recursion.

Do not silently reduce unrelated groups to make a new edit fit. Stable local edits are easier for the player to understand and safer for presets.

## Routing metadata

The host must know every bus the algorithm reads. A single gate parameter implies multiple pitch buses, so runtime routing analysis must declare:

- the selected gate bus;
- `gateBus + 1` through `gateBus + Count`.

Use one shared helper to derive these buses for both metadata and audio processing. A mismatch produces presets that appear routable but read a different bus at runtime.

If the API exposes derived-routing parameters rather than a list callback, keep those host-visible values synchronized from the audio callback with `NT_setParameterFromAudio()` and update their definitions when the legal range changes.

## Gate detector

Use per-group Schmitt state, for example:

```cpp
constexpr float kGateRiseVolts = 1.0f;
constexpr float kGateFallVolts = 0.5f;

if (!gateHigh && volts > kGateRiseVolts) {
    gateHigh = true;
    onRise();
} else if (gateHigh && volts < kGateFallVolts) {
    gateHigh = false;
    onFall();
}
```

The dead band prevents noise near the threshold from retriggering. Thresholds are product choices; document and test the actual values.

Maintain physical gate state separately from voice active state. After panic, a connected high gate remains physically high but must not restart voices until it falls below the low threshold and rises again. A `needsFreshEdge` latch makes this explicit.

## Pitch behavior

### Tracking mode

While the gate is high, read the appropriate pitch bus each frame or block and update the target pitch. Smooth only if the instrument intends glide; do not accidentally turn pitch tracking into sample-and-hold.

### Sample-and-hold mode

Capture the pitch on the rising edge and keep it until the next accepted rising edge. Changing S&H while a gate is high needs a defined policy; the least surprising choice is to preserve the current pitch and apply the new mode on the next edge.

### V/Oct conversion

Define a voltage anchor explicitly. One common convention is 0 V = MIDI note 48 = 130.81278265 Hz:

```cpp
constexpr float kZeroVoltMidi = 48.0f;
float note = kZeroVoltMidi
           + 12.0f * clampedVolts
           + semitoneOffset
           + 12.0f * octaveOffset;
float hz = 440.0f * exp2f((note - 69.0f) / 12.0f);
```

Tests should verify:

- 0 V gives the documented anchor;
- +1 V doubles frequency;
- -1 V halves frequency;
- semitone and octave offsets compose once, in the documented order;
- every group and every ordinal uses its own derived pitch bus;
- voltage and final frequency are clamped before an oscillator phase increment is computed;
- frequency stays below the chosen Nyquist margin at every supported sample rate.

Avoid relying on note names such as C3/C4 because octave numbering varies. Publish MIDI note plus frequency.

## Count changes while patched

### Increasing count

Newly reserved voices must not start just because the shared gate is already high. Mark them as awaiting a fresh edge. They become eligible only after a fall and subsequent rise.

### Decreasing count

Removed voices may be sounding. Apply a short fixed safety fade independent of the envelope Release parameter, then clear and reassign their slots. This keeps setup edits responsive without an abrupt discontinuity or a long release that blocks the new partition.

### Gate bus changes

Treat a routing change like removal plus reattachment:

- fade voices owned by the old route;
- reset detector state for the new gate bus;
- require a fresh rising edge;
- update derived routing metadata and count bounds.

## MIDI coexistence

Run the MIDI allocator only over the MIDI partition. If CV count grows, gracefully retire any MIDI voice whose slot leaves that partition.

A deterministic reuse order avoids stuck notes and surprising steals:

1. silent/free;
2. oldest key-up voice in Release;
3. oldest sustain-held voice;
4. oldest physically held voice.

When stealing an audible voice, queue the replacement and fade the old contribution for a few milliseconds before resetting oscillator phase, envelope, and filter state. A new note should not inherit old filter state, but the reset must not happen at nonzero amplitude.

## CV retrigger without a click

When the same group/ordinal retriggers during an audible Release tail, logical identity has not changed. Resume in place:

- cancel the release/safety-fade state;
- update the pitch target or capture it for S&H;
- gate the envelope on from its current level;
- preserve phase and filter history.

Resetting the entire voice would produce a discontinuity; forcing a preliminary fade would add latency. This distinction between retrigger and reassignment is essential.

## Panic and all-stop behavior

Provide one reset function that clears:

- all CV and MIDI voice gates/envelopes/pending starts;
- voice ownership and note bookkeeping as appropriate;
- sustain/deferred note-off state;
- gate detector state and S&H captures;
- allocation ages/counters and controller state;
- any pending safety fade/reassignment.

Call it for every panic message the product promises. Common inputs are:

- MIDI realtime Stop `0xFC`;
- MIDI System Reset `0xFF`;
- CC 120 All Sound Off;
- CC 123 All Notes Off.

Decide whether CC messages are channel-filtered; realtime/system messages have no MIDI channel. After panic, require fresh CV edges so a still-high cable does not instantly repopulate voices.

## Required behavioral tests

- one group, every count, correct gate and pitch bus indices;
- several groups, non-overlapping pitch-bus and voice partitions;
- first and last legal host bus, plus out-of-range configuration attempts;
- count growth under low gate and high gate;
- count shrink with sounding voices and bounded discontinuity;
- gate bus change during a sounding voice;
- threshold noise within the hysteresis band;
- tracking pitch changes while high;
- S&H ignores pitch changes until the next edge;
- V/Oct anchors, octave ratios, offsets, clamping, and multiple sample rates;
- CV retrigger during Release in tracked and S&H modes;
- MIDI cannot steal CV-owned voices and CV growth safely retires MIDI voices;
- Stop, System Reset, CC 120, and CC 123 clear every voice;
- held CV after panic stays silent until a fresh edge;
- repeated setup edits at maximum polyphony remain bounded and finite.

For click tests, render samples around the transition and assert both finite output and a product-specific maximum sample-to-sample discontinuity. Listening remains useful, but it is not a regression test.
