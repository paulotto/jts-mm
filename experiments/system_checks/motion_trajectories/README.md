<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-FileCopyrightText: 2026 David Stebich
SPDX-License-Identifier: MIT
-->

# Motion trajectory analysis

How large are the jaw movements, and how similar are the repetitions? This check splits every motion take into cycles and compares them. The cycles are
also the input of [`inter_subject_variability`](../inter_subject_variability/README.md).

## Method

1. **Path.** The position $p$ of the jaw array relative to the head array, in mm. When a JTS result (`jaw_motion.h5`) exists, its path is used
   instead.
2. **Opening.** The distance from the rest position, $\Vert p - p_{\mathrm{rest}}\Vert$.
3. **Cycles.** Each runs from one maximum of the opening to the next and is stretched to 0 to 100 % (101 points).

| Value | Meaning |
|---|---|
| Range of motion (ROM) | size of the movement |
| RMS to the mean cycle | difference of the repetitions in mm |
| Coefficient of variation | spread of the cycle amplitudes, relative to their mean |

Missing samples inside a cycle are interpolated. Cycles with more than 10 % missing samples are kept and counted in `n_cycles_gappy`. The dataset study
uses a stricter cycle detection ([`an02`](../../../docs/analysis/an02_frames_and_kinematics.md)).

## How to use

You need the recordings and the options explained in
[Running an evaluation script](../../README.md#running-an-evaluation-script). Run from the repository root.

```bash
python experiments/system_checks/motion_trajectories/eval_motion_trajectories.py
python experiments/system_checks/motion_trajectories/eval_motion_trajectories.py --run-jts   # with JTS, slow
```

`--run-jts` never writes into the recording.

| Output in `5_4_2_motion_trajectory_analysis/results/` | Content |
|---|---|
| `trajectory_metrics.csv`, `amplitude_bars.png` | the values above |
| `cycle_overlays.png` | all cycles on top of each other |
| `cycle_xy_paths.png`, `cycle_xy_example.png` | paths in the plane of the largest movement |
| `derived/cycles_<session>.json` | cycles for the SPM check |

## See also

[`experiments/`](../../README.md), [`inter_subject_variability`](../inter_subject_variability/README.md),
[`an02` kinematics](../../../docs/analysis/an02_frames_and_kinematics.md).

<!-- docs-reviewed: 2026-12-30 -->
