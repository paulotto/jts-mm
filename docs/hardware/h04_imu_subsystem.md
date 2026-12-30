<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-FileCopyrightText: 2026 David Stebich
SPDX-License-Identifier: CC-BY-4.0
-->

# h04 — IMU subsystem (design note)

JTS-MM carries two inertial measurement units (IMUs), one on the jaw array and one on the head
array. They give a second measure of jaw orientation that does not depend on the cameras. This
page describes how the IMUs are mounted, wired, configured and timed. The analysis of their
signals is in [`an04`](../analysis/an04_imu_processing.md).

## At a glance

| Item | As built |
|------|----------|
| Sensor | two BNO085 on Adafruit 4754 breakouts, sensor fusion on the chip |
| Recorded | orientation (game rotation vector) requested at 390 Hz, acceleration with gravity at 250 Hz |
| Not recorded | gyroscope and magnetometer reports |
| Bus | I²C at 400 kHz, jaw IMU on I2C0, head IMU on I2C1 through the mux `U_MUX1` |
| Connector | 7-pin JST-SH on the HAT, shield on pin 7 (`AGND`) |
| Time stamp | falling edge of the interrupt line of each IMU |
| Calibration | mounting rotation of each IMU on its array, dynamic calibration of the BNO085 on |

## 1. Why two IMUs

**Question.** How does the jaw rotate relative to the head, without looking at it with a camera?

**Idea.** An IMU senses how it is turned in space. The IMU on the jaw feels the jaw movement and
every movement of the head as well. A second IMU on the head feels the head movement only. The
difference of the two orientations is the movement of the jaw. With a single IMU the head would
have to stay perfectly still.

```math
{}^{\mathrm{CRA}}\mathbf R_{\mathrm{MTA}} = \left({}^{W}\mathbf R_{\mathrm{CRA}}\right)^{\top}\; {}^{W}\mathbf R_{\mathrm{MTA}}
```

Here ${}^{W}\mathbf R_{\mathrm{MTA}}$ and ${}^{W}\mathbf R_{\mathrm{CRA}}$ are the orientations of the jaw array
(MTA, mandibular tracking array) and of the head array (CRA, cranial reference array) in a common
world frame $W$. The result is the orientation of the jaw array as seen from the head array.

**Limits.** The formula needs one common world frame. Each IMU knows the vertical from gravity but
chooses its own zero for the heading. The two world frames therefore differ by a rotation about the
vertical, which the analysis estimates ([`an04`](../analysis/an04_imu_processing.md)).

## 2. IMU choice: BNO085

**How an IMU finds its orientation.** The gyroscope measures how fast the sensor turns. Summing up
these small turns gives the orientation, but small errors add up and the result drifts. The
accelerometer measures gravity at rest and so shows which way is down. Combining both (sensor
fusion) removes the drift in roll and pitch. Gravity says nothing about the heading, so a slow
heading drift remains. A magnetometer could correct it, but the magnetic field near lab benches and
electronics is unreliable.

The BNO085 contains all three sensors and does this fusion in its own firmware (CEVA SH-2). JTS-MM
records its **game rotation vector**, which is the orientation from accelerometer and gyroscope
without the magnetometer.

The acceleration is recorded with gravity. The analysis removes gravity itself, so it can choose
the orientation for this step and does not inherit the tilt error of the BNO085. Angular velocity
comes from differences of the orientation ([`an20`](../analysis/an20_acquisition_quality.md) §3).

## 3. Mounting and cables

Each breakout sits in a seat of its printed array and is held by two cable ties. It is soldered to
its own shielded cable, so no connector adds mass to the array. How to make the cables is in
[`h04` cables](h04_imu_cable_assembly.md).

| | Jaw IMU | Head IMU |
|---|---|---|
| Seat centre from the tag midpoint ([`h11`](h11_mechanical_parts.md) §4) | 31.9 mm | 5.0 mm |
| Cable length | 1 m | 1.5 m |

The mass of the printed mouth piece is in [`h11`](h11_mechanical_parts.md) §3.

### 3.3 Cabling

Each cable has three twisted pairs and a braid. The pinout is the same on all three connectors of
the HAT.

| Pin | Net | Direction (HAT view) | Notes |
|-----|-----|----------------------|-------|
| 1 | `+3V3D` | out | pair with pin 2 |
| 2 | `DGND` | | signal return, not the shield |
| 3 | SDA | both | pair with pin 4 |
| 4 | SCL | out | |
| 5 | INT | in | pair with pin 6 |
| 6 | `IMU_NRST` | out | reset, shared by all IMUs |
| 7 | `AGND` (sheet label `IMU_SHLD`) | | braid, not connected at the breakout |

The shield reaches `AGND` at the HAT only ([`h07`](h07_power_grounding_safety.md) §2.3). In the
recordings the third connector, `J_IMU_DP1`, had no IMU. Its pin 7 took the shield wire of the
sEMG cables ([`h03` cables](h03_emg_cable_assembly.md)).

#### 3.3.1 Cable parasitics and maximum length (I2C)

Keep the cable below about 2.5 m. An I²C line is pulled high by a resistor, and this resistor has
to charge the capacitance of the whole line. A longer cable has more capacitance, so the signal
rises more slowly. If it rises too slowly, bits can be misread. I²C at 400 kHz allows a rise time of
at most 300 ns (NXP UM10204).

```text
t_rise = 0.8473 × R_pu × C_bus        time from 30 to 70 % of the supply voltage
C_bus  = 40 pF + 50 pF/m × length     HAT, mux and breakout, then the cable (assumed values)
```

With the pull-up `R_pu` of 2.2 kΩ the limit is reached at about 161 pF.

| Cable | `C_bus` | `t_rise` |
|-------|---------|----------|
| 1.0 m (jaw IMU) | 90 pF | about 170 ns |
| 1.5 m (head IMU) | 115 pF | about 215 ns |
| 2.8 m | 180 pF | about 335 ns, over the limit |

Shielded twisted-pair cable typically has 30 to 80 pF/m. The cable used was not measured. For a
longer cable, lower the pull-ups to 1.5 kΩ (limit about 236 pF) after checking the 3 mA sink
current of the RP2350A and the breakout. The last resort is a 100 kHz clock
(`mcu.platform.i2c.hz`), which makes each read slower.

### 3.4 Optional pointer IMU (not implemented)

The board has a connector for a third IMU on the pointer (DP, digitizing pointer), but the
firmware and the recorder do not support it. It would measure the orientation of the pointer, not
the position of its tip.

| Item | Value |
|------|-------|
| Connector | `J_IMU_DP1`, pinout of §3.3 |
| Bus | I2C1, channel 1 of `U_MUX1`, address 0x4A |
| INT, reset, LED | GPIO12, GPIO22 (shared), `LED_DP1` (stays off) |
| Reserved USB records | `0x17` to `0x19` ([`h05`](h05_microcontroller_firmware.md) §3.2) |

Only one mux channel is active at a time. A pointer IMU would therefore run at 50 to 100 Hz during
digitization only, with the head IMU paused or slowed.

## 4. Bus choice: I2C (v1)

I²C keeps the cable at six wires and a shield. SPI would need eight signals and a 9-pin connector.
The RP2350A has two I²C blocks, so the head and pointer IMU share one behind a mux.

| Signal | Jaw IMU (`J_IMU_MTA1`) | Head IMU (`J_IMU_CRA1`) |
|--------|------------------------|-------------------------|
| SDA | GPIO20 (I2C0) | GPIO18 (I2C1), through `U_MUX1` channel 0 |
| SCL | GPIO21 (I2C0) | GPIO19 (I2C1), through `U_MUX1` channel 0 |
| INT | GPIO16 | GPIO17 |
| nRST | GPIO22, shared | GPIO22, shared |
| Address | 0x4A | 0x4A |

- **Pull-ups.** 2.2 kΩ to `+3V3D`, `R42` and `R46` on I2C0, `R48` and `R49` on I2C1 before the
  mux. The mux channels have none.
- **INT and reset.** INT uses the internal pull-up of the RP2350A. `R50` (10 kΩ) holds the reset
  line high.
- **Mux.** `U_MUX1` (address 0x70) must be fitted, because the head IMU reaches the RP2350A only
  through it. The firmware selects channel 0, and the selection latches.

The complete sheet is in the [schematic walkthrough](h04_imu_schematic_build_guide.md).

## 5. Alternative: ICM-42688-P (not built)

The closest alternative is the 6-axis ICM-42688-P with a Madgwick, Mahony or Kalman filter on the
RP2350A or the Pi. The fusion would then be fully open. A breakout costs about 8 EUR, a BNO085
breakout about 22 EUR, and the cable could stay. It was not chosen because it needs a new driver
and a fusion module, and the fusion of the BNO085 is good enough here.

Also rejected were the MPU-9250 (end of life), the BMI270 with BMM150 (more work, no advantage)
and the BNO055 (older, about 100 Hz).

## 6. Sample-rate strategy and runtime profiles

The IMU settings are `mcu.imu_mta` and `mcu.imu_cra` in the configuration file
([`s08`](../software/s08_runtime_configuration.md)).

### 6.1 Recording profiles

A profile chooses which reports an IMU sends. An explicit `reports` map in the configuration
always wins over the profile.

| Profile | Reports | Use |
|---------|---------|-----|
| `kinematics_accel` | orientation 390 Hz, acceleration with gravity 250 Hz | default, all recordings |
| `kinematics_default` | orientation 390 Hz, linear acceleration 250 Hz | gravity removed by the BNO085 |
| `fused_only` | one orientation report | least USB load |
| `raw_only` | accelerometer and gyroscope 400 Hz | fusion on the host |
| `datasheet_motion`, `all`, `custom` | more reports, or the explicit map | see [`s08`](../software/s08_runtime_configuration.md) |

### 6.2 Sync modes and time stamps

**Question.** At which time of the master clock was an IMU sample measured? The chip measures by its
own schedule, and the reading over I²C takes time, so the arrival of the data is too late.

**Idea.** The IMU pulls its interrupt line (INT) low when data is ready. The microcontroller notes
the time of this edge at once and reads the data afterwards. The IMU also reports how long before the
edge each sample was taken, and this delay is subtracted.

```math
t_{\mathrm{sample}} = t_{\mathrm{INT}} - d
```

$t_{\mathrm{INT}}$ is the master-clock time of the falling edge and $d$ the delay reported by the
BNO085, in steps of 100 µs.

**Limits.** Two rules handle bad edges and delays:

- If there is no valid edge, the read time is used and counted. An edge is valid if it is not older
  than three report periods or 20 ms, whichever is longer.
- The sample time is never later than the edge. If the delay is more than 100 ms, the edge time is
  kept.

This mode is called `int_driven` (key `mcu.imu_*.sync.mode`). It is the default and was used in all
recordings. The other mode, `emg_drdy_divisor`, starts the read at every Nth sEMG sample and stamps
the read time. It fits only if the sEMG rate is a multiple of the IMU rate.

Two bench commands show the state of this path. `imu_status` prints stamp sources, latencies and
counters. `imu_int_watch [ms]` tests the interrupt line without an IMU, by tapping INT to ground.

<a id="backward-imu-stamps"></a>

> [!NOTE]
> A small share of the IMU time stamps steps backwards, mostly because of the report timing of the
> BNO085 itself. The analysis sorts every stream before use. Cause and effect are in
> [h05 §12.1](h05_microcontroller_firmware.md#121-backward-imu-stamps-known-limitation-edge-latch-fixed-in-firmware-120).

| Stream | Dataset sessions, at most | Two comparison takes of the systems paper |
|--------|---------------------------|-------------------------------------------|
| Orientation | 0.63 %<!-- \numAcqImuStampBackQuatMax --> of the intervals | 0.54 %<!-- \numImuStampBackQuatMin --> to 0.62 %<!-- \numImuStampBackQuatMax --> |
| Acceleration | 0.26 %<!-- \numAcqImuStampBackAccelMax --> | 0.20 %<!-- \numImuStampBackAccelMin --> to 0.23 %<!-- \numImuStampBackAccelMax --> |

### 6.3 Resolved rates (`kinematics_accel`, default)

The BNO085 delivers fewer orientation reports than requested when the request is above 200 Hz.

| Requested | Delivered |
|-----------|-----------|
| Orientation 390 Hz | rates of the recordings in [`an04`](../analysis/an04_imu_processing.md#1-what-was-recorded) §1 |
| Orientation 250 to 400 Hz | 352 to 359 Hz in a bench sweep, mixed intervals of 2.5 and 5 ms |
| Orientation 150 or 200 Hz | uniform 200 Hz, strictly increasing stamps |
| Acceleration with gravity 250 Hz | about 245 Hz |
| Linear acceleration 250 Hz | about 220 Hz (a request of 200 Hz gave only about 120 Hz) |

> [!TIP]
> Request 200 Hz for new studies. The template keeps 390 Hz only for additions to the dataset
> ([`etc/jtsmm.yaml`](../../software/jtsmm/etc/jtsmm.yaml)).

The gyroscope is off because the reports of one BNO085 compete for its schedule. Adding it at
400 Hz lowered the orientation to about 331 Hz and slowed the other two reports as well.

## 7. Calibration

Two calibrations are in use:

1. **Mounting rotation.** The axes of the IMU chip do not line up with the axes of its array. While
   the array is turned by hand, cameras and IMU see the same rotation, each in its own axes.
   Comparing the two gives the rotation between the axes
   ([`cv02`](../calibration_validation/cv02_imu_calibration.md) §6). Every session stores it under
   `/calibration/imu_mta/mounting_transform` and `imu_cra` (4 × 4, translation zero).
2. **Dynamic calibration of the BNO085.** It runs on the chip and was on in every recording
   ([`cv02`](../calibration_validation/cv02_imu_calibration.md) §7).

The analysis therefore uses for each take the latest mounting calibration made before it.
Offline calibration of the raw sensors is not implemented. The position of the IMU chip is not
calibrated either, and the analysis estimates it where needed. *(Shortened in the public
version: recording dates are not published.)*

## 8. Data format

The firmware sends one USB record per report, so each report keeps its own rate. Record codes and
lengths are in [`h05`](h05_microcontroller_firmware.md) §3.2, the session file is described in
[`s02`](../software/s02_data_pipeline.md) §3.

| Record (head IMU: `IMU_CRA_*`) | Content |
|--------------------------------|---------|
| `IMU_MTA_QUAT` | SH-2 report id (`0x05`, `0x08`, `0x09`) and the quaternion w, x, y, z |
| `IMU_MTA_RAW` | sensor id (`0x01` accelerometer, `0x02` gyroscope, `0x03` magnetometer) and three `int16` in fixed point (Q8, Q9, Q4) |
| `IMU_MTA_LIN_ACCEL` | three `float32` in m/s² |

The host converts the fixed-point values to SI units.

## 9. Failure modes and diagnostics

Run `imu_status` first. It needs the serial terminal of the HAT and refuses while the sEMG stream
runs, unless you append `force`. More cases are in
[`op03`](../operations/op03_troubleshooting.md).

| Symptom | Likely cause | Check |
|---------|--------------|-------|
| No data from one IMU | no supply, I²C not acknowledged, reset low, for the head IMU also `U_MUX1` | 3.3 V at the breakout, SDA and SCL on a scope |
| Quaternion frozen | packet transport of the BNO085 stopped | power cycle, plug and solder joints |
| INT never asserts | report not enabled, broken INT wire | `imu_int_watch` |
| Noisy or failing I²C | shield open, cable too long | §3.3.1, continuity from pin 7 to the braid |

## Where it is in the code

| Step | File |
|------|------|
| IMU settings, reads and time stamps | `firmware/jtsmm/src/domain/imu_config.c` |
| Report catalog of the firmware | [`bno085_reports.c`](../../firmware/jtsmm/src/domain/bno085_reports.c) |
| Profiles and report catalog of the recorder | `software/jtsmm/jtsmm/config/profiles.py`, `catalog.py` |
| Fixed point to SI units | [`jtsmm/imu/units.py`](../../software/jtsmm/jtsmm/imu/units.py) |
| Record parser | `software/jtsmm/jtsmm/capture/capture_mcu.py` |

## See also

- [`h04` cables](h04_imu_cable_assembly.md) and [`h04` schematic walkthrough](h04_imu_schematic_build_guide.md)
- [`h05` firmware](h05_microcontroller_firmware.md)
- [`cv02` IMU calibration](../calibration_validation/cv02_imu_calibration.md)
- [`an04` IMU analysis](../analysis/an04_imu_processing.md)

<!-- docs-reviewed: 2026-12-30 -->
