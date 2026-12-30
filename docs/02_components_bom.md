<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# 02 — Bill of materials and ordering

What one JTS-MM system costs, what to order where, and what to watch out for when ordering.
The parts as bought are listed in [`hardware/bom/bom.yaml`](../hardware/bom/bom.yaml). Part
numbers, specifications and alternatives are in the [component catalog](04_component_catalog.md).

## At a glance

- **One system as recorded:** about 884 EUR, or 936 EUR with the optional items (prices
  including 19 % German VAT, bought in 2025 and 2026).
- **Optional items:** the M.2 HAT+ with an NVMe SSD and the 13.3 mm GPIO stacking extension it
  needs, and the HAT ID EEPROM. The recordings used all of them.
- **One HAT:** about 100 EUR, when all five boards of the factory order are used.
- **Where the values come from:** [`bom.yaml`](../hardware/bom/bom.yaml) is the source of the
  cost table in the supplement of the systems paper.

## 1. Cost of one system as recorded

Sums per group of [`bom.yaml`](../hardware/bom/bom.yaml), rounded to whole euros.

| Group | EUR | Optional, EUR |
|-------|----:|--------------:|
| Raspberry Pi 5 with power supply, cooler, microSD, battery and power module, debug probe | 257 | 51 (M.2 HAT+, SSD, stacking extension) |
| HAT, fabrication and assembly (order of five boards) | 109 | |
| HAT, components of one board | 78 | 1 (ID EEPROM) |
| sEMG electrodes and leads | 101 | |
| Two BNO085 IMUs with cables | 50 | |
| Two global-shutter cameras with lenses, holders and cables | 167 | |
| Filament and cleaning | 25 | |
| Cables and ties | 23 | |
| Consumables | 74 | |
| **Total** | **884** | **936 with the optional items** |

The total counts the whole order of five boards. A lab that builds five systems shares the
fabrication cost, so one HAT costs about 78 + 109 / 5 ≈ 100 EUR. A lab that already has a
Pi, a 3D printer and filament pays less.

What the recordings used differs in places from the plan of the catalog. The comments in
[`bom.yaml`](../hardware/bom/bom.yaml) name each difference (for example InnoMaker cameras
instead of the Raspberry Pi Global Shutter Camera, camera holders on a wooden base instead of
tripods, no USB hub, case or LED panel). The NPN switch inside each camera trigger cable
(one transistor and one resistor, a few cents) is not listed
([`h06` cables](hardware/h06_trigger_cable_assembly.md)).

## 2. Where to order

| Parts | Catalog | Shops of the recorded system |
|-------|---------|------------------------------|
| Pi 5, power, storage, stacking extension | [§2](04_component_catalog.md#2-compute--raspberry-pi-5) | BerryBase and others |
| HAT board, fabrication and assembly | [§3](04_component_catalog.md#3-custom-hat--pcb--manufacturing) | JLCPCB, order of five boards (AISLER is an EU alternative, not used for the built boards) |
| HAT components | [§4](04_component_catalog.md#4-custom-hat--active-ics), [§5](04_component_catalog.md#5-custom-hat--connectors-passives-mechanical) | LCSC through the JLCPCB assembly, Mouser |
| sEMG cable, DRL wire, electrode snaps, electrodes | [§6](04_component_catalog.md#6-emg-accessories-off-hat) | TME for cable and wire |
| IMU breakouts and cable | [§7](04_component_catalog.md#7-imu-subsystem-off-hat) | Mouser (Adafruit 4754), TME for the cable |
| Cameras, lenses, CSI cables, holders | [§8](04_component_catalog.md#8-cameras) | InnoMaker modules, BerryBase for lenses and cables |
| Filament | [§9](04_component_catalog.md#9-fiducials--scene-lighting) | |
| Cables, ties, heat shrink, consumables | [§10](04_component_catalog.md#10-cables-lab--enclosure), [§11](04_component_catalog.md#11-lab-consumables) | Amazon and others |
| First firmware flash | [§12](04_component_catalog.md#12-development--bring-up-only) | Raspberry Pi Debug Probe |

The `note` field of each line in [`bom.yaml`](../hardware/bom/bom.yaml) names the shop where it
is known.

## 3. Notes for ordering

- **ADS1299.** The sEMG converter is often short in stock. Check Mouser, Digi-Key, Arrow and the
  TI store early. JLCPCB placed it on the built boards (LCSC C476817).
- **Factory assembly.** JLCPCB places all SMD parts: the ADS1299, the RP2350A with its core
  inductor, the passives, USB-C, the regulators, the trigger buffers and the I2C multiplexer.
  Leave the hand-soldered parts out of the assembly order: the 40-pin bottom-entry socket `J1`
  (SMD pads, the Pi's pins pass through holes in the board) and the through-hole sEMG pin
  headers ([`h00`](hardware/h00_build_guide.md)). In the parts check of the order, leave the
  lines of `J1` and `J_EMG_*` unselected. The LCSC column of the sEMG headers holds the series
  name `PPH1-06-UA`, not an order number.
- **Off the board.** The BNO085 IMUs sit on breakouts on the arrays, not on the HAT.
- **Cameras.** Stock of IMX296 modules varies. Any IMX296 module with an external trigger input
  works. Check the voltage its trigger input needs ([`h06` cables](hardware/h06_trigger_cable_assembly.md)).
- **Optical setup.** Printed ArUco tags under normal room light. No infrared lighting or
  retroreflective markers are needed.

## 4. Lab equipment not priced

The tools of the build guide ([`h00`](hardware/h00_build_guide.md)): a soldering station with
hot air, a multimeter, a JST-SH crimp tool and a Dupont crimp tool, a 3D printer (two colours
for the printed tags), a printed ChArUco board for the camera calibration, and a Linux PC (with
KiCad to open the board design). An oscilloscope is optional, for the trigger and timing
checks. The validation against
Qualisys needs a Qualisys system, which is not part of JTS-MM.

## 5. Planning estimates of 2025

Before the build, the costs were estimated per subsystem from the catalog, for two camera
options: webcams synchronized by a flashing LED (Track A, about 820 to 900 EUR) and triggered
global-shutter cameras (Track B, about 870 to 990 EUR). Track B was built. Track A needs a sync
LED driver that board revision 0.0.1 does not have. The catalog keeps the planning prices next
to the prices paid.

## See also

[`04` component catalog](04_component_catalog.md), [`h00` build guide](hardware/h00_build_guide.md),
[`hardware/README.md`](../hardware/README.md).

<!-- docs-reviewed: 2026-12-17 -->
