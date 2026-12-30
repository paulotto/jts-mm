<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# h11 — Mechanical parts (3D-printed)

The design record of the printed parts: what they are, which version each study used, why they
look as they do, what they weigh, and how the print geometry checks against the configuration.
Files, versions and commands are in [`hardware/mechanical/`](../../hardware/mechanical/README.md)
(one FreeCAD file per part, every version as STL, the manifest
[`parts.yaml`](../../hardware/mechanical/parts.yaml), `make all`, and a 3D viewer started with
`make serve` at `/hardware/mechanical/viewer/`). `parts.yaml` is the source of truth for
everything on this page.

## At a glance

| Part | Role | Used in the dataset | Used in the systems study |
|------|------|---------------------|---------------------------|
| Head marker (head array, CRA) | strapped to the head, maxilla reference, tags `HP` and the head IMU | ArUco + IMU, print 2026-08-18 | Qualisys + ArUco (T1 wore the dataset head marker) |
| Mouth marker (jaw array, MTA) | tags `MP` and the jaw IMU, mounts on the teeth attachment | ArUco + IMU | Qualisys + ArUco |
| Teeth attachment | glued to the lower teeth, carries the mouth marker | version 5, 5 mm, print 2026-10-03 | the same |
| Calibration tool (pointer, CT) | landmark digitization, tip by pivot calibration | ArUco | Qualisys + ArUco |
| CT calibrater | pivot cup for the tip calibration | CAD state 2026-10-09 | version 1 |
| Trueness ladder and array | optical trueness test ([cv05](../calibration_validation/cv05_reference_validation_protocol.md)) | | version 1 |
| Teeth protector | small plate, purpose not documented | | |

The dataset study recorded the published dataset, the systems study compared JTS-MM with the
Qualisys and Delsys reference systems. T1 and T2 are its two comparison participants. The
original JTS parts ([`hardware/mechanical/legacy/`](../../hardware/mechanical/legacy/README.md),
also published with [JTS](https://github.com/paulotto/jaw_tracking_system)) are the first
version of each. The head marker, mouth marker and calibration tool were redrawn for 30 mm ArUco
tags and the BNO085 IMU ([h04 §3](h04_imu_subsystem.md)), and for the systems study combined
with sockets for Qualisys markers.

## 1. Which version was used

The `usage` block of [`parts.yaml`](../../hardware/mechanical/parts.yaml) names the variant per
study (`icorr2027` dataset, `jtsmm_validation` systems study) and, under `usage.overrides`, per
participant. It was filled on 2026-11-04 from the authors' statement (the dataset CT calibrater
confirmed on 2026-12-08). The one override is T1 (`s10`), who wore the dataset head marker with
the reflective markers stuck onto it. The setup figures and the parts supplement items of both
papers follow `usage` (§6). The generated table is in the
[README](../../hardware/mechanical/README.md#which-version-a-study-used).

Variant ids are short (`v1` to `v5_5mm`). Reader-facing titles spell them out ("Version 5"),
because the paper pipeline replaces short codes such as V5 or C1 by their meaning. A test checks
this.

## 2. Teeth attachment: design history

![Teeth attachment lineage](../../hardware/mechanical/figures/lineage_teeth_attachment.png)

- **JTS original, versions 1, 2 and 4.** An arch with the mouth-marker interface on the lower
  incisors, glued as in [op02 §5](../operations/op02_subject_preparation.md). Version 2 has
  perforated arch ends, version 4 a flat bar with holes instead of the arch.
- **Incisor analysis** (2026-09-22,
  [`analyses/incisor_attachment`](../../hardware/mechanical/analyses/incisor_attachment/README.md)).
  A lower incisor crown is a wedge (2.1 to 6.6 mm, 3° labial and 33° lingual face). Flat jaws
  that squeeze it push the part off unless the friction coefficient reaches tan 33° = 0.65. The
  fix is an incisal stop that takes the push-off force and a pad on the 33° lingual slope.
  Straight wings stand off the arch by 1.3, 2.9 and 9.4 mm at ±8, ±13 and ±19 mm, so anything
  past the canine must follow the arch.
- **Molar-clamp concepts** (2026-09-23,
  [`analyses/molar_clamp_concepts`](../../hardware/mechanical/analyses/molar_clamp_concepts/README.md),
  report [PDF](../../hardware/mechanical/analyses/molar_clamp_concepts/latex/molar_clamp_concepts.pdf)).
  On the scan the lower molars have 0.3 to 1.2 mm lingual undercut (buccal about 0.1 mm), the
  incisors none. A clamp without adhesive must therefore grip the molars from the lingual side.
  Five concepts were sized and drawn (snap shell, clothespin jaw on a flexure, Adams clasps,
  pre-spread arch, rigid clamp with a TPU liner). Concept 5, the rigid clamp, was the
  recommended first build. None was built. The study informed version 5.
- **Version 5** (2026-10). The mouth-marker interface on a post over an inner arc, with a molar
  arc on each side (FreeCAD features `InnerArc*`, `MolarAttachmentArc*`), parametrised by the
  inner-arc separation `ta_separation` (sheet `Params`, cell B40). It is held on the lower front
  teeth by its own clamping fit and glued, without screws (op02 §5).

### 2.1 V5 variants

Five version-5 variants were exported (4, 4.5, 5, 5.5 and 6.5 mm). They differ only in the inner
arc:

![V5 variants vs. the saved CAD](../../hardware/mechanical/figures/v5_variants.png)

| Variant | Max. distance to version 5, 5.5 mm | Surface moved | From the CAD |
|---|---|---|---|
| 4 mm | 1.1 mm | 46 % | no (earlier state, CAD pending) |
| 4.5 mm | 1.5 mm | 16 % | yes (`ta_separation` 4.5) |
| 5 mm | 0.8 mm | 15 % | yes (5.0) |
| 6.5 mm | 1.2 mm | 15 % | no (6.5 leaves `Sketch110` unsolvable) |
| print 2026-10-03 (5 mm, 30 parts, PETG, H2C) | 3.6 mm | 78 % | earlier version-5 state (from the 3MF) |

The saved CAD reproduces 4.5, 5 and 5.5 mm exactly (Hausdorff distance 0.000 mm). The molar-arc
offset reads a second copy of the parameter (`Params004`), which must stay at 6.5 mm.

## 3. Mass

The masses come from the print geometry (`tools/render.py`, `renders/index.json`,
[`tables/parts.csv`](../../hardware/mechanical/tables/parts.csv)). Solid means 100 % infill. The
printed estimate takes the walls (2 lines × 0.42 mm) as solid and the inside at the infill of
the slicer record (15 %), or about 10 % without a record (the authors, 2026-11-04). The parts
were not weighed, because the IMUs and cables are fixed to them.

| Part | Material | Solid | Printed (estimate) |
|---|---|---|---|
| Teeth attachment version 5 (print 2026-10-03, other version-5 variants 3.0 to 3.2 g) | PETG | 2.9 g | about the same (thin walls) |
| Mouth marker, ArUco + IMU (dataset) | PLA | 11.2 g | about 10.5 g |
| Mouth marker, Qualisys + ArUco (systems study) | PLA | 15.9 g | about 13.8 g |
| Head marker, ArUco + IMU (dataset) | PLA | 55 g | about 28 g |
| Head marker, Qualisys + ArUco (systems study) | PLA | 62 g | about 30 g |
| Calibration tool, ArUco (dataset) | PLA | 81 g | about 31 g |
| Calibration tool, Qualisys + ArUco (systems study) | PLA | 80 g | about 31 g |

The worn mouth piece (teeth attachment and mouth marker) is about 13 g in the dataset and about
17 g in the systems study, plus the jaw IMU, its cable and the glue. The infill hardly matters for
the thin marker plates (less than 0.3 g between 10 and 15 %). The authors' rough figure of about
10 g is of the same order.
For comparison, the original JTS mouth piece weighs 2.0 g (attachment) plus 8.4 to 14.9 g
(marker, printed to solid).

## 4. Print geometry against the configuration

![CAD check](../../hardware/mechanical/figures/crosscheck.png)

Tag seats, IMU seats and the calibration-tool rod were measured on the STLs
([`tables/crosscheck.csv`](../../hardware/mechanical/tables/crosscheck.csv)). The table compares
them with `markers.mounts_T_body_tag` in [`optical.yaml`](../../software/optical/etc/optical.yaml)
and with the pivot calibration (`ct_tip_calibration.json`).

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

- The configured tag poses agree with the print geometry to 0.01 mm and 0.1°.
- The pivot-calibrated tip lies on the printed rod axis within 0.6 mm and 22 mm beyond its end
  (the dart point), and 0.5 mm deeper than the CAD rod axis (tag thickness and calibration RMS
  1.9 mm).
- The IMU seat centres give a CAD lever-arm reference (jaw IMU 31.9 mm in plane from the
  mouth-plate origin, head IMU 5.0 mm). The accelerometer position inside the BNO085 module is
  not modelled. The estimated lever arm of the jaw IMU is 24 mm. This is reported, no analysis
  input was changed.

## 5. Settled and open items

### 5.1 Settled

- **`usage`** filled (§1).
- **Marker models** (2026-11-04). The Qualisys + ArUco markers and calibration tool have their
  FreeCAD files, `parts/<part>/qualisys_aruco.FCStd`, split from a combined source outside the
  repository. Their exports match the committed STLs within 0.03 mm. The head-marker STL was
  replaced by the CAD export.
- **Fixation of the teeth attachment** (2026-11-04). Clamping fit and glue, no screws (§2).
- **Seat on the scan.** Version 5 is placed on the teeth scan (`parts.teeth_attachment.seat_on_scan`,
  used by the fit animation and the viewer). Checked against the dataset on 2026-12-01: with the
  jaw array on its rail the lower incisor lies within about 0.6 mm of the cohort median in the
  jaw-array frame.

### 5.2 Open

- **CAD pending** (STL only): the CT calibrater version 1 (the CAD state 2026-10-09 has its
  model), version 5 with 4 mm and 6.5 mm, and the trueness ladder and array. For the trueness
  parts no CAD source was found.
- **No fit map.** Contact and gap per variant on the scan are not computed.
- **Teeth protector**: its purpose is not documented.
- The two `ta_separation` copies (`Params`, `Params004`) in `teeth_attachment.FCStd` are not
  unified.
- **Reflective-marker sockets.** The three sockets of the Qualisys + ArUco head and mouth markers
  lie close to a line. A new print should spread them
  ([README, Known issues](../../hardware/mechanical/README.md#known-issues)).

## 6. In the papers

Both paper sets carry the parts as supplement items built from the same manifest
(`software/biomech/biomech/viz/views/hardware.py`, loader `biomech/hwparts.py`). The dataset
uses `hw_parts`·`used` and `hw_table`·`parts`, the systems paper `val_hw_parts`·`used`,
`val_hw_table`·`parts` and `val_hw_table`·`crosscheck` (§4). Further forms (`lineage`,
`variants`, `concepts`, `incisor`) are in the gallery. The setup figures (`icorr_setup`,
`val_setup`, form `schematic`) show the used head marker, mouth marker and calibration tool and
name the versions in the caption. Part renders are 2000 × 1600 px, figures 300 dpi, image panels
up to 2100 px.

## 7. `parts.yaml` fields

The fields of the manifest [`parts.yaml`](../../hardware/mechanical/parts.yaml), by level (one
part, one variant of it, or the top of the file). Paths are relative to `hardware/mechanical/`.

| Level | Field | Meaning |
|---|---|---|
| part | `title`, `role` | reader-facing name and one-line purpose (tables, viewer) |
| part | `fcstd`, `fcstd_extra` | the part's FreeCAD file, and objects kept hidden in it besides the bodies (`Teeth_02`) |
| part | `material` | `{name, density_g_cm3}` for the masses |
| part | `legacy_render` | the original JTS render (setup figures while usage is `null`) |
| part | `candidate` | variant shown, marked "(candidate)", while usage is `null` |
| part | `inspired_by` | analyses behind the part |
| part | `seat_on_scan` | placement of the teeth attachment on `scan/teeth_02.stl` as `[x, y, z, yaw, pitch, roll]` (mm, degrees). Read by the fit animation ([`scripts/media/scene3d/`](../../scripts/media/scene3d/README.md)) and the viewer |
| variant | `title` | reader-facing, never a short code such as "V5" (the paper text would rewrite it), hence "Version 5" |
| variant | `status` | `used` (a study recorded with it, although a later design exists), `variant` (candidate version), `printed` (slicer record), `superseded` (replaced by a later design, used by no study) or `concept` |
| variant | `stl` | the geometry that was or would be printed (required) |
| variant | `fcstd_body`, `fcstd` | the FreeCAD body it is exported from, and its own project when the body is not in the part's file (the Qualisys + ArUco markers) |
| variant | `params` | `{<sheet label>.<alias>: value}` set before the export (version-5 variants: `Params.ta_separation`) |
| variant | `cad_pending` | `true`: STL only, model to be added |
| variant | `print` | slicer record (`print/*.3mf`), whose settings feed the printed-mass estimate |
| variant | `date`, `note` | export or print date, provenance remarks |
| top | `assemblies` | setup bodies of the figures (head piece, mouth piece, calibration tool), their parts and legacy render |
| top | `analyses` | design analyses with their figures (gallery, supplement forms `concepts` and `incisor`) |
| top | `render.views` | per-part render camera (`elevation`, `azimuth`, `roll`, `up`) |
| top | `usage` | variant per study and part, `overrides.<study>.<pid>.<part>` per participant |

## 8. Tool scripts and their options

The scripts behind `make` in [`hardware/mechanical/tools/`](../../hardware/mechanical/tools/),
run from `hardware/mechanical/`. The tool scripts run with `.venv/bin/python`, the FreeCAD ones
with `freecad.cmd`.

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

[`hardware/mechanical/` README](../../hardware/mechanical/README.md),
[`h04` IMU subsystem](h04_imu_subsystem.md),
[`op02` subject preparation](../operations/op02_subject_preparation.md),
[`cv05` reference validation](../calibration_validation/cv05_reference_validation_protocol.md).

<!-- docs-reviewed: 2026-12-17 -->
