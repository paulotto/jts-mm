<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# h07 — Power sheet (schematic walkthrough)

How the power supply is built on the KiCad sheet `hardware/jtsmm_hat/sheets/power.kicad_sch` of
board revision 0.0.1: one LDO for 3.3 V, a boost and a second LDO for the 5 V analog rail, four
test pads and four panel LEDs. Read it to check, repair or modify this part of the HAT. The
reasons behind the power tree and the ground split are in the
[design note](h07_power_grounding_safety.md).

## At a glance

- **Input:** `+5V_IN` from pins 2 and 4 of the Pi header, ground `GND_IN`, which is `DGND`.
- **`+3V3D`:** `U_DLDO1` (TPS73633, 3.3 V fixed) for the RP2350A, the ADS1299 DVDD, the IMUs
  and the logic.
- **`+5VA`:** `U_BOOST1` (TPS61252) makes `+6.5V` (about 6.45 V), `U_ALDO1` (ADP7142, 5.0 V
  fixed) makes `+5VA` for the ADS1299 AVDD.
- **Grounds:** the boost and the 3.3 V LDO on `DGND`, the analog LDO on `AGND`. The only tie is
  `NT_GND_TIE1` on the `emg` sheet.
- **Not here:** the 1.1 V core switcher of the RP2350A (`L2`) is on the `mcu` sheet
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
| `U_DLDO1` | TPS73633DBVR (catalog `H-IC-04`) | `Package_TO_SOT_SMD:SOT-23-5` | 3.3 V LDO, `+3V3D` |
| `U_BOOST1` | TPS61252DSGR (`H-IC-03b`) | `Package_SON:WSON-8-1EP_2x2mm_P0.5mm_EP0.9x1.6mm` (renamed in the KiCad 10.0.8 library, [`h09`](h09_footprint_master_table.md#power)) | boost to `+6.5V` |
| `U_ALDO1` | ADP7142AUJZ-5.0-R7 (`H-IC-03`) | `Package_TO_SOT_SMD:TSOT-23-5` | 5.0 V LDO, `+5VA` |
| `L1` | 1.0 µH, Abracon AOTA-B201610S1R0MT | `jtsmm:AOTAB201610S3R3101T` | boost inductor |
| `R13`, `R14` | 787 kΩ 1 %, 180 kΩ | 0603 | boost feedback divider |
| `R15` | 20 kΩ | 0603 | boost current limit |
| `R32`, `R33`, `R34` | 1 MΩ, 15 kΩ, 470 Ω | 0603 | power-good pull-ups and LED resistor |
| `C30`, `C31` | 22 µF 10 V X5R | 0805 | boost output |
| `C32` | 100 pF C0G | 0603 | feed-forward across `R13` |
| `C24`, `C26`, `C29`, `C34`, `C37` | 10 µF X5R | 0805 | bulk |
| `C35`, `C36` | 2.2 µF X5R | 0603 | ADP7142 input and output |
| `C25`, `C27`, `C33`, `C38` | 100 nF | 0402 | high-frequency bypass |
| `C28` | 10 nF X7R | 0603 | noise reduction of `U_DLDO1` |
| `LED_5VIN1`, `LED_3V3D_OK1`, `LED_6V5D_PG1`, `LED_5VA_OK1` | green LTST-C190KGKT (`H-PAS-05`) | `LED_SMD:LED_0603_1608Metric` | panel LEDs (Step 8) |
| `R29`, `R31` | 2.2 kΩ | 0603 | LED resistors of `LED_5VIN1`, `LED_5VA_OK1` |
| `R30` | 470 Ω | 0603 | LED resistor of `LED_3V3D_OK1` |
| `TP_5VIN1`, `TP_3V3D1`, `TP_5VA1`, `TP_DGND_PWR1` | test pad | `TestPoint:TestPoint_Pad_D1.0mm` | bench access (Step 5) |

KiCad notes:

- `L1` uses the symbol `jtsmm:AOTA-B201610S3R3-101-T` and the footprint of the 3.3 µH part of
  the same series (same 2016 size) with the value 1uH and the MPN of the 1.0 µH part.
- The regulators use the stock KiCad symbols `Regulator_Linear:TPS73633DBV`,
  `Regulator_Switching:TPS61252DSG` and `Regulator_Linear:ADP7142AUJZ-5.0`.
- Why the TPS61252. It boosts up to 6.5 V, which the LDO needs as headroom. The earlier
  alternatives TPS61299 and TLV61070 stop at 5.5 V output.

## Step 1 — Sheet ports and power symbols

The sheet has three hierarchical labels:

| Label | Direction | Root sheet |
|-------|-----------|------------|
| `+5V_IN` | in | from `HAT_5V0` of the `hat_plus` sheet (Pi header pins 2, 4) |
| `GND_IN` | in | from `HAT_GND` of the `hat_plus` sheet. Joined to `DGND` at the sheet entry |
| `ALDO1_SENSE` | out | to the `emg` sheet, where it meets `+5VA` at the ADS1299 (Step 3) |

The rails are global power symbols of the project library (`jtsmm:+5V_IN`, `jtsmm:+3V3D`,
`jtsmm:+6.5V`, `jtsmm:+5VA`, `jtsmm:AGND`, `jtsmm:DGND`), not sheet ports. The other sheets
use the same symbols. `PWR_FLAG` sits on `+5V_IN`, on `GND_IN`/`DGND` and on `AGND`. The
regulator outputs drive `+3V3D`, `+6.5V` and `+5VA`.

## Step 2 — Digital 3.3 V rail (`U_DLDO1`, TPS73633)

| Pin | Name | Connect to |
|-----|------|------------|
| 1 | IN | `+5V_IN` |
| 2 | GND | `DGND` |
| 3 | EN | `+5V_IN`. The LDO runs whenever 5 V is present. TI allows EN = IN ([TPS736](https://www.ti.com/lit/ds/symlink/tps736.pdf)) |
| 4 | NR | `C28` (10 nF) to `DGND`. Lowers the output noise. Do not tie it to OUT or leave it open |
| 5 | OUT | `+3V3D`, with `C26` (10 µF) and `C27` (100 nF) to `DGND` |

The input shares `C24`, `C29` (10 µF) and `C25` (100 nF) with the boost. The load is about
100 mA, at most 160 mA (estimate, [design note](h07_power_grounding_safety.md) §1.1).

`+3V3D` also feeds `VREG_VIN` of the RP2350A. Its 1.1 V core switcher (`L2`, 3.3 µH, symbol
`jtsmm:AOTA-B201610S3R3-101-T`, 4.7 µF on DVDD, `R39` 33 Ω with `C40` 4.7 µF on
`VREG_AVDD`) is on the `mcu` sheet ([`h05` MCU sheet](h05_mcu_schematic_build_guide.md) §1.1).

## Step 3 — Boost and analog 5 V rail

An LDO cannot make 5.0 V from a 5 V input. The boost first raises it to about 6.45 V, the
ADP7142 then makes 5.0 V from that. The circuit follows Figure 9 and Table 3 of the TPS61252
datasheet, with the feedback divider changed from 5 V to 6.5 V.

### TPS61252 (`U_BOOST1`)

| Pin | Name | Connect to |
|-----|------|------------|
| 1 | GND | `DGND` |
| 2 | VOUT | `+6.5V`, with `C30`, `C31` (22 µF) to `DGND`, `R13`, `C32` and `R32` |
| 3 | FB | `R13` (787 kΩ) from `+6.5V`, `R14` (180 kΩ) to `DGND`, `C32` (100 pF) from `+6.5V` |
| 4 | ILIM | `R15` (20 kΩ) to `DGND`, a valley current limit of 500 mA ±20 % |
| 5 | PG | open drain, `R32` (1 MΩ) to `+6.5V` and `R33` (15 kΩ) to `+5V_IN`, plus the panel LED (Step 8) |
| 6 | EN | `+5V_IN` |
| 7 | SW | `L1` to `+5V_IN` |
| 8 | VIN | `+5V_IN` |
| 9 (EP) | GND | `DGND`, must be soldered |

`+5V_IN` and VIN are one node. `L1` goes from that node to SW only. A second wire from
`+5V_IN` to SW would short `L1`.

Output voltage (TPS61252 datasheet, V_FB = 1.2 V):

```text
V_OUT = V_FB × (1 + R13 / R14) = 1.2 V × (1 + 787 kΩ / 180 kΩ) ≈ 6.45 V
```

787 kΩ is an E96 value. Earlier notes name 795 kΩ, the exact value for 6.5 V.

All returns of the boost (pin 1, the pad, `C30`, `C31`, `R14`, `R15`) go to `DGND`, never to
`AGND`.

Names in the TI datasheet and on the board:

| TI Figure 9 / Table 3 | Value | On the board |
|-----------------------|-------|--------------|
| C1 (input) | 4.7 µF | `C24`, `C29` (10 µF) and `C25` (100 nF), shared with `U_DLDO1` |
| C2 (feed-forward) | 100 pF | `C32` |
| C3 (output) | 2 × 22 µF | `C30`, `C31` |
| L1 | 1.0 µH | `L1` |
| R1, R2 (feedback) | 768 kΩ, 243 kΩ for 5 V | `R13` 787 kΩ, `R14` 180 kΩ for 6.45 V |
| R3 (ILIM) | 20 kΩ | `R15` |
| R4 (PG pull-up) | 1 MΩ | `R32` |

### ADP7142 (`U_ALDO1`)

| Pin | Name | Connect to |
|-----|------|------------|
| 1 | VIN | `+6.5V`, with `C34` (10 µF), `C35` (2.2 µF), `C33` (100 nF) to `AGND` |
| 2 | GND | `AGND` |
| 3 | EN | `+6.5V`, so the LDO starts with the boost |
| 4 | SENSE/ADJ | `ALDO1_SENSE`, which is `+5VA` at the ADS1299 on the `emg` sheet. No divider, the 5.0 V version is fixed |
| 5 | VOUT | `+5VA`, with `C36` (2.2 µF), `C37` (10 µF), `C38` (100 nF) to `AGND` |

The ADP7142 (datasheet Rev. K) accepts 2.7 to 40 V at its input. The specifications are given at
V_IN = V_OUT + 1 V, which the 6.45 V provides. Input and output capacitors of at least 2.2 µF ceramic X5R or X7R,
the input capacitance at least as large as the output capacitance (both 12.3 µF here). Initial
accuracy ±0.8 % typical. The TSOT package has no soft-start pin.

There is no LC filter between boost and LDO. The boost output capacitors return to `DGND`, the
LDO input capacitors to `AGND` on the same `+6.5V` net. The LDO is the boundary into the analog
domain.

## Step 4 — `AGND` and `DGND`

`AGND` and `DGND` are separate nets. Their only connection is the net tie `NT_GND_TIE1`
(`Device:NetTie_2`, footprint `NetTie:NetTie-2_SMD_Pad0.5mm`) on the `emg` sheet, pin 1 to
`AGND`, pin 2 to `DGND`. On the PCB it sits between pads 32 and 31 of `U_ADS1`
([design note](h07_power_grounding_safety.md) §2.2,
[`h03` sEMG sheet](h03_emg_schematic_build_guide.md)). Do not add a second tie.

```text
DGND ◄── U_BOOST1, U_DLDO1, RP2350A, panel LED cathodes, Pi ground (GND_IN)
AGND ◄── U_ALDO1 and its capacitors, ADS1299 analog side, pin 7 of the IMU connectors
(PCB) AGND ──NT_GND_TIE1── DGND at the ADS1299
```

There is no `IMU_SHLD` net. Pin 7 of the IMU connectors is `AGND` directly.

## Step 5 — Bench test points

Four test pads on the `power` sheet, next to the panel LEDs. Their place among all test pads is
in [`h02`](h02_custom_hat_shield.md) §6.1.

| Ref | Net | Use | Accept (DMM) |
|-----|-----|-----|--------------|
| `TP_5VIN1` | `+5V_IN` | 5 V from the Pi under load | 4.8 to 5.2 V |
| `TP_3V3D1` | `+3V3D` | check before the first SWD flash ([`h08`](h08_rp2350_flashing.md)) | 3.135 to 3.465 V |
| `TP_5VA1` | `+5VA` | ADS1299 AVDD | 4.75 to 5.25 V |
| `TP_DGND_PWR1` | `DGND` | meter and scope ground | |

Other probe points are Pi header pins 2 or 4 (`+5V_IN`), pin 1 of `J_IMU_MTA1` against pin 2
(`+3V3D`) and the rail side of `R31` (`+5VA`). `+6.5V` has no pad, `LED_6V5D_PG1` shows its
state. The RP2350A core (DVDD, 1.1 V) has no pad either
([`h05` MCU sheet](h05_mcu_schematic_build_guide.md) §1.6b).

## Step 8 — Power panel LEDs

Four green LEDs (LTST-C190KGKT) show the chain from the Pi 5 V to `+5VA`. They use no GPIO.
All cathodes go to `DGND`. The currents below assume about 2 V forward voltage.

| LED | Value | Wiring | Current |
|-----|-------|--------|---------|
| `LED_5VIN1` | `LED_5VIN_Green` | `+5V_IN` ── `R29` 2.2 kΩ ── LED | about 1.4 mA |
| `LED_3V3D_OK1` | `LED_3V3D_OK_Green` | `+3V3D` ── `R30` 470 Ω ── LED | about 3 mA |
| `LED_6V5D_PG1` | `LED_6V5D_PG_Green` | PG of `U_BOOST1` ── `R34` 470 Ω ── LED, PG pulled up by `R33` 15 kΩ to `+5V_IN` | about 0.2 mA |
| `LED_5VA_OK1` | `LED_5VA_OK_Green` | `+5VA` ── `R31` 2.2 kΩ ── LED | about 1.4 mA |

```text
+6.5V ──[R32 1M]── PG (pin 5) ──[R33 15k]── +5V_IN
                     │
                     └──[R34 470]──► LED_6V5D_PG1 ── DGND
```

PG of the TPS61252 is an open drain. It is released once the feedback voltage reaches 95 % of
its nominal value and pulls low when it falls below 90 % (datasheet §10.3.6). So
`LED_6V5D_PG1` is on while the boost regulates and off on a fault. PG has two pull-ups.
`R32` (1 MΩ) goes to `+6.5V` and `R33` (15 kΩ) to `+5V_IN`, and `R33` sets the LED current.
Because `R33` sits on the input rail, PG would float high with EN low and the LED could glow with
the boost off. On this board EN is tied to VIN.

`LED_5VA_OK1` shows only that `+5VA` is present, not the margin of the regulation. If
`LED_6V5D_PG1` is on and `LED_5VA_OK1` off, suspect `U_ALDO1` or a short on `+5VA`. The
order at power-up is `LED_5VIN1`, `LED_3V3D_OK1`, `LED_6V5D_PG1`, `LED_5VA_OK1`.

## Step 9 — ERC

- `PWR_FLAG` on `+5V_IN`, `GND_IN`/`DGND` and `AGND`.
- EN of all three regulators connected (`U_DLDO1` and `U_BOOST1` to `+5V_IN`, `U_ALDO1` to
  `+6.5V`).
- NR of `U_DLDO1` with 10 nF to `DGND`.
- Boost returns on `DGND`, `U_ALDO1` returns on `AGND`.
- SENSE of `U_ALDO1` on `ALDO1_SENSE`, which ends on `+5VA` on the `emg` sheet.

## Step 10 — Layout

- The boost (`U_BOOST1`, `L1`, `C30`, `C31`) and `U_DLDO1` sit on the bottom side in the
  digital part of the board, `U_ALDO1` with its capacitors on the bottom side of the analog
  extension.
- Regulator capacitors directly at the IC pins
  ([design note](h07_power_grounding_safety.md) §1.5).
- Keep the boost switch node (`L1` to SW) small and over `DGND`.
- The ground split and the star tie are described in the
  [design note](h07_power_grounding_safety.md) §2 and [`h10`](h10_kicad_pcb_layout_guide.md).

## Not on the board

There is no infrared ring driver, no ring supply and no other 5 V load output on the `power`
sheet ([design note](h07_power_grounding_safety.md) §1.2 and §4).

## See also

[Design note](h07_power_grounding_safety.md), [`h02` HAT design](h02_custom_hat_shield.md),
[`h03` sEMG sheet](h03_emg_schematic_build_guide.md), [`h05` MCU sheet](h05_mcu_schematic_build_guide.md),
[`h09` footprints](h09_footprint_master_table.md), [schematic conventions](_schematic_build_guide_conventions.md).

<!-- docs-reviewed: 2026-12-17 -->
