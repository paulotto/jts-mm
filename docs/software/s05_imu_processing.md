<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-FileCopyrightText: 2026 David Stebich
SPDX-License-Identifier: CC-BY-4.0
-->

# s05 — IMU processing

The recorder has two inertial measurement units (IMUs) of the type BNO085, one on the jaw array and
one on the head array. This page explains what they measure, how the samples are stored and
time-stamped, and how orientation and acceleration are corrected later. The analysis methods are in
[`an04`](../analysis/an04_imu_processing.md), the hardware in
[`h04`](../hardware/h04_imu_subsystem.md).

## At a glance

| Item | As recorded |
|---|---|
| Names in the data | `imu_mta` on the jaw array, `imu_cra` on the head array |
| Orientation | game rotation vector, requested at 390 Hz, delivered at 352<!-- \numAcqImuQuatDelivered --> Hz |
| Acceleration | with gravity, requested at 250 Hz, delivered at about 245 Hz |
| Off | gyroscope, magnetometer, linear acceleration |
| Time stamp | sample time on the HAT clock |
| Live on the Pi | storage and a view of the jaw rotation |
| Later, offline | mounting calibration, gravity removal, fusion with the cameras |

## 1. Inputs

**What an IMU can tell.** An IMU measures how fast it turns (gyroscope) and which forces act on it
(accelerometer). The BNO085 combines both on the chip into an orientation. The gyroscope follows fast
turns, and gravity shows which way is up, which keeps the tilt stable. Nothing shows the compass
direction (heading), because the magnetometer is off. The heading therefore drifts slowly. An IMU
never measures its position.

This orientation is called the game rotation vector. It is stored as a quaternion, four numbers that
together describe one rotation.

**Reports.** Each IMU sends a set of reports, each at its own rate. All recordings used the preset
`kinematics_accel`. Reports and rates are set under `mcu.imu_mta` and `mcu.imu_cra`
([`s08`](s08_runtime_configuration.md#mcuimu_mta--mcuimu_cra)).

| Stream | Report | Rate in `kinematics_accel` | Unit in the file |
|---|---|---|---|
| `quat` | `game_rotation_vector` | 390 Hz | quaternion (w, x, y, z) |
| `accel` | `accelerometer` | 250 Hz | m/s², gravity included |
| `linear_accel` | `linear_acceleration` | off | m/s² |
| `gyro` | `gyroscope` | off | rad/s |
| `mag` | `magnetometer` | off | µT |

The records on the USB link have these formats. The accuracy byte `acc` is optional, because older
firmware does not send it.

| Record | Bytes | Layout |
|---|---|---|
| `QUAT` | 18 | `[report_id:u8][w,x,y,z:f32][acc:u8]` |
| `RAW` | 8 | `[sensor_id:u8][x,y,z:int16][acc:u8]` |
| `LIN_ACCEL` | 13 | `[x,y,z:f32][acc:u8]` |

`sensor_id` is 0x01 for acceleration (Q8 fixed point), 0x02 for the gyroscope (Q9) and 0x03 for the
magnetometer (Q4).

**Rates.** The sensor schedules its reports itself and does not reach every requested rate. Together
with the 250 Hz acceleration, a request from 250 to 400 Hz gives 352 to 359 Hz on the bench. The
acceleration needs the 250 Hz request, because a request of 200 Hz drops to about 120 Hz. Measure a
preset with `jtsmm doctor imu-rates --preset <name>` ([`h04`](../hardware/h04_imu_subsystem.md) §6.3).

**Time stamps.** Each sample carries the time at which the sensor took it. The firmware computes it
from the interrupt of the sensor and the delay the sensor reports
([`h04`](../hardware/h04_imu_subsystem.md) §6.2). Firmware from before 2026-09 stamped the read time,
which is late with up to about 1 ms jitter. The sync mode `emg_drdy_divisor` still does.

> [!NOTE]
> Up to about 0.6 % of the orientation time stamps step backwards. This comes from the sensor. Sort a
> stream and drop repeated stamps before you analyse it, for example with
> `jtsmm.imu.batch.sanitize_stream`.

**Storage.** Each enabled report has its own data, time and accuracy vectors
([`s02` §8.1](s02_data_pipeline.md#81-top-level-layout)). The accuracy is 0 unreliable, 1 low,
2 medium, 3 high, and 255 when it was not sent.

## 2. Calibration

Two calibrations are in use. The procedures are in
[`cv02`](../calibration_validation/cv02_imu_calibration.md).

| Calibration | What it does | Where |
|---|---|---|
| Mounting rotation | turns the chip axes into the array axes (§3) | `/calibration` of each session |
| Dynamic calibration on the chip | corrects the sensors while they run, on in all recordings | `mcu.imu_*.dynamic_calibration` |

The mounting file `software/jtsmm/etc/imu_mounting_calibration.json` is not in the repository. The
first accepted `jtsmm imu calibrate` creates it, and every later one replaces it.

The analysis uses for each recording the latest mounting calibration made before it.
*(Shortened in the public version: recording dates are not published.)*

The Pi itself fits no bias or scale of the sensors.

## 3. Mounting transform

**Question.** The chip is fixed to the array at some unknown angle. How does the array turn when the
chip turns?

**Idea.** The angle between chip and array never changes. When the array moves in front of the
cameras, the cameras see its rotation and the chip measures the same rotation in its own axes. Only
one mounting angle makes both agree for all motions. This is the hand-eye problem of robotics. It
needs rotations about different axes, because a turn about one axis leaves the angle around that axis
open.

**Formula.** Take two moments $i$ and $j$. $A$ is the rotation of the array between them seen by the
cameras, $B$ the same rotation measured by the chip. The mounting rotation $R_\mathrm{mount}$ turns
chip axes into array axes and satisfies

```math
A \, R_\mathrm{mount} = R_\mathrm{mount} \, B
```

for all pairs. The method of Park and Martin solves this for 40 well-spread orientations. The
orientation of the array then follows from the orientation of the chip as

```math
R_\mathrm{body} = R_\mathrm{chip} \, R_\mathrm{mount}^{\mathsf T}
```

With quaternions this is $q_\mathrm{body} = q_\mathrm{chip} \otimes q_\mathrm{mount}^{\ast}$. The
acceleration stays in the chip axes, so $a_\mathrm{world} = R_\mathrm{chip}\thinspace a_\mathrm{chip}$.

**In practice.** `jtsmm imu calibrate --mode record` records figure-eight motions of each array, and
`--mode fit` computes the rotation. The report shows whether all three axes were covered. The result is
wrong as soon as an IMU is remounted, so repeat it then.

> [!NOTE]
> The fit gives only the rotation. The position of the chip on the array (lever arm) cannot be fitted
> with it, because the IMU measures no position. The analysis estimates it separately.

### 3.1 Gravity removal (`kinematics_accel`)

**Question.** An accelerometer at rest shows 9.81 m/s², because it feels gravity. How much of the
signal is motion?

**Idea.** If the orientation of the chip is known, the direction of gravity in its axes is known and
can be subtracted. An error of the orientation leaves a part of gravity in the result. A tilt error
$\delta$ leaves $g \sin\delta$, which is about 0.43 m/s² for the 2.5° of the data sheet.

The chip could remove gravity itself (`linear_accel`), but then its tilt error could not be corrected later. The
recordings therefore keep gravity, and the analysis chooses the orientation.

| Used for | Orientation that removes gravity |
|---|---|
| analysis of the dataset ([`an04`](../analysis/an04_imu_processing.md) §5) | the game rotation vector of the same IMU |
| bridging of camera gaps (§5) | the same. A bias state takes the slow part of the error |
| lever arm | the camera orientation, with a fitted bias |

**Formula.** With the camera orientation, the acceleration in the camera frame is

```math
a_W(t) = R_{WM}(t)\, R_{MS}\, \bigl(f_S(t) - b\bigr) - g\, \hat u_W
```

Here $f_S$ is the measured signal, $b$ its constant error (bias) and $\hat u_W$ the up direction in the
camera frame. $R_{WM}$ is the orientation of the array from the cameras and $R_{MS}$ the mounting
rotation from chip to array.

**When it works.**

- **Time.** A pose belongs to the middle of the 12 ms exposure, 6 ms after its stored time. Ignoring
  this leaves about 0.12 m/s² at 2 rad/s.
- **Bias and up direction.** The jaw does not travel away, so the mean of $a_W$ over 10 to 30 s is
  close to zero. This determines both. Turning points of the motion are not at rest and cannot be
  used.
- **Bad samples.** Samples with an accuracy below 2 or without a camera pose are dropped.

The part of the bias that looks like gravity is mostly harmless. It causes an error of about 0.4 of its
size for a jaw rotation of 25°, and almost none for the head.

## 4. Relative mandible-to-head orientation

**Question.** Both IMUs turn when the head turns. How far has the jaw opened?

**Idea.** The rotation of the jaw relative to the head is the jaw orientation with the head orientation
taken out. A motion of the whole head then cancels.

```math
q_\mathrm{rel} = q_\mathrm{cra}^{*} \otimes q_\mathrm{mta}
```

$q_\mathrm{cra}$ and $q_\mathrm{mta}$ are the orientations of the head and jaw array, and the star
reverses a rotation.

**Limit.** Each IMU has its own drifting heading, so the difference about the vertical axis drifts
too. The analysis handles this offline ([`an04`](../analysis/an04_imu_processing.md) §7). The live
viewer shows the uncorrected value and a rough translation, which is only a visual aid.

## 5. Fusion with the cameras

**Question.** The cameras are free of drift but slow (40 Hz), and they lose hidden tags. The IMU is
fast and never hidden but drifts. Can both together be better than each alone?

**Idea.** The IMU carries the orientation from one camera frame to the next, and each frame pulls the
result back to the true value. How strongly it pulls depends on how much each source is trusted.

| Method | How it weighs the sources |
|---|---|
| Complementary filter (F1) | a fixed time constant. Fast changes come from the IMU, slow ones from the cameras |
| Kalman filter (F2) | the expected errors of both, updated at every step. It also estimates the drift |
| Kalman smoother (F2, offline) | the same, but it also uses the data after each moment |

For the position the acceleration is integrated through a camera gap. This drifts within a fraction of
a second. The smoother uses the position before and after the gap, which limits the error. The lever
arm of the IMU is neglected.

The fusion runs only offline, for the validation study. Rules and results are in
[`an14`](../analysis/an14_system_validation.md) §9. Nothing derived from the IMUs is written into
`session.h5`.

## 6. Failure modes

| Symptom | Likely cause | What to do |
|---|---|---|
| orientation frozen or stream stops | reset of the sensor | the firmware restarts it and counts in `reset_count`. If it repeats, check the cable, then replace the breakout |
| quaternion changes its sign | $q$ and $-q$ are the same rotation | `jtsmm.imu.batch.quat_continuous` |
| constant rotation between IMU and cameras | IMU remounted | repeat the mounting calibration (§3) |
| backward time stamps | report timing of the sensor | normal up to about 0.6 % |
| slow drift of the heading | no magnetometer | normal, handled offline |

## Where it is in the code

| Step | File |
|---|---|
| units and record layout | [`imu/units.py`](../../software/jtsmm/jtsmm/imu/units.py), [`records.h`](../../firmware/jtsmm/include/jtsmm/records.h) |
| reading streams | [`io/session_reader.py`](../../software/jtsmm/jtsmm/io/session_reader.py) |
| relative orientation, viewer | [`imu/kinematics.py`](../../software/jtsmm/jtsmm/imu/kinematics.py) |
| fusion and bridging | [`imu/fusion.py`](../../software/jtsmm/jtsmm/imu/fusion.py), [`imu/position.py`](../../software/jtsmm/jtsmm/imu/position.py) |
| lever arm | [`biomech/imu/lever.py`](../../software/biomech/biomech/imu/lever.py) |

## See also

[Theory](../05_theory.md),
[`h04` IMU subsystem](../hardware/h04_imu_subsystem.md),
[`cv02` IMU calibration](../calibration_validation/cv02_imu_calibration.md),
[`an04` IMU processing (analysis)](../analysis/an04_imu_processing.md),
[`an14` system validation](../analysis/an14_system_validation.md).

<!-- docs-reviewed: 2026-12-30 -->
