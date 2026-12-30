<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# h06 — Trigger I/O sheet (schematic walkthrough)

How the camera trigger is built on the KiCad sheet `hardware/jtsmm_hat/sheets/trigger_io.kicad_sch`
of board revision 0.0.1: two buffers, two voltage dividers, two camera connectors, five test
pads and a panel LED. Read it to check, repair or modify this part of the HAT. The timing of the
trigger is explained in [`h06` synchronization](h06_synchronization.md), the cables in
[`h06` cables](h06_trigger_cable_assembly.md).

## At a glance

- **Input:** `TRIG_PIO`, GPIO13 of the RP2350A, where the PIO program `trigger_gen` makes the
  pulses (40 Hz, 12 ms low time in the recordings).
- **Buffers:** two 74LVC2G241 (`U_CSI_1`, `U_TP_1`). `U_CSI_1` drives the two cameras, `U_TP_1`
  the scope test pad. The fourth buffer output (`U_TP_1` pin 6) is not connected.
- **Camera outputs:** `J_TRIG_CSI1` and `J_TRIG_CSI2` (JST-SH, 2 pins). A divider of 1.5 kΩ and
  1.8 kΩ per output gives about 1.8 V for the 1.8 V input of the Raspberry Pi Global Shutter
  Camera. The InnoMaker cameras of the recordings need 3.3 to 5 V and get it from an NPN switch
  in the cable ([`h06` cables](h06_trigger_cable_assembly.md)).
- **Not on this board revision:** a sync LED output, an isolated output for a USB camera, a BNC
  jack, infrared ring drivers (Step 4).

## Circuit

```text
GPIO13 TRIG_PIO ──┬──► U_CSI_1 1A (pin 2) ──► 1Y (pin 6) ──[R57 1.5k]──┬──► J_TRIG_CSI1 pin 1, TP_CSI1
                  │                                                    └─[R58 1.8k]── DGND
                  ├──► U_CSI_1 2A (pin 5) ──► 2Y (pin 3) ──[R59 1.5k]──┬──► J_TRIG_CSI2 pin 1, TP_CSI2
                  │                                                    └─[R60 1.8k]── DGND
                  ├──► U_TP_1  2A (pin 5) ──► 2Y (pin 3) ──[R55 50 Ω]────► TP_TRIG1
                  ├──► U_TP_1  1A (pin 2) ──► 1Y (pin 6)   not connected
                  ├──► TP_TRIG_PIO1
                  └──[R52 470 Ω]──► LED_TRIG1 (amber) ── DGND

J_TRIG_CSI1/2 pin 2, TP_DGND_TRIG1 ── DGND
```

The nets from the dividers to the connectors have no names on the sheet. KiCad calls them
`Net-(J_TRIG_CSI1-XTR+)` and `Net-(J_TRIG_CSI2-XTR+)`. Only `TRIG_PIO` (`/mcu/TRIG_PIO`) is named.

## Step 0 — Parts

| Ref | Part / value | Footprint | Role |
|-----|--------------|-----------|------|
| `U_CSI_1`, `U_TP_1` | 74LVC2G241 (TI SN74LVC2G241DCUR, LCSC C10430) | `Package_SO:VSSOP-8_2.3x2mm_P0.5mm` | trigger buffers |
| `R57`, `R59` | 1.5 kΩ 1 % | 0603 | divider, series |
| `R58`, `R60` | 1.8 kΩ 1 % | 0603 | divider, to `DGND` |
| `R55` | 50 Ω (LCSC C114625) | 0603 | series resistor of the scope output |
| `R52` | 470 Ω | 0603 | current of the trigger LED |
| `LED_TRIG1` | amber LED (LTST-C190KFKT) | 0603 | shows the trigger pulses |
| `C60`, `C62` | 100 nF | 0402 | decoupling at pin 8 of `U_CSI_1` and `U_TP_1` |
| `C61`, `C63` | 1 µF X7R | 0603 | bulk decoupling next to `U_CSI_1` and `U_TP_1` |
| `J_TRIG_CSI1`, `J_TRIG_CSI2` | JST-SH 2-pin `SM02B-SRSS-TB` | `Connector_JST:JST_SH_SM02B-SRSS-TB_1x02-1MP_P1.00mm_Horizontal` | camera trigger cables |
| `TP_TRIG1`, `TP_DGND_TRIG1`, `TP_CSI1`, `TP_CSI2`, `TP_TRIG_PIO1` | test pad | `TestPoint:TestPoint_Pad_D1.0mm` | scope access (Step 2c) |

KiCad notes:

- The 74LVC2G241 symbol has three units: gate 1 (pins 1, 2, 6), gate 2 (pins 3, 5, 7) and power
  (pins 4, 8). Place all three for each IC, or ERC reports missing supply pins.
- Do not substitute the SN74LVC2G17. It is a Schmitt-trigger buffer without enable pins and has
  another pinout.
- Power on this sheet comes from the global symbols `jtsmm:+3V3D` and `jtsmm:DGND` of the power
  sheet ([`h07` walkthrough](h07_power_schematic_build_guide.md)). No trigger current returns on
  `AGND`, the ground of the sEMG front end ([`h07`](h07_power_grounding_safety.md) §2).

## Step 1 — Sheet port

The sheet has one hierarchical input, `TRIG_PIO`, wired on the root sheet from the `mcu` sheet
(GPIO13). The second trigger-related GPIO, `SYNC_LED_PIO` (GPIO14), ends at the port of the `mcu`
sheet and is not connected on this board revision.

## Step 2 — Buffers

One 74LVC2G241 holds two non-inverting buffers with separate enable pins:

| Pin | Name | `U_CSI_1` | `U_TP_1` |
|-----|------|-----------|----------|
| 1 | 1OE, enable of gate 1, active low | `DGND` | `DGND` |
| 2 | 1A, input of gate 1 | `TRIG_PIO` | `TRIG_PIO` |
| 3 | 2Y, output of gate 2 | `R59` to camera 2 | `R55` to `TP_TRIG1` |
| 4 | GND | `DGND` | `DGND` |
| 5 | 2A, input of gate 2 | `TRIG_PIO` | `TRIG_PIO` |
| 6 | 1Y, output of gate 1 | `R57` to camera 1 | not connected |
| 7 | 2OE, enable of gate 2, active high | `+3V3D` | `+3V3D` |
| 8 | VCC | `+3V3D`, with `C60` | `+3V3D`, with `C62` |

The two enable pins have opposite polarity. Gate 2 drives only with 2OE high, so 2OE goes to
`+3V3D`, not to ground. The 1 µF capacitors `C61` and `C63` sit next to the two ICs.

## Step 2b — Divider for 1.8 V camera inputs

The buffers output 3.3 V. The IMX296 sensor input of the Raspberry Pi Global Shutter Camera is
1.8 V logic. Each camera output therefore has the divider of the Raspberry Pi documentation:

```text
V_out = 3.3 V × 1.8 kΩ / (1.5 kΩ + 1.8 kΩ) ≈ 1.8 V
```

The 1.5 kΩ series resistor also limits the current into a shorted or wrongly connected cable.
Without a load the output is about 1.8 V. With the NPN trigger cable plugged in, the base current
pulls it to about 1.1 V, which still switches the transistor
([`h06` cables](h06_trigger_cable_assembly.md)).

> **Camera input level.** Camera boards with an optocoupler trigger input, such as the InnoMaker
> IMX296 modules of the recordings, need 3.3 to 5 V and about 10 mA. Either keep the divider and
> use the cable with the NPN switch, as the recordings did, or bridge the series resistor
> (`R57`, `R59`) and leave out the shunt (`R58`, `R60`) for 3.3 V directly from the buffer. The
> next board revision gets a jumper per output ([`IMPROVEMENTS.md`](../../IMPROVEMENTS.md)).

Polarity: in the fast trigger mode of the IMX296 (`imx296_fast`), exposure starts at the falling
edge and lasts as long as the input stays low, so the 12 ms low time sets the exposure
([`h06` synchronization](h06_synchronization.md) §3.1).

## Step 2c — Test pads

Five pads on the top side, in the trigger corner at the short edge of the board, reachable with
the HAT on the Pi:

| Pad | Net | Expected high level | Position (x, y in mm) | Distance to `TP_DGND_TRIG1` |
|-----|-----|---------------------|-----------------------|-----------------------------|
| `TP_DGND_TRIG1` | `DGND` | scope ground | (51.0, 21.8) | |
| `TP_TRIG_PIO1` | `TRIG_PIO`, before the buffers | about 3.3 V | (51.6, 27.1) | 5.3 mm |
| `TP_CSI1` | camera 1, at `J_TRIG_CSI1` pin 1 | about 1.8 V (1.1 V with the NPN cable) | (55.1, 25.8) | 5.7 mm |
| `TP_CSI2` | camera 2, at `J_TRIG_CSI2` pin 1 | as `TP_CSI1` | (55.8, 28.0) | 7.8 mm |
| `TP_TRIG1` | buffered copy after `R55` | 3.0 to 3.3 V | (50.6, 33.6) | 11.8 mm |

Bench check:

1. Scope probe on `TP_TRIG1`, ground clip on `TP_DGND_TRIG1` (or pin 2 of a trigger connector).
2. Start the trigger with `jtsmm trigger` or the text command `trig_start` on the HAT's serial
   port. With the applied template configuration: 40 Hz, 12 ms low, 3.0 to 3.3 V, fall time
   below 100 ns.
3. To find a fault, follow the pulse from `TP_TRIG_PIO1` (PIO) to `TP_TRIG1` (buffer) to
   `TP_CSI1` / `TP_CSI2` (camera side). `LED_TRIG1` blinks with the PIO output but shows neither
   level nor edge.

All five pads are full test pads on the copper. They are not used during recordings. Their
place among all test pads of the board is in [`h02`](h02_custom_hat_shield.md) §6.1.

## Step 4 — Options not on revision 0.0.1

None of these blocks has a symbol on the sheet or a footprint on the board:

| Option | What it would add | Use |
|--------|-------------------|-----|
| Sync LED | a MOSFET on `SYNC_LED_PIO` (GPIO14), a resistor and a connector for an LED in the cameras' view, plus a white panel LED | webcams without trigger input (Track A), or an optical cross-check of the timing |
| Isolated USB camera trigger | an optocoupler (TLP291 or PC817) with 220 Ω and 10 kΩ on the free output `U_TP_1` pin 6 | a third camera with USB3 and trigger input (Arducam UC-599, [`h01`](h01_camera_subsystem.md)) |
| BNC jack | a coax jack on the same node as `TP_TRIG1` | repeatable scope connection in labs with several boards |
| Infrared ring driver | a current driver for infrared LED rings | retroreflective markers, not used with printed tags |
| ESD protection of the trigger pins | USBLC6-2SC6 or TPD2E001 at the connectors | cables that leave the bench |

## Step 4b — Panel LED

`LED_TRIG1` (amber) hangs on `TRIG_PIO` through `R52` (470 Ω) with its cathode on `DGND`. It uses
no extra GPIO and shows the operator that the trigger runs. Its place on the board is in
[`h02`](h02_custom_hat_shield.md) §7.4.

## Step 5 — Connectors

| Connector | Pin 1 | Pin 2 | Mating plug |
|-----------|-------|-------|-------------|
| `J_TRIG_CSI1` | camera 1 trigger, about 1.8 V | `DGND` | JST SHR-02V-S-B with SSH-003T-P0.2-H contacts |
| `J_TRIG_CSI2` | camera 2 trigger, about 1.8 V | `DGND` | as above |

The wiring of both cable types (plain for 1.8 V cameras, with NPN switch for 3.3 to 5 V
cameras) is in [`h06` cables](h06_trigger_cable_assembly.md).

## Step 8 — ERC

- All eight pins of each buffer connected, in particular pins 4 (GND) and 8 (VCC). 1OE on
  `DGND`, 2OE on `+3V3D`.
- One series resistor per buffer output (`R57`, `R59`, `R55`). Outputs never tied together.
- The two camera nets are separate nets on separate connectors.
- `U_TP_1` pin 6 carries a no-connect flag.
- No `PWR_FLAG` on this sheet. The power sheet drives the global nets.

## Step 9 — Layout

- The trigger region lies on the top side at the short edge of the HAT, between the USB-C
  connector and the ID EEPROM ([`h02`](h02_custom_hat_shield.md) §7.4). The RP2350A is on the
  bottom side.
- The dividers sit between `U_CSI_1` and the connectors, so the camera nets stay short. The
  camera test pads are next to the connectors.
- No trigger copper under the ADS1299 or in the `AGND` area.
- Decoupling at pin 8 of each buffer.

## Common mistakes

| Mistake | Fix |
|---------|-----|
| Both enable pins on ground | 2OE (pin 7) to `+3V3D`, otherwise gate 2 stays off |
| Only one unit of the buffer symbol placed | place all three units |
| One series resistor shared by two outputs | one resistor per output |
| 3.3 V straight to a 1.8 V camera input | keep the divider (`R57`/`R58`, `R59`/`R60`), measure about 1.8 V at pin 1 |
| Divider kept for a 3.3 to 5 V camera without NPN cable | the camera does not trigger. Use the NPN cable or change the divider (Step 2b) |
| Extra 100 Ω in the camera path | not needed. The 1.5 kΩ already limits the current |

## Names in earlier versions of this guide

Earlier versions of this walkthrough used short working names, some of which are other parts
on the board (for example `U1` is the ID EEPROM, `J1` the Pi header, `R51` and `R53` sit on the
`mcu` sheet). The mapping, for reading older notes:

| Working name | On the board |
|--------------|--------------|
| U1, U2 | `U_CSI_1`, `U_TP_1` |
| R51, R53 (series) | `R57`, `R59` |
| R57, R59 (shunt) | `R58`, `R60` |
| R4 | `R55` |
| R8, D_TRIG | `R52`, `LED_TRIG1` |
| C1, C2 | `C60`, `C62` |
| J1, J2 | `J_TRIG_CSI1`, `J_TRIG_CSI2` |
| TP1 to TP5 | `TP_TRIG1`, `TP_DGND_TRIG1`, `TP_CSI1`, `TP_CSI2`, `TP_TRIG_PIO1` |
| nets `TRIG_CSI1`, `TRIG_CSI2`, `TRIG_BNC` | unnamed nets at the connectors and at `TP_TRIG1` |

## See also

[`h06` synchronization](h06_synchronization.md), [`h06` cables](h06_trigger_cable_assembly.md),
[`h02` HAT design](h02_custom_hat_shield.md), [`h05` MCU sheet](h05_mcu_schematic_build_guide.md),
[schematic conventions](_schematic_build_guide_conventions.md).

<!-- docs-reviewed: 2026-12-17 -->
