<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# h10 — PCB layout of the HAT (guide)

This page describes how the board of revision 0.0.1 is laid out and what to check when you change
it. It covers the outline, the placement, the four copper layers, the split ground and the design
rules. The board file is `hardware/jtsmm_hat/jtsmm_hat.kicad_pcb` (KiCad 10). To build the HAT as it
is, you do not need this page. Order it with [`jtsmm_hat/README.md`](../../hardware/jtsmm_hat/README.md#order).

## At a glance

| Item | Revision 0.0.1 |
|------|----------------|
| Outline | 100 × 56.5 mm, HAT+ core of 65 × 56.5 mm plus a 35 mm extension for the sEMG front end |
| Layers | four, 1.6 mm FR4, ENIG |
| Top side | ADS1299, sEMG inputs, all connectors, trigger buffers, ID EEPROM, LEDs, buttons |
| Bottom side | RP2350A, flash, crystal, regulators and their capacitors |
| Ground | `AGND` and `DGND`, joined only at `NT_GND_TIE1` |
| Open for the next layout | more vias under the RP2350A, USB net class, shorter crystal traces (§5) |

**The idea of the layout.** The sEMG front end measures microvolts, while the microcontroller,
USB and the switching regulators create fast current pulses on the same board. The layout therefore
keeps the two parts apart. The front end sits on its own extension with its own ground, away from
all switching parts, and the two grounds touch at a single point.

## 0. Board map

KiCad coordinates in mm, +x to the right, +y down. `J1` lies along the upper edge.

### 0.1 Outline and fixed parts

| Item | Position |
|------|----------------|
| `Edge.Cuts` | x −35 to 65, y 0 to 56.5, corner radius 3 mm |
| Slot | x 47.5 to 57.5, open at the lower edge, up to y 40.5 |
| `J1` | Pi header socket at (32.5, 4) on `F.Cu` |
| `H1`–`H4` | (3.5, 4), (61.5, 4), (3.5, 53), (61.5, 53) |
| `Dwgs.User` | dimensions of the HAT+ template, boxes `Pi5 J3` and `Pi5 J4` at the slot |
| `Eco1.User` | planning marks, not fabricated. Ground boundary at x = −2.175 and the copper relief at `L2` (§4.3) |

### 0.2 Placement as built

| Block | Parts and position (x, y) | Side |
|-------|---------------------------|------|
| sEMG connectors | `J_EMG_P1` (−33.2, 39.4), `J_EMG_N1` (−29.6, 39.4), `J_EMG_DRL1` (−31.5, 23.1) | top |
| sEMG front end | `U_ADS1` (−7.0, 31.7) with `D5`–`D8`, `FL1`–`FL7`, `RN1`–`RN3`, `C9`, `NT_GND_TIE1` | top |
| Analog LDO | `U_ALDO1` (−22.5, 5.6) | bottom |
| Boost converter | `U_BOOST1` (11.6, 12.3) and `L1` | bottom |
| Digital LDO | `U_DLDO1` (29.8, 10.8) | bottom |
| MCU | `U_MCU1` (30.7, 28.3), `L2` (28.7, 19.9), `U_FLASH1` (41.6, 19.2), `Y1` (33.3, 39.7) | bottom |
| USB | `J_USB1` (62.7, 14.5), `U_USB_ESD1` (50.4, 12.9) | top |
| Trigger | `J_TRIG_CSI1` (61.7, 23.4), `J_TRIG_CSI2` (61.7, 29.3), `U_CSI_1` (54.4, 21.7), `U_TP_1` (52.9, 36.0) | top |
| IMU | `J_IMU_MTA1`, `J_IMU_CRA1`, `J_IMU_DP1` at the lower edge (x 19.6, 30.4, 41.3), `U_MUX1` (34.1, 45.0) | top |
| Other | `J_SWD1` (23.2, 38.3), ID EEPROM `U1` (61.3, 36.2) | top |

### 0.3 Pi keep-out

The bottom side faces the board below (the Pi or the M.2 HAT+). Place only flat SMD parts there.
Tall parts go on the top side, at the rim of the core or on the extension. Keep the slot and the
`Pi5 J3` and `Pi5 J4` boxes free.

## 1. Working on the layout

### 1.1 Project settings

These values are in the project file (File, Board Setup).

| Setting | Value |
|---------|-------|
| Minimum track, clearance | 0.15 mm, 0.12 mm |
| Minimum hole, via, annular ring | 0.3 mm, 0.5 mm, 0.1 mm |
| Copper to edge, hole clearance | 0.3 mm, 0.25 mm |
| Track sizes | 0.15, 0.2, 0.25, 0.3, 0.4, 0.6 mm |
| Via sizes (diameter / drill) | 0.45 / 0.2, 0.55 / 0.3, 0.7 / 0.4 mm |
| Differential pairs (width / gap) | 0.19 / 0.18, 0.2 / 0.4 mm |

| Net class | Nets | Clearance, track (mm) | Via (mm) |
|-----------|-----------|-------|-----|
| `Default` | `DGND` and all other nets | 0.2, 0.2 | 0.55 / 0.3 |
| `Power` | `+5VA`, `+6.5V`, `+3V3D`, `+5V_IN` | 0.2, 0.4 | 0.7 / 0.4 |
| `USB` | patterns `USB_DP`, `USB_DM`, pair 0.2 / 0.4 | 0.2, 0.2 | 0.55 / 0.3 |
| `Analog` | `AGND` | 0.25, 0.2 | 0.55 / 0.3 |

The `USB` patterns match no net, because the USB nets are named `/mcu/USB1-D+` and alike. The pair
was therefore routed by hand with 0.15 mm tracks.

### 1.2 Workflow for a change

1. Edit the schematic.
2. Run Tools, Update PCB from Schematic (F8). New parts land next to the outline.
3. Check their footprints against the [footprint table](h09_footprint_master_table.md).
4. Place and route.
5. Fill all zones (B). Repeat this after every move, or the next check works on old copper.
6. Run Inspect, Design Rules Checker. It must report no error.
7. Check the stack height in the 3D view (Alt+F3).
8. Go through the checklist of §5.
9. Write the order files (§7).

## 2. Four-layer stack-up

| Layer | Role | Zones on revision 0.0.1 |
|-------|------|-------------------------|
| `F.Cu` (L1) | signals, sEMG front end, connectors | `AGND` around `U_ADS1` and the inputs, three small `+3V3D` zones |
| `In1.Cu` (L2) | ground | `AGND` and `DGND`, split (§3.2) |
| `In2.Cu` (L3) | power | `+5VA`, `+3V3D`, a small DVDD island at `U_MCU1` (§4.1) |
| `B.Cu` (L4) | MCU, regulators, digital signals | `DGND` under `U_MCU1` and `U_FLASH1`, small zones at the regulators |

The board has 226 vias, 90 of them on `DGND` and 32 on `AGND`. Track widths are in
[`h02`](h02_custom_hat_shield.md) §3.

## 3. Ground planes (AGND / DGND)

A signal returns to its source through the ground plane right below its trace. The split keeps the
return currents of the digital part out of the ground of the sEMG front end. The theory is in
[`h07`](h07_power_grounding_safety.md) §2.

### 3.1 Two nets, one tie

| Net | Connects to |
|-----|-------------|
| `AGND` | `U_ADS1` AVSS and VREFN, sEMG protection and filter parts, `U_ALDO1`, pin 7 (shield) of the IMU connectors |
| `DGND` | `U_MCU1`, flash, USB with its shell, `U_BOOST1`, `U_DLDO1`, Pi ground, pin 2 of the IMU connectors, trigger |

`NT_GND_TIE1` sits at (−3.15, 38.7) on `F.Cu`, between `U_ADS1` pad 32 (`AGND`) and pad 31
(`DGND`). It is the only connection of the two nets.

### 3.2 Split geometry

The split on `In1.Cu` follows the analog part.

| Region | `In1.Cu` net |
|--------|-----------|
| x −35 to −15, y 0 to 15 (`U_ALDO1`) | `AGND` |
| x −35 to about −4, y 15 to 39.5 (stepped boundary between x −4.7 and −3.2) | `AGND` |
| x −35 to 0.25, y 39.5 to 56.5 (sEMG headers, `C9`, `NT_GND_TIE1`) | `AGND` |
| x about −12.5 to 0, y 0 to 12.5 (power LEDs) | `DGND` |
| HAT+ core | `DGND` |

`U_ADS1` straddles the boundary. Its digital pins (33 to 48) lie over `DGND`, its analog pins over
`AGND`. The SPI lines therefore leave the chip over their own return plane.

### 3.3 Outer layers

`F.Cu` and `B.Cu` have local zones only, no full ground pour. Vias connect each zone to its own
plane on `In1.Cu`, never across the split.

### 3.4 Return paths and shields

| Signal | Over | Note |
|--------|------|------|
| sEMG inputs | `AGND` | no digital traces alongside |
| SPI to `U_ADS1` | `DGND` | short |
| USB D+ / D− | `DGND` | away from the analog part |
| IMU pin 2 | `DGND` | signal return |
| IMU pin 7 | `AGND` | shield, on `J_IMU_DP1` also the sEMG cable shields |

Never bond cable shields to `DGND` ([`h07`](h07_power_grounding_safety.md) §2.3).

## 4. Power planes (L3) and ADS1299 feeds

### 4.1 `In2.Cu` zones

| Net | Region | Feeds |
|-----|--------|-------|
| `+5VA` | x −35 to −15 for y 0 to 46, x −15 to −3.3 for y 16.5 to 46 | `U_ADS1` AVDD |
| `+3V3D` | digital part, about x −5 to 57, y 8.6 to 54.5 | MCU, flash, IMU, trigger, `U_ADS1` DVDD |
| DVDD (`VREG_FB`) | island at `U_MCU1` | core supply of the RP2350A |

`+5V_IN` and `+6.5V` are tracks, not zones.

### 4.2 Routing `+5VA` and `+3V3D` to `U_ADS1`

| Rail | Source | ADS1299 pins | Return |
|------|--------|--------------|--------|
| `+5VA` | `U_ALDO1`, over `AGND` | AVDD | AVSS to `AGND` |
| `+3V3D` | `U_DLDO1`, over `DGND`, small `F.Cu` zone at pins 48 and 50 | DVDD | `DGND` |

The boost converter stays over `DGND`. Only its 6.5 V track crosses to `U_ALDO1`, in the upper strip
of the extension.

### 4.3 MCU buck copper relief

The core supply of the RP2350A is a switching regulator. Its switch node jumps between 0 and 3.3 V,
and copper below it would couple this noise into the planes. The RP2350 datasheet (§6.3.8.1, Figure
24) therefore asks for no inner copper under the inductor and the switch node.

On revision 0.0.1 the zones of `In1.Cu` and `In2.Cu` have a cut-out of about 5 × 6.5 mm there
(x 26.1 to 31.15, y 18.6 to 25.15). All parts of the regulator sit on `B.Cu`:

| Part | Role |
|------|------|
| `L2` 3.3 µH | from `VREG_LX` (pin 48) to DVDD |
| `C45` / `C66`, `C46` | input / output capacitors, 4.7 µF |
| `R39` 33 Ω, `C40` 4.7 µF | filter for `VREG_AVDD` |

For a change here, follow three rules:

- Keep the loop small and on one side.
- Take `VREG_FB` from the output capacitor and do not route it under `L2`.
- Give the `VREG_AVDD` capacitor its own ground via.

## 5. Layout checklist

Notes in parentheses give the state of revision 0.0.1.

### 5.1 ADS1299 / EMG

- [ ] Bypass capacitors on the same layer as their pins, no via in between.
- [ ] VCAP1 100 µF next to its pin (`C9`).
- [ ] VREFP with 10 µF and 0.1 µF, VREFN to `AGND`.
- [ ] 4.7 nF C0G across each input pair, 100 Ω series resistors close to the inputs.
- [ ] sEMG connectors on the analog edge.
- [ ] One `AGND` to `DGND` connection only, checked in the Net Inspector (`NT_GND_TIE1`).

### 5.2 Power / MCU

- [ ] Boost converter over `DGND`, analog LDO over `AGND`, only the 6.5 V track crossing.
- [ ] Loop `VREG_LX`, `L2`, DVDD as small as possible.
- [ ] Copper relief under `L2` and `VREG_LX` on both inner layers (done, §4.3).
- [ ] 100 nF at each RP2350A supply pad, under 2 mm, two or more ground vias (eleven on `B.Cu`).
- [ ] Nine or more vias from the exposed pad of the RP2350A to `DGND` (only four of 0.7 / 0.4 mm,
  **add vias on the next revision**).

### 5.3 Digital / mechanical

- [ ] USB pair short, ESD protection at the connector, net class patterns that match the USB nets.
- [ ] Crystal traces under about 6 mm, nothing routed below the crystal (`XIN` about 12 mm, `XOUT`
  about 8 mm).
- [ ] SPI away from the sEMG inputs.
- [ ] `J1` and `H1`–`H4` unchanged, tall parts on the top side only (§0.3).
- [ ] Nothing tall in the slot or the `Pi5 J3` and `Pi5 J4` boxes.
- [ ] Silkscreen revision updated, tie label on `Eco1.User` corrected (`R_GND_TIE` is now
  `NT_GND_TIE1`).

### 5.4 Optional EMI shield can (H-MECH-01)

Not on revision 0.0.1. A tinplate cage over `U_ADS1` and the input filters would keep radiated
interference out. It would add to the star ground, not replace it.

| Tier | Frame | Cover | Size |
|------|-------|-------|------|
| A (default) | Würth `36103305S` | `36003300S` | 30 × 30 × 3 mm |
| A compact | Würth `36103255S` | `36003250S` | 25 × 25 × 3 mm |
| B (JLCPCB) | TE `2118717-2` | `2118717-4` | 26.7 × 26.7 mm |

Put the frame on `F.Cu` in the analog part, connect all its pads to `AGND`, and let SPI leave towards
the digital part. `C9` may have to sit outside a 3 mm cage.

## 6. Tips and test access

- Keep the stubs to test pads short. USB and the sEMG inputs have no test pads. The pad map is in
  [`h02`](h02_custom_hat_shield.md) §6.1.
- Ground the scope at `TP_AGND1` for analog signals, at `TP_DGND_PWR1` or `TP_DGND_TRIG1` for digital
  signals.
- Connect the zone under `U_ADS1` solidly to `AGND`. Thermal reliefs on `DGND` are fine.
- USB runs at 12 Mbit/s, so the pair needs no controlled impedance.

## 7. Deliverables before fab

| Item | Tool or file |
|------|--------------|
| ERC without errors | `kicad-cli sch erc hardware/jtsmm_hat/jtsmm_hat.kicad_sch` |
| DRC clean | Inspect, Design Rules Checker |
| Gerber and drill files | `production/JTS-MM_EMG_IMU_HAT_0.0.1.zip`, from the KiCad Fabrication Toolkit |
| BOM and placement | `production/bom.csv`, `positions_correct.csv`, `designators.csv` |
| Review | §5 and the [checklist of `h02`](h02_custom_hat_shield.md#11-design-review-checklist) |

Revision 0.0.1 gives 0 errors and 23 warnings in the ERC of KiCad 10.0.8. All are expected. They
concern symbols that differ from their library copies, three labels on a power net (`GND_IN`,
`ALDO1_SENSE`, `IMU_SHLD`) and the renamed footprint of `U_BOOST1`.

## See also

- [`h02` HAT design](h02_custom_hat_shield.md)
- [`h07` power and grounding](h07_power_grounding_safety.md)
- [`h10` schematic review](h10_schematic_logical_review.md)
- [KiCad 10 PCB editor](https://docs.kicad.org/10.0/en/pcbnew/pcbnew.html)
- [Raspberry Pi HAT+ specification](https://datasheets.raspberrypi.com/hat/hat-plus-specification.pdf)

<!-- docs-reviewed: 2026-12-30 -->
