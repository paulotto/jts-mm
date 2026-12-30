<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# Hardware

Everything physical of JTS-MM is in this folder: the circuit board, the printed parts, the cables and
the list of what to buy. To build the system, follow the
[build guide](../docs/hardware/h00_build_guide.md).

<p>
<img src="../docs/media/hat_top.png" alt="The top side of the JTS-MM HAT, KiCad 3-D render of the populated board" width="49%">
<img src="../docs/media/hat_bottom.png" alt="The bottom side of the JTS-MM HAT with the RP2350 microcontroller, its flash and the power regulators" width="49%">
</p>

*The JTS-MM circuit board (HAT), top side (left) and bottom side (right), KiCad renders.*

## How the parts fit

- **Jaw array and head array** are printed parts with two tags and one IMU each. The jaw array sits
  on the lower teeth, the head array on the forehead.
- **Two cameras** see the tags of both arrays.
- **Six pairs of electrodes** measure the activity of the masticatory muscles (sEMG).
- **The HAT** sits on a Raspberry Pi 5. It triggers the cameras, reads electrodes and IMUs, and
  stamps every sample on one clock.

The docs use several names for the same part, for example jaw array, mouth marker and MTA. The
[naming table](../docs/README.md#naming-and-the-hardware-stack) lists them.

<p align="center">
<img src="../docs/media/fit.webp" alt="Animation of the worn system on a head model with the masticatory muscles and sEMG electrodes. The teeth attachment and the jaw array go onto the lower teeth, the head array onto the forehead, the pointer marks eight landmarks, coordinate frames appear, the view pulls back to the recorder and the two cameras in front of the head with the cables, then the jaw opens and closes as measured while the sEMG and opening-angle signals of that take run beside it, and a summary shows the worn system, the recorder and the measured paths together" width="960">
</p>

*How the parts are worn, with an opening and closing of participant P8 at half speed. The head is the
generic CC0 "Human Base Meshes" model of Blender Studio, and the logos are marks of their owners
([details](../scripts/media/README.md), [video](../docs/media/fit.mp4)).*

<p>
<img src="../docs/media/rig.webp" alt="The recorder on the lab table with two cameras on wooden mounts, the HAT on the Raspberry Pi, the head and jaw arrays with their IMUs and the pointer" width="58%">
<img src="../docs/media/worn.webp" alt="A participant wearing the head array on the forehead and the jaw array on the lower teeth, with the sEMG electrodes over the temporalis, the masseter and the digastric and their cables; eyes blurred" width="38%">
</p>

*Left, the recorder with two cameras, the arrays and the pointer. Right, the system as worn in a test
session (eyes blurred).*

## Contents

| Part | What it is | Files | Read more |
|---|---|---|---|
| HAT | circuit board for sEMG, IMUs, camera trigger and clock | [`jtsmm_hat/`](jtsmm_hat/README.md), [schematic](jtsmm_hat_schematics.pdf) | [`h02`](../docs/hardware/h02_custom_hat_shield.md) |
| Printed parts | teeth attachment, jaw and head array, pointer, pivot cup | [`mechanical/`](mechanical/README.md) | [`h11`](../docs/hardware/h11_mechanical_parts.md) |
| Bill of materials | what to buy for one system, with prices | [`bom/bom.yaml`](bom/bom.yaml) | [`02`](../docs/02_components_bom.md), [`04`](../docs/04_component_catalog.md) |
| Cameras | two global-shutter cameras (Sony IMX296) with trigger input | [settings](../software/optical/etc/) | [`h01`](../docs/hardware/h01_camera_subsystem.md) |
| Trigger cable | schematic of the cable with NPN switch | [`trigger_cable/`](trigger_cable/README.md) | [`h06` cables](../docs/hardware/h06_trigger_cable_assembly.md) |
| IMUs | two BNO085 boards (Adafruit 4754) | | [`h04`](../docs/hardware/h04_imu_subsystem.md) |
| Tag images | ArUco `DICT_4X4_50`, IDs 0 to 9 | [`markers/`](markers/) | [`opt01`](../docs/optical/01_marker_setup.md) |
| Bench results | sEMG noise, electrode impedance, pivot test | [`bench/tables/`](bench/tables/) | [`scripts/bench/`](../scripts/bench/) |

### Printed parts in use

<picture>
<source media="(prefers-color-scheme: dark)" srcset="../docs/media/parts_dark.png">
<img src="../docs/media/parts.png" alt="Renders of the printed parts in three rows: the teeth attachment, jaw array, head array, pointer and pivot cup of the dataset study, the teeth attachment, jaw array, head arrays of T1 and T2 and pointer of the systems study, then the pivot cup, trueness ladder and trueness array of the systems study, each with its version, size and printed mass">
</picture>

*The versions of each part that the two studies used. Which to print is in
[`mechanical/`](mechanical/README.md#which-version-to-print).*

For an interactive view, run `python3 -m http.server` in the repository root and open
`http://127.0.0.1:8000/docs/media/parts_3d.html`.

### Cost

One system costs about 884 EUR. With the optional SSD, its M.2 HAT+, the stacking extension and the ID
EEPROM it is about 936 EUR. Prices include VAT and are from late 2025 and early 2026, with an
uncertainty of 20 %. To list the cost per group, run in the repository root:

```bash
software/jtsmm/.venv/bin/python -c "
from biomech import hwbom
g = hwbom.groups_frame(hwbom.load())
print(g[['group_id', 'cost_min', 'cost_max']].round(0).to_string(index=False))
print('total', round(g.cost_min.sum()), round(g.cost_max.sum()))"
```

## How to build

Each step has its own section in the [build guide](../docs/hardware/h00_build_guide.md), with tools,
photos and a check at the end.

1. **Parts.** Buy what [`bom/bom.yaml`](bom/bom.yaml) lists.
2. **HAT.** Order the board, solder the Pi socket and the sEMG headers, check the supply voltages
   ([`jtsmm_hat/`](jtsmm_hat/README.md)).
3. **Raspberry Pi and power.** Put the HAT on the Pi, connect the USB cable and install the recorder
   ([`software/jtsmm/`](../software/jtsmm/README.md)).
4. **Firmware.** Build and flash it ([`firmware/jtsmm/`](../firmware/jtsmm/README.md)).
5. **First check** of the sEMG front end with shorted inputs.
6. **Cameras.** Connect them and make the trigger cables
   ([`h06` cables](../docs/hardware/h06_trigger_cable_assembly.md)).
7. **Printed parts.** Print and finish them ([`mechanical/`](mechanical/README.md)).
8. **IMU cables.** Make them and mount the IMUs ([`h04` cables](../docs/hardware/h04_imu_cable_assembly.md)).
9. **sEMG cables.** Make them ([`h03` cables](../docs/hardware/h03_emg_cable_assembly.md)).
10. **Calibrate** cameras, pointer tip and IMU mounting
    ([`cv01`](../docs/calibration_validation/cv01_camera_calibration.md)).
11. **Record** with the [session checklist](../docs/operations/op01_setup_checklist.md).

> [!WARNING]
> With electrodes on a participant, run the system from the battery only and connect no mains-powered
> device to it. The HAT is not isolated ([`h07`](../docs/hardware/h07_power_grounding_safety.md) §3).

### Cables

The [connector map](../docs/media/assembly/hat_connectors.png) shows where each plug goes.

| Cable | From the HAT | To | Guide |
|---|---|---|---|
| sEMG, three cables | `J_EMG_P1`, `J_EMG_N1` | electrode snaps, two channels per cable | [`h03` cables](../docs/hardware/h03_emg_cable_assembly.md) |
| DRL lead | `J_EMG_DRL1` | electrode snap on the forehead | [`h03` cables](../docs/hardware/h03_emg_cable_assembly.md) |
| sEMG shield wire | `J_IMU_DP1` pin 7 | shields of the three sEMG cables | [`h03` cables](../docs/hardware/h03_emg_cable_assembly.md) |
| IMU, two cables | `J_IMU_MTA1` (jaw), `J_IMU_CRA1` (head) | pads of the IMU boards | [`h04` cables](../docs/hardware/h04_imu_cable_assembly.md) |
| Camera trigger, two cables | `J_TRIG_CSI1`, `J_TRIG_CSI2` | Trig+ and Trig− of the cameras | [`h06` cables](../docs/hardware/h06_trigger_cable_assembly.md) |
| USB | `J_USB1` (USB-C) | a USB port of the Pi | [`h00` §3](../docs/hardware/h00_build_guide.md#3-raspberry-pi-stack-and-power) |
| Camera ribbons | none | camera ports of the Pi 5, 22 pins | [`h00` §6](../docs/hardware/h00_build_guide.md#6-cameras) |

With cameras that need 3.3 to 5 V at the trigger input (InnoMaker), the trigger cable also needs an
NPN switch and a wire to pin 1 or 17 of the Pi header.

## See also

Up: [repository overview](../README.md). Next: [`firmware/jtsmm/`](../firmware/jtsmm/README.md),
[`software/`](../software/README.md), [design notes](../docs/README.md#hardware),
[planned changes](../IMPROVEMENTS.md).

<!-- docs-reviewed: 2026-12-30 -->
