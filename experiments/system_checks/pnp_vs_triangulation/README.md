<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-FileCopyrightText: 2026 David Stebich
SPDX-License-Identifier: MIT
-->

# Precision and trueness (two-marker array on a ladder)

How exact are the camera positions, and are two cameras better than one? This check measures an array with two tags at known places and compares both
methods, PnP with one camera and triangulation with two
([`opt03`](../../../docs/optical/03_pose_estimation_and_output.md)).

- **Precision** is the scatter of a pose while the array stands still.
- **Trueness** is the error of a measured distance against a known distance.
- **Accuracy** joins both for one frame, $\sqrt{\text{trueness}^2 + \text{precision}^2}$.

A result can be precise and still wrong, for example when all distances are 1 % too long. That is why both are measured. The validation study repeats the
comparison ([`an14`](../../../docs/analysis/an14_system_validation.md)).

## What you need

- calibrated cameras and the connected HAT
- the bench array with tags 35 and 41 (`eval_array` in `optical.yaml`)
- the ladder, a plate with slots every 20 mm from 0 to 200 mm
- a ruler or calliper

Measure the real distance of every slot and enter it as `mm` in `study.yaml`. The file ships with nominal values.

## 1. Record the precision takes

1. Set the experiment in `software/optical/etc/optical.yaml`.

   ```yaml
   experiment: {name: precision_test_1, folder: 5_1_1_pnp_vs_triangulation, condition: near, use_experiment_plan: false}
   ```

2. Fix the array near the cameras and record. Repeat with `mid` and `far`.

   ```bash
   optical track --persist-frames --condition near
   ```

The first 10 s are evaluated (`precision.window_s`).

## 2. Record the trueness takes

Each slot is one recording. The condition is `<distance>_<orientation>_<slot>`, for example `near_lateral_d40`.

1. Place the ladder along the viewing direction (`lateral`).
2. Put the array into a slot and set the experiment with this slot as its only phase. The name must contain `trueness`.

   ```yaml
   experiment: {name: trueness_test_1, folder: 5_1_1_pnp_vs_triangulation, condition: near_lateral_d40, use_experiment_plan: true, phases: [d040]}
   ```

3. Record.

   ```bash
   optical track --persist-frames --condition near_lateral_d40
   ```

4. Repeat for every slot, then for `mid` and `far`.
5. Turn the ladder from left to right in the image (`frontal`) and repeat everything.

The ladder may stand at a slight angle. The evaluation fits a straight line through the slots and measures the error against it. The first 400 frames (10 s)
of each phase are used.

## 3. Evaluate

You need a Python environment with `software/optical`. Run from the repository root.

```bash
python experiments/system_checks/pnp_vs_triangulation/eval_precision.py
python experiments/system_checks/pnp_vs_triangulation/eval_trueness.py
python experiments/system_checks/pnp_vs_triangulation/eval_accuracy.py    # joins both results
```

| Output in `~/experiments/5_1_1_pnp_vs_triangulation/results/` | Content |
|---|---|
| `precision.json`, `precision_axes.png` | scatter of position and rotation, per axis |
| `trueness.json` | error per slot, axis, orientation and distance |
| `trueness_lateral.png`, `trueness_frontal.png` | the same as plots, bars show the scatter |
| `accuracy.json`, `accuracy_<orientation>.png` | accuracy per axis |

The axes are those of camera `cam0`, x to the right, y down, z away from the camera. The recordings are read from
`~/experiments/5_1_1_pnp_vs_triangulation/recordings/`, or from `--recordings`. Each one is evaluated with the camera calibration stored in it.

## See also

[`experiments/`](../../README.md), [`marker_size_tradeoff`](../marker_size_tradeoff/README.md),
[`opt03` pose estimation](../../../docs/optical/03_pose_estimation_and_output.md).

<!-- docs-reviewed: 2026-12-30 -->
