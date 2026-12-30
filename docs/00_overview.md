<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# 00 — System overview

JTS-MM records how the jaw moves and what its muscles do, on one common clock. This page explains
what the system is, why it was built and what it does not do.

## 1. What it is

A Raspberry Pi 5 with a custom board (the HAT) records three kinds of signals together.

| Signal | How |
|---|---|
| Jaw motion relative to the head | two triggered cameras and printed tags on the teeth and the forehead |
| Muscle activity (sEMG) | six channels over the masseter, temporalis and digastric muscles on both sides |
| Orientation and acceleration | one inertial measurement unit (IMU) on the jaw and one on the head |

One system costs about 884 EUR as built, or 936 EUR with the optional items
([parts and cost](02_components_bom.md)). Two studies have used it, a
[data set of 13 adults](../experiments/dataset_study/README.md) and a
[validation against Qualisys and Delsys](../experiments/jtsmm_validation/README.md).

## 2. Why it was built

- **Motion alone is not enough.** Motion shows what the jaw did. Muscle activity shows which
  muscles drove it. Designing a jaw exoskeleton needs both.
- **Other labs should be able to build it.** A commercial motion capture system costs tens of
  thousands of euros. JTS-MM uses parts anyone can buy, and all design files are open.
- **A wearable device has no cameras.** The IMUs measure motion without them and can be compared
  with the cameras.

JTS-MM continues our earlier camera-only system
([IEEE SENSORS 2025](https://doi.org/10.1109/SENSORS59705.2025.11330651)).

## 3. JTS and JTS-MM compared

| | JTS (2025) | JTS-MM |
|---|---|---|
| Cameras | three Qualisys Oqus, 200 Hz | two low-cost global-shutter cameras, 40 Hz |
| Markers | retroreflective spheres | printed ArUco tags of 30 mm |
| sEMG | none | six channels, 4000 samples/s |
| IMU | none | two BNO085 |
| Computer | PC | Raspberry Pi 5 with the HAT |
| Clock | Qualisys | microcontroller on the HAT |
| Storage | Qualisys export | one HDF5 file per recording |

## 4. Design principles

1. **Open.** Hardware, firmware, software and documentation have open licences.
2. **Low cost.** One system costs less than 1000 EUR.
3. **Replicable.** An experienced builder can make a copy with the
   [build guide](hardware/h00_build_guide.md).
4. **One clock.** The microcontroller stamps every sample and every camera trigger
   ([synchronization](hardware/h06_synchronization.md)).
5. **Compatible.** The recordings also work with the analysis package of the first system
   ([opt04](optical/04_migration_from_qualisys.md)).

## 5. What it is not

> [!WARNING]
> JTS-MM is a research instrument and not a certified medical device. Its safety measures and
> their limits are in [h07](hardware/h07_power_grounding_safety.md) and
> [op04](operations/op04_emg_study_safety_sop.md).

It is not wireless, since the HAT sits next to the participant on cables. It is not an
exoskeleton and contains no control loop. It does not measure force or pressure.

## See also

[Architecture](01_architecture.md), [build guide](hardware/h00_build_guide.md),
[names and terms](README.md#naming-and-the-hardware-stack).

<!-- docs-reviewed: 2026-12-30 -->
