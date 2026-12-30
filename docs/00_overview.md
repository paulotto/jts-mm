<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# 00 — System overview

What JTS-MM is, why it was built, and the principles behind its design. Read this first, then
the [architecture](01_architecture.md).

## At a glance

- **What it is.** An open-source, low-cost system that records jaw motion, the activity of the
  jaw muscles and the motion of the jaw and head on one clock. It runs on a Raspberry Pi 5 with
  a custom board (the HAT).
- **What it records.** The pose of the mandible relative to the head from two triggered
  global-shutter cameras and printed ArUco tags. Six channels of surface EMG (sEMG) of the
  digastric, masseter and temporalis muscles on both sides. The orientation and acceleration of
  the jaw and the head from two inertial measurement units (IMUs).
- **What it costs.** About 884 EUR for one system as built, 936 EUR with the optional items
  ([`hardware/bom/bom.yaml`](../hardware/bom/bom.yaml), [`02`](02_components_bom.md)).
- **What it was used for.** A data set of jaw function in 13 adults
  ([`experiments/dataset_study`](../experiments/dataset_study/README.md)) and a validation of
  the system against Qualisys motion capture and Delsys sEMG
  ([`experiments/jtsmm_validation`](../experiments/jtsmm_validation/README.md)).

## 1. The idea

JTS-MM extends the open-source jaw tracking system (JTS) of P.-O. Müller et al., IEEE SENSORS
2025 ([paulotto/jaw_tracking_system](https://github.com/paulotto/jaw_tracking_system)). JTS
tracks the jaw with a Qualisys Oqus motion-capture system (precision (182 ± 47) µm at 200 Hz).
JTS-MM replaces the Qualisys cameras with two low-cost cameras and adds sEMG and IMUs, all
stamped by one microcontroller clock. The goal is the data needed to design jaw exoskeletons
for exercise therapy and to recognize what movement the user intends.

## 2. Why these changes

- **Muscle activity next to motion.** Kinematics show what the jaw did. sEMG shows which
  muscles drove it, and possibly before the motion begins. Whether jaw-muscle activity leads
  the opening was one of the questions of the data-set study (claim C2 in the
  [glossary](analysis/README.md#glossary)).
- **An instrument other labs can build.** A Qualisys system costs tens of thousands of euros
  and is proprietary. JTS-MM uses parts that can be bought for under 1000 EUR, and every
  design file is open.
- **A second motion modality.** IMUs on the jaw and head measure motion without a camera. They
  can cross-check the optical pose, and a wearable device would rely on them.
- **A custom board instead of an EMG product.** The commercial OpenBCI Cyton board costs about
  1000 USD and carries features this system does not need (radio, SD card). The HAT puts the
  same EMG converter (TI ADS1299) next to the IMU inputs, the camera trigger and the clock, for
  about 100 EUR per assembled board ([`02`](02_components_bom.md#1-cost-of-one-system-as-recorded) §1).

## 3. JTS and JTS-MM compared

| | JTS (IEEE SENSORS 2025) | JTS-MM |
|---|---|---|
| Optical tracking | Qualisys Oqus, three cameras, retroreflective markers, 200 Hz | two global-shutter cameras (InnoMaker IMX296) on the Pi, triggered at 40 Hz, ArUco tags `DICT_4X4_50` of 30 mm, two per array |
| sEMG | none | six channels, ADS1299, 4000 samples/s |
| IMU | none | two BNO085, on the jaw array and the head array |
| Computer | PC with Qualisys Track Manager | Raspberry Pi 5 with the HAT |
| Time base | the Qualisys clock | the microcontroller clock of the HAT, every record carries `t_master_us` |
| Storage | Qualisys export, analysed with the JTS package | one HDF5 file per session ([`s02`](software/s02_data_pipeline.md)) |
| Analysis | JTS Python package | the JTS package for landmarks and kinematics (through its `aruco_camera` data source, [`opt04`](optical/04_migration_from_qualisys.md)), plus `biomech` for the studies ([`analysis/`](analysis/README.md)) |

The tracked parts keep their roles: the jaw array on the teeth (mandibular tracking array,
MTA), the head array (cranial reference array, CRA), and the pointer that marks the anatomical
landmarks. Their printed versions carry the tags and an IMU
([`h11`](hardware/h11_mechanical_parts.md)).

## 4. Scope

**Built and used:**
- optical tracking with two triggered cameras, sEMG and two IMUs on one clock;
- the recorder software on the Pi, the firmware of the HAT, and the analysis software;
- the comparison with Qualisys and Delsys in two participants (systems study) and the data set
  of 13 adults.

**Not part of this system:**
- wireless or wearable operation. The HAT sits next to the participant on a cable;
- medical-device certification. JTS-MM is a research instrument. The safety measures it does
  take are in [`h07`](hardware/h07_power_grounding_safety.md) and
  [`op04`](operations/op04_emg_study_safety_sop.md);
- an exoskeleton or its control loop. JTS-MM records the data such a device needs;
- force or pressure sensing.

## 5. Design principles

1. **Open.** Schematics, board layout, firmware, software and documentation are released under
   open licences, and the release states the licence of every file. Parts are off the shelf.
2. **Low cost.** One system for under 1000 EUR. The largest items are the Pi with its power supply, the HAT and the
   cameras.
3. **Replicable.** A lab with an experienced builder can build a working copy from these docs,
   including the board order ([`h00`](hardware/h00_build_guide.md)).
4. **One clock.** The microcontroller of the HAT is the only clock. Every sample, frame and IMU
   report carries its time stamp, so the analysis never has to guess the alignment
   ([`h06`](hardware/h06_synchronization.md)).
5. **Compatible.** Sessions can be analysed with the JTS package of the first system.

## 6. Terms

JTS: the first-generation jaw tracking system. JTS-MM: this system (multimodal). MTA:
mandibular tracking array (jaw array). CRA: cranial reference array (head array). HAT:
"hardware attached on top", a board that sits on the Raspberry Pi's 40-pin header. AFE: analog
front end. DRDY: the data-ready signal of the EMG converter. DRL: driven right leg, the bias
electrode of the sEMG. More names and the hardware stack: [`docs/README.md`](README.md#naming-and-the-hardware-stack).

## See also

[`01` architecture](01_architecture.md), [`02` bill of materials](02_components_bom.md),
[`h00` build guide](hardware/h00_build_guide.md), [glossary of the analysis codes](analysis/README.md#glossary).

<!-- docs-reviewed: 2026-12-17 -->
