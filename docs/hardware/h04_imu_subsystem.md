<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-FileCopyrightText: 2026 David Stebich
SPDX-License-Identifier: CC-BY-4.0
-->

# h04 — IMU subsystem (design note)

What the two inertial measurement units (IMUs) of JTS-MM are, how they connect to the HAT, how
they are configured and timed, and why they were chosen. The KiCad sheet is walked through in
[`h04_imu_schematic_build_guide.md`](h04_imu_schematic_build_guide.md), the cables in
[`h04_imu_cable_assembly.md`](h04_imu_cable_assembly.md).

## At a glance

- **Sensors.** Two BNO085 IMUs on Adafruit 4754 breakouts. The jaw IMU sits on the jaw array
  (MTA, the mandibular tracking array on the teeth attachment), the head IMU on the head array
  (CRA, the cranial reference array on the forehead). Two cable ties hold each breakout in a
  seat of its printed array ([`hardware/mechanical/`](../../hardware/mechanical/README.md)).
- **Recorded.** Game rotation vector (orientation from accelerometer and gyroscope, no
  magnetometer) requested at 390 Hz and delivered at a lower rate
  ([`an04`](../analysis/an04_imu_processing.md#1-what-was-recorded) §1), and the accelerometer
  with gravity at 250 Hz. Gyroscope and magnetometer reports off. Only these two streams per IMU are stored.
- **Fusion.** On the chip, in the CEVA SH-2 (MotionEngine) firmware of the BNO085.
- **Bus.** Jaw IMU on I2C0 of the RP2350A, head IMU on I2C1 through the I²C mux `U_MUX1`. 400 kHz,
  reads started by each IMU's interrupt line, one shared reset line.
- **Connectors.** `J_IMU_MTA1`, `J_IMU_CRA1`, `J_IMU_DP1`, 7-pin JST-SH, shield on pin 7 to `AGND`.
- **Calibration in use.** The mounting rotation of each IMU on its array (hand-eye fit) and the
  BNO085's own dynamic calibration (on in all recordings).
- **Not built or not implemented.** An IMU on the pointer (connector fitted, no firmware
  support), offline gyroscope, accelerometer and magnetometer calibration, an SPI link, the
  raw-IMU alternative of §5.

The IMUs give a second, camera-independent measure of orientation. They were planned for a check
of the optical pose, for bridging short optical drop-outs, and for angular velocity at a higher
rate than the 40 Hz cameras. How the recordings were analysed is in
[`an04`](../analysis/an04_imu_processing.md).

## 1. Why two IMUs

Jaw kinematics need the orientation of the mandible relative to the cranium. With one IMU on each
array, the rotation of the jaw array in the head-array frame, $^{\mathrm{CRA}}\mathbf R_{\mathrm{MTA}}$,
removes head motion from the jaw signal. The optical pipeline of the first-generation JTS does
the same with its two marker arrays (IEEE SENSORS 2025, §II.B). In code it is `q_rel = q_cra^(-1) ⊗ q_mta`
([`s05`](../software/s05_imu_processing.md) §4). A single IMU would need a perfectly still head.

Without a magnetometer each IMU has its own heading reference. The two reference frames differ
by a rotation about the vertical, which the analysis estimates
([`an04`](../analysis/an04_imu_processing.md) §1 and §7).

## 2. IMU choice: BNO085

The BNO085 is a 9-axis IMU (accelerometer, gyroscope, magnetometer) with sensor fusion in its
own firmware. Its game rotation vector has no drift in roll and pitch and a slow drift in
heading. It is used because the magnetic field near lab benches and electronics is unreliable.
The firmware also supports the rotation vector with magnetometer, the geomagnetic rotation
vector, linear acceleration (gravity removed by the BNO085), and the calibrated gyroscope,
accelerometer and magnetometer. None of these was recorded.

The default profile `kinematics_accel` requests the game rotation vector at 390 Hz and the
accelerometer with gravity at 250 Hz. The raw signal leaves the choice of the orientation for
the gravity removal to the analysis, instead of the BNO085's linear acceleration with its tilt
error. The dataset analysis removes gravity with each IMU's own game rotation vector. Only the
lever-arm fit uses the optical orientation ([`s05`](../software/s05_imu_processing.md) §3.1).
Angular velocity comes from differences of the game rotation vector
([`an20`](../analysis/an20_acquisition_quality.md) §3). Rates are in §6.3.

### 2.1 Why not a raw IMU with fusion on the host (not built)

An ICM-42688-P with a Madgwick, Mahony or Kalman filter on the Pi would make the fusion fully
transparent. It was not chosen because it needs extra firmware and software work, and the
BNO085's fusion is good enough here. The BNO085 can also send accelerometer and gyroscope
reports for a host fusion (profile `raw_only`, §6.1). The recordings did not store them.

## 3. Electrical and mechanical mounting

As built, each breakout is soldered to its own shielded cable (LAPP LiYCY (TP)
3 × 2 × 0.14 mm², about 26 AWG). The cable is 1 m long for the jaw IMU and 1.5 m for the head
IMU and ends in a 7-pin JST-SH plug at the HAT. There is no connector at the breakout and no collar clip (catalog item
`I-04` not used). Parts and assembly: [`h04_imu_cable_assembly.md`](h04_imu_cable_assembly.md).

### 3.1 Jaw IMU

The breakout sits in the IMU seat of the jaw array (mouth marker), 31.9 mm from the tag midpoint.
The jaw array mounts on the teeth attachment glued to the lower teeth. The printed parts of this
mouth piece weigh about 13 g in the dataset and 17 g in the systems study, plus IMU, cable and
glue. The original JTS mouth piece weighs 2.0 g plus 8.4 to 14.9 g
([`h11`](h11_mechanical_parts.md) §3 and §4).

### 3.2 Head IMU

The breakout sits in the IMU seat of the head array, 5.0 mm from its tag midpoint
([`h11`](h11_mechanical_parts.md) §4).

### 3.3 Cabling

Each cable has three twisted pairs (supply with ground, SDA with SCL, INT with nRST) and the
braid. A 6-pin connector would have no position for the braid, hence the 7-pin JST-SH
`SM07B-SRSS-TB` on the HAT. The IMU link stays on JST, not on the circular connectors of some
sEMG options ([`h03_emg_frontend.md`](h03_emg_frontend.md) §10.2), because it carries digital
I²C and the body end must stay light.

Pinout at the HAT, the same on all three connectors:

| Pin | Net | Direction (HAT view) | Notes |
|-----|-----|----------------------|-------|
| 1 | `+3V3D` | out | pair with pin 2 |
| 2 | `DGND` | | signal return, not the shield |
| 3 | SDA | both | pair with pin 4 |
| 4 | SCL | out | |
| 5 | INT | in | pair with pin 6 |
| 6 | nRST (`IMU_NRST`) | out | shared by all IMUs |
| 7 | `AGND` (sheet label `IMU_SHLD`) | | braid, cut back and not connected at the breakout |

The shield reaches `AGND` at the HAT only
([`h07_power_grounding_safety.md`](h07_power_grounding_safety.md) §2.3). `J_IMU_DP1` had no IMU
in the recordings. Its pin 7 took the shield wire of the sEMG cables
([`h03_emg_cable_assembly.md`](h03_emg_cable_assembly.md)).

#### 3.3.1 Cable parasitics and maximum length (I2C)

The cable capacitance loads SDA and SCL and sets the rise time of the edges. Resistance and
inductance hardly matter at 400 kHz.

```text
C_bus   = C_HAT + C_cable + C_breakout + C_mux
C_cable = C' × L                (L = cable length, C' = capacitance per metre)
t_rise  ≈ 0.8473 × R_pu × C_bus (30 to 70 %, one time constant)
```

I²C Fast mode (NXP UM10204) allows at most 300 ns. With the 2.2 kΩ pull-ups of the HAT (§4)
that gives `C_bus,max ≈ 300 ns / (0.8473 × 2.2 kΩ) ≈ 161 pF`. A shielded twisted-pair cable
typically has 30 to 80 pF/m. The LAPP cable was not measured. With 50 pF/m and 40 pF for HAT,
breakout and mux:

| Cable | `C_bus` | `t_rise` |
|-------|---------|----------|
| 1.0 m (jaw IMU) | 90 pF | about 170 ns |
| 1.5 m (head IMU) | 115 pF | about 215 ns |
| 2.8 m | 180 pF | about 335 ns, over the limit |

For cables longer than about 2.5 m, shorten the cable or lower the pull-ups to 1.5 kΩ
(`C_bus,max` about 236 pF, check the 3 mA sink current of the RP2350A and the breakout). The
last resort is a 100 kHz clock (`mcu.platform.i2c.hz`), at the cost of read latency. The wire
resistance (about 0.14 Ω/m) drops less than 1 mV at the 1.5 mA pull-up current. The sEMG cables
have another budget ([`h03_emg_frontend.md`](h03_emg_frontend.md) §10.1).

### 3.4 Optional pointer IMU (not implemented)

The pointer (calibration tool, DP for digitizing pointer in the design notes) touches the
landmarks while the cameras track its tags. An IMU on it would measure its orientation, not the
tip position, for example to compare with the optical pose or to flag operator motion during
digitization.

The HAT side exists on revision 0.0.1. `J_IMU_DP1` is fitted with the pinout of §3.3, on I2C1
through channel 1 of `U_MUX1` (PCA9546APW, catalog `H-IC-13`). The head IMU is on channel 0, so
both may use address 0x4A. INT goes to GPIO12, reset is the shared GPIO22, and `LED_DP1` stays
off. The firmware and `jtsmm` do not support a pointer IMU. They never select channel 1, and the
record types `0x17` to `0x19` are reserved
([`h05_microcontroller_firmware.md`](h05_microcontroller_firmware.md) §3.2).

The mux does not slow the bus (on-resistance about 6 Ω, a few pF per channel), but only one
channel is active at a time. A pointer IMU would therefore run only during digitization, at 50
to 100 Hz, with the head IMU paused or slowed. A channel switch is one I²C write of about 20 to
40 µs ([`h04_imu_schematic_build_guide.md`](h04_imu_schematic_build_guide.md) Step 8).

## 4. Bus choice: I2C (v1)

The BNO085 speaks I²C, SPI and UART (SH-2 over SHTP, its packet protocol). I²C keeps the cable
at six signal wires plus the shield. SPI needs eight signals plus the shield, so a 9-pin
connector. The RP2350A has two I²C blocks. The jaw IMU has I2C0 to itself, the head IMU is
alone on mux channel 0 of I2C1. At 400 kHz the read rate is limited by the BNO085's report
scheduling (§6.3), not by the bus. Reads start on the IMU's interrupt line (§6.2). The sEMG
converter is on SPI0.

Wiring on revision 0.0.1 (full pin map: [`h05_microcontroller_firmware.md`](h05_microcontroller_firmware.md) §1.1):

| Signal | Jaw IMU (`J_IMU_MTA1`) | Head IMU (`J_IMU_CRA1`) |
|--------|------------------------|-------------------------|
| SDA | GPIO20 (I2C0) | GPIO18 (I2C1), through `U_MUX1` channel 0 |
| SCL | GPIO21 (I2C0) | GPIO19 (I2C1), through `U_MUX1` channel 0 |
| INT | GPIO16 | GPIO17 |
| nRST | GPIO22, shared | GPIO22, shared |

- **Pull-ups.** 2.2 kΩ to `+3V3D`. `R42` (SDA) and `R46` (SCL) on I2C0, `R48` and `R49` on I2C1
  upstream of the mux. None on the mux channels. INT has no pull-up on the HAT, the firmware
  enables the RP2350A's internal one. nRST is held high by `R50` (10 kΩ).
- **Addresses.** Both BNO085s use the default 0x4A on separate buses. The mux answers at 0x70.
- **Mux.** `U_MUX1` must be fitted, because the head IMU reaches the RP2350A only through it.
  The firmware selects channel 0 (write `0x01` to 0x70) when it sets up, probes or resets the
  head IMU. The selection latches, so streaming reads need no mux write. GPIO23 (mux reset) is
  not driven, `R47` holds it high.
- **Mode pins.** The breakout starts in I²C mode by default. No wake or mode GPIO is needed.

## 5. Alternative: ICM-42688-P (not built)

For a fully open processing chain the ICM-42688-P is the closest alternative. It is a 6-axis IMU
with raw 16-bit data up to 32 kHz and no on-chip fusion. A Madgwick filter on the RP2350A could
give a quaternion at about 1 kHz. A breakout costs about 8 EUR, a BNO085 breakout about 22 EUR.
It also speaks I²C, so cable and connector would stay. It needs a new driver and a fusion module.
Rejected: the MPU-9250 (end of life), BMI270 with BMM150 (more work, no advantage) and the BNO055
(older, about 100 Hz).

## 6. Sample-rate strategy and runtime profiles

The firmware and `jtsmm` read the IMU settings from `mcu.imu_mta` and `mcu.imu_cra` of the
configuration file in effect. All keys, the seven datasheet outputs and their maximum rates are
in [`s08`](../software/s08_runtime_configuration.md). Code: `firmware/jtsmm/src/domain/imu_config.c`,
`software/jtsmm/jtsmm/config/profiles.py`, `catalog.py`.

### 6.1 Recording profiles

Each IMU slot has a `reports` map (report, on or off, rate). A profile fills that map for a slot
without enabled reports. An explicit map always wins.

| Profile | Reports | Use |
|---------|---------|-----|
| `kinematics_accel` | game rotation vector 390 Hz, accelerometer 250 Hz | default, all recordings |
| `kinematics_default` | game rotation vector 390 Hz, linear acceleration 250 Hz | the BNO085's gravity removal |
| `fused_only` | one fusion report | least USB load |
| `raw_only` | accelerometer and gyroscope 400 Hz | fusion on the host |
| `datasheet_motion`, `all`, `custom` | more reports, or the explicit map | see s08 |

`fusion.primary` names the fusion report: `game_rotation_vector` (default), `rotation_vector`,
`geomagnetic_rotation_vector` or `gyro_integrated_rotation_vector`.

### 6.2 Sync modes (`mcu.imu_*.sync.mode`)

| Mode | Path | When |
|------|------|------|
| `int_driven` (default) | INT falling edge → GPIO16/17 → I²C DMA read of the report | all recordings, any ratio of sEMG and IMU rates |
| `emg_drdy_divisor` | every Nth sEMG data-ready pulse starts the read | only if the sEMG rate is a multiple of the IMU rate |

Only the hardware I²C blocks with DMA are used, no PIO-based I²C
([`h05`](h05_microcontroller_firmware.md) §1.1.3).

**Timestamp source (`int_driven`).** Each IMU record's `t_master_us` is its sample time:

1. **t_int.** An interrupt on the falling edge of INT, handled on the sensor core (core 1, own raw
   GPIO handler, not the core-0 dispatcher `gpio_irq.c`), latches `time_us_64()`. The read loop
   takes that edge when it starts the read and clears it first, so an INT re-assertion during
   the read stamps the next packet. Edges from the gap between the 4-byte header read and the
   full read, and edges whose INT is high again, are dropped. With no edge, an edge older than
   max(3 report periods, 20 ms) or one in the future, the read time is used (poll time, counted).
2. **Per report.** `t_int − base_delta + rebase + delay` (100 µs units) from the SH-2 base
   timestamp reference (0xFB), the timestamp rebase (0xFA) and the 14-bit delay of the report
   (status bits 7:2 with byte 3), as in CEVA's `sh2.c`. Never later than t_int (clamped). A
   result more than 100 ms before t_int keeps t_int (counted). The gyro-integrated rotation
   vector (channel 5) and reports before the first 0xFB keep t_int.

`emg_drdy_divisor` keeps the read time, without edge interrupt or SH-2 correction. Both
corrections can be switched off at build time (`-DJTSMM_IMU_TS_USE_INT_EDGE=0`,
`-DJTSMM_IMU_TS_USE_SH2_DELAY=0`). Diagnostics on the HAT's serial port: `imu_status` (`ts:`
lines with stamp source, edge and poll counts, edge-to-read latency, base delta) and
`imu_int_watch [ms]` (interrupt path without an IMU, tap INT to ground).

<a id="backward-imu-stamps"></a>

**Known limitation.** Some IMU stamp intervals step backwards, mostly because of the BNO085's
own report timing. In the orientation streams of the dataset sessions this is up to
`\numAcqImuStampBackQuatMax` (0.63 %) of the intervals, in the two comparison takes of the
systems paper `\numImuStampBackQuatMin` (0.54 %) to `\numImuStampBackQuatMax` (0.62 %). In the
accelerometer streams it is up to `\numAcqImuStampBackAccelMax` (0.26 %) and
`\numImuStampBackAccelMin` (0.20 %) to `\numImuStampBackAccelMax` (0.23 %). A rare edge
mismatch in the INT latch (0.026 % of the reads) is fixed in firmware 1.2.0. The recordings
used 1.0.0. See
[h05 §12.1](h05_microcontroller_firmware.md#121-backward-imu-stamps-known-limitation-edge-latch-fixed-in-firmware-120).

### 6.3 Resolved rates (`kinematics_accel`, default)

| Report | Rate | Use |
|--------|------|-----|
| Game rotation vector | 390 Hz requested, delivered rate of the recordings in [`an04`](../analysis/an04_imu_processing.md#1-what-was-recorded) §1 | orientation, jaw relative to head |
| Accelerometer, gravity included | 250 Hz requested, about 245 Hz delivered | motion onset, translation |
| Linear acceleration | off (`kinematics_default`: about 220 Hz delivered) | |
| Gyroscope, magnetometer | off | |

Any request from 250 to 400 Hz gives 352 to 359 Hz with mixed intervals of 2.5 and 5 ms. A
request of 150 or 200 Hz gives a uniform 200 Hz with strictly increasing stamps. The template
keeps 390 Hz for additions to the dataset and recommends 200 Hz for new studies
([`h05`](h05_microcontroller_firmware.md) §12.1,
[`etc/jtsmm.yaml`](../../software/jtsmm/etc/jtsmm.yaml)).

**Why no gyroscope stream.** Each BNO085 gives priority to its fusion report and has its own
scheduling limit. With the game rotation vector at 390 Hz, linear acceleration at 250 Hz gave
about 350 and 220 Hz. At 200 Hz the acceleration fell to about 120 Hz, because 5 ms fits the
fusion schedule badly. Adding the gyroscope at 400 Hz dropped all three to about 331, 331 and
79 Hz. Alone, each report reaches its full rate (about 398, 399 and 500 Hz for game rotation
vector, gyroscope and accelerometer).

## 7. Calibration

Implemented and used:

1. **Mounting rotation** from the IMU chip axes to the optical body frame of its array, by a
   hand-eye fit (Park–Martin, `AX = XB`) on a hand-held tumble of the array
   ([`cv02`](../calibration_validation/cv02_imu_calibration.md) §6). Stored in each session as
   `/calibration/imu_mta/mounting_transform` and `imu_cra` (4 × 4, translation zero).
   *(Shortened in the public version: recording dates are not published.)*
2. **BNO085 dynamic calibration** of accelerometer, gyroscope and magnetometer, on by default
   and in every recording ([`cv02`](../calibration_validation/cv02_imu_calibration.md) §7).

Not implemented: offline gyroscope bias, six-position accelerometer calibration and a
magnetometer fit ([`cv02`](../calibration_validation/cv02_imu_calibration.md) §2 to §4). A lever
arm (chip position in the body frame) is not part of the stored calibration. The analysis
estimates it where needed ([`an04`](../analysis/an04_imu_processing.md)).

## 8. Software interface

The firmware sends one tagged USB record per BNO085 report, so each report keeps its own rate.
`IMU_MTA_QUAT` holds the SH-2 report id (`0x05`, `0x08`, `0x09`) and the quaternion `w, x, y, z`.
`IMU_MTA_RAW` holds a sensor id (`0x01` accelerometer, `0x02` gyroscope, `0x03` magnetometer)
and three `int16` in SH-2 fixed point (Q8, Q9, Q4), converted to SI units on the host
([`jtsmm/imu/units.py`](../../software/jtsmm/jtsmm/imu/units.py)). `IMU_MTA_LIN_ACCEL` holds
three `float32` in m/s². The `IMU_CRA_*` records are the same. Codes and lengths:
[`h05_microcontroller_firmware.md`](h05_microcontroller_firmware.md) §3.2. The report catalog of
the firmware is [`bno085_reports.c`](../../firmware/jtsmm/src/domain/bno085_reports.c).

On the Pi, `software/jtsmm/jtsmm/capture/capture_mcu.py` parses the records with
`jtsmm.protocol.FrameParser`, and `jtsmm.capture.session.run_session()` writes the HDF5 file
([`s02_data_pipeline.md`](../software/s02_data_pipeline.md) §3).

## 9. Failure modes and diagnostics

| Symptom | Likely cause | Check |
|---------|--------------|-------|
| No data from one IMU | no supply at the breakout, I²C not acknowledged, nRST low, for the head IMU `U_MUX1` | 3.3 V at the breakout, SDA and SCL on a scope, `imu_status` |
| Quaternion frozen | SHTP transport stopped | power cycle, cable at the plug and the breakout joints |
| INT never asserts | report not enabled, broken INT wire | `imu_status`, `imu_int_watch` |
| Noisy or failing I²C | shield open, cable too long | §3.3.1, pin 7 continuity to the braid |

`imu_status` needs the HAT's serial terminal and refuses while the sEMG stream runs (append
`force` to override). More cases: [`op03_troubleshooting.md`](../operations/op03_troubleshooting.md).

## 10. Performance acceptance criteria

Targets written before the build, not run as one acceptance test. Measured rates, timing and
agreement with the optics are in [`an04`](../analysis/an04_imu_processing.md) and
[`an20`](../analysis/an20_acquisition_quality.md).

- Both IMUs stream for 10 minutes without dropped samples.
- Static noise below 0.2° RMS in roll and pitch, heading drift below 1°/min.
- Static relative orientation of the two IMUs within 1° of the optical one after the mounting
  calibration.
- Mouth opening of 30 mm, jaw pitch from IMU and optics within 2° RMS.

## See also

[`h04` cables](h04_imu_cable_assembly.md),
[`h04` sheet walkthrough](h04_imu_schematic_build_guide.md),
[`h04` KiCad notes](h04_imu_kicad_implementation.md),
[`h05` firmware](h05_microcontroller_firmware.md),
[`s05` IMU processing](../software/s05_imu_processing.md),
[`s08` configuration](../software/s08_runtime_configuration.md),
[`cv02` IMU calibration](../calibration_validation/cv02_imu_calibration.md),
[`an04` IMU analysis](../analysis/an04_imu_processing.md),
[`h11` mechanical parts](h11_mechanical_parts.md).

<!-- docs-reviewed: 2026-12-17 -->
