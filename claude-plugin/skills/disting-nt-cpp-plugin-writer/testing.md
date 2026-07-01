<objective>
Complete guide to testing your distingNT plugins using the nt_emu VCV Rack emulator.
</objective>

<overview>
<what_is_nt_emu>
**nt_emu** is a VCV Rack module that emulates the Expert Sleepers Disting NT hardware, enabling desktop development and testing of NT plugins without requiring the physical device.

Key Features:
- Full API compatibility with distingNT hardware
- Desktop testing with standard debugging tools
- VCV Rack integration for modular patching
- Hot plugin loading/unloading
- Visual feedback on display
- MIDI I/O support
- 28-bus audio system

Benefits:
- ✅ Test plugins instantly without SD card deployment
- ✅ Use standard debuggers (LLDB, GDB, Visual Studio)
- ✅ Iterate rapidly during development
- ✅ Test in full modular synthesis environment
- ✅ No hardware required for development
</what_is_nt_emu>

<testing_workflow>
```
1. Write plugin code
2. Build for desktop (dylib/so/dll)
3. Load in nt_emu VCV Rack module
4. Test and debug interactively
5. Fix issues and rebuild
6. Once working, build for hardware (.o)
7. Deploy to distingNT
```
</testing_workflow>
</overview>

<nt_emu_setup>
<prerequisites>
Install VCV Rack:
```bash
# Download from https://vcvrack.com/
# macOS: Install to /Applications/VCV Rack 2.app
# Linux: Extract and run
# Windows: Run installer
```

Install VCV Rack SDK:
```bash
cd /path/to/nt_emu/vcv-plugin
./fetch-sdk.sh
```

Verify installation:
```bash
ls Rack-SDK/  # Should show SDK files
```
</prerequisites>

<build_nt_emu_module>
```bash
cd /path/to/nt_emu/vcv-plugin

# Clean build
make clean

# Build module
make

# Install to VCV Rack plugins directory
make install
```

Installation locations:
- macOS: `~/Library/Application Support/Rack2/plugins/DistingNT/`
- Linux: `~/.Rack2/plugins/DistingNT/`
- Windows: `%USERPROFILE%/Documents/Rack2/plugins/DistingNT/`
</build_nt_emu_module>

<verify_nt_emu_works>
```bash
# Launch VCV Rack with debug output
# macOS:
/Applications/VCV\ Rack\ 2.app/Contents/MacOS/Rack -d

# Linux:
./Rack -d

# Windows:
Rack.exe -d
```

In VCV Rack:
1. Right-click → Add Module
2. Search for "Disting NT"
3. Select "NT Emulator"
4. Module should appear in your rack
</verify_nt_emu_works>
</nt_emu_setup>

<building_for_testing>
<dual_build_system>
Your plugin needs two build targets:

1. **Hardware** (.o file) - ARM Cortex-M7 relocatable object
2. **Desktop** (.dylib/.so/.dll) - Native shared library for nt_emu
</dual_build_system>

<basic_dual_makefile>
```makefile
# Detect platform
UNAME_S := $(shell uname -s)

# Default to hardware build
TARGET ?= hardware

# ============================================================
# HARDWARE BUILD (ARM Cortex-M7)
# ============================================================
ifeq ($(TARGET),hardware)
    CXX = arm-none-eabi-g++
    CFLAGS = -std=c++11 -mcpu=cortex-m7 -mfpu=fpv5-d16 \
             -mfloat-abi=hard -mthumb -Os -Wall \
             -fno-rtti -fno-exceptions
    LDFLAGS = -Wl,--relocatable -nostdlib
    OUTPUT = plugins/my_plugin.o

# ============================================================
# DESKTOP BUILD (Native)
# ============================================================
else ifeq ($(TARGET),test)
    # macOS
    ifeq ($(UNAME_S),Darwin)
        CXX = clang++
        CFLAGS = -std=c++11 -fPIC -Os -Wall \
                 -fno-rtti -fno-exceptions
        LDFLAGS = -dynamiclib -undefined dynamic_lookup
        OUTPUT = plugins/my_plugin.dylib
    endif

    # Linux
    ifeq ($(UNAME_S),Linux)
        CXX = g++
        CFLAGS = -std=c++11 -fPIC -Os -Wall \
                 -fno-rtti -fno-exceptions
        LDFLAGS = -shared
        OUTPUT = plugins/my_plugin.so
    endif

    # Windows (MinGW or MSVC)
    ifeq ($(OS),Windows_NT)
        CXX = cl
        CFLAGS = /std:c++11 /O2 /W3 /GR- /EHsc-
        LDFLAGS = /LD
        OUTPUT = plugins/my_plugin.dll
    endif
endif

# Include paths
INCLUDES = -I. -I./distingNT_API/include

# Source files
SOURCES = my_plugin.cpp

# Build rules
all: $(OUTPUT)

$(OUTPUT): $(SOURCES)
	mkdir -p plugins
	$(CXX) $(CFLAGS) $(INCLUDES) $(LDFLAGS) -o $@ $(SOURCES)

# Convenience targets
hardware:
	$(MAKE) TARGET=hardware

test:
	$(MAKE) TARGET=test

clean:
	rm -rf plugins build
```
</basic_dual_makefile>

<complete_enhanced_makefile>
Production-ready Makefile with both targets:

```makefile
# Makefile for distingNT Plugin (Hardware + Testing)

# Detect platform
UNAME_S := $(shell uname -s)

# Plugin name
PLUGIN_NAME = my_plugin

# Source files
SOURCES = my_plugin.cpp

# Target selection (hardware or test)
TARGET ?= hardware

# ============================================================
# HARDWARE BUILD (ARM Cortex-M7 for distingNT)
# ============================================================
ifeq ($(TARGET),hardware)
    CXX = arm-none-eabi-g++
    CFLAGS = -std=c++11 -mcpu=cortex-m7 -mfpu=fpv5-d16 \
             -mfloat-abi=hard -mthumb -Os -Wall \
             -fno-rtti -fno-exceptions
    INCLUDES = -I. -I./distingNT_API/include
    LDFLAGS = -Wl,--relocatable -nostdlib
    OUTPUT = plugins/$(PLUGIN_NAME).o
    CHECK_CMD = arm-none-eabi-nm $(OUTPUT) | grep ' U '
    SIZE_CMD = arm-none-eabi-size $(OUTPUT)

# ============================================================
# DESKTOP BUILD (Native for nt_emu VCV Rack testing)
# ============================================================
else ifeq ($(TARGET),test)
    # macOS
    ifeq ($(UNAME_S),Darwin)
        CXX = clang++
        CFLAGS = -std=c++11 -fPIC -Os -Wall -fno-rtti -fno-exceptions
        LDFLAGS = -dynamiclib -undefined dynamic_lookup
        EXT = dylib
    endif

    # Linux
    ifeq ($(UNAME_S),Linux)
        CXX = g++
        CFLAGS = -std=c++11 -fPIC -Os -Wall -fno-rtti -fno-exceptions
        LDFLAGS = -shared
        EXT = so
    endif

    # Windows
    ifeq ($(OS),Windows_NT)
        CXX = cl
        CFLAGS = /std:c++11 /O2 /W3 /GR- /EHsc-
        LDFLAGS = /LD
        EXT = dll
    endif

    INCLUDES = -I. -I./distingNT_API/include
    OUTPUT = plugins/$(PLUGIN_NAME).$(EXT)
    CHECK_CMD = nm $(OUTPUT) | grep ' U ' || echo "No undefined symbols"
    SIZE_CMD = ls -lh $(OUTPUT)
endif

# Object files
OBJECTS = $(patsubst %.cpp, build/%.o, $(SOURCES))

# ============================================================
# BUILD RULES
# ============================================================

all: $(OUTPUT)

# Build output from objects
$(OUTPUT): $(SOURCES)
	@mkdir -p plugins
	$(CXX) $(CFLAGS) $(INCLUDES) $(LDFLAGS) -o $@ $(SOURCES)
	@echo "Built: $@"

# ============================================================
# CONVENIENCE TARGETS
# ============================================================

# Build for hardware
hardware:
	@$(MAKE) TARGET=hardware

# Build for testing
test:
	@$(MAKE) TARGET=test

# Build both
both: hardware test

# Check symbols
check: $(OUTPUT)
	@echo "Checking symbols in $(OUTPUT)..."
	@$(CHECK_CMD)

# Show size
size: $(OUTPUT)
	@echo "Size of $(OUTPUT):"
	@$(SIZE_CMD)

# Clean
clean:
	rm -rf plugins build
	@echo "Cleaned build artifacts"

# Help
help:
	@echo "distingNT Plugin Build System"
	@echo ""
	@echo "Targets:"
	@echo "  hardware    - Build for distingNT hardware (.o)"
	@echo "  test        - Build for nt_emu testing (.dylib/.so/.dll)"
	@echo "  both        - Build both targets"
	@echo "  check       - Check undefined symbols"
	@echo "  size        - Show plugin size"
	@echo "  clean       - Remove build artifacts"
	@echo "  help        - Show this help"
	@echo ""
	@echo "Usage:"
	@echo "  make hardware    # Build for hardware"
	@echo "  make test        # Build for testing"
	@echo "  make both        # Build both"

.PHONY: all hardware test both check size clean help
```
</complete_enhanced_makefile>

<quick_build_commands>
```bash
# Build for testing (nt_emu)
make test

# Build for hardware (distingNT)
make hardware

# Build both
make both

# Check symbols
make test check

# Show size
make test size

# Clean everything
make clean
```
</quick_build_commands>
</building_for_testing>

<running_tests>
<load_plugin_in_nt_emu>
1. Start VCV Rack:
   ```bash
   /Applications/VCV\ Rack\ 2.app/Contents/MacOS/Rack -d
   ```

2. Add NT Emulator module to your patch

3. Load your plugin:
   - Click the nt_emu display
   - Navigate menu with encoders
   - Select "Load Plugin"
   - Browse to your `.dylib` (macOS), `.so` (Linux), or `.dll` (Windows)

4. Test your plugin:
   - Connect audio/CV to inputs
   - Adjust parameters
   - View display output
   - Check audio output
</load_plugin_in_nt_emu>

<example_test_patch>
```
[VCO] → [nt_emu] → [Scope]
          ↑
      [MIDI-CV]
```

Test workflow:
1. Send audio to input
2. Send MIDI notes (if applicable)
3. Adjust parameters
4. View waveforms on scope
5. Check display rendering
</example_test_patch>
</running_tests>

<debugging>
<using_lldb>
macOS/Linux debugging:

```bash
# Start VCV Rack under debugger
lldb /Applications/VCV\ Rack\ 2.app/Contents/MacOS/Rack

# Set breakpoint in your plugin
(lldb) breakpoint set --file my_plugin.cpp --line 42
(lldb) breakpoint set --name step

# Run with debug output
(lldb) run -d

# When breakpoint hits:
(lldb) print pThis->gain
(lldb) step
(lldb) continue
```
</using_lldb>

<using_gdb>
Linux debugging:

```bash
# Start under GDB
gdb --args ./Rack -d

# Set breakpoints
(gdb) break my_plugin.cpp:42
(gdb) break step

# Run
(gdb) run

# Debug commands
(gdb) print variable
(gdb) backtrace
(gdb) continue
```
</using_gdb>

<debug_output>
Add logging to your plugin:

```cpp
#include <cstdio>

void step(_NT_algorithm* self, float* busFrames, int numFramesBy4) {
    fprintf(stderr, "step() called with %d frames\n", numFramesBy4 * 4);

    // Your code...

    if (someCondition) {
        fprintf(stderr, "Warning: condition detected!\n");
    }
}
```

View output:
```bash
/Applications/VCV\ Rack\ 2.app/Contents/MacOS/Rack -d 2>&1 | grep "step"
```
</debug_output>

<visual_debugging>
Use the display for debugging:

```cpp
bool draw(_NT_algorithm* self) {
    _myAlgorithm* pThis = (_myAlgorithm*)self;

    // Show internal state
    char buf[64];
    sprintf(buf, "gain: %.2f", pThis->gain);
    NT_drawText(10, 10, buf);

    sprintf(buf, "phase: %u", pThis->phase);
    NT_drawText(10, 25, buf);

    // Show activity indicator
    if (pThis->active) {
        NT_drawShapeI(kNT_rectangle, 200, 10, 210, 20, 15);
    }

    return false;
}
```
</visual_debugging>
</debugging>

<build_system_integration>
<complete_project_structure>
```
my_plugin/
├── my_plugin.cpp
├── Makefile              # Dual-target build system
├── distingNT_API/        # Git submodule
├── plugins/
│   ├── my_plugin.o       # Hardware build
│   └── my_plugin.dylib   # Test build
└── README.md
```
</complete_project_structure>

<automated_testing_script>
Create `test.sh`:

```bash
#!/bin/bash
# Automated test build script

set -e

echo "=== Building test plugin ==="
make test

echo ""
echo "=== Checking symbols ==="
make test check

echo ""
echo "=== Plugin size ==="
make test size

echo ""
echo "=== Test plugin ready ==="
echo "Load in nt_emu: plugins/my_plugin.dylib"
```

Make executable:
```bash
chmod +x test.sh
./test.sh
```
</automated_testing_script>

<ci_cd_integration>
Recommended GitHub Actions release workflow:

```yaml
name: Build and Release My Plugin

on:
  push:
    tags:
      - "v*"

permissions:
  contents: write

jobs:
  build-and-release:
    runs-on: macos-latest

    steps:
      - name: Checkout repository
        uses: actions/checkout@v4
        with:
          submodules: true
          fetch-depth: 0

      - name: Install ARM toolchain
        run: |
          brew update
          brew install --cask gcc-arm-embedded

      - name: Verify installation
        run: |
          arm-none-eabi-g++ --version

      - name: Build plugin
        run: |
          make clean
          make hardware

      - name: Prepare release archive
        run: |
          mkdir -p release/programs/plug-ins
          cp plugins/my_plugin.o release/programs/plug-ins/
          cd release
          zip -r ../my_plugin-plugin.zip programs
          cd ..
          echo "Created zip contents:"
          unzip -l my_plugin-plugin.zip

      - name: Create GitHub Release
        uses: softprops/action-gh-release@v2
        with:
          files: my_plugin-plugin.zip
          generate_release_notes: true
        env:
          GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
```

This workflow is available as `templates/release.yaml`. Copy it to `.github/workflows/release.yaml`, replace `my_plugin` with the Makefile `PLUGIN_NAME`, and push a `v*` tag to publish the release archive. It intentionally builds the hardware `.o`; keep desktop `make test` checks local or add a separate CI workflow if needed.
</ci_cd_integration>
</build_system_integration>

<common_issues>
<plugin_wont_load>
Symptoms: Plugin doesn't appear in nt_emu menu or fails to load.

Solutions:

1. Check exports:
   ```bash
   # macOS
   nm -gU plugins/my_plugin.dylib | grep plugin

   # Linux
   nm -D plugins/my_plugin.so | grep plugin
   ```

   Should show: `pluginEntry`, `calculateRequirements`, `construct`, `step`

2. Verify C linkage:
   ```cpp
   // NOT needed for distingNT API, but check if added
   // extern "C" is only for nt_emu test plugins sometimes
   ```

3. Check for exceptions:
   Build must use `-fno-exceptions -fno-rtti`

Plugin crashes on load:

1. Check initialization:
   ```cpp
   _NT_algorithm* construct(...) {
       _myAlgorithm* alg = new (ptrs.sram) _myAlgorithm();

       // MUST set these:
       alg->parameters = parameters;
       alg->parameterPages = &parameterPages;

       // Initialize all state
       alg->gain = 1.0f;

       return alg;
   }
   ```

2. Verify memory calculations:
   ```cpp
   void calculateRequirements(...) {
       req.numParameters = ARRAY_SIZE(parameters);  // MUST match
       req.sram = sizeof(_myAlgorithm);  // Correct size
   }
   ```
</plugin_wont_load>

<no_audio_output>
Check bus routing:

```cpp
void step(_NT_algorithm* self, float* busFrames, int numFramesBy4) {
    _myAlgorithm* pThis = (_myAlgorithm*)self;

    // Verify parameters are valid
    int inputBus = pThis->v[kParamInput];
    int outputBus = pThis->v[kParamOutput];

    fprintf(stderr, "Input bus: %d, Output bus: %d\n", inputBus, outputBus);

    // Check busses aren't 0
    if (inputBus == 0 || outputBus == 0) {
        fprintf(stderr, "Warning: Invalid bus assignment!\n");
        return;
    }

    // Continue processing...
}
```
</no_audio_output>

<display_not_updating>
Check draw() return value:

```cpp
bool draw(_NT_algorithm* self) {
    // Draw content...

    // Return false to show standard parameter line
    // Return true to hide parameter line
    return false;
}
```

Verify factory registration:

```cpp
static const _NT_factory factory = {
    // ...
    .draw = draw,  // MUST be set
    // ...
};
```
</display_not_updating>

<midi_not_working>
Enable MIDI handler:

```cpp
static const _NT_factory factory = {
    // ...
    .midiMessage = midiMessage,  // Add this
    // ...
};

void midiMessage(_NT_algorithm* self, uint8_t b0, uint8_t b1, uint8_t b2) {
    fprintf(stderr, "MIDI: %02x %02x %02x\n", b0, b1, b2);
    // Handle MIDI...
}
```
</midi_not_working>
</common_issues>

<best_practices>
<development_workflow>
1. Write code with test build in mind:
   ```cpp
   // Use fprintf for debugging (visible in test)
   fprintf(stderr, "Debug: value = %f\n", value);

   // Use draw() for visual debugging
   char buf[32];
   sprintf(buf, "%.2f", value);
   NT_drawText(10, 10, buf);
   ```

2. Test incrementally:
   - Build test version
   - Load in nt_emu
   - Test one feature
   - Fix and rebuild
   - Repeat

3. Only build hardware when stable:
   ```bash
   # Test thoroughly first
   make test
   # Load and test in nt_emu

   # Once working, build for hardware
   make hardware
   ```
</development_workflow>

<performance_testing>
Test performance in nt_emu:

```cpp
#include <chrono>

void step(_NT_algorithm* self, float* busFrames, int numFramesBy4) {
    auto start = std::chrono::high_resolution_clock::now();

    // Your DSP code...

    auto end = std::chrono::high_resolution_clock::now();
    auto duration = std::chrono::duration_cast<std::chrono::microseconds>(end - start);

    if (duration.count() > 100) {  // Flag slow frames
        fprintf(stderr, "Warning: slow frame: %ld µs\n", duration.count());
    }
}
```
</performance_testing>

<test_checklist>
Before deploying to hardware:

- [ ] Plugin loads in nt_emu
- [ ] Audio passes through correctly
- [ ] All parameters work
- [ ] Display renders correctly
- [ ] MIDI handling works (if applicable)
- [ ] No crashes or errors
- [ ] Performance is acceptable
- [ ] Hardware build succeeds
- [ ] Symbol check passes
</test_checklist>
</best_practices>

<summary>
nt_emu Benefits:
- ✅ Rapid iteration without hardware
- ✅ Full debugging support
- ✅ Visual feedback
- ✅ No SD card deployment
- ✅ Safe development environment

Workflow:
1. Develop with `make test`
2. Test in nt_emu
3. Debug with LLDB/GDB
4. Deploy with `make hardware`

Key Difference:
- **Test**: Native shared library (.dylib/.so/.dll)
- **Hardware**: ARM relocatable object (.o)

Use nt_emu for all development and testing, then build for hardware only when ready to deploy!
</summary>
