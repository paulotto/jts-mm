<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-FileCopyrightText: 2026 David Stebich
SPDX-License-Identifier: MIT
-->

# IMU-only motion estimation quality

What the two IMUs alone give for position and orientation, scored against the optics. The
camera-free analysis of the dataset study is in
[an04 §7](../../../docs/analysis/an04_imu_processing.md#7-camera-free-jaw-pose-exploratory).

## Method

In the code the IMU slots and poses carry the short names of the arrays, `cra` for the head
array (cranial reference array) and `mta` for the jaw array (mandibular tracking array, see the
[naming table](../../../docs/README.md#naming-and-the-hardware-stack)). When both IMU slots are
recorded, as in every session of the dataset study, the script compares the jaw IMU relative
to the head IMU, `q_rel = conj(q_cra) ⊗ q_mta` (`jtsmm.imu.kinematics.relative_quaternion`),
with the optical jaw pose relative to the head. A take with only the head IMU (`imu_mta` empty,
as in early test recordings) is scored as head-IMU acceleration and orientation against the
head-array pose `pose_cra`.

The mounting rotation `R_mount` of each IMU comes from the newest `imu_mounting.json` of the
[hand-eye calibration runs](../imu_optical_handeye/README.md), found with
`jtsmm.imu.persist.discover_runs` and `load_run` under `--mounting-dir`. The default is
`session.imu_calibration_recordings_dir` of the jtsmm configuration, else
`~/experiments/5_2_2_imu_optical_handeye/recordings`. A run that missed the 3° acceptance
(`jtsmm.imu.mounting.MAX_RMS_DEG`) is still used, because it is the calibration the rig had. The CSV columns `R_mount_mta` and
`R_mount_cra` say whether a calibration was found, and `provenance.json` names the file.

### Position (naive)

Trapezoidal double integration of the linear acceleration, without
zero-velocity updates (ZUPT) or resets. The recorded `accel` includes gravity, which is removed
with the game-rotation-vector orientation
(`jtsmm.imu.gravity_lin_accel.linear_accel_from_raw`). Only displacement magnitudes are compared,
because the IMU world and the optical world need not share a heading. The error is

$$
e(t)=\bigl|\,\|p_{\mathrm{IMU}}(t)-p_{\mathrm{IMU}}(t_0)\|-\|p_{\mathrm{opt}}(t)-p_{\mathrm{opt}}(t_0)\|\,\bigr|
$$

The same difference is taken over windows of 0.5, 1 and 2 s, and $e\approx c\,t^{2}$ is fitted on
the `open_close` phase (the whole take when that phase is missing).

### Orientation

The game rotation vector has no common heading with the optics, so the metric is
the geodesic angle between the changes since $t_0$, after the hand-eye `R_mount`. Constant frame
and heading offsets drop out.

$$
q_{\Delta}(t)=\overline{q(t_0)}\otimes q(t)
\qquad
\theta(t)=\angle\!\bigl(q_{\Delta,\mathrm{IMU}}(t),\,q_{\Delta,\mathrm{opt}}(t)\bigr)
$$

### Plot

`imu_only_*.png` has four panels. The top row shows the first 8 s with IMU and optics on
top of each other, position as $|p-p_0|$ in mm and orientation as $|\Delta R|$ since $t_0$ with
the geodesic error dashed. The bottom row shows the whole take. The optical position stays
centimetre-sized while the IMU position runs away, and the orientation error grows more
slowly than the position error.

## How to use

Shared conventions (data paths, `--subject`, `--out-dir`, provenance) are in
[Running an evaluation script](../../README.md#running-an-evaluation-script). The path is
relative to the repository root.

```bash
python experiments/system_checks/imu_only_motion_quality/eval_imu_only.py --subject s01 --mounting-dir /path/to/recordings
```

Outputs in `5_4_4_imu_only_motion_quality/results/` below the results root
(`$BIOMECH_RESULTS_DIR`, else `~/experiments`): `imu_only_metrics.csv` (with
`pos_err_{1,2,5}s_m` and `orient_rms_{5,10}s_deg`), `imu_only_*.png`, and one NPZ per take
under `derived/`.

## See also

Up: [`experiments/`](../../README.md). IMU processing:
[`an04_imu_processing.md`](../../../docs/analysis/an04_imu_processing.md) and
[`s05`](../../../docs/software/s05_imu_processing.md). Mounting calibration:
[`cv02 §6`](../../../docs/calibration_validation/cv02_imu_calibration.md#6-mounting-transform-rotation-now-translation-later).

<!-- docs-reviewed: 2026-12-17 -->
