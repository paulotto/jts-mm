<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-FileCopyrightText: 2026 David Stebich
SPDX-License-Identifier: CC-BY-4.0
-->

# cv02 — IMU calibration

How the IMUs are calibrated: the rotation between each IMU and its tracked array (mounting
calibration), and the calibration that the BNO085 runs on its own chip. Read it before the first
recording and whenever an IMU is mounted or re-mounted.

## At a glance

- **Mounting calibration** (§6): `jtsmm imu calibrate --mode record`, once after each gluing or
  re-mounting of an IMU. It fits the rotation from the IMU chip to its array from the optical
  poses and the IMU orientations of a slow tumble. Every later take stores this rotation in its
  `session.h5`.
- **On-chip calibration** (§7): the BNO085 corrects its own gyroscope, accelerometer and
  magnetometer biases while it runs. It is on by default, as in the recordings (§7.2).
- **Not implemented:** an offline calibration of the sensor biases, scale factors, magnetometer
  or noise model (§2 to §5). The analysis uses the orientations as the BNO085 delivers them.

## 1. What gets calibrated

| Quantity | How | Stored where |
|----------|-----|--------------|
| Mounting rotation, IMU chip to array | hand-eye fit on a tumble (§6) | `/calibration/imu_mta/mounting_transform` and `imu_cra` (4 × 4, translation zero) in each `session.h5` |
| Gyroscope, accelerometer and magnetometer biases | BNO085 on the chip, continuously (§7) | inside the sensor. The accuracy flags are stored with each report |
| Lever arm of the IMU on the array | not fitted. From the CAD where needed ([`h11`](../hardware/h11_mechanical_parts.md)) | |

## 2. Gyroscope bias offline (not implemented)

Planned: 60 s at rest, the mean rate as bias, stored per session. The BNO085 estimates this bias
on the chip (§7), so the recordings do without.

## 3. Accelerometer bias and scale offline (not implemented)

Planned: six static positions, a least-squares fit of bias and scale per axis (Tedaldi et al.,
2014). Not done. The BNO085 calibrates its accelerometer on the chip.

## 4. Magnetometer (not used)

The recordings use the game rotation vector, which ignores the magnetometer, so no magnetometer
calibration is needed.

## 5. Noise model (not implemented)

Planned: an Allan-variance analysis of a long static recording per IMU. Not done. The measured
noise of the recorded orientations is in [`an20`](../analysis/an20_acquisition_quality.md).

## 6. Mounting transform (rotation now; translation later)

This calibration aligns each IMU chip frame to the corresponding optical array body (`MP` / MTA, `HP` / CRA). Errors here show up as a constant rotation offset between IMU and optical attitude.

**Implemented now: rotation `R_mount = body←chip` via Park–Martin hand-eye (`AX = XB`) on relative motions. Stored as `/calibration/imu_mta|cra/mounting_transform` (4×4) with translation zero**.

**Optional later: lever-arm `r` (chip position in the body frame) from optical origin acceleration vs IMU linear accel + gyro, or from CAD. Not required for mandible-vs-cranium attitude** (`q_rel`). Classic SE(3) hand-eye is the wrong estimator for `r` because the IMU quaternion has no chip position.

Do not fit absolute `R_optical(t)` vs `R(q_imu(t))` in a shared world (Wahba / Kabsch on orientations). Game rotation vector lives in a gravity-aligned, yaw-unreferenced earth frame; optical pose lives in the camera world. Relative motions cancel that unknown world-to-world yaw.

### 6.1 Data

One session HDF5, one array at a time (or both in one take with two SPACE phases):

- `/optical/pose_mta` or `pose_cra` plus `t_master_us` (only R is used)
- `/imu_mta/quat` or `/imu_cra/quat` (game RV) plus `t_master_us_quat`
- Valid optical rows (finite SE(3)); tags visible

Gyro, linear accel, mag, and landmarks are not required for rotation.

### 6.2 Capture pipeline (figure-eight)

Use `jtsmm imu calibrate --mode record`, not a plain `jtsmm record`. Record mode forces optical tracking on, skips `ads_start` (no EMG), ignores `session.ct_calibration` / `session.experiment` / `session.use_experiment_plan`, and walks the phase plan `software/jtsmm/etc/imu_mounting.json` (the two phases below). Three files carry similar names. The phase plan in `software/jtsmm/etc/imu_mounting.json` says what to record, the fit result `imu_mounting.json` is written next to each archived calibration take, and the stable file `imu_mounting_calibration.json` holds the accepted mounting that later takes embed.

SPACE-bound two motion phases (cameras stay on; landmark digitization is skipped for `imu_mount_*` plans):

1. **`imu_mount_mta`** (~20–30 s). Hold the jaw array in the hand (IMU already fixed in its seat with the cable ties). Slow figure-eight tumble about ~3 axes. Not chewing. Keep MTA tags in view.
2. **`imu_mount_cra`** (~20–30 s). A person wears the head array on the forehead band and moves the whole head in space. Before a participant arrives, this is the operator. Nodding only is degenerate.

Then (already run at the end of `--mode record` unless `--no-fit`):

```bash
jtsmm imu calibrate --mode fit SESSION.h5
# or: jtsmm imu calibrate --mode fit SESSION.h5 --imu mta
```

The fit SLERPs IMU quats onto optical times, gates frames (stereo `n_cameras` / `n_tags` / Kabsch-or-PnP RMS from `/optical/quality`, drop orientation glitches, prefer ~10–80°/s tumble), farthest-point samples 40 poses on SO(3), builds relative pairs `A_ij = R_opt(i)^T R_opt(j)`, `B_ij = R_imu(i)^T R_imu(j)`, solves `A X = X B` for `X = R_mount` (Park & Martin 1994), and writes `/calibration/imu_*/mounting_transform`. After the fit, the operator report prints whether optical and IMU relative motions covered three axes (SVD $s_2/s_0 \ge 0.28$ on both). This is a recap after the take, not a live print during capture.

With `session.persist_imu_calibration: true` (the default; `--no-persist-imu-calibration` skips it) the take is also copied to `session.imu_calibration_recordings_dir` (default `~/experiments/5_2_2_imu_optical_handeye/recordings/imu_mounting_{N}_{timestamp}/`, a folder on the recorder Pi, not in the repository) as `imu_mounting.json` + `session.h5` + `meta.json`. Extra takes of the same rigid pair are the repeatability study (`experiments/system_checks/imu_optical_handeye`) — not a per-subject cal. Operatively one take after each remount is enough. Eval: `eval_handeye.py` (alias `eval_repeatability.py`).

**Every take carries its mounting.** An accepted fit also updates the stable file `session.imu_mounting_calibration` (default `software/jtsmm/etc/imu_mounting_calibration.json`); every later recording copies it into its own `session.h5` as `/calibration/imu_*/mounting_transform` (attrs `embedded=True`, `source`, `source_session`, calibration `date`, `rms_deg`). Analyses read it with `jtsmm.imu.mounting.load_mounting_rotation`. Takes recorded before had no mounting in the file.

Once per rigid IMU–array pair. Redo it when the IMU is re-mounted, the array is reprinted, or optical and IMU orientation show a constant offset above 5° at the start of a session. Not per participant. The analysis uses, for each take, the latest mounting calibration made before it (dataset change log, D37).

### 6.3 Acceptance

- After applying `R_mount`, the AX=XB geodesic residual is ≤3° RMS on the calibration take.
- At least 12 valid paired optical frames (`n_samples`) and 8 relative-rotation pairs above 8° (`n_pairs`).
- Relative-motion SVD not collinear ($s_1/s_0 \ge 0.12$). The end-of-fit report flags 3-axis coverage when $s_2/s_0 \ge 0.28$ on both optical and IMU pairs (informational; not a reject).
- Residual should not grow linearly with time (that is gyro bias / fusion drift, not mount).

### 6.4 CLI

```bash
jtsmm imu calibrate --mode record --persist-imu-calibration
jtsmm imu calibrate --mode fit SESSION.h5 [--imu mta|cra|both]
```

## 7. Per-session calibration

Before each recording session:

```bash
jtsmm doctor imu-rates                         # stream rates and drops per slot
picocom -b 115200 --echo /dev/jtsmm_hat        # serial terminal, then: imu_status
```

What to verify:

- The IMU streams run without drops (`jtsmm doctor imu-rates`, below 0.5 %). The command marks
  a report whose rate is more than 2 % off its request ("rate off by"). With the template the
  orientation report (390 Hz requested) and the accelerometer (250 Hz) share the sensor hub and
  both run below their requests ([`s08`](../software/s08_runtime_configuration.md#mcuimu_mta--mcuimu_cra)),
  so these two notes are expected. A new study at 200 Hz
  ([`op01`](../operations/op01_setup_checklist.md) §1) meets its request.
- The accuracy bits of the BNO085's on-chip calibration reach the expected level (§7.1).
  `imu_status` is a text command on the HAT's serial port (`/dev/jtsmm_hat`, 115200 baud,
  [firmware README](../../firmware/jtsmm/README.md#bench-verification)) and answers only while
  no take runs.

### 7.1 On-chip (BNO085) dynamic calibration

The BNO085 runs a background motion-engine (ME) calibration for the accelerometer, gyroscope, and magnetometer. It is *automatic* — there is no blocking "calibration mode" to enter; accuracy improves as the sensor experiences motion. Every SH-2 input report carries a 2-bit accuracy / calibration status in its status byte: `0=unreliable, 1=low, 2=medium, 3=high`.

**What the firmware does (no reflash needed to use):**

1. **Sets the ME calibration on every `config apply` (and after a device reset).** `imu_config_apply_slot()` issues an SH-2 *ME Calibration* command (`0xF2` cmd `0x07`) for each populated slot while the bus is idle, with the per-sensor flags of `mcu.imu_<slot>.dynamic_calibration` (`accel`, `gyro`, `mag`; [s08](../software/s08_runtime_configuration.md)). Default: all three on, the behaviour of every recording up to 2026-11-02 (pilot dataset and validation study); before 2026-11-02 the firmware always enabled all three, there was no switch. See §7.2 for when to switch it off.
2. **Surfaces the live accuracy** of each streaming report. The MCU parses the per-report accuracy bits (`bno085.c`) and `imu_status` prints them per slot:

   ```text
   imu_mta: enabled=1 streaming=1 int=0 reports=3
     i2c_hz=400000 (cfg=400000) read_us last=852 max=6162 len=21
     cal quat=high accel=med gyro=high mag=unreliable (0=unreliable..3=high)
   ```

   `quat` is the fusion (game/geomag/absolute rotation vector) accuracy; `accel`/`gyro`/`mag` reflect the raw motion-vector reports. `n/a` means that report is not currently streaming (accuracy is per-report).
3. **Persists calibration on demand** with `imu_savecal`, which issues an SH-2 *Save DCD* command (`0xF2` cmd `0x06`) so the Dynamic Calibration Data survives a power cycle. Save while the slot is idle (not streaming) — the sensor core owns the I²C bus during streaming:

   ```text
   imu_stream mta off
   imu_stream cra off
   imu_savecal            # -> "imu_<slot>: save DCD sent"
   ```

**Do we need to run it manually? No. For jaw tracking we default to the game rotation vector** (accel+gyro, no magnetometer), whose orientation accuracy reaches `high` within a couple of seconds of a resting sensor — the gyro zero-rate bias converges quickly when still. Verified on hardware (both slots, static): `quat=high` within ~2 s.

**Expected static behavior of the raw sensors** (matches the datasheet, verified on hardware with an accel+gyro+mag report set at rest):

| Sensor | Static accuracy | To reach `high` |
|--------|-----------------|-----------------|
| Gyro   | `high` (fast)   | Rest still for ~1–2 s (zero-rate cal) |
| Accel  | `med`           | Tumble through several orientations (≈ the 6-position pose set in §3) |
| Mag    | `unreliable`    | Slow figure-eight covering the unit sphere (§4) — only needed for 9-DoF/absolute heading |

Because the default fusion is magnetometer-free, `mag=unreliable` at rest is expected and harmless. If you switch to the absolute rotation vector (9-DoF), perform the figure-eight motion until `mag` reaches at least `med`, then `imu_savecal`.

### 7.2 Dynamic calibration on or off during takes

**Default and the current dataset: on.** `etc/jtsmm.yaml` keeps all three flags `true`. Recordings
that add participants to the existing pilot dataset (or repeat validation takes) keep this
setting, so the whole dataset is recorded the same way. The audit of its effect on those
recordings is in [an04 §1](../analysis/an04_imu_processing.md) (no stillness-aligned step above
about 0.3–0.5°). That audit holds with the per-take mounting fit of the submitted papers: the residual jumps
after ≥ 2 s stillness and at the other transitions did not differ clearly (0.48 vs 0.34°,
p 0.20). With the dated hand-eye mountings of the later analysis runs and the revised papers,
the difference is larger (0.62 vs 0.31°,
p 0.06), but the IMU data are the same in both runs and only the mounting changed, so the
larger difference comes from the mounting rule (a posture-dependent residual that changes most
when movement resumes after rest), not from a recalibration inside the sensor, which would
appear under both rules.

**New studies: off during takes, with a saved calibration.** The manufacturer recommends
disabling gyroscope and magnetometer dynamic calibration during application use, because new
calibrations created mid-use can cause motion artefacts; the gyroscope zero-rate offset is still
corrected automatically whenever the sensor is stable. The accelerometer calibration needs
4–6 held orientations, which jaw and head movements rarely provide, so it is also better fixed
during a take (the analysis estimates the accelerometer bias itself: position filter, lever fit).
Pros of leaving it on: no operator step can be forgotten, and slow temperature-driven bias
changes are followed. Cons: silent updates mid-take (steps or drift-rate changes the per-take
analysis cannot see).

Procedure with dynamic calibration off (once per IMU and session day, and whenever `imu_status`
shows degraded accuracy):
1. Apply a config with all three flags `true` (the default) and stream the reports **through a
   host program that reads them**, i.e. `jtsmm view` (it applies the config and drains the binary
   USB endpoint). Do not start the streams from a serial terminal (`imu_stream … on` in picocom):
   nobody reads the binary endpoint, the IMU ring fills within seconds, and the firmware's IMU
   watchdog reads the stopped ring pushes as a stalled sensor ("IMU WATCHDOG: mta stalled 3s,
   recovery attempt 1/6") and resets healthy IMUs (firmware 1.1.0 reports
   "ring full -- the host is not reading the data endpoint" instead and leaves the IMUs alone).
2. Rest the IMU still for 2–3 s (gyroscope), then hold it in 4–6 distinct orientations for a
   few seconds each (accelerometer, ≈ the poses of §3); magnetometer figure-eight only if a
   magnetometer-based fusion is used (§4).
3. Stop the viewer (Ctrl-C; streams off), then in a serial terminal `imu_status` (the last
   accuracy per slot: quat should be `high`, accel at least `med`) and `imu_savecal` (Save DCD;
   survives power cycles). The accel accuracy comes only from the raw `accelerometer` report,
   which the template (`kinematics_accel`, the profile of every recorded take) enables; a config
   with `linear_acceleration` instead (`kinematics_default`) reads `n/a`. Make the off
   configuration of step 4 in the file in effect, kept up to date with the template
   ([`s08`](../software/s08_runtime_configuration.md#which-file-is-loaded)). A copy of an old
   `~/jtsmm.yaml` with `kinematics_default` showed accel `n/a` and would have recorded without
   the raw accelerometer.
4. Set `mcu.imu_mta|imu_cra.dynamic_calibration: {accel: false, gyro: false, mag: false}` for the
   takes; every take then stores the setting in `/meta/mcu_config_json`.

**Analysis pipeline.** No IMU calibration step is needed in the analysis in either mode: the
mounting transform (§6, embedded in each take) and the per-take fits (an04) are unchanged.
Takes recorded before 2026-11-02 have no `dynamic_calibration` key in `/meta/mcu_config_json`;
they ran with all three on.

*Firmware state:* the switch is implemented and host-tested (firmware unit tests, config schema
and golden payload), flashed and hardware-checked with the procedure
above: after the calibration movements with the switch on, `imu_status` quat / accel MTA high /
high, CRA high / high; `imu_savecal`; off config applied (`config dump`: all three flags `false`
on both slots); after a power cycle with the switch off MTA high / high, CRA high / med, i.e. the
saved calibration is loaded. It may be used for new studies; additions to the current dataset
keep it on.

## 8. Where the calibration is stored

- `imu_mounting.json` next to the archived calibration take (the fit result, not the phase plan of the same name in `software/jtsmm/etc/`): `R_mount`, number of pairs, residual, run number.
- `software/jtsmm/etc/imu_mounting_calibration.json`: the latest accepted fit
  (`session.imu_mounting_calibration`). Every take copies it into its `session.h5`.
- In each `session.h5`: `/calibration/imu_mta/mounting_transform` and `imu_cra`, with the
  attributes `embedded`, `source`, `source_session`, `date` and `rms_deg`.

## 9. Recalibration triggers

| Trigger | What to re-calibrate |
|---------|----------------------|
| IMU re-mounted | Mounting transform |
| MTA or CRA modified (geometry changed) | Mounting transform |
| New IMU unit (different chip) | Mounting transform |
| Operator notices >5° offset between IMU and optical pose at session start | Mounting transform |
| Dynamic calibration off (§7.2): new session day, or `imu_status` accuracy below `high` (quat) / `med` (accel) | On-chip calibration + `imu_savecal` (§7.2) |

## 10. References

- CEVA BNO08x datasheet and SH-2 reference manual.
- Tedaldi D., Pretto A., Menegatti E. — *"A robust and easy to implement method for IMU calibration without external equipments"*, ICRA 2014.
- Markley F. L. — *"Attitude determination using vector observations: a fast optimal matrix algorithm"*, J. Astronautical Sciences 36(3) 1988 (Wahba / Davenport on a shared world — not used for mounting; game-RV and optical worlds differ).
- Park F. C., Martin B. J. — *"Robot Sensor Calibration: Solving AX = XB on the Euclidean Group"*, IEEE Trans. Robotics and Automation 10(5) 1994.

## See also

[`h04` IMU subsystem](../hardware/h04_imu_subsystem.md), [`an04` IMU processing](../analysis/an04_imu_processing.md),
[`op01` setup checklist](../operations/op01_setup_checklist.md).

<!-- docs-reviewed: 2026-12-17 -->
