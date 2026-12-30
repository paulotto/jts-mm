<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# s09 — C/C++ API comments (coding conventions)

These rules tell you where headers go and how to comment the C and C++ code of the project. Follow them
when you change the firmware or the native capture module. Editors and Doxygen then show the same help
text.

## 1. Layout rule (`include/` vs `src/`)

Headers and sources live in separate trees. Do not put a header next to its source.

| File | Firmware (C), in `firmware/jtsmm/` | Native module (C++), in `software/jtsmm/native/` |
|---|---|---|
| Header | `include/jtsmm/<layer>/<name>.h` | `include/jtsmm_native/<name>.hpp` |
| Source | `src/<layer>/<name>.c` | `src/<name>.cpp` |
| Include line | `"jtsmm/<layer>/<name>.h"` | `"jtsmm_native/<name>.hpp"` |

- The firmware layers are `app`, `runtime`, `platform`, `domain` and `drivers`.
- Headers used by all layers are directly in `include/jtsmm/` (`config.h`, `pins.h`, `records.h`,
  `version.h`).
- `tusb_config.h` stays in `include/`, because TinyUSB needs the bare name.
- PIO headers are generated from `pio/*.pio`. Never edit them.

The rules do not cover `third_party/` and `tests/`.

## 2. Comment format: Doxygen with `@` commands

```c
/**
 * @brief One-sentence summary.
 *
 * @details Longer context, invariants, ordering, cross-refs to docs/.
 *
 * @param name Description with units / NULL rules / ranges.
 * @return What success and failure mean.
 *
 * @note Threading, ISR, or side-effect constraints.
 * @see related_symbol, docs/hardware/h05_….md
 */
```

**Where**

1. Every file starts with a `@file` block.
2. The full block sits at the declaration in the header. The definition needs no second one.
3. A `static` helper carries its block at the definition.
4. Enum types and unclear enum values or struct fields get a short `/**< … */`.

**What**

- What the function does, and when to call it.
- Unit, valid range, ownership and NULL handling of each parameter.
- Return value for success and error.
- Side effects on buffers, USB, pins or flash.
- Limits for threads, cores and interrupts, and the required order of calls.

Use the terms of the project, for example `t_master_us` or DRDY, instead of phrases like "handles data".

## 3. Generating HTML (optional)

```bash
(cd firmware/jtsmm && doxygen Doxyfile)          # writes firmware/jtsmm/doxygen/html/
(cd software/jtsmm/native && doxygen Doxyfile)   # writes software/jtsmm/native/doxygen/html/
```

Doxygen warns about missing comments. No automatic check runs it, so look at the warnings when you add a
function. Git ignores both output folders.

## See also

[`h05` microcontroller firmware](../hardware/h05_microcontroller_firmware.md),
[firmware README](../../firmware/jtsmm/README.md),
[`software/jtsmm` README](../../software/jtsmm/README.md).

<!-- docs-reviewed: 2026-12-30 -->
