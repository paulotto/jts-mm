<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# h07 — Power sheet (schematic walkthrough)

This page lists every part, pin and net of the KiCad sheet
`hardware/jtsmm_hat/sheets/power.kicad_sch` (board revision 0.0.1). Use it to check, repair or
modify the power supply of the HAT. Why the supply and the grounds are built this way is explained
in the [design note](h07_power_grounding_safety.md).

## At a glance

| Rail | Made by | Feeds | Ground |
|------|---------|-------|--------|
| `+5V_IN` | Pi header pins 2 and 4 | the three regulators | `DGND` |
| `+3V3D`, 3.3 V | `U_DLDO1` (TPS73633) | RP2350A, ADS1299 DVDD, IMUs, logic | `DGND` |
| `+6.5V`, about 6.45 V | `U_BOOST1` (TPS61252) | `U_ALDO1` only | `DGND` |
| `+5VA`, 5.0 V | `U_ALDO1` (ADP7142) | ADS1299 AVDD | `AGND` |

The 1.1 V core supply of the RP2350A is on the `mcu` sheet
([`h05` MCU sheet](h05_mcu_schematic_build_guide.md) §1.1).

## Circuit

```text
+5V_IN ──┬── C24 10µ, C29 10µ, C25 100n ── DGND
         ├──► U_DLDO1 IN (1), EN (3) ──► OUT (5) ──► +3V3D ── C26 10µ, C27 100n ── DGND
         │                          NR (4) ── C28 10n ── DGND
         ├──► U_BOOST1 VIN (8), EN (6)
         └── L1 1µH ──► U_BOOST1 SW (7)
                         VOUT (2) ──► +6.5V ── C30, C31 22µ ── DGND
                                            ├── C34 10µ, C35 2.2µ, C33 100n ── AGND
                                            ├── R13 787k ─┬─ FB (3) ── R14 180k ── DGND
                                            │   C32 100p ─┘
                                            └──► U_ALDO1 VIN (1), EN (3) ──► VOUT (5) ──► +5VA ── C36 2.2µ, C37 10µ, C38 100n ── AGND
                         ILIM (4) ── R15 20k ── DGND            SENSE (4) ◄── ALDO1_SENSE ◄── +5VA at the ADS1299
                         PG (5) ── R32 1M ── +6.5V, R33 15k ── +5V_IN (Step 8)
                         GND (1), EP (9) ── DGND              GND (2) ── AGND
```

## Step 0 — Parts

| Ref | Part / value | Footprint | Role |
|-----|--------------|-----------|------|
| `U_DLDO1` | TPS73633DBVR (`H-IC-04`) | `Package_TO_SOT_SMD:SOT-23-5` | 3.3 V LDO |
| `U_BOOST1` | TPS61252DSGR (`H-IC-03b`) | `Package_SON:WSON-8-1EP_2x2mm_P0.5mm_EP0.9x1.6mm` | boost converter |
| `U_ALDO1` | ADP7142AUJZ-5.0-R7 (`H-IC-03`) | `Package_TO_SOT_SMD:TSOT-23-5` | 5.0 V LDO |
| `L1` | 1.0 µH, Abracon AOTA-B201610S1R0MT | `jtsmm:AOTAB201610S3R3101T` | boost inductor |
| `R13`, `R14` | 787 kΩ 1 %, 180 kΩ | 0603 | boost feedback divider |
| `R15` | 20 kΩ | 0603 | boost current limit |
| `R32`, `R33` | 1 MΩ, 15 kΩ | 0603 | power-good pull-ups |
| `R29`, `R31` | 2.2 kΩ | 0603 | resistors of `LED_5VIN1`, `LED_5VA_OK1` |
| `R30`, `R34` | 470 Ω | 0603 | resistors of `LED_3V3D_OK1`, `LED_6V5D_PG1` |
| `C24`, `C26`, `C29`, `C34`, `C37` | 10 µF X5R | 0805 | bulk |
| `C30`, `C31` | 22 µF 10 V X5R | 0805 | boost output |
| `C35`, `C36` | 2.2 µF X5R | 0603 | `U_ALDO1` input and output |
| `C25`, `C27`, `C33`, `C38` | 100 nF | 0402 | high-frequency bypass |
| `C28` | 10 nF X7R | 0603 | noise reduction of `U_DLDO1` |
| `C32` | 100 pF C0G | 0603 | feed-forward across `R13` |
| `LED_5VIN1`, `LED_3V3D_OK1`, `LED_6V5D_PG1`, `LED_5VA_OK1` | green LTST-C190KGKT (`H-PAS-05`) | `LED_SMD:LED_0603_1608Metric` | panel LEDs |
| `TP_5VIN1`, `TP_3V3D1`, `TP_5VA1`, `TP_DGND_PWR1` | test pad | `TestPoint:TestPoint_Pad_D1.0mm` | bench access |

- **`L1`** uses symbol and footprint of the 3.3 µH part of the same series (same size), with the
  value `1uH` and the part number of the 1.0 µH part.
- **`U_BOOST1`** was chosen because it boosts up to 6.5 V. The TPS61299 and TLV61070 stop at 5.5 V,
  which leaves the LDO no headroom. Its footprint has a new name in the KiCad 10.0.8 library
  ([`h09`](h09_footprint_master_table.md#power)).
- **Symbols** are the stock `Regulator_Linear:TPS73633DBV`, `Regulator_Switching:TPS61252DSG` and
  `Regulator_Linear:ADP7142AUJZ-5.0`.

## Step 1 — Sheet ports and power symbols

| Label | Direction | Root sheet |
|-------|-----------|------------|
| `+5V_IN` | in | from `HAT_5V0` of the `hat_plus` sheet |
| `GND_IN` | in | from `HAT_GND` of the `hat_plus` sheet, joined to `DGND` at the sheet entry |
| `ALDO1_SENSE` | out | to the `emg` sheet, where it meets `+5VA` at the ADS1299 |

The rails are global power symbols of the project library (`jtsmm:+3V3D` and alike), not sheet
ports. `PWR_FLAG` sits on `+5V_IN`, on `GND_IN`/`DGND` and on `AGND`.

## Step 2 — Digital 3.3 V rail (`U_DLDO1`, TPS73633)

| Pin | Name | Connect to |
|-----|------|------------|
| 1 | IN | `+5V_IN`, with `C24`, `C29` (10 µF) and `C25` (100 nF) to `DGND` |
| 2 | GND | `DGND` |
| 3 | EN | `+5V_IN`, so the LDO runs whenever 5 V is present |
| 4 | NR | `C28` (10 nF) to `DGND`. Do not tie it to OUT or leave it open |
| 5 | OUT | `+3V3D`, with `C26` (10 µF) and `C27` (100 nF) to `DGND` |

The load is about 100 mA, at most 160 mA (estimate, [design note](h07_power_grounding_safety.md) §1.1).

## Step 3 — Boost and analog 5 V rail

The boost raises 5 V to about 6.45 V, and the LDO makes a clean 5.0 V from it. The boost circuit
follows Figure 9 and Table 3 of the TPS61252 datasheet, with another feedback divider.

### TPS61252 (`U_BOOST1`)

| Pin | Name | Connect to |
|-----|------|------------|
| 1 | GND | `DGND` |
| 2 | VOUT | `+6.5V`, with `C30`, `C31` (22 µF) to `DGND` |
| 3 | FB | `R13` (787 kΩ) and `C32` (100 pF) from `+6.5V`, `R14` (180 kΩ) to `DGND` |
| 4 | ILIM | `R15` (20 kΩ) to `DGND`, a valley current limit of 500 mA ±20 % |
| 5 | PG | open drain, `R32` (1 MΩ) to `+6.5V`, `R33` (15 kΩ) to `+5V_IN`, LED (Step 8) |
| 6 | EN | `+5V_IN` |
| 7 | SW | `L1` to `+5V_IN` |
| 8 | VIN | `+5V_IN` |
| 9 (EP) | GND | `DGND`, must be soldered |

The converter regulates until its feedback pin sees 1.2 V (V_FB). The divider therefore sets the
output voltage:

```text
V_OUT = V_FB × (1 + R13 / R14) = 1.2 V × (1 + 787 kΩ / 180 kΩ) ≈ 6.45 V
```

- `L1` is the only connection between `+5V_IN` and SW. A second wire would short it.
- All returns of the boost go to `DGND`, never to `AGND`.

Parts with other values than in the datasheet circuit:

| Datasheet | On the board |
|-----------|--------------|
| C1 4.7 µF (input) | `C24`, `C29` 10 µF, `C25` 100 nF |
| R1 768 kΩ, R2 243 kΩ (5 V output) | `R13` 787 kΩ, `R14` 180 kΩ |

C2 is `C32`, C3 is `C30` and `C31`, R3 is `R15`, R4 is `R32`.

### ADP7142 (`U_ALDO1`)

| Pin | Name | Connect to |
|-----|------|------------|
| 1 | VIN | `+6.5V`, with `C34` (10 µF), `C35` (2.2 µF), `C33` (100 nF) to `AGND` |
| 2 | GND | `AGND` |
| 3 | EN | `+6.5V`, so the LDO starts with the boost |
| 4 | SENSE/ADJ | `ALDO1_SENSE`, which is `+5VA` at the ADS1299. No divider, the output is fixed |
| 5 | VOUT | `+5VA`, with `C36` (2.2 µF), `C37` (10 µF), `C38` (100 nF) to `AGND` |

| Property (datasheet Rev. K) | Value |
|-----------------------------|-------|
| Input range | 2.7 to 40 V, specified at 1 V above the output |
| Capacitors | X5R or X7R, at least 2.2 µF each, input at least as large as output (12.3 µF each here) |
| Initial accuracy | ±0.8 % typical |

There is no LC filter between boost and LDO. The LDO is the boundary into the analog domain.

## Step 4 — `AGND` and `DGND`

The only connection of the two nets is the net tie `NT_GND_TIE1` on the `emg` sheet
(`Device:NetTie_2`, footprint `NetTie:NetTie-2_SMD_Pad0.5mm`), pin 1 on `AGND` and pin 2 on `DGND`.
Do not add a second tie ([design note](h07_power_grounding_safety.md) §2.2).

| Ground | Parts of this sheet |
|--------|---------------------|
| `DGND` | `U_BOOST1`, `U_DLDO1`, panel LEDs, `GND_IN` |
| `AGND` | `U_ALDO1` and `C33` to `C38` |

## Step 5 — Bench test points

Measure with a multimeter against `TP_DGND_PWR1`. The pads sit next to the panel LEDs. All test pads
of the board are in [`h02`](h02_custom_hat_shield.md) §6.1.

| Ref | Net | Use | Accept |
|-----|-----|-----|--------|
| `TP_5VIN1` | `+5V_IN` | 5 V from the Pi under load | 4.8 to 5.2 V |
| `TP_3V3D1` | `+3V3D` | check before the first flash ([`h08`](h08_rp2350_flashing.md)) | 3.135 to 3.465 V |
| `TP_5VA1` | `+5VA` | ADS1299 AVDD | 4.75 to 5.25 V |
| `TP_DGND_PWR1` | `DGND` | meter and scope ground | |

`+6.5V` has no pad, but `LED_6V5D_PG1` shows its state.

## Step 8 — Power panel LEDs

Four green LEDs show the chain from the Pi to `+5VA`. They light in the order of the table. All
cathodes go to `DGND`. The currents assume about 2 V forward voltage.

| LED | Wiring | Current | Dark means |
|-----|--------|---------|------------|
| `LED_5VIN1` | `+5V_IN`, `R29` 2.2 kΩ | about 1.4 mA | no 5 V from the Pi |
| `LED_3V3D_OK1` | `+3V3D`, `R30` 470 Ω | about 3 mA | `U_DLDO1` or a short on `+3V3D` |
| `LED_6V5D_PG1` | power-good pin, `R34` 470 Ω | about 0.2 mA (dim by design) | the boost does not regulate |
| `LED_5VA_OK1` | `+5VA`, `R31` 2.2 kΩ | about 1.4 mA | `U_ALDO1` or a short on `+5VA`, if the LED before it is on |

```text
+6.5V ──[R32 1M]── PG (pin 5) ──[R33 15k]── +5V_IN
                     │
                     └──[R34 470]──► LED_6V5D_PG1 ── DGND
```

The power-good pin is released once the feedback voltage reaches 95 % of its nominal value and
pulls low below 90 % (TPS61252 datasheet §10.3.6). `R33` sets the LED current. `LED_5VA_OK1` shows
only that the voltage is present, so measure `TP_5VA1` to check its value.

## Step 9 — ERC

- `PWR_FLAG` on `+5V_IN`, `GND_IN`/`DGND` and `AGND`.
- EN of `U_DLDO1` and `U_BOOST1` on `+5V_IN`, EN of `U_ALDO1` on `+6.5V`.
- NR of `U_DLDO1` with 10 nF to `DGND`.
- Boost returns on `DGND`, `U_ALDO1` returns on `AGND`.
- SENSE of `U_ALDO1` on `ALDO1_SENSE`, which ends on `+5VA` on the `emg` sheet.

## Step 10 — Layout

- The regulators are on the bottom side. `U_BOOST1` and `U_DLDO1` sit in the digital part, `U_ALDO1`
  on the analog extension.
- Place regulator capacitors directly at the pins.
- Keep the switch node (`L1` to SW) small and over `DGND`.

Zones and the ground split are in [`h10`](h10_kicad_pcb_layout_guide.md).

## See also

- [Design note](h07_power_grounding_safety.md)
- [`h02` HAT design](h02_custom_hat_shield.md)
- [`h05` MCU sheet](h05_mcu_schematic_build_guide.md)
- [Footprint table](h09_footprint_master_table.md)
- [Schematic conventions](_schematic_build_guide_conventions.md)

<!-- docs-reviewed: 2026-12-30 -->
