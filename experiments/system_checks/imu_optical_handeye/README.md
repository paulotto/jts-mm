<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-FileCopyrightText: 2026 David Stebich
SPDX-License-Identifier: MIT
-->

# IMU–optical hand-eye calibration repeatability

The IMU sits on the marker array at an unknown angle. The hand-eye calibration measures this mounting rotation $R_{\mathrm{mount}}$
from motions that both the IMU and the cameras see. This check repeats the calibration many times on the same mounting and shows how much
the result scatters.

In normal use one calibration after every remount is enough. The method is in
[`cv02`](../../../docs/calibration_validation/cv02_imu_calibration.md). The validation study uses ten such runs
([`an14`](../../../docs/analysis/an14_system_validation.md)).

## Record the runs

Keep the IMU fixed on its array for all runs. Repeat this command, one run each:

```bash
jtsmm imu calibrate --mode record
```

Each run is stored in `~/experiments/5_2_2_imu_optical_handeye/recordings/imu_mounting_<N>_<timestamp>/`.

| File | Content |
|---|---|
| `imu_mounting.json` | $R_{\mathrm{mount}}$, number of motion pairs, fit error in degrees, run number |
| `session.h5` | camera poses and IMU orientations |
| `meta.json`, `calibration_bundle.h5`, `optical.yaml` | details of the run and the camera setup |

The run number counts up by itself, or is set with `--run N`.

## How to use

```bash
python experiments/system_checks/imu_optical_handeye/eval_handeye.py                 # stored results
python experiments/system_checks/imu_optical_handeye/eval_handeye.py --from-session  # fit again from the recordings
```

Other options are `--input`, `--out`, `--no-plot` and `--max-rms-deg` (limit of the fit error, 3°).

| Output in `~/experiments/5_2_2_imu_optical_handeye/results/` | Content |
|---|---|
| `repeatability_report.txt`, `repeatability_summary.json` | scatter of the rotation, fit errors |
| `repeatability_runs.csv` | one row per IMU and run |
| `repeatability.png` | deviation of each run from the mean |

## See also

[`experiments/`](../../README.md),
[`cv02` IMU calibration](../../../docs/calibration_validation/cv02_imu_calibration.md),
[pointer tip repeatability](../pivot_calibration_repeatability/README.md).

<!-- docs-reviewed: 2026-12-30 -->
