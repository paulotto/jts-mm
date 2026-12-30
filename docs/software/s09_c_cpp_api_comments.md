<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# s09 — C/C++ API comments (coding conventions)

Rules for the first-party C and C++ code of this repository. They say where headers live and how
an API is documented, so that IDEs, clangd and Doxygen show the same text. Follow them when you
add or change firmware or the native host module.

## At a glance

| Tree | Headers | Sources | Doxygen output |
|------|---------|---------|----------------|
| Firmware (RP2350A, C) | [`firmware/jtsmm/include/`](../../firmware/jtsmm/include/) | [`firmware/jtsmm/src/`](../../firmware/jtsmm/src/) | `firmware/jtsmm/doxygen/html/` |
| Native host module (C++) | [`software/jtsmm/native/include/`](../../software/jtsmm/native/include/) | [`software/jtsmm/native/src/`](../../software/jtsmm/native/src/) | `software/jtsmm/native/doxygen/html/` |

Not covered are `firmware/jtsmm/third_party/` and `firmware/jtsmm/tests/`. The firmware
`Doxyfile` excludes both.

## 1. Layout rule (`include/` vs `src/`)

| Kind | Location |
|------|----------|
| Firmware module headers | `include/jtsmm/<layer>/<name>.h`, included as `"jtsmm/<layer>/<name>.h"` |
| Firmware headers shared by all layers | `include/jtsmm/` (`config.h`, `pins.h`, `records.h`, `version.h`) |
| Firmware sources | `src/<layer>/<name>.c` |
| Native headers | `include/jtsmm_native/<name>.hpp`, included as `"jtsmm_native/<name>.hpp"` |
| Native sources | `src/<name>.cpp` |
| TinyUSB configuration | `firmware/jtsmm/include/tusb_config.h` (TinyUSB needs the bare name) |
| PIO headers | generated into the build tree by `pico_generate_pio_header` from `firmware/jtsmm/pio/*.pio`, never edited by hand |

The firmware layers are `app`, `runtime`, `platform`, `domain` and `drivers`. Do not put a module
header next to its source under `src/`.

## 2. Comment format: Doxygen with `@` commands

Use Javadoc-style blocks, which Doxygen and clangd both read.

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

Use `@` commands, not the Qt-style `\` commands. When you touch a file that still has plain `//`
or `/* */` module notes, turn them into `@file`, `@brief` and `@details`.

### Placement

1. The full block sits on the declaration in the header. A `static` helper carries it at its
   definition in the `.c` or `.cpp` file.
2. A definition that only implements a documented header API needs no second block.
3. Every file starts with a `@file` block.
4. Document each enum type, and each enumerator whose meaning is not obvious, with `/**< … */`.
5. Struct and class fields of the API get a comment when the name does not explain itself.

### Content

A documented symbol should answer these questions without opening other files where possible.

- What it does (`@brief`) and, if not obvious, why and when to call it (`@details`).
- Parameters with units, ownership, NULL handling and valid ranges.
- Return value and out-parameters, success and error.
- Side effects on ring buffers, USB, GPIO, flash or globals.
- Threading, core and interrupt (ISR) constraints.
- Ordering and preconditions.
- `@see` to related APIs and to the Markdown pages.

Use the project's terms instead of phrases like "handles data". Examples are `t_master_us`
(the microcontroller time stamp, [`h06`](../hardware/h06_synchronization.md)), DRDY (the
ADS1299 data-ready line), XTRIG (the trigger input of the IMX296 camera) and Track B (the
triggered CSI cameras).

## 3. Generating HTML (optional)

```bash
(cd firmware/jtsmm && doxygen Doxyfile)          # writes firmware/jtsmm/doxygen/html/
(cd software/jtsmm/native && doxygen Doxyfile)   # writes software/jtsmm/native/doxygen/html/
```

Both `doxygen/` folders are git-ignored. The Doxyfiles warn about undocumented symbols, but no CI
job runs Doxygen, so treat the warnings as a local checklist when you add an API.

## See also

[`h05` microcontroller firmware](../hardware/h05_microcontroller_firmware.md),
[firmware README](../../firmware/jtsmm/README.md),
[`software/jtsmm` README](../../software/jtsmm/README.md).

<!-- docs-reviewed: 2026-12-17 -->
