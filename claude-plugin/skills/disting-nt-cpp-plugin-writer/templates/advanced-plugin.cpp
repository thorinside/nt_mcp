/*
 * Advanced distingNT Plugin Template
 * Features: Specifications, Wavetable, Custom UI, MIDI, Display
 * GUID: [Dev][Plug] e.g., ThRb = Thorinside Rainbow
 */

#include <distingnt/api.h>
#include <distingnt/wav.h>
#include <math.h>
#include <string.h>
#include <algorithm>
#include <new>

// --- Configuration ---
static constexpr int kMaxChannels = 12;
static constexpr int kWavetableBufferSize = 256 * 2048;

// --- Specifications ---
enum { kSpecChannels };

static const _NT_specification specifications[] = {
	{ .name = "Channels", .min = 1, .max = kMaxChannels, .def = 2, .type = kNT_typeGeneric },
};

// --- Parameters ---
enum {
	kParamWavetable,
	kParamWaveIndex,
	kParamDepth,
	kParamGain,
	kNumSharedParams,
};

enum {
	kParamInput = 0,
	kParamOutput,
	kParamOutputMode,
	kParamsPerChannel,
};

static const _NT_parameter sharedParameters[] = {
	{ .name = "Wavetable", .min = 0, .max = 32767, .def = 0, .unit = kNT_unitNone, .scaling = 0, .enumStrings = NULL },
	{ .name = "Index", .min = 0, .max = 1000, .def = 500, .unit = kNT_unitPercent, .scaling = kNT_scaling10, .enumStrings = NULL },
	{ .name = "Depth", .min = 0, .max = 100, .def = 50, .unit = kNT_unitPercent, .scaling = 0, .enumStrings = NULL },
	{ .name = "Gain", .min = -240, .max = 240, .def = 0, .unit = kNT_unitDb, .scaling = kNT_scaling10, .enumStrings = NULL },
};

static const _NT_parameter channelParamTemplate[] = {
	NT_PARAMETER_AUDIO_INPUT("Input", 1, 1)
	NT_PARAMETER_AUDIO_OUTPUT_WITH_MODE("Output", 1, 13)
};

static const uint8_t pageMain[] = { kParamWavetable, kParamWaveIndex, kParamDepth, kParamGain };

static const _NT_parameterPage sharedPages[] = {
	{ .name = "Main", .numParams = ARRAY_SIZE(pageMain), .params = pageMain },
};

// --- Algorithm Structures ---
struct _advanced_DTC {
	float depth;
	float gain;
};

struct _advancedAlgorithm : public _NT_algorithm {
	_advancedAlgorithm() {}
	~_advancedAlgorithm() {}

	_NT_parameter* params;
	int numParams;
	_NT_parameterPage* pages;
	int numPages;
	uint8_t* pageArrays;
	_NT_parameterPages paramPages;

	_advanced_DTC* dtc;
	int16_t* wavetableBuffer;
	_NT_wavetableRequest wtRequest;

	int numChannels;
	bool cardMounted;
	bool wtLoading;
	bool wtLoaded;
};

// --- Wavetable Callback ---
static void wtCallback(void* data) {
	_advancedAlgorithm* p = (_advancedAlgorithm*)data;
	p->wtLoading = false;
	p->wtLoaded = !p->wtRequest.error;
}

// --- Factory Functions ---
static void calculateRequirements(_NT_algorithmRequirements& req, const int32_t* specs) {
	int ch = specs ? specs[kSpecChannels] : 2;
	int np = kNumSharedParams + ch * kParamsPerChannel;
	int npg = 1 + ch;

	req.numParameters = np;
	req.sram = sizeof(_advancedAlgorithm) + np * sizeof(_NT_parameter) + npg * sizeof(_NT_parameterPage) + ch * kParamsPerChannel;
	req.dram = kWavetableBufferSize * sizeof(int16_t);
	req.dtc = sizeof(_advanced_DTC);
	req.itc = 0;
}

static _NT_algorithm* construct(const _NT_algorithmMemoryPtrs& ptrs, const _NT_algorithmRequirements&, const int32_t* specs) {
	int ch = specs ? specs[kSpecChannels] : 2;
	int np = kNumSharedParams + ch * kParamsPerChannel;
	int npg = 1 + ch;

	_advancedAlgorithm* alg = new (ptrs.sram) _advancedAlgorithm();
	uint8_t* mem = (uint8_t*)ptrs.sram + sizeof(_advancedAlgorithm);

	alg->params = (_NT_parameter*)mem;
	mem += np * sizeof(_NT_parameter);
	alg->numParams = np;

	alg->pages = (_NT_parameterPage*)mem;
	mem += npg * sizeof(_NT_parameterPage);
	alg->numPages = npg;

	alg->pageArrays = mem;

	memcpy(alg->params, sharedParameters, sizeof(sharedParameters));

	for (int c = 0; c < ch; ++c) {
		int base = kNumSharedParams + c * kParamsPerChannel;
		memcpy(&alg->params[base], channelParamTemplate, sizeof(channelParamTemplate));
		alg->params[base + kParamInput].def = 1 + c;
		alg->params[base + kParamOutput].def = 13 + c;
	}

	alg->pages[0] = sharedPages[0];
	for (int c = 0; c < ch; ++c) {
		uint8_t* pa = alg->pageArrays + c * kParamsPerChannel;
		int base = kNumSharedParams + c * kParamsPerChannel;
		for (int p = 0; p < kParamsPerChannel; ++p) pa[p] = base + p;
		alg->pages[1 + c] = { .name = "Routing", .numParams = kParamsPerChannel, .params = pa };
	}

	alg->paramPages = { .numPages = (uint32_t)npg, .pages = alg->pages };
	alg->parameters = alg->params;
	alg->parameterPages = &alg->paramPages;

	alg->dtc = (_advanced_DTC*)ptrs.dtc;
	alg->dtc->depth = 0.5f;
	alg->dtc->gain = 1.0f;

	alg->wavetableBuffer = (int16_t*)ptrs.dram;
	memset(alg->wavetableBuffer, 0, kWavetableBufferSize * sizeof(int16_t));

	alg->wtRequest.table = alg->wavetableBuffer;
	alg->wtRequest.tableSize = kWavetableBufferSize;
	alg->wtRequest.callback = wtCallback;
	alg->wtRequest.callbackData = alg;

	alg->numChannels = ch;
	alg->cardMounted = false;
	alg->wtLoading = false;
	alg->wtLoaded = false;

	return alg;
}

static int parameterUiPrefix(_NT_algorithm*, int p, char* buff) {
	if (p >= kNumSharedParams) {
		int ch = (p - kNumSharedParams) / kParamsPerChannel;
		int len = NT_intToString(buff, 1 + ch);
		buff[len++] = ':';
		buff[len] = 0;
		return len;
	}
	return 0;
}

static void parameterChanged(_NT_algorithm* self, int p) {
	_advancedAlgorithm* a = (_advancedAlgorithm*)self;

	switch (p) {
	case kParamWavetable:
		if (!a->wtLoading && a->cardMounted) {
			a->wtRequest.index = a->v[kParamWavetable];
			if (NT_readWavetable(a->wtRequest)) {
				a->wtLoading = true;
				a->wtLoaded = false;
			}
		}
		break;
	case kParamDepth:
		a->dtc->depth = a->v[kParamDepth] * 0.01f;
		break;
	case kParamGain:
		a->dtc->gain = powf(10.0f, a->v[kParamGain] * 0.005f);
		break;
	}
}

static void step(_NT_algorithm* self, float* busFrames, int numFramesBy4) {
	_advancedAlgorithm* a = (_advancedAlgorithm*)self;

	bool mounted = NT_isSdCardMounted();
	if (a->cardMounted != mounted) {
		a->cardMounted = mounted;
		if (mounted) {
			a->params[kParamWavetable].max = NT_getNumWavetables() - 1;
			NT_updateParameterDefinition(NT_algorithmIndex(self), kParamWavetable);
			parameterChanged(self, kParamWavetable);
		}
	}

	int numFrames = numFramesBy4 * 4;
	float depth = a->dtc->depth;
	float gain = a->dtc->gain;

	for (int c = 0; c < a->numChannels; ++c) {
		int base = kNumSharedParams + c * kParamsPerChannel;
		const float* in = busFrames + (a->v[base + kParamInput] - 1) * numFrames;
		float* out = busFrames + (a->v[base + kParamOutput] - 1) * numFrames;
		bool replace = a->v[base + kParamOutputMode];

		for (int i = 0; i < numFrames; ++i) {
			float dry = in[i];
			float wet = dry; // Replace with your DSP
			float s = dry * (1.0f - depth) + wet * depth;
			s *= gain;
			out[i] = replace ? s : out[i] + s;
		}
	}
}

static bool draw(_NT_algorithm* self) {
	_advancedAlgorithm* a = (_advancedAlgorithm*)self;

	_NT_wavetableInfo info;
	NT_getWavetableInfo(a->v[kParamWavetable], info);
	NT_drawText(10, 20, info.name ? info.name : "No wavetable", 15, kNT_textLeft, kNT_textNormal);

	if (a->wtLoading) NT_drawText(10, 35, "Loading...", 8);
	else if (a->wtRequest.error) NT_drawText(10, 35, "Error", 8);

	if (a->wtLoaded && a->wtRequest.usingMipMaps && a->wtRequest.numWaves > 0) {
		float idx = a->v[kParamWaveIndex] * 0.001f * (a->wtRequest.numWaves - 1);
		idx = std::min(idx, (float)(a->wtRequest.numWaves - 1) - 0.0001f);
		int wave = (int)idx;
		float frac = idx - wave;

		const int16_t* m0 = a->wavetableBuffer + 64 * (a->wtRequest.numWaves + wave);
		const int16_t* m1 = a->wavetableBuffer + 64 * (a->wtRequest.numWaves + std::min(wave + 1, (int)a->wtRequest.numWaves - 1));

		float px = 0, py = 0;
		for (int i = 0; i < 64; ++i) {
			float v = m0[i] + frac * (m1[i] - m0[i]);
			float x = 192.0f + i;
			float y = 36.0f - v * (28.0f / 32768.0f);
			if (i > 0) NT_drawShapeF(kNT_line, px, py, x, y, 12);
			px = x;
			py = y;
		}
		NT_drawShapeI(kNT_box, 191, 7, 256, 65, 6);
	}

	return false;
}

// --- Factory ---
static const _NT_factory factory = {
	.guid = NT_MULTICHAR('D', 'v', 'A', 'd'),
	.name = "Advanced Plugin",
	.description = "Template with wavetable, specs, display",
	.numSpecifications = ARRAY_SIZE(specifications),
	.specifications = specifications,
	.calculateStaticRequirements = NULL,
	.initialise = NULL,
	.calculateRequirements = calculateRequirements,
	.construct = construct,
	.parameterChanged = parameterChanged,
	.step = step,
	.draw = draw,
	.midiRealtime = NULL,
	.midiMessage = NULL,
	.tags = kNT_tagEffect,
	.hasCustomUi = NULL,
	.customUi = NULL,
	.setupUi = NULL,
	.serialise = NULL,
	.deserialise = NULL,
	.midiSysEx = NULL,
	.parameterUiPrefix = parameterUiPrefix,
};

uintptr_t pluginEntry(_NT_selector selector, uint32_t data) {
	switch (selector) {
	case kNT_selector_version:
		return kNT_apiVersion10;
	case kNT_selector_numFactories:
		return 1;
	case kNT_selector_factoryInfo:
		return (uintptr_t)((data == 0) ? &factory : NULL);
	}
	return 0;
}
