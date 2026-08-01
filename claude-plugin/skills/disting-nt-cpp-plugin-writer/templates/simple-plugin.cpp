/*
 * Simple distingNT Plugin Template
 * GUID must contain a capital; optional namespace example: ThOs for a thorinside oscillator
 */

#include <distingnt/api.h>
#include <math.h>
#include <new>

namespace {

template <typename T, size_t N>
constexpr size_t arrayCount(const T (&)[N]) {
	return N;
}

constexpr uint32_t fourCc(char a, char b, char c, char d) {
	return (static_cast<uint32_t>(a) << 0) |
	       (static_cast<uint32_t>(b) << 8) |
	       (static_cast<uint32_t>(c) << 16) |
	       (static_cast<uint32_t>(d) << 24);
}

struct _pluginName_DTC {
	float state;
};

struct _pluginNameAlgorithm : public _NT_algorithm {
	explicit _pluginNameAlgorithm(_pluginName_DTC* d) : dtc(d), gain(0.5f) {
		parameters = nullptr;
		parameterPages = nullptr;
		vIncludingCommon = nullptr;
		v = nullptr;
	}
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
	kNumParams,
};

constexpr _NT_parameter makeParameter(const char* name, int16_t min, int16_t max, int16_t def, uint8_t unit, uint8_t scaling, char const * const * enumStrings) {
	return { name, min, max, def, unit, scaling, enumStrings };
}

static const _NT_parameter parameters[] = {
	makeParameter("Input", 1, kNT_lastBus, 1, kNT_unitAudioInput, 0, nullptr),
	makeParameter("Output", 1, kNT_lastBus, 13, kNT_unitAudioOutput, 0, nullptr),
	makeParameter("Output mode", 0, 1, 0, kNT_unitOutputMode, 0, nullptr),
	makeParameter("Gain", 0, 100, 50, kNT_unitPercent, 0, nullptr),
	makeParameter("Mix", 0, 100, 50, kNT_unitPercent, 0, nullptr),
};

static_assert(arrayCount(parameters) == kNumParams, "Parameter table mismatch");

static const uint8_t pageMain[] = { kParamGain, kParamMix };
static const uint8_t pageRouting[] = { kParamInput, kParamOutput, kParamOutputMode };

constexpr _NT_parameterPage makePage(const char* name, uint8_t numParams, const uint8_t* params) {
	return { name, numParams, 0, { 0, 0 }, params };
}

static const _NT_parameterPage pages[] = {
	makePage("Main", static_cast<uint8_t>(arrayCount(pageMain)), pageMain),
	makePage("Routing", static_cast<uint8_t>(arrayCount(pageRouting)), pageRouting),
};

static const _NT_parameterPages parameterPages = {
	arrayCount(pages),
	pages,
};

static void calculateRequirements(_NT_algorithmRequirements& req, const int32_t*) {
	req.numParameters = arrayCount(parameters);
	req.sram = sizeof(_pluginNameAlgorithm);
	req.dram = 0;
	req.dtc = sizeof(_pluginName_DTC);
	req.itc = 0;
}

static _NT_algorithm* construct(const _NT_algorithmMemoryPtrs& ptrs, const _NT_algorithmRequirements&, const int32_t*) {
	_pluginNameAlgorithm* alg = new (ptrs.sram) _pluginNameAlgorithm(reinterpret_cast<_pluginName_DTC*>(ptrs.dtc));
	alg->parameters = parameters;
	alg->parameterPages = &parameterPages;
	alg->dtc->state = 0.0f;
	return alg;
}

static void parameterChanged(_NT_algorithm* self, int p) {
	_pluginNameAlgorithm* pThis = static_cast<_pluginNameAlgorithm*>(self);
	if (p == kParamGain)
		pThis->gain = pThis->v[kParamGain] * 0.01f;
}

static void step(_NT_algorithm* self, float* busFrames, int numFramesBy4) {
	_pluginNameAlgorithm* pThis = static_cast<_pluginNameAlgorithm*>(self);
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
	fourCc('D', 'v', 'P', 'l'),
	"Plugin Name",
	"Brief description",
	0,
	nullptr,
	nullptr,
	nullptr,
	calculateRequirements,
	construct,
	parameterChanged,
	step,
	nullptr,
	nullptr,
	nullptr,
	kNT_tagEffect,
	nullptr,
	nullptr,
	nullptr,
	nullptr,
	nullptr,
	nullptr,
	nullptr,
	nullptr,
};

} // namespace

extern "C" uintptr_t pluginEntry(_NT_selector selector, uint32_t data) {
	switch (selector) {
	case kNT_selector_version:
		return kNT_apiVersionCurrent;
	case kNT_selector_numFactories:
		return 1;
	case kNT_selector_factoryInfo:
		return data == 0 ? reinterpret_cast<uintptr_t>(&factory) : 0;
	}
	return 0;
}
