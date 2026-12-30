<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-FileCopyrightText: 2026 David Stebich
SPDX-License-Identifier: CC-BY-4.0
-->

# cv02 — IMU calibration

Each IMU needs one calibration by the operator, the rotation between the sensor chip and the array
it is fixed to. Everything else is corrected by the BNO085 on its own chip. Read this page before
the first recording and whenever an IMU is mounted again.

## At a glance

| Calibration | When | How |
|-------------|------|-----|
| Mounting rotation (§6) | once after each mounting of an IMU | `jtsmm imu calibrate --mode record` |
| Sensor calibration on the chip (§7) | runs continuously, on by default | nothing to do |
| Saved chip calibration for new studies (§7.2) | once per session day | movements, then `imu_savecal` |

## 1. When to calibrate again

| Trigger | What to repeat |
|---------|----------------|
| IMU re-mounted or replaced by another unit | mounting calibration |
| Array reprinted or its shape changed | mounting calibration |
| Constant offset above 5° between IMU and optical orientation at the start of a session | mounting calibration |
| Chip calibration switched off, and a new session day or low accuracy in `imu_status` | saved chip calibration (§7.2) |

The mounting calibration belongs to the pair of IMU and array, not to a participant.

## 2. Offline sensor calibration (§2 to §5, not implemented)

The analysis uses the orientations as the BNO085 delivers them. Four calibrations of the design
phase were not needed.

| Section | Planned calibration | Why it is not needed |
|---------|---------------------|----------------------|
| §2 | gyroscope bias from 60 s at rest | estimated on the chip |
| §3 | accelerometer bias and scale from several static positions | estimated on the chip |
| §4 | magnetometer | the game rotation vector ignores the magnetometer |
| §5 | noise model (Allan variance) | measured noise in [`an20`](../analysis/an20_acquisition_quality.md) |

<a id="6-mounting-transform-rotation-now-translation-later"></a>

## 6. Mounting calibration

The IMU measures how its own chip turns, but the analysis needs to know how the array turns. The chip
sits on the array at an unknown angle. The calibration finds this angle by turning array and chip
together in front of the cameras, which measure the array while the chip measures itself. The result is
the rotation `R_mount` (array ← chip). An error in it appears as a constant offset between IMU and
optical orientation.

### 6.1 Record and fit

**Before you start**, you need a valid camera calibration ([`cv01`](cv01_camera_calibration.md)), both
IMUs fixed in their arrays and connected to the HAT, and clean, visible tags. After a boot of the Pi,
set the cameras to external trigger ([`op01`](../operations/op01_setup_checklist.md)).

1. Stop `jtsmm view`. Only one program can use the USB link of the HAT.
2. Start the calibration on the Pi. It tracks the tags, records no sEMG and guides through two phases.

   ```bash
   jtsmm imu calibrate --mode record
   ```

3. **Jaw array** (`imu_mount_mta`, 20 to 30 s). Hold the array in the hand and turn it in slow
   figure-eights about three axes. Keep its tags in view.
4. **Head array** (`imu_mount_cra`, 20 to 30 s). A person wears the array on the forehead band and
   moves the whole head about three axes. Nodding alone is not enough. Before a participant
   arrives, the operator wears it.
5. Press SPACE to start and to end each phase. The prompt names the phase that comes next.
6. Read the report. The fit runs by itself at the end and prints one line per IMU. It worked when the
   line says `ok` with a residual (`RMS`) of at most 3°, and `axes 3/3`.

| Output | What to do |
|--------|------------|
| `REJECTED` or a residual above 3° | repeat with a slower movement, and check that the IMU is not loose |
| `axes 2/3` | repeat with turns about all three axes. The fit is still accepted if its residual is good |
| Large residual again (10 to 20°) with fixed IMUs | frames and triggers do not match, see [`op03`](../operations/op03_troubleshooting.md#5-sync-issues) |

To repeat only the fit, run `jtsmm imu calibrate --mode fit SESSION.h5`, with `--imu mta` or
`--imu cra` for one array.

### 6.2 Acceptance

| Check | Limit |
|-------|-------|
| Residual of the fit (RMS) | at most 3° |
| Paired optical frames | at least 12 |
| Pairs of relative rotations above 8° | at least 8 |
| Motion about more than one axis | $s_1/s_0 \ge 0.12$ |
| Motion about three axes (information only) | $s_2/s_0 \ge 0.28$ for optical and IMU |

Here $s_0 \ge s_1 \ge s_2$ are the singular values of the relative rotation vectors. The residual
should not grow over the take, since growth means gyroscope drift and not a mounting error.

### 6.3 Method

The cameras describe the array in the frame of the camera. The IMU describes its chip in a frame that
follows gravity but has an arbitrary heading. The two orientations therefore cannot be compared
directly. A turn from one moment to another has the same size in both, whatever the frames are. Only
the axis of the turn looks different, and this difference is the mounting rotation. In robotics this
is known as the hand-eye problem.

For two times $i$ and $j$, $A_{ij}$ is the turn of the array from the cameras, $B_{ij}$ the turn of the
chip from the IMU, and $X$ the mounting rotation.

```math
A_{ij} X = X B_{ij}, \qquad
A_{ij} = R_{\mathrm{opt},i}^{\top} R_{\mathrm{opt},j}, \qquad
B_{ij} = R_{\mathrm{imu},i}^{\top} R_{\mathrm{imu},j}, \qquad
X = R_{\mathrm{mount}}
```

1. The IMU orientations are interpolated to the times of the optical poses.
2. Frames with poor tracking or jumps are removed. Turning rates of 10 to 80°/s are preferred.
3. 40 orientations that lie far apart are selected.
4. The equation is solved for $X$ with the method of Park and Martin (1994).

One axis is not enough. If the array turns about a single axis only, any extra rotation about this axis
fits equally well, and the result is wrong without a large residual. This is why the movement must cover
three axes.

The position of the chip on the array is not fitted. Relative orientations of jaw and head do not
need it, and it comes from the CAD where it is needed ([`h11`](../hardware/h11_mechanical_parts.md)).

## 7. Per-session calibration

Check both IMUs before each session.

```bash
jtsmm doctor imu-rates                         # rates and drops of each stream
picocom -b 115200 --echo /dev/jtsmm_hat        # serial terminal, then type: imu_status
```

- Drops must stay below 0.5 %.
- With the template, two notes `rate off by` and the result `case: FAIL` are expected. The orientation report and the
  accelerometer share the sensor and both run below their requested rates
  ([`s08`](../software/s08_runtime_configuration.md#mcuimu_mta--mcuimu_cra)).
- `imu_status` answers only while no take runs. The orientation accuracy (`quat`) should be `high`.

### 7.1 On-chip (BNO085) dynamic calibration

A gyroscope at rest shows a small turning rate that is not real (bias). Added up over time, it turns the
orientation away from the truth. The BNO085 estimates this bias whenever it is still, and it corrects its
accelerometer and magnetometer in a similar way while it moves. No operator step is needed. The firmware applies the switches `mcu.imu_<slot>.dynamic_calibration` (`accel`, `gyro`,
`mag`, all on by default) with each configuration and after each sensor reset.

Each report carries an accuracy level, and `imu_status` prints the last ones.

```text
cal quat=high accel=med gyro=high mag=unreliable (0=unreliable..3=high)
```

| Value | Expected at rest | How to reach `high` |
|-------|------------------|---------------------|
| `quat` (orientation) | `high` after about 2 s | rest |
| `gyro` | `high` | rest for 1 to 2 s |
| `accel` | `med` | hold 4 to 6 different orientations |
| `mag` | `unreliable`, harmless | slow figure-eight, only for a fusion with magnetometer |

A report that is not streaming shows `n/a`. The command `imu_savecal` stores the calibration in the
sensor, so it survives a power cycle. It works only while the IMU does not stream.

### 7.2 Dynamic calibration on or off during takes

| Recording | Setting |
|-----------|---------|
| Additions to the existing dataset | on, as in every recording so far |
| New studies | off during takes, with a saved calibration |

The manufacturer recommends switching the gyroscope and magnetometer calibration off during use,
because an update in the middle of a take can cause a step. The gyroscope offset is still corrected
at rest. An audit of the existing recordings found no step tied to rest periods
([`an04`](../analysis/an04_imu_processing.md)). The analysis is the same for both settings.

**Procedure for new studies**, once per IMU and session day:

1. Set all three switches to `true` and start `jtsmm view`. Do not start the streams from a serial
   terminal, because the IMU buffer then fills and the streams stop.
2. Rest the IMU for 2 to 3 s, then hold it in 4 to 6 different orientations for a few seconds each.
3. Stop `jtsmm view` with Ctrl-C.
4. Run `imu_status` in the serial terminal. `quat` should be `high` and `accel` at least `med`.
5. Run `imu_savecal`.
6. Set the switches of both IMUs to `false` for the takes. Each take stores the setting in
   `/meta/mcu_config_json`.

   ```yaml
   dynamic_calibration: {accel: false, gyro: false, mag: false}
   ```

> [!NOTE]
> If `accel` shows `n/a` in step 4, the configuration does not record the raw accelerometer.
> Compare it with the template, which uses the report set `kinematics_accel`
> ([`s08`](../software/s08_runtime_configuration.md#which-file-is-loaded)).

## 8. Where the calibration is stored

Every take carries its mounting, so a session file can be analysed alone. The analysis uses for each
take the latest mounting calibration made before it.

| Place | Content |
|-------|---------|
| `/calibration/imu_mta/mounting_transform` and `imu_cra` in `session.h5` | 4 × 4 matrix, translation zero, with source, date and residual as attributes |
| `software/jtsmm/etc/imu_mounting_calibration.json` | latest accepted fit, copied into each new take |
| `imu_mounting.json` next to the archived calibration take | result of that fit |
| `software/jtsmm/etc/imu_mounting.json` | not a result, the phase plan of the recording |

The calibration takes are archived on the Pi in the folder `session.imu_calibration_recordings_dir`.
The option `--no-persist-imu-calibration` skips this. Repeated takes of one mounting give its
[repeatability](../../experiments/system_checks/imu_optical_handeye/README.md).

## Where it is in the code

| Step | File |
|------|------|
| Fit, limits and reading of the mounting | `software/jtsmm/jtsmm/imu/mounting.py` |
| Commands | `software/jtsmm/jtsmm/cli/imu_cmd.py` |
| Chip calibration | `firmware/jtsmm/src/domain/imu_config.c` |

## See also

- [`h04` IMU subsystem](../hardware/h04_imu_subsystem.md)
- [`an04` IMU processing](../analysis/an04_imu_processing.md)
- [`op01` setup checklist](../operations/op01_setup_checklist.md)
- Park F. C., Martin B. J., *Robot sensor calibration: solving AX = XB on the Euclidean group*,
  IEEE Trans. Robotics and Automation 10(5), 1994

<!-- docs-reviewed: 2026-12-30 -->
