<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-FileCopyrightText: 2026 David Stebich
SPDX-License-Identifier: MIT
-->

# IMU–optical hand-eye calibration repeatability

Stability and repeatability of the IMU mounting rotation $R_{\mathrm{mount}}$ over independent
repetitions with the same rigid pair of IMU and marker array. It mirrors the tip scatter and fit
residuals of [`pivot_calibration_repeatability`](../pivot_calibration_repeatability/README.md).
In operation one calibration after every remount (IMU glued again or array exchanged) is
enough. The takes here are a repetition study, not one calibration per participant.

The validation study refits ten such runs with the current fit code (calibration
repeatability, VD27,
[an14 §11f](../../../docs/analysis/an14_system_validation.md#11f-calibration-repeatability)).

## Data

`jtsmm imu calibrate --mode record` stores each run under
`session.imu_calibration_recordings_dir` (`session.persist_imu_calibration` is on by default).
The run index is `--run N`, else the number of stored runs plus one.

```text
~/experiments/5_2_2_imu_optical_handeye/recordings/imu_mounting_<N>_<timestamp>/
  imu_mounting.json       # R_mount, n_pairs, rms_deg, run
  session.h5              # optical poses and IMU quaternions (for --from-session)
  meta.json
  calibration_bundle.h5   # snapshot of the optical calibration, when available
  optical.yaml            # snapshot of the optical configuration, when available
```

## How to use

The scripts run from any directory. `eval_repeatability.py` is an alias of `eval_handeye.py`,
named as in the pivot folder. The path is relative to the repository root.

```bash
python experiments/system_checks/imu_optical_handeye/eval_handeye.py                 # stored imu_mounting.json
python experiments/system_checks/imu_optical_handeye/eval_handeye.py --from-session  # Park–Martin fit again on session.h5
```

Options: `--input` (default `~/experiments/5_2_2_imu_optical_handeye/recordings`), `--out`,
`--no-plot`, `--from-session`, `--max-rms-deg` (default `jtsmm.imu.mounting.MAX_RMS_DEG`, 3°).

Outputs in `~/experiments/5_2_2_imu_optical_handeye/results/`:

| File | Contents |
|---|---|
| `repeatability_report.txt` | scatter of $R_{\mathrm{mount}}$ and fit residuals |
| `repeatability_summary.json` | the same metrics, machine-readable |
| `repeatability_runs.csv` | one row per IMU slot and run |
| `repeatability.png` | rotation-vector scatter and bars per slot (deviation from the mean, RMS) |

## See also

Up: [`experiments/`](../../README.md). Mounting calibration:
[`cv02 §6`](../../../docs/calibration_validation/cv02_imu_calibration.md#6-mounting-transform-rotation-now-translation-later).
Use of the stored mountings:
[`imu_only_motion_quality`](../imu_only_motion_quality/README.md).

<!-- docs-reviewed: 2026-12-17 -->
