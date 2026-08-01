/*
 * Advanced distingNT Plugin Template
 * Features: Specifications, Wavetable, Custom UI, MIDI, Display
 * GUID must contain a capital; optional namespace example: ThRb for a thorinside algorithm
 */

#include <distingnt/api.h>
#include <distingnt/wav.h>
#include <math.h>
#include <string.h>
#include <algorithm>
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

// --- Configuration ---
static constexpr int kMaxChannels = 12;
static constexpr int kWavetableBufferSize = 256 * 2048;

// --- Specifications ---
enum { kSpecChannels };

static const _NT_specification specifications[] = {
	{ "Channels", 1, kMaxChannels, 2, kNT_typeGeneric },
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

constexpr _NT_parameter makeParameter(const char* name, int16_t min, int16_t max, int16_t def, uint8_t unit, uint8_t scaling, char const * const * enumStrings) {
	return { name, min, max, def, unit, scaling, enumStrings };
}

static const _NT_parameter sharedParameters[] = {
	makeParameter("Wavetable", 0, 32767, 0, kNT_unitNone, 0, nullptr),
	makeParameter("Index", 0, 1000, 500, kNT_unitPercent, kNT_scaling10, nullptr),
	makeParameter("Depth", 0, 100, 50, kNT_unitPercent, 0, nullptr),
	makeParameter("Gain", -240, 240, 0, kNT_unitDb, kNT_scaling10, nullptr),
};

static_assert(arrayCount(sharedParameters) == kNumSharedParams, "Shared parameter table mismatch");

static const _NT_parameter channelParamTemplate[] = {
	makeParameter("Input", 1, kNT_lastBus, 1, kNT_unitAudioInput, 0, nullptr),
	makeParameter("Output", 1, kNT_lastBus, 13, kNT_unitAudioOutput, 0, nullptr),
	makeParameter("Output mode", 0, 1, 0, kNT_unitOutputMode, 0, nullptr),
};

static_assert(arrayCount(channelParamTemplate) == kParamsPerChannel, "Channel parameter table mismatch");

static const uint8_t pageMain[] = { kParamWavetable, kParamWaveIndex, kParamDepth, kParamGain };

constexpr _NT_parameterPage makePage(const char* name, uint8_t numParams, const uint8_t* params) {
	return { name, numParams, 0, { 0, 0 }, params };
}

static const _NT_parameterPage sharedPages[] = {
	makePage("Main", static_cast<uint8_t>(arrayCount(pageMain)), pageMain),
};

// --- Algorithm Structures ---
struct _advanced_DTC {
	float depth;
	float gain;
};

struct _advancedAlgorithm : public _NT_algorithm {
	_advancedAlgorithm() : params(nullptr), numParams(0), pages(nullptr), numPages(0),
		pageArrays(nullptr), paramPages{ 0, nullptr }, dtc(nullptr),
		wavetableBuffer(nullptr), wtRequest{}, numChannels(0),
		cardMounted(false), wtLoading(false), wtLoaded(false) {
		parameters = nullptr;
		parameterPages = nullptr;
		vIncludingCommon = nullptr;
		v = nullptr;
	}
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
	_advancedAlgorithm* p = static_cast<_advancedAlgorithm*>(data);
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
	uint8_t* mem = static_cast<uint8_t*>(ptrs.sram) + sizeof(_advancedAlgorithm);

	alg->params = reinterpret_cast<_NT_parameter*>(mem);
	mem += np * sizeof(_NT_parameter);
	alg->numParams = np;

	alg->pages = reinterpret_cast<_NT_parameterPage*>(mem);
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
		alg->pages[1 + c] = makePage("Routing", kParamsPerChannel, pa);
	}

	alg->paramPages = { static_cast<uint32_t>(npg), alg->pages };
	alg->parameters = alg->params;
	alg->parameterPages = &alg->paramPages;

	alg->dtc = reinterpret_cast<_advanced_DTC*>(ptrs.dtc);
	alg->dtc->depth = 0.5f;
	alg->dtc->gain = 1.0f;

	alg->wavetableBuffer = reinterpret_cast<int16_t*>(ptrs.dram);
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
	_advancedAlgorithm* a = static_cast<_advancedAlgorithm*>(self);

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
	_advancedAlgorithm* a = static_cast<_advancedAlgorithm*>(self);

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
	_advancedAlgorithm* a = static_cast<_advancedAlgorithm*>(self);

	_NT_wavetableInfo info;
	NT_getWavetableInfo(a->v[kParamWavetable], info);
	NT_drawText(10, 20, info.name ? info.name : "No wavetable", 15, kNT_textLeft, kNT_textNormal);

	if (a->wtLoading) NT_drawText(10, 35, "Loading...", 8);
	else if (a->wtRequest.error) NT_drawText(10, 35, "Error", 8);

	if (a->wtLoaded && a->wtRequest.usingMipMaps && a->wtRequest.numWaves > 0) {
		float idx = a->v[kParamWaveIndex] * 0.001f * (a->wtRequest.numWaves - 1);
		idx = std::min(idx, static_cast<float>(a->wtRequest.numWaves - 1) - 0.0001f);
		int wave = static_cast<int>(idx);
		float frac = idx - wave;

		const int16_t* m0 = a->wavetableBuffer + 64 * (a->wtRequest.numWaves + wave);
		const int16_t* m1 = a->wavetableBuffer + 64 * (a->wtRequest.numWaves + std::min(wave + 1, static_cast<int>(a->wtRequest.numWaves) - 1));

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
	fourCc('D', 'v', 'A', 'd'),
	"Advanced Plugin",
	"Template with wavetable, specs, display",
	arrayCount(specifications),
	specifications,
	nullptr,
	nullptr,
	calculateRequirements,
	construct,
	parameterChanged,
	step,
	draw,
	nullptr,
	nullptr,
	kNT_tagEffect,
	nullptr,
	nullptr,
	nullptr,
	nullptr,
	nullptr,
	nullptr,
	parameterUiPrefix,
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
