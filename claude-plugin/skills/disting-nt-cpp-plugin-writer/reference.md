<objective>
Complete reference for distingNT API version 13 (kNT_apiVersion13).

API Version History:
- v6: Base API with core functionality
- v7: Added JSON serialization for presets
- v8: Enhanced custom UI capabilities (hasCustomUi returns uint32_t bitmask)
- v9: Added slot interface and MIDI SysEx support
- v10: Added parameterUiPrefix callback for dynamic parameter name prefixes
- v11: Added WAV streaming API (NT_streamOpen, NT_streamRender)
- v12: Added parameterString() callback for custom parameter display strings
- v13: Added bus count constants (kNT_lastBus), NT_updateParameterPages() for dynamic page resizing
</objective>

<core_data_structures>
<nt_algorithm>
Base structure for all algorithm instances. Your plugin struct inherits from this.

```cpp
struct _myAlgorithm : public _NT_algorithm {
    _myAlgorithm() {}
    ~_myAlgorithm() {}

    // Your state variables
    float gain;
    uint32_t phase;
};
```

Key Members:
- `parameters` - Pointer to parameter array (set in construct())
- `parameterPages` - Pointer to parameter pages (set in construct())
- `v` - Array of current parameter values (read-only)
- `vIncludingCommon` - All parameters including common ones
</nt_algorithm>

<nt_factory>
Describes your algorithm and its capabilities.

```cpp
static const _NT_factory factory = {
    .guid = NT_MULTICHAR('M', 'y', 'F', 'x'),  // Must have ≥1 capital
    .name = "My Effect",
    .description = "Brief description",
    .numSpecifications = 0,
    .specifications = NULL,
    .calculateStaticRequirements = NULL,
    .initialise = NULL,
    .calculateRequirements = calculateRequirements,  // Required
    .construct = construct,                          // Required
    .parameterChanged = parameterChanged,
    .step = step,                                    // Required
    .draw = NULL,
    .midiRealtime = NULL,
    .midiMessage = NULL,
    .tags = kNT_tagEffect,
    .hasCustomUi = NULL,
    .customUi = NULL,
    .setupUi = NULL,
    .serialise = NULL,
    .deserialise = NULL,
    .midiSysEx = NULL,
    .parameterUiPrefix = NULL,       // v10: dynamic parameter prefixes
    .parameterString = NULL,         // v12: custom parameter display strings
};
```

Tags (bitmask):
- `kNT_tagInstrument` - Synthesizer/instrument
- `kNT_tagEffect` - Audio effect
- `kNT_tagReverb` - Reverb effect
- `kNT_tagDelay` - Delay effect
- `kNT_tagUtility` - Utility/tool
- `kNT_tagFilterEQ` - Filter or EQ
</nt_factory>

<nt_parameter>
Defines a single controllable parameter.

```cpp
{
    .name = "Gain",
    .min = 0,
    .max = 100,
    .def = 50,
    .unit = kNT_unitPercent,
    .scaling = 0,
    .enumStrings = NULL
}
```

Units:
- `kNT_unitNone` - No unit
- `kNT_unitEnum` - Enumerated (requires enumStrings)
- `kNT_unitDb` - Decibels
- `kNT_unitDb_minInf` - Decibels (min shown as "-inf")
- `kNT_unitPercent` - Percentage
- `kNT_unitHz` - Hertz
- `kNT_unitSemitones` - Semitones
- `kNT_unitCents` - Cents
- `kNT_unitMs` - Milliseconds
- `kNT_unitSeconds` - Seconds
- `kNT_unitFrames` - Audio frames
- `kNT_unitMIDINote` - MIDI note number
- `kNT_unitMillivolts` - Millivolts
- `kNT_unitVolts` - Volts
- `kNT_unitBPM` - Beats per minute
- `kNT_unitDegrees` - Degrees
- `kNT_unitHasStrings` - Custom strings via parameterString() callback
- `kNT_unitConfirm` - Confirmation dialog, also calls parameterString()
- `kNT_unitAudioInput` - Audio input selector
- `kNT_unitAudioOutput` - Audio output selector
- `kNT_unitOutputMode` - Output mode (add/replace)

Scaling:
- `0` - No scaling (1:1)
- `kNT_scaling10` - Divide by 10
- `kNT_scaling100` - Divide by 100
- `kNT_scaling1000` - Divide by 1000
</nt_parameter>

<nt_specification>
Defines respecification options (configurable builds).

```cpp
static const _NT_specification specifications[] = {
    {
        .name = "Channels",
        .min = 1,
        .max = 8,
        .def = 1,
        .type = kNT_typeGeneric
    },
};
```

Types:
- `kNT_typeGeneric` - Generic numeric value
- `kNT_typeSeconds` - Time in seconds
- `kNT_typeBoolean` - Boolean (0/1)
</nt_specification>
</core_data_structures>

<required_functions>
<plugin_entry>
Main entry point. Must be implemented.

```cpp
uintptr_t pluginEntry(_NT_selector selector, uint32_t data)
{
    switch (selector) {
        case kNT_selector_version:
            return kNT_apiVersionCurrent;
        case kNT_selector_numFactories:
            return 1;  // Number of algorithms in this plugin
        case kNT_selector_factoryInfo:
            return (uintptr_t)((data == 0) ? &factory : NULL);
    }
    return 0;
}
```
</plugin_entry>

<calculate_requirements>
Calculate memory requirements for one instance.

```cpp
void calculateRequirements(_NT_algorithmRequirements& req,
                          const int32_t* specifications)
{
    req.numParameters = ARRAY_SIZE(parameters);
    req.sram = sizeof(_myAlgorithm);
    req.dram = 0;
    req.dtc = sizeof(_myAlgorithm_DTC);
    req.itc = 0;
}
```

Memory Types:
- **SRAM** - General purpose, moderate size
- **DRAM** - Large allocations (buffers, delays)
- **DTC** - Data Tightly Coupled (fastest access)
- **ITC** - Instruction Tightly Coupled (code only)
</calculate_requirements>

<construct>
Create and initialize algorithm instance.

```cpp
_NT_algorithm* construct(const _NT_algorithmMemoryPtrs& ptrs,
                        const _NT_algorithmRequirements& req,
                        const int32_t* specifications)
{
    // Use placement new with provided memory
    _myAlgorithm* alg = new (ptrs.sram) _myAlgorithm();

    // Required: set parameter pointers
    alg->parameters = parameters;
    alg->parameterPages = &parameterPages;

    // Initialize state
    alg->gain = 1.0f;

    return alg;
}
```
</construct>

<step>
Process audio. Called regularly with buffers.

```cpp
void step(_NT_algorithm* self, float* busFrames, int numFramesBy4)
{
    _myAlgorithm* pThis = (_myAlgorithm*)self;

    // ALWAYS multiply by 4
    int numFrames = numFramesBy4 * 4;

    // Get busses (parameters are 1-based, subtract 1)
    const float* in = busFrames + (pThis->v[kParamInput] - 1) * numFrames;
    float* out = busFrames + (pThis->v[kParamOutput] - 1) * numFrames;

    // Check output mode
    bool replace = pThis->v[kParamOutputMode];

    // Process samples
    for (int i = 0; i < numFrames; ++i) {
        float sample = in[i] * pThis->gain;
        out[i] = replace ? sample : (out[i] + sample);
    }
}
```
</step>
</required_functions>

<optional_functions>
<calculate_static_requirements>
Calculate shared memory across all instances.

```cpp
void calculateStaticRequirements(_NT_staticRequirements& req)
{
    req.dram = 1024 * 1024;  // 1MB shared DRAM
}
```
</calculate_static_requirements>

<initialise>
Initialize shared/static resources.

```cpp
void initialise(_NT_staticMemoryPtrs& ptrs, const _NT_staticRequirements& req)
{
    // Initialize shared data
    memset(ptrs.dram, 0, req.dram);
}
```
</initialise>

<parameter_changed>
Called when parameter value changes.

```cpp
void parameterChanged(_NT_algorithm* self, int p)
{
    _myAlgorithm* pThis = (_myAlgorithm*)self;

    if (p == kParamGain) {
        // Precompute expensive values
        pThis->gain = pThis->v[kParamGain] / 100.0f;
    }
}
```
</parameter_changed>

<draw>
Custom display rendering.

```cpp
bool draw(_NT_algorithm* self)
{
    _myAlgorithm* pThis = (_myAlgorithm*)self;

    // Draw text
    NT_drawText(10, 20, "My Plugin");

    // Draw shapes
    NT_drawShapeI(kNT_rectangle, 0, 30, 100, 35, 15);

    // Return false to show standard parameter line
    return false;
}
```
</draw>

<midi_message>
Handle MIDI channel messages (0x80-0xe0).

```cpp
void midiMessage(_NT_algorithm* self, uint8_t byte0, uint8_t byte1, uint8_t byte2)
{
    _myAlgorithm* pThis = (_myAlgorithm*)self;

    int status = byte0 & 0xf0;
    int channel = byte0 & 0x0f;

    if (status == 0x90 && byte2 > 0) {  // Note on
        float freq = exp2f((byte1 - 69)/12.0f) * 440.0f;
        // Trigger note
    }
}
```
</midi_message>

<midi_realtime>
Handle MIDI realtime messages (single byte).

```cpp
void midiRealtime(_NT_algorithm* self, uint8_t byte)
{
    // Handle clock, start, stop, etc.
    if (byte == 0xf8) {  // Clock
        // Advance clock
    }
}
```
</midi_realtime>

<custom_ui>
Custom UI support (hasCustomUi, customUi, setupUi functions).

API v8 Change: `hasCustomUi()` now returns `uint32_t` (bitmask) instead of `bool`.
</custom_ui>

<midi_sysex>
Handle MIDI System Exclusive messages (API v9+).

```cpp
void midiSysEx(const uint8_t* data, uint32_t length) {
    // Process SysEx data
}
```
</midi_sysex>
</optional_functions>

<parameter_system>
<parameter_macros>
```cpp
// Audio/CV inputs (min, default)
NT_PARAMETER_AUDIO_INPUT("Input", 1, 1)
NT_PARAMETER_CV_INPUT("CV", 0, 0)

// Audio/CV outputs
NT_PARAMETER_AUDIO_OUTPUT("Output", 1, 13)
NT_PARAMETER_CV_OUTPUT("CV Out", 1, 1)

// Outputs with mode
NT_PARAMETER_AUDIO_OUTPUT_WITH_MODE("Output", 1, 13)
// Adds two parameters: output selector and mode (add/replace)
```
</parameter_macros>

<enum_parameters>
```cpp
static const char* enumStringsWaveform[] = {
    "Sine",
    "Square",
    "Saw",
    NULL  // Must be NULL-terminated
};

{
    .name = "Waveform",
    .min = 0,
    .max = 2,
    .def = 0,
    .unit = kNT_unitEnum,
    .scaling = 0,
    .enumStrings = enumStringsWaveform
}
```
</enum_parameters>

<parameter_pages>
Group parameters into pages for UI organization.

```cpp
static const uint8_t page1[] = { kParamGain, kParamMix };
static const uint8_t page2[] = { kParamInput, kParamOutput };

static const _NT_parameterPage pages[] = {
    { .name = "Main", .numParams = ARRAY_SIZE(page1), .params = page1 },
    { .name = "Routing", .numParams = ARRAY_SIZE(page2), .params = page2 },
};

static const _NT_parameterPages parameterPages = {
    .numPages = ARRAY_SIZE(pages),
    .pages = pages,
};
```
</parameter_pages>

<dynamic_parameter_pages>
Dynamically resize parameter pages at runtime (API v13+).

Use `NT_updateParameterPages()` to notify the host when you've changed a page's `numParams`. This lets pages show only the parameters that are currently relevant, instead of greying out unused slots.

```cpp
/*
 * Call to let the host know that the plug-in's parameter pages have changed.
 * i.e. self->parameterPages has been modified.
 */
void NT_updateParameterPages( uint32_t algorithmIndex );
```

Pattern: Resize a page when switching modes or engines:
```cpp
// In construct(): start with 0 params (no engine selected)
alg->pageDefs[enginePageIndex].numParams = 0;

// When engine changes at runtime:
int numEngineDefs = engine->getParameterDefs(defs);
alg->pageDefs[enginePageIndex].numParams = (uint8_t)numEngineDefs;
NT_updateParameterPages(algIdx);
```

Key points:
- Only `numParams` changes; the backing `params` index array stays full-sized
- Parameter indices in `v[]` don't change — only visibility is affected
- The host reads `numParams` entries from the page's `params` pointer
- Still call `NT_updateParameterDefinition()` for individual param def changes
- May be called from parameterChanged(), step(), midiMessage(), or midiRealtime()
</dynamic_parameter_pages>

<parameter_ui_prefix>
Dynamic parameter name prefixes for multi-channel algorithms (API v10+).

The `parameterUiPrefix` callback in `_NT_factory` allows dynamic prefixes to be prepended to parameter names at runtime. This is particularly useful for multi-channel algorithms where parameters need channel identification.

```cpp
struct _NT_factory {
    // ...
    /*
     * Called by the host to allow the algorithm to specify a parameter prefix string.
     * The plug-in should fill buff[] with a NULL-terminated string and
     * return its length, or simply return 0 if there is no prefix.
     */
    int (*parameterUiPrefix)( _NT_algorithm* self, int p, char* buff );
};
```

Implementation Example:
```cpp
// Constants for parameter organization
enum {
    kParamGlobalSetting = 0,
    kNumCommonParameters = 1,
    // Per-channel parameters start here
};

int parameterUiPrefix( _NT_algorithm* self, int p, char* buff )
{
    int len = 0;
    // Check if the parameter is one of the per-channel parameters
    if ( p >= kNumCommonParameters )
    {
        // Calculate channel index (0-based)
        int ch = p - kNumCommonParameters;

        // Format the string "N:" (e.g., "1:", "2:")
        len = NT_intToString( buff, 1 + ch );
        buff[len++] = ':';
        buff[len] = 0; // Null-terminate
    }
    return len;
}

// Register in factory
static const _NT_factory factory = {
    // ...
    .parameterUiPrefix = parameterUiPrefix,
};
```

When the host displays parameter "Input" for channel 2, it becomes "2:Input".

Relationship to Specifications:
- **Specifications**: Define *how many* parameters exist and allocate memory
- **parameterUiPrefix**: Defines *how they are named* in the UI

You can use Specifications without `parameterUiPrefix` (manually naming "Input 1", "Input 2"), but `parameterUiPrefix` is the standard approach for high-count or variable-count parameter lists.
</parameter_ui_prefix>

<parameter_string_callback>
Custom parameter display strings (API v12+).

The `parameterString` callback allows plugins to display custom strings for parameter values instead of the default numeric representation. This is particularly useful for displaying wavetable names, sample names, or other text-based parameter values.

```cpp
struct _NT_factory {
    // ...
    /*
     * Called by the host to allow the algorithm to return a string to be displayed
     * for a parameter other than the default numeric value.
     * Called for parameters of type kNT_unitHasStrings and kNT_unitConfirm.
     * The plug-in should fill buff[] with a NULL-terminated string and
     * return its length, or simply return 0 to use the default numeric value.
     * The size of buff is guaranteed to be at least kNT_parameterStringSize bytes.
     */
    int (*parameterString)(_NT_algorithm* self, int p, int v, char* buff);
};

// Buffer size constant
enum { kNT_parameterStringSize = 64 };
```

Parameter Units that trigger parameterString():
- `kNT_unitHasStrings` - Displays the returned string, falls back to numeric if 0 returned
- `kNT_unitConfirm` - Same as HasStrings, but requires user confirmation before value change

Implementation Example (Wavetable Names):
```cpp
// Parameter definition - use kNT_unitHasStrings
static const _NT_parameter parameters[] = {
    { .name = "Wavetable", .min = 0, .max = 32767, .def = 0,
      .unit = kNT_unitHasStrings, .scaling = 0, .enumStrings = NULL },
    // ...
};

// Callback implementation
int parameterString(_NT_algorithm* self, int p, int v, char* buff) {
    if (p == kParamWavetable) {
        _NT_wavetableInfo info;
        NT_getWavetableInfo(v, info);
        if (info.name) {
            strncpy(buff, info.name, kNT_parameterStringSize - 1);
            buff[kNT_parameterStringSize - 1] = 0;
            return strlen(buff);
        }
    }
    return 0;  // Use default numeric display
}

// Register in factory
static const _NT_factory factory = {
    // ...
    .parameterString = parameterString,
};
```

Implementation Example (Sample Folders and Files):
```cpp
int parameterString(_NT_algorithm* self, int p, int v, char* buff) {
    _myAlgorithm* pThis = (_myAlgorithm*)self;

    switch (p) {
    case kParamFolder:
    {
        _NT_wavFolderInfo folderInfo;
        NT_getSampleFolderInfo(v, folderInfo);
        if (folderInfo.name) {
            strncpy(buff, folderInfo.name, kNT_parameterStringSize - 1);
            buff[kNT_parameterStringSize - 1] = 0;
            return strlen(buff);
        }
    }
        break;
    case kParamSample:
    {
        _NT_wavInfo info;
        NT_getSampleFileInfo(pThis->v[kParamFolder], v, info);
        if (info.name) {
            strncpy(buff, info.name, kNT_parameterStringSize - 1);
            buff[kNT_parameterStringSize - 1] = 0;
            return strlen(buff);
        }
    }
        break;
    }
    return 0;
}
```

Key Points:
- Return the string length on success, or 0 to fall back to default numeric display
- Always null-terminate the buffer
- Buffer size is guaranteed to be at least 64 bytes (kNT_parameterStringSize)
- The `v` parameter is the parameter value being queried (useful for looking up names)
- Works with NT_getWavetableInfo(), NT_getSampleFolderInfo(), NT_getSampleFileInfo()
</parameter_string_callback>
</parameter_system>

<memory_management>
<memory_structures>
```cpp
// Requirements
struct _NT_algorithmRequirements {
    uint32_t numParameters;
    uint32_t sram;
    uint32_t dram;
    uint32_t dtc;
    uint32_t itc;
};

// Pointers
struct _NT_algorithmMemoryPtrs {
    uint8_t* sram;
    uint8_t* dram;
    uint8_t* dtc;
    uint8_t* itc;
};
```
</memory_structures>

<dtc_pattern>
Put frequently-accessed data in DTC for performance.

```cpp
struct _myAlgorithm_DTC {
    uint32_t phase;
    float filterState[4];
    float delayLine[1024];
};

// In construct():
_myAlgorithm_DTC* dtc = (_myAlgorithm_DTC*)ptrs.dtc;
memset(dtc, 0, sizeof(_myAlgorithm_DTC));

// In step():
_myAlgorithm_DTC* dtc = pThis->dtc;
dtc->phase += dtc->increment;
```
</dtc_pattern>
</memory_management>

<audio_bus_system>
<bus_layout>
- 64 busses total (numbered 1-64 in parameters, 0-63 in arrays)
- Bus count constant: `kNT_lastBus` (= 64 = 12 input + 8 output + 44 aux)
- All busses arranged sequentially in memory
- Each bus contains `numFrames` samples
</bus_layout>

<accessing_busses>
```cpp
int numFrames = numFramesBy4 * 4;

// Input (parameter value is 1-based)
const float* in = busFrames + (pThis->v[kParamInput] - 1) * numFrames;

// Output
float* out = busFrames + (pThis->v[kParamOutput] - 1) * numFrames;

// Output mode (0 = add, 1 = replace)
bool replace = pThis->v[kParamOutputMode];

// Process
for (int i = 0; i < numFrames; ++i) {
    if (replace)
        out[i] = processedSample;
    else
        out[i] += processedSample;
}
```
</accessing_busses>

<stereo_example>
```cpp
const float* inL = busFrames + (pThis->v[kParamInputL] - 1) * numFrames;
const float* inR = busFrames + (pThis->v[kParamInputR] - 1) * numFrames;
float* outL = busFrames + (pThis->v[kParamOutputL] - 1) * numFrames;
float* outR = busFrames + (pThis->v[kParamOutputR] - 1) * numFrames;
```
</stereo_example>
</audio_bus_system>

<midi_handling>
<channel_messages>
```cpp
void midiMessage(_NT_algorithm* self, uint8_t b0, uint8_t b1, uint8_t b2)
{
    int status = b0 & 0xf0;
    int channel = b0 & 0x0f;

    switch (status) {
        case 0x80:  // Note off
            // Release note
            break;

        case 0x90:  // Note on
            if (b2 > 0) {
                float freq = exp2f((b1 - 69)/12.0f) * 440.0f;
                // Trigger note
            } else {
                // Note off (velocity 0)
            }
            break;

        case 0xb0:  // Control Change
            // Handle CC
            break;
    }
}
```
</channel_messages>

<sending_midi>
```cpp
// Destinations (bitmask)
kNT_destinationBreakout   // MIDI breakout jack
kNT_destinationSelectBus  // Select bus
kNT_destinationUSB        // USB MIDI
kNT_destinationInternal   // Internal routing

// Functions
NT_sendMidiByte(destination, b0);
NT_sendMidi2ByteMessage(destination, b0, b1);
NT_sendMidi3ByteMessage(destination, b0, b1, b2);

// Example: Send to all destinations
NT_sendMidi3ByteMessage(~0, 0x90, 60, 127);  // Note on C4

// API v9+: Send SysEx
NT_sendMidiSysEx(destination, data, length);
```
</sending_midi>
</midi_handling>

<display_and_drawing>
<screen_specs>
- Resolution: 256x64 pixels
- Format: 4-bit grayscale (0-15)
- Memory: `NT_screen[128*64]` (2 pixels per byte)
</screen_specs>

<text_drawing>
```cpp
void NT_drawText(int x, int y, const char* str,
                int colour = 15,
                _NT_textAlignment align = kNT_textLeft,
                _NT_textSize size = kNT_textNormal);
```

**IMPORTANT:** The `y` parameter is the text **baseline**, not the top of the text.
To place text with its top at pixel row T, use `y = T + font_height`:
- `kNT_textTiny`: height 5px, so `y = T + 5`
- `kNT_textNormal`: height 8px, so `y = T + 8`
- `kNT_textLarge`: height 21px, so `y = T + 21`

Text Sizes:
- `kNT_textTiny` - 3x5 pixel font
- `kNT_textNormal` - 8 point bitmapped
- `kNT_textLarge` - 21 point antialiased

Alignments:
- `kNT_textLeft`
- `kNT_textCentre`
- `kNT_textRight`
</text_drawing>

<shape_drawing>
```cpp
// Integer coordinates
void NT_drawShapeI(_NT_shape shape, int x0, int y0, int x1, int y1, int colour=15);

// Float coordinates (antialiased)
void NT_drawShapeF(_NT_shape shape, float x0, float y0, float x1, float y1, float colour=15);
```

Shapes:
- `kNT_point`
- `kNT_line`
- `kNT_box` - Unfilled rectangle
- `kNT_rectangle` - Filled rectangle
- `kNT_circle` - Unfilled circle
</shape_drawing>

<direct_screen_access>
```cpp
extern uint8_t NT_screen[128*64];

// Each byte contains two 4-bit pixels
// Example: Draw horizontal line
for (int i = 0; i < 100; ++i)
    NT_screen[128 * 20 + i] = 0xa5;  // Two pixels: 10 and 5
```
</direct_screen_access>
</display_and_drawing>

<custom_ui_details>
<ui_data_structure>
```cpp
struct _NT_uiData {
    float pots[3];         // Pot positions [0.0-1.0]
    uint16_t buttons;      // Current button states
    uint16_t lastButtons;  // Previous button states
    int8_t encoders[2];    // Encoder change ±1 or 0
    uint8_t potChange;     // Bitmask of which pots changed
};
```

Pot Indices:
- `kNT_potL` (0) - Left pot
- `kNT_potC` (1) - Center pot
- `kNT_potR` (2) - Right pot

Button Bits:
- `kNT_button1`, `kNT_button2`, `kNT_button3`, `kNT_button4`
- `kNT_potButtonL`, `kNT_potButtonC`, `kNT_potButtonR`
- `kNT_encoderButtonL`, `kNT_encoderButtonR`
</ui_data_structure>

<custom_ui_functions>
```cpp
bool hasCustomUi(_NT_algorithm* self) {
    return true;
}

void customUi(_NT_algorithm* self, const _NT_uiData& data) {
    if (data.potChange & kNT_potC) {
        int value = (int)(data.pots[1] * 100.0f);
        NT_setParameterFromUi(NT_algorithmIndex(self),
                             kParamGain + NT_parameterOffset(),
                             value);
    }
}

void setupUi(_NT_algorithm* self, _NT_float3& pots) {
    // Initialize pot positions for soft takeover
    pots[1] = self->v[kParamGain] * 0.01f;
}
```
</custom_ui_functions>
</custom_ui_details>

<global_resources>
<nt_globals>
```cpp
struct _NT_globals {
    uint32_t sampleRate;           // Sample rate in Hz
    uint32_t maxFramesPerStep;     // Max frames per step() call
    float* workBuffer;             // Temporary buffer (doesn't persist)
    uint32_t workBufferSizeBytes;  // Work buffer size
};

extern const _NT_globals NT_globals;
```

Usage:
```cpp
float sr = NT_globals.sampleRate;
float* temp = NT_globals.workBuffer;
```
</nt_globals>
</global_resources>

<json_serialization>
Save and restore custom algorithm state for presets (API v7+).

<json_stream>
Output stream for writing JSON data.

```cpp
class _NT_jsonStream {
    // Array handling
    void openArray(void);
    void closeArray(void);

    // Object handling
    void openObject(void);
    void closeObject(void);
    void addMemberName(const char* str);

    // Primitives
    void addNumber(int v);
    void addNumber(float v);
    void addString(const char* str);
    void addFourCC(uint32_t v);   // Four character code as string
    void addBoolean(bool v);
    void addNull(void);
};
```
</json_stream>

<json_parse>
Parser for reading JSON data.

```cpp
class _NT_jsonParse {
    // Array/Object inspection
    bool numberOfArrayElements(int& num);
    bool numberOfObjectMembers(int& num);

    // Object member handling
    bool matchName(const char* name);  // Returns true if current token matches
    bool skipMember(void);

    // Primitive parsing (return false on failure)
    bool number(int& v);
    bool number(float& v);
    bool string(const char*& str);
    bool boolean(bool& v);
    bool null(void);
};
```
</json_parse>

<serialization_functions>
Add these to your factory:

```cpp
static void serialise(_NT_algorithm* self, _NT_jsonStream& stream) {
    myAlgorithm* pThis = (myAlgorithm*)self;
    // Stream is already within an object - use addMemberName() first
    stream.addMemberName("phase");
    stream.addNumber(pThis->phase);
    stream.addMemberName("active");
    stream.addBoolean(pThis->active);
}

static bool deserialise(_NT_algorithm* self, _NT_jsonParse& parse) {
    myAlgorithm* pThis = (myAlgorithm*)self;
    int numMembers;
    if (!parse.numberOfObjectMembers(numMembers))
        return false;
    for (int i = 0; i < numMembers; ++i) {
        if (parse.matchName("phase")) {
            if (!parse.number(pThis->phase))
                return false;
        } else if (parse.matchName("active")) {
            if (!parse.boolean(pThis->active))
                return false;
        } else {
            if (!parse.skipMember())
                return false;
        }
    }
    return true;
}

// In factory:
.serialise = serialise,
.deserialise = deserialise,
```
</serialization_functions>
</json_serialization>

<slot_interface>
Query and introspect algorithms at runtime (API v9+).

<nt_slot>
Wrapper class for accessing algorithm slot information.

```cpp
class _NT_slot {
public:
    _NT_slot();
    ~_NT_slot();

    // Return the algorithm name
    const char* name(void) const;

    // Return the algorithm guid
    uint32_t guid(void) const;

    // Return the plug-in object if algorithm is a plug-in, else NULL
    _NT_algorithm* plugin(void) const;

    // Return the algorithm's number of parameters
    uint32_t numParameters(void) const;

    // Fetch info about the indexed parameter (returns false if out of range)
    bool parameterInfo(_NT_parameter& info, uint32_t index) const;

    // Return parameter value before any mapping is applied
    int16_t parameterPresetValue(uint32_t index) const;

    // Return parameter value including the effect of any mapping
    int16_t parameterValue(uint32_t index) const;
};
```
</nt_slot>

<query_functions>
```cpp
// Get total number of algorithm slots in the preset
uint32_t NT_algorithmCount(void);

// Populate slot wrapper for the given index
// Returns true if index < NT_algorithmCount()
bool NT_getSlot(_NT_slot& slot, uint32_t index);

// Return the index of the given algorithm, or -1 if not found
int32_t NT_algorithmIndex(const _NT_algorithm* algorithm);
```
</query_functions>

<algorithm_discovery_example>
```cpp
void draw(_NT_algorithm* self) {
    // List all loaded algorithms
    uint32_t count = NT_algorithmCount();
    for (uint32_t i = 0; i < count; i++) {
        _NT_slot slot;
        if (NT_getSlot(slot, i)) {
            char text[64];
            int len = NT_intToString(text, i);
            text[len++] = ':';
            text[len++] = ' ';
            const char* name = slot.name();
            while (*name) text[len++] = *name++;
            text[len] = 0;
            NT_drawText(10, i * 8, text);
        }
    }
}
```
</algorithm_discovery_example>
</slot_interface>

<utility_functions>
<parameter_control>
```cpp
// Set parameter from audio thread (from step(), parameterChanged(), etc.)
void NT_setParameterFromAudio(uint32_t algorithmIndex, uint32_t parameter, int16_t value);

// Set parameter from UI thread (safe from anywhere)
void NT_setParameterFromUi(uint32_t algorithmIndex, uint32_t parameter, int16_t value);

// Get algorithm index
int32_t NT_algorithmIndex(const _NT_algorithm* algorithm);

// Get parameter offset
uint32_t NT_parameterOffset(void);
```
</parameter_control>

<string_formatting>
```cpp
int NT_intToString(char* buffer, int32_t value);
int NT_floatToString(char* buffer, float value, int decimalPlaces=2);
```
</string_formatting>

<profiling>
```cpp
uint32_t NT_getCpuCycleCount(void);
```
</profiling>
</utility_functions>

<sample_file_access>
Access WAV sample files from the MicroSD card.

<sd_card_status>
```cpp
// Check if MicroSD card is mounted
// Plugins should defer card-based activity until mounted
// Built-in algorithms watch for card (un)mount in step()
bool NT_isSdCardMounted(void);
```
</sd_card_status>

<wav_enums>
```cpp
enum _NT_wavProgress {
    kNT_WavNoProgress,    // No progress indicator
    kNT_WavProgress,      // Show progress indicator during read
};

enum _NT_wavChannels {
    kNT_WavMono,
    kNT_WavStereo,
};

enum _NT_wavBits {
    kNT_WavBits8,
    kNT_WavBits16,
    kNT_WavBits24,
    kNT_WavBits32,        // float format
};
```
</wav_enums>

<wav_info_structures>
```cpp
// Folder information
struct _NT_wavFolderInfo {
    const char* name;              // Folder name
    uint32_t    numSampleFiles;    // Number of sample files in folder
};

// Sample file information
struct _NT_wavInfo {
    const char*     name;          // File name
    uint32_t        numFrames;     // Total frames in file
    uint32_t        sampleRate;    // Sample rate in Hz
    _NT_wavChannels channels;      // Mono or stereo
    _NT_wavBits     bits;          // Bit depth
};
```
</wav_info_structures>

<wav_request>
Request structure for reading sample frames.

```cpp
struct _NT_wavRequest {
    uint32_t        folder;        // Folder index (0 to NT_getNumSampleFolders()-1)
    uint32_t        sample;        // Sample index in folder
    void*           dst;           // Destination buffer
    uint32_t        numFrames;     // Number of frames to read
    uint32_t        startOffset;   // Frames to skip at start
    _NT_wavChannels channels;      // Desired channels (converted if needed)
    _NT_wavBits     bits;          // Desired bit depth (converted if needed)
    _NT_wavProgress progress;      // Whether to show progress indicator
    void            (*callback)(void*, bool);  // Called when complete (data, success)
    void*           callbackData;  // Passed to callback
};
```

Important notes:
- Request object must persist until callback is called (don't use stack allocation)
- If channels/bits don't match file, automatic conversion is performed
- Returns true if read was successfully initiated
- Callback is NOT called if function returns false
</wav_request>

<wav_functions>
```cpp
// Get number of sample folders
uint32_t NT_getNumSampleFolders(void);

// Get info about a folder
void NT_getSampleFolderInfo(uint32_t folder, _NT_wavFolderInfo& info);

// Get info about a sample file
void NT_getSampleFileInfo(uint32_t folder, uint32_t sample, _NT_wavInfo& info);

// Read sample frames (asynchronous with callback)
bool NT_readSampleFrames(const _NT_wavRequest& request);
```
</wav_functions>

<wav_example>
```cpp
struct _myAlgorithm : public _NT_algorithm {
    _NT_wavRequest wavRequest;
    float* sampleBuffer;
    uint32_t sampleFrames;
    bool sampleLoaded;

    static void loadCallback(void* data, bool success) {
        _myAlgorithm* pThis = (_myAlgorithm*)data;
        pThis->sampleLoaded = success;
    }
};

void loadSample(_myAlgorithm* pThis, uint32_t folder, uint32_t sample) {
    _NT_wavInfo info;
    NT_getSampleFileInfo(folder, sample, info);

    pThis->sampleFrames = info.numFrames;
    pThis->sampleLoaded = false;

    pThis->wavRequest.folder = folder;
    pThis->wavRequest.sample = sample;
    pThis->wavRequest.dst = pThis->sampleBuffer;
    pThis->wavRequest.numFrames = info.numFrames;
    pThis->wavRequest.startOffset = 0;
    pThis->wavRequest.channels = kNT_WavMono;
    pThis->wavRequest.bits = kNT_WavBits32;
    pThis->wavRequest.progress = kNT_WavProgress;
    pThis->wavRequest.callback = _myAlgorithm::loadCallback;
    pThis->wavRequest.callbackData = pThis;

    NT_readSampleFrames(pThis->wavRequest);
}
```
</wav_example>
</sample_file_access>

<wavetable_access>
Load and evaluate wavetables from SD card. Include `<distingnt/wav.h>`.

<wavetable_structures>
```cpp
struct _NT_wavetableInfo {
    const char* name;
};

struct _NT_wavetableRequest {
    // Inputs
    uint32_t    index;          // Wavetable index (0 to NT_getNumWavetables()-1)
    int16_t*    table;          // Buffer to hold wavetable data
    uint32_t    tableSize;      // Max frames buffer can hold
    void        (*callback)(void*);  // Called when load completes
    void*       callbackData;

    // Outputs (populated after load)
    bool        error;          // True if load failed
    bool        usingMipMaps;   // True if mipmaps available
    uint32_t    numWaves;       // Number of waves in table
    uint32_t    waveLength;     // Frames per wave
};

struct _NT_wavetableEvaluation {
    float       phase;          // Oscillator phase [0.0, 1.0)
    float       offset;         // Wave position [0, numWaves-1)
    float       frequency;      // Oscillator frequency in Hz
    uint32_t    mipmapSize;     // Output: chosen mipmap size
};
```
</wavetable_structures>

<wavetable_functions>
```cpp
uint32_t NT_getNumWavetables(void);
void NT_getWavetableInfo(uint32_t index, _NT_wavetableInfo& info);
bool NT_readWavetable(_NT_wavetableRequest& request);
float NT_evaluateWavetable(const _NT_wavetableRequest& request, _NT_wavetableEvaluation& eval);
```
</wavetable_functions>

<wavetable_mipmap_layout>
If `usingMipMaps` is true, downsampled versions are available:
- Offset for size s: `s * numWaves`
- 1x1 at `1 * numWaves`, 2x2 at `2 * numWaves`, 64x64 at `64 * numWaves`
- Full table at `waveLength * numWaves`

Access 64-sample mipmap for wave N:
```cpp
const int16_t* mip64 = table + 64 * (request.numWaves + waveIndex);
```
</wavetable_mipmap_layout>

<wavetable_example>
```cpp
static constexpr int kWavetableBufferSize = 256 * 2048;

struct _myAlgorithm : public _NT_algorithm {
    _NT_wavetableRequest wtRequest;
    int16_t* wavetableBuffer;
    bool wtLoading, wtLoaded;

    static void wtCallback(void* data) {
        _myAlgorithm* p = (_myAlgorithm*)data;
        p->wtLoading = false;
        p->wtLoaded = !p->wtRequest.error;
    }
};

// In construct():
alg->wavetableBuffer = (int16_t*)ptrs.dram;
alg->wtRequest.table = alg->wavetableBuffer;
alg->wtRequest.tableSize = kWavetableBufferSize;
alg->wtRequest.callback = _myAlgorithm::wtCallback;
alg->wtRequest.callbackData = alg;

// In step() - watch for SD card mount:
if (NT_isSdCardMounted() && !cardWasMounted) {
    params[kParamWavetable].max = NT_getNumWavetables() - 1;
    NT_updateParameterDefinition(NT_algorithmIndex(self), kParamWavetable);
    wtRequest.index = v[kParamWavetable];
    NT_readWavetable(wtRequest);
    wtLoading = true;
}
```
</wavetable_example>
</wavetable_access>

<sample_streaming>
Stream sample playback without loading entire files into memory (API v11+).

Include `<distingnt/wav.h>` for streaming functions.

<stream_structures>
```cpp
// Opaque pointer to stream structure
// Allocate using NT_globals.streamSizeBytes
typedef void* _NT_stream;

// Round robin mode for samples
enum _NT_roundRobinMode {
    kNT_RRModeSequential,
    kNT_RRModeRandom,
    kNT_RRModeRandom2,
    kNT_RRModeRandom3,
    kNT_numRRModes,
};

// Stream open parameters
struct _NT_streamOpenData {
    void*               streamBuffer;   // Buffer of size NT_globals.streamBufferSizeBytes
    uint32_t            folder;         // Sample folder index
    uint32_t            sample;         // Sample index within folder
    float               velocity;       // Velocity 0.0-1.0 for velocity switching
    uint32_t            startOffset;    // Start position in sample frames
    bool                reverse;        // Start playback in reverse
    _NT_roundRobinMode  rrMode;         // Round robin mode
};

// Stereo frame type
typedef float _NT_frame[2];
```
</stream_structures>

<stream_functions>
```cpp
// Open a stream for playback
// Returns true on success
bool NT_streamOpen(_NT_stream stream, const _NT_streamOpenData& data);

// Render frames from stream to buffer
// numFrames: maximum frames to render
// speed: playback speed in sample frames per render frame (1.0 = normal)
// Returns: number of frames actually rendered
uint32_t NT_streamRender(_NT_stream stream, _NT_frame* renderBuffer,
                         uint32_t numFrames, float speed);
```
</stream_functions>

<stream_globals>
Two new globals for streaming memory allocation:

```cpp
struct _NT_globals {
    // ... existing fields ...
    uint32_t streamSizeBytes;       // Size of _NT_stream structure
    uint32_t streamBufferSizeBytes; // Size of stream buffer for _NT_streamOpenData
};
```
</stream_globals>

<stream_example>
```cpp
struct _myAlgorithm : public _NT_algorithm {
    _NT_stream stream;           // Opaque stream handle
    void* streamBuffer;          // Buffer for streaming
    _NT_frame* renderBuffer;     // Output buffer
    bool streamActive;
};

// In calculateRequirements():
req.dram = NT_globals.streamSizeBytes +
           NT_globals.streamBufferSizeBytes +
           sizeof(_NT_frame) * NT_globals.maxFramesPerStep;

// In construct():
uint8_t* mem = ptrs.dram;
alg->stream = (_NT_stream)mem;
mem += NT_globals.streamSizeBytes;
alg->streamBuffer = mem;
mem += NT_globals.streamBufferSizeBytes;
alg->renderBuffer = (_NT_frame*)mem;
alg->streamActive = false;

// Start playback:
_NT_streamOpenData openData = {
    .streamBuffer = pThis->streamBuffer,
    .folder = pThis->v[kParamFolder],
    .sample = pThis->v[kParamSample],
    .velocity = 1.0f,
    .startOffset = 0,
    .reverse = false,
    .rrMode = kNT_RRModeSequential
};
if (NT_streamOpen(pThis->stream, openData)) {
    pThis->streamActive = true;
}

// In step() - render audio:
if (pThis->streamActive) {
    float speed = 1.0f;  // Normal playback speed
    uint32_t rendered = NT_streamRender(pThis->stream, pThis->renderBuffer,
                                        numFrames, speed);
    if (rendered < numFrames) {
        pThis->streamActive = false;  // End of sample
    }

    // Copy to output bus (stereo)
    for (uint32_t i = 0; i < rendered; ++i) {
        outL[i] = pThis->renderBuffer[i][0];
        outR[i] = pThis->renderBuffer[i][1];
    }
}
```
</stream_example>

Key Points:
- Streaming is memory-efficient for long samples (doesn't load entire file)
- Speed parameter allows pitch shifting (2.0 = octave up, 0.5 = octave down)
- Returns 0 when end of sample reached (check for playback completion)
- Use with parameterString() to display folder/sample names in UI
- Round robin modes useful for drum triggers and instruments
</sample_streaming>

<microtuning>
Microtuning / Scala Files

Load and parse .scl (Scala) tuning files from the SD card. Include `<distingnt/microtuning.h>`.

<scl_note>
Represents one note in a Scala file. This is a union -- call `isRatio()` to determine which representation the note uses.

```cpp
union _NT_sclNote
{
    double octaves;         // cents/1200 (for float-specified notes)
    struct {
        int32_t numeratorValue;
        int32_t denominatorValue;
    };

    bool     isRatio(void) const;       // true if note was specified as a ratio
    uint32_t numerator(void) const;     // ratio numerator (only valid if isRatio())
    uint32_t denominator(void) const;   // ratio denominator (only valid if isRatio())
};
```

Usage:
- If `isRatio()` returns false, read `octaves` (a double equal to cents/1200). Multiply by 1200 to get cents, or use directly as an exponent: `freq = baseFreq * pow(2.0, note.octaves)`.
- If `isRatio()` returns true, use `numerator()` and `denominator()` to get the just-intonation ratio. Frequency = `baseFreq * (double)note.numerator() / (double)note.denominator()`.
</scl_note>

<scl_info>
Returned by `NT_getSclInfo()` for display purposes.

```cpp
struct _NT_sclInfo
{
    const char* name;       // Scale name (for UI display)
};
```
</scl_info>

<scl_request>
Request structure for asynchronous Scala file loading via `NT_readScl()`.

```cpp
struct _NT_sclRequest
{
    // Request inputs
    uint32_t        index;              // Index of the scl file to load (0 to NT_getNumScl()-1)
    _NT_sclNote*    notes;              // Pointer to buffer to hold parsed notes
    uint32_t        maxNotes;           // Maximum number of notes buffer can hold
    char*           nameBuffer;         // Buffer for scale name (can be NULL)
    size_t          nameBufferSize;     // Size of nameBuffer
    char*           descriptionBuffer;  // Buffer for scale description (can be NULL)
    size_t          descriptionBufferSize; // Size of descriptionBuffer
    void            (*callback)(void*); // Called when read completes
    void*           callbackData;       // Passed to callback

    // Request outputs (populated after callback)
    bool            error;              // True if load failed
    uint32_t        numNotes;           // Number of notes parsed from the scl file
};
```

Important notes:
- The request object must persist until the callback fires (don't use stack allocation)
- Name and description buffers are optional (pass NULL if not needed)
- The callback is NOT called if `NT_readScl()` returns false
- After callback, check `error` before using `notes`/`numNotes`
</scl_request>

<scl_functions>
```cpp
// Get the number of .scl files on the SD card
uint32_t NT_getNumScl(void);

// Get info (name) about a specific .scl file
void NT_getSclInfo(uint32_t index, _NT_sclInfo& info);

// Asynchronously read and parse a .scl file
// Returns true if the read was successfully initiated
// Callback is NOT called if this returns false
bool NT_readScl(_NT_sclRequest& request);
```
</scl_functions>

<scl_sd_card_pattern>
SD Card Mount Detection:

The SD card may not be mounted when your plugin is constructed. You must watch for mount status changes in `step()` using `NT_isSdCardMounted()` (from `<distingnt/wav.h>`), then update the parameter max and trigger loading.

```cpp
// In step():
bool cardMounted = NT_isSdCardMounted();
if (pThis->cardMounted != cardMounted) {
    pThis->cardMounted = cardMounted;
    if (cardMounted) {
        // Update parameter range now that we know how many .scl files exist
        pThis->params[kParamScl].max = NT_getNumScl() - 1;
        NT_updateParameterDefinition(NT_algorithmIndex(self), kParamScl);
        // Trigger initial load
        parameterChanged(self, kParamScl);
    }
}
```

Note: This requires a mutable copy of the parameters array (use `memcpy` in `construct()`), since `NT_updateParameterDefinition()` reads from the algorithm's parameter pointer and the `.max` field needs to be writable.
</scl_sd_card_pattern>

<scl_async_pattern>
Async Callback Pattern:

Use an `awaitingCallback` flag to prevent overlapping reads. Only initiate a new read when the previous one has completed.

```cpp
// Callback function (called from system context when read completes)
static void requestCallback(void* callbackData) {
    _myAlgorithm* pThis = (_myAlgorithm*)callbackData;
    pThis->awaitingCallback = false;
}

// In parameterChanged():
case kParamScl:
    if (!pThis->awaitingCallback) {
        pThis->request.index = pThis->v[kParamScl];
        if (NT_readScl(pThis->request))
            pThis->awaitingCallback = true;
    }
    break;
```
</scl_async_pattern>

<scl_parameter_display>
Parameter Display with parameterString():

Use `kNT_unitConfirm` for the scale selector parameter and implement `parameterString()` to show scale names. The confirm unit means the user must confirm before the value changes (useful since loading triggers an async file read).

```cpp
// Parameter definition
{ .name = "Scl file", .min = 0, .max = 32767, .def = 0,
  .unit = kNT_unitConfirm, .scaling = 0, .enumStrings = NULL },

// parameterString callback
int parameterString(_NT_algorithm* self, int p, int v, char* buff) {
    if (p == kParamScl) {
        _NT_sclInfo info;
        NT_getSclInfo(v, info);
        if (info.name) {
            strncpy(buff, info.name, kNT_parameterStringSize - 1);
            buff[kNT_parameterStringSize - 1] = 0;
            return strlen(buff);
        }
    }
    return 0;
}
```
</scl_parameter_display>
</microtuning>

<size_optimization>
Inspect size and memory placement for the pinned firmware rather than relying on a fixed historical byte limit. Firmware 1.16 increased the program memory available to plug-ins, and future firmware may change it again. Optimize when inspection or the module's plug-in scan reports a real constraint, while keeping the audio path bounded throughout development.

<size_analysis>
```bash
arm-none-eabi-nm --print-size --size-sort -C plugins/myplugin.o
```
</size_analysis>

<size_reduction_flags>
Makefile flags for minimal .text:
```makefile
CFLAGS += -Os \
          -ffunction-sections \
          -fdata-sections \
          -fno-unwind-tables \
          -fno-asynchronous-unwind-tables
```
Note: -ffunction-sections/-fdata-sections enable dead code elimination when distingNT links the final binary.
</size_reduction_flags>

<size_tips>
- Use `sqrt`, `sin`, `cos`, `tanh`, `pow` NOT `sqrtf`, `sinf`, etc. - C++ overloads inline to `__builtin_*` (single FPU instruction), while `*f` versions call library
- Avoid `std::` containers and algorithms
- Use `static` for internal-linkage functions
- Prefer switch over if-else chains
- Inline tiny functions, don't inline large ones
- Minimize string literals
- Share code paths where possible
</size_tips>
</size_optimization>

<github_actions>
GitHub Actions workflow for automated builds and releases. Use the maintained [templates/release.yaml](templates/release.yaml) rather than duplicating a workflow here.

<release_workflow>
Copy `templates/release.yaml` to `.github/workflows/release.yaml`, replace every `my_plugin` placeholder, and ensure the repository's Makefile supports `hardware` and `inspect`. The maintained workflow packages the exact MicroSD layout, publishes a downloadable artifact for manual runs, and creates a GitHub Release only for `v*` tags.
</release_workflow>

<release_usage>
Tag and push to trigger release:
```bash
git tag v1.0.0
git push origin v1.0.0
```

Do this only after the fact-check, automated verification, live-test evidence, and explicit production-release approval in [production-workflow.md](production-workflow.md). After the hosted job succeeds, download and inspect the published archive and its ARM object.
</release_usage>
</github_actions>

<macros_and_constants>
<guid_creation>
```cpp
#define NT_MULTICHAR(a, b, c, d) \
    (((uint32_t)a << 0) | ((uint32_t)b << 8) | \
     ((uint32_t)c << 16) | ((uint32_t)d << 24))

// The official rule is at least one capital letter.
.guid = NT_MULTICHAR('M', 'y', 'F', 'x')

// Optional community convention: [developer namespace][algorithm ID]
.guid = NT_MULTICHAR('T', 'h', 'G', 'R')  // thorinside-owned algorithm
```

GUID rules:
- **Must** contain at least one capital letter; all lowercase is reserved for built-in firmware algorithms.
- Must remain stable and should be collision-free.
- A two-character developer namespace plus two-character algorithm ID is recommended but not required by the API.
- Preserve the owning repository's convention; use `Th` only for thorinside-owned projects.
- See [GUID-CONVENTION.md](GUID-CONVENTION.md).
</guid_creation>

<array_size>
```cpp
#define ARRAY_SIZE(x) (sizeof(x) / sizeof((x)[0]))
```
</array_size>

<api_version>
```cpp
enum _NT_version {
    kNT_apiVersion1 = 1,
    kNT_apiVersion2,
    kNT_apiVersion3,   // Adds MIDI handling
    kNT_apiVersion4,   // Adds specifications
    kNT_apiVersion5,   // Adds tags
    kNT_apiVersion6,   // Adds custom UI support
    kNT_apiVersion7,   // Adds serialisation
    kNT_apiVersion8,   // hasCustomUi() returns uint32_t bitmask
    kNT_apiVersion9,   // Adds midiSysEx
    kNT_apiVersion10,  // Adds parameterUiPrefix callback
    kNT_apiVersion11,  // Adds WAV streaming (NT_streamOpen, NT_streamRender)
    kNT_apiVersion12,  // Adds parameterString() callback
    kNT_apiVersion13,  // Adds bus count constants, NT_updateParameterPages()
    kNT_apiVersionCurrent = kNT_apiVersion13
};

// Minimum buffer size for parameterUiPrefix callback
enum { kNT_parameterUiPrefixSize = 16 };

// Minimum buffer size for parameterString callback
enum { kNT_parameterStringSize = 64 };
```
</api_version>
</macros_and_constants>

<common_patterns>
<smooth_parameter_change>
```cpp
float target = pThis->v[kParamGain] / 100.0f;
pThis->currentGain += (target - pThis->currentGain) * 0.01f;
```
</smooth_parameter_change>

<trigger_detection>
```cpp
if (clock[i] > 1.0f && pThis->prevClock <= 1.0f) {
    // Rising edge detected
}
pThis->prevClock = clock[i];
```
</trigger_detection>

<soft_clipping>
```cpp
float softClip(float x) {
    return tanhf(x * 0.5f) * 2.0f;
}
```
</soft_clipping>

<hard_clipping>
```cpp
float hardClip(float x) {
    if (x > 5.0f) return 5.0f;
    if (x < -5.0f) return -5.0f;
    return x;
}
```
</hard_clipping>
</common_patterns>

<best_practices>
1. Always multiply numFramesBy4 by 4 to get actual frame count
2. Subtract 1 from parameter values when accessing busses (1-based to 0-based)
3. Respect output mode - check replace flag and use += or = accordingly
4. GUID must have capital letter - lowercase reserved for built-ins
5. Set parameter pointers in construct() - assign `parameters` and `parameterPages`
6. Precompute in parameterChanged() - avoid expensive calculations in step()
7. Use DTC for hot data - frequently accessed variables and small buffers
8. Initialize all memory - use memset or explicit initialization
9. Check array bounds - prevent crashes from out-of-bounds access
10. Use NT_globals.workBuffer for temporary storage that doesn't need to persist
</best_practices>
