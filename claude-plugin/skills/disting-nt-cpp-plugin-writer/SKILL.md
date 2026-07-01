---
name: disting-nt-cpp-plugin-writer
description: Develops C++ plugins for Expert Sleepers distingNT Eurorack module with API v13 support, templates, DSP patterns, MIDI handling, wavetable access, and custom UI. Use when working with distingNT, Eurorack plugins, ARM Cortex-M7 development, or when user mentions distingNT or Expert Sleepers.
---

<objective>
The distingNT is a powerful Eurorack module from Expert Sleepers that supports custom C++ plugins running on ARM Cortex-M7 hardware. These plugins can process audio at full sample rate, handle MIDI, render custom UI, and access all 64 audio/CV busses (12 input + 8 output + 44 aux).

This skill provides everything needed to develop professional-quality C++ plugins for the distingNT hardware, including API documentation, production-ready templates, DSP building blocks, and build system configuration.
</objective>

<quick_start>
<interactive_wizard>
Use the `/disting-plugin` command for guided plugin development:

- **Create new plugin**: `/disting-plugin new` - Interactive wizard with simple or advanced modes
- **Maintain existing**: `/disting-plugin maintain` - Load context for an existing plugin
- **Menu**: `/disting-plugin` - Choose from options

The wizard handles GUID generation, parameter setup, feature selection, and generates ready-to-build code.
</interactive_wizard>

<hardware_development>
1. Install ARM toolchain: `brew install arm-none-eabi-gcc`
2. Clone API: `git submodule add https://github.com/expertsleepersltd/distingNT_API.git`
3. Copy template: Use `simple-plugin.cpp` as starting point
4. Customize GUID, name, and DSP code
5. Build: `make hardware`
6. Deploy: Copy `.o` file to distingNT SD card
</hardware_development>

<desktop_testing>
Recommended workflow for faster development:

1. Install VCV Rack and nt_emu module
2. Build for testing: `make test` (creates .dylib/.so/.dll)
3. Load plugin in nt_emu module
4. Test interactively with debugging
5. Once working, build for hardware: `make hardware`

See [testing.md](testing.md) for complete testing workflow.
</desktop_testing>
</quick_start>

<reference_guides>
For detailed information:

**API reference**: [reference.md](reference.md) - Complete API reference for distingNT API v13
**Common patterns**: [examples.md](examples.md) - DSP building blocks and code snippets
**Quick start guide**: [quick-start.md](quick-start.md) - Step-by-step setup instructions
**Testing guide**: [testing.md](testing.md) - Test plugins using nt_emu VCV Rack emulator
**Templates**: Production-ready plugin templates in templates/ directory, including `release.yaml` for GitHub tag releases
</reference_guides>

<capabilities>
- Full API v13 Coverage: All data structures, functions, callbacks, JSON serialization, slot interface, parameterUiPrefix, dynamic parameter pages
- Wavetable Support: Load wavetables from SD card, mipmap access, interpolation
- Production Templates: Simple and advanced templates with wavetable integration
- DSP Library: Filters, oscillators, envelopes, delays, FIR convolution
- MIDI Support: Channel messages, realtime messages, SysEx (v9+)
- Custom UI: Pots, buttons, encoders, display rendering
- Build System: ARM Cortex-M7 optimized with .text size analysis
- Final Polish: Static analysis, const-correctness, ROM/RAM placement, and embedded C++ style review before release
- GitHub Actions Release Template: tag-triggered `release.yaml` that builds hardware `.o` files and publishes disting NT-ready zip archives
- Memory Management: SRAM, DRAM, DTC, ITC allocation patterns
- Size Limits: 64KB plugin limit, optimize after 20KB
</capabilities>

<final_polish>
Before considering generated plugin code ready to publish or hand to others, run a final polish pass:

1. Build with the hardware target and the strictest warning level the project supports. Fix warnings instead of suppressing them unless the warning is clearly false-positive and documented.
2. Run static analysis when tools are available. Prefer `clang-tidy` with the plugin's actual include paths or `compile_commands.json`; also run `cppcheck --enable=warning,style,performance,portability --std=c++17 --suppress=missingIncludeSystem .` for broad embedded C++ hygiene.
3. Inspect the final `.o` with `arm-none-eabi-size` and, when investigating placement, `arm-none-eabi-nm -S --size-sort` or `arm-none-eabi-objdump -h` so read-only tables are not accidentally consuming scarce RAM.
4. Do a manual embedded C++ readability pass focused on generated-code tells:
   - Use immutable lookup tables for display strings: `static char const * const kModeStrings[] = { "Off", "On" };`
   - Do not add `NULL`/`nullptr` sentinel entries to fixed-size enum string arrays unless the API explicitly requires a terminated list.
   - Keep enum string tables exactly aligned with enum values; use `static_assert` or a count constant when possible.
   - Prefer `constexpr`, `static const`, or `static char const * const` for fixed metadata so the compiler can place it in read-only storage.
   - Avoid dynamic allocation, blocking I/O, logging, formatting, or expensive table construction in audio-rate callbacks.
   - Check pointer and reference constness: make both the pointee and pointer immutable when neither should change.
5. Summarize remaining static-analysis findings, if any, and explain why each was left unresolved.
</final_polish>

<success_criteria>
Plugin development is successful when:

- Plugin compiles without errors for ARM Cortex-M7
- Static analysis and final embedded C++ polish pass have been run, with warnings fixed or explicitly justified
- Audio processing works correctly at full sample rate
- MIDI handling responds to expected messages
- Custom UI renders properly on distingNT display
- Plugin loads and runs on hardware or nt_emu emulator
- Memory allocation stays within SRAM/DRAM limits
- MIT LICENSE file is included in the plugin directory
</success_criteria>
