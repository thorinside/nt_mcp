# disting NT plug-in GUIDs

Every algorithm factory needs a stable four-character GUID:

```cpp
.guid = NT_MULTICHAR('T', 'h', 'O', 's')
```

## Official API rule

The current API header requires every plug-in GUID to contain at least one capital letter. All-lowercase GUIDs are reserved for built-in algorithms.

That is the platform rule. The API does not require a particular developer/plugin split.

## Recommended community convention

A useful convention is:

```text
[two-character developer namespace][two-character algorithm identifier]
```

For example, the `thorinside` projects use `Th` as the developer namespace, followed by two characters chosen for the algorithm:

```cpp
.guid = NT_MULTICHAR('T', 'h', 'O', 's')  // thorinside oscillator
.guid = NT_MULTICHAR('T', 'h', 'G', 'R')  // thorinside grids-style algorithm
```

Use `Th` only for thorinside-owned projects. For another developer, preserve that repository's existing namespace or agree on a new stable one.

## Collision and compatibility rules

- Search the repository, related plug-ins, and available community indexes before choosing a GUID.
- Preserve the GUID forever after release; presets store it to identify the algorithm.
- A renamed or substantially refactored compatible algorithm normally keeps its GUID.
- A genuinely distinct algorithm needs a distinct GUID.
- Do not reuse a GUID merely because an older project appears inactive.
- Add a test for the expected GUID and include it in the pre-release claim/compatibility review.

Examples:

```cpp
// Invalid: all lowercase is reserved for built-in algorithms.
.guid = NT_MULTICHAR('m', 'y', 'f', 'x')

// Valid by the API, assuming it is stable and collision-free.
.guid = NT_MULTICHAR('M', 'y', 'f', 'x')

// Valid project convention for a thorinside-owned oscillator.
.guid = NT_MULTICHAR('T', 'h', 'O', 's')
```

Before release, verify the exact rule again in the pinned official `distingNT_API/include/distingnt/api.h` and check that the chosen four characters are not already in use.
