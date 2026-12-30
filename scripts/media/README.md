<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# README media

These scripts make the figures, GIFs and videos that the READMEs show. Each output in
[`docs/media/`](../../docs/media/) comes from one script here and is rebuilt by running it
again. Nothing in `docs/media/` is edited by hand, except `architecture.svg`.

## How to use

```bash
# from the repository root
make -C scripts/media all
```

`hero`, `results`, `strip` and `fit` read the pinned result store of a study or the paper
exports made from it, so they need the data (available from the authors on request, see the
top README). `fit` also needs Blender and the CC0 head assets. `rig`, `worn` and `photos` need
the original photos (`RIG_PHOTO=`, `WORN_PHOTO=`, `PHOTOS=`). Without data and photos,
`make -C scripts/media architecture hat parts parts3d timebase build-figs assembly` rebuilds
the rest. In a clone of the public repository `hat` draws a few parts without their
manufacturer 3-D models, which the repository does not hold. The header of the
[`Makefile`](Makefile) lists every variable.

All outputs, videos included, live in `docs/media/` within the size limits of the export.
`EXTERNAL=DIR` (or `$JTSMM_MEDIA_DIR`) is only a fallback for the videos of `hero.py` and
`timebase.py`, should one ever outgrow its limit.

## Contents

| Output in `docs/media/` | Script | Inputs | Content |
|---|---|---|---|
| `hero.gif`, `hero.mp4`, `hero_dark.gif` | `hero.py` | pinned paper store of the dataset study | 10 s of chewing of participant P8 (pseudonym of the dataset papers, see the [glossary](../../docs/analysis/README.md#glossary)) in real time. Lower incisor in 3-D, optical and IMU opening angle, sEMG envelopes of three muscles |
| `architecture.svg`, `.png`, `_dark.png` | `architecture.py` | Fig. 2 of the systems paper (`--source`) | Block diagram and time base |
| `timebase.webp`, `timebase_dark.webp`, `timebase.mp4` | `timebase.py` | `software/jtsmm/etc/jtsmm.yaml` | The time base in motion, schematic |
| `rig.webp` | `rig_photo.py` | rig photo or its cut-out | Cameras, HAT, arrays and pointer on the lab table. No person |
| `worn.webp` | `worn_photo.py` | cut-out of Fig. 1b of the systems paper | The system as worn, with the sEMG electrodes, eyes blurred as in the paper |
| `hat_top.png`, `hat_bottom.png`, `hat_3d.png` | `hat.py` | `hardware/jtsmm_hat/jtsmm_hat.kicad_pcb` | KiCad 3-D renders. `--only turntable` adds turntables, which are not committed |
| `parts.svg`, `.png`, `_dark.png` | `parts.py` | `hardware/mechanical/parts.yaml` (`usage`), the part STLs | The 3D-printed parts in use, per study, with size and printed mass |
| `parts_3d.html` | `parts_3d.py` | the same manifest and STLs | Static 3-D page of the parts in use |
| `fit.webp`, `fit_still.png`, `fit.mp4` | `fit_scene.py` (Blender) | CC0 head and skull, the parts of the dataset study, `fit_storyboard.yaml`, `fit_landmarks.yaml`, the pinned store and the session file of the take | The worn system on a head, the eight landmarks, the coordinate frames, the recorder and cameras, then a measured opening and closing (P8) with its signals. About 81 s ([`scene3d/`](scene3d/README.md)) |
| `assembly/hat_connectors.*` | `hat_connectors.py` | the KiCad board, plotted with `kicad-cli` | Every connector of the build with pin 1 marks, checked against the pad nets |
| `assembly/wiring_*.*` | `wiring.py` | cable facts of h03, h04 and h06, set at the top of the script | Wiring of the sEMG, IMU and trigger cables, and of the trigger cable with the NPN switch |
| `assembly/jaw_array_assembly.*`, `pointer_tip_assembly.*`, `head_array_assembly.*` | `assembly_scene.py` (Blender) | `parts.yaml`, the part STLs, `optical.yaml`, `ct_tip_calibration.json`, `assembly_views.yaml` | Assembly of the jaw array, the pointer tip and the head array. The holes in the printed seats are not in the CAD yet |
| `assembly/photo_*.webp` | `build_photos.py` | `build_photos.yaml` and the originals | Build photos, cropped, sRGB, without metadata. Missing shots are grey cards under the final name (`build_photos.py list`) |
| `results.png`, `results_dark.png` | `results_strip.py` | paper exports (`val_timebase`, `val_kin_error_ecdf`, `jnl_requirements`) | Results strip of the top README |
| `results_timebase.png`, `results_agreement.png`, `results_dataset.png` | `results.py` | figure PDFs of the paper exports | Whole panels of the same figures, no longer shown in a README |

`media_common.py` holds the shared palette and helpers, `svgfig.py` the SVG writer of the build
guide figures, and `tests/` the geometry checks of the 3-D scenes.

## Environments and tools

- `software/jtsmm/.venv` (biomech, matplotlib, Pillow, pyvista) for every script except `parts.py`.
- `hardware/mechanical/.venv` (`make venv` there) for `parts.py`.
- `ffmpeg`, `kicad-cli` (KiCad 10 or newer, `pcb render`), `inkscape` and `pdftoppm`.
- Blender 4.2 or newer for `fit_scene.py` and `assembly_scene.py`. For the fit scene, the steps
  that need the venv (YAML, the store, OpenCV, Pillow) run in `scene3d/host.py` with the venv
  Python, which `fit_scene.py` calls itself.

## Notes per script

- **Editable sources.** `hat_connectors.py`, `wiring.py` and `parts.py` write SVGs with named
  Inkscape layers and text as text, then export the PNGs. They overwrite their SVGs, so change
  the parameters at the top of the script. `architecture.py --source DIR` imports the paper SVG.
  Without `--source` it renders the committed `architecture.svg` again, which may be edited in
  Inkscape.
- **Pinned data.** `hero.py` and `fit_scene.py` read the store of `paper_dataset.yaml` (variant
  and pinned snapshot) read-only. After a change of the analysis code the pinned snapshot is
  refused until a new one is frozen (`--allow-stale` or `ALLOW_STALE=1` reads it anyway). Only
  pseudonyms are drawn. `results_strip.py` and `results.py` read the paper exports of the paper
  sets, warn when an export was made from another snapshot, and compute every number in a
  title from the plotted data.
- **Photos.** `rig_photo.py`, `worn_photo.py` and `build_photos.py` never change an original.
  They write sRGB without EXIF, GPS, XMP and ICC data and check that no metadata is left.
- **HAT renders.** The bottom side uses the basic quality setting, because the high setting
  draws the shadows of the top-side parts through the board. The MCU is drawn without a part
  marking, because KiCad's QFN-60 model prints "RP2354A" while the board carries an RP2350A.
- **3-D page.** `parts_3d.html` loads the STLs and three.js by relative paths. It works on
  GitHub Pages or with `python3 -m http.server` in the repository root
  (`http://127.0.0.1:8000/docs/media/parts_3d.html`), not from `file://`.
- **Dark variants.** GitHub shows a `*_dark.*` file to readers with a dark theme through
  `<picture>`. Each comes from the same script as its light file, never from an edit.
  `hero_dark.gif` uses GitHub's dark page colour `#0d1117`, because a GIF has no smooth
  transparency. `fit.webp` and `fit_still.png` serve both themes with mid-grey text.
- **Schematic time base.** `timebase.py` reads the trigger rate, the exposure and the sEMG
  rate from the recorder configuration. The sEMG ticks and the IMU report times are schematic
  ratios set in the script, and the figure says so.

## See also

Up: [`scripts/`](../README.md). Next: [`scene3d/`](scene3d/README.md) (fit animation),
[`docs/media/`](../../docs/media/), [build guide](../../docs/hardware/h00_build_guide.md).

<!-- docs-reviewed: 2026-12-17 -->
