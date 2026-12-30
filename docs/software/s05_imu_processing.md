<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-FileCopyrightText: 2026 David Stebich
SPDX-License-Identifier: CC-BY-4.0
-->

# s05 — IMU processing

What the Pi records from the two BNO085 inertial measurement units (IMUs), how it is stored and
time-stamped, which calibration is applied, and what is computed from it live and offline. Read
it before you change the IMU reports, the record layout or code that reads `/imu_*`. The
analysis methods (opening angle, camera-free pose) are in
[`an04`](../analysis/an04_imu_processing.md), the hardware in [`h04`](../hardware/h04_imu_subsystem.md).

## At a glance

| Item | As recorded |
|------|-------------|
| IMUs | one on the jaw array (MTA, slot `imu_mta`, I2C0), one on the head array (CRA, slot `imu_cra`, I2C1) |
| Preset | `kinematics_accel` (template default) |
| Orientation | game rotation vector, 390 Hz requested (delivered rate in the recordings, `\numAcqImuQuatDelivered`, in [`an04`](../analysis/an04_imu_processing.md) §1) |
| Acceleration | raw accelerometer with gravity, 250 Hz requested (about 245 Hz delivered in the recordings, [`an04`](../analysis/an04_imu_processing.md) §1) |
| Off | gyroscope, magnetometer, linear acceleration |
| Time stamp | sample time on the master clock, back-dated by the firmware (§1) |
| Calibration | mounting rotation from a hand-eye fit, and the BNO085 on-chip dynamic calibration (§2) |
| Live on the Pi | storage and the relative orientation in the viewer |
| Offline | orientation fusion with the optical poses and position bridging (§5, §6) |

## 1. Inputs

Each IMU slot has its own set of reports, each at its own rate, set under
`mcu.imu_mta.reports` and `mcu.imu_cra.reports`
([`s08`](s08_runtime_configuration.md)). A preset (`profile`) fills the set. An explicit
`reports` map wins over the preset.

| Stream | Report (`reports` key) | Rate in `kinematics_accel` | Wire payload | Host units |
|--------|------------------------|----------------------------|--------------|------------|
| `quat` | `game_rotation_vector` | 390 Hz | `QUAT` 18 B `[report_id:u8][w,x,y,z:f32][acc:u8]` | quaternion (w, x, y, z) |
| `accel` | `accelerometer` | 250 Hz | `RAW` 8 B `[sensor_id:u8][x,y,z:int16][acc:u8]`, `sensor_id` 0x01 | m/s² (Q8), gravity included |
| `linear_accel` | `linear_acceleration` | off (250 Hz in `kinematics_default`) | `LIN_ACCEL` 13 B `[x,y,z:f32][acc:u8]` | m/s² |
| `gyro` | `gyroscope` | off | `RAW` 8 B, `sensor_id` 0x02 | rad/s (Q9) |
| `mag` | `magnetometer` | off | `RAW` 8 B, `sensor_id` 0x03 | µT (Q4) |

- **Payloads.** The trailing `acc` byte is optional. Hosts also accept the older lengths
  17, 7 and 12 B without it. Layouts: `firmware/jtsmm/include/jtsmm/records.h`.
- **Units.** Accelerometer, gyroscope and magnetometer travel as int16 fixed-point counts
  and are converted to SI units when they are written
  ([`jtsmm/imu/units.py`](../../software/jtsmm/jtsmm/imu/units.py)). Quaternions and linear
  acceleration travel as float32.
- **Rates.** The BNO085 schedules its reports itself. With the accelerometer at 250 Hz, any
  orientation request from 250 to 400 Hz gives 352 to 359 Hz on the bench, with mixed 2.5 and 5 ms intervals.
  A request of 200 Hz gives a uniform 200 Hz
  ([`h05`](../hardware/h05_microcontroller_firmware.md) §12.1). The acceleration report is
  requested at 250 Hz, because at 200 Hz it fits the fusion schedule badly and drops to about
  120 Hz.
  Adding the gyroscope at 400 Hz throttles all three reports (about 331, 331 and 79 Hz). The
  delivered rates of a preset are measured with `jtsmm doctor imu-rates --preset <name>`.
  Details: [`h04`](../hardware/h04_imu_subsystem.md) §6.3.

**Storage.** Each report gets its own dataset, time vector and accuracy vector in `/imu_mta` and
`/imu_cra` of `session.h5`, only when it is enabled. The full layout is in
[`s02` §8.1](s02_data_pipeline.md#81-top-level-layout).

`<stream>_accuracy` is the BNO085 calibration status of each sample, 0 unreliable, 1 low,
2 medium, 3 high, 255 when the record carried no status byte (older firmware). The reader
exposes it as `Vec3Stream.accuracy` and `ImuKinematicsStream.quat_accuracy`
([`session_reader.py`](../../software/jtsmm/jtsmm/io/session_reader.py)).

**Time stamps.** `t_master_us` of an IMU sample is the BNO085's own estimate of when the sample
was taken, on the master clock. The firmware latches the falling edge of the INT line and
back-dates each report of a packet with the SH-2 time stamp fields, so every report has its own
time, never later than the edge. Firmware before 2026-09 stamped the read time instead, late by the
sensor's sample-to-INT delay plus the poll latency, with up to about 1 ms jitter. In the
`emg_drdy_divisor` mode of `mcu.imu_*.sync.mode`
([`s08`](s08_runtime_configuration.md#mcuimu_mta--mcuimu_cra)) the read time is kept. Details:
[`h04`](../hardware/h04_imu_subsystem.md) §6.2. Up to about 0.6 % of the orientation intervals
step backwards, mostly from the BNO085's own report timing.
`jtsmm.imu.batch.sanitize_stream` sorts each stream and drops repeated stamps before analysis
([`h05`](../hardware/h05_microcontroller_firmware.md) §12.1).

## 2. Calibration

Two calibrations are in use ([`cv02`](../calibration_validation/cv02_imu_calibration.md)):

- **Mounting rotation** of each IMU on its array, fitted against the optical poses (§3). It is
  stored as `/calibration/imu_mta/mounting_transform` and
  `/calibration/imu_cra/mounting_transform` (4 × 4, float64, translation zero) and embedded
  into every session from `session.imu_mounting_calibration`
  (`software/jtsmm/etc/imu_mounting_calibration.json`). That file is not in the repository. The
  first accepted fit of `jtsmm imu calibrate` creates it, and every later fit replaces it.
  *(Shortened in the public version: recording dates are not published.)*
- **BNO085 on-chip dynamic calibration** of accelerometer, gyroscope and magnetometer. It was on
  in every recording of the dataset (`mcu.imu_*.dynamic_calibration`,
  [`cv02`](../calibration_validation/cv02_imu_calibration.md) §7).

No gyroscope bias, accelerometer bias or scale, or magnetometer fit is computed on the Pi
(cv02 §2 to §4).

## 3. Mounting transform

The IMU chip sits on the array at an unknown rotation. The rotation `R_mount` (array body ←
chip) maps chip vectors into the body frame, `v_body = R_mount v_chip`. With the fusion output
`q_chip` (IMU world ← chip), the body orientation is `q_body = q_chip ⊗ conj(q(R_mount))`, that
is `R_body = R_chip R_mountᵀ`. An acceleration stays a chip-frame vector, `a_world = R_chip a_chip`.

`jtsmm imu calibrate --mode record` records figure-eights of each array in front of the cameras
(`imu_mount_mta`, `imu_mount_cra`, tags tracked, sEMG off). `--mode fit` solves `AX = XB` with
the Park–Martin method on relative optical and IMU rotations, after a quality and rate gate and a
farthest-point selection of 40 poses on SO(3). The report prints the 3-axis coverage after the
fit. Procedure and acceptance: [`cv02`](../calibration_validation/cv02_imu_calibration.md) §6.

The lever arm `r` (IMU position on the array) is not part of the stored transform. The analysis
estimates it offline from the same mounting sessions
([`biomech/imu/lever.py`](../../software/biomech/biomech/imu/lever.py)). Do not fold `r` into a
joint 6-DoF hand-eye fit on IMU "poses", because the IMU measures no position.

### 3.1 Gravity removal (`kinematics_accel`)

`kinematics_accel` records the accelerometer with gravity instead of the BNO085's
`linear_accel`. The chip removes gravity with its own tilt estimate, so a tilt error δ leaves
`g sin δ` in the result, about 0.43 m/s² for the 2.5° of the data sheet (dynamic). With the raw
signal the analysis chooses the orientation.

| Where | Orientation used for gravity |
|-------|------------------------------|
| Analysis of the dataset ([`an04`](../analysis/an04_imu_processing.md) §5, §7.10) | each IMU's own game rotation vector, gravity removed per IMU in its own world |
| Position bridging ([`jtsmm/imu/position.py`](../../software/jtsmm/jtsmm/imu/position.py), §6) | the chip's own orientation. The slow part of the tilt error goes into the bias state |
| Lever-arm fit ([`biomech/imu/lever.py`](../../software/biomech/biomech/imu/lever.py)) | the optical body orientation, with gravity in the camera frame and an accelerometer bias fitted by least squares |

Removing gravity with the optical orientation `R_WM` (world ← marker) and `R_MS` (marker ← chip,
§3) follows

```text
a_W(t) = R_WM(t) R_MS (f_S(t) − b) − g û_W
```

with the specific force `f_S`, the bias `b` and the unknown up direction `û_W` in the camera
frame. Three points matter:

1. **Timing.** The stored optical time is the exposure-start edge of the trigger. The pose
   belongs to the middle of the exposure, so take the optical sample 6 ms (half of the 12 ms
   exposure) after the stored time. A 6 ms offset at 2 rad/s leaks about 0.12 m/s².
2. **Bias and up direction.** Jaw motion is bounded, so the mean of `a_W` over 10 to 30 s is
   close to zero, and normal takes estimate `û_W` and `b`. Reversal points are not still
   samples, because the acceleration peaks there.
3. **Quality.** Samples with `accel_accuracy < 2` or without a valid optical pose are dropped.

The part of `b` that normal takes cannot separate from gravity matters little. A bias only
causes an error through rotation, about `|b| · 2 sin(Δθ/2)` for an orientation range Δθ, so
about 0.4 |b| for 25° of mandible rotation and close to 0 for the head.

## 4. Relative mandible-to-head orientation

The orientation of the mandible in the head frame is

```text
q_rel = conj(q_cra) ⊗ q_mta
```

(Hamilton product, w first). The live viewer computes it from the latest quaternion of each IMU
([`jtsmm/imu/kinematics.py`](../../software/jtsmm/jtsmm/imu/kinematics.py)), together with a
short-term translation estimate by double integration with a zero-velocity update (ZUPT). That
translation drifts and is only a visual aid. Nothing derived is written to `session.h5`.

The game rotation vector uses no magnetometer, so each IMU has its own heading. Their worlds
differ by a rotation about the vertical that can drift. The analysis handles this offline
([`an04`](../analysis/an04_imu_processing.md) §7).

## 5. Drift correction against the optical pose

Not done live. Offline,
[`jtsmm/imu/fusion.py`](../../software/jtsmm/jtsmm/imu/fusion.py) fuses the IMU orientation
with the optical poses for the validation study. There are two filters, a complementary filter
on SO(3) (F1) and an error-state Kalman filter with a smoother (F2). Their calibration (IMU
world to camera, mounting, drift rate, lag) is fitted on the JTS-MM optical data only. Rules and
results:
[`an14`](../analysis/an14_system_validation.md) §9.

## 6. IMU bridging of optical dropouts

Not done live. Offline,
[`jtsmm/imu/position.py`](../../software/jtsmm/jtsmm/imu/position.py) carries the position
through optical dropouts with the raw accelerometer. It removes gravity with the chip's
orientation (§3.1), rotates into the camera frame with the fusion calibration and runs a Kalman
filter on position, velocity and bias with a Rauch–Tung–Striebel smoother, so both ends of a gap
constrain the bridge. There is no ZUPT, and the lever arm is not modelled.
Results: [`an14`](../analysis/an14_system_validation.md) §9.3.

## 7. Output

Nothing derived from the IMUs is written to `session.h5`. The optical poses in `/optical` come
from the camera pipeline ([`s03`](s03_camera_pipeline.md)), the IMU rows stay as recorded.

## 8. Online and offline

Live on the Pi: decoding, storage and the viewer estimate of §4. Everything else (mounting fit,
fusion, bridging, the analysis of [`an04`](../analysis/an04_imu_processing.md)) runs offline on
the stored session.

## 9. Validation

The IMU orientation and the fusion are validated against the optical system in
[`an14`](../analysis/an14_system_validation.md) §9, the time stamps and rates in
[`h05`](../hardware/h05_microcontroller_firmware.md) §12.

## 10. ROS 2 mapping (not implemented)

There is no ROS 2 bridge and no ROS code in the repository.

## 11. Failure modes

| Symptom | Likely cause | What to do |
|---------|--------------|------------|
| Quaternion frozen or stream stops | BNO085 reset or SHTP stall | the firmware counts resets (`reset_count`) and re-enables the reports. If it persists, check the cable and replace the breakout |
| Quaternion sign flips | `q` and `−q` are the same rotation | `jtsmm.imu.batch.quat_continuous` keeps consecutive samples in one hemisphere |
| Constant rotation between IMU and optics | IMU re-glued without a new mounting fit | repeat §3 |
| Backward time stamps | BNO085 report timing (§1) | expected up to about 0.6 %. The integrity check reports the share |
| Heading drift | game rotation vector without magnetometer | expected. Offline fusion (§5) or the analysis of [`an04`](../analysis/an04_imu_processing.md) |

## 12. Not implemented

- Live drift correction, live IMU bridging and a fused pose dataset in `session.h5`.
- Gyroscope bias, accelerometer scale and magnetometer calibration on the Pi.
- A ROS 2 bridge (§10).

## See also

[`h04` IMU subsystem](../hardware/h04_imu_subsystem.md),
[`cv02` IMU calibration](../calibration_validation/cv02_imu_calibration.md),
[`s08` runtime configuration](s08_runtime_configuration.md),
[`an04` IMU processing (analysis)](../analysis/an04_imu_processing.md),
[`an14` system validation](../analysis/an14_system_validation.md).

<!-- docs-reviewed: 2026-12-17 -->
