<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# h04 — IMU connector sheet (schematic walkthrough)

This page lists every part, pin and net of the KiCad sheet
`hardware/jtsmm_hat/sheets/imu_connectors.kicad_sch` (board revision 0.0.1). Use it to check,
repair or modify the IMU interface of the HAT. The IMUs are described in the
[design note](h04_imu_subsystem.md), the cables in [`h04` cables](h04_imu_cable_assembly.md).

## At a glance

| Connector | IMU | I²C path | INT |
|-----------|-----|----------|-----|
| `J_IMU_MTA1` | jaw IMU (MTA, jaw array) | I2C0, direct | GPIO16 |
| `J_IMU_CRA1` | head IMU (CRA, head array) | I2C1, mux `U_MUX1` channel 0 | GPIO17 |
| `J_IMU_DP1` | none, meant for a pointer IMU (no firmware support) | I2C1, mux channel 1 | GPIO12 |

All three share one reset line (`IMU_NRST`, GPIO22). Pin 7 of each connector is the cable shield
on `AGND`. The head IMU works only with `U_MUX1` fitted, because the board has no bypass. In the
recordings pin 7 of `J_IMU_DP1` took the shield wire of the sEMG cables.

## I2C mux and bus performance

The RP2350A has two I²C blocks for three connectors, so the head and pointer connector share I2C1
through the mux.

| Property | Value |
|----------|-------|
| Bus speed | 400 kHz supported, on-resistance about 6 Ω |
| Extra capacitance | about 3 to 5 pF per enabled channel, small against the cable ([`h04`](h04_imu_subsystem.md) §3.3.1) |
| Channel select | one I²C write to 0x70, about 20 to 40 µs, latches |
| Head and pointer IMU at full rate together | not possible ([`h04`](h04_imu_subsystem.md) §3.4) |
| INT lines | not through the mux |

## Step 0 — Symbols and connectors

All parts are fitted.

| Ref | Part | Role |
|-----|------|------|
| `J_IMU_MTA1`, `J_IMU_CRA1`, `J_IMU_DP1` | JST-SH 7-pin 1.0 mm, `SM07B-SRSS-TB` (`H-CON-02`) | IMU connectors |
| `U_MUX1` | PCA9546APW,118, TSSOP-16 (`H-IC-13`) | I²C mux |
| `R42`, `R46` | 2.2 kΩ to `+3V3D` | pull-ups of I2C0, SDA and SCL |
| `R48`, `R49` | 2.2 kΩ to `+3V3D` | pull-ups of I2C1 before the mux, SDA and SCL |
| `R47` | 10 kΩ to `+3V3D` | holds the mux reset (`I2C_MUX_RST`) high |
| `R50` | 10 kΩ to `+3V3D` | holds `IMU_NRST` high |
| `LED_MTA1`, `LED_CRA1`, `LED_DP1` | green 0603 LED, LTST-C190KGKT | link LEDs ([Step 6b](#step-6b--imu-link-leds-led_mta1-led_cra1-led_dp1)) |
| `R43`, `R44`, `R45` | 470 Ω | LED resistors |
| `C53`, `C55`, `C57` | 100 nF (0402) | bypass at pin 1 of each connector |
| `C54`, `C56`, `C58` | 1 µF (0603) | bulk at pin 1 of each connector |
| `C59` | 100 nF (0402) | bypass of `U_MUX1` |

Symbols and footprints that KiCad does not offer directly:

| Field | IMU connectors | `U_MUX1` |
|-------|----------------|----------|
| Symbol | `Connector:Conn_01x07_Pin` | `Interface_Expansion:TCA9546APW` (pin-compatible TI part) |
| Footprint | `Connector_JST:JST_SH_SM07B-SRSS-TB_1x07-1MP_P1.00mm_Horizontal` | `Package_SO:TSSOP-16_4.4x5mm_P0.65mm` |
| Value | `Conn_01x07_Pin` | `TCA9546APW` |
| MPN | JST `SM07B-SRSS-TB` | PCA9546APW,118 (NXP), LCSC C149507 |

Do not replace the mux by the PCA9544 (20 pins, interrupt inputs) or the PCA9548 (24 pins). A
6-pin JST-SH has no contact for the cable shield.

## Step 1 — 7-pin JST pinout (all jacks)

| Pin | Net | At the breakout |
|-----|-----|-----------------|
| 1 | `+3V3D` | VIN |
| 2 | `DGND` | GND (signal return, not the shield) |
| 3 | SDA | SDA |
| 4 | SCL | SCL |
| 5 | INT, one GPIO per connector | INT |
| 6 | `IMU_NRST` | RST, shared |
| 7 | label `IMU_SHLD`, on `AGND` | not connected, braid only |

> [!NOTE]
> Pin 7 goes to `AGND`. Never connect it to `DGND` or pin 2 ([`h07`](h07_power_grounding_safety.md) §2.3).

With the symbol at 0° (pins on the right), pin 1 is the top pin. Check the numbering against the
JST land in the footprint editor before a new layout.

## Step 2 — Jaw IMU (`J_IMU_MTA1`), I2C0 direct

| Pin | Connects to |
|-----|-------------|
| 1 | `+3V3D`, `C53` (100 nF) and `C54` (1 µF) to `DGND` |
| 2 | `DGND` |
| 3 | `IMU_MTA_SDA`, GPIO20 (I2C0), pull-up `R42` |
| 4 | `IMU_MTA_SCL`, GPIO21 (I2C0), pull-up `R46` |
| 5 | `IMU_MTA_INT`, GPIO16 |
| 6 | `IMU_NRST`, GPIO22 |
| 7 | `AGND` |

## Step 3 — Head IMU (`J_IMU_CRA1`), I2C1 through mux channel 0

| Pin | Connects to |
|-----|-------------|
| 1 | `+3V3D`, `C55` (100 nF) and `C56` (1 µF) to `DGND` |
| 2 | `DGND` |
| 3 | `U_MUX1` pin 4 (SD0) |
| 4 | `U_MUX1` pin 5 (SC0) |
| 5 | `IMU_CRA_INT`, GPIO17 |
| 6 | `IMU_NRST`, GPIO22 |
| 7 | `AGND` |

The RP2350A side of the mux carries the pull-ups. The nets between mux and connectors have neither
pull-up nor label.

| Net | RP2350A | Mux pin | Pull-up |
|-----|---------|---------|---------|
| `IMU_CRA_SDA` | GPIO18 (I2C1) | 15 (SDA) | `R48` |
| `IMU_CRA_SCL` | GPIO19 (I2C1) | 14 (SCL) | `R49` |

## Step 4 — Hierarchical labels (`imu_connectors` → root → `mcu`)

The labels have the same names on both sheets and are wired on the root sheet.

| Label | RP2350A | Notes |
|-------|---------|-------|
| `IMU_MTA_SDA`, `IMU_MTA_SCL` | GPIO20, GPIO21 | I2C0 |
| `IMU_MTA_INT` | GPIO16 | |
| `IMU_CRA_SDA`, `IMU_CRA_SCL` | GPIO18, GPIO19 | I2C1, before the mux |
| `IMU_CRA_INT` | GPIO17 | |
| `IMU_DP_INT` | GPIO12 | INT of `J_IMU_DP1` |
| `IMU_NRST` | GPIO22 | shared reset, driven by the MCU |
| `I2C_MUX_RST` | GPIO23 | mux reset, not driven by the firmware |
| `LED_IMU_MTA_ACT`, `LED_IMU_CRA_ACT`, `LED_IMU_DP_ACT` | GPIO26, GPIO27, GPIO28 | link LEDs |

Power comes from the global symbols `+3V3D`, `DGND` and `AGND` (shield only).

## Step 5 — I2C addresses

| Device | Bus | Address |
|--------|-----|---------|
| Jaw IMU | I2C0 | 0x4A |
| Head IMU | I2C1, mux channel 0 | 0x4A |
| Pointer IMU (not used) | I2C1, mux channel 1 | 0x4A |
| `U_MUX1` | I2C1 | 0x70 (A0, A1, A2 to `DGND`) |

## Step 6 — Shared `IMU_NRST`

`IMU_NRST` joins GPIO22, `R50` and pin 6 of all three connectors. All connected IMUs reset
together when the firmware pulls GPIO22 low.

## Step 6b — IMU link LEDs (`LED_MTA1`, `LED_CRA1`, `LED_DP1`)

Each LED runs from its GPIO through 470 Ω to `DGND`. It lights while its IMU streams.

| GPIO | Resistor | LED |
|------|----------|-----|
| GPIO26 (`LED_IMU_MTA_ACT`) | `R43` | `LED_MTA1` |
| GPIO27 (`LED_IMU_CRA_ACT`) | `R44` | `LED_CRA1` |
| GPIO28 (`LED_IMU_DP_ACT`) | `R45` | `LED_DP1` (stays off) |

## Step 7 — ERC

- Two pull-ups on I2C0, two on I2C1 before the mux, none on the mux channels.
- `U_MUX1` supply, address pins and reset wired. No-connect flags on channels 2 and 3.
- INT nets reach the labels of the `mcu` sheet.
- Pin 7 of every connector on `AGND`, not on `DGND`.

## Step 8 — Mux and pointer path

### Step 8.1 — Alternative without the mux (not captured)

A board for two IMUs only could connect `J_IMU_CRA1` pins 3 and 4 directly to I2C1. Revision 0.0.1
has no footprints for such links, so this needs a new schematic and layout.

### Step 8.2 — `U_MUX1` (PCA9546APW, TSSOP-16)

| Pin | Name | Connected to |
|-----|------|--------------|
| 1, 2, 13 | A0, A1, A2 | `DGND` (address 0x70) |
| 3 | RESET | `I2C_MUX_RST`, `R47` (10 kΩ) to `+3V3D`, GPIO23 |
| 4, 5 | SD0, SC0 | `J_IMU_CRA1` pins 3, 4 |
| 6, 7 | SD1, SC1 | `J_IMU_DP1` pins 3, 4 |
| 8 | GND | `DGND` |
| 9 to 12 | SD2, SC2, SD3, SC3 | not connected |
| 14 | SCL | `IMU_CRA_SCL`, `R49` |
| 15 | SDA | `IMU_CRA_SDA`, `R48` |
| 16 | VCC | `+3V3D`, `C59` (100 nF) to `DGND` |

### Step 8.3 — `J_IMU_DP1` (digitizing pointer)

| Pin | Connects to |
|-----|-------------|
| 1 | `+3V3D`, `C57` (100 nF) and `C58` (1 µF) to `DGND` |
| 2 | `DGND` |
| 3 | `U_MUX1` pin 6 (SD1) |
| 4 | `U_MUX1` pin 7 (SC1) |
| 5 | `IMU_DP_INT`, GPIO12 |
| 6 | `IMU_NRST`, GPIO22 |
| 7 | `AGND` |

A pointer IMU would need a third breakout (`I-01`), a third cable (`I-02`) and firmware support
([`h04`](h04_imu_subsystem.md) §3.4).

### Step 8.4 — Firmware mux control

The firmware writes the channel to 0x70 when it sets up, probes or resets the head IMU. Streaming
reads need no mux write. It never selects channel 1 and does not drive GPIO12 or GPIO23.

| Value | Channel |
|-------|---------|
| `0x01` | 0, head IMU |
| `0x02` | 1, pointer (not used) |
| `0x00` | none |

The code is in `firmware/jtsmm/src/drivers/imu_bus.c`.

## Step 9 — PCB layout

All parts of this sheet are on the top side.

| Part | Place |
|------|-------|
| `J_IMU_MTA1`, `J_IMU_CRA1`, `J_IMU_DP1` | in a row on the long edge opposite the Pi header, x ≈ 20 to 41 mm, y ≈ 53 mm |
| `U_MUX1` | about 9 mm inboard of `J_IMU_CRA1` |
| `LED_MTA1`, `LED_CRA1`, `LED_DP1` | in the LED column at x ≈ 15 mm, not at the connectors |

The sheet has no test pads. Probe SDA, SCL and INT at pins 3, 4 and 5 of a connector with the
cable unplugged. Take the ground from `J_SWD1` pin 1 or `TP_DGND_PWR1`.

## See also

- [`h04` design note](h04_imu_subsystem.md) and [`h04` cables](h04_imu_cable_assembly.md)
- [`h04` KiCad notes on the connectors](h04_imu_kicad_implementation.md)
- [`h05` MCU sheet](h05_mcu_schematic_build_guide.md) (Step 4b, the other end of these nets)
- [Schematic conventions](_schematic_build_guide_conventions.md)

<!-- docs-reviewed: 2026-12-30 -->
