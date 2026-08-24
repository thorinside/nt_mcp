# Plug-in memory budgeting

Use this reference when diagnosing loader limits, reviewing object sections, or deciding where plug-in state and scratch buffers belong.

## Authority and date

The pool and loader details below were stated by Expert Sleepers (`os`) in the public `#disting-nt-c-api` Discord discussion on 2026-08-21 and 2026-08-22. Os explicitly said the pool sizes are not guaranteed to remain the same. Re-check the target firmware, API, module `View info`, and the actual ARM object before treating any number or section placement as current.

## Current memory model from that discussion

- The stated pools were 64 KiB ITC, 24 KiB DTC, and 512 KiB DRAM.
- In two inspected plug-ins, module `View info` matched `.text` to ITC, `.data` plus `.data.rel.ro` to DTC, and `.rodata` to DRAM, within alignment. Treat this as observed loader behavior, not a stable ABI contract.
- The 24 KiB DTC pool applies to static allocations such as `.bss`. Static DTC is discouraged for plug-in-owned state.
- Memory requested per instance through `calculateRequirements()` comes from the much larger global pool also used by built-in algorithms; it is not part of the 24 KiB static-DTC budget. Put persistent plug-in data in the requested SRAM, DRAM, or DTC blocks as appropriate.
- `NT_globals.workBuffer` is in DTC and is intended for temporary data that does not persist outside `step()`. The API exposes its size at runtime through `workBufferSizeBytes`, so check the available size before use and retain a safe fallback when necessary.
- Built-in algorithm code runs mostly from flash, with selected performance-critical functions in ITC. This does not provide a supported route for custom plug-in code to execute from flash.

## Do not budget proposed changes

- Moving cold code between memory regions was only discussed as a possibility. Cross-region calls can require veneer functions, and no cold-code placement mechanism was established.
- Moving `.data.rel.ro` and `.data.rel.ro.local` into DRAM was identified as a plausible future loader change, not current behavior.
- Installing custom plug-in code into the execute-in-place flash was not being pursued: the processor cannot write the same flash from which it is executing, and a RAM-resident writeback scheme was considered too risky and complex.
- A 12 KiB ITC reservation for the built-in 3pot algorithm was discussed as firmware-owned space. It is not available plug-in capacity and must not be included in a plug-in budget unless released by verified target firmware.

## Practical inspection

Use `arm-none-eabi-size -A`, `arm-none-eabi-readelf -S`, and `arm-none-eabi-nm -S --size-sort -C` to explain the object, then compare those sections with the module's `View info`. Optimize only against an observed constraint on the target firmware; never hard-code the dated pool values into plug-in behavior.
