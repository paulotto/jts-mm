<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# h10 — PCB layout of the HAT (guide)

How the four-layer board of revision 0.0.1 is laid out in
`hardware/jtsmm_hat/jtsmm_hat.kicad_pcb` (KiCad 10), with outline, board sides, the split
ground, the power zones and the rules in the project file. The second half lists the checks
for a next layout, with the state of revision 0.0.1. The schematic review that came before the layout is
in [`h10` review](h10_schematic_logical_review.md), the stack-up and track widths are in
[`h02`](h02_custom_hat_shield.md) §3.

## At a glance

- **Outline** 100 × 56.5 mm, made of the HAT+ core of 65 × 56.5 mm (x 0 to 65) and a 35 mm
  extension for the sEMG front end (x −35 to 0). A slot of 10 mm × 16 mm is open to the
  lower edge at x 47.5 to 57.5. Corners have a 3 mm radius.
- **Layers** F.Cu (signals), In1.Cu (ground, split into AGND and DGND), In2.Cu (power), B.Cu
  (signals). 1.6 mm FR4 (1.616 mm in the file), ENIG.
- **Sides.** The top carries the ADS1299 and the sEMG input network, all connectors, the I2C
  switch, the trigger buffers, the ID EEPROM, LEDs and buttons. The bottom carries the
  RP2350A, flash, crystal, the three regulators, `L1`, `L2` and their capacitors.
- **Star ground.** AGND and DGND meet only at the net tie `NT_GND_TIE1`, next to pads 31 and 32
  of `U_ADS1`.
- **Outer layers** carry local zones only, no full ground pours.
- **Open for the next layout.** More vias in the exposed pad of the RP2350A (four on 0.0.1),
  net class patterns that match the USB nets, short crystal traces (§5).

## 0. Board map

KiCad coordinates in mm, +x to the right, +y down. `J1` lies along the upper edge.

### 0.1 Outline and fixed parts

| Item | Revision 0.0.1 |
|------|----------------|
| `Edge.Cuts` | x −35 to 65, y 0 to 56.5, slot x 47.5 to 57.5 from the lower edge up to y 40.5 |
| `J1` | Pi header socket at (32.5, 4) on F.Cu ([`h02` HAT+](h02_hat_plus_schematic_build_guide.md)) |
| `H1`–`H4` | (3.5, 4), (61.5, 4), (3.5, 53), (61.5, 53), footprint `MountingHole_3.2mm_M3_DIN965` |
| `Dwgs.User` | dimension lines of the HAT+ template and the boxes `Pi5 J3` and `Pi5 J4` at the slot |
| `Eco1.User` | planning marks, not fabricated. A line at x = −2.175 (y 8.25 to 49.25) with the labels `AGND - analog` and `DGND - digital`, and the outline of the copper relief at `L2` (§4.3) |
| Silkscreen | `JTS-MM EMG & IMU rev0.0.1`, SWD pin labels at `J_SWD1` |

### 0.2 Placement as built

| Block | Parts and position (x, y) | Side |
|-------|---------------------------|------|
| sEMG connectors | `J_EMG_P1` (−33.2, 39.4), `J_EMG_N1` (−29.6, 39.4), `J_EMG_DRL1` (−31.5, 23.1) at the left edge | top |
| sEMG front end | `U_ADS1` (−7.0, 31.7) with `D5`–`D8`, `FL1`–`FL7`, `RN1`–`RN3`, the filter capacitors, `C9` and `NT_GND_TIE1` | top |
| Analog LDO | `U_ALDO1` (−22.5, 5.6), upper strip of the extension | bottom |
| Boost converter | `U_BOOST1` (11.6, 12.3) and `L1` | bottom |
| Digital LDO | `U_DLDO1` (29.8, 10.8) | bottom |
| MCU | `U_MCU1` (30.7, 28.3), `L2` (28.7, 19.9), `U_FLASH1` (41.6, 19.2), `Y1` (33.3, 39.7) and the MCU capacitors | bottom |
| USB | `J_USB1` (62.7, 14.5) at the right edge, `U_USB_ESD1` (50.4, 12.9) | top |
| Trigger | `J_TRIG_CSI1` (61.7, 23.4), `J_TRIG_CSI2` (61.7, 29.3) at the right edge, `U_CSI_1` (54.4, 21.7), `U_TP_1` (52.9, 36.0) | top |
| IMU | `J_IMU_MTA1`, `J_IMU_CRA1`, `J_IMU_DP1` at the lower edge (x 19.6, 30.4, 41.3), `U_MUX1` (34.1, 45.0) | top |
| Other | `J_SWD1` (23.2, 38.3), ID EEPROM `U1` (61.3, 36.2) | top |

### 0.3 Pi keep-out

The bottom side faces the board below (the Pi, or the M.2 HAT+ with the stacking extension).
Only flat SMD parts sit there. Tall parts (connectors, pin headers) are on the top side, at the
rim of the core or on the extension. Keep the slot and the `Pi5 J3` and `Pi5 J4` boxes free.

## 1. Working on the layout

### 1.1 Project settings

These are the values in `jtsmm_hat.kicad_pro` (File, Board Setup).

| Setting | Value |
|---------|-------|
| Stack-up | 4 copper layers, 1.616 mm, ENIG |
| Minimum track, clearance | 0.15 mm, 0.12 mm |
| Minimum hole, via, annular ring | 0.3 mm, 0.5 mm, 0.1 mm |
| Copper to edge, hole clearance | 0.3 mm, 0.25 mm |
| Track sizes | 0.15, 0.2, 0.25, 0.3, 0.4, 0.6 mm |
| Via sizes (diameter / drill) | 0.45 / 0.2, 0.55 / 0.3, 0.7 / 0.4 mm |
| Differential pairs (width / gap) | 0.19 / 0.18, 0.2 / 0.4 mm |

| Net class | Clearance | Track | Via | Pair | Patterns |
|-----------|-----------|-------|-----|------|----------|
| `Default` | 0.2 | 0.2 | 0.55 / 0.3 | | `DGND` and all other nets |
| `Power` | 0.2 | 0.4 | 0.7 / 0.4 | | `+5VA`, `+6.5V`, `+3V3D`, `+5V_IN` |
| `USB` | 0.2 | 0.2 | 0.55 / 0.3 | 0.2 / 0.4 | `USB_DP`, `USB_DM` |
| `Analog` | 0.25 | 0.2 | 0.55 / 0.3 | | `AGND` |

The patterns `USB_DP` and `USB_DM` match no net of the board. The USB nets are named
`/mcu/USB1-D+`, `/mcu/USB1-DP` and alike, so the pair was routed by hand with 0.15 mm tracks
and a few 0.3 mm stubs, as described in [`h02`](h02_custom_hat_shield.md) §3.

### 1.2 Workflow for a change

1. Edit the schematic, then Tools, Update PCB from Schematic (F8). New footprints land next to
   the outline.
2. Check footprints against the [footprint table](h09_footprint_master_table.md).
3. Place, route, then fill all zones (B). Fill again after any move, or DRC works on stale
   copper.
4. Inspect, Design Rules Checker. Check the 3D view (Alt+F3) for the stack height.
5. Write `production/` with the KiCad Fabrication Toolkit (§7).

## 2. Four-layer stack-up

| Layer | Role | Zones on revision 0.0.1 |
|-------|------|-------------------------|
| F.Cu (L1) | signals, sEMG front end, connectors | AGND: five zones around `U_ADS1` and the input network. `+3V3D`: three small zones (DVDD feed of `U_ADS1`, at `U_CSI_1`, at `U_TP_1`) |
| In1.Cu (L2) | ground | AGND and DGND, split (§3.2) |
| In2.Cu (L3) | power | `+5VA` (analog part), `+3V3D` (digital part), a small DVDD island (1.1 V core) at `U_MCU1` (§4.1) |
| B.Cu (L4) | MCU, regulators, digital signals | DGND under the exposed pads of `U_MCU1` and `U_FLASH1` and next to `L2`. AGND and `+5VA` at `U_ALDO1`. `+5V_IN` and the switch node `SW` at `U_BOOST1`. `VREG_LX` and DVDD at `L2`. Four small `+3V3D` zones |

The board has 226 vias (178 of 0.7 / 0.4 mm, 39 of 0.55 / 0.3 mm, 9 of 0.8 / 0.4 mm), of which
90 on DGND and 32 on AGND. Track widths are in [`h02`](h02_custom_hat_shield.md) §3.

## 3. Ground planes (AGND / DGND)

The reasons for the split are in [`h07`](h07_power_grounding_safety.md) §2 and TI SBAS499 §12.1.

### 3.1 Two nets, one tie

| Net | Connects to |
|-----|-------------|
| AGND | `U_ADS1` AVSS and VREFN, the sEMG protection and filter parts, `U_ALDO1`, pin 7 (shield) of the three IMU connectors |
| DGND | `U_MCU1`, flash, USB (including the shield of `J_USB1`), `U_BOOST1`, `U_DLDO1`, the Pi ground through `J1`, pin 2 of the IMU connectors, the trigger |

`NT_GND_TIE1` (`NetTie:NetTie-2_SMD_Pad0.5mm`) sits at (−3.15, 38.7) on F.Cu. Pad 1 is AGND,
pad 2 DGND, next to `U_ADS1` pad 32 (AVSS, AGND) and pad 31 (RESV1, DGND). It is the only
connection between the two nets. The Eco1.User label still calls it `R_GND_TIE`.

### 3.2 Split geometry

The split on In1.Cu follows the analog part, not a straight line.

| Region | In1.Cu net |
|--------|-----------|
| x −35 to −15, y 0 to 15 (`U_ALDO1`) | AGND |
| x −35 to about −4, y 15 to 39.5 (boundary steps between x −4.7 and −3.2) | AGND |
| x −35 to 0.25, y 39.5 to 56.5 (sEMG headers, `C9`, `NT_GND_TIE1`) | AGND |
| x about −12.5 to 0, y 0 to 12.5 (power LEDs at the top of the extension) | DGND |
| HAT+ core | DGND |

`U_ADS1` straddles the boundary. Its digital pin row (pins 33 to 48, SPI and control) lies over
DGND, the analog pins over AGND. The SPI lines therefore leave the chip over their own return
plane.

### 3.3 Outer layers

F.Cu and B.Cu have no full ground pour. Local zones (§2) give solid AGND around `U_ADS1` on F.Cu
and DGND under the exposed pads on B.Cu. Stitching vias connect each zone to its own plane on
In1.Cu, never across the split.

### 3.4 Return paths and shields

| Signal | Over | Note |
|--------|------|------|
| sEMG inputs | AGND | no digital traces alongside |
| SPI to `U_ADS1` | DGND | short, meets the digital pin row |
| USB D+ / D− | DGND | away from the analog part |
| IMU pin 2 | DGND | signal return |
| IMU pin 7 | AGND | shield. `J_IMU_DP1` pin 7 also takes the sEMG cable shields on the recording rig ([`h07`](h07_power_grounding_safety.md) §2.3) |

Never bond cable shields to DGND.

## 4. Power planes (L3) and ADS1299 feeds

The schematic is in the [`h07` walkthrough](h07_power_schematic_build_guide.md).

### 4.1 `In2.Cu` zones

| Net | Region | Feeds |
|-----|--------|-------|
| `+5VA` | x −35 to −15 for y 0 to 46, x −15 to −3.3 for y 16.5 to 46 | `U_ADS1` AVDD |
| `+3V3D` | digital part, about x −5 to 57, y 8.6 to 54.5 | MCU, flash, IMU, trigger, `U_ADS1` DVDD |
| DVDD (`VREG_FB`) | island at `U_MCU1` | core supply of the RP2350A |

`+5V_IN` and `+6.5V` are tracks, partly on In2.Cu, not zones.

### 4.2 Routing `+5VA` and `+3V3D` to `U_ADS1`

| Rail | Source | ADS1299 pins | Return |
|------|--------|--------------|--------|
| `+5VA` | `U_ALDO1`, over AGND | AVDD | AVSS to AGND |
| `+3V3D` | `U_DLDO1`, over DGND, through a small F.Cu zone at pins 48 and 50 | DVDD | DGND |

The boost converter and its capacitors stay over DGND. Only the 6.5 V track crosses to
`U_ALDO1`, in the upper strip of the extension. The two supplies join the ground domains only
through `NT_GND_TIE1`.

### 4.3 MCU buck copper relief

The core regulator of the RP2350A is a switching regulator. Its loop is `U_MCU1` `VREG_LX`
(pin 48), `L2` (3.3 µH), DVDD, with `C45` at the input, `C66` at the output and `C46` on DVDD,
plus `R39` (33 Ω) and `C40` (4.7 µF) on `VREG_AVDD`. All of it sits on B.Cu
([`h05`](h05_mcu_schematic_build_guide.md) §1.1).

The RP2350 datasheet (RP-008373-DS-2, §6.3.8.1, Figure 24) asks for no plane copper under the
inductor and the switch node on inner layers. On revision 0.0.1 the In1.Cu DGND zone and the
In2.Cu `+3V3D` zone have a cut-out of about 5 × 6.5 mm (x 26.1 to 31.15, y 18.6 to 25.15)
around `L2` and the `VREG_LX` track, drawn also on Eco1.User. `VREG_LX` is its own small zone on
B.Cu.

For a change in this area, keep the loop small and on one side, take `VREG_FB` from the output
capacitor and do not route it under `L2`, and give the `VREG_AVDD` capacitor its own ground
via.

## 5. Layout checklist

The checks for a next layout. Notes in parentheses give the state of revision 0.0.1.

### 5.1 ADS1299 / EMG

- [ ] Bypass capacitors on the same layer as their pins, no via between capacitor and pin.
- [ ] VCAP1 100 µF next to its pin (`C9` below the package on F.Cu).
- [ ] VREFP 10 µF and 0.1 µF, VREFN to AGND.
- [ ] 4.7 nF C0G across each input pair, 100 Ω series resistors close to the inputs.
- [ ] sEMG connectors on the analog edge.
- [ ] One AGND to DGND connection only, checked in the Net Inspector (on 0.0.1, `NT_GND_TIE1`).

### 5.2 Power / MCU

- [ ] Boost converter over DGND in the digital part, the analog LDO with its capacitors over
  AGND, only the 6.5 V track crossing.
- [ ] Buck loop `VREG_LX`, `L2`, DVDD as small as possible (on 0.0.1, `L2`, `C45`, `C66` on B.Cu
  next to pins 48 to 50).
- [ ] Copper relief under `L2` and `VREG_LX` on In1.Cu and In2.Cu (§4.3, done on 0.0.1).
- [ ] 100 nF at each RP2350A supply pad, under 2 mm, two or more ground vias (on 0.0.1, eleven
  0402 on B.Cu, [`h05`](h05_mcu_schematic_build_guide.md) §1.1.2).
- [ ] Nine or more vias from the exposed pad of the RP2350A to DGND (on 0.0.1, four of 0.7 / 0.4 mm.
  **Add vias on the next revision.**)

### 5.3 Digital / mechanical

- [ ] USB D+ / D− as a short pair, ESD protection at the connector, net class patterns that
  match the USB net names (§1.1).
- [ ] Crystal traces short, aim under 6 mm, nothing routed under the crystal (on 0.0.1, `XIN`
  about 12 mm, `XOUT` about 8 mm with `R53`, [`h02`](h02_custom_hat_shield.md) §3).
- [ ] SPI away from the sEMG inputs.
- [ ] `J1` at (32.5, 4) on F.Cu, `H1`–`H4` unchanged, tall parts on the top side only (§0.3).
- [ ] Nothing tall in the slot or the `Pi5 J3` and `Pi5 J4` boxes.
- [ ] Silkscreen revision and the Eco1.User tie label (`R_GND_TIE`, now `NT_GND_TIE1`) updated.

### 5.4 Optional EMI shield can (H-MECH-01)

Not on revision 0.0.1 (no footprint). A tinplate cage over `U_ADS1` and the input filters
would add to the star ground, not replace it.

| Tier | Frame | Cover | Size |
|------|-------|-------|------|
| A (default) | Würth `36103305S` | `36003300S` | 30 × 30 × 3 mm |
| A compact | Würth `36103255S` | `36003250S` | 25 × 25 × 3 mm |
| B (JLCPCB) | TE `2118717-2` | `2118717-4` | 26.7 × 26.7 mm |

If one is added, put the frame on F.Cu in the analog part, with all frame pads to AGND and
stitched to In1.Cu, and let SPI leave towards the digital part. `C9` may have to sit outside a 3 mm cage. Parts in
[`04_component_catalog.md`](../04_component_catalog.md) (H-MECH-01).

## 6. Tips and test access

- The test pad map is in [`h02`](h02_custom_hat_shield.md) §6.1. Keep pad stubs short. There are
  no test pads on USB D+ / D− or on the sEMG inputs.
- Scope ground for analog signals at `TP_AGND1`, for digital signals at `TP_DGND_PWR1` or
  `TP_DGND_TRIG1`.
- Solid zone connection to AGND under `U_ADS1`, thermal reliefs on DGND are fine for hand
  soldering.
- USB runs at Full Speed (12 Mbit/s), so the pair needs no controlled impedance.
- Run DRC after placement, after filling the zones and before writing the fabrication files.

## 7. Deliverables before fab

| Item | Tool or file |
|------|--------------|
| ERC without errors | `kicad-cli sch erc hardware/jtsmm_hat/jtsmm_hat.kicad_sch`. With KiCad 10.0.8, revision 0.0.1 gives 0 errors and 23 warnings (2026-12-17). They concern 19 symbols that differ from their library copies, three labels on a power net (`GND_IN`, `ALDO1_SENSE`, `IMU_SHLD`) and the renamed footprint of `U_BOOST1` ([`h09`](h09_footprint_master_table.md#power)) |
| DRC clean | Inspect, Design Rules Checker |
| Gerber and drill files | `production/JTS-MM_EMG_IMU_HAT_0.0.1.zip` |
| BOM and placement | `production/bom.csv`, `production/positions_correct.csv`, `production/designators.csv` |
| Review | §5 of this page and [`h02`](h02_custom_hat_shield.md#11-design-review-checklist) §11 |

## See also

[`h02` HAT design](h02_custom_hat_shield.md),
[`h07` power and grounding](h07_power_grounding_safety.md),
[`h03` sEMG front end](h03_emg_frontend.md),
[`h05` MCU sheet](h05_mcu_schematic_build_guide.md),
[`h09` footprints](h09_footprint_master_table.md),
[`h10` review](h10_schematic_logical_review.md).
External sources are the RP2350 datasheet §6.3.8 (Raspberry Pi, RP-008373-DS-2), the ADS1299
datasheet §12.1 (TI SBAS499), [KiCad 10 PCB editor](https://docs.kicad.org/10.0/en/pcbnew/pcbnew.html),
[Raspberry Pi HAT+ specification](https://datasheets.raspberrypi.com/hat/hat-plus-specification.pdf).

<!-- docs-reviewed: 2026-12-17 -->
