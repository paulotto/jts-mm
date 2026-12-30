<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# README media

These scripts make the figures, GIFs and videos of the READMEs. Every file in
[`docs/media/`](../../docs/media/) comes from a script, so change the script and not the file. The only
exception is `architecture.svg`.

## How to use

Run from the repository root.

```bash
# needs only the repository
make -C scripts/media architecture hat parts parts3d timebase build-figs assembly

# needs also the recordings, the original photos and the head model
make -C scripts/media all
```

You need

- the environment `software/jtsmm/.venv` ([install](../../software/README.md#install)), and
  `hardware/mechanical/.venv` for `parts` (`make venv` in that folder),
- `ffmpeg`, `inkscape`, `pdftoppm` and `kicad-cli` of KiCad 10 or newer,
- Blender 4.2 or newer for `assembly` and `fit`.

| Target | Needs besides the repository |
|---|---|
| `hero`, `results`, `strip` | data of the studies |
| `fit` | data, Blender and the head model ([`scene3d/`](scene3d/README.md)) |
| `rig`, `worn`, `photos` | original photos (`RIG_PHOTO=`, `WORN_PHOTO=`, `PHOTOS=`) |

The header of the [`Makefile`](Makefile) lists every variable. The data are described under
[data availability](../../docs/analysis/README.md#data-availability).

## Contents

| Output in `docs/media/` | Script | Shows |
|---|---|---|
| `hero*` | `hero.py` | 10 s of chewing of participant P8 with all signals |
| `architecture*` | `architecture.py` | block diagram of the system |
| `timebase*` | `timebase.py` | how all signals share one clock, schematic |
| `rig.webp`, `worn.webp` | `rig_photo.py`, `worn_photo.py` | the recorder on the table, the system as worn |
| `hat_*.png` | `hat.py` | the board in 3D, from KiCad |
| `parts.*` | `parts.py` | the 3D-printed parts with size and mass |
| `parts_3d.html` | `parts_3d.py` | the same parts on a 3D page |
| `fit*` | `fit_scene.py` | how the system is worn, and a measured motion, 81 s |
| `assembly/hat_connectors.*` | `hat_connectors.py` | connectors of the board with pin 1 |
| `assembly/wiring_*` | `wiring.py` | wiring of the cables |
| `assembly/*_assembly.*` | `assembly_scene.py` | assembly of the arrays and the pointer |
| `assembly/photo_*.webp` | `build_photos.py` | build photos, list in `build_photos.yaml` |
| `results*.png` | `results_strip.py`, `results.py` | results of the papers |

P8 is a pseudonym of the dataset papers ([glossary](../../docs/analysis/README.md#glossary)). `tests/` checks
the geometry of the 3D scenes.

## Good to know

- **Drawings.** `hat_connectors.py`, `wiring.py` and `parts.py` overwrite their SVG files. Change the values
  at the top of the script. Edit `architecture.svg` in Inkscape, then run `architecture.py`.
- **Dark versions.** GitHub shows the `*_dark.*` file to readers with a dark theme. The same script makes
  both.
- **Results.** The scripts read the stored results of the papers and stop when the analysis code has changed.
  `ALLOW_STALE=1` reads them anyway.
- **Photos.** The originals are never changed. The copies carry no camera or location data.
- **Board.** The chip in the 3D picture has no label, because the KiCad model names another chip type.
  A few parts are missing in a public clone, which does not hold the 3D models of their makers.
- **3D page.** Run `python3 -m http.server` in the repository root and open
  `http://127.0.0.1:8000/docs/media/parts_3d.html`. Opening the file directly does not work.

## See also

Up: [`scripts/`](../README.md). Next: [`scene3d/`](scene3d/README.md),
[`docs/media/`](../../docs/media/), [build guide](../../docs/hardware/h00_build_guide.md).

<!-- docs-reviewed: 2026-12-30 -->
