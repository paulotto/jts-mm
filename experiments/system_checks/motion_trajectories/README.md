<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-FileCopyrightText: 2026 David Stebich
SPDX-License-Identifier: MIT
-->

# Motion trajectory analysis

Movement amplitude and repetition-to-repetition consistency from the kinematics of every
motion take. The cycles it writes are the input of
[`inter_subject_variability`](../inter_subject_variability/README.md).

## Method

The trajectory is taken from the first source that exists.

1. `jaw_motion.h5` of the JTS analysis next to the session, or under
   `<out-dir>/derived/<session>/` after `--run-jts`. `--run-jts` runs
   `jtsmm.tools.run_jts_analysis` with the same Python (`sys.executable`) and never writes into
   the raw take (no `--append-session`).
2. Else the optical relative pose, the origin of the jaw array in the head-array frame,
   `R_craᵀ (t_mta − t_cra)` in mm. The suffixes are the short names of the arrays in the code,
   `cra` for the head array (cranial reference array) and `mta` for the jaw array (mandibular
   tracking array, see the [naming table](../../../docs/README.md#naming-and-the-hardware-stack)).

The opening is `‖p − p_rest‖` (`biomech.kinematics.traces`). Cycles run from peak to peak
(`biomech.kinematics.peak_cycles.peak_to_peak_cycles`). This simpler definition of the earlier
evaluation is kept for comparability. The dataset study detects cycles with
`biomech.kinematics.cycles.detect` instead
([an02 §4](../../../docs/analysis/an02_frames_and_kinematics.md#4-cycles-and-clinical-metrics-kinematicscyclespy-clinicalpy)).
Each cycle is time-normalized to 0 to 100 % (101 samples, `cycles.time_normalize`). Metrics are
the range of motion (ROM), the RMS of the cycles against the mean cycle and the coefficient of
variation of the cycle amplitudes.

Gaps (NaN) are bridged linearly for the peak search, and a peak inside a gap does not count. The
time normalization interpolates over inner gaps. `n_cycles_gappy` (CSV) and `cycle_nan_frac`
(JSON) mark cycles with more than 10 % missing samples instead of discarding them.

## How to use

Shared conventions (data paths, `--subject`, `--out-dir`, provenance) are in
[Running an evaluation script](../../README.md#running-an-evaluation-script). The path is
relative to the repository root.

```bash
python experiments/system_checks/motion_trajectories/eval_motion_trajectories.py
python experiments/system_checks/motion_trajectories/eval_motion_trajectories.py --run-jts   # slow
```

Outputs in `5_4_2_motion_trajectory_analysis/results/` below the results root
(`$BIOMECH_RESULTS_DIR`, else `~/experiments`):

- `trajectory_metrics.csv`, `amplitude_bars.png`, `cycle_overlays.png`
- `cycle_xy_paths.png` (2D path with coloured cycles, in the plane of the two axes with the
  largest ROM) and `cycle_xy_example.png` (one session, 2 × 2 panels)
- `derived/cycles_<session>.json`, the input of `inter_subject_variability`

## See also

Up: [`experiments/`](../../README.md). Next:
[`inter_subject_variability`](../inter_subject_variability/README.md). Kinematics of the
dataset study: [`an02_frames_and_kinematics.md`](../../../docs/analysis/an02_frames_and_kinematics.md).

<!-- docs-reviewed: 2026-12-17 -->
