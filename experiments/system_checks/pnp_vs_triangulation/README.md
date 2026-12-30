<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-FileCopyrightText: 2026 David Stebich
SPDX-License-Identifier: MIT
-->

# Precision and trueness (two-marker array on a ladder)

How precisely and how truly the camera rig localizes a two-marker array, with single-camera PnP
against two-camera triangulation. Precision is the spread of a static pose about its own mean.
Trueness is how closely the reconstructed slot spacing matches a hand-measured ladder. The
validation study repeats the comparison on its ladder takes
([an14 §11h](../../../docs/analysis/an14_system_validation.md#11h-single-camera-against-stereo-the-ladder-scale-error)).

## Setup

- **Array.** A rigid body of two tags (ids 35 and 41), its own body `eval_array` in
  `optical.yaml` (`markers.rigid_bodies`, `id_ranges`, `mounts_T_body_tag`). `study.yaml` names
  it in `array_body`. The head array is not used.
- **Ladder.** The array plugs into slots at hand-measured distances. `study.yaml` lists them
  in `ladder.slots` as `section` (the experiment-plan phase, `d000` to `d200`) and `mm`. The
  shipped `mm` values are the nominal 0 to 200 mm in 20 mm steps. Replace them with the ruler
  values before evaluating trueness.
- **World frame.** Camera cam0, with +x right, +y down and +z in depth.

Recordings are made with `optical track --persist-frames` into
`~/experiments/5_1_1_pnp_vs_triangulation/recordings/`, with the `experiment:` block of
`optical.yaml` set as below. The leaf name carries `experiment.name` and the condition, which
`--condition` overrides.

## Precision

Hold the array still at near, mid and far. The metric is $r_{\text{mean}} \pm \sigma_r$ of the
array pose about its temporal mean over the first `precision.window_s` seconds of the take (10 s
in `study.yaml`, 30 s when the key is missing).

```yaml
experiment: {name: precision_test_1, folder: 5_1_1_pnp_vs_triangulation, condition: near, use_experiment_plan: false}
```

```bash
optical track --persist-frames --condition near   # then mid and far
```

## Trueness

One recording per ladder slot. Each take walks an experiment plan whose measurement section is
that slot. Landmark phases ahead of the section are ignored, and the scored window is the first
400 frames (10 s) of the section. Place the ladder once lateral to the camera (along depth,
world z) and once frontal (left to right, world x), and repeat each placement at near, mid and
far. The condition is `{near|mid|far}_{lateral|frontal}_{slot}`, for example
`near_lateral_d40`. The slot token may be the section name or the distance (`d040`, `d40`,
`40mm`). The experiment name must contain `trueness`.

```yaml
experiment: {name: trueness_test_1, folder: 5_1_1_pnp_vs_triangulation, condition: near_lateral_d40, use_experiment_plan: true, phases: [d040]}
```

```bash
optical track --persist-frames --condition near_lateral_d40   # each slot, range and orientation
```

Set `phases` to the slot being recorded so that the section name matches `study.yaml`.

The ladder does not have to lie on a camera axis. Within one range and orientation, the slot
positions are fitted to a straight line whose parameter is the hand-measured distance in mm.
The tilt of that line is free, so a crooked setup does not become error. The residual in world
x, y and z is plotted per axis. Separately, the distance from the reference slot
(`ladder.reference_mm`) is compared with `||position − reference position||`. Ranges are not
compared with each other.

## How to use

Run from any directory with the venv that has `software/optical` installed. `array_pose.py` is
found next to the scripts. Leaves are read with `optical.evaluation.recordings` and replayed
with `optical.tracking.tracker.load_tracker_for_recording` with the calibration and
configuration snapshots of each leaf. The paths are relative to the repository root.

```bash
python experiments/system_checks/pnp_vs_triangulation/eval_precision.py   # latest precision leaf per range
python experiments/system_checks/pnp_vs_triangulation/eval_trueness.py    # every trueness leaf, one per slot
python experiments/system_checks/pnp_vs_triangulation/eval_accuracy.py    # combines both reports
```

`--recordings` (precision and trueness) and `--output` override the defaults. `eval_accuracy.py`
reads the two reports from `--precision` and `--trueness` and writes its plots to `--plot-dir`.
Outputs in `~/experiments/5_1_1_pnp_vs_triangulation/results/`:

| File | Contents |
|---|---|
| `precision.json`, `precision_axes.png` | radial $r_{\text{mean}} \pm \sigma_r$, rotation, σ per world axis |
| `trueness.json` | error per slot in x, y and z, both orientations, near, mid and far |
| `trueness_lateral.png`, `trueness_frontal.png` | rows near, mid, far, columns x, y, z. Error bars are the σ within the section. |
| `accuracy.json`, `accuracy_<orientation>.png` | accuracy per axis, $\sqrt{\text{trueness}^2 + \text{precision}^2}$ for one frame |

Each leaf stores `session.h5`, `meta.json`, `frames/` and snapshots of `calibration_bundle.h5`
and `optical.yaml`. Trueness leaves also store `*_jts_config.json` (the frame interval of the
section).

## See also

Up: [`experiments/`](../../README.md). Next:
[`marker_size_tradeoff`](../marker_size_tradeoff/README.md). Pose methods:
[`docs/optical/03_pose_estimation_and_output.md`](../../../docs/optical/03_pose_estimation_and_output.md).

<!-- docs-reviewed: 2026-12-17 -->
