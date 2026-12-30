<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-FileCopyrightText: 2026 David Stebich
SPDX-License-Identifier: CC-BY-4.0
-->

# 01 — System architecture

How the parts of JTS-MM work together: the signal paths, the one clock, the rates, what a
session file holds and the ways the system runs. Read the [overview](00_overview.md) first.
The pages linked from each section hold the details.

## At a glance

- **One clock.** The RP2350A microcontroller on the HAT stamps every sEMG sample, every IMU
  report and every camera trigger with `t_master_us`, its microsecond time since boot.
- **Two paths into the Pi.** The HAT streams binary records over USB. The cameras deliver
  frames over CSI, and each frame is matched to the trigger pulse that exposed it.
- **Default rates of the recordings.** sEMG 4000 samples/s on six channels. IMU orientation
  requested at 390 Hz (about 355 Hz delivered) and acceleration at 250 Hz. Cameras at 40 Hz.
- **One file per take.** `session.h5` holds all streams on the master clock, plus the jaw,
  head and pointer poses when optical tracking runs during the take. No video is stored.

## 1. Block diagram

```mermaid
flowchart LR
  subgraph Subject [Participant]
    EMG[6 sEMG channels<br/>masseter, temporalis,<br/>digastric, left and right]
    DRL[DRL electrode<br/>forehead]
    IMU_MTA[IMU on the jaw array<br/>BNO085]
    IMU_CRA[IMU on the head array<br/>BNO085]
    Markers[ArUco tags DICT_4X4_50<br/>two per array]
  end

  subgraph HAT [Custom HAT]
    ADS[ADS1299<br/>sEMG converter]
    MCU[RP2350A<br/>master clock]
    Trig[Trigger buffer<br/>two outputs]
  end

  subgraph Pi [Raspberry Pi 5]
    Rec[jtsmm record]
    Store[session.h5]
    Viz[Live viewer]
  end

  Cams[Two IMX296 cameras<br/>global shutter]

  EMG --> ADS
  DRL --> ADS
  ADS -- SPI, DRDY --> MCU
  IMU_MTA -- I2C --> MCU
  IMU_CRA -- I2C via mux --> MCU
  MCU --> Trig
  Trig -- trigger cables --> Cams
  Markers -. seen by .-> Cams
  MCU -- USB records --> Rec
  Cams -- CSI frames --> Rec
  Rec --> Store
  Rec --> Viz
```

| Part | What it does | Details |
|------|--------------|---------|
| Electrodes and DRL | six bipolar sEMG channels and the bias electrode on the forehead | [`op02`](operations/op02_subject_preparation.md), [`h03` cables](hardware/h03_emg_cable_assembly.md) |
| ADS1299 | amplifies and converts the sEMG (24 bit, gain 6, 4000 samples/s) and signals each new sample with DRDY | [`h03`](hardware/h03_emg_frontend.md) |
| BNO085 IMUs | orientation from the on-chip fusion and acceleration, one on each array | [`h04`](hardware/h04_imu_subsystem.md) |
| RP2350A | master clock, reads the ADS1299 and the IMUs, generates the camera trigger, streams records | [`h05`](hardware/h05_microcontroller_firmware.md) |
| Cameras | expose on each trigger pulse, two modules on the Pi's CSI ports | [`h01`](hardware/h01_camera_subsystem.md), [`h06` cables](hardware/h06_trigger_cable_assembly.md) |
| `jtsmm record` | drains the USB records and the camera frames, aligns the clocks, tracks the tags, writes the session | [`s01`](software/s01_pi5_software_stack.md) |
| `biomech` | analyses the sessions of the studies | [`analysis/`](analysis/README.md) |

## 2. Signal paths

**sEMG.** Skin, Ag/AgCl electrode, shielded cable, the sEMG header on the HAT, the input
filter (series resistors, capacitors, ESD protection), the ADS1299, SPI to the RP2350A. The
RP2350A stamps each sample at its DRDY edge and sends it to the Pi in blocks.

**IMU.** The BNO085 fuses its sensors on the chip and raises an interrupt for each report.
The RP2350A stamps the interrupt and reads the report over I2C (the head IMU through an I2C
multiplexer).

**Cameras.** The RP2350A generates the trigger pulses with a PIO state machine and records
each pulse as a `TRIGGER_EVENT`. The pulse leaves the HAT at about 1.8 V through a buffer. The
InnoMaker cameras of the recordings need 3.3 to 5 V at their trigger input, so their cables
carry an NPN switch powered from the Pi's 3.3 V pin
([`h06` cables](hardware/h06_trigger_cable_assembly.md)). The Pi receives each frame with its
`SensorTimestamp` from libcamera and assigns it to its trigger pulse.

## 3. Timing

The single design rule of the time base: **there is one master clock, on the RP2350A, and every
record carries `t_master_us`.**

```mermaid
flowchart TB
  MCU["RP2350A timer<br/>t_master_us, 1 µs"]
  EMG["ADS1299<br/>stamp at DRDY"]
  IMUm["BNO085 jaw<br/>stamp at interrupt"]
  IMUc["BNO085 head<br/>stamp at interrupt"]
  TRIG["PIO trigger_gen<br/>TRIGGER_EVENT + trigger_id"]
  CAM["Cameras<br/>SensorTimestamp"]
  PI["Pi CLOCK_MONOTONIC<br/>affine map from pps handshakes"]

  MCU --> EMG
  MCU --> IMUm
  MCU --> IMUc
  MCU --> TRIG
  TRIG -->|trigger edge| CAM
  CAM -->|frame + SensorTimestamp| PI
  TRIG -->|USB record| PI
```

### 3.1 Clocks

1. **Master clock.** The 1 MHz hardware timer of the RP2350A (`time_us_64`). sEMG, IMU and
   trigger stamps are on it directly and never need a conversion.
2. **Pi clock.** Linux `CLOCK_MONOTONIC`. At the start and end of a take the recorder exchanges
   `pps` handshakes with the HAT (8 each by default, `host.capture.pps_samples`) and fits an
   affine map from Pi time to master time. Takes shorter than 30 s get an offset-only fit.
3. **Camera clock.** libcamera stamps each frame with `SensorTimestamp` on the Pi clock. The
   first frame of each camera is matched to the trigger pulse nearest its mapped time. Later
   frames follow the pulse sequence, checked against the `SensorTimestamp` intervals.

[`h06` synchronization](hardware/h06_synchronization.md) explains the design.
[`s06`](software/s06_time_synchronization.md) explains the implementation, and
[`an20`](analysis/an20_acquisition_quality.md) reports what the recordings achieved.

### 3.2 Rates

| Stream | Default | Notes |
|--------|---------|-------|
| sEMG | 4000 samples/s, six channels | profile `acquisition`. 250 to 4000 samples/s are supported, the firmware rejects 8000 and 16000 |
| IMU orientation (game rotation vector) | 390 Hz requested, about 355 Hz delivered | profile `kinematics_accel`, what both studies used. New studies: 200 Hz gives uniform 5 ms intervals ([`h04`](hardware/h04_imu_subsystem.md)) |
| IMU acceleration | 250 Hz | gyroscope and magnetometer reports are off by default |
| Camera trigger | 40 Hz, 12 ms pulse | `mcu.trigger.rate_hz`, 1 to 200 Hz. The pulse width sets the exposure |
| USB from the HAT | about 1.5 Mbit/s | sEMG records dominate. Binary records use a vendor bulk endpoint, text and commands the CDC serial port |

### 3.3 Achieved alignment

| Pair | Mechanism | Measured in the recordings |
|------|-----------|----------------------------|
| sEMG and IMU | both stamped by the same timer | the sEMG stamps scatter by about 10 µs (SD), [`h06`](hardware/h06_synchronization.md) |
| Cameras and master clock | trigger stamped on the master clock | residual of the time base 4.6 µs RMS pooled, [`an20`](analysis/an20_acquisition_quality.md) |
| Camera and camera | one shared trigger pulse | both expose on the same edge |
| Pi and master clock | `pps` handshakes, affine fit | in `/sync` of each session, [`s06`](software/s06_time_synchronization.md) |

## 4. Parameters and where to set them

All keys are in the recorder configuration `jtsmm.yaml` ([`s08`](software/s08_runtime_configuration.md)).
Each linked page is the source for its row.

| Parameter | Default | Range | Key | Source |
|-----------|---------|-------|-----|--------|
| sEMG rate | 4000 samples/s | 250, 500, 1000, 2000, 4000 | `mcu.emg.sample_rate_sps` | [`h03`](hardware/h03_emg_frontend.md) |
| sEMG gain | 6 | 1, 2, 4, 6, 8, 12, 24 | `mcu.emg.default_gain` | [`h03`](hardware/h03_emg_frontend.md) |
| sEMG reference | internal 4.5 V | fixed | | [`h03`](hardware/h03_emg_frontend.md) |
| Mains removal on the Pi | `track` | `track`, `notch`, `off` | `host.emg_filter.mains_mode` | [`s09`](software/s09_mains_removal.md) |
| IMU orientation rate | 390 Hz | up to the report's maximum | `mcu.imu_mta.reports.game_rotation_vector.rate_hz` and `mcu.imu_mta.fusion.rate_hz`, which must be equal (same for `imu_cra`) | [`h04`](hardware/h04_imu_subsystem.md) |
| IMU bus | I2C at 400 kHz | | `mcu.platform.i2c.hz` | [`h04`](hardware/h04_imu_subsystem.md) |
| Trigger rate and pulse | 40 Hz, 12 ms | 1 to 200 Hz | `mcu.trigger.rate_hz`, `mcu.trigger.pulse.width_us` | [`h06`](hardware/h06_synchronization.md) |
| Expected camera rate | 40 Hz | must match the trigger | `host.cameras.list[].trigger.expect_rate_hz` | [`h01`](hardware/h01_camera_subsystem.md) |
| Tag dictionary | ArUco `DICT_4X4_50`, 30 mm | any OpenCV ArUco dictionary | `markers` in `software/optical/etc/optical.yaml` | [`opt01`](optical/01_marker_setup.md) |

## 5. Data

### 5.1 Records over USB

Each record from the HAT has a fixed frame:

```
+---------+------+-----+----------------------+-------------------+--------+
| 55 AA   | TYPE | LEN | T_MASTER_US (8 byte) | PAYLOAD (LEN byte) | CRC16  |
+---------+------+-----+----------------------+-------------------+--------+
```

- `55 AA` is the sync word. After a framing error the receiver searches for it again.
- `TYPE` is the record class: sEMG block, IMU quaternion or acceleration, trigger event,
  heartbeat, `pps` reply, status and log.
- `T_MASTER_US` is the time of the first sample of a block, or the time of an event.
- `CRC16` is CRC-CCITT (polynomial `0x1021`, start value `0xFFFF`). A record with a bad CRC is
  dropped and counted.

The list of record types and their payloads is in [`h05` §3](hardware/h05_microcontroller_firmware.md#3-usb-protocol).

### 5.2 The session folder

`jtsmm record` writes one folder per take:

| File | Content |
|------|---------|
| `session.h5` | all streams, see below |
| `jtsmm.yaml`, `jtsmm.operator.yaml` | the configuration of the take and the operator's file it came from |
| `integrity.json`, `integrity.txt` | the integrity check run after the take ([`s02`](software/s02_data_pipeline.md)) |
| `reproduce.json`, `reproduce.sh` | the command line of the take, the command that repeats it with the stored configuration, the working folder and the record settings |
| `<experiment>_jts_config.json` | phase intervals for the jaw-tracking software, written when a protocol plan is walked |
| `preview/`, `preview_index.jsonl` | small JPEG previews of the cameras for each protocol phase |

Groups of `session.h5` (the full schema is in [`s02` §8](software/s02_data_pipeline.md)):

| Group | Content |
|-------|---------|
| `/emg` | raw samples, samples in µV, sequence numbers, lead-off status, `t_master_us` |
| `/imu_mta`, `/imu_cra` | quaternions and accelerations with their accuracy flags and their own `t_master_us` |
| `/triggers` | `t_master_us` and `trigger_id` of every pulse |
| `/cameras/cam0`, `/cameras/cam1` | per frame the index, `SensorTimestamp`, assigned `trigger_id` and `t_master_us` |
| `/optical` | poses of jaw, head and pointer arrays, per-tag corners and tracking quality (with optical tracking during the take) |
| `/phases`, `/events` | protocol phases and operator notes |
| `/sync` | clock fits and drop counts |
| `/meta` | configuration, firmware version, hashes, participant code |

Without stored video a session stays small. A motion take of about 5 min is about 130 MB.
Camera frames are kept only when asked for, for example by the camera calibration or by
`optical track --persist-frames` ([`s07`](software/s07_visualization_storage.md)).

## 6. Ways to run the system

| Mode | Command | Purpose |
|------|---------|---------|
| Bench | `jtsmm record --no-emg-check` | bring-up and noise tests without a participant. `session.mode: bench` only labels the file (`/meta/mode`). `mcu.emg.test_signal.enabled` feeds the internal test signal |
| Camera calibration | `optical calibrate` | intrinsics and extrinsics, writes `calibration_bundle.h5` ([`cv01`](calibration_validation/cv01_camera_calibration.md)) |
| IMU mounting calibration | `jtsmm imu calibrate` | rotation between each IMU and its array ([`cv02`](calibration_validation/cv02_imu_calibration.md)) |
| Pointer tip calibration | `jtsmm ct-calibrate` | tip of the pointer by pivoting ([`opt03`](optical/03_pose_estimation_and_output.md), [`s08`](software/s08_runtime_configuration.md)) |
| MVC | `jtsmm record --mvc` | sEMG reference contractions, one take per participant ([`cv03`](calibration_validation/cv03_emg_setup_mvc.md)) |
| Acquisition | `jtsmm record` | the motion take with all streams ([`op01`](operations/op01_setup_checklist.md)) |
| Live view and replay | `jtsmm view`, `jtsmm replay <session.h5>` | live signals in the browser, or a recorded session ([`op05`](operations/op05_remote_viewer.md)) |

Recording is never blocked by the viewer. The viewer drops frames when it falls behind.

## 7. Main design choices

| Choice | Picked | Alternatives | Reason |
|--------|--------|--------------|--------|
| Computer | Raspberry Pi 5 (8 GB) | Pi 4, Jetson, small PC | cost, two CSI ports, the HAT format |
| Microcontroller | RP2350A on the HAT | STM32, Teensy, ESP32-S3 | low cost, deterministic timing with PIO, no radio near the analog parts |
| sEMG converter | ADS1299 | ADS131M08, discrete amplifier and ADC | the converter of OpenBCI, proven in biopotential work, 8 channels for 6 sEMG and the DRL |
| IMU | BNO085 | ICM-42688-P with own fusion | fusion on the chip, wide availability |
| Cameras | IMX296 global shutter with trigger input | webcams, USB3 machine-vision cameras | external trigger, CSI, libcamera support |
| Time base | microcontroller as master, hardware trigger | PTP, IEEE 1588 cameras | cost and simplicity |
| Storage | HDF5 | rosbag2, MCAP | compatible with the JTS package, read by SciPy and h5py |
| Software | Python with libcamera and OpenCV, a C++ backend for the USB stream | ROS 2 | faster to build, no middleware needed |

## 8. Room for extension

- **More analog inputs.** Two ADS1299 channels are free. CH7 is powered down and CH8 carries
  the bias drive, so a new input needs a change of the firmware and the input network.
- **Wireless.** The record framing does not depend on USB and could run over another link.
- **Control output for an exoskeleton.** The RP2350A has free GPIO and PIO state machines.
- **Third IMU.** The HAT has a third IMU connector (`J_IMU_DP1`). The firmware does not
  support a third IMU yet, and pin 7 of this connector carries the shield of the sEMG cables.

## See also

[`00` overview](00_overview.md), [`s01` software stack](software/s01_pi5_software_stack.md),
[`h00` build guide](hardware/h00_build_guide.md), [`h06` synchronization](hardware/h06_synchronization.md),
[`s02` data pipeline](software/s02_data_pipeline.md).

<!-- docs-reviewed: 2026-12-17 -->
