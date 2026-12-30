<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# h11 — Mechanical parts (3D-printed)

The printed parts hold the tags and IMUs on the head and the jaw. This page explains why they look
as they do, what they weigh, and how well their geometry matches the configuration. To print them,
go to [`hardware/mechanical/`](../../hardware/mechanical/README.md#which-version-to-print), which has
the files and settings.

## At a glance

| Part | Purpose |
|------|------|
| Teeth attachment | glued to the lower teeth, carries the jaw array |
| Jaw array (mouth marker, MTA) | two tags and the jaw IMU |
| Head array (head marker, CRA) | strapped to the head, two tags and the head IMU, stands for the upper jaw |
| Pointer (calibration tool, CT) | touches the anatomical landmarks, so the cameras can locate them |
| Pivot cup (CT calibrater) | holds the pointer tip while its position is calibrated |
| Trueness ladder and array | test of the optical accuracy ([`cv05`](../calibration_validation/cv05_reference_validation_protocol.md)) |
| Teeth protector | small plate, purpose not documented |

The manifest [`parts.yaml`](../../hardware/mechanical/parts.yaml) is the source of all facts on this
page.

## 1. Which version was used

Two studies used the parts. The dataset study used versions with tags and IMU. The systems study
compared JTS-MM with a Qualisys system, so its arrays and pointer also have sockets for reflective
markers. One of its two participants (T1) wore the head array of the dataset study with reflective
markers stuck on. The exact files are in the
[README](../../hardware/mechanical/README.md#which-version-a-study-used).

## 2. Teeth attachment: design history

The teeth attachment must carry the jaw array without moving on the teeth. The shape of the lower
front teeth decides what works.

![Teeth attachment lineage](../../hardware/mechanical/figures/lineage_teeth_attachment.png)

*Versions of the teeth attachment.*

**Why flat jaws slip off a front tooth.** A lower incisor is a wedge. Its outer face is tilted by 3°
and its inner face by 33°. Two flat jaws that squeeze a wedge push themselves off it. Friction holds the part only if the friction coefficient $\mu$ is large enough.

```math
\mu \ge \tan 33^\circ = 0.65
```

The solution does not rely on friction. A stop on the biting edge takes the push-off force, and a pad
lies on the 33° slope.

**Why the part follows the arch.** A straight wing that reaches 8, 13 or 19 mm to each side
stands off the front teeth by 1.3, 2.9 or 9.4 mm. Anything past the canine must therefore be curved. Both results
come from the [incisor analysis](../../hardware/mechanical/analyses/incisor_attachment/README.md).

**Why it is glued.** A clamp without glue needs an undercut, a place where the tooth is narrower
below than above. On the scan the lower molars have 0.3 to 1.2 mm of undercut on the tongue side and
the incisors none. Five clamps that grip the molars were designed, but none was built
([concept study](../../hardware/mechanical/analyses/molar_clamp_concepts/README.md)).

| Version | Design |
|---------|--------|
| JTS original, 1, 2 and 4 | arch or bar on the lower incisors, glued |
| 5 (October 2026, used in both studies) | inner arc at the front teeth plus an arc along the molars on each side. Held by its clamping fit and glue, no screws |

How to glue it is in [`op02`](../operations/op02_subject_preparation.md) §5.

### 2.1 V5 variants

Version 5 exists with five values of the inner-arc separation (parameter `ta_separation`), so
the fit can be adapted. *(Shortened in the public version: recording dates are not published.)*

![V5 variants vs. the saved CAD](../../hardware/mechanical/figures/v5_variants.png)

*Distance of each variant to version 5 with 5.5 mm.*

| Variant | Max. distance to version 5, 5.5 mm | Surface moved | From the CAD |
|---|---|---|---|
| 4 mm | 1.1 mm | 46 % | no (earlier state, CAD pending) |
| 4.5 mm | 1.5 mm | 16 % | yes (`ta_separation` 4.5) |
| 5 mm | 0.8 mm | 15 % | yes (5.0) |
| 6.5 mm | 1.2 mm | 15 % | no (6.5 leaves `Sketch110` unsolvable) |
| print 2026-10-03 (5 mm, 30 parts, PETG, H2C) | 3.6 mm | 78 % | earlier version-5 state (from the 3MF) |

The saved CAD reproduces 4.5, 5 and 5.5 mm exactly. To change the distance, edit `ta_separation` in
the sheet `Params` (cell B40). Its copy in `Params004` must stay at 6.5 mm.

## 3. Mass

The worn mouth piece (teeth attachment and jaw array) weighs about 13 g in the dataset study and
about 17 g in the systems study. The jaw IMU, its cable and the glue come on top. The original JTS
mouth piece weighs 2.0 g (attachment) plus 8.4 to 14.9 g (marker).

| Part | Material | Solid | Printed (estimate) |
|---|---|---|---|
| Teeth attachment version 5 (print 2026-10-03) | PETG | 2.9 g | about the same (thin walls) |
| Jaw array, ArUco + IMU (dataset) | PLA | 11.2 g | about 10.5 g |
| Jaw array, Qualisys + ArUco (systems study) | PLA | 15.9 g | about 13.8 g |
| Head array, ArUco + IMU (dataset) | PLA | 55 g | about 28 g |
| Head array, Qualisys + ArUco (systems study) | PLA | 62 g | about 30 g |
| Pointer, ArUco (dataset) | PLA | 81 g | about 31 g |
| Pointer, Qualisys + ArUco (systems study) | PLA | 80 g | about 31 g |

The parts were not weighed, because the IMUs and cables are fixed to them. The masses are computed
from the print geometry. "Solid" assumes 100 % infill. "Printed" assumes solid walls (2 × 0.42 mm)
and the infill of the print record (15 %), or about 10 % where there is no record.

## 4. Print geometry against the configuration

**Question.** Does the software know the true distance between the two tags of each part? The pose
estimation treats both tags as one rigid body, so an error in this distance would become a pose
error.

**Answer.** Yes. The configured tag poses agree with the print geometry to 0.01 mm and 0.1°. The
seats were measured on the STL files and compared with
[`optical.yaml`](../../software/optical/etc/optical.yaml) and the tip calibration of the pointer.

![CAD check](../../hardware/mechanical/figures/crosscheck.png)

*Measured seats of the tags and IMUs on the printed parts.*

| Body | Quantity | Configuration | CAD |
|---|---|---|---|
| Head marker (HP) | tag spacing | 81.0 mm | 81.0 mm |
| Mouth marker (MP) | tag spacing | 40.0 mm | 40.0 mm |
| Calibration tool (CT) | tag spacing | 84.23 mm | 84.23 mm |
| CT | in-plane tag rotation | 66.8° | 66.8° |
| CT | tip beyond the printed rod end | | 22.0 mm (metal dart point) |
| CT | tip off the rod axis (in plane) | | 0.6 mm |
| CT | rod axis below the tag plane | 5.50 mm (pivot tip z) | 5.01 mm |
| Trueness array | tag spacing | 59.90 mm (measured) | 60.0 mm |
| HP / MP | IMU seat centre from the tag midpoint | | 5.0 / 31.9 mm (in plane) |

- **Pointer tip.** The calibrated tip lies 22 mm beyond the printed rod, which is the metal dart
  point. It is within 0.6 mm of the rod axis and 0.5 mm deeper than in the CAD. Tag thickness and
  the residual of the tip calibration (1.9 mm RMS) explain this.
- **IMU position.** The seat centres are a reference for the lever arm of the IMU. The position of
  the sensor inside the BNO085 is not modelled. The analysis estimates 24 mm for the jaw IMU, and no
  input was changed.

## 5. Settled and open items

### 5.1 Settled

- **Versions per study** are recorded in `parts.yaml` (§1).
- **CAD models** of the Qualisys + ArUco parts are in the repository
  (`parts/<part>/qualisys_aruco.FCStd`) and match the STL files within 0.03 mm.
- **Fixation** of the teeth attachment is a clamping fit and glue, no screws (§2).
- **Seat on the teeth scan.** In the model, the lower incisor lies within about 0.6 mm of the median
  of the dataset.

### 5.2 Open

- **CAD models are missing** for the pivot cup version 1, version 5 with 4 mm and 6.5 mm, and the
  trueness ladder and array. Their STL files are complete.
- **Fit of the variants.** Contact and gap on the teeth scan are not computed.
- **Reflective-marker sockets** lie close to a line and should be spread in a new print
  ([known issues](../../hardware/mechanical/README.md#known-issues)).

## 6. In the papers

The supplements and setup figures of both papers are built from `parts.yaml`.

| Paper | Items |
|-------|-------|
| Dataset | `hw_parts`, `hw_table`, setup figure `icorr_setup` |
| Systems paper | `val_hw_parts`, `val_hw_table` (parts and the check of §4), setup figure `val_setup` |

The code is `software/biomech/biomech/viz/views/hardware.py` with the loader `biomech/hwparts.py`.

## 7. `parts.yaml` fields

Paths are relative to `hardware/mechanical/`.

| Level | Field | Meaning |
|---|---|---|
| part | `title`, `role` | reader-facing name and one-line purpose (tables, viewer) |
| part | `fcstd`, `fcstd_extra` | the part's FreeCAD file, and objects kept hidden in it besides the bodies (`Teeth_02`) |
| part | `material` | `{name, density_g_cm3}` for the masses |
| part | `legacy_render` | the original JTS render (setup figures while usage is `null`) |
| part | `candidate` | variant shown, marked "(candidate)", while usage is `null` |
| part | `inspired_by` | analyses behind the part |
| part | `seat_on_scan` | placement on `scan/teeth_02.stl` as `[x, y, z, yaw, pitch, roll]` (mm, degrees), for the viewer and the fit animation |
| variant | `title` | reader-facing, "Version 5" and never "V5" (the paper text would rewrite a short code) |
| variant | `status` | `used` (recorded with, later design exists), `printed` (slicer record), `variant` (candidate), `superseded` (replaced, used by no study) or `concept` |
| variant | `stl` | the geometry that was or would be printed (required) |
| variant | `fcstd_body`, `fcstd` | FreeCAD body of the export, and its project if it is not the part's file |
| variant | `params` | `{<sheet label>.<alias>: value}` set before the export (version-5 variants: `Params.ta_separation`) |
| variant | `cad_pending` | `true`: STL only, model to be added |
| variant | `print` | slicer record (`print/*.3mf`), whose settings feed the printed-mass estimate |
| variant | `date`, `note` | export or print date, provenance remarks |
| top | `assemblies` | setup bodies of the figures (head piece, mouth piece, calibration tool), their parts and legacy render |
| top | `analyses` | design analyses with their figures (gallery, supplement forms `concepts` and `incisor`) |
| top | `render.views` | per-part render camera (`elevation`, `azimuth`, `roll`, `up`) |
| top | `usage` | variant per study and part, `overrides.<study>.<pid>.<part>` per participant |

## 8. Tool scripts and their options

The scripts behind `make` in [`hardware/mechanical/tools/`](../../hardware/mechanical/tools/). Run
them from `hardware/mechanical/` with `.venv/bin/python`, the FreeCAD ones with `freecad.cmd`.

| Command | Options |
|---|---|
| `tools/render.py [--force] [part …]` | `--force` re-renders everything, parts limit the run |
| `tools/check.py [--update] [--no-renders]` | `--update` replaces committed STLs by the CAD exports, `--no-renders` skips the render check |
| `tools/print_records.py` | settings of every print record to `print/*.json`. Extracts the printed geometry when a variant's STL is missing |
| `tools/analyses.py` | needs `renders/index.json` |
| `tools/viewer_export.py` | concept meshes only if `analyses/molar_clamp_concepts/stl/` exists (`make concepts`) |
| `tools/docs.py` | rewrites the generated tables of the [folder README](../../hardware/mechanical/README.md) |
| `tools/downscale.py <dir> [MAX] [--quantize GLOB]` | shrinks PNGs in place (default MAX 2000 px). `--quantize 'render_*'` gives a 256-colour palette |
| `freecad.cmd tools/export_variants.py [--pass part …]` | exports CAD-backed variants to `build/regen/` |
| `freecad.cmd tools/split_fcstd.py --pass [--force]` | splits `source/` into the part files (FreeCAD scripts take their own arguments after `--pass`) |

## See also

- [`hardware/mechanical/`](../../hardware/mechanical/README.md): files, versions and commands
- [`h00` build guide](h00_build_guide.md) §7: print and finish the parts
- [`op02` participant preparation](../operations/op02_subject_preparation.md)
- [`opt01` marker setup](../optical/01_marker_setup.md)

<!-- docs-reviewed: 2026-12-30 -->
