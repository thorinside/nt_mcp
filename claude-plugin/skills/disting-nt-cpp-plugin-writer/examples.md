<objective>
Essential code snippets and DSP building blocks for distingNT C++ plugin development.
</objective>

<minimal_plugin_structure>
```cpp
#include <distingnt/api.h>
#include <new>

struct _myAlgorithm : public _NT_algorithm {};

enum { kParamInput, kParamOutput, kParamOutputMode, kParamGain };

static const _NT_parameter parameters[] = {
    NT_PARAMETER_AUDIO_INPUT("Input", 1, 1)
    NT_PARAMETER_AUDIO_OUTPUT_WITH_MODE("Output", 1, 13)
    { .name = "Gain", .min = 0, .max = 100, .def = 50, .unit = kNT_unitPercent }
};

void calculateRequirements(_NT_algorithmRequirements& req, const int32_t* specs) {
    req.numParameters = ARRAY_SIZE(parameters);
    req.sram = sizeof(_myAlgorithm);
}

_NT_algorithm* construct(const _NT_algorithmMemoryPtrs& ptrs,
                        const _NT_algorithmRequirements& req,
                        const int32_t* specs) {
    _myAlgorithm* alg = new (ptrs.sram) _myAlgorithm();
    alg->parameters = parameters;
    return alg;
}

void step(_NT_algorithm* self, float* busFrames, int numFramesBy4) {
    _myAlgorithm* pThis = (_myAlgorithm*)self;
    int numFrames = numFramesBy4 * 4;
    const float* in = busFrames + (pThis->v[kParamInput] - 1) * numFrames;
    float* out = busFrames + (pThis->v[kParamOutput] - 1) * numFrames;
    bool replace = pThis->v[kParamOutputMode];
    float gain = pThis->v[kParamGain] / 100.0f;

    for (int i = 0; i < numFrames; ++i)
        out[i] = replace ? (in[i] * gain) : (out[i] + in[i] * gain);
}

static const _NT_factory factory = {
    .guid = NT_MULTICHAR('M', 'y', 'F', 'x'),
    .name = "My Effect",
    .calculateRequirements = calculateRequirements,
    .construct = construct,
    .step = step,
    .tags = kNT_tagEffect,
};

uintptr_t pluginEntry(_NT_selector selector, uint32_t data) {
    switch (selector) {
        case kNT_selector_version: return kNT_apiVersionCurrent;
        case kNT_selector_numFactories: return 1;
        case kNT_selector_factoryInfo: return (uintptr_t)((data == 0) ? &factory : NULL);
    }
    return 0;
}
```
</minimal_plugin_structure>

<common_parameter_types>
```cpp
// Audio/CV I/O
NT_PARAMETER_AUDIO_INPUT("Input", 1, 1)
NT_PARAMETER_AUDIO_OUTPUT_WITH_MODE("Output", 1, 13)
NT_PARAMETER_CV_INPUT("CV", 0, 0)

// Numeric
{ .name = "Gain", .min = 0, .max = 100, .def = 50, .unit = kNT_unitPercent }
{ .name = "Freq", .min = 20, .max = 20000, .def = 440, .unit = kNT_unitHz }
{ .name = "Time", .min = 1, .max = 5000, .def = 100, .unit = kNT_unitMs }

// Enum
static const char* opts[] = {"A", "B", "C", NULL};
{ .name = "Mode", .min = 0, .max = 2, .def = 0, .unit = kNT_unitEnum, .enumStrings = opts }
```
</common_parameter_types>

<memory_allocation_patterns>
<simple_sram_only>
```cpp
// Simple: SRAM only
req.sram = sizeof(_myAlgorithm);
req.dram = 0; req.dtc = 0; req.itc = 0;
```
</simple_sram_only>

<with_dtc_for_hot_data>
```cpp
// With DTC for hot data
req.sram = sizeof(_myAlgorithm);
req.dtc = sizeof(_myAlgorithm_DTC);
```
</with_dtc_for_hot_data>

<with_dram_for_large_buffers>
```cpp
// With DRAM for large buffers
req.sram = sizeof(_myAlgorithm);
req.dram = 48000 * sizeof(float);  // 1 sec buffer
req.dtc = sizeof(_myAlgorithm_DTC);
```
</with_dram_for_large_buffers>

<construction_with_dtc>
```cpp
// Construction with DTC
_myAlgorithm* alg = new (ptrs.sram) _myAlgorithm((_myAlgorithm_DTC*)ptrs.dtc);
```
</construction_with_dtc>

<construction_with_dram>
```cpp
// Construction with DRAM
_myAlgorithm_DRAM* dram = (_myAlgorithm_DRAM*)ptrs.dram;
memset(dram->buffer, 0, sizeof(dram->buffer));
```
</construction_with_dram>
</memory_allocation_patterns>

<bus_access_patterns>
<single_input_single_output>
```cpp
// Single input, single output
int numFrames = numFramesBy4 * 4;
const float* in = busFrames + (pThis->v[kParamInput] - 1) * numFrames;
float* out = busFrames + (pThis->v[kParamOutput] - 1) * numFrames;
bool replace = pThis->v[kParamOutputMode];
```
</single_input_single_output>

<stereo>
```cpp
// Stereo
const float* inL = busFrames + (pThis->v[kParamInputL] - 1) * numFrames;
const float* inR = busFrames + (pThis->v[kParamInputR] - 1) * numFrames;
float* outL = busFrames + (pThis->v[kParamOutputL] - 1) * numFrames;
float* outR = busFrames + (pThis->v[kParamOutputR] - 1) * numFrames;
```
</stereo>

<cv_input>
```cpp
// CV input (same as audio)
const float* cv = busFrames + (pThis->v[kParamCvInput] - 1) * numFrames;
```
</cv_input>
</bus_access_patterns>

<dsp_building_blocks>
<biquad_filter>
```cpp
struct Biquad {
    float b0, b1, b2, a1, a2, z1, z2;

    float process(float x) {
        float y = b0*x + z1;
        z1 = b1*x - a1*y + z2;
        z2 = b2*x - a2*y;
        return y;
    }
};

// Calculate lowpass coeffs
void setLowpass(Biquad& f, float freq, float Q, float sr) {
    float w = 2.0f * M_PI * freq / sr;
    float alpha = sinf(w) / (2.0f * Q);
    float cs = cosf(w);
    float a0 = 1.0f + alpha;
    f.b0 = ((1.0f - cs) / 2.0f) / a0;
    f.b1 = (1.0f - cs) / a0;
    f.b2 = f.b0;
    f.a1 = (-2.0f * cs) / a0;
    f.a2 = (1.0f - alpha) / a0;
    f.z1 = f.z2 = 0;
}
```
</biquad_filter>

<one_pole_lowpass>
```cpp
struct OnePole {
    float state;
    float coeff;

    void setCutoff(float fc, float sr) {
        coeff = 1.0f - expf(-2.0f * M_PI * fc / sr);
        state = 0;
    }

    float process(float x) {
        state += coeff * (x - state);
        return state;
    }
};
```
</one_pole_lowpass>

<delay_line>
```cpp
struct DelayLine {
    float* buffer;
    int size;
    int writePos;

    void init(float* buf, int sz) {
        buffer = buf;
        size = sz;
        writePos = 0;
        memset(buffer, 0, size * sizeof(float));
    }

    float read(int delaySamples) {
        int readPos = (writePos - delaySamples + size) % size;
        return buffer[readPos];
    }

    void write(float sample) {
        buffer[writePos] = sample;
        writePos = (writePos + 1) % size;
    }
};
```
</delay_line>

<envelope_generator>
```cpp
struct ADSR {
    float level;
    float attackRate, releaseRate;
    bool gate;

    void setRates(float attackMs, float releaseMs, float sr) {
        attackRate = 1.0f / (attackMs * sr / 1000.0f);
        releaseRate = 1.0f / (releaseMs * sr / 1000.0f);
    }

    float process() {
        float target = gate ? 1.0f : 0.0f;
        float rate = gate ? attackRate : releaseRate;
        level += (target - level) * rate;
        return level;
    }
};
```
</envelope_generator>

<phase_accumulator_oscillator>
```cpp
struct Oscillator {
    uint32_t phase;
    uint32_t increment;

    void setFreq(float freq, float sr) {
        increment = freq * (1ULL<<32) / sr;
    }

    float saw() {
        phase += increment;
        return (int)phase * (2.0f / (float)(1ULL<<32));
    }

    float square() {
        phase += increment;
        return (int)phase < 0 ? -1.0f : 1.0f;
    }

    float sine() {
        phase += increment;
        return sinf((int)phase * (2.0f * M_PI / (float)(1ULL<<32)));
    }
};
```
</phase_accumulator_oscillator>
</dsp_building_blocks>

<midi_handling>
```cpp
void midiMessage(_NT_algorithm* self, uint8_t b0, uint8_t b1, uint8_t b2) {
    _myAlgorithm* pThis = (_myAlgorithm*)self;

    int status = b0 & 0xf0;
    int channel = b0 & 0x0f;

    // Check channel
    if (channel != (pThis->v[kParamMidiChannel] - 1))
        return;

    switch (status) {
        case 0x90:  // Note on
            if (b2 > 0) {
                float freq = exp2f((b1 - 69) / 12.0f) * 440.0f;
                // Trigger note
            } else {
                // Note off (velocity 0)
            }
            break;

        case 0x80:  // Note off
            // Release note
            break;

        case 0xb0:  // CC
            // Handle CC
            break;
    }
}
```
</midi_handling>

<drawing_basics>
```cpp
bool draw(_NT_algorithm* self) {
    _myAlgorithm* pThis = (_myAlgorithm*)self;

    // Text
    NT_drawText(10, 20, "Title");
    NT_drawText(256, 64, "Right", 15, kNT_textRight, kNT_textLarge);

    // Shapes
    NT_drawShapeI(kNT_line, 10, 30, 100, 30, 15);
    NT_drawShapeI(kNT_rectangle, 10, 40, 100, 50, 12);  // Filled
    NT_drawShapeI(kNT_box, 110, 40, 200, 50, 15);      // Outline

    // Meter
    int width = pThis->v[kParamGain];
    for (int i = 0; i < width; ++i)
        NT_screen[128 * 30 + i] = 0xa5;  // 2 pixels per byte

    return false;  // Show parameter line
}
```
</drawing_basics>

<custom_ui>
<has_custom_ui>
```cpp
bool hasCustomUi(_NT_algorithm* self) {
    return true;
}
```
</has_custom_ui>

<custom_ui_handler>
```cpp
void customUi(_NT_algorithm* self, const _NT_uiData& data) {
    // Pot changed
    if (data.potChange & kNT_potC) {
        int value = (int)(data.pots[1] * 100.0f);
        NT_setParameterFromUi(NT_algorithmIndex(self),
                             kParamGain + NT_parameterOffset(),
                             value);
    }

    // Button pressed
    if ((data.buttons & kNT_button1) && !(data.lastButtons & kNT_button1)) {
        // Button 1 was pressed
    }

    // Encoder turned
    if (data.encoders[0] != 0) {
        // Left encoder: data.encoders[0] is ±1
    }
}
```
</custom_ui_handler>

<setup_ui>
```cpp
void setupUi(_NT_algorithm* self, _NT_float3& pots) {
    // Initialize pot positions for soft takeover
    pots[0] = self->v[kParamValue1] / 100.0f;
    pots[1] = self->v[kParamValue2] / 100.0f;
    pots[2] = self->v[kParamValue3] / 100.0f;
}
```
</setup_ui>
</custom_ui>

<useful_macros_and_functions>
```cpp
// Array size
int n = ARRAY_SIZE(myArray);

// GUID (must have capital letter)
NT_MULTICHAR('M', 'y', 'F', 'x')

// Sample rate
float sr = NT_globals.sampleRate;

// Work buffer (temporary, doesn't persist)
float* temp = NT_globals.workBuffer;
int tempSize = NT_globals.workBufferSizeBytes / sizeof(float);

// String formatting
char buf[32];
NT_intToString(buf, 123);
NT_floatToString(buf, 3.14f, 2);  // 2 decimal places
```
</useful_macros_and_functions>

<common_gotchas>
<wrong_frame_count>
```cpp
// ❌ WRONG: Not multiplying by 4
int numFrames = numFramesBy4;

// ✅ CORRECT: Always multiply by 4
int numFrames = numFramesBy4 * 4;
```
</wrong_frame_count>

<wrong_bus_indexing>
```cpp
// ❌ WRONG: 0-based parameter access
const float* in = busFrames + pThis->v[kParamInput] * numFrames;

// ✅ CORRECT: Parameters are 1-based, subtract 1
const float* in = busFrames + (pThis->v[kParamInput] - 1) * numFrames;
```
</wrong_bus_indexing>

<wrong_output_mode>
```cpp
// ❌ WRONG: Not respecting replace mode
out[i] = in[i] * gain;

// ✅ CORRECT: Check replace flag
if (replace)
    out[i] = in[i] * gain;
else
    out[i] += in[i] * gain;
```
</wrong_output_mode>

<wrong_guid>
```cpp
// ❌ WRONG: All lowercase GUID (reserved for firmware)
.guid = NT_MULTICHAR('m', 'y', 'f', 'x')

// ⚠️  Has capitals but doesn't follow convention
.guid = NT_MULTICHAR('M', 'y', 'f', 'x')

// ✅ CORRECT: [Developer ID][Plugin ID] convention
.guid = NT_MULTICHAR('T', 'h', 'O', 's')  // Thorinside + Oscillator
.guid = NT_MULTICHAR('N', 's', 'F', 'x')  // Nealsanche + Effect
```
</wrong_guid>

<forgot_parameter_pointers>
```cpp
// ❌ WRONG: Forgetting to set parameters
_myAlgorithm* alg = new (ptrs.sram) _myAlgorithm();
return alg;

// ✅ CORRECT: Always set parameter pointers
_myAlgorithm* alg = new (ptrs.sram) _myAlgorithm();
alg->parameters = parameters;
alg->parameterPages = &parameterPages;
return alg;
```
</forgot_parameter_pointers>
</common_gotchas>

<midi_note_to_frequency_conversion>
```cpp
// Standard equal temperament tuning
// MIDI note 69 = A4 = 440Hz
float midiNoteToFreq(int note) {
    return exp2f((note - 69) / 12.0f) * 440.0f;
}

// In oscillator phase increment calculation
uint32_t freqToPhaseInc(float freq) {
    return freq * (1ULL << 32) / NT_globals.sampleRate;
}

// Usage in MIDI handler
case 0x90:  // Note on
    if (b2 > 0) {
        float freq = midiNoteToFreq(b1);
        pThis->dtc->phaseIncrement = freqToPhaseInc(freq);
        pThis->dtc->gate = true;
    } else {
        pThis->dtc->gate = false;  // Note off
    }
    break;
```
</midi_note_to_frequency_conversion>

<audio_rate_timer_pattern>
Precise timing synchronized to sample rate:

```cpp
struct _timerAlgorithm : public _NT_algorithm {
    int32_t countdown;  // Samples until next event
    float lfoPhase;
};

void step(_NT_algorithm* self, float* busFrames, int numFramesBy4) {
    _timerAlgorithm* pThis = (_timerAlgorithm*)self;
    int numSamples = 4 * numFramesBy4;

    pThis->countdown -= numSamples;

    if (pThis->countdown <= 0) {
        // Reload for 2Hz rate
        pThis->countdown = NT_globals.sampleRate / 2;

        // Send MIDI CC
        int value = (int)(pThis->lfoPhase * 127);
        NT_sendMidi3ByteMessage(~0, 0xB0, 1, value);

        // Update phase
        pThis->lfoPhase = fmodf(pThis->lfoPhase + 0.1f, 1.0f);
    }
}
```
</audio_rate_timer_pattern>

<dtc_memory_for_hot_state>
Use DTC (Data Tightly Coupled) memory for performance-critical data:

```cpp
struct _oscillator_DTC {
    uint32_t phase;
    uint32_t phaseIncrement;
    float envelope;
    bool gate;
};

struct _synthAlgorithm : public _NT_algorithm {
    _synthAlgorithm(_oscillator_DTC* dtc_) : dtc(dtc_) {}
    _oscillator_DTC* dtc;  // Fastest memory access
};

void calculateRequirements(_NT_algorithmRequirements& req,
                          const int32_t* specifications) {
    req.sram = sizeof(_synthAlgorithm);
    req.dtc = sizeof(_oscillator_DTC);  // Hot state in DTC
}

_NT_algorithm* construct(const _NT_algorithmMemoryPtrs& ptrs,
                        const _NT_algorithmRequirements& req,
                        const int32_t* specifications) {
    _oscillator_DTC* dtc = (_oscillator_DTC*)ptrs.dtc;
    memset(dtc, 0, sizeof(_oscillator_DTC));

    _synthAlgorithm* alg = new (ptrs.sram) _synthAlgorithm(dtc);
    alg->parameters = parameters;
    return alg;
}
```
</dtc_memory_for_hot_state>

<midi_output_patterns>
Send different types of MIDI messages:

```cpp
// Control Change (CC)
NT_sendMidi3ByteMessage(~0, 0xB0 | channel, ccNumber, value);

// Note On/Off
NT_sendMidi3ByteMessage(~0, 0x90 | channel, note, velocity);

// Program Change
NT_sendMidi2ByteMessage(~0, 0xC0 | channel, program);

// Channel Aftertouch
NT_sendMidi2ByteMessage(~0, 0xD0 | channel, pressure);

// Pitch Bend (14-bit value)
int bend = 0x2000;  // Center = 8192
NT_sendMidi3ByteMessage(~0, 0xE0 | channel, bend & 0x7F, bend >> 7);

// System Real-Time (Clock, Start, Stop, Continue)
NT_sendMidiByte(~0, 0xF8);  // Clock
NT_sendMidiByte(~0, 0xFA);  // Start
NT_sendMidiByte(~0, 0xFC);  // Stop

// Destination bitmask (~0 = all destinations)
// kNT_destinationBreakout | kNT_destinationUSB | kNT_destinationInternal
```
</midi_output_patterns>

<microtuning_example>
Microtuning / Scala file loading:

```cpp
#include <distingnt/api.h>
#include <distingnt/microtuning.h>
#include <distingnt/wav.h>
#include <math.h>
#include <string.h>
#include <new>

enum {
    kParamInput,
    kParamOutput,
    kParamOutputMode,
    kParamScl,
    kNumParams,
};

static const _NT_parameter parameters[] = {
    NT_PARAMETER_CV_INPUT("CV", 1, 1)
    NT_PARAMETER_AUDIO_OUTPUT_WITH_MODE("Output", 1, 13)
    { .name = "Scl file", .min = 0, .max = 32767, .def = 0,
      .unit = kNT_unitConfirm, .scaling = 0, .enumStrings = NULL },
};

static const uint8_t page1[] = { kParamScl };
static const uint8_t page2[] = { kParamInput, kParamOutput, kParamOutputMode };

static const _NT_parameterPage pages[] = {
    { .name = "Microtuning", .numParams = ARRAY_SIZE(page1), .params = page1 },
    { .name = "Routing", .numParams = ARRAY_SIZE(page2), .params = page2 },
};

static const _NT_parameterPages parameterPages = {
    .numPages = ARRAY_SIZE(pages),
    .pages = pages,
};

struct _microtuning : public _NT_algorithm {
    _microtuning() {}
    ~_microtuning() {}

    // Mutable copy of parameters (needed for NT_updateParameterDefinition)
    _NT_parameter   params[kNumParams];

    // Scala request and buffers
    _NT_sclRequest  request;
    _NT_sclNote     notes[100];
    char            name[22];
    char            description[44];

    // State
    bool            cardMounted;
    bool            awaitingCallback;
};

static void requestCallback(void* callbackData) {
    _microtuning* pThis = (_microtuning*)callbackData;
    pThis->awaitingCallback = false;
}

void calculateRequirements(_NT_algorithmRequirements& req, const int32_t* specs) {
    req.numParameters = ARRAY_SIZE(parameters);
    req.sram = sizeof(_microtuning);
    req.dram = 0;
    req.dtc = 0;
    req.itc = 0;
}

_NT_algorithm* construct(const _NT_algorithmMemoryPtrs& ptrs,
                         const _NT_algorithmRequirements& req,
                         const int32_t* specs) {
    static_assert(kNumParams == ARRAY_SIZE(parameters));

    _microtuning* alg = new (ptrs.sram) _microtuning();

    // Set up the scl request buffers
    alg->request.notes = alg->notes;
    alg->request.maxNotes = ARRAY_SIZE(alg->notes);
    alg->request.nameBuffer = alg->name;
    alg->request.nameBufferSize = sizeof(alg->name);
    alg->request.descriptionBuffer = alg->description;
    alg->request.descriptionBufferSize = sizeof(alg->description);
    alg->request.callback = requestCallback;
    alg->request.callbackData = alg;

    // Mutable copy of parameters so we can update .max at runtime
    memcpy(alg->params, parameters, sizeof(parameters));
    alg->parameters = alg->params;
    alg->parameterPages = &parameterPages;

    return alg;
}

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

void parameterChanged(_NT_algorithm* self, int p) {
    _microtuning* pThis = (_microtuning*)self;

    if (p == kParamScl) {
        if (!pThis->awaitingCallback) {
            pThis->request.index = pThis->v[kParamScl];
            if (NT_readScl(pThis->request))
                pThis->awaitingCallback = true;
        }
    }
}

void step(_NT_algorithm* self, float* busFrames, int numFramesBy4) {
    _microtuning* pThis = (_microtuning*)self;

    // SD card mount detection
    bool cardMounted = NT_isSdCardMounted();
    if (pThis->cardMounted != cardMounted) {
        pThis->cardMounted = cardMounted;
        if (cardMounted) {
            pThis->params[kParamScl].max = NT_getNumScl() - 1;
            NT_updateParameterDefinition(NT_algorithmIndex(self), kParamScl);
            parameterChanged(self, kParamScl);
        }
    }

    if (pThis->request.error)
        return;

    int numFrames = numFramesBy4 * 4;
    float* out = busFrames + (pThis->v[kParamOutput] - 1) * numFrames;
    bool replace = pThis->v[kParamOutputMode];

    // Use loaded scale data: pThis->notes[0..pThis->request.numNotes-1]
    // Example: convert note index to frequency ratio
    // for (uint32_t i = 0; i < pThis->request.numNotes; ++i) {
    //     double ratio;
    //     if (pThis->notes[i].isRatio())
    //         ratio = (double)pThis->notes[i].numerator() / pThis->notes[i].denominator();
    //     else
    //         ratio = pow(2.0, pThis->notes[i].octaves);
    //     // Use ratio to compute frequency: freq = baseFreq * ratio;
    // }

    if (replace)
        memset(out, 0, numFrames * sizeof(float));
}

bool draw(_NT_algorithm* self) {
    _microtuning* pThis = (_microtuning*)self;

    char buff[16];
    NT_intToString(buff, pThis->request.numNotes);
    NT_drawText(0, 20, "Notes:");
    NT_drawText(50, 20, buff);
    NT_drawText(0, 30, pThis->name);
    NT_drawText(0, 40, pThis->description);

    return false;
}

static const _NT_factory factory = {
    .guid = NT_MULTICHAR('N', 's', 'M', 't'),
    .name = "Microtuning Example",
    .description = "Loads Scala (.scl) tuning files",
    .numSpecifications = 0,
    .calculateRequirements = calculateRequirements,
    .construct = construct,
    .parameterChanged = parameterChanged,
    .step = step,
    .draw = draw,
    .tags = kNT_tagInstrument,
    .parameterString = parameterString,
};

uintptr_t pluginEntry(_NT_selector selector, uint32_t data) {
    switch (selector) {
        case kNT_selector_version: return kNT_apiVersionCurrent;
        case kNT_selector_numFactories: return 1;
        case kNT_selector_factoryInfo: return (uintptr_t)((data == 0) ? &factory : NULL);
    }
    return 0;
}
```

Key patterns demonstrated:
- `kNT_unitConfirm` parameter for scale selection (requires user confirmation)
- `parameterString()` callback to display scale names via `NT_getSclInfo()`
- SD card mount detection in `step()` with `NT_isSdCardMounted()`
- Mutable parameter copy (`memcpy`) so `.max` can be updated at runtime
- `NT_updateParameterDefinition()` to tell the host the parameter range changed
- Async callback pattern with `awaitingCallback` guard flag
- `_NT_sclNote` union: check `isRatio()` then read either `octaves` or `numerator()`/`denominator()`
</microtuning_example>

<scl_note_to_frequency>
Converting Scala notes to frequency ratios:

```cpp
// Convert a loaded _NT_sclNote to a frequency multiplier relative to the base pitch
double sclNoteToRatio(const _NT_sclNote& note) {
    if (note.isRatio()) {
        // Just intonation ratio (e.g. 3/2 for a perfect fifth)
        return (double)note.numerator() / (double)note.denominator();
    } else {
        // Cents-based (octaves = cents/1200)
        return pow(2.0, note.octaves);
    }
}

// Map a MIDI note to a microtuned frequency
// baseNote: the MIDI note considered the scale root (e.g. 60 for middle C)
// baseFreq: the frequency of the root note (e.g. 261.63 Hz)
float microtuneNote(int midiNote, int baseNote, float baseFreq,
                    const _NT_sclNote* notes, uint32_t numNotes) {
    if (numNotes == 0)
        return baseFreq * exp2f((midiNote - baseNote) / 12.0f);  // fallback: 12-TET

    int offset = midiNote - baseNote;
    int octave = 0;

    // Determine which octave and which scale degree
    if (offset >= 0) {
        octave = offset / (int)numNotes;
        offset = offset % (int)numNotes;
    } else {
        // Handle negative offsets (notes below root)
        octave = (offset - (int)numNotes + 1) / (int)numNotes;
        offset = ((offset % (int)numNotes) + numNotes) % numNotes;
    }

    // The last note in a Scala file defines the interval of equivalence (usually 2/1)
    double octaveRatio = sclNoteToRatio(notes[numNotes - 1]);

    double ratio;
    if (offset == 0) {
        ratio = 1.0;  // Scale root = unison
    } else {
        ratio = sclNoteToRatio(notes[offset - 1]);
    }

    // Apply octave transposition
    ratio *= pow(octaveRatio, octave);

    return (float)(baseFreq * ratio);
}
```
</scl_note_to_frequency>

<dynamic_parameter_pages_example>
Dynamic parameter page resizing (API v13+):

```cpp
#include <distingnt/api.h>
#include <new>
#include <string.h>

// Two modes with different parameter counts
enum { kParamMode, kNumCommonParams };

static const char* modeStrings[] = { "Simple", "Advanced", NULL };

static const _NT_parameter commonParams[] = {
    { .name = "Mode", .min = 0, .max = 1, .def = 0,
      .unit = kNT_unitEnum, .scaling = 0, .enumStrings = modeStrings },
};

// Simple mode: 2 params
static const _NT_parameter simpleParams[] = {
    { .name = "Rate", .min = 1, .max = 100, .def = 50,
      .unit = kNT_unitPercent, .scaling = 0, .enumStrings = NULL },
    { .name = "Depth", .min = 0, .max = 100, .def = 50,
      .unit = kNT_unitPercent, .scaling = 0, .enumStrings = NULL },
};

// Advanced mode: 4 params
static const _NT_parameter advancedParams[] = {
    { .name = "Rate", .min = 1, .max = 100, .def = 50,
      .unit = kNT_unitPercent, .scaling = 0, .enumStrings = NULL },
    { .name = "Depth", .min = 0, .max = 100, .def = 50,
      .unit = kNT_unitPercent, .scaling = 0, .enumStrings = NULL },
    { .name = "Shape", .min = 0, .max = 3, .def = 0,
      .unit = kNT_unitNone, .scaling = 0, .enumStrings = NULL },
    { .name = "Phase", .min = 0, .max = 360, .def = 0,
      .unit = kNT_unitDegrees, .scaling = 0, .enumStrings = NULL },
};

enum { kMaxModeParams = 4 };

struct _myAlg : public _NT_algorithm {
    _NT_parameter    paramDefs[kNumCommonParams + kMaxModeParams];
    _NT_parameterPage pageDefs[2];
    _NT_parameterPages pagesDef;
    uint8_t          pageIndices[kNumCommonParams + kMaxModeParams];
    int              modePageIndex;
};

void calculateRequirements(_NT_algorithmRequirements& req, const int32_t*) {
    req.numParameters = kNumCommonParams + kMaxModeParams;
    req.sram = sizeof(_myAlg);
}

_NT_algorithm* construct(const _NT_algorithmMemoryPtrs& ptrs,
                        const _NT_algorithmRequirements&, const int32_t*) {
    _myAlg* alg = new (ptrs.sram) _myAlg();

    // Common params
    memcpy(alg->paramDefs, commonParams, sizeof(commonParams));
    // Start with simple mode params
    memcpy(&alg->paramDefs[kNumCommonParams], simpleParams, sizeof(simpleParams));

    // Page indices
    alg->pageIndices[0] = 0;  // Mode param
    for (int i = 0; i < kMaxModeParams; ++i)
        alg->pageIndices[kNumCommonParams + i] = kNumCommonParams + i;

    // Pages
    alg->pageDefs[0] = { "Main", kNumCommonParams, 0, {0,0}, &alg->pageIndices[0] };
    alg->pageDefs[1] = { "Params", 2, 0, {0,0}, &alg->pageIndices[kNumCommonParams] };
    alg->modePageIndex = 1;

    alg->pagesDef = { 2, alg->pageDefs };
    alg->parameters = alg->paramDefs;
    alg->parameterPages = &alg->pagesDef;
    return alg;
}

void parameterChanged(_NT_algorithm* self, int p) {
    if (p != kParamMode) return;
    _myAlg* alg = (_myAlg*)self;
    int algIdx = NT_algorithmIndex(self);
    if (algIdx < 0) return;
    uint32_t paramOffset = NT_parameterOffset();

    int mode = alg->v[kParamMode];
    const _NT_parameter* defs = mode ? advancedParams : simpleParams;
    int numDefs = mode ? 4 : 2;

    // Update param definitions
    for (int i = 0; i < numDefs; ++i) {
        alg->paramDefs[kNumCommonParams + i] = defs[i];
        NT_updateParameterDefinition(algIdx, kNumCommonParams + i);
        NT_setParameterFromAudio(algIdx,
            (uint32_t)(kNumCommonParams + i) + paramOffset, defs[i].def);
    }

    // Resize the page and notify host
    alg->pageDefs[alg->modePageIndex].numParams = (uint8_t)numDefs;
    NT_updateParameterPages(algIdx);
}
```

Key points:
- `pageIndices` array stays full-sized (kMaxModeParams slots always populated)
- Only `numParams` on the page changes — controls how many are visible
- Call `NT_updateParameterPages()` after modifying `numParams`
- Parameter indices in `v[]` remain stable regardless of page size
</dynamic_parameter_pages_example>

<build_commands>
```bash
# Build
make

# Clean
make clean

# Check symbols
make check

# Size info
make size

# All in one
make clean && make && make check
```
</build_commands>

<deployment>
```bash
# Copy to SD card
cp plugins/my_plugin.o /Volumes/DISTINGNT/

# Or with descriptive name
cp plugins/my_plugin.o /Volumes/DISTINGNT/My\ Cool\ Effect.o
```
</deployment>
