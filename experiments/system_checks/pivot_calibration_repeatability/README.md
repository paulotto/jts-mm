<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-FileCopyrightText: 2026 David Stebich
SPDX-License-Identifier: MIT
-->

# Pointer pivot calibration repeatability

The cameras see the tags of the pointer, not its tip. The pivot calibration finds the tip. The pointer is turned about its fixed tip, and the only
point that does not move is the tip. This check repeats the calibration and shows how much the tip position $t_{\text{tip}}$ scatters.

The validation study uses ten such runs ([`an14`](../../../docs/analysis/an14_system_validation.md)).

## Record the runs

You need the calibrated cameras, the connected HAT, the pointer and the printed
[pivot cup](../../../hardware/mechanical/README.md). Follow the
[steps of the pivot calibration](../../../software/jtsmm/README.md#ct-tip-pivot-calibration) and repeat this command, one run each:

```bash
jtsmm ct-calibrate --persist-ct-calibration
```

Each run is stored in `~/experiments/5_2_1_pivot_calibration_repeatability/recordings/<name>_<timestamp>/`.

| File | Content |
|---|---|
| `ct_tip_calibration.json` | tip position |
| `poses.json` | poses of the pointer during the calibration |
| `frames/`, `calibration_bundle.h5`, `optical.yaml`, `meta.json` | images, camera calibration and configuration of the run |

## How to use

```bash
python experiments/system_checks/pivot_calibration_repeatability/eval_repeatability.py                # stored tips
python experiments/system_checks/pivot_calibration_repeatability/eval_repeatability.py --from-poses   # fit again from the poses
python experiments/system_checks/pivot_calibration_repeatability/eval_repeatability.py --from-frames  # find the tags again, then fit
```

`--from-frames` needs `calibration_bundle.h5` in every run. Other options are `--input`, `--out`, `--no-plot` and `--optical-config` (for runs without their
own `optical.yaml`).

| Output in `~/experiments/5_2_1_pivot_calibration_repeatability/results/` | Content |
|---|---|
| `repeatability_report.txt`, `repeatability_summary.json` | scatter of the tip, errors of the least-squares fit |
| `repeatability_runs.csv` | one row per run |
| `repeatability.png` | deviation of each run from the mean |

## See also

[`experiments/`](../../README.md),
[`opt03` pose estimation](../../../docs/optical/03_pose_estimation_and_output.md),
[IMU mounting repeatability](../imu_optical_handeye/README.md).

<!-- docs-reviewed: 2026-12-30 -->
