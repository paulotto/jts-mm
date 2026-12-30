<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# h06 — Trigger I/O sheet (schematic walkthrough)

This page walks through the camera trigger part of the HAT,
`hardware/jtsmm_hat/sheets/trigger_io.kicad_sch`, as built on board revision 0.0.1. Read it to check,
repair or change this part of the board. Why and when the pulses are sent is in
[`h06` synchronization](h06_synchronization.md), the cables are in
[`h06` cables](h06_trigger_cable_assembly.md).

## At a glance

| Item | As built |
|------|----------|
| Input | `TRIG_PIO`, GPIO13 of the microcontroller, 40 Hz with 12 ms low time in the recordings |
| Buffers | two 74LVC2G241, `U_CSI_1` for the cameras, `U_TP_1` for the oscilloscope pad |
| Camera outputs | `J_TRIG_CSI1`, `J_TRIG_CSI2`, 2-pin JST-SH, about 1.8 V |
| Panel | `LED_TRIG1` (amber) |
| Test pads | five, all on the top side (Step 2c) |

The pin of the microcontroller drives neither cable directly. The buffers stand in between, so a
long or shorted cable cannot disturb the signal on the board. The dividers behind the buffers lower
the voltage to the level that a bare IMX296 camera sensor needs.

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

KiCad calls the two nets at the connectors `Net-(J_TRIG_CSI1-XTR+)` and `Net-(J_TRIG_CSI2-XTR+)`,
because they have no label. The legend of the drawing is in the
[schematic conventions](_schematic_build_guide_conventions.md).

## Step 0 — Parts

| Ref | Part / value | Footprint | Role |
|-----|--------------|-----------|------|
| `U_CSI_1`, `U_TP_1` | 74LVC2G241 (TI SN74LVC2G241DCUR, LCSC C10430) | `Package_SO:VSSOP-8_2.3x2mm_P0.5mm` | trigger buffers |
| `R57`, `R59` | 1.5 kΩ 1 % | 0603 | divider, series |
| `R58`, `R60` | 1.8 kΩ 1 % | 0603 | divider, to `DGND` |
| `R55` | 50 Ω (LCSC C114625) | 0603 | series resistor of the scope output |
| `R52` | 470 Ω | 0603 | current of the trigger LED |
| `LED_TRIG1` | amber LED (LTST-C190KFKT) | 0603 | shows the trigger pulses |
| `C60`, `C62` | 100 nF | 0402 | supply capacitor at pin 8 of `U_CSI_1` and `U_TP_1` |
| `C61`, `C63` | 1 µF X7R | 0603 | larger supply capacitor next to `U_CSI_1` and `U_TP_1` |
| `J_TRIG_CSI1`, `J_TRIG_CSI2` | JST-SH 2-pin `SM02B-SRSS-TB` | `Connector_JST:JST_SH_SM02B-SRSS-TB_1x02-1MP_P1.00mm_Horizontal` | camera trigger cables |
| `TP_TRIG1`, `TP_DGND_TRIG1`, `TP_CSI1`, `TP_CSI2`, `TP_TRIG_PIO1` | test pad | `TestPoint:TestPoint_Pad_D1.0mm` | scope access (Step 2c) |

- The symbol of the 74LVC2G241 has three units, gate 1 (pins 1, 2, 6), gate 2 (pins 3, 5, 7) and
  power (pins 4, 8). Place all three for each chip.
- Do not replace it by the SN74LVC2G17. That chip has another pinout and no enable pins.
- Power comes from the global symbols `jtsmm:+3V3D` and `jtsmm:DGND`. No trigger current returns
  through `AGND`, the ground of the sEMG inputs ([`h07`](h07_power_grounding_safety.md) §2).

## Step 1 — Sheet port

The sheet has one hierarchical input, `TRIG_PIO`. The root sheet connects it to the `mcu` sheet. The
line for a sync LED, `SYNC_LED_PIO` (GPIO14), ends at the `mcu` sheet and is not connected.

## Step 2 — Buffers

One 74LVC2G241 holds two buffers that do not invert. Each has its own enable pin:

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

The two enable pins work in opposite directions. Gate 1 needs 1OE low, gate 2 needs 2OE high.

## Step 2b — Divider for 1.8 V camera inputs

The buffers give 3.3 V, but the trigger input of the Raspberry Pi Global Shutter Camera takes 1.8 V.
Two resistors per output divide the voltage:

```text
V_out = 3.3 V × R_low / (R_series + R_low) = 3.3 V × 1.8 kΩ / (1.5 kΩ + 1.8 kΩ) ≈ 1.8 V
```

`R_series` is `R57` or `R59`, `R_low` is `R58` or `R60`. The series resistor also limits the current
into a shorted cable. The formula holds as long as the cable draws almost no current. The cable with
the transistor switch draws a little, so there you measure about 1.1 V. This is normal and still
switches the transistor.

> [!NOTE]
> Cameras with an optocoupler input, such as the InnoMaker IMX296 modules of the recordings, need 3.3
> to 5 V and about 10 mA. This divider cannot drive them.

Two ways to drive such a camera:

- **As in the recordings.** Keep the board as it is and use the
  [cable with the NPN switch](h06_trigger_cable_assembly.md).
- **Rework for 3.3 V.** Bridge `R57` and `R59` and remove `R58` and `R60`. Then a plain cable is
  enough. The next board revision gets a jumper per output
  ([`IMPROVEMENTS.md`](../../IMPROVEMENTS.md)).

## Step 2c — Test pads

The pads lie in the trigger corner at the short edge of the board. You can reach them with the HAT on
the Pi.

| Pad | Net | Expected high level | Position (x, y in mm) | Distance to `TP_DGND_TRIG1` |
|-----|-----|---------------------|-----------------------|-----------------------------|
| `TP_DGND_TRIG1` | `DGND` | scope ground | (51.0, 21.8) | |
| `TP_TRIG_PIO1` | `TRIG_PIO`, before the buffers | about 3.3 V | (51.6, 27.1) | 5.3 mm |
| `TP_CSI1` | camera 1, at `J_TRIG_CSI1` pin 1 | about 1.8 V (1.1 V with the NPN cable) | (55.1, 25.8) | 5.7 mm |
| `TP_CSI2` | camera 2, at `J_TRIG_CSI2` pin 1 | as `TP_CSI1` | (55.8, 28.0) | 7.8 mm |
| `TP_TRIG1` | buffered copy after `R55` | 3.0 to 3.3 V | (50.6, 33.6) | 11.8 mm |

To check the trigger you need the flashed HAT with power, the recorder on the Pi and an oscilloscope.

1. Clip the probe ground to `TP_DGND_TRIG1` and touch `TP_TRIG1` with the probe.
2. Run `jtsmm config apply`, then `jtsmm trigger`.
3. Expect 40 pulses per second, 12 ms low, high level 3.0 to 3.3 V, fall time below 100 ns.
   `LED_TRIG1` flickers.
4. Touch `TP_CSI1` and `TP_CSI2`. Expect the same pulses at about 1.8 V, or 1.1 V with the NPN cable.
5. Stop with `jtsmm trigger --stop`.

If a pulse is missing, follow it from `TP_TRIG_PIO1` (microcontroller) to `TP_TRIG1` (buffer) to
`TP_CSI1` and `TP_CSI2` (cameras). The fault lies between the last good and the first bad pad.

## Step 4 — Options not on revision 0.0.1

| Option | What it would add | Use |
|--------|-------------------|-----|
| Sync LED | a MOSFET on `SYNC_LED_PIO` (GPIO14), a resistor and a connector for an LED in the cameras' view, plus a white panel LED | webcams without trigger input (Track A), or an optical cross-check of the timing |
| Isolated USB camera trigger | an optocoupler (TLP291 or PC817) with 220 Ω and 10 kΩ on the free output `U_TP_1` pin 6 | a third camera with USB3 and trigger input (Arducam UC-599, [`h01`](h01_camera_subsystem.md)) |
| BNC jack | a coax jack on the same node as `TP_TRIG1` | repeatable scope connection in labs with several boards |
| Infrared ring driver | a current driver for infrared LED rings | retroreflective markers, not used with printed tags |
| ESD protection of the trigger pins | USBLC6-2SC6 or TPD2E001 at the connectors | cables that leave the bench |

## Step 4b — Panel LED

`LED_TRIG1` hangs on `TRIG_PIO` through `R52` and needs no pin of its own. It is lit while the trigger
is idle and flickers while it runs.

## Step 5 — Connectors

| Connector | Pin 1 | Pin 2 | Mating plug |
|-----------|-------|-------|-------------|
| `J_TRIG_CSI1` | camera 1 trigger, about 1.8 V | `DGND` | JST SHR-02V-S-B with SSH-003T-P0.2-H contacts |
| `J_TRIG_CSI2` | camera 2 trigger, about 1.8 V | `DGND` | as above |

## Step 8 — ERC

Check in KiCad:

- All eight pins of each buffer are connected. 1OE is on `DGND`, 2OE on `+3V3D`.
- Each used output has its own series resistor (`R57`, `R59`, `R55`). No outputs are tied together.
- The two camera nets are separate.
- `U_TP_1` pin 6 carries a no-connect flag.
- There is no `PWR_FLAG` on this sheet. The power sheet drives the global nets.

## Step 9 — Layout

- The trigger parts are on the top side, at the short edge between the USB-C connector and the ID
  EEPROM ([`h02`](h02_custom_hat_shield.md) §7.4).
- The dividers sit between `U_CSI_1` and the connectors, so the camera lines stay short.
- Keep trigger copper away from the ADS1299 and the `AGND` area.
- Place `C60` and `C62` at pin 8 of the buffers.

## Common mistakes

| Mistake | Fix |
|---------|-----|
| Both enable pins on ground | connect 2OE (pin 7) to `+3V3D`, otherwise gate 2 stays off |
| Only one unit of the buffer symbol placed | place all three units |
| One series resistor shared by two outputs | one resistor per output |
| 3.3 V straight to a 1.8 V camera input | keep the divider and measure about 1.8 V at pin 1 |
| Plain cable on a camera that needs 3.3 to 5 V | the camera does not trigger. Use the NPN cable or rework the divider (Step 2b) |
| Extra 100 Ω in the camera line | not needed, the 1.5 kΩ already limit the current |

## See also

- [`h06` synchronization](h06_synchronization.md), timing and accuracy
- [`h06` cables](h06_trigger_cable_assembly.md)
- [`h05` MCU sheet](h05_mcu_schematic_build_guide.md)
- [`h02` HAT design](h02_custom_hat_shield.md)

<!-- docs-reviewed: 2026-12-30 -->
