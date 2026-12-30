<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# Fit animation (scene3d)

This library builds the animation of the worn system in Blender. It shows the sensors on a head, the
landmarks, the recorder and a measured opening of the jaw with its signals. The script
`scripts/media/fit_scene.py` uses it and writes `fit.webp`, `fit_still.png` and `fit.mp4` into
[`docs/media/`](../../../docs/media/).

## How to use

**You need** Blender 4.2 or newer, the environment `software/jtsmm/.venv`, KiCad 10 or newer, and the stored
results and the session file of the dataset study
([data availability](../../../docs/analysis/README.md#data-availability)).

Run from the repository root.

1. **Get the head model**, the free Blender "Human Base Meshes" (CC0), once.

   ```bash
   software/jtsmm/.venv/bin/python scripts/media/scene3d/host.py fetch-assets
   ```

   For an own copy set `JTSMM_HEAD_ASSETS` to the folder with `human_base_meshes_bundle.blend`.
2. **Render test images.** They are written to `docs/media/review/`.

   ```bash
   blender --background --factory-startup --python scripts/media/fit_scene.py -- \
       --prepare --still all --contact-sheet --samples 32
   ```

3. **Render the animation.** This takes about 45 min on a laptop with a graphics card.

   ```bash
   blender --background --factory-startup --python scripts/media/fit_scene.py -- \
       --animation --samples 32
   ```

4. **Check the geometry.**

   ```bash
   software/jtsmm/.venv/bin/python -m pytest scripts/media/tests
   ```

| Option | Effect |
|---|---|
| `--width PX` | width of the picture, default 1920 |
| `--mp4-width`, `--webp-width`, `--still-width` | width of each output |
| `--encode-only` | make the videos again from the rendered frames |
| `--save-blend` | keep the Blender file in `build/` |
| `--allow-stale` | read the stored results after a change of the analysis code |
| `--pick-landmarks` | choose the landmarks on the model again |

`JTSMM_LOGOS` names logo files (SVG, separated by `:`). The logos of the university are not in the repository
and not under its licence.

## What to change where

| File | Content |
|---|---|
| `fit_storyboard.yaml` | times, camera moves, texts, video size |
| `fit_landmarks.yaml` | landmarks on the model |
| `assets.py`, `anatomy.py` | head, skull and teeth |
| `emg.py` | muscles and electrodes |
| `parts.py`, `fixings.py` | printed parts with their tags, small bought parts |
| `recorder.py` | board, Raspberry Pi and cameras |
| `geometry.py` | transforms and anatomical frames |
| `blender.py` | materials, light, labels |
| `host.py` | reads the results, adds texts and signals to each frame |

## What is real and what is adapted

- **Motion.** The jaw moves as measured for participant P8, a pseudonym
  ([glossary](../../../docs/analysis/README.md#glossary)). It is shown at half speed.
- **Size.** The model head is larger than P8's. The motion is fitted to the landmarks of the model with extra
  weight on the condyles, so the lower incisor travels further than measured.
- **Attachment.** It is turned to the median tilt of the study, and its arms are bent onto the teeth of the
  model. It may overlap the teeth by up to 0.9 mm.
- **Cameras.** They stand 437 mm apart as in the study, but at 0.52 m instead of 0.7 m from the jaw, so that
  everything fits into the picture.
- **Muscles and cables.** They are schematic.

`build/media/fit_scene/report.json` lists the fit, the overlaps and the largest step of the jaw.
`frames_report.json` lists overlapping texts.

## See also

Up: [`scripts/media/`](../README.md). Output: [`docs/media/`](../../../docs/media/).

<!-- docs-reviewed: 2026-12-30 -->
