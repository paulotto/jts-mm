<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-FileCopyrightText: 2026 David Stebich
SPDX-License-Identifier: MIT
-->

# Pointer pivot calibration repeatability

Stability and repeatability of the pivot calibration of the pointer (CT) tip, as the scatter of
the tip offset $t_{\text{tip}}$ and the least-squares (OLS) residuals over independent
repetitions. The validation study refits ten such runs (calibration repeatability, VD27,
[an14 §11f](../../../docs/analysis/an14_system_validation.md#11f-calibration-repeatability)).

## Data

`jtsmm ct-calibrate --persist-ct-calibration` stores each run under
`session.ct_calibration_recordings_dir` (`session.persist_ct_calibration` is off by default).
The folder name starts with the experiment name (the experiment plan, else
`session.experiment.name`), for example `ct_tip_calibration_<N>`.

```text
~/experiments/5_2_1_pivot_calibration_repeatability/recordings/<slug>_<timestamp>/
  ct_tip_calibration.json
  poses.json
  meta.json
  calibration_bundle.h5   # snapshot of the optical calibration at capture time
  optical.yaml            # snapshot of the optical configuration (mounts, markers)
  frames/
```

## How to use

The scripts run from any directory. `analyze_repeatability.py` holds the default mode, and
`eval_repeatability.py` imports it from the same folder and adds the two recompute modes. The
path is relative to the repository root.

```bash
python experiments/system_checks/pivot_calibration_repeatability/eval_repeatability.py                # stored tip JSONs
python experiments/system_checks/pivot_calibration_repeatability/eval_repeatability.py --from-poses   # OLS again from poses.json
python experiments/system_checks/pivot_calibration_repeatability/eval_repeatability.py --from-frames  # re-track with the run's snapshot, then OLS
```

Options: `--input`, `--out`, `--no-plot`, `--from-poses`, `--from-frames`, `--optical-config`
(used when a run has no `optical.yaml` snapshot). `--from-frames` needs
`calibration_bundle.h5` in every run. Older runs without it can only be evaluated from the tip
JSON or with `--from-poses`.

Outputs in `~/experiments/5_2_1_pivot_calibration_repeatability/results/`:

| File | Contents |
|---|---|
| `repeatability_report.txt` | tip scatter and OLS residuals |
| `repeatability_summary.json` | the same metrics, machine-readable |
| `repeatability_runs.csv` | one row per calibration run |
| `repeatability.png` | scatter, deviation from the mean and RMS bars |

## See also

Up: [`experiments/`](../../README.md). The pointer and its calibration:
[`docs/optical/03_pose_estimation_and_output.md`](../../../docs/optical/03_pose_estimation_and_output.md).
The IMU counterpart: [`imu_optical_handeye`](../imu_optical_handeye/README.md).

<!-- docs-reviewed: 2026-12-17 -->
