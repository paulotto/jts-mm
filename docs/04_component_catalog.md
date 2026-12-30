<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# 04 — Component catalog

Every part of JTS-MM with its number, its job and its alternatives. Use this page to find out what a
part does or what can replace it. To buy a system, use the [shopping list](02_components_bom.md)
instead.

## At a glance

| Question | Answer |
|---|---|
| What was used in the recordings? | the main table of each section, with cable facts in [§6.1](#61-as-used-in-the-recordings) |
| What was only considered? | the tables "Alternatives" and "Not used" |
| What does `H-IC-01` mean? | a fixed ID of this catalog, also used in [`bom.yaml`](../hardware/bom/bom.yaml) and in the hardware pages |
| Which prices? | EUR per piece with 19 % VAT, as paid. Prices of options are planning values, good to about 20 % |
| Where are the small resistors and all LCSC numbers? | [`production/bom.csv`](../hardware/jtsmm_hat/production/bom.csv) |

## 1. Catalog index

| IDs | Section |
|---|---|
| `C-` | [§2 Raspberry Pi and power](#2-compute--raspberry-pi-5) |
| `H-` | HAT: [§3 board](#3-custom-hat--pcb--manufacturing), [§4 chips](#4-custom-hat--active-ics), [§5 connectors and passives](#5-custom-hat--connectors-passives-mechanical) |
| `E-`, `I-` | [§6 electrodes and leads](#6-emg-accessories-off-hat), [§7 IMUs](#7-imu-subsystem-off-hat) |
| `CAM-`, `F-` | [§8 cameras](#8-cameras), [§9 tags and light](#9-fiducials--scene-lighting) |
| `L-`, `X-` | [§10 cables](#10-cables-lab--enclosure), [§11 consumables](#11-lab-consumables) |
| `D-`, `O-` | [§12 bench](#12-development--bring-up-only), [§13 optional](#13-optional--not-in-default-build) |

## 2. Compute — Raspberry Pi 5

| ID | Part | Qty × EUR | Job |
|----|------|----:|------|
| C-01 | Raspberry Pi 5, 8 GB (SC1111) | 1 × 89 | records, tracks the tags, shows the live view |
| C-02 | USB-C supply, 27 W, 5.1 V / 5 A (SC1112) | 1 × 13 | bench only, never with a participant |
| C-03 | Active cooler (SC1148) | 1 × 6 | prevents thermal throttling |
| C-04 | M.2 HAT+ (SC1206), optional | 1 × 14 | carries the SSD below the HAT |
| C-05 | NVMe SSD, WD SN740 256 GB, M.2 2230 or 2242, optional | 1 × 35 | stores the sessions |
| C-06 | microSD, SanDisk Extreme 32 GB A2 | 1 × 12 | operating system |
| C-08 | Power module, Geekworm TB-25-0925-EU, 5 V / 5 A | 1 × 25.50 | between power bank and Pi |
| C-09 | Power bank, Hama High Power 150 W, 24000 mAh | 1 × 89 | battery supply with participants |
| C-10 | Stacking extension 13.3 mm, BerryBase RPI-CGST-133, optional | 1 × 2.20 | needed with C-04 |
| C-11 | M2.5 nylon standoffs, screws, nuts | 1 × 7.99 | mounting |
| C-12 | USB-A to USB-C cable, 6 inch, Adafruit 4472 | 1 × 2.45 | HAT to Pi |

**Alternatives**

| ID | Instead | Note |
|----|---------|------|
| C-01 | Pi 5 with 4 GB | enough for recording, tight for analysis on the Pi |
| C-01 | Pi 4 | does not connect two of these cameras |
| C-02 | 5 V / 3 A supply | not recommended, risk of undervoltage and a damaged card |
| C-05 | Samsung PM991a, or an SSD on USB | USB costs more computing time |
| C-06 | any A1 card or better, 16 GB or more | |
| C-07 | open case that clears the stack (12 EUR) | not used |

## 3. Custom HAT — PCB & manufacturing

| ID | Part | Qty × EUR | Notes |
|----|------|----:|------|
| H-PCB-01 | Board, 100 × 56.5 mm, 4 layers, FR4 1.6 mm, ENIG | 5 × 8 | smallest track 0.15 mm, smallest via drill 0.3 mm |
| H-PCB-02 | Stencil, 0.1 mm laser-cut steel | 1 × 14 | for rework only |
| H-PCB-03 | Factory assembly of all SMD parts | 5 × 11 | includes the ADS1299 |
| H-PCB-04 | Hand assembly | | Pi socket and sEMG headers |

The board is a standard HAT+ (65 × 56.5 mm) with a 35 mm extension for the sEMG inputs. Inputs,
connectors, LEDs and buttons are on top. Microcontroller, flash, crystal and regulators are below. JLCPCB
made the recorded boards. AISLER (Beautiful Boards, Amazing Assembly) is an alternative in the EU.

The IMUs are not on the HAT. It only has three 7-pin sockets for them.

## 4. Custom HAT — active ICs

Quantities are those of board revision 0.0.1. Footprints are in
[`h09`](hardware/h09_footprint_master_table.md).

| ID | Part | Qty × EUR | Job |
|----|------|----:|------|
| H-IC-01 | ADS1299IPAG, 8 channels, 24 bit, 250 to 16000 samples/s, gain 1 to 24 | 1 × 38 | amplifies and digitizes the sEMG, drives the DRL electrode |
| H-IC-03 | ADP7142AUJZ-5.0, LDO, 5.0 V | 1 × 3 | clean 5 V for the ADS1299 |
| H-IC-03b | TPS61252DSG, boost converter | 1 × 1.20 | raises 5 V to about 6.45 V for H-IC-03 |
| H-IC-04 | TPS73633DBV, LDO, 3.3 V | 1 × 1.50 | supplies all digital parts and the IMUs |
| H-IC-05 | RP2350A, dual Cortex-M33, 150 MHz, 520 KB RAM, QFN-60 | 1 × 1.30 | master clock, reads sEMG and IMUs, triggers the cameras |
| H-IC-06 | W25Q128JVP, 16 MiB, WSON-8 | 1 × 1 | stores the firmware |
| H-IC-07 | SN74LVC2G241DCUR, VSSOP-8 (LCSC C10430) | 2 × 0.50 | drives the camera triggers and the test output |
| H-IC-09 | TPD4E1B06DRLR, SOT-563 | 4 × 1 | protects the electrode inputs and the DRL line from ESD |
| H-IC-10 | Murata DLW21SN900SQ2L, 90 Ω at 100 MHz | 7 × 0.50 | blocks radio interference on the electrode lines |
| H-IC-13 | PCA9546APW, I²C multiplexer, address 0x70 (LCSC C149507) | 1 × 0.80 | connects the head IMU and the spare IMU socket to one bus |
| H-IC-14 | AT24CS64-SSHM-B, SOIC-8 (LCSC C615478), optional | 1 × 1.20 | tells the Pi which board it carries |
| H-IC-15 | USBLC6-2SC6 (LCSC C2687116) | 1 × 0.05 | protects USB from ESD |

**Details that matter for a repair or a change**

- **H-IC-01.** Uses its internal 4.5 V reference (H-IC-02 in older notes). An external reference is only needed
  when the internal one is off, and then REF5045AIDR, never the 2.5 V REF5025.
- **H-IC-03b.** 787 kΩ and 180 kΩ (R13, R14) set the voltage. The coil L1 has 1 µH, the outputs 2 × 22 µF.
- **H-IC-07.** One chip drives both cameras through the dividers H-PAS-10. The other feeds the test pad
  `TP_TRIG1`.
- **H-IC-09.** Three chips cover the 12 sEMG lines, one covers the DRL line. A substitute needs similarly
  low capacitance (0.7 pF) and leakage (0.5 nA at most).
- **H-IC-13.** The schematic shows the pin-compatible TCA9546APW of TI. Reset is on GPIO23.

**Alternatives**

| ID | Instead | Note |
|----|---------|------|
| H-IC-01 | ADS1298 | similar, small firmware change |
| H-IC-01 | ADS131M08, or INA333 with MCP3564 | no built-in DRL, or more design risk ([`h03`](hardware/h03_emg_frontend.md) §12) |
| H-IC-03 | ADP7142ARDZ-5.0, TPS7A4700, LT1763-5 | other footprints |
| H-IC-03b | not TPS61299 or TLV61070 | they reach only 5.5 V |
| H-IC-04 | AP2112 | cheaper, noisier |
| H-IC-05 | see [§14](#14-mcu-alternatives-summary) | |
| H-IC-06 | W25Q16JV, W25Q32 | smaller |
| H-IC-09 | TPD4E05U06DQA, TPD4E004, SP724AHT | TPD4E004 needs a supply pin and has 1.6 pF |
| H-IC-10 | DLW21SN121SQ2L, 120 Ω | the older 801SQ2 does not fit |
| H-IC-14 | AT24CS64-MAHM, DFN-8 | footprint `U2` is not placed |

**Not on revision 0.0.1**

| ID | Part | When it would be needed |
|----|------|------|
| H-IC-08 | level shifter SN74LVC1T45 or TXS0108 | for a camera that needs an actively shifted trigger |
| H-IC-11 | LED switch AO3400 or 2N7002 | for the sync LED of webcams (§8.2) |
| H-IC-12 | driver for infrared rings | rings need their own 5 V supply, about 250 mA each ([`h07`](hardware/h07_power_grounding_safety.md) §1.2) |

## 5. Custom HAT — connectors, passives, mechanical

### Connectors on revision 0.0.1

| ID | Part | Qty × EUR | Job |
|----|------|----:|------|
| H-CON-01CY | pin headers 2.54 mm, two 1 × 6 (Amphenol 77311-118-06LF) | 2 × 0.37 | sEMG inputs `J_EMG_P1` and `J_EMG_N1` |
| H-CON-01DRL | pin header 1 × 1 (Amphenol 77311-118-01LF) | 1 × 0.17 | DRL electrode, `J_EMG_DRL1` |
| H-CON-02 | JST-SH, 7 pins, SM07B (LCSC C160406) | 3 × 1 | IMU sockets for jaw, head and one spare. Pin 7 is the shield (`AGND`) |
| H-CON-03 | JST-SH, 2 pins, SM02B-SRSS-TB (LCSC C160402) | 2, set 1 | camera triggers `J_TRIG_CSI1` and `J_TRIG_CSI2` |
| H-CON-05 | test pads, 1 mm copper | 14 × 0 | measuring points, map in [`h02`](hardware/h02_custom_hat_shield.md) §6.1 |
| H-CON-06 | USB-C, GCT USB4105-GF-A (LCSC C3020560) | 1 × 1 | data and commands to the Pi |
| H-CON-07 | socket 2 × 20, Samtec HLE-120-02-L-DV-BE-A (LCSC C6207203) | 1 × 5.91 | sits on the pins of the Pi, `J1` |
| H-CON-08 | JST-SH, 3 pins, SM03B-SRSS-TB (LCSC C160403) | 1 × 0.20 | programming with the Debug Probe, `J_SWD1` |

- **H-CON-02.** The firmware supports two IMUs. Pin 7 of the spare socket `J_IMU_DP1` carries the shield of
  the sEMG cables.
- **H-CON-07.** The socket needs square pins of 0.025 inch. Stacking headers with flat pins of
  0.64 × 0.4 mm can lose contact ([`h02`](hardware/h02_custom_hat_shield.md) §11.5.1).

### Passive parts, LEDs and buttons

| ID | Part | Qty × EUR | Job |
|----|------|----:|------|
| H-PAS-01 | crystal 12 MHz, Abracon ABM8-272-T3 (LCSC C20625731) with 2 × 15 pF and 1 kΩ (R53) | 1 × 0.30 | clock of the microcontroller |
| H-PAS-02 | 100 Ω per line (3 × Bourns CAY16-1000F4LF, R5) and 7 × 4.7 nF C0G | set 4 | input filter of the electrodes |
| H-PAS-03 | R5 100 Ω, R6 220 kΩ, C2 4.7 nF, R8 1 MΩ, C78 1.5 nF (C0G) | | DRL circuit |
| H-PAS-03B | `NT_GND_TIE1`, copper bridge | | joins `AGND` and `DGND` at one point, not a part to order |
| H-PAS-04 | 28 × 100 nF 0402 (LCSC C71629), 1 µF, 10 µF, 1 × 100 µF | set 4 | decoupling of the supplies |
| H-PAS-05 | 12 LEDs 0603, mostly Lite-On LTST-C190, and AO3400A (`Q1`) | 13 × 0.05 | status lights |
| H-PAS-06 | push buttons RS-282G05A3-SMRT | 4 × 0.30 | reset, BOOTSEL and two user buttons |
| H-PAS-08 | L2 3.3 µH (AOTA-B201610S3R3-101-T), 4 × 4.7 µF, 14 × 100 nF | set 0.60 | core supply of the microcontroller |
| H-PAS-09 | WS2812B-2020 | 1 × 0.15 | coloured user LED on GPIO4 |
| H-PAS-10 | 2 × 1.5 kΩ (R57, R59), 2 × 1.8 kΩ (R58, R60) | 4 | lower the camera trigger from 3.3 to 1.8 V |

H-PAS-07 is an older ID of the LED `LED_TRIG1`, which is counted in H-PAS-05.

- **H-PAS-02.** Keep C0G for the filter capacitors, never X7R. They sit between the two lines of a pair, not to
  ground.
- **H-PAS-03.** A lower resistance would raise the current that can reach the participant. Do not change it.
- **H-PAS-04.** `VCAP1` of the ADS1299 needs 100 µF tantalum or C0G. Do not shrink the 1 µF and 10 µF parts to
  0402.
- **H-PAS-05.** Series resistors are 470 Ω at 3.3 V and 2.2 kΩ on the 5 V lights. Green
  shows supplies, IMUs and heartbeat, blue recording, yellow a lost electrode, red a fault, amber the trigger.

**Alternatives**

| ID | Instead | Note |
|----|---------|------|
| H-PAS-01 | ECS-120-8-33B-CTN-TR | needs 10 to 12 pF and another R53 |
| H-PAS-01-UPG | Abracon ABM8-12.000MHZ-12-B1U-T, ±10 ppm (LCSC C1986854) | not on the board. Needs 18 pF and no R53. Never mix the capacitors of both crystals |
| H-PAS-02 | single 100 Ω ±1 % resistors | worse matching of the pairs |
| H-PAS-09 | SK6812-2020 | same footprint |
| H-MECH-01 | shield over the sEMG inputs, Würth 36103305S with 36003300S, 30 × 30 mm (3 EUR) | no footprint on the board. Smaller: 36103255S with 36003250S. TE: 2118717-2 with 2118717-4 |

### Other sEMG connectors

These connectors would replace the pin headers on a later board. Revision 0.0.1 has no footprint for them.
Each fits the lead set of the same letter in [§6](#6-emg-accessories-off-hat).

| ID | Connector | Qty × EUR | Character |
|----|------|----:|------|
| H-CON-01T | one shielded 14-pin plug, LEMO ECG.1B.314.CLN (or ODU MEDI-SNAP size 2, Binder 423) | 1 × 18 | everything in one plug |
| H-CON-01R | 3 × LEMO ECG.1B.304.CLN and 1 × ECG.1B.302.CLN (or Binder M16) | 4 × 12 | one cable per region, planned for later studies |
| H-CON-01C | 7 × LEMO ECG.1B.302.CLN (or Binder M16-2) | 7 × 10 | one cable per channel, fits ready-made cables |
| H-CON-01F | DIN 42802 touch-proof jacks, 1.5 mm | 13 × 2 | does not fit the edge of the board |

`H-CON-04`, a 2-pin socket for a sync LED, is also not on the board.

## 6. EMG accessories (off-HAT)

The recordings used self-made shielded cables on the pin headers. How to make them is in
[`h03` cables](hardware/h03_emg_cable_assembly.md).

| ID | Part | Qty × EUR | Job |
|----|------|----:|------|
| E-01 | electrode Ambu BlueSensor P-00-S, Ag/AgCl, single use | 100 × 0.40 | 13 per participant |
| E-LEAD | Belden 8723, two pairs of 22 AWG, each shielded | 4.5 m × 4.62 | three cables, one per face region |
| E-DRL | HELU SiF 0.25 mm² (23205) | 1.5 m × 0.39 | wire of the DRL electrode |
| E-SNAP | axion TENS/EMS cables with 3.5 mm snaps | 4 packs × 9.95 | snaps for the electrodes |

**Lead sets that were not used.** Totals include 100 electrodes and the matching connector of §5.

| ID | Lead set | Total, EUR | Note |
|----|------|----:|------|
| E-02CY | OpenBCI EMG/ECG snap cables, unshielded | 120 | fits the pin headers, bought for the first tests |
| E-02T, E-02TP | one shielded trunk of 1.5 m, plug LEMO FGG.1B.314.CLAD | 100 | made to order (bionen, OT Bioelettronica) |
| E-02R | three 2-channel cables and a DRL cable | 193 | made to order (Witacon, Heymed) |
| E-02C | six Witacon LEMO-1B snap cables and a DRL cable | 242 | from stock |
| E-02F | 13 single leads with touch-proof plugs | 84 | bionen 0044 series |
| E-03 | shielded extensions, DIN 42802, 1.5 m | 6 × 2 each | with E-02F only |

Skintact F-301 is an alternative electrode for longer sessions. BlueSensor N was planned.

### 6.1 As used in the recordings

Both studies used the parts of the main tables. These facts are not visible there.

- **sEMG cables.** Three cables of 1.5 m, for the right face, the chin and the left face. Their shields share
  one wire to pin 7 (`AGND`) of the spare IMU socket `J_IMU_DP1`. The DRL lead has no shield.
- **Snaps.** They were cut off the TENS/EMS cables with a short lead and soldered to the wires.
- **IMU cables.** 1 m for the jaw and 1.5 m for the head, soldered to the IMU board, with a plug at the HAT and
  the shield on pin 7.
- **Trigger cables.** Two twisted 28 AWG wires with an NPN switch and a 470 Ω resistor
  ([`h06` cables](hardware/h06_trigger_cable_assembly.md)). A small transistor such as 2N3904 or BC547B fits.
  The type used was not recorded.
- **Power.** Power bank and power module, no mains with a participant connected.

## 7. IMU subsystem (off-HAT)

| ID | Part | Qty × EUR | Job |
|----|------|----:|------|
| I-01 | Adafruit 4754 with BNO085 | 2 × 22 | motion of jaw and head, with sensor fusion on the chip |
| I-02 | LAPP UNITRONIC LiYCY (TP), 0035141 | 2.5 m × 1.40 | shielded cable to the HAT |
| I-03 | JST SHR-07V-S-B with SSH-003T-P0.2-H contacts | 2 × 1 | plug at the HAT |

**Alternatives**

| ID | Instead | Note |
|----|---------|------|
| I-01 | SparkFun BOB-22857 | same sensor |
| I-01 | ICM-42688-P (about 8 EUR) | raw data only, fusion would run on the computer ([`h04`](hardware/h04_imu_subsystem.md) §5) |
| I-01 | BNO080, MPU-9250 | older and slower, or no longer made |
| I-04 | printed clip (2 EUR) | not used, cable ties hold the IMUs. Tape alone can tear off the pads |
| I-05 | small adapter board with BM07B-GHS-TB socket (2 EUR) | not used, would make the IMU cable pluggable |

## 8. Cameras

### 8.1 Triggered global-shutter cameras (Track B, built)

A global shutter exposes all lines at once, so fast motion is not distorted. A trigger input lets both cameras
expose at the same moment.

| ID | Part | Qty × EUR | Job |
|----|------|----:|------|
| CAM-B-01c | InnoMaker IMX296, 1456 × 1088 pixels, up to 60 frames/s | 2 × 44 | images of the tags |
| CAM-B-02 | CLENS-6WW, 6 mm, CS mount, about 46° wide | 2 × 28.90 | lens for about 80 cm, without infrared filter coating |
| CAM-B-03 | RPI-CC-SM-50, 22 to 15 pins, 500 mm | 2 × 3.50 | camera to Pi 5 |
| CAM-B-04 | BerryBase BBG-CAM-H | 2 × 6.90 | holder with two axes |
| CAM-B-06 | wooden board, self-made | 1 | rigid base |

**Alternatives**

| ID | Instead | Note |
|----|---------|------|
| CAM-B-01 | Raspberry Pi Global Shutter Camera (55 EUR) | trigger at 1.8 V, plain cable |
| CAM-B-01b | Waveshare IMX296 Global Camera (A) (about 55 EUR) | use only its XTR+ and XTR− pins |
| CAM-B-02 | 4 mm or 8 mm lens | 8 mm sees less and needs more distance |
| CAM-B-04 | small tripod, for example Manfrotto Pixi (15 EUR) | not used. Must not move after the calibration |
| CAM-B-05 | third camera, Arducam UC-599 on USB 3 (95 EUR) | not used. The HAT has no trigger output for it |

### 8.2 Webcams with LED sync (Track A, not built)

This cheaper plan would synchronize webcams by a flashing LED. Board revision 0.0.1 has no driver for the LED.

| ID | Part | Qty × EUR |
|----|------|----:|
| CAM-A-01 | Logitech C920 or C920s (or C922) | 2 × 55 |
| CAM-A-02 | Arducam B0298, global shutter, about 100 frames/s, no trigger | 2 × 80 |
| CAM-A-03 | USB-A to USB-C adapter | 2 × 4 |
| CAM-A-04 | small tripod | 2 × 15 |

### 8.3 Camera alternatives matrix

| Camera | Shutter | Trigger | When to choose |
|---------|---------|------------|----------------|
| InnoMaker IMX296 | global | 3.3 to 5 V | as in the recordings |
| Raspberry Pi Global Shutter Camera | global | 1.8 V | plain trigger cable, best documentation |
| Waveshare IMX296 (A) | global | XTR+ and XTR− | trigger pins already fitted |
| Arducam UC-599 | global | not from this HAT | third view |
| Arducam B0298 | global | none, LED only | Track A with less distortion |
| Logitech C920 | rolling | none, LED only | smallest budget |

More in [`h01`](hardware/h01_camera_subsystem.md).

## 9. Fiducials & scene lighting

The tags are 30 mm wide, two per array, from the dictionary `DICT_4X4_50`.

| ID | Part | Qty × EUR | Job |
|----|------|----:|------|
| F-01 | PLA white and black, PETG | 1 × 20 | printed parts and tags |
| F-03 | isopropanol and microfibre cloth | 1 × 5 | clean lenses and tags |

> [!WARNING]
> Filament that touches the skin must be biocompatible. The teeth attachment needs a filament approved for
> contact with the mouth.

| ID | Option, not used | Note |
|----|------|------|
| F-02 | paper tags (2 × 3 EUR) | without a two-colour printer ([`opt01`](optical/01_marker_setup.md) §1) |
| F-02 | AprilTag 36h11 | tolerates more hidden parts, needs another dictionary setting |
| F-04 | LED panel, about 5000 K, dimmable (25 EUR) | against glare and uneven room light |
| F-05 | matt black tape (4 EUR) | against glare |

### Optional — retroreflective kit (Qualisys comparison)

`O-RETRO-01` holds Scotchlite tape, 6 mm spheres, infrared rings and 850 nm filters (about 65 EUR). The rings
must not be supplied by the HAT, and the software does not use the kit.

## 10. Cables, lab & enclosure

| ID | Part | Qty × EUR | Job |
|----|------|----:|------|
| L-03 | Dupont wires, sockets and headers, 28 AWG wire | 1 × 12 | bench wiring, plugs of the sEMG and trigger cables |
| L-05 | cable ties | 1 × 3.49 | strain relief, hold the IMUs |
| L-06 | heat-shrink tube | 1 × 7.39 | insulation |

| ID | Option, not used | Note |
|----|------|------|
| L-01 | powered USB hub, Plugable USBC-HUB7 (40 EUR) | isolated type preferred. A mains-powered hub is forbidden with a participant connected |
| L-02 | BNC and SMB cables (2 × 4 EUR) | trigger measurements |
| L-04 | printed open frame, PETG (8 EUR) | a commercial Pi case may not fit the stack |

## 11. Lab consumables

| ID | Part | Qty × EUR | Job |
|----|------|----:|------|
| X-01 | Weaver Nuprep | 1 × 12 | skin preparation, do not use sandpaper instead |
| X-02 | alcohol wipes, Medi-Inn | 1 × 7.69 | cleaning |
| X-03 | Kanibite hart, 50 ml (Kaniedenta 12999) | 1 × 16.99 | fixes the teeth attachment to the lower front teeth |
| X-04 | 3M Micropore | 1 × 5 | holds cables and electrodes |
| X-05 | disposable nitrile gloves | 1 × 5 | hygiene |
| X-06 | hook-and-loop tape, 2 cm | 1 × 8.09 | strap of the head array |
| X-07 | 2BA thread adapters, brass | 1 × 8.99 | thread of the pointer tip |
| X-08 | dart points, L-style Lippoint | 1 × 10.40 | pointer tip |

Other dental bite-registration materials can replace X-03. How it is used is in
[`op02`](operations/op02_subject_preparation.md) §5.

## 12. Development & bring-up only

| ID | Part | Qty × EUR | Job |
|----|------|----:|------|
| D-03 | Raspberry Pi Debug Probe | 1 × 12 | first flash of the firmware ([`h08`](hardware/h08_rp2350_flashing.md)). It does not power the board |

| ID | Option | Note |
|----|------|------|
| D-01 | Raspberry Pi Pico 2 (6 EUR) | runs the firmware before the HAT exists, or serves as a Debug Probe |
| D-02 | ADS1299 evaluation board, ADS1299EEG-FE (45 EUR) | first tests of the converter with a Pico |
| D-04 | ChArUco board, printed A3 or A2 (15 EUR) | camera calibration, or a print on foam board |

## 13. Optional / not in default build

| ID | Item | When needed | EUR |
|----|------|-------------|----:|
| O-01 | medical-grade isolation, ADuM3151 and an isolated supply | a later, isolated version ([`h07`](hardware/h07_power_grounding_safety.md) §4) | 30 |
| O-02 | RP2354A or RP2350B | see [§14](#14-mcu-alternatives-summary) | 1 |
| O-03 | force sensors on the spare channels 7 and 8 | an exoskeleton interface | open |
| O-04 | Qualisys kit, `O-RETRO-01` | comparison with Qualisys | 65 |

## 14. MCU alternatives (summary)

| Chip | Difference | Verdict |
|-----|----------------|----------|
| RP2350A | 12 state machines for exact triggers, USB, about 1 EUR | used |
| RP2350B | QFN-80, 48 GPIO | for more than 30 GPIO |
| RP2354A | 2 MB flash inside | saves H-IC-06 |
| RP2040 | half the RAM, 8 state machines | older, also works for first tests |
| STM32F4, STM32F7 | other ecosystem | firmware must be rewritten |
| Teensy 4.x | fast module | hard to integrate on the HAT |
| ESP32-S3 | Wi-Fi and Bluetooth | rejected, radio disturbs the sEMG |

More in [`h05`](hardware/h05_microcontroller_firmware.md) §6.

## 15. Lab equipment

The tools are in [`02`](02_components_bom.md#4-lab-equipment-not-priced) §4. For development the lab also used an
oscilloscope (100 MHz, 2 channels), a function generator (mV range) and a Qualisys Oqus system.

## See also

[`02` shopping list](02_components_bom.md), [`h00` build guide](hardware/h00_build_guide.md),
[`h09` footprints](hardware/h09_footprint_master_table.md),
[`hardware/bom/bom.yaml`](../hardware/bom/bom.yaml).

<!-- docs-reviewed: 2026-12-30 -->
