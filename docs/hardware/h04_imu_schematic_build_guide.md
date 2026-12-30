<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# h04 — IMU connector sheet (schematic walkthrough)

How the IMU interface is built on the KiCad sheet `hardware/jtsmm_hat/sheets/imu_connectors.kicad_sch`
of board revision 0.0.1: three 7-pin connectors, the I²C pull-ups, the I²C mux and three link
LEDs. The BNO085 breakouts are off the board. Read it to check, repair or modify this part of
the HAT. The IMUs themselves are described in [`h04_imu_subsystem.md`](h04_imu_subsystem.md),
the cables in [`h04_imu_cable_assembly.md`](h04_imu_cable_assembly.md).

## At a glance

- **Jaw IMU** (MTA, on the jaw array): `J_IMU_MTA1`, I2C0 directly (GPIO20 SDA, GPIO21 SCL),
  INT on GPIO16.
- **Head IMU** (CRA, on the head array): `J_IMU_CRA1`, I2C1 (GPIO18 SDA, GPIO19 SCL) through
  channel 0 of the mux `U_MUX1`, INT on GPIO17.
- **Pointer IMU connector**: `J_IMU_DP1`, I2C1 through mux channel 1, INT on GPIO12. Fitted but
  not supported by the firmware. In the recordings only its pin 7 was used, for the shield wire
  of the sEMG cables ([`h03_emg_cable_assembly.md`](h03_emg_cable_assembly.md)).
- **Shared reset** `IMU_NRST` on GPIO22. Pin 7 of every connector is the cable shield on `AGND`.
- `U_MUX1` has no bypass. The head IMU works only with the mux fitted. Mux channels 2 and 3 are
  not connected.

The GPIO map of the whole HAT is in [`h05_microcontroller_firmware.md`](h05_microcontroller_firmware.md) §1.1,
the MCU side of these nets in [`h05_mcu_schematic_build_guide.md`](h05_mcu_schematic_build_guide.md) Step 4b.
The drawing legend is in [`_schematic_build_guide_conventions.md`](_schematic_build_guide_conventions.md).

## I2C mux and bus performance

| Effect | Size | Note |
|--------|------|------|
| Bus speed | PCA9546A supports 400 kHz, on-resistance about 6 Ω | one pull-up pair on the upstream side (`R48`, `R49`) |
| Extra capacitance | about 3 to 5 pF per enabled channel | small against the cable ([`h04`](h04_imu_subsystem.md) §3.3.1) |
| Channel select | one I²C write to 0x70 (about 20 to 40 µs) when the channel changes | the selection latches |
| Head and pointer IMU at full rate together | not possible, the two channels share I2C1 | [`h04`](h04_imu_subsystem.md) §3.4 |
| INT lines | not through the mux | GPIO17 (head), GPIO12 (pointer) |

The jaw IMU on I2C0 is not affected. The mux exists because the RP2350A has two I²C blocks, not
three.

## Step 0 — Symbols and connectors

Parts on the sheet, all fitted (footprints: [`h09_footprint_master_table.md`](h09_footprint_master_table.md)):

| Ref | Part | Notes |
|-----|------|-------|
| `J_IMU_MTA1`, `J_IMU_CRA1`, `J_IMU_DP1` | JST-SH 7-pin 1.0 mm, `SM07B-SRSS-TB` | same pinout, pin 7 on `AGND` (catalog `H-CON-02`) |
| `U_MUX1` | PCA9546APW,118 (TSSOP-16) | catalog `H-IC-13`, KiCad symbol and value `TCA9546APW` (pin-compatible) |
| `R42`, `R46` | 2.2 kΩ | I2C0 pull-ups to `+3V3D`, `R42` on SDA, `R46` on SCL |
| `R48`, `R49` | 2.2 kΩ | I2C1 pull-ups upstream of the mux, `R48` on SDA, `R49` on SCL |
| `R50` | 10 kΩ | `IMU_NRST` to `+3V3D` |
| `R47` | 10 kΩ | `U_MUX1` RESET (`I2C_MUX_RST`) to `+3V3D` |
| `LED_MTA1`, `LED_CRA1`, `LED_DP1` with `R43`, `R44`, `R45` | green 0603 LED (LTST-C190KGKT), 470 Ω | [Step 6b](#step-6b--imu-link-leds-led_mta1-led_cra1-led_dp1) |
| `C53`, `C55`, `C57` | 100 nF (0402) | `+3V3D` to `DGND` at pin 1 of each connector |
| `C54`, `C56`, `C58` | 1 µF (0603) | bulk at each connector |
| `C59` | 100 nF (0402) | `U_MUX1` VCC |

### Connector symbol and footprint in KiCad 10

KiCad has no schematic symbol for the `SM07B-SRSS`. The footprint is in `Connector_JST`. The
sheet uses a generic symbol with the JST footprint, as the debug connector on `mcu.kicad_sch`:

| Field | Value |
|-------|-------|
| Symbol | `Connector:Conn_01x07_Pin` |
| Footprint | `Connector_JST:JST_SH_SM07B-SRSS-TB_1x07-1MP_P1.00mm_Horizontal` |
| Value | `Conn_01x07_Pin` |
| MPN | JST `SM07B-SRSS-TB` (1.0 mm pitch, horizontal SMD) |

Why 7 pins: the BNO085 on I²C needs six signals (supply, ground, SDA, SCL, INT, nRST), and the
cable braid needs its own contact. A 6-pin housing has no position for it. At the breakout the
cable wires are soldered to the pads and the braid is cut back
([`h04_imu_cable_assembly.md`](h04_imu_cable_assembly.md)). KiCad notes for the connectors:
[`h04_imu_kicad_implementation.md`](h04_imu_kicad_implementation.md).

### `U_MUX1` symbol and footprint in KiCad 10

The default KiCad libraries have no `PCA9546A`. The pin-compatible TI TCA9546A is in
`Interface_Expansion`:

| Field | On the sheet |
|-------|--------------|
| Symbol | `Interface_Expansion:TCA9546APW` |
| Footprint | `Package_SO:TSSOP-16_4.4x5mm_P0.65mm` |
| Value | `TCA9546APW` |
| MPN | PCA9546APW,118 (NXP) |
| LCSC | C149507 |

Search for `9546` in `Interface_Expansion`. Do not pick the PCA9544 (a multiplexer with interrupt
inputs and 20 pins) or the PCA9548 (8 channels, 24 pins).

## Step 1 — 7-pin JST pinout (all jacks)

The same on `J_IMU_MTA1`, `J_IMU_CRA1` and `J_IMU_DP1` ([`h04`](h04_imu_subsystem.md) §3.3):

| Pin | Net | At the breakout |
|-----|-----|-----------------|
| 1 | `+3V3D` | VIN |
| 2 | `DGND` | GND (signal return, not the shield) |
| 3 | SDA | SDA |
| 4 | SCL | SCL |
| 5 | INT | INT, one GPIO per connector |
| 6 | `IMU_NRST` | RST, shared |
| 7 | label `IMU_SHLD`, on `AGND` | not connected, braid only |

Pin 7 goes through the label `IMU_SHLD` to the global `AGND`. It is not connected to `DGND` or
pin 2 ([`h07`](h07_power_grounding_safety.md) §2.3).

## Step 2 — Jaw IMU (`J_IMU_MTA1`), I2C0 direct

```text
+3V3D ──┬── C53 (100nF) ── DGND
        ├── C54 (1µF) ──── DGND
        └──► J_IMU_MTA1 pin 1

DGND ──► J_IMU_MTA1 pin 2

J_IMU_MTA1 pin 3 (SDA) ──┬── R42 (2.2k) ── +3V3D
                         └──► hierarchical IMU_MTA_SDA  → mcu GPIO20 (I2C0_SDA)

J_IMU_MTA1 pin 4 (SCL) ──┬── R46 (2.2k) ── +3V3D
                         └──► hierarchical IMU_MTA_SCL  → mcu GPIO21 (I2C0_SCL)

J_IMU_MTA1 pin 5 (INT) ──► hierarchical IMU_MTA_INT  → mcu GPIO16

J_IMU_MTA1 pin 6 ──► IMU_NRST (shared, Step 6)
J_IMU_MTA1 pin 7 ──► IMU_SHLD ──► AGND
```

## Step 3 — Head IMU (`J_IMU_CRA1`), I2C1 through mux channel 0

SDA and SCL go to `U_MUX1` channel 0. INT and the supply are direct.

```text
+3V3D ──┬── C55 (100nF) ── DGND
        ├── C56 (1µF) ──── DGND
        └──► J_IMU_CRA1 pin 1

DGND ──► J_IMU_CRA1 pin 2

J_IMU_CRA1 pin 3 ──► U_MUX1 pin 4 (SD0)
J_IMU_CRA1 pin 4 ──► U_MUX1 pin 5 (SC0)

J_IMU_CRA1 pin 5 (INT) ──► hierarchical IMU_CRA_INT  → mcu GPIO17

J_IMU_CRA1 pin 6 ──► IMU_NRST
J_IMU_CRA1 pin 7 ──► IMU_SHLD ──► AGND
```

Upstream side of I2C1 (mux to MCU):

```text
IMU_CRA_SDA ──┬── R48 (2.2k) ── +3V3D
              ├──► hierarchical IMU_CRA_SDA  → mcu GPIO18 (I2C1_SDA)
              └──► U_MUX1 pin 15 (SDA)

IMU_CRA_SCL ──┬── R49 (2.2k) ── +3V3D
              ├──► hierarchical IMU_CRA_SCL  → mcu GPIO19 (I2C1_SCL)
              └──► U_MUX1 pin 14 (SCL)
```

The HAT has pull-ups only upstream of the mux. The nets between `U_MUX1` and the connectors
have no pull-up and no label. Only `IMU_CRA_SDA` and `IMU_CRA_SCL` reach the RP2350A. There are
no labels `IMU_DP_SDA` or `IMU_DP_SCL`.

## Step 4 — Hierarchical labels (`imu_connectors` → root → `mcu`)

The labels have the same names on both sheets. Each is wired on the root sheet
([`h02_hat_plus_schematic_build_guide.md`](h02_hat_plus_schematic_build_guide.md), Part B).

| Label | RP2350A | Notes |
|-------|---------|-------|
| `IMU_MTA_SDA`, `IMU_MTA_SCL` | GPIO20, GPIO21 | I2C0 |
| `IMU_MTA_INT` | GPIO16 | |
| `IMU_CRA_SDA`, `IMU_CRA_SCL` | GPIO18, GPIO19 | I2C1, upstream of the mux |
| `IMU_CRA_INT` | GPIO17 | |
| `IMU_DP_INT` | GPIO12 | INT of `J_IMU_DP1` |
| `IMU_NRST` | GPIO22 | shared reset, driven by the MCU |
| `I2C_MUX_RST` | GPIO23 | `U_MUX1` RESET, held high by `R47` |
| `LED_IMU_MTA_ACT`, `LED_IMU_CRA_ACT`, `LED_IMU_DP_ACT` | GPIO26, GPIO27, GPIO28 | outputs on `mcu`, inputs here |

Power on the sheet comes from the global symbols `+3V3D`, `DGND` and `AGND` (shield only).

## Step 5 — I2C addresses

| Device | Bus | Address | Strap on the HAT |
|--------|-----|---------|------------------|
| Jaw IMU (BNO085) | I2C0 | 0x4A | none, own bus |
| Head IMU (BNO085) | I2C1, mux channel 0 | 0x4A | none |
| Pointer IMU (BNO085, not used) | I2C1, mux channel 1 | 0x4A | none, the mux separates the channels |
| `U_MUX1` | I2C1 | 0x70 | A0, A1, A2 to `DGND` |

## Step 6 — Shared `IMU_NRST`

```text
IMU_NRST ──┬── R50 (10k) ── +3V3D
           ├──► J_IMU_MTA1 pin 6
           ├──► J_IMU_CRA1 pin 6
           ├──► J_IMU_DP1 pin 6
           └──► hierarchical IMU_NRST → mcu GPIO22
```

All connected BNO085s reset together when the firmware pulls GPIO22 low.

## Step 6b — IMU link LEDs (`LED_MTA1`, `LED_CRA1`, `LED_DP1`)

One green 0603 LED (`LED_SMD:LED_0603_1608Metric`) per connector, all fitted:

```text
LED_IMU_MTA_ACT (GPIO26) ──[R43 470Ω]──► LED_MTA1 ──► DGND
LED_IMU_CRA_ACT (GPIO27) ──[R44 470Ω]──► LED_CRA1 ──► DGND
LED_IMU_DP_ACT  (GPIO28) ──[R45 470Ω]──► LED_DP1  ──► DGND
```

The firmware lights `LED_MTA1` and `LED_CRA1` while that IMU streams. `LED_DP1` stays off.

## Step 7 — ERC

- Two pull-ups on I2C0 (`R42`, `R46`), two on I2C1 upstream (`R48`, `R49`), none on the mux
  channels.
- `U_MUX1` VCC, GND, address pins and RESET wired. Channels 2 and 3 carry no-connect flags.
- INT nets reach the hierarchical labels of `mcu`.
- Pin 7 of every connector on `AGND`, not on `DGND`.

## Step 8 — Mux and pointer path

### Step 8.1 — Alternative without the mux (not captured)

A board for the jaw and head IMU only could leave out the mux and connect `J_IMU_CRA1` pins 3
and 4 directly to I2C1 (two 0 Ω links). Revision 0.0.1 has no footprints for such links, so this
needs a schematic and PCB change.

### Step 8.2 — `U_MUX1` (PCA9546APW, TSSOP-16)

KiCad symbol and footprint as in [Step 0](#u_mux1-symbol-and-footprint-in-kicad-10). Pin
wiring (TSSOP pin numbers):

| Pin | Name | Connected to |
|-----|------|--------------|
| 1, 2, 13 | A0, A1, A2 | `DGND` (address 0x70) |
| 3 | RESET | `I2C_MUX_RST`, `R47` (10 kΩ) to `+3V3D`, GPIO23 |
| 4, 5 | SD0, SC0 | `J_IMU_CRA1` pins 3, 4 |
| 6, 7 | SD1, SC1 | `J_IMU_DP1` pins 3, 4 |
| 8 | GND | `DGND` |
| 9 to 12 | SD2, SC2, SD3, SC3 | not connected |
| 14 | SCL | `IMU_CRA_SCL` (upstream, `R49`) |
| 15 | SDA | `IMU_CRA_SDA` (upstream, `R48`) |
| 16 | VCC | `+3V3D`, `C59` (100 nF) to `DGND` |

### Step 8.3 — `J_IMU_DP1` (digitizing pointer)

Same pinout as Step 1. INT is not muxed.

```text
+3V3D ──┬── C57 (100nF) ── DGND
        ├── C58 (1µF) ──── DGND
        └──► J_IMU_DP1 pin 1

DGND ──► J_IMU_DP1 pin 2

J_IMU_DP1 pin 3 ──► U_MUX1 pin 6 (SD1)
J_IMU_DP1 pin 4 ──► U_MUX1 pin 7 (SC1)

J_IMU_DP1 pin 5 (INT) ──► hierarchical IMU_DP_INT  → mcu GPIO12

J_IMU_DP1 pin 6 ──► IMU_NRST
J_IMU_DP1 pin 7 ──► IMU_SHLD ──► AGND
```

A pointer IMU would need a third BNO085 breakout (catalog `I-01`) and a third cable as in
[`h04_imu_cable_assembly.md`](h04_imu_cable_assembly.md) (catalog `I-02`, LiYCY (TP)
3 × 2 × 0.14 mm² with braid), plus firmware support ([`h04`](h04_imu_subsystem.md) §3.4).

### Step 8.4 — Firmware mux control

The control register of the PCA9546A selects the channels: `0x01` channel 0 (head IMU), `0x02`
channel 1 (pointer), `0x00` none. The firmware writes `0x01` to 0x70 whenever it sets up, probes
or resets the head IMU (`imu_bus.c`, `imu_mux_select_cra`). The selection latches, so streaming
reads need no mux write. The firmware never selects channel 1 and does not drive GPIO12 or
GPIO23. `R47` holds the mux RESET high. The USB record types `0x17` to `0x19` are reserved for a
pointer IMU and not sent ([`h05`](h05_microcontroller_firmware.md) §3.2).

## Step 9 — PCB layout

All parts of this sheet are on the top side:

- The three connectors sit in a row on the long edge opposite the 40-pin header (`J_IMU_MTA1`,
  `J_IMU_CRA1`, `J_IMU_DP1` from x ≈ 20 mm to 41 mm at y ≈ 53 mm), away from the sEMG headers.
- `U_MUX1` sits about 9 mm inboard of `J_IMU_CRA1`.
- `LED_MTA1`, `LED_CRA1` and `LED_DP1` are in the LED column at x ≈ 15 mm with the user, sEMG
  lead-off, fault and capture LEDs, not at the connectors.

### Probe points

The sheet has no test pads. Probe at the connectors with the cable unplugged:

| Net | Probe point |
|-----|-------------|
| `IMU_MTA_SDA`, `IMU_MTA_SCL`, `IMU_MTA_INT` | `J_IMU_MTA1` pins 3, 4, 5 |
| head and pointer SDA, SCL (mux side), INT | `J_IMU_CRA1` / `J_IMU_DP1` pins 3, 4, 5 |

Ground for a logic analyzer: `J_SWD1` pin 1 or `TP_DGND_PWR1`. All test pads of the board are in
[`h02`](h02_custom_hat_shield.md) §6.1.

## Schematic status

With `Conn_01x07_Pin` at 0° (pins on the right), KiCad pin 1 is the top pin. It carries
`+3V3D`, and pin 7 carries the shield, as in [Step 1](#step-1--7-pin-jst-pinout-all-jacks).
Check the pin numbering against the JST land in the footprint editor before a new layout.

## See also

[`h04` design note](h04_imu_subsystem.md), [`h04` cables](h04_imu_cable_assembly.md),
[`h04` KiCad notes](h04_imu_kicad_implementation.md),
[`h05` MCU sheet](h05_mcu_schematic_build_guide.md),
[`h07` power and grounding](h07_power_grounding_safety.md),
[schematic conventions](_schematic_build_guide_conventions.md).

<!-- docs-reviewed: 2026-12-17 -->
