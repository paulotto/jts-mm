<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# 02 — Bill of materials and ordering

This page is the shopping list for one JTS-MM system. It says what the system costs, what to order,
and what to watch out for. When everything has arrived, continue with the
[build guide](hardware/h00_build_guide.md).

## At a glance

| Item | Value |
|---|---|
| One system | about 884 EUR |
| With the optional items | about 936 EUR |
| One board (HAT), when all five of an order are used | about 100 EUR |
| Prices | with 19 % German VAT, late 2025 and early 2026 |
| Source of all numbers | [`hardware/bom/bom.yaml`](../hardware/bom/bom.yaml) |

## 1. Cost of one system as recorded

| Group | EUR | Optional, EUR |
|-------|----:|--------------:|
| Raspberry Pi 5 with power and storage | 257 | 51 |
| HAT, fabrication and assembly of five boards | 109 | |
| HAT, components of one board | 78 | 1 |
| sEMG electrodes and leads | 101 | |
| Two IMUs with cables | 50 | |
| Two cameras with lenses, holders and cables | 167 | |
| Filament and cleaning | 25 | |
| Cables and ties | 23 | |
| Consumables | 74 | |
| **Total** | **884** | **936 with the optional items** |

The total counts the whole order of five boards. In a lab that builds five systems one board costs
about 78 + 109 / 5 ≈ 100 EUR.

## 2. Shopping list

These are the products of the recordings. Equivalent parts work as well, and the
[component catalog](04_component_catalog.md) lists alternatives. Items marked with \* are optional.

### Before you order

1. **Choose the cameras.** Their trigger input decides how the board is ordered and which trigger cable
   you make ([`h00`](hardware/h00_build_guide.md#2-hat) §2).
2. **Choose the storage.** The SSD needs the M.2 HAT+ and the stacking extension. Without it the
   sessions go to the microSD card ([`h00`](hardware/h00_build_guide.md) §3).
3. **Check the stock of the ADS1299.** This converter is often short. Look at Mouser, Digi-Key, Arrow,
   the TI store and LCSC (C476817).

### Raspberry Pi, power and storage

| Part | Product | Qty | EUR each |
|---|---|--:|--:|
| Computer | Raspberry Pi 5, 8 GB (SC1111) | 1 | 89 |
| Power supply for work without participants | Raspberry Pi 27 W (SC1112) | 1 | 13 |
| Cooler | Raspberry Pi Active Cooler (SC1148) | 1 | 6 |
| Boot card | SanDisk Extreme 32 GB A2 microSD | 1 | 12 |
| Power bank for recordings with participants | Hama High Power 150 W, 24000 mAh (00201724) | 1 | 89 |
| Power module between power bank and Pi | Geekworm TB-25-0925-EU, 5 V / 5 A | 1 | 25.50 |
| Programmer for the first flash | Raspberry Pi Debug Probe | 1 | 12 |
| Standoffs, screws, nuts | M2.5 nylon set | 1 | 7.99 |
| USB cable from the HAT to the Pi | Adafruit 4472, USB-A to USB-C, 6 inch | 1 | 2.45 |
| SSD board \* | Raspberry Pi M.2 HAT+ (SC1206) | 1 | 14 |
| SSD \* | WD SN740 256 GB | 1 | 35 |
| Stacking extension, 13.3 mm \* | BerryBase RPI-CGST-133 | 1 | 2.20 |

> [!WARNING]
> With a participant connected, the system runs from the power bank, never from the mains
> ([`h07`](hardware/h07_power_grounding_safety.md)).

### HAT

Order five boards with factory assembly
([files and settings](../hardware/jtsmm_hat/README.md#order)). JLCPCB made the recorded boards. AISLER is
an alternative in the EU that was not used.

The factory places all small parts. You buy and solder these yourself:

| Part | Product | Qty | EUR each |
|---|---|--:|--:|
| Socket `J1` for the Raspberry Pi | Samtec HLE-120-02-L-DV-BE-A (Mouser) | 1 | 5.91 |
| sEMG pin headers, 1 × 6 | Amphenol 77311-118-06LF | 2 | 0.37 |
| DRL pin header, 1 × 1 | Amphenol 77311-118-01LF | 1 | 0.17 |

In the parts check of the board order, leave the lines `J1` and `J_EMG_*` unselected. The entry
`PPH1-06-UA` in the LCSC column of the sEMG headers is the name of a series, not an order number.

### sEMG

| Part | Product | Qty | EUR each |
|---|---|--:|--:|
| Electrodes, single use, 13 per participant | Ambu BlueSensor P-00-S | 100 | 0.40 |
| Shielded cable, 2 × 2 × 22 AWG | Belden 8723 (TME) | 4.5 m | 4.62 per m |
| Wire of the DRL electrode, 0.25 mm² | HELU SiF, 23205 (TME) | 1.5 m | 0.39 per m |
| Electrode snaps, 3.5 mm | axion TENS/EMS lead cables, 4 snaps per pack | 4 packs | 9.95 |

### IMUs

| Part | Product | Qty | EUR each |
|---|---|--:|--:|
| IMU board (BNO085) | Adafruit 4754 (Mouser) | 2 | 22 |
| Shielded cable, 3 × 2 × 0.14 mm² | LAPP UNITRONIC LiYCY (TP), 0035141 (TME) | 2.5 m | 1.40 per m |
| Plug and contacts, 7-pin | JST SHR-07V-S-B with SSH-003T-P0.2-H | 2 | 1 |

Order one more 7-pin housing for the shield wire of the sEMG cables and two 2-pin housings (JST
SHR-02V-S-B) for the trigger cables.

### Cameras

| Part | Product | Qty | EUR each |
|---|---|--:|--:|
| Global-shutter camera with trigger input | InnoMaker IMX296 | 2 | 44 |
| Lens, 6 mm, CS mount | CLENS-6WW (BerryBase) | 2 | 28.90 |
| Camera cable for the Pi 5, 500 mm | RPI-CC-SM-50 (BerryBase) | 2 | 3.50 |
| Holder | BerryBase BBG-CAM-H | 2 | 6.90 |
| Rigid base for both holders | wooden board, self-made | 1 | |
| Trigger switch per cable, not in the total | NPN transistor (2N3904 or BC547B) and 470 Ω resistor | 2 | a few cents |

Any IMX296 module with an external trigger input works. Check the voltage that its input needs
([`h06` cables](hardware/h06_trigger_cable_assembly.md)). The switch is needed for inputs of 3.3 to 5 V.

### Printing, cables and consumables

| Part | Product | Qty | EUR each |
|---|---|--:|--:|
| Filament, approved for skin contact | PLA white and black for the arrays, the pointer and the tags, PETG for the teeth attachment | 1 | 20 |
| Lens cleaning | isopropanol and microfibre cloth | 1 | 5 |
| Dupont wires, sockets, headers, 28 AWG wire | assortment | 1 | 12 |
| Cable ties | any | 1 | 3.49 |
| Heat-shrink tube | any | 1 | 7.39 |
| Skin preparation gel | Weaver Nuprep | 1 | 12 |
| Alcohol wipes | Medi-Inn, 2 × 100 | 1 | 7.69 |
| Dental bite-registration material | Kanibite hart, 50 ml (Kaniedenta 12999) | 1 | 16.99 |
| Hook-and-loop tape for the head strap | 2 cm wide, 10 m with buckles | 1 | 8.09 |
| Thread adapters for the pointer tip | 2BA dart thread, brass | 1 | 8.99 |
| Tips of the pointer | L-style Lippoint | 1 | 10.40 |
| Skin tape | 3M Micropore | 1 | 5 |
| Gloves | disposable nitrile | 1 | 5 |

The filament of the teeth attachment must be approved for contact with the mouth.

## 3. What you do not need

Infrared lights, reflective markers, a USB hub, a case and an LED panel were not used. Printed tags
under normal room light are enough.

## 4. Lab equipment not priced

- soldering station with hot air, multimeter
- crimp tools for JST-SH and for Dupont contacts
- 3-D printer, with two colours for the printed tags if possible
- printed ChArUco board for the camera calibration
  ([`cv01`](calibration_validation/cv01_camera_calibration.md#2-what-you-need-and-the-board))
- Linux PC, with KiCad to open the board design
- oscilloscope (optional) for checks of the trigger

A Qualisys system was used for the validation only. It is not part of JTS-MM.

## See also

[Build guide](hardware/h00_build_guide.md), [component catalog](04_component_catalog.md),
[`hardware/README.md`](../hardware/README.md).

<!-- docs-reviewed: 2026-12-30 -->
