<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# Mechanical parts (3D-printed hardware)

The 3D-printed parts of JTS-MM in every version, with their FreeCAD models and print records. To
build the system, you only need the first section. Why the parts look as they do is in
[`h11`](../../docs/hardware/h11_mechanical_parts.md).

<picture>
<source media="(prefers-color-scheme: dark)" srcset="../../docs/media/parts_dark.png">
<img src="../../docs/media/parts.png" alt="The printed parts of the dataset study and of the systems study, with size and printed mass">
</picture>

*The printed parts of both studies, with size and printed mass.*

## Which version to print

Print the parts in the column "Dataset study". The versions of the systems study add sockets for the
reflective markers of a Qualisys system. You need them only for a comparison with such a system.

| Part | Dataset study | Systems study (with Qualisys) |
|---|---|---|
| Teeth attachment | [`v5_print_2026-10-03.stl`](parts/teeth_attachment/v5_print_2026-10-03.stl) | the same |
| Jaw array (mouth marker) | [`aruco.stl`](parts/mouth_marker/aruco.stl) | [`qualisys_aruco.stl`](parts/mouth_marker/qualisys_aruco.stl) |
| Head array (head marker) | [`aruco_2026-08-18.stl`](parts/head_marker/aruco_2026-08-18.stl) | [`qualisys_aruco.stl`](parts/head_marker/qualisys_aruco.stl) |
| Pointer (calibration tool) | [`aruco.stl`](parts/calibration_tool/aruco.stl) | [`qualisys_aruco.stl`](parts/calibration_tool/qualisys_aruco.stl) |
| Pivot cup (CT calibrater) | [`cad_2026-10-09.stl`](parts/ct_calibrater/cad_2026-10-09.stl) | [`v1.stl`](parts/ct_calibrater/v1.stl) |
| Trueness ladder and array | not needed | [`ladder`](parts/trueness_ladder/v1.stl), [`array`](parts/trueness_array/v1.stl) |

Print one teeth attachment for each participant, because it is glued to the teeth.

**Settings of the recorded prints** (Bambu Studio, records in [`print/`](print/)):

| Setting | Teeth attachment | Head array |
|---|---|---|
| Material | PETG | PLA, white and black |
| Nozzle, layer height | 0.4 mm, 0.16 mm | 0.4 mm, 0.2 mm |
| Walls, infill | 2, 15 % honeycomb | 2, 15 % grid |
| Supports | on | off |

There is no print record for the other parts. They were printed in PLA. Use filaments that are
biocompatible for skin contact, and for the teeth attachment one that is approved for contact with
the mouth.

**Tags.** The tags are printed as part of the arrays and the pointer. The STL files do not contain
the black cells.

1. Get the image of each tag you need ([`opt01`](../../docs/optical/01_marker_setup.md)).

   | Part | Tag IDs | Position, seen from the front with both tags upright |
   |---|---|---|
   | Head array | 1 and 8 | 1 on the left, 8 on the right |
   | Jaw array | 17 and 13 | 17 on the left, 13 on the right |
   | Pointer | 20 and 22 | turned against each other, the tip calibration `jtsmm ct-calibrate` finds the right mounting |

2. Load the STL in the slicer in white. For an example, open
   [`print/head_marker_2026-08-18.3mf`](print/head_marker_2026-08-18.3mf).
3. Paint the black cells onto the tag faces with a second, black filament.
4. After the print, measure each tag. It must be 30 mm wide.

A tag that is turned or swapped gives a wrong pose. If it happened, correct the entry in
[`optical.yaml`](../../software/optical/etc/optical.yaml) instead of the print
([`opt01`](../../docs/optical/01_marker_setup.md) §5). Paper tags also work.

How to finish the parts (pointer tip, head strap, holes for the IMUs) is in
[`h00`](../../docs/hardware/h00_build_guide.md) §7.

## Look at the parts in 3D

```bash
cd hardware/mechanical
make serve         # then open http://127.0.0.1:8072/hardware/mechanical/viewer/
```

## Which version a study used

The block `usage` at the end of [`parts.yaml`](parts.yaml) names the version of each part per study.
`icorr2027` is the dataset study and `jtsmm_validation` the systems study. In the exception below,
`s10` is participant T1 of the systems study, who wore the dataset head array with reflective markers
stuck on.

<!-- usage:begin -->
| Study | Teeth attachment | Mouth marker | Head marker | Calibration tool | CT calibrater | Trueness ladder | Trueness array |
|---|---|---|---|---|---|---|---|
| icorr2027 | `v5_print_2026-10-03` | `aruco` | `aruco_2026-08-18` | `aruco` | `cad_2026-10-09` | – | – |
| jtsmm_validation | `v5_print_2026-10-03` | `qualisys_aruco` | `qualisys_aruco` | `qualisys_aruco` | `v1` | `v1` | `v1` |

Per-participant overrides: jtsmm_validation s10: head_marker=aruco_2026-08-18
<!-- usage:end -->

## Known issues

The three reflective-marker sockets of the Qualisys + ArUco arrays lie close to a line. Markers on
one line do not show a rotation about this line. The rotation about the long axis of the array is
therefore poorly defined. Spread the sockets in a new print. ArUco tags and IMUs are not affected.

| Array | Smallest height of the marker triangle |
|---|---|
| Head array with sockets (T2) | 6.4 mm |
| Reflective markers stuck onto the dataset head array (T1) | 37.5 mm |
| Jaw array (T1 and T2) | about 22 mm, long axis 67 mm |

Further planned changes are in [`IMPROVEMENTS.md`](../../IMPROVEMENTS.md#printed-parts).

## Contents

| Path | Contents |
|---|---|
| [`parts.yaml`](parts.yaml) | manifest of all parts, versions and studies ([fields](../../docs/hardware/h11_mechanical_parts.md#7-partsyaml-fields)) |
| `parts/<part>/` | one FreeCAD project per part and one STL per version |
| [`print/`](print/) | slicer projects (3MF) and their settings (JSON) |
| [`legacy/`](legacy/README.md) | parts of the first-generation JTS |
| [`scan/teeth_02.stl`](scan/teeth_02.stl) | scan of a lower dental arch, used for the design |
| [`analyses/incisor_attachment/`](analyses/incisor_attachment/README.md) | why flat jaws slip off a front tooth |
| [`analyses/molar_clamp_concepts/`](analyses/molar_clamp_concepts/README.md) | five clamp concepts for the molars |
| [`renders/`](renders/), [`figures/`](figures/), [`tables/`](tables/) | generated images, figures and tables |
| [`viewer/`](viewer/) | 3D viewer for the browser |
| [`tools/`](tools/) | scripts behind `make` |

## Change a part

These steps need FreeCAD 1.1 (`freecad.cmd`). Work in `hardware/mechanical/`.

1. Run `make venv` once. It creates the tool environment `.venv`.
2. Open `parts/<part>/<part>.FCStd` and change the part. The dimensions are in the `Params*` sheets.
3. For a new version, make a new body and add a variant with `stl:` and `fcstd_body:` to
   `parts.yaml`. The printed version then stays reproducible.
4. Run `make parts UPDATE=1`. It exports the STL files.
5. Run `make renders analyses viewer docs check`. The check must report no error.

- **STL without a model.** Give the variant `stl:` and `cad_pending: true`. When you add the model
  later, `make parts` accepts it only if it matches the STL within 0.01 mm.
- **Print record.** Save the slicer project as `print/<part>_<variant>_<date>.3mf` and set `print:`
  of the variant.

| Command | What it does |
|---|---|
| `make all` | all steps below, a second run changes no file |
| `make parts` | exports every CAD version and compares it with its STL. `UPDATE=1` replaces the STL |
| `make renders` | renders new or changed versions |
| `make analyses` | figures and tables of [`h11`](../../docs/hardware/h11_mechanical_parts.md) |
| `make viewer` | data of the 3D viewer |
| `make docs` | the generated tables of this page |
| `make check` | checks manifest, files, renders and exports |
| `make concepts` | repeats the molar-clamp study, about 3 min |
| `make split` | makes the part files again from the original CAD file, which is not in the repository |
| `make clean` | removes `build/` |

Without FreeCAD, run `make renders analyses viewer docs check`. The options of the scripts are in
[`h11` §8](../../docs/hardware/h11_mechanical_parts.md#8-tool-scripts-and-their-options). The paper
exports read the same manifest, and
`pytest -q software/biomech/tests/test_hwparts.py` checks it.

## Parts and versions

This table is generated from `parts.yaml`. The millimetres in the version-5 titles are the inner-arc
separation ([`h11` §2](../../docs/hardware/h11_mechanical_parts.md#2-teeth-attachment-design-history)).

| Status | Meaning |
|---|---|
| `printed` | has a print record |
| `used` | a study recorded with it, a later design exists |
| `variant` | another version, not superseded |
| `superseded` | replaced by a later design, used by no study |

`pending` in the CAD column means that only the STL exists.

<!-- parts:begin -->
| Part | Variant | Status | CAD | Size (mm) | Volume (cm³) | Date | Render |
|---|---|---|---|---|---|---|---|
| Teeth attachment | [JTS original](legacy/models/JTS_Teeth_Attachment.stl) (`jts`) | superseded | STL only | 60 × 24 × 49 | 1.54 |  | [iso](renders/teeth_attachment__jts__iso.png) |
| Teeth attachment | [Version 1](parts/teeth_attachment/v1.stl) (`v1`) | superseded | `teeth_attachment.FCStd` Body001 | 60 × 29 × 48 | 1.84 |  | [iso](renders/teeth_attachment__v1__iso.png) |
| Teeth attachment | [Version 2](parts/teeth_attachment/v2.stl) (`v2`) | superseded | `teeth_attachment.FCStd` Body007 | 47 × 24 × 39 | 1.96 |  | [iso](renders/teeth_attachment__v2__iso.png) |
| Teeth attachment | [Version 4](parts/teeth_attachment/v4.stl) (`v4`) | superseded | `teeth_attachment.FCStd` Body008 | 51 × 22 × 23 | 1.48 |  | [iso](renders/teeth_attachment__v4__iso.png) |
| Teeth attachment | [Version 5 draft](parts/teeth_attachment/v5_draft.stl) (`v5_draft`) | superseded | `teeth_attachment.FCStd` Body010 | 73 × 21 × 58 | 2.43 |  | [iso](renders/teeth_attachment__v5_draft__iso.png) |
| Teeth attachment | [Version 5, 5 mm (print 2026-10-03)](parts/teeth_attachment/v5_print_2026-10-03.stl) (`v5_print_2026-10-03`) | printed | STL only | 64 × 21 × 55 | 2.28 | 2026-10-03 | [iso](renders/teeth_attachment__v5_print_2026-10-03__iso.png) |
| Teeth attachment | [Version 5, 4 mm](parts/teeth_attachment/v5_4mm.stl) (`v5_4mm`) | variant | pending | 70 × 21 × 59 | 2.48 | 2026-10-08 | [iso](renders/teeth_attachment__v5_4mm__iso.png) |
| Teeth attachment | [Version 5, 4.5 mm](parts/teeth_attachment/v5_4_5mm.stl) (`v5_4_5mm`) | variant | `teeth_attachment.FCStd` Body011 | 70 × 21 × 58 | 2.51 | 2026-10-09 | [iso](renders/teeth_attachment__v5_4_5mm__iso.png) |
| Teeth attachment | [Version 5, 5 mm](parts/teeth_attachment/v5_5mm.stl) (`v5_5mm`) | variant | `teeth_attachment.FCStd` Body011 | 70 × 21 × 58 | 2.45 | 2026-10-08 | [iso](renders/teeth_attachment__v5_5mm__iso.png) |
| Teeth attachment | [Version 5, 5.5 mm](parts/teeth_attachment/v5_5_5mm.stl) (`v5_5_5mm`) | variant | `teeth_attachment.FCStd` Body011 | 70 × 21 × 58 | 2.39 | 2026-10-09 | [iso](renders/teeth_attachment__v5_5_5mm__iso.png) |
| Teeth attachment | [Version 5, 6.5 mm](parts/teeth_attachment/v5_6_5mm.stl) (`v5_6_5mm`) | variant | pending | 70 × 21 × 58 | 2.45 | 2026-10-09 | [iso](renders/teeth_attachment__v5_6_5mm__iso.png) |
| Mouth marker | [JTS original](legacy/models/JTS_Mouth_Marker.stl) (`jts`) | superseded | STL only | 87 × 52 × 9 | 12.04 |  | [iso](renders/mouth_marker__jts__iso.png) |
| Mouth marker | [Version 1](parts/mouth_marker/v1.stl) (`v1`) | superseded | `mouth_marker.FCStd` Body | 145 × 104 × 9 | 47.50 |  | [iso](renders/mouth_marker__v1__iso.png) |
| Mouth marker | [ArUco + IMU (CAD state 2026-10-09)](parts/mouth_marker/aruco.stl) (`aruco`) | variant | `mouth_marker.FCStd` Body005 | 80 × 65 × 12 | 9.05 |  | [iso](renders/mouth_marker__aruco__iso.png) |
| Mouth marker | [Qualisys + ArUco](parts/mouth_marker/qualisys_aruco.stl) (`qualisys_aruco`) | variant | `qualisys_aruco.FCStd` Body005 | 105 × 65 × 12 | 12.85 | 2026-10-13 | [iso](renders/mouth_marker__qualisys_aruco__iso.png) |
| Head marker | [JTS original](legacy/models/JTS_Head_Marker.stl) (`jts`) | superseded | STL only | 179 × 93 × 25 | 23.66 |  | [iso](renders/head_marker__jts__iso.png) |
| Head marker | [ArUco + IMU (print 2026-08-18)](parts/head_marker/aruco_2026-08-18.stl) (`aruco_2026-08-18`) | printed | `head_marker.FCStd` Body002 | 179 × 104 × 31 | 44.45 | 2026-08-18 | [iso](renders/head_marker__aruco_2026-08-18__iso.png) |
| Head marker | [Qualisys + ArUco](parts/head_marker/qualisys_aruco.stl) (`qualisys_aruco`) | variant | `qualisys_aruco.FCStd` Body002 | 179 × 134 × 31 | 50.15 | 2026-10-13 | [iso](renders/head_marker__qualisys_aruco__iso.png) |
| Calibration tool | [JTS original](legacy/models/JTS_Calibration_Tool.stl) (`jts`) | superseded | STL only | 79 × 232 × 10 | 32.75 |  | [iso](renders/calibration_tool__jts__iso.png) |
| Calibration tool | [ArUco (CAD state 2026-10-09)](parts/calibration_tool/aruco.stl) (`aruco`) | used | `calibration_tool.FCStd` Body003 | 137 × 232 × 10 | 65.36 |  | [iso](renders/calibration_tool__aruco__iso.png) |
| Calibration tool | [Qualisys + ArUco](parts/calibration_tool/qualisys_aruco.stl) (`qualisys_aruco`) | variant | `qualisys_aruco.FCStd` Body003 | 137 × 232 × 10 | 64.77 | 2026-10-13 | [iso](renders/calibration_tool__qualisys_aruco__iso.png) |
| CT calibrater | [CAD state 2026-10-09](parts/ct_calibrater/cad_2026-10-09.stl) (`cad_2026-10-09`) | used | `ct_calibrater.FCStd` Body006 | 20 × 10 × 20 | 3.98 |  | [iso](renders/ct_calibrater__cad_2026-10-09__iso.png) |
| CT calibrater | [Version 1](parts/ct_calibrater/v1.stl) (`v1`) | variant | pending | 20 × 10 × 20 | 3.92 | 2026-10-19 | [iso](renders/ct_calibrater__v1__iso.png) |
| Teeth protector | [Version 1](parts/teeth_protector/v1.stl) (`v1`) | variant | `teeth_protector.FCStd` Body009 | 16 × 10 × 2 | 0.12 | 2026-09-23 | [iso](renders/teeth_protector__v1__iso.png) |
| Trueness ladder | [Version 1](parts/trueness_ladder/v1.stl) (`v1`) | variant | pending | 230 × 15 × 50 | 161.50 | 2026-10-01 | [iso](renders/trueness_ladder__v1__iso.png) |
| Trueness array | [Version 1](parts/trueness_array/v1.stl) (`v1`) | variant | pending | 100 × 65 × 10 | 43.09 | 2026-10-02 | [iso](renders/trueness_array__v1__iso.png) |
<!-- parts:end -->

## See also

Up: [`hardware/`](../README.md). Next: [design of the parts](../../docs/hardware/h11_mechanical_parts.md),
[build guide](../../docs/hardware/h00_build_guide.md), [legacy parts](legacy/README.md).

<!-- docs-reviewed: 2026-12-30 -->
