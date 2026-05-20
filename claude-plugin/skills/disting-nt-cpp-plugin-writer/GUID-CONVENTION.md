# GUID Convention Update ✅

## Summary

Updated all skill documentation to reflect the proper GUID naming convention for distingNT plugins.

## My Developer Identity

**Stage Name:** Thorinside
**Developer ID:** `Th` (always the first two characters of my GUIDs)
**Last Two Characters:** Must be a unique combination for each plugin I create

When creating plugins for me, always use `Th` as the first two GUID characters, then choose unique final two characters based on the plugin name.

## GUID Convention

### Format: `[Developer ID (2 chars)][Plugin ID (2 chars)]`

**Structure:**
- **Characters 1-2**: Developer identifier
  - First letter capitalized from GitHub username
  - Examples: `Th` (thorinside), `Ns` (nealsanche), `Es` (expertsleepers)

- **Characters 3-4**: Plugin identifier
  - Identifies the specific plugin
  - Examples: `GR` (grids), `Os` (oscillator), `Fx` (effect)

### Examples

```cpp
// Good GUID examples following convention:
.guid = NT_MULTICHAR('T', 'h', 'G', 'R')  // Thorinside + Grids
.guid = NT_MULTICHAR('N', 's', 'O', 's')  // Nealsanche + Oscillator
.guid = NT_MULTICHAR('E', 's', 'F', 'x')  // Expertsleepers + Effect
.guid = NT_MULTICHAR('J', 'd', 'D', 'l')  // JohnDoe + Delay

// Bad examples:
.guid = NT_MULTICHAR('m', 'y', 'f', 'x')  // ❌ All lowercase (reserved for firmware)
.guid = NT_MULTICHAR('M', 'y', 'f', 'x')  // ⚠️  Has capitals but doesn't follow convention
```

### Rules

1. **Must contain at least one capital letter** (all lowercase reserved for internal firmware)
2. **First 2 characters identify developer** (from GitHub username)
3. **Last 2 characters identify plugin**
4. **Must be unique** across all plugins

## What Was Updated

### 1. reference.md

**Before:**
```cpp
// Must contain at least one capital letter
.guid = NT_MULTICHAR('M', 'y', 'F', 'x')
```

**After:**
```cpp
// GUID Convention: [Developer ID (2 chars)][Plugin ID (2 chars)]
// First 2 chars = Developer (first letter capitalized from GitHub username)
// Last 2 chars = Plugin identifier
.guid = NT_MULTICHAR('T', 'h', 'G', 'R')  // Thorinside + Grids
.guid = NT_MULTICHAR('N', 's', 'O', 's')  // Nealsanche + Oscillator
.guid = NT_MULTICHAR('E', 's', 'F', 'x')  // Expertsleepers + Effect
```

Added detailed explanation:
- Developer ID mapping (Th, Ns, Es)
- Plugin ID examples (GR, Os, Fx)
- Firmware reservation note

### 2. examples.md

**Before:**
```cpp
// ❌ WRONG: All lowercase GUID
.guid = NT_MULTICHAR('m', 'y', 'f', 'x')

// ✅ CORRECT: At least one capital letter
.guid = NT_MULTICHAR('M', 'y', 'f', 'x')
```

**After:**
```cpp
// ❌ WRONG: All lowercase GUID (reserved for firmware)
.guid = NT_MULTICHAR('m', 'y', 'f', 'x')

// ⚠️  Has capitals but doesn't follow convention
.guid = NT_MULTICHAR('M', 'y', 'f', 'x')

// ✅ CORRECT: [Developer ID][Plugin ID] convention
.guid = NT_MULTICHAR('T', 'h', 'O', 's')  // Thorinside + Oscillator
.guid = NT_MULTICHAR('N', 's', 'F', 'x')  // Nealsanche + Effect
```

### 3. quick-start.md

**Updated "Common Pitfalls" section:**

**Before:**
```cpp
.guid = NT_MULTICHAR('m', 'y', 'f', 'x')  // ❌ Wrong - all lowercase
.guid = NT_MULTICHAR('M', 'y', 'f', 'x')  // ✅ Correct - has capital M
```

**After:**
```cpp
.guid = NT_MULTICHAR('m', 'y', 'f', 'x')  // ❌ Wrong - all lowercase (reserved)
.guid = NT_MULTICHAR('M', 'y', 'f', 'x')  // ⚠️  Has capitals but doesn't follow convention
.guid = NT_MULTICHAR('T', 'h', 'O', 's')  // ✅ Correct - Thorinside + Oscillator
```

Added reminder: `[Developer ID][Plugin ID]` - First 2 chars = you, Last 2 chars = plugin

### 4. templates/simple-plugin.cpp

**Before:**
```cpp
.guid = NT_MULTICHAR('Y', 'o', 'u', 'r'),  // MUST contain at least one capital letter
```

**After:**
```cpp
.guid = NT_MULTICHAR('Y', 'o', 'u', 'r'),  // Convention: [Developer ID][Plugin ID]
                                            // First 2: Your initials (capitalized)
                                            // Last 2: Plugin identifier
                                            // Example: 'Th','Os' = Thorinside Oscillator
```

### 5. templates/advanced-plugin.cpp

**Before:**
```cpp
.guid = NT_MULTICHAR('A', 'd', 'v', 'P'),
```

**After:**
```cpp
.guid = NT_MULTICHAR('Y', 'o', 'A', 'd'),  // Convention: [Developer ID][Plugin ID]
                                            // First 2: Your initials (e.g., 'Yo' = your_name)
                                            // Last 2: Plugin ID (e.g., 'Ad' = Advanced)
                                            // Example: 'ThGR' = Thorinside Grids
```

## Real-World Examples

### From Existing Plugins

```cpp
// nt_grids by thorinside
.guid = NT_MULTICHAR('T', 'h', 'G', 'R')
// Th = thorinside (GitHub username)
// GR = grids (plugin name)

// nt_enosc by nealsanche
.guid = NT_MULTICHAR('N', 's', 'E', 'o')
// Ns = nealsanche
// Eo = enosc

// tin_ear by thorinside
.guid = NT_MULTICHAR('T', 'h', 'T', 'e')
// Th = thorinside
// Te = tin ear
```

## Usage Guide

### For New Developers

1. **Determine your developer ID** (2 chars):
   - Take your GitHub username
   - Capitalize first letter
   - Use first 2 characters
   - Examples:
     - `thorinside` → `Th`
     - `nealsanche` → `Ns`
     - `johndoe` → `Jd`

2. **Choose plugin ID** (2 chars):
   - Abbreviate your plugin name
   - Examples:
     - `grids` → `GR`
     - `oscillator` → `Os`
     - `effect` → `Fx`
     - `delay` → `Dl`
     - `reverb` → `Rv`

3. **Combine them**:
   ```cpp
   .guid = NT_MULTICHAR('Y', 'o', 'P', 'l')
   //                    └─┬─┘ └─┬─┘
   //                   Developer Plugin
   ```

### Checking for Conflicts

GUIDs must be unique. Before finalizing:

1. Check existing plugins in the community
2. Search GitHub for your GUID
3. If conflict, adjust plugin ID characters

### Best Practices

✅ **Do:**
- Follow the `[Developer][Plugin]` convention
- Use meaningful plugin abbreviations
- Keep developer ID consistent across your plugins
- Document your GUID choice in code comments

❌ **Don't:**
- Use all lowercase (reserved)
- Use random characters without meaning
- Reuse GUIDs from other plugins
- Change GUIDs after release

## Benefits of Convention

1. **Namespace Management**: Developer IDs prevent conflicts
2. **Attribution**: Easy to identify plugin author
3. **Organization**: All plugins by same developer share prefix
4. **Collision Avoidance**: 4-character space with structure reduces conflicts
5. **Professional**: Consistent naming across community

## Migration Notes

If you have existing plugins with non-conforming GUIDs:

### Should You Change?

**Consider changing if:**
- Plugin is not yet released
- GUID has all lowercase (reserved for firmware)
- Early development stage

**Keep existing GUID if:**
- Plugin is already released
- Users have presets with that GUID
- GUID has at least one capital (functional)

### How to Migrate

If changing GUID:

1. Update `.guid` in factory
2. Update all documentation
3. Notify users if plugin was released
4. Consider backwards compatibility for presets

```cpp
// Before (non-conforming but functional)
.guid = NT_MULTICHAR('M', 'y', 'f', 'x')

// After (following convention)
.guid = NT_MULTICHAR('N', 's', 'F', 'x')  // Nealsanche + Effect
```

## Summary

The GUID convention provides:
- **Structure**: `[Developer (2)][Plugin (2)]`
- **Attribution**: Developer identification
- **Organization**: Consistent naming
- **Compatibility**: Avoids firmware conflicts

All skill documentation now reflects this convention with clear examples and explanations.

---

**Updated**: 2025-10-25
**Files Modified**: reference.md, examples.md, quick-start.md, templates/*.cpp
**Convention**: `[Developer ID][Plugin ID]` with capitalized developer initial
