<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# Mechanical parts (3D-printed hardware)

The 3D-printed parts of JTS-MM in every version, with the FreeCAD models, the print records and
the design analyses behind the teeth attachment.

<picture>
<source media="(prefers-color-scheme: dark)" srcset="../../docs/media/parts_dark.png">
<img src="../../docs/media/parts.png" alt="The printed parts of the dataset study and of the systems study, with size and printed mass">
</picture>

The parts are the teeth attachment, the mouth and head markers (the jaw and head arrays), the
calibration tool (pointer), the CT calibrater (pivot cup), the teeth protector and the trueness
ladder and array. One manifest, [`parts.yaml`](parts.yaml), lists all of them and states which
version each study used. The paper figures, the gallery, the 3D viewer and the figure above
read it through [`biomech/hwparts.py`](../../software/biomech/biomech/hwparts.py). Design
reasons, masses and results are in
[`h11_mechanical_parts.md`](../../docs/hardware/h11_mechanical_parts.md).

## Which version to print

Two studies used these parts. In the files they have short ids. `icorr2027` is the dataset
study (the name of its result store, kept from its first paper). `jtsmm_validation` is the
systems study, the comparison with the Qualisys and Delsys reference systems. T1 and T2 are its
two comparison participants. To build JTS-MM without a Qualisys system, print the dataset-study
versions and the pivot cup, which the tip calibration of the pointer needs. The Qualisys + ArUco
versions add sockets for the reflective markers of the reference (see
[Known issues](#known-issues)).

| Part | Dataset study (`icorr2027`) | Systems study (`jtsmm_validation`) |
|---|---|---|
| Teeth attachment | [`parts/teeth_attachment/v5_print_2026-10-03.stl`](parts/teeth_attachment/v5_print_2026-10-03.stl) (Version 5, inner-arc separation 5 mm) | the same |
| Mouth marker (jaw array) | [`parts/mouth_marker/aruco.stl`](parts/mouth_marker/aruco.stl) (ArUco + IMU) | [`parts/mouth_marker/qualisys_aruco.stl`](parts/mouth_marker/qualisys_aruco.stl) |
| Head marker (head array) | [`parts/head_marker/aruco_2026-08-18.stl`](parts/head_marker/aruco_2026-08-18.stl) (ArUco + IMU) | [`parts/head_marker/qualisys_aruco.stl`](parts/head_marker/qualisys_aruco.stl) for T2. T1 wore the dataset head marker with reflective markers stuck on |
| Calibration tool (pointer) | [`parts/calibration_tool/aruco.stl`](parts/calibration_tool/aruco.stl) | [`parts/calibration_tool/qualisys_aruco.stl`](parts/calibration_tool/qualisys_aruco.stl) |
| CT calibrater (pivot cup) | [`parts/ct_calibrater/cad_2026-10-09.stl`](parts/ct_calibrater/cad_2026-10-09.stl) (CAD state of 9 Oct 2026) | [`parts/ct_calibrater/v1.stl`](parts/ct_calibrater/v1.stl) |
| Trueness ladder and array | – | [`parts/trueness_ladder/v1.stl`](parts/trueness_ladder/v1.stl), [`parts/trueness_array/v1.stl`](parts/trueness_array/v1.stl) |

- **ArUco tags.** The tags (`DICT_4X4_50`, ids in [`parts.yaml`](parts.yaml), sizes in
  [`optical.yaml`](../../software/optical/etc/optical.yaml)) are printed as part of the arrays
  in white and black PLA. They are not separate bodies or STL files. In the print record of the
  head marker ([`print/head_marker_2026-08-18.3mf`](print/head_marker_2026-08-18.3mf), Bambu
  Studio) the part is white and the black cells of the tags are painted onto its faces with the
  second filament. For a new print, paint the black cells in the slicer from the tag image of
  each id.
- **IMU breakouts.** Each is held in its seat on the array by two cable ties through the four
  corner mounting holes of the board and four holes drilled by hand into the seat.

## How to use

```bash
cd hardware/mechanical
make venv          # once: tools environment (.venv) from tools/requirements.txt
make all           # parts, renders, analyses, viewer data, README tables, check
make serve         # then open http://127.0.0.1:8072/hardware/mechanical/viewer/
```

`make all` needs FreeCAD 1.1 (`freecad.cmd`, the snap) for its first step (`make parts`).
Without FreeCAD run `make renders analyses viewer docs check`, which work from the committed
STLs. A second `make all` changes no file.

## Which version a study used

`usage` at the end of [`parts.yaml`](parts.yaml) names the variant of each part that each study
used. `usage.overrides` holds the per-participant exceptions. In the override below, `s10` is
the participant code of T1 in the configuration of the systems study.

```yaml
usage:
  <study>:
    teeth_attachment: <variant id>
    mouth_marker: <variant id>
  overrides:
    <study>: {<pid>: {head_marker: <variant id>}}
```

After an edit run `make docs`, which rewrites the table below. The setup figures of both papers
(`icorr_setup`, `val_setup`) then show the used head marker, mouth marker and calibration tool,
the supplement items (`hw_parts`, `hw_table`, `val_hw_parts`, `val_hw_table`) list the used
versions, and `biomech check-outputs` stops warning that the part versions are not specified.
While a study's usage is `null`, the figures keep the original JTS renders and the supplement
items show each part's `candidate` version, marked "(candidate)".

<!-- usage:begin -->
| Study | Teeth attachment | Mouth marker | Head marker | Calibration tool | CT calibrater | Trueness ladder | Trueness array |
|---|---|---|---|---|---|---|---|
| icorr2027 | `v5_print_2026-10-03` | `aruco` | `aruco_2026-08-18` | `aruco` | `cad_2026-10-09` | – | – |
| jtsmm_validation | `v5_print_2026-10-03` | `qualisys_aruco` | `qualisys_aruco` | `qualisys_aruco` | `v1` | `v1` | `v1` |

Per-participant overrides: jtsmm_validation s10: head_marker=aruco_2026-08-18
<!-- usage:end -->

## Parts and versions

Generated from `parts.yaml` by `make docs`. In the status column, `printed` has a slicer
record, `used` is a version that a study recorded with although a later design exists, `variant`
is a candidate version, and `superseded` was replaced by a later design and used by no study.
Which version each study used is in the table [above](#which-version-a-study-used). The
millimetres in the version-5 titles are the inner-arc separation (`Params.ta_separation`,
[`h11` §2](../../docs/hardware/h11_mechanical_parts.md#2-teeth-attachment-design-history)).
*CAD pending* means the STL is the authoritative geometry and the FreeCAD model is still to be
added (see [Workflows](#workflows)).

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

### Known issues

**Reflective-marker sockets of the Qualisys + ArUco markers (`qualisys_aruco`, head and
mouth).** Each marker carries three sockets for reflective markers, and they lie close to a
line. A rigid body with nearly collinear markers fixes its rotation about the long axis poorly.
In the comparison with Qualisys, the head body of T2 had a smallest triangle height of 6.4 mm,
against 37.5 mm for the reflective markers that T1 wore stuck onto the dataset head marker. The
mouth body measured about 22 mm across a 67 mm long axis in both participants. The analysis
reports these geometries (`ref_quality:marker_geometry`). The ArUco tags and the IMU mounts are
not affected.

## Layout

| Path | Contents |
|---|---|
| [`parts.yaml`](parts.yaml) | the manifest of parts, variants, candidates, analyses, render cameras and usage ([fields](../../docs/hardware/h11_mechanical_parts.md#7-partsyaml-fields)) |
| `parts/<part>/` | `<part>.FCStd` (one FreeCAD project per part, all its versions as bodies) and one STL per variant |
| [`legacy/`](legacy/README.md) | the first-generation JTS parts (the `jts` variants) |
| [`scan/teeth_02.stl`](scan/teeth_02.stl) | lower-arch scan used by the concept study and the viewer (also hidden in `teeth_attachment.FCStd`) |
| [`print/`](print/) | slicer records (Bambu Studio 3MF) and their settings (`*.json`, written by `make parts`) |
| `source/` | local only (git-ignored): the original combined FreeCAD file, for `make split` |
| [`renders/`](renders/) | one render per variant (2000 × 1600 px, palette PNG) and `index.json` (size, volume, area, material, solid and printed mass) |
| [`figures/`](figures/), [`tables/`](tables/) | analysis figures (PDF, SVG, 300-dpi PNG) and tables (CSV, LaTeX, `crosscheck.json` with the measured geometry) |
| [`viewer/`](viewer/) | interactive 3D viewer (three.js r160 from `software/jtsmm/viewer_web/vendor/`), `manifest.json`, decimated meshes in `models/` (scan 40 000, concepts 5000 faces) |
| [`analyses/incisor_attachment/`](analyses/incisor_attachment/README.md) | why flat jaws slip off a lower incisor, arch against straight wings |
| [`analyses/molar_clamp_concepts/`](analyses/molar_clamp_concepts/README.md) | molar-clamp concept study (scripts, report, CAD reference geometry) |
| [`tools/`](tools/) | the scripts behind `make` (shared helpers in `tools/common.py`) |

Part renders are 2000 × 1600 px, figures embed their images at 300 dpi, and the concept renders
keep their native 1600 × 1230 px. All 3D renders are 256-colour palette PNGs (about six times
smaller, no visible loss). The 45 MB voxel concept STLs, `build/`, `.venv/` and `source/` are
git-ignored.

## Commands

From `hardware/mechanical/` unless noted.

| Target | What it does |
|---|---|
| `make venv` | creates `.venv` with `tools/requirements.txt` (once) |
| `make all` | `parts renders analyses viewer docs check` |
| `make parts` | reads the print records (`tools/print_records.py`), exports every CAD-backed variant with FreeCAD (`tools/export_variants.py` to `build/regen/`, log `build/export.log`) and compares it with the committed STL (symmetric Hausdorff distance ≤ 0.01 mm, `tools/check.py`). `UPDATE=1` replaces committed STLs after an intentional CAD edit |
| `make renders` | renders new or changed variants (`tools/render.py`) and refreshes `renders/index.json` |
| `make analyses` | lineage and marker figures, version-5 variant distances, parts and cross-check tables (`tools/analyses.py`) |
| `make viewer` | `viewer/manifest.json` and the decimated meshes (`tools/viewer_export.py`) |
| `make docs` | the generated tables of this README (`tools/docs.py`) |
| `make check` | manifest, files, renders, CAD exports (`tools/check.py`, exit 1 on errors) |
| `make concepts` | re-runs the molar-clamp concept study (about 3 min), shrinks its renders, builds its report |
| `make split` | re-creates the part files from `source/JTS_Models_simple_aruco.FCStd`. `FORCE=1` overwrites part files, which may hold later edits |
| `make serve` | serves the repository on port 8072 for the viewer |
| `make clean` | removes `build/` |

The tool scripts and their options are in
[`h11` §8](../../docs/hardware/h11_mechanical_parts.md#8-tool-scripts-and-their-options).

The commands of the concept study are in its
[README](analyses/molar_clamp_concepts/README.md). From the repository root:

| Command | What it does |
|---|---|
| `biomech export --config experiments/dataset_study/study.yaml --paper experiments/dataset_study/paper_dataset.yaml [--gallery]` | dataset paper with `hw_parts` and `hw_table`. `--gallery` adds every form and the part renders |
| `biomech export --config experiments/jtsmm_validation/study.yaml --paper experiments/jtsmm_validation/paper_systems.yaml [--gallery]` | systems paper with `val_hw_parts` and `val_hw_table` |
| `biomech check-outputs --config experiments/dataset_study/study.yaml` | includes the hardware checks (manifest valid, part versions specified) |
| `pytest -q software/biomech/tests/test_hwparts.py` | manifest, renders, CAD bodies, usage and candidates, titles against the reader text, every form |

## Workflows

- **Edit a part.** Open `parts/<part>/<part>.FCStd` in FreeCAD, change it (dimensions live in
  the `Params*` spreadsheets) and save. Then run `make parts UPDATE=1 renders analyses viewer
  docs`. Make a new version a new body plus a new variant in `parts.yaml`, so the printed
  version stays reproducible.
- **Add a variant.** Add it under the part's `variants` with `stl:`, `fcstd_body:` and, for a
  parametric variant, `params:`. `make parts` exports and installs it, `make renders` renders
  it. An STL-only variant needs only `stl:` and `cad_pending: true`. Give it a title like
  "Version 6", not "V6".
- **Add a CAD model for a *CAD pending* variant.** Save the model as `parts/<part>/<part>.FCStd`
  (or add a body) and set `fcstd_body:`. `make parts` requires the export to match the
  committed STL within 0.01 mm, so a stale model never replaces the printed geometry silently.
  On a mismatch fix the model, or re-run with `UPDATE=1` if the model is the newer truth. Then
  remove `cad_pending: true`.
- **Add a print record.** Save the slicer project as `print/<part>_<variant>_<date>.3mf` and
  set `print:` of the variant. `make parts` writes its settings (printer, filament, layer
  height, infill, walls, supports) to `print/*.json`.
- **Seat the teeth attachment on the scan.** The scan and the attachment are not in one frame.
  Place the attachment on `Teeth_02` in `teeth_attachment.FCStd` and copy its placement to
  `seat_on_scan` (already set).

## Not implemented

The planned changes of the printed parts (holes for the IMU cable ties, spread reflective-marker
sockets, a fit map of the teeth-attachment variants) are in
[`IMPROVEMENTS.md`](../../IMPROVEMENTS.md#printed-parts).

## Provenance

The part files were split on 2026-10-29 by `tools/split_fcstd.py` from
`JTS_Models_simple_aruco.FCStd` (FreeCAD 1.1, last saved 2026-10-09), a CAD working file
outside the repository that the part files fully contain. Every body recomputes to the source
volume and box. The exported STLs, the 3MF records, the incisor analysis figures and the
molar-clamp concept study came from the same folder. The original JTS parts are copied into
[`legacy/`](legacy/README.md) and are listed here as the `jts` variants.

## See also

Up: [`hardware/`](../README.md). Next: [mechanical parts design note](../../docs/hardware/h11_mechanical_parts.md),
[legacy parts](legacy/README.md), [build guide](../../docs/hardware/h00_build_guide.md).

<!-- docs-reviewed: 2026-12-17 -->
