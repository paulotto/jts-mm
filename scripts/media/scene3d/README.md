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
[`scripts/media/README.md`](../README.md).

## Inputs

- Head and skull are the Blender Studio "Human Base Meshes" bundle v1.4.1 (CC0, not in the
  repository). Set `JTSMM_HEAD_ASSETS` to the folder that holds
  `human_base_meshes_bundle.blend`, or run `python scripts/media/scene3d/host.py fetch-assets`.
- The logos are the TU Darmstadt and SIM marks, not part of the repository. `JTSMM_LOGOS`
  names their SVGs (`:`-separated, rasterized by Inkscape into `build/`). Without it the
  animation has no logos and the log says so. The rendered media then carry these marks, which
  are not under the MIT license of the scripts.
- The parts of the dataset study, `fit_storyboard.yaml`, `fit_landmarks.yaml`, the pinned
  paper store of the dataset study and the session file of the take.

## Scene

- **Head.** Both arches of teeth come from the one CC0 skull, and the eyeballs are left out.
- **Muscles and electrodes.** The muscles (temporalis, masseter, anterior digastric on both
  sides) and the electrodes (bipolar pairs along the fibers, the reference on the forehead as
  in the recordings) come from `emg.py`, a port of the builder of the Sensors graphical
  abstract, and follow the jaw. The animation uses its refined shapes (`refined=True`; the
  graphical abstract keeps the default): temporalis and masseter as smooth bodies with rounded
  outlines on a bed that spans the dips along the fibers and never lies under the bone, the
  masseter from the lower border of the zygomatic arch to the angle of the mandible, about
  11 mm thick, each weighted to the bone it lies on (dual-quaternion skinning, so nothing
  stretches out of shape when the jaw opens). A schematic floor of the mouth keeps the
  digastrics out of view through the open mouth.
- **Teeth attachment.** The scan `teeth_02.stl` is not drawn. It carries the seat of the teeth
  attachment (`seat_on_scan` in `parts.yaml`) over to the CC0 lower teeth (registration by the
  incisor and both first molars, then ICP). The attachment is then turned about the lower
  incisal edge to the cohort median of the jaw-array tilt from the pinned store (`SEAT_TILT`,
  17.5 deg) and moved until its incisal hood rests on the incisal edges with the flanges down
  the labial and lingual faces. The attachment was fitted to the scan, whose arch is smaller
  than the CC0 arch (first molars 46 against 56 mm apart), so the molar arms of the PETG part
  are bent onto the CC0 teeth (back, up and out at the clamps, nothing at the hood) until the
  molar clamps hold the teeth. Parts that clamp may overlap the teeth by up to `CLAMP_TOL_MM`
  (0.9 mm, a clamping fit), the arc between them by `BAND_TOL_MM`. The search, the bend and
  the overlaps per region are in `build/media/fit_scene/report.json`. The seat stills
  (`--still still_seat still_seat_side still_seat_front still_seat_top`) show it from four
  sides.
- **Pointer and landmarks.** The pointer carries a steel dart point that ends at the
  pivot-calibrated tip. The landmarks are picked once on the model (`--pick-landmarks`,
  written to `fit_landmarks.yaml`), and the frames are built from them as `biomech.frames`
  does.
- **Motion.** The motion is the opening and closing of P8 (`T_maxilla<-mandible` from the
  pinned store) applied to the mandible, the lower teeth, the attachment, the jaw array and
  the condyle points. The CC0 head is larger than P8 (condyle points 152 against 133 mm
  apart), so the take is registered onto the model (`register_take`). The orientation comes
  from a least-squares fit of P8's eight landmarks onto the model's with the condyle points
  weighted six times, the position from the midpoint of the condyle points. The model's
  condyles then move as P8's did, and the lower incisor travels further than measured because
  the larger jaw turns about the same condyles. The excursions (shown against measured) and
  the gap of each condylar head below the fossa are in `report.json` (`take_excursion_mm`,
  `condyle_fossa`) and checked by the geometry test. The mouth opens for the marking along the
  same take, up to its largest opening.
- **Recorder.** `recorder.py` builds the HAT from its KiCad board through
  `kicad-cli pcb export glb`, a simplified Raspberry Pi 5 and the camera model of the graphical
  abstract. The recorder stands in front of the head with the cameras 437 mm apart as in the
  comparison sessions of the systems paper, 0.52 m from the jaw array instead of the lab's
  0.7 m so that head and recorder fill the view (`RIG_*`). Part outlines (Freestyle) are off
  while the recorder is in view, because they would trace the many parts of the HAT model.
- **Cables** (`_cables`, schematic). Thin leads run from each electrode and both IMUs along
  the skin to a point below and behind each ear (the face, the landmarks and the attachment
  stay clear), and one loom per side runs down the neck and over the chest to the HAT. They
  have one muted color and fade in only in the recorder and summary shots.

## Pace and frames

- Every text is fully opaque for at least 2.5 s, every camera move is eased and at least 2 s
  long, holds are still, and the measured take plays at half of real time.
- The jaw never jumps. The marking opening follows the take's first opening by angle (not by
  time, which ran through a whole cycle in 0.6 s), the take ends at rest, and the summary
  eases the jaw back to its rest pose. `report.json` (`jaw_steps`) holds the largest change
  per frame outside the take, checked by the geometry test.
- The summary shot shows the head, the recorder and the panels together with an inset of the
  measured sagittal paths of the lower incisor and both condyle points (`host.Inset`). A frame
  of its final hold is the poster frame `fit_still.png`.
- A title card (title, authors, affiliation, logos; `title_card` in the storyboard) is held
  before the first frame and cross-faded into it. The same credits appear in the summary, and
  a small plate with both logos sits in the bottom right corner of every frame (white, so that
  it reads on dark pages). The corner logos fade out while the credits show them.
- `host.py` composes each frame. The render is on the left with the caption (the render fades
  out softly round it, and a close view can move it to the bottom, `title_pos`). Then come the
  few labels of the storyboard (each only while its element is introduced, thin leaders
  placed clear of the head, at most three at once), the numbered landmark dots and the path of
  the lower incisor (a line with a fading tail while the take plays). The signal panels are on
  the right: one mirrored lane per muscle, left side up and right side down on one scale, the
  rectified raw sEMG of the session file as a band with the envelope of the store on top, the
  opening angle from the optics and the IMUs, and one time cursor, faded before the motion
  shot. The panels show one key ("left side ↑ right side ↓") for all sEMG lanes, with more
  space between two muscles than between the two sides of one. The summary's inset shows the
  lower incisor (5-mm bar) and the left and right condyle points side by side on their own
  scale (1-mm bar).
- The frame check counts overlapping texts, crossing leaders and captions or labels over the
  render (`frames_report.json`). The timing, the camera keys, the labels and the encoding
  settings are in `fit_storyboard.yaml`.

## Commands

From the repository root:

```bash
export JTSMM_HEAD_ASSETS=/path/to/folder/with/the/bundle
export JTSMM_LOGOS=/path/to/tuda_logo_RGB.svg:/path/to/SIM-Logo-1320x900.svg   # optional
blender --background --factory-startup --python scripts/media/fit_scene.py -- \
    --prepare --still all --contact-sheet --samples 32       # review stills, docs/media/review/
blender --background --factory-startup --python scripts/media/fit_scene.py -- \
    --animation --samples 32       # about 45 min on a laptop GPU, writes docs/media/fit.*
software/jtsmm/.venv/bin/python -m pytest scripts/media/tests   # frames and seat check
```

- `--width PX` sets the width of the composed canvas (16:9, default 1920). The render and
  every size of the overlay, the panels, the logos and the part outlines scale with it.
- `--mp4-width`, `--webp-width` and `--still-width` set the output widths (`make fit
  WIDTH=2560 MP4_WIDTH=1920 ...`). By default fit.mp4 takes the largest of 1920, 1600 and
  1440 px whose crf (24 to 28, preset slower) fits its limit, fit.webp the largest of 1280 to
  960 px that fits at quality 72 and 8 fps, and fit_still.png the canvas width.
- `--allow-stale` reads the pinned snapshot after a change of the analysis code, as for
  `scripts/media/hero.py`. `--encode-only` encodes the rendered frames again. The `.blend`
  (`--save-blend`) and the frames stay in `build/` (git-ignored).

## See also

Up: [`scripts/media/`](../README.md). Output: [`docs/media/`](../../../docs/media/).
