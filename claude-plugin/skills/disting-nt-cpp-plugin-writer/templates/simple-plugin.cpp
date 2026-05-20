/*
 * Simple distingNT Plugin Template
 * GUID: [Dev][Plug] e.g., ThOs = Thorinside Oscillator
 */

#include <distingnt/api.h>
#include <math.h>
#include <new>

struct _pluginName_DTC {
	float state;
};

struct _pluginNameAlgorithm : public _NT_algorithm {
	_pluginNameAlgorithm(_pluginName_DTC* d) : dtc(d) {}
	~_pluginNameAlgorithm() {}
	_pluginName_DTC* dtc;
	float gain;
};

enum {
	kParamInput,
	kParamOutput,
	kParamOutputMode,
	kParamGain,
	kParamMix,
};

static const _NT_parameter parameters[] = {
	NT_PARAMETER_AUDIO_INPUT("Input", 1, 1)
	NT_PARAMETER_AUDIO_OUTPUT_WITH_MODE("Output", 1, 13)
	{ .name = "Gain", .min = 0, .max = 100, .def = 50, .unit = kNT_unitPercent, .scaling = 0, .enumStrings = NULL },
	{ .name = "Mix", .min = 0, .max = 100, .def = 50, .unit = kNT_unitPercent, .scaling = 0, .enumStrings = NULL },
};

static const uint8_t pageMain[] = { kParamGain, kParamMix };
static const uint8_t pageRouting[] = { kParamInput, kParamOutput, kParamOutputMode };

static const _NT_parameterPage pages[] = {
	{ .name = "Main", .numParams = ARRAY_SIZE(pageMain), .params = pageMain },
	{ .name = "Routing", .numParams = ARRAY_SIZE(pageRouting), .params = pageRouting },
};

static const _NT_parameterPages parameterPages = {
	.numPages = ARRAY_SIZE(pages),
	.pages = pages,
};

static void calculateRequirements(_NT_algorithmRequirements& req, const int32_t*) {
	req.numParameters = ARRAY_SIZE(parameters);
	req.sram = sizeof(_pluginNameAlgorithm);
	req.dram = 0;
	req.dtc = sizeof(_pluginName_DTC);
	req.itc = 0;
}

static _NT_algorithm* construct(const _NT_algorithmMemoryPtrs& ptrs, const _NT_algorithmRequirements&, const int32_t*) {
	_pluginNameAlgorithm* alg = new (ptrs.sram) _pluginNameAlgorithm((_pluginName_DTC*)ptrs.dtc);
	alg->parameters = parameters;
	alg->parameterPages = &parameterPages;
	alg->dtc->state = 0.0f;
	alg->gain = 0.5f;
	return alg;
}

static void parameterChanged(_NT_algorithm* self, int p) {
	_pluginNameAlgorithm* pThis = (_pluginNameAlgorithm*)self;
	if (p == kParamGain)
		pThis->gain = pThis->v[kParamGain] * 0.01f;
}

static void step(_NT_algorithm* self, float* busFrames, int numFramesBy4) {
	_pluginNameAlgorithm* pThis = (_pluginNameAlgorithm*)self;
	int numFrames = numFramesBy4 * 4;

	const float* in = busFrames + (pThis->v[kParamInput] - 1) * numFrames;
	float* out = busFrames + (pThis->v[kParamOutput] - 1) * numFrames;
	bool replace = pThis->v[kParamOutputMode];
	float gain = pThis->gain;
	float mix = pThis->v[kParamMix] * 0.01f;

	for (int i = 0; i < numFrames; ++i) {
		float dry = in[i];
		float wet = dry * gain;
		float s = dry * (1.0f - mix) + wet * mix;
		out[i] = replace ? s : out[i] + s;
	}
}

static const _NT_factory factory = {
	.guid = NT_MULTICHAR('D', 'v', 'P', 'l'),
	.name = "Plugin Name",
	.description = "Brief description",
	.numSpecifications = 0,
	.specifications = NULL,
	.calculateStaticRequirements = NULL,
	.initialise = NULL,
	.calculateRequirements = calculateRequirements,
	.construct = construct,
	.parameterChanged = parameterChanged,
	.step = step,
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
};

uintptr_t pluginEntry(_NT_selector selector, uint32_t data) {
	switch (selector) {
	case kNT_selector_version:
		return kNT_apiVersionCurrent;
	case kNT_selector_numFactories:
		return 1;
	case kNT_selector_factoryInfo:
		return (uintptr_t)((data == 0) ? &factory : NULL);
	}
	return 0;
}
