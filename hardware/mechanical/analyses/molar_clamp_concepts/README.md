<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# Molar clamp concepts for the JTS-MM teeth attachment

Can the teeth attachment hold without glue? This study of 23 September 2026 designed five clamps that
grip the lower molars from both sides. None of them was built, but the study shaped version 5 of the
teeth attachment. The full report is
[`latex/molar_clamp_concepts.pdf`](latex/molar_clamp_concepts.pdf).

**The idea.** A clamp holds without glue only where a tooth has an undercut, a place where it is
narrower below than above. On the scan the lower molars have 0.3 to 1.2 mm of undercut on the tongue
side and about 0.1 mm on the cheek side. The incisors have none. A clamp must therefore grip the
molars from the tongue side.

| Concept | Principle |
|---|---|
| 1 | snap shell |
| 2 | clothespin jaw on a flexure |
| 3 | Adams clasps |
| 4 | pre-spread arch |
| 5 | rigid clamp with a soft TPU liner, recommended as the first to build |

## Contents

| Path | What it is |
|---|---|
| `latex/` | the report, its figures (`figures/`) and generated tables (`generated/`) |
| `scripts/` | steps `s00` to `s10`, from the teeth scan to figures, tables and STL files |
| `scripts/params.py` | every dimension of every concept |
| `cad/` | reference geometry to rebuild the parts in FreeCAD |
| `stl/` | concept geometry (45 MB, not in the repository), for viewing and not for printing |

## How to use

You need the tool environment of the parent folder (`make venv`) and a LaTeX installation with
`cleveref`, `siunitx`, `tcolorbox` and `tabularx`. Run in `hardware/mechanical/`:

```bash
make concepts      # all figures, tables, STL files and the report, about 3 min
```

- **Change a dimension.** Edit `scripts/params.py` and run `make concepts` again.
- **Edit a 2D figure.** Open the SVG in Inkscape and save a PDF with the same name in
  `latex/figures/pdf/`. The next run overwrites it.
- **Build only the report.** Run `latexmk -pdf` in `latex/`.
- **Export the teeth scan again** from the FreeCAD file:

```bash
freecad.cmd analyses/molar_clamp_concepts/scripts/s00_export_teeth_freecad.py --pass \
    parts/teeth_attachment/teeth_attachment.FCStd
```

**Rebuild a concept in FreeCAD.**

1. Open `parts/teeth_attachment/teeth_attachment.FCStd`, which contains the teeth.
2. Run the macro `cad/import_reference_geometry.FCMacro` (Macro, Macros…). It adds the paths
   (`REF_curves`), one sketch per tooth section (`REF_sections`) and the start points
   (`REF_path_starts`).
3. Make long parts (bars, jaws) as a Part Sweep of a profile along a path, with Frenet off.
4. Make short parts (loop, pads) as a Pad of a sketch on `SEC_M1_mid_R`.

Section 6 of the report has the details.

## See also

Up: [`hardware/mechanical/`](../../README.md). Next: [incisor analysis](../incisor_attachment/README.md),
[design of the parts](../../../../docs/hardware/h11_mechanical_parts.md).

<!-- docs-reviewed: 2026-12-30 -->
