<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# README media

These scripts make the figures, GIFs and videos that the READMEs show. Each output in
[`docs/media/`](../../docs/media/) comes from one script here and is rebuilt by running it
again. Nothing in `docs/media/` is edited by hand, except `architecture.svg`.

## Quick start

```bash
# from the repository root
make -C scripts/media all
```

`hero`, `results`, `strip` and `fit` read the pinned result store of a study or the paper
exports made from it, so they need the data (available from the authors on request, see the
top README). `fit` also needs Blender and the CC0 head assets. Without the data,
`make -C scripts/media architecture hat parts parts3d timebase build-figs assembly` rebuilds the media
that depend only on the repository. In a clone of the public repository `hat` draws a few parts without
their manufacturer 3-D models, which the repository does not hold.

Every output lives in `docs/media/`, videos included (`hero.mp4`, `timebase.mp4`, `fit.mp4`,
each within the media size limits of the export). `EXTERNAL=DIR` (or the environment variable
`JTSMM_MEDIA_DIR`) is only a fallback for `hero.py` and `timebase.py`, should one of their
videos ever outgrow its limit.

## Outputs

| Output | Script | Inputs | Content |
|---|---|---|---|
| `hero.gif`, `hero.mp4`, `hero_dark.gif` | `hero.py` | pinned paper store of the dataset study | 10 s of chewing (P8) in real time. Lower incisor in 3-D, optical and IMU opening angle, sEMG envelopes of three muscles, one time cursor |
| `architecture.svg`, `architecture.png`, `architecture_dark.png` | `architecture.py` | Fig. 2 of the systems paper (`--source`) | Block diagram and time base |
| `timebase.webp`, `timebase_dark.webp`, `timebase.mp4` | `timebase.py` | `software/jtsmm/etc/jtsmm.yaml` (trigger rate, exposure, sEMG rate) | The time base of the diagram in motion, schematic |
| `rig.webp` | `rig_photo.py` | rig photo or its cut-out (`--source`, `jtsmm_rig_3d_parts_cut.png`) | Cameras, HAT, head and jaw arrays and pointer on the lab table, background transparent. No person |
| `worn.webp` | `worn_photo.py` | cut-out of panel b of Fig. 1 of the systems paper (`--source`, `jtsmm_t2_cut.jpg`) | The system as worn, with the sEMG electrodes; eyes blurred as in the paper, background transparent |
| `hat_top.png`, `hat_bottom.png`, `hat_3d.png` | `hat.py` | `hardware/jtsmm_hat/jtsmm_hat.kicad_pcb` | KiCad 3-D renders, transparent background |
| `hardware.webp`, `hardware_bottom.webp` (on request, `hat.py --only turntable`) | `hat.py` | the same board | Turntables of the top and the bottom side of the HAT. Not committed and not shown in the READMEs since 2026-12-03 (the still views replace them) |
| `parts.svg`, `parts.png`, `parts_dark.png` | `parts.py` | `hardware/mechanical/parts.yaml` (`usage`), the part STLs | The 3D-printed parts in use, per study, with size and printed mass |
| `parts_3d.html` | `parts_3d.py` | the same manifest and STLs | Static 3-D page of the parts in use (needs a web server, see below) |
| `fit.webp`, `fit_still.png`, `fit.mp4` | `fit_scene.py` (Blender) | CC0 head and skull (Human Base Meshes, `$JTSMM_HEAD_ASSETS`), the parts of the dataset study, `fit_storyboard.yaml`, `fit_landmarks.yaml`, pinned paper store of the dataset study and the session file of the take | The worn system on a head: masticatory muscles and sEMG electrodes, teeth attachment, jaw and head arrays, the eight landmarks marked with the pointer, the coordinate frames, the recorder and both cameras in front of the head with the cables, then a measured opening and closing (P8, 0.5x real time) beside its sEMG (both sides) and opening-angle signals on one clock, and a summary with the measured sagittal paths, after a title card with authors and logos. About 81 s |
| `assembly/hat_connectors.svg`, `.png`, `_dark.png` | `hat_connectors.py` (uses `svgfig.py`) | `hardware/jtsmm_hat/jtsmm_hat.kicad_pcb` (plotted with `kicad-cli` from a temporary copy) | Top side of the HAT with every connector of the build, pin 1 marks and pin facts, each checked against the pad nets before drawing (build guide) |
| `assembly/wiring_emg.*`, `wiring_imu.*`, `wiring_trigger.*`, `wiring_trigger_npn.*` (`.svg`, `.png`, `_dark.png`) | `wiring.py` (uses `svgfig.py`) | the cable facts of h03, h04 and h06, set at the top of the script | Wiring per cable type: HAT pins, twisted pairs, shield and where it is cut back, far end; sEMG with the DRL lead and the shield wire; the trigger cable also with the NPN switch for 3.3 V camera inputs |
| `assembly/jaw_array_assembly.*`, `pointer_tip_assembly.*`, `head_array_assembly.*` (`.png` still, `.webp` and `.mp4` loop) | `assembly_scene.py` (Blender, `scene3d/fixings.py`) | `parts.yaml`, the part STLs, `optical.yaml` (tags), `ct_tip_calibration.json`, `assembly_views.yaml` (all positions, cameras, timing) | Assembly of the jaw array (teeth attachment, breakout held by two cable ties through its corner holes), of the pointer tip (brass 2BA adapter screwed into the rod's bore, the steel dart point into the adapter; the still shows the parts exploded) and of the head array (breakout with two cable ties, strap). The holes in the printed seats are not in the CAD yet, the breakout is a simple model |
| `assembly/photo_*.webp` | `build_photos.py` | `build_photos.yaml` (shot list, crops, blur) and the originals (`PHOTOS=`; four photos of the systems paper and seven of the sEMG cables, `jtsmm_emg_cable_N.jpeg`) | Build photos, cropped, sRGB, without metadata. Shots still to be taken are grey cards with their title under the final name, so the docs need no change when the photo arrives (`build_photos.py list` shows the state) |
| `results.png`, `results_dark.png` | `results_strip.py` | data files of the paper exports (`val_timebase`, `val_kin_error_ecdf`, `jnl_requirements`) | Results strip of the top README: frame timing, agreement with Qualisys, incisor envelope of 13 adults |
| `results_timebase.png` | `results.py` | systems paper export, `val_timebase` panel a | Deviation of the frame intervals from their median (µs). Not shown in a README since the results strip |
| `results_agreement.png` | `results.py` | systems paper export, `val_kin_error_ecdf` | Incisor and rotation differences to the Qualisys reference. Not shown since the results strip |
| `results_dataset.png` | `results.py` | dataset paper export, `jnl_requirements` panels a and b | Sagittal and frontal envelope of the incisor, 13 adults. Not shown since the results strip |

## Environments and tools

- `software/jtsmm/.venv` (biomech, matplotlib, Pillow, pyvista) for every script except `parts.py`.
- `hardware/mechanical/.venv` (`make venv` there, pyvista) for `parts.py`.
- `ffmpeg`, `kicad-cli` (KiCad 10 or newer, `pcb render`), `inkscape` and `pdftoppm`.
- Blender 4.2 or newer (tested with 5.3) for `fit_scene.py`. Blender runs the scene; the steps
  that need the venv (YAML, the store, OpenCV, Pillow) run in `scene3d/host.py` with the venv
  Python, which `fit_scene.py` calls itself.

## Notes per script

### Build guide figures (`docs/media/assembly/`)

`hat_connectors.py` and `wiring.py` write SVGs with named Inkscape layers (board, highlights,
leaders, pin 1 marks, labels; cable, shield, wires, connectors, labels) and text as text, then
export the PNGs with Inkscape. They overwrite their SVGs: change the parameters at the top of
the script, or edit the SVG in Inkscape after the last run and export the PNGs from it by hand.
`assembly_scene.py` reads every position, camera and timing from `assembly_views.yaml`; no text
is baked into the renders. `build_photos.py` never changes an original; its crops and blur
ellipses are in `build_photos.yaml`.


- `hero.py` reads the store of the paper set `paper_dataset.yaml` (variant and pinned
  snapshot) through `biomech.anim.source.load_clip`. It only reads stored arrays. After a
  change of the analysis code the pinned snapshot is refused until a new one is frozen.
  `--allow-stale` reads it anyway. Only the pseudonym is drawn.
- `architecture.py --source DIR` imports the paper SVG, embeds the photo it links and adds a
  margin. Without `--source` it renders the committed `docs/media/architecture.svg` again.
  Edit that SVG in Inkscape (named layers, text as text), then run the script without
  `--source`.
- `rig_photo.py` crops the photo, converts it to sRGB and writes it without EXIF, GPS, XMP and
  ICC data. The script checks that no metadata is left.
- `hat.py` renders the bottom side with the basic quality setting, because the high setting
  draws the shadows of the top-side parts through the board. `--cache DIR` keeps the
  turntable frames between runs (about 10 min for 120 frames). The MCU is drawn without a part
  marking, because KiCad's QFN-60 model prints "RP2354A" while the board carries an RP2350A.
- `parts.py` writes `parts.svg` (layers `background`, `renders`, `labels`) and exports
  `parts.png` from it. Edits to the SVG are lost on the next run.
- `parts_3d.html` loads the STLs and three.js by relative paths. It works on GitHub Pages
  (published from the branch root) or with `python3 -m http.server` in the repository root
  (`http://127.0.0.1:8000/docs/media/parts_3d.html`). It does not open from `file://`.
- Dark variants. GitHub shows a `*_dark.*` file to readers with a dark theme through
  `<picture><source media="(prefers-color-scheme: dark)" ...>`. Each comes from the same
  script as its light file (`--theme dark` for `hero.py`, both in one run for the others),
  never from an edit. They use the dark steps of the papers' palette and a transparent
  background, except `hero_dark.gif`, which uses GitHub's dark page color `#0d1117` because a
  GIF has no smooth transparency. `fit.webp` and `fit_still.png` have a transparent background
  and serve both themes: text, leaders and axes are a mid gray (`#6E7781`) that reads on white
  and on `#0d1117`, the traces use the papers' colors. `fit.mp4` has a soft light background.
- `results_strip.py` draws the strip from the `source_data.csv` files of the paper exports.
  The export folders come from the paper sets, so a new pin needs a new export and no edit
  here. It warns when an export was made from another snapshot than the pinned one. Every
  number in a title is computed from the plotted data.
- `timebase.py` is schematic and says so. It reads the trigger rate, the exposure and the sEMG
  rate from the recorder configuration for its footer. The sEMG ticks and the IMU report
  times are schematic ratios set in the script.
- `fit_scene.py` builds the fit animation in Blender from the library `scene3d/` and renders
  it with Eevee. It reads the CC0 head and skull bundle (`JTSMM_HEAD_ASSETS`), the optional
  logo SVGs (`JTSMM_LOGOS`), the pinned paper store of the dataset study and the session file
  of the take. `make fit` renders `fit.webp`, `fit_still.png` and `fit.mp4`, and `make
  fit-review` the review stills in `docs/media/review/`. The scene, the pace, the options and
  the commands are described in [`scene3d/README.md`](scene3d/README.md).
- `results.py` rasterizes the figure PDFs of the paper exports (`biomech export --paper ...`)
  and keeps whole panels only. It prints the snapshot of each export.
