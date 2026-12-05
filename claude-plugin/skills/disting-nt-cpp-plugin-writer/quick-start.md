<objective>
Get up and running with distingNT C++ plugin development in under 10 minutes.
</objective>

<prerequisites>
<install_arm_toolchain>
macOS:
```bash
brew install arm-none-eabi-gcc
```

Linux:
```bash
sudo apt-get install gcc-arm-none-eabi
```

Verify installation:
```bash
arm-none-eabi-g++ --version
```
</install_arm_toolchain>

<clone_distingnt_api>
In your project directory:

```bash
git init
git submodule add https://github.com/expertsleepersltd/distingNT_API.git
git submodule update --init --recursive
```
</clone_distingnt_api>

<configure_lsp>
Create `.clangd` in your project root for IDE/LSP support:

```yaml
CompileFlags:
  Add:
    - -I./distingNT_API/include
    - -I.
    - -std=c++11
    - -D__arm__
```

The `-D__arm__` flag is required because the distingNT API uses `#ifdef __arm__` guards for ARM-specific struct definitions. Without it, the LSP won't see the full algorithm struct with fields like `parameters`, `parameterPages`, `dtc`, etc.

Alternatively, create `compile_commands.json`:

```json
[
  {
    "directory": "/path/to/your/project",
    "file": "your_plugin.cpp",
    "arguments": [
      "clang++",
      "-std=c++11",
      "-I.",
      "-I./distingNT_API/include",
      "-D__arm__",
      "-c",
      "your_plugin.cpp"
    ]
  }
]
```

Note: After creating these files, you may need to restart your LSP server or IDE for changes to take effect.
</configure_lsp>
</prerequisites>

<create_first_plugin>
<step_1_copy_template>
Use the simple plugin template as your starting point:

```bash
# Copy template to your project
cp path/to/templates/simple-plugin.cpp my_plugin.cpp
cp path/to/templates/Makefile .
```
</step_1_copy_template>

<step_2_configure_makefile>
Edit the `Makefile` to specify your plugin name and source files:

```makefile
# Change these two lines:
PLUGIN_NAME = my_plugin
SOURCES = my_plugin.cpp
```
</step_2_configure_makefile>

<step_2b_configure_release_action>
To publish tagged releases from GitHub, copy the release workflow template:

```bash
mkdir -p .github/workflows
cp path/to/templates/release.yaml .github/workflows/release.yaml
```

Then replace every `my_plugin` placeholder with the Makefile's `PLUGIN_NAME`, and update the workflow title. The template expects:

- `distingNT_API` committed as a git submodule
- a `hardware` make target that writes `plugins/<PLUGIN_NAME>.o`
- an `inspect` make target that validates the ARM relocatable object and exported `pluginEntry`
- release tags named `v*`, for example `v0.1.0`

The generated zip has the SD-card layout:

```text
programs/plug-ins/<PLUGIN_NAME>.o
```
</step_2b_configure_release_action>

<step_3_customize_plugin>
Edit `my_plugin.cpp` and make these essential changes:

<change_guid>
```cpp
// Find this line (around line 35):
#define NT_GRIDS_GUID NT_MULTICHAR('T', 'h', 'G', 'R')

// Change to your unique 4-character ID (must have ≥1 capital letter):
#define MY_PLUGIN_GUID NT_MULTICHAR('M', 'y', 'F', 'x')
```

Or in the factory:

```cpp
static const _NT_factory factory = {
    .guid = NT_MULTICHAR('M', 'y', 'P', 'l'),  // Change this!
    .name = "My Plugin",                        // And this!
    .description = "What this plugin does",     // And this!
    // ...
};
```
</change_guid>

<update_name_and_description>
```cpp
.name = "My Amazing Effect",
.description = "A cool audio processor",
```
</update_name_and_description>

<modify_parameters>
Add or modify parameters to suit your needs:

```cpp
static const _NT_parameter parameters[] = {
    NT_PARAMETER_AUDIO_INPUT("Input", 1, 1)
    NT_PARAMETER_AUDIO_OUTPUT_WITH_MODE("Output", 1, 13)
    { .name = "Gain", .min = 0, .max = 100, .def = 50,
      .unit = kNT_unitPercent, .scaling = 0, .enumStrings = NULL },
    // Add more parameters here
};
```
</modify_parameters>
</step_3_customize_plugin>

<step_4_implement_dsp>
Find the `step()` function and add your audio processing code:

```cpp
void step(_NT_algorithm* self, float* busFrames, int numFramesBy4)
{
    _pluginNameAlgorithm* pThis = (_pluginNameAlgorithm*)self;
    int numFrames = numFramesBy4 * 4;

    const float* in = busFrames + (pThis->v[kParamInput] - 1) * numFrames;
    float* out = busFrames + (pThis->v[kParamOutput] - 1) * numFrames;
    bool replace = pThis->v[kParamOutputMode];

    float gain = pThis->v[kParamGain] / 100.0f;

    for (int i = 0; i < numFrames; ++i) {
        // Your DSP code here!
        float sample = in[i] * gain;

        out[i] = replace ? sample : (out[i] + sample);
    }
}
```
</step_4_implement_dsp>

<step_5_build>
```bash
make
```

If successful, you'll see:
```
Plugin built successfully: plugins/my_plugin.o
```
</step_5_build>

<step_6_deploy>
1. Copy to SD card:
   ```bash
   mkdir -p /Volumes/DISTINGNT/programs/plug-ins
   cp plugins/my_plugin.o /Volumes/DISTINGNT/programs/plug-ins/
   ```

2. On your distingNT:
   - Start the module or remount the card so the plug-in folder is scanned.
   - Check `Misc / Plug-ins / View info…` if the plug-in does not appear.
   - Load the plug-in algorithm from `Add algorithm`; presets can also request a previously scanned plug-in.
</step_6_deploy>

<step_7_release>
To create a GitHub release:

```bash
git tag v0.1.0
git push origin v0.1.0
```

The workflow builds on Ubuntu, installs the ARM toolchain, runs `make clean` and `make hardware inspect`, zips the `.o` under `programs/plug-ins/`, uploads the archive for manual runs, and creates a GitHub Release only for `v*` tags. Do not create the production tag until tests, documentation fact-checking, live-test evidence, and explicit release approval are complete; see [production-workflow.md](production-workflow.md).
</step_7_release>
</create_first_plugin>

<next_steps>
<verify_plugin>
Before deploying, check for issues:

```bash
# Check for undefined symbols
make check

# View plugin size
make size
```
</verify_plugin>

<common_first_modifications>
<add_filter>
```cpp
// In your algorithm structure:
struct _myAlgorithm {
    float filterState;
};

// In step():
for (int i = 0; i < numFrames; ++i) {
    // Simple one-pole lowpass
    pThis->filterState += 0.1f * (in[i] - pThis->filterState);
    out[i] = pThis->filterState;
}
```
</add_filter>

<add_oscillator>
```cpp
// In DTC structure:
struct _myAlgorithm_DTC {
    uint32_t phase;
    uint32_t increment;
};

// In parameterChanged():
if (p == kParamFrequency) {
    float freq = pThis->v[kParamFrequency];
    pThis->dtc->increment = freq * (1ULL<<32) / NT_globals.sampleRate;
}

// In step():
for (int i = 0; i < numFrames; ++i) {
    pThis->dtc->phase += pThis->dtc->increment;
    float sample = (int)pThis->dtc->phase < 0 ? -1.0f : 1.0f;  // Square wave
    out[i] = sample * 5.0f;  // Scale to ±5V
}
```
</add_oscillator>

<add_midi_input>
```cpp
// Add to factory:
.midiMessage = midiMessage,

// Implement function:
void midiMessage(_NT_algorithm* self, uint8_t b0, uint8_t b1, uint8_t b2) {
    _myAlgorithm* pThis = (_myAlgorithm*)self;

    int status = b0 & 0xf0;
    if (status == 0x90 && b2 > 0) {  // Note on
        float freq = exp2f((b1 - 69)/12.0f) * 440.0f;
        pThis->dtc->increment = freq * (1ULL<<32) / NT_globals.sampleRate;
    }
}
```
</add_midi_input>
</common_first_modifications>
</next_steps>

<build_commands_reference>
```bash
# Build plugin
make

# Clean build artifacts
make clean

# Check for undefined symbols
make check

# Show plugin size
make size

# Clean and rebuild
make clean && make

# Full check
make clean && make && make check
```
</build_commands_reference>

<troubleshooting>
<build_errors>
**Error: `arm-none-eabi-g++ not found`**
- Solution: Install ARM toolchain (see Prerequisites)

**Error: `distingNT_API/include: No such file or directory`**
- Solution: Clone API as git submodule (see Prerequisites)

**Error: `undefined reference to...`**
- Solution: Add missing source file to `SOURCES` in Makefile
</build_errors>

<lsp_errors>
**LSP shows `'distingnt/api.h' file not found`**
- Solution: Create `.clangd` file (see Prerequisites > Configure LSP)

**LSP shows `No member named 'params' in '_FuelInjectorAlgorithm'`**
- Solution: Add `-D__arm__` to your `.clangd` or `compile_commands.json`
- The API uses `#ifdef __arm__` guards; without this define, the LSP sees a minimal struct

**LSP errors but build succeeds**
- This is normal if LSP config is missing - the Makefile passes correct flags
- Create `.clangd` to fix LSP, or ignore if builds work
</lsp_errors>

<plugin_doesnt_load>
**Plugin doesn't appear on distingNT:**
1. Check file has `.o` extension
2. Verify GUID has at least one capital letter
3. Confirm it is under `/programs/plug-ins/` on the MicroSD card
4. Rebuild and inspect: `make clean && make hardware inspect`
5. Recopy it, then restart or remount the card so plug-ins are rescanned
6. Check `Misc / Plug-ins / View info…` for the scan result and API version
</plugin_doesnt_load>

<no_audio>
**No audio output:**
1. Check input/output bus parameters
2. Verify output mode handling (replace vs add)
3. Check gain/volume parameters
4. Add debug display (see reference.md for `draw()`)

**Works on nt_emu but silent on hardware:**
1. **Check for missing `-fPIC` in hardware build flags** — this is the most common cause. Without `-fPIC`, constant data (factory struct, parameter tables, page arrays) uses absolute addresses. The plugin loads and `step()` runs, but parameter values read as garbage (e.g. zero bus indices → silent output). With `-fPIC`, these sections move from `.rodata` to `.data.rel.ro.local` and get properly relocated at load time. All hardware CFLAGS must include `-fPIC`.
2. Check for unavailable math symbols (e.g. `log2f` is not available — use a polynomial approximation or cast through `log2` double version)
3. Check DRAM alignment — int16 allocations between float allocations can leave the cursor at a 2-byte boundary, causing hard faults on subsequent float access
</no_audio>

<crashes>
**Plugin crashes or freezes:**
1. Add array bounds checking
2. Initialize all memory in `construct()`
3. Check for division by zero
4. Verify pointer access — in multi-file `-fPIC` builds, check `arm-none-eabi-readelf -W -r` for symbols mixing `R_ARM_GOT_BREL` and `R_ARM_ABS32` (see [memory-budgeting.md](memory-budgeting.md))
</crashes>
</troubleshooting>

<example_workflow>
Here's a typical development session:

```bash
# 1. Start new plugin
cp templates/simple-plugin.cpp oscillator.cpp

# 2. Edit Makefile
# Set PLUGIN_NAME = oscillator
# Set SOURCES = oscillator.cpp

# 3. Customize plugin in oscillator.cpp
# - Change GUID to NT_MULTICHAR('O', 's', 'c', '1')
# - Change name to "Simple Oscillator"
# - Add frequency parameter
# - Implement phase accumulator in step()

# 4. Build and inspect
make clean
make hardware inspect

# 5. Deploy
mkdir -p /Volumes/DISTINGNT/programs/plug-ins
cp plugins/oscillator.o /Volumes/DISTINGNT/programs/plug-ins/

# 6. Test on hardware

# 7. Iterate: edit code, rebuild, redeploy
```
</example_workflow>

<learning_path>
<day_1>
Basic Audio Effect:
- Copy simple template
- Build unmodified
- Modify gain calculation
- Add parameter
</day_1>

<day_2>
Oscillator:
- Add phase accumulator
- Implement frequency control
- Add waveform parameter
- Test different waveforms
</day_2>

<day_3>
Filter:
- Implement biquad filter
- Add cutoff parameter
- Add resonance control
- Test filter response
</day_3>

<day_4>
MIDI Integration:
- Add MIDI message handler
- Implement note on/off
- Connect to oscillator frequency
- Test with MIDI keyboard
</day_4>

<day_5>
Custom Display:
- Implement draw() function
- Display parameter values
- Add meter display
- Show MIDI note status
</day_5>
</learning_path>

<resources>
- **reference.md** - Complete API reference
- **examples.md** - Code snippets and patterns
- **Templates** - Simple and advanced starting points
- **GitHub**: https://github.com/expertsleepersltd/distingNT_API
- **Forum**: https://www.modwiggler.com/forum/viewtopic.php?t=287914
</resources>

<common_pitfalls>
<dont_forget_multiply_by_4>
```cpp
int numFrames = numFramesBy4 * 4;  // ✅ Correct
```
</dont_forget_multiply_by_4>

<dont_forget_subtract_1>
```cpp
const float* in = busFrames + (pThis->v[kParamInput] - 1) * numFrames;  // ✅ Correct
```
</dont_forget_subtract_1>

<dont_use_lowercase_guid>
```cpp
.guid = NT_MULTICHAR('m', 'y', 'f', 'x')  // ❌ Wrong - all lowercase (reserved)
.guid = NT_MULTICHAR('M', 'y', 'f', 'x')  // ✅ Valid API form if stable and collision-free
.guid = NT_MULTICHAR('T', 'h', 'O', 's')  // ✅ thorinside project convention
```

The official rule is at least one capital letter. A two-character developer namespace plus two-character algorithm ID is a useful community convention, not an API requirement; see [GUID-CONVENTION.md](GUID-CONVENTION.md).
</dont_use_lowercase_guid>

<dont_forget_parameter_pointers>
```cpp
alg->parameters = parameters;        // ✅ Required
alg->parameterPages = &parameterPages;  // ✅ Required
```
</dont_forget_parameter_pointers>

<dont_forget_output_mode>
```cpp
if (replace)
    out[i] = sample;     // Replace bus contents
else
    out[i] += sample;    // Add to bus contents
```
</dont_forget_output_mode>
</common_pitfalls>

<success_checklist>
Before deploying your plugin:

- [ ] GUID is unique and has capital letter
- [ ] Plugin name and description are updated
- [ ] All parameters are defined correctly
- [ ] `construct()` sets parameter pointers
- [ ] `step()` multiplies `numFramesBy4` by 4
- [ ] Bus access subtracts 1 from parameter values
- [ ] Output mode is respected (add vs replace)
- [ ] Build succeeds without errors
- [ ] `make check` shows expected undefined symbols only
- [ ] File size is reasonable (check with `make size`)
- [ ] `.o` file extension is correct

Now you're ready to create amazing distingNT plugins!
</success_checklist>
