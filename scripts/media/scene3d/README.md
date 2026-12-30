<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# Fit animation (scene3d)

`scripts/media/fit_scene.py` builds the fit animation of the READMEs (`docs/media/fit.webp`,
`fit_still.png`, `fit.mp4`) in Blender from this library and renders it with Eevee. The steps
that need the venv (YAML, the store, OpenCV, Pillow) run in `host.py` with the venv Python,
which `fit_scene.py` calls itself. The overview of all README media is in
[`scripts/media/`](../README.md).

## Contents

| Module | What it builds |
|---|---|
| `assets.py`, `anatomy.py` | The CC0 head and skull, the teeth, and the download of the asset bundle. |
| `emg.py` | Muscles and sEMG electrodes, a port of the builder of the Sensors graphical abstract. |
| `parts.py`, `fixings.py` | The printed parts with real ArUco tags and the small bought parts (IMU breakout, cable ties, dart point, strap). |
| `recorder.py` | The HAT from its KiCad board (`kicad-cli pcb export glb`), a simplified Raspberry Pi 5 and the cameras. |
| `geometry.py` | Rigid transforms, the anatomical frames as `biomech.frames` builds them, STL reading. Needs only numpy. |
| `blender.py` | Materials, primitives, labels, lights and the Eevee setup. |
| `host.py` | The venv side. It reads the store and composes each frame with captions, labels and signal panels. |

## Inputs

- Head and skull are the Blender Studio "Human Base Meshes" bundle v1.4.1 (CC0, not in the
  repository). Set `JTSMM_HEAD_ASSETS` to the folder that holds
  `human_base_meshes_bundle.blend`, or run `python scripts/media/scene3d/host.py fetch-assets`.
- The TU Darmstadt and SIM logos are not part of the repository. `JTSMM_LOGOS` names their SVGs
  (`:`-separated). Without it the animation has no logos and the log says so. Rendered media
  with logos carry these marks, which are not under the MIT license of the scripts.
- The parts of the dataset study, `fit_storyboard.yaml`, `fit_landmarks.yaml`, the pinned paper
  store of the dataset study and the session file of the take.

## Scene

- **Muscles and electrodes.** Temporalis, masseter and anterior digastric on both sides, with
  bipolar electrode pairs along the fibres and the reference on the forehead as in the
  recordings. Each muscle is weighted to the bone it lies on, so it follows the jaw without
  stretching out of shape.
- **Teeth attachment.** The scan `teeth_02.stl` is not drawn. It carries the seat of the
  attachment (`seat_on_scan` in `parts.yaml`) over to the CC0 lower teeth. The attachment is
  turned about the lower incisal edge to the cohort median tilt of the jaw array (`SEAT_TILT`).
  The scan's arch is smaller than the CC0 arch, so the molar arms are bent onto the CC0 teeth.
  Clamping parts may overlap the teeth by up to `CLAMP_TOL_MM` (0.9 mm). The search, the bend
  and the overlaps are in `build/media/fit_scene/report.json`.
- **Pointer and landmarks.** The pointer ends at the pivot-calibrated tip. The landmarks are
  picked once on the model (`--pick-landmarks`, written to `fit_landmarks.yaml`).
- **Motion.** The opening and closing of participant P8 (pseudonym of the dataset papers,
  [glossary](../../../docs/analysis/README.md#glossary)) from the pinned store moves the
  mandible, the lower teeth, the attachment, the jaw array and the condyle points. The CC0 head
  is larger than P8's, so the take is registered onto the model (`register_take`) by a least-squares fit
  of the eight landmarks, with the condyle points weighted six times. The model's condyles then
  move as P8's did, and the lower incisor travels further than measured.
- **Recorder.** The cameras stand 437 mm apart as in the comparison sessions of the systems
  paper, 0.52 m from the jaw array instead of the lab's 0.7 m so that head and recorder fill
  the view (`RIG_*` in `fit_scene.py`).
- **Cables.** Schematic thin leads from each electrode and both IMUs, one loom per side to the
  HAT. They fade in only in the recorder and summary shots.

## Pace and frames

- Every text is fully opaque for at least 2.5 s, every camera move is eased and at least 2 s
  long, and the measured take plays at half of real time. The jaw never jumps.
  `report.json` (`jaw_steps`) holds the largest change per frame outside the take.
- `host.py` composes each frame. The render with its caption is on the left, the signal
  panels are on the right. Each muscle has one mirrored lane (left side up, right side down)
  with the rectified raw sEMG as a band and the envelope of the store on top. Below them are
  the optical and IMU opening angle and one time cursor.
- A title card is held before the first frame. The summary shot shows the measured sagittal
  paths of the lower incisor and both condyle points, and its final hold is the poster frame
  `fit_still.png`.
- The frame check counts overlapping texts, crossing leaders and labels over the render
  (`frames_report.json`). Timing, camera keys, labels and encoding settings are in
  `fit_storyboard.yaml`.

## How to use

From the repository root:

```bash
export JTSMM_HEAD_ASSETS=/path/to/folder/with/the/bundle
export JTSMM_LOGOS=/path/to/tuda_logo.svg:/path/to/sim_logo.svg   # optional
blender --background --factory-startup --python scripts/media/fit_scene.py -- \
    --prepare --still all --contact-sheet --samples 32       # review stills, docs/media/review/
blender --background --factory-startup --python scripts/media/fit_scene.py -- \
    --animation --samples 32       # about 45 min on a laptop GPU, writes docs/media/fit.*
software/jtsmm/.venv/bin/python -m pytest scripts/media/tests   # frames and seat check
```

`--width PX` sets the width of the composed canvas (16:9, default 1920), and everything scales
with it. `--mp4-width`, `--webp-width` and `--still-width` set the output widths. By default
each video takes the largest width whose encoding fits its size limit. `--allow-stale` reads
the pinned snapshot after a change of the analysis code. `--encode-only` encodes the rendered
frames again. The `.blend` (`--save-blend`) and the frames stay in `build/` (git-ignored).

## See also

Up: [`scripts/media/`](../README.md). Output: [`docs/media/`](../../../docs/media/).

<!-- docs-reviewed: 2026-12-17 -->
