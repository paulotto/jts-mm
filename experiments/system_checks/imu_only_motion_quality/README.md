<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-FileCopyrightText: 2026 David Stebich
SPDX-License-Identifier: MIT
-->

# IMU-only motion estimation quality

How far do the two IMUs get without the cameras? This check compares the orientation and the position from the IMUs alone
with the camera result. The orientation drifts slowly. The position is lost within seconds. The better method of the dataset
study is in [`an04`](../../../docs/analysis/an04_imu_processing.md).

## Method

The jaw IMU is compared relative to the head IMU, and the jaw array relative to the head array. A take with only the head IMU
is scored for the head.

The rotation between each IMU and its array comes from the newest
[hand-eye calibration](../imu_optical_handeye/README.md). A calibration that missed its 3° limit is still used. The columns
`R_mount_mta` (jaw) and `R_mount_cra` (head) say whether one was found.

### Position

**Idea.** Acceleration summed over time gives speed, and speed summed over time gives position. Every small error is summed
twice as well, so the position error grows with the square of time. This check does it without any correction, to show the size
of the problem.

Gravity is removed first with the orientation of the IMU. The two systems do not share a compass direction, so only distances
from the start are compared.

```math
e(t)=\bigl|\,\|p_{\mathrm{IMU}}(t)-p_{\mathrm{IMU}}(t_0)\|-\|p_{\mathrm{opt}}(t)-p_{\mathrm{opt}}(t_0)\|\,\bigr|
```

Here $p$ is the position and $t_0$ the start. The same error is taken over windows of 0.5, 1 and 2 s. A curve $e\approx c\thinspace t^{2}$ is
fitted to the open and close task.

### Orientation

**Idea.** Both systems tell how far the jaw has turned since the start. The error is the angle between these two rotations. Constant
offsets drop out.

```math
q_{\Delta}(t)=\overline{q(t_0)}\otimes q(t)
\qquad
\theta(t)=\angle\!\bigl(q_{\Delta,\mathrm{IMU}}(t),\,q_{\Delta,\mathrm{opt}}(t)\bigr)
```

Here $q$ is the orientation as a quaternion, $\overline{q}$ its inverse and $\theta$ the error angle.

## How to use

You need the recordings and the options explained in
[Running an evaluation script](../../README.md#running-an-evaluation-script). Run from the repository root.

```bash
python experiments/system_checks/imu_only_motion_quality/eval_imu_only.py --subject s01 --mounting-dir /path/to/recordings
```

`--mounting-dir` holds the hand-eye runs. Without it the folder of the recorder configuration is used, else
`~/experiments/5_2_2_imu_optical_handeye/recordings`.

| Output in `5_4_4_imu_only_motion_quality/results/` | Content |
|---|---|
| `imu_only_*.png` | position and orientation, first 8 s above, whole take below |
| `imu_only_metrics.csv` | position error after 1, 2 and 5 s in m, orientation error over 5 and 10 s in degrees |
| `derived/` | time series, one NPZ file per take |

## See also

[`experiments/`](../../README.md), [`an04` IMU processing](../../../docs/analysis/an04_imu_processing.md),
[`s05` IMU processing in the recorder](../../../docs/software/s05_imu_processing.md),
[`cv02` IMU calibration](../../../docs/calibration_validation/cv02_imu_calibration.md).

<!-- docs-reviewed: 2026-12-30 -->
