<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# Molar clamp concepts for the JTS-MM teeth attachment

Concept study (2026-09-23) for a teeth attachment that clamps the lower molars from the lingual
and buccal side instead of being fixed to the incisors. None of the five concepts was built as
drawn. The study (undercut survey, molar arc, stop-and-pad reasoning) informed Version 5 of the
teeth attachment (`inspired_by: molar_clamp_concepts` in [`../../parts.yaml`](../../parts.yaml)).

## Contents

| Path | What it is |
|---|---|
| `latex/molar_clamp_concepts.pdf` | The report: rationale, five concepts, spring sizing, build instructions, sources. |
| `latex/` | Sections in `content/`, generated tables in `generated/`, figures in `figures/{svg,pdf,png}`. 2D figures are SVG (editable), PDF (used by LaTeX) and PNG (200 dpi preview). 3D renders are PNG at 1600 × 1230 px, stored as 256-colour palette images. |
| `scripts/` | `s00` to `s10` and `run_all.sh`. They regenerate every figure, table and STL from the teeth scan [`../../scan/teeth_02.stl`](../../scan/teeth_02.stl) in about 3 min (3D renders with VTK off-screen). |
| `scripts/params.py` | Every dimension of every concept in one place. Change a value and re-run, and the STLs, renders, drawings, parameter tables and CAD reference geometry follow. |
| `cad/` | Reference geometry for rebuilding the parts in FreeCAD, written by `s10`. Sweep paths (`*.csv`, `*.dxf`), tooth section outlines at 13 stations (`section_*.csv`), `stations.csv`, `all_reference_geometry.dxf` and the macro `import_reference_geometry.FCMacro`. |
| `stl/` | Concept geometry in the frame of `Teeth_02` (voxel-based, not print files). Written by `s04`, git-ignored (45 MB). Decimated copies for the 3D viewer are in [`../../viewer/models/`](../../viewer/models/) (`make viewer`). |
| `build/` | Caches of the scripts (git-ignored). |

The scripts are `s00` export of the teeth from a FreeCAD file (optional), `s01` arch frame,
`s02` voxel model and distance field, `s03` undercut survey, `s04` concept geometry (voxel masks
to STL), `s05` 3D renders, `s06` mechanics figures, `s07` section figures, `s08` spring sizing,
`s09` dimensioned drawings and parameter tables, `s10` CAD reference geometry and macro.

## How to use

From `hardware/mechanical/`:

```bash
make concepts                                                        # scripts, renders shrunk, report
PATH=$PWD/.venv/bin:$PATH bash analyses/molar_clamp_concepts/scripts/run_all.sh   # scripts and report
SKIP_LATEX=1 PATH=$PWD/.venv/bin:$PATH bash analyses/molar_clamp_concepts/scripts/run_all.sh  # scripts only
(cd analyses/molar_clamp_concepts/latex && latexmk -pdf)             # report only
freecad.cmd analyses/molar_clamp_concepts/scripts/s00_export_teeth_freecad.py --pass \
    parts/teeth_attachment/teeth_attachment.FCStd                    # re-export scan/teeth_02.stl
```

The report needs `cleveref`, `siunitx`, `tcolorbox` and `tabularx`. Without a path, `s00` reads
the combined CAD file in `source/`, which is not in the repository.

**Rebuild in FreeCAD.** Open the teeth model (`parts/teeth_attachment/teeth_attachment.FCStd`
contains `Teeth_02`) and run `cad/import_reference_geometry.FCMacro` (Macro, Macros…). It
creates `REF_curves` (B-spline paths), `REF_sections` (one sketch per station, sketch x = n
toward the tongue, y = h occlusal height) and `REF_path_starts`. Long parts (bars, jaws) are a
Part Sweep of a profile along a path with Frenet off. Short parts (loop, pads) are a Pad of a
sketch drawn on `SEC_M1_mid_R`. Section 6 of the report has the details.

**Edit figures.** 2D figures keep their text as text, so labels can be edited in Inkscape. After
a hand edit of an SVG, save a PDF copy under the same name in `latex/figures/pdf/`. Re-running
the scripts overwrites hand edits. Dimensioned drawings (`drw_*`) come from `params.py`, so
change dimensions there. The content of the 3D renders is in `s04_concepts.py` (design masks),
the camera in `s05_render3d.py`.

## See also

Up: [`hardware/mechanical/`](../../README.md). Next: [incisor analysis](../incisor_attachment/README.md),
[mechanical parts design note](../../../../docs/hardware/h11_mechanical_parts.md).

<!-- docs-reviewed: 2026-12-17 -->
