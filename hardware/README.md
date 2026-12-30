<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# Hardware

The physical instrument, with the HAT on the Raspberry Pi 5, two cameras, two IMUs on printed
arrays, the teeth attachment, the calibration parts and the bill of materials.

<p>
<img src="../docs/media/hat_top.png" alt="The top side of the JTS-MM HAT, KiCad 3-D render of the populated board" width="49%">
<img src="../docs/media/hat_bottom.png" alt="The bottom side of the JTS-MM HAT with the RP2350 microcontroller, its flash and the power regulators" width="49%">
</p>

*The HAT, top side (left) and bottom side (right), KiCad 3-D renders.*

## How the parts fit

The jaw array sits on the lower teeth through the teeth attachment, and the head array is worn
on the head. Each array carries two ArUco tags and one BNO085 IMU. Two global-shutter cameras
see the tags, and six sEMG channels run from electrodes on the masticatory muscles to the HAT.
The HAT sits on the Raspberry Pi 5 (in the recordings above an M.2 HAT+ with an NVMe drive for
the sessions; the drive is optional). Its RP2350 microcontroller triggers the cameras, reads the sEMG front end and the
IMUs, and stamps every sample on one master clock
([`docs/01_architecture.md`](../docs/01_architecture.md)).
The docs use several names for the same part (jaw array, mouth marker, MTA and so on). The
[naming table](../docs/README.md#naming-and-the-hardware-stack) lists them.

<p align="center">
<img src="../docs/media/fit.webp" alt="Animation of the worn system on a head model with the masticatory muscles and sEMG electrodes. The teeth attachment and the jaw array go onto the lower teeth, the head array onto the forehead, the pointer marks eight landmarks, coordinate frames appear, the view pulls back to the recorder and the two cameras in front of the head with the cables, then the jaw opens and closes as measured while the sEMG and opening-angle signals of that take run beside it, and a summary shows the worn system, the recorder and the measured paths together" width="960">
</p>

*How the parts are worn: sEMG electrodes, teeth attachment, jaw and head arrays, the landmarks
marked with the pointer, the recorder and the two cameras, then an opening and closing of
participant P8 at half speed beside its sEMG and opening angle. The head is the generic CC0
"Human Base Meshes" model of Blender Studio, and the logos are marks of their owners. Details in
[`scripts/media/README.md`](../scripts/media/README.md). Video: [`fit.mp4`](../docs/media/fit.mp4).*

<p>
<img src="../docs/media/rig.webp" alt="The recorder on the lab table with two cameras on wooden mounts, the HAT on the Raspberry Pi, the head and jaw arrays with their IMUs and the pointer" width="58%">
<img src="../docs/media/worn.webp" alt="A participant wearing the head array on the forehead and the jaw array on the lower teeth, with the sEMG electrodes over the temporalis, the masseter and the digastric and their cables; eyes blurred" width="38%">
</p>

*Left, the recorder with its two cameras, the arrays and the pointer on the lab table. Right, the
system as worn in a test session of a comparison participant, with the sEMG electrodes over the
temporalis, the masseter and the anterior digastric (eyes blurred, as in the systems paper).*

## Contents

| Part | What it is | Files | Design notes |
|---|---|---|---|
| HAT | ADS1299 sEMG front end, RP2350 master clock and trigger generator, IMU and camera-trigger connectors, power tree, HAT+ ID EEPROM | [`hardware/jtsmm_hat/`](jtsmm_hat/README.md), schematic [`jtsmm_hat_schematics.pdf`](jtsmm_hat_schematics.pdf) | [`h02`](../docs/hardware/h02_custom_hat_shield.md), [`h03`](../docs/hardware/h03_emg_frontend.md), [`h07`](../docs/hardware/h07_power_grounding_safety.md) |
| Cameras | two global-shutter cameras with the Sony IMX296 sensor and an external trigger input (recordings: InnoMaker modules with 6 mm CS-mount lenses in metal holders), on the Pi's two CSI ports, each triggered by the HAT through a twisted-pair cable (for the InnoMaker modules with an NPN switch, because their trigger input needs 3.3 to 5 V) | configuration in [`software/optical/etc/`](../software/optical/etc/), trigger cables in [`h06` cables](../docs/hardware/h06_trigger_cable_assembly.md), schematic of the cable with the NPN switch in [`trigger_cable/`](trigger_cable/README.md) | [`h01`](../docs/hardware/h01_camera_subsystem.md), [`h06`](../docs/hardware/h06_synchronization.md) |
| sEMG cables | three shielded 2-channel cables (Belden 8723) and a DRL lead, hand-soldered with electrode snaps and Dupont sockets, for disposable Ag/AgCl electrodes | assembly guide | [`h03` cables](../docs/hardware/h03_emg_cable_assembly.md), [`op02`](../docs/operations/op02_subject_preparation.md) (placement) |
| IMUs | two BNO085 breakouts (Adafruit 4754), one on each array, shielded 7-pin cables to the HAT | cable assembly in the design notes | [`h04`](../docs/hardware/h04_imu_subsystem.md), [`h04` cable](../docs/hardware/h04_imu_cable_assembly.md) |
| Markers | printable ArUco tag images of `DICT_4X4_50`, IDs 0 to 9 (the head array uses 1 and 8). The tags of the jaw array (13, 17) and the pointer (20, 22) come from `optical markers --ids …`. The recordings printed all tags at 30 mm into the parts | [`markers/`](markers/) | [`optical/01`](../docs/optical/01_marker_setup.md) |
| Printed parts | teeth attachment, jaw and head arrays, pointer, pivot cup, trueness ladder and array (FreeCAD, STL, print records) | [`mechanical/`](mechanical/README.md) | [`h11`](../docs/hardware/h11_mechanical_parts.md) |
| Bill of materials | one system as recorded, per group with prices including VAT | [`bom/bom.yaml`](bom/bom.yaml) | [`02_components_bom.md`](../docs/02_components_bom.md), [`04_component_catalog.md`](../docs/04_component_catalog.md) |
| Bench results | sEMG noise with shorted inputs and electrode-impedance captures per channel, and the pivot test of the pointer (`pivot_simultaneous.*`) | [`bench/tables/`](bench/tables/) | made by [`scripts/bench/`](../scripts/bench/) |

### Printed parts in use

<picture>
<source media="(prefers-color-scheme: dark)" srcset="../docs/media/parts_dark.png">
<img src="../docs/media/parts.png" alt="Renders of the printed parts in three rows: the teeth attachment, jaw array, head array, pointer and pivot cup of the dataset study, the teeth attachment, jaw array, head arrays of T1 and T2 and pointer of the systems study, then the pivot cup, trueness ladder and trueness array of the systems study, each with its version, size and printed mass">
</picture>

The figure is generated from [`mechanical/parts.yaml`](mechanical/parts.yaml), which states the
version of each part that each study used. Superseded design variants are listed in the
[parts table](mechanical/README.md#parts-and-versions). An interactive 3-D view of the parts is
[`docs/media/parts_3d.html`](../docs/media/parts_3d.html). GitHub shows this file as source, so
open it from a local checkout through a web server (`python3 -m http.server` in the repository
root, then `http://127.0.0.1:8000/docs/media/parts_3d.html`).

### Cost

[`bom/bom.yaml`](bom/bom.yaml) is the only source of the cost values in the papers. Its groups
are the Raspberry Pi 5 with power and storage, the HAT fabrication (an order of five boards) and parts,
sEMG electrodes and leads, the IMUs, the cameras, filament and cleaning, cables and ties, and
consumables. The total is about 884 EUR, and about 936 EUR with the optional SSD, its M.2 HAT+
and stacking extension and the HAT's ID EEPROM, with prices of late 2025 and early 2026 (as
bought where known, otherwise catalog estimates) and an uncertainty of 20 %.
The groups and the total come from the file (without and with the optional items):

```bash
software/jtsmm/.venv/bin/python -c "
from biomech import hwbom
g = hwbom.groups_frame(hwbom.load())
print(g[['group_id', 'cost_min', 'cost_max']].round(0).to_string(index=False))
print('total', round(g.cost_min.sum()), round(g.cost_max.sum()))"
```

## How to build

The step-by-step guide is [`docs/hardware/h00_build_guide.md`](../docs/hardware/h00_build_guide.md).
In short:

1. **Parts.** Buy what [`bom/bom.yaml`](bom/bom.yaml) lists.
2. **HAT.** Order the board, solder the Pi socket and the sEMG pin headers, check the rails
   ([`jtsmm_hat/README.md`](jtsmm_hat/README.md)).
3. **Pi stack and power.** Pi 5 with the HAT on standoffs (optionally an M.2 HAT+ with an SSD
   in between, then on a 13.3 mm stacking extension), a USB cable from the HAT to the Pi.
   Battery power with participants. Install the recorder ([`software/jtsmm/README.md`](../software/jtsmm/README.md)).
4. **Firmware.** Build and flash it; mind the SWD pin order
   ([`firmware/jtsmm/README.md`](../firmware/jtsmm/README.md)).
5. **Cameras.** Two IMX296 global-shutter cameras on the CSI ports, with twisted-pair trigger
   cables from the HAT ([`h06_trigger_cable_assembly.md`](../docs/hardware/h06_trigger_cable_assembly.md)).
6. **Printed parts.** Print the arrays in a biocompatible filament with their tags in two
   colours, fit the pointer's dart
   point and the head strap ([`mechanical/`](mechanical/README.md)).
7. **IMU cables.** Solder them to the breakouts, crimp the 7-pin plugs, fix the IMUs with cable
   ties ([`h04_imu_cable_assembly.md`](../docs/hardware/h04_imu_cable_assembly.md)).
8. **sEMG cables.** Three shielded 2-channel cables, the DRL lead and the shield wire
   ([`h03_emg_cable_assembly.md`](../docs/hardware/h03_emg_cable_assembly.md)).
9. **Calibrate and record.** Cameras, pointer tip and IMU mounting
   ([`docs/calibration_validation/`](../docs/calibration_validation/cv01_camera_calibration.md)),
   then the session checklist ([`op01_setup_checklist.md`](../docs/operations/op01_setup_checklist.md)).

### Cables

Where each cable plugs in: the [connector map](../docs/media/assembly/hat_connectors.png) of the build guide ([`h00` §2](../docs/hardware/h00_build_guide.md#2-hat)).

| Cable | From the HAT | To | Made of | Guide |
|---|---|---|---|---|
| sEMG, three cables | `J_EMG_P1`, `J_EMG_N1` (2.54 mm pins, Dupont sockets) | electrode snaps, two channels per cable | Belden 8723, two shielded pairs | [`h03` cables](../docs/hardware/h03_emg_cable_assembly.md) |
| DRL lead | `J_EMG_DRL1` | electrode snap on the forehead | HELU SiF 0.25 mm² | [`h03` cables](../docs/hardware/h03_emg_cable_assembly.md) |
| sEMG shield wire | `J_IMU_DP1` pin 7 (`AGND`) | drain wires of the three sEMG cables | thin stranded wire | [`h03` cables](../docs/hardware/h03_emg_cable_assembly.md) |
| IMU, two cables | `J_IMU_MTA1`, `J_IMU_CRA1` (7-pin JST-SH) | BNO085 breakout pads | LAPP LiYCY (TP) 3 × 2 × 0.14 mm² | [`h04` cables](../docs/hardware/h04_imu_cable_assembly.md) |
| Camera trigger, two cables | `J_TRIG_CSI1`, `J_TRIG_CSI2` (2-pin JST-SH); with the NPN switch also Pi header pin 1 or 17 (3V3) | Trig+ / Trig− pins of the cameras | two 28 AWG wires, twisted; for camera inputs that need 3.3 to 5 V (InnoMaker) with an NPN transistor and a resistor | [`h06` cables](../docs/hardware/h06_trigger_cable_assembly.md), [`trigger_cable/`](trigger_cable/README.md) |
| USB | `J_USB1` (USB-C) | a USB port of the Pi | standard USB cable | [`h00` §3](../docs/hardware/h00_build_guide.md#3-raspberry-pi-stack-and-power) |
| Camera ribbons | — | Pi 5 camera ports | 22-pin CSI ribbons | [`h00` §6](../docs/hardware/h00_build_guide.md#6-cameras) |

## See also

Up: [repository overview](../README.md). Next: [`firmware/jtsmm/`](../firmware/jtsmm/README.md),
[`software/`](../software/README.md), the hardware design notes in
[`docs/hardware/`](../docs/README.md#hardware-hardware). Planned changes of the board and the
parts: [`IMPROVEMENTS.md`](../IMPROVEMENTS.md).
