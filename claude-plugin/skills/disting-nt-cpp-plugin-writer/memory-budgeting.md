# Plug-in memory budgeting

Use this when a loader rejects `.text`, reviewing ARM sections, or deciding where
code, per-instance state and scratch belong. Diagnose the exhausted pool before
removing functionality or increasing a different allocation.

## Separate the budgets

1. **Loaded plugin image:** executable sections, readonly tables, static data and
   relocations consume loader pools. Co-loading two plugin binaries must fit
   together. A multi-factory binary includes all its engine code, even when only
   one factory is selected.
2. **Per-instance allocations:** `calculateRequirements()` requests SRAM, DRAM,
   DTC and ITC from the algorithm allocation pools. These are not the plugin's
   ELF code-size budget. A global memory screen with free DRAM or a12 KiB ITC
   entry does not establish available plugin-loader `.text` space.
3. **Temporary scratch:** `NT_globals.workBuffer` is DTC scratch. Check
   `workBufferSizeBytes`; retain no data across callbacks and keep a safe fallback.

Compare the module's plugin-specific **Misc / Plug-ins / View info** with actual
ELF sections. `arm-none-eabi-size`'s headline `text` combines executable code and
readonly data; it is not a measurement of ordinary fast `.text` alone.

## Supported DRAM code placement

The SDK now provides a mechanism that was still only proposed in the August2026
notes: `_NT_DRAM_SECTION` places a compiled function in `.text.nt_dram`, the
loader's DRAM-code section, instead of ordinary fast code.

```cpp
#include <distingnt/api.h>

_NT_DRAM_SECTION
bool draw(_NT_algorithm* self) {
    // Existing display implementation; only its code placement changes.
    return false;
}
```

Expert Sleepers added the macro and an official usage example in SDK commit
[`5a4910d1d4233180114d6aee5ddaa4b8aec577e8`](https://github.com/expertsleepersltd/distingNT_API/commit/5a4910d1d4233180114d6aee5ddaa4b8aec577e8)
(2026-09-07). See
[`api.h`](https://github.com/expertsleepersltd/distingNT_API/blob/5a4910d1d4233180114d6aee5ddaa4b8aec577e8/include/distingnt/api.h)
and [`examples/gain.cpp`](https://github.com/expertsleepersltd/distingNT_API/blob/5a4910d1d4233180114d6aee5ddaa4b8aec577e8/examples/gain.cpp),
which annotates `pluginEntry`. Verified against these primary sources on2026-10-27.
The header does not state the minimum firmware release. Direct hardware
acceptance on2026-10-27 verified this mechanism on firmwarev1.19.0: DRAM-tagged
construction, UI/metadata and preset callbacks executed while two plugin images
were co-loaded. This establishes a known-working firmware, not the earliest
supported release; verify the actual target rather than inferring compatibility
from SDK availability or API version alone.

For shared ARM/desktop sources, use a project wrapper: Mach-O section syntax is
different, so host tests should leave ordinary sections. Optional `noinline`
prevents a cold helper being copied back into hot callers; it is a project
placement choice, not part of the SDK macro.

```cpp
#if defined(__arm__)
#define NT_COLD _NT_DRAM_SECTION __attribute__((noinline))
#else
#define NT_COLD
#endif
```

Good candidates: rendering, menus, metadata discovery/validation, construction,
and preset serialization. Keep sample DSP, clock/gate processing, MIDI receipt
and timing-critical atomics/handoffs in fast code unless measurements justify a
change. Review the call graph: a UI helper called from audio still consumes audio
time. Placement changes require latency/CPU checks as well as unchanged logic.

The attribute changes compiled code placement, not `req.dram`, runtime behaviour
or file format. It does not move arbitrary `.data.rel.ro` tables or enable custom
code in flash. Cross-region calls may require loader veneers: a successful link
or host test alone does not prove target loading and execution.

## Inspect, budget, verify

1. Run `arm-none-eabi-size -A`, `arm-none-eabi-readelf -SW`, and
   `arm-none-eabi-readelf -sW`; use `arm-none-eabi-nm -S --size-sort -C` to locate
   large functions. Confirm **each intended function's actual section**. Inlining
   and helpers can leave code elsewhere.
2. Report separately: ordinary executable `.text*` excluding `.text.nt_dram`,
   `.text.nt_dram`, `.rodata*`, and static `.data*`/`.bss*`. Compiler-generated
   `.rodata.nt_dram.*` strings remain readonly data, not additional code.
3. Sum ordinary fast code across the intended plugin binaries, leaving explicit
   alignment/veneer headroom. Make scenario budgets configurable, not assertions
   that a dated pool size is a permanent ABI limit.
4. Add a placement regression: cold functions stay in DRAM; hot DSP/MIDI/cursor
   functions stay in ordinary executable sections. Run behavioral/sanitizer tests,
   static analysis and the ARM import guard on the same final artifact. Host libc
   availability is not evidence of firmware exports: v1.19.0 rejected a newly
   introduced `memchr` import during this acceptance. Use an explicit verified
   import allowlist and bounded local alternatives for unverified calls. Only
   claim another libc call is unsupported after checking that specific export.
5. With authorization, reset/rescan or reboot as required to unload old plugin
   images, then physically co-load the intended combination. Removing an
   algorithm instance alone need not unload its plugin image. Preserve the user's
   preset before any reset or structural test. Compare plugin View info, test
   cross-region execution and timing, and record hardware evidence separately.

## ELF relocation hygiene (`R_ARM_GOT_BREL` + `R_ARM_ABS32` collision)

On physical disting NT hardware (observed 2026-12-04 during `nt_marbles` hardware debugging), the on-device ELF loader corrupts `R_ARM_ABS32` pointer-table entries whenever the **same symbol** also has an `R_ARM_GOT_BREL` relocation in code: the loader writes the symbol's **GOT offset** (e.g. `0x00000020`) into the data pointer slot instead of its relocated SDRAM address (`0x81xxxxxx`).

This commonly happens in multi-file `-fPIC` plugins (such as Eurorack/Mutable ports) when an `extern` lookup table or function is both stored in a static pointer array (`R_ARM_ABS32` in `.data.rel` / `.data.rel.ro`) and referenced directly from code in another translation unit (`R_ARM_GOT_BREL` in `.text`). Native/emulator linkers (`ld64`, GNU `ld`) handle this normally, so the bug only manifests on physical hardware — where dereferencing the small GOT offset reads Cortex-M7 ITCM memory as garbage floats/data instead of faulting.

**Prevention and CI check:**
- Access table-backed symbols consistently through one path (e.g., index the pointer table rather than taking both a direct `extern` reference and a pointer-table entry), and remove unused pointer tables that alias live LUTs.
- Gate every hardware build's `inspect` target on `arm-none-eabi-readelf -W -r <plugin>.o`, failing if any symbol carries `R_ARM_GOT_BREL` together with `R_ARM_ABS32` (or any other relocation type):

```bash
python3 -c '
import re, subprocess, sys
from collections import defaultdict
out = subprocess.check_output(["arm-none-eabi-readelf", "-W", "-r", sys.argv[1]], text=True)
by_sym = defaultdict(set)
for line in out.splitlines():
    m = re.match(r"^[0-9a-f]+\s+[0-9a-f]+\s+(\S+)\s+(?:[0-9a-f]+\s+)?(\S+)$", line.strip())
    if m and m.group(1).startswith("R_ARM_"):
        by_sym[m.group(2)].add(m.group(1))
bad = [(s, sorted(t)) for s, t in sorted(by_sym.items()) if "R_ARM_GOT_BREL" in t and len(t) > 1]
if bad:
    for s, t in bad: print(f"GOT collision: {s}: {t}", file=sys.stderr)
    sys.exit(1)
' plugins/<plugin>.o
```

## Historical pool facts and remaining limits

Os's public `#disting-nt-c-api` discussion on2026-08-21/22 stated loader pools of
64 KiB ITC,24 KiB DTC and512 KiB DRAM; those capacities were explicitly not
promised permanent. In two inspected plugins, View info matched ordinary `.text`
to ITC, `.data`/`.data.rel.ro` to DTC, and `.rodata` to DRAM within alignment.
These are dated observations, not universal limits.

Persistent per-instance state belongs in requested algorithm memory rather than
static DTC. Immutable pointer-containing tables may still land in `.data.rel.ro`;
verify ELF placement rather than assuming `const` means DRAM. Moving those tables
was discussed separately; `_NT_DRAM_SECTION` is not evidence that their loader
placement changed. Built-in code mostly runs from flash, which is not a supported
custom-plugin destination. A discussed12 KiB3pot ITC reservation is firmware-owned
space, not additional plugin capacity.
