<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-FileCopyrightText: 2026 David Stebich
SPDX-License-Identifier: CC-BY-4.0
-->

# 01 — System architecture

How the parts of JTS-MM work together, from the electrodes and cameras to the recorded file. The
linked pages hold the details.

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

| Part | Task | Details |
|---|---|---|
| Electrodes | pick up six sEMG channels, plus one bias electrode on the forehead | [op02](operations/op02_subject_preparation.md) |
| ADS1299 | amplifies and converts the sEMG | [h03](hardware/h03_emg_frontend.md) |
| BNO085 IMUs | give orientation and acceleration of jaw and head | [h04](hardware/h04_imu_subsystem.md) |
| RP2350A | holds the clock, reads the sensors, triggers the cameras | [h05](hardware/h05_microcontroller_firmware.md) |
| Cameras | take one picture per trigger pulse | [h01](hardware/h01_camera_subsystem.md) |
| `jtsmm record` | aligns the clocks, tracks the tags, writes the file | [s02](software/s02_data_pipeline.md) |
| `biomech` | analyses the recordings | [analysis](analysis/README.md) |

## 2. Signal paths

- **sEMG.** The signal runs from the skin through a shielded cable and an input filter to the
  ADS1299. The microcontroller stamps each sample and sends the samples to the Pi in blocks.
- **IMU.** The sensor computes its orientation on the chip and signals each new report. The
  microcontroller stamps the signal and reads the report over I2C.
- **Cameras.** The microcontroller sends one trigger pulse to both cameras and records its time.
  The frames go straight to the Pi, which assigns each one to its pulse.

> [!NOTE]
> The HAT sends the trigger at about 1.8 V. The InnoMaker cameras of the recordings need 3.3 to
> 5 V, so their cables contain a small transistor switch
> ([trigger cables](hardware/h06_trigger_cable_assembly.md)).

## 3. Timing

There is one master clock, the 1 MHz timer of the microcontroller. Every record carries its time as
`t_master_us`.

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

1. **Master clock.** sEMG, IMU and trigger times are on it from the start.
2. **Clock of the Pi.** The recorder exchanges handshakes with the HAT at the start and end of a
   take and fits a line between both clocks. Takes under 30 s get a constant offset.
3. **Camera clock.** Each frame carries a time on the Pi's clock. The first frame is matched to the
   nearest trigger pulse, and the following frames follow the pulse sequence.

[h06](hardware/h06_synchronization.md) explains the design,
[s06](software/s06_time_synchronization.md) the software, and
[an20](analysis/an20_acquisition_quality.md) what the recordings achieved.

### 3.2 Rates

| Stream | Rate in the recordings | Can be set to |
|---|---|---|
| sEMG | 4000 samples/s, six channels | 250 to 4000 samples/s |
| IMU orientation | 390 Hz requested, about 350 Hz delivered | 200 Hz recommended for new studies ([h04](hardware/h04_imu_subsystem.md)) |
| IMU acceleration | 250 Hz requested | see [h04](hardware/h04_imu_subsystem.md) |
| Cameras | 40 Hz, 12 ms exposure | 1 to 200 Hz trigger |

## 4. Settings

The recorder reads all settings from one file, `jtsmm.yaml`. Every key is explained in
[s08](software/s08_runtime_configuration.md).

## 5. Data

### 5.1 Records over USB

The HAT sends binary records of about 1.5 Mbit/s in total. Each record has the same frame.

```
+---------+------+-----+----------------------+--------------------+--------+
| 55 AA   | TYPE | LEN | T_MASTER_US (8 byte) | PAYLOAD (LEN byte) | CRC16  |
+---------+------+-----+----------------------+--------------------+--------+
```

A record with a wrong checksum is dropped and counted. The record types are in
[h05 §3](hardware/h05_microcontroller_firmware.md#3-usb-protocol).

### 5.2 The session folder

`jtsmm record` writes one folder per take. No video is stored, so a take of 5 minutes needs only
about 130 MB.

| File | Content |
|---|---|
| `session.h5` | all signals and poses on the master clock ([format](software/s02_data_pipeline.md#8-hdf5-schema)) |
| `jtsmm.yaml`, `jtsmm.operator.yaml` | configuration of the take, and the operator's file behind it |
| `integrity.json`, `integrity.txt` | result of the automatic check after the take |
| `reproduce.json`, `reproduce.sh` | the command that repeats the take with the same settings |
| `<experiment>_jts_config.json` | times of the protocol phases for the JTS package |
| `preview/`, `preview_index.jsonl` | small camera previews of each phase |

## 6. Ways to run the system

| Mode | Command | Details |
|---|---|---|
| Bench test without electrodes | `jtsmm record --no-emg-check` | [op06](operations/op06_config_hardware_validation.md) |
| Camera calibration | `optical calibrate` | [cv01](calibration_validation/cv01_camera_calibration.md) |
| IMU mounting calibration | `jtsmm imu calibrate` | [cv02](calibration_validation/cv02_imu_calibration.md) |
| Pointer calibration | `jtsmm ct-calibrate` | [opt03](optical/03_pose_estimation_and_output.md) |
| Reference contractions | `jtsmm record --mvc` | [cv03](calibration_validation/cv03_emg_setup_mvc.md) |
| Motion recording | `jtsmm record` | [op01](operations/op01_setup_checklist.md) |
| Live view or replay | `jtsmm view`, `jtsmm replay <session.h5>` | [op05](operations/op05_remote_viewer.md) |

The live view never blocks a recording. It drops frames when it falls behind.

## 7. Main design choices

| Choice | Picked | Reason |
|---|---|---|
| Computer | Raspberry Pi 5 (8 GB) | low cost, two camera ports |
| Microcontroller | RP2350A | exact trigger timing, no radio near the sEMG input |
| sEMG converter | ADS1299 | made for biosignals, eight channels |
| IMU | BNO085 | computes the orientation on the chip |
| Cameras | IMX296, global shutter | external trigger, supported on the Pi |
| Clock | microcontroller with hardware trigger | simple and cheap |
| File format | HDF5 | readable in Python and by the JTS package |
| Software | Python with a C++ part for the USB stream | quick to develop, fast enough |

## 8. Room for extension

- **More sEMG channels.** Two converter channels are free, but using them needs changes to the
  firmware and the input circuit.
- **A third IMU.** The connector `J_IMU_DP1` exists. The firmware does not support it yet, and its pin
  7 carries the shield of the sEMG cables.
- **Control of a device.** The microcontroller has free pins and state machines.

## See also

[Overview](00_overview.md), [synchronization](hardware/h06_synchronization.md),
[session file](software/s02_data_pipeline.md), [build guide](hardware/h00_build_guide.md).

<!-- docs-reviewed: 2026-12-30 -->
