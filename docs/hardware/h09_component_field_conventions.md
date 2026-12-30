<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# h09 — Component fields of the schematic (conventions)

Which fields the symbols of the HAT schematic carry (`hardware/jtsmm_hat/`, board revision
0.0.1), how they are written, and how they turn into the assembly BOM. Read it before adding or
replacing a part. The footprints are in the [footprint table](h09_footprint_master_table.md).

## At a glance

- Each part carries Value, Footprint, Description, MPN and LCSC number, most also CatalogID,
  Spec and the ratings (Dielectric, Voltage, Tolerance, Power).
- The production files are for JLCPCB, which assembles the SMT parts
  ([`h02`](h02_custom_hat_shield.md#10-manufacturing) §10). They are
  [`production/bom.csv`](../../hardware/jtsmm_hat/production/bom.csv) and
  `production/positions_correct.csv`, written by the KiCad Fabrication Toolkit. The parts
  without an LCSC number (`J1`, the sEMG pin headers) are soldered by hand.
- C0G is required for every signal capacitor (filter, crystal load, feed-forward). VCAP1 of the
  ADS1299 is tantalum.

## Project custom fields

| Field | Purpose | Example |
|-------|---------|---------|
| CatalogID | row of [`04_component_catalog.md`](../04_component_catalog.md) | `H-PAS-02`, `H-IC-10` |
| Dielectric | capacitor class | `C0G`, `X7R`, `X5R`, `tantalum` |
| Tolerance | R or C tolerance | `1%`, `5%`, `10%` |
| Voltage | capacitor voltage rating | `50V`, `25V`, `10V` |
| Power | resistor power rating | `63mW`, `125mW` |
| Spec | one search string for a distributor | `4.7nF 50V C0G 5% 0603` |
| MPN | manufacturer part number | `GRM1885C1H472JA01D` |
| LCSC Part # | JLCPCB / LCSC stock number | `C85980` |
| Populate | build option | `YES` on all parts except `U2` (`ALT`, also marked DNP in KiCad) |

### JLCPCB assembly

JLCPCB places parts by LCSC number (`Cxxxxx`), its stock number, which is not the
manufacturer part number. An order takes these files.

| Deliverable | Source |
|-------------|--------|
| Gerber and drill files | `production/JTS-MM_EMG_IMU_HAT_0.0.1.zip` |
| Placement | `production/positions_correct.csv` |
| BOM with LCSC numbers | `production/bom.csv` |
| Parts soldered by hand | the lines without LCSC number: `J1` (Samtec HLE-120-02-L-DV-BE-A) and `J_EMG_N1`, `J_EMG_P1`, `J_EMG_DRL1` |

For the sEMG headers the LCSC column of `bom.csv` names the header series `PPH1-06-UA`, which is
not an order number. The headers bought were Amphenol 77311-118-06LF and 77311-118-01LF
([`bom.yaml`](../../hardware/bom/bom.yaml)). Common passives and ICs are usually basic parts
at JLCPCB. Special parts such as the ADS1299 and the Murata chokes are often extended parts,
with a higher fee.

### AISLER assembly

AISLER reads the `MPN` field from the symbols (and from the PCB after an update from the
schematic). This project uses only the field name `MPN`. The PCB goes up with the AISLER Push
plugin for KiCad, the hand-soldered parts are bought separately (Simple Supply or Mouser).

### Test pads and mounting holes

The test pads (`TestPoint:TestPoint_Pad_D1.0mm`), the mounting holes and the net tie
`NT_GND_TIE1` are copper on the board, not parts to order. They come with the Gerber files and
are not in the assembly BOM.

## Spec field format (comprehensive)

The Spec field is the string to paste into a distributor search.

| Component | Spec pattern | Example on the board |
|-----------|--------------|----------------------|
| Capacitor | `{value} {voltage} {dielectric} {tolerance} {package}` | `4.7nF 50V C0G 5% 0603` (`C2`–`C8`) |
| 100 nF bypass | same pattern | `100nF 25V X7R 10% 0402`, GRM155R71C104KA88D (LCSC C71629), 28 on the board |
| Tantalum (VCAP1) | `{value} {voltage} tantalum {tolerance}` | `100uF 10V tantalum 10%` (`C9`) |
| Resistor | `{value} {power} {tolerance} {package}` | `100 63mW 1% 0603` (`R5`) |
| Resistor array | `{MPN} {power} {tolerance}` | `CAY16-1000F4LF 125mW 1%` (`RN1`–`RN3`) |

### Default passive ratings (0603 unless noted)

The 100 nF bypass capacitors are 0402, except `C1` on `hat_plus`
([100 nF capacitors](h09_footprint_master_table.md#100-nf-capacitors-0402)). Capacitors of 1 µF
and more are 0603 or 0805, except the 4.7 µF `C45` and `C66` (0402) at the core regulator of
the RP2350A.

| Type | Voltage | Dielectric | Tolerance | Power |
|------|---------|------------|-----------|-------|
| C0G signal capacitor (filter, crystal load, feed-forward) | 50 V | C0G | 5 % | |
| Bypass, 10 nF to 1 µF | 25 V | X7R | 10 % | |
| Bulk, 2.2 µF to 22 µF | 10 V or 16 V (`C45`, `C66`: 25 V) | X5R | 10 % (`C30`, `C31`, `C45`, `C66`: 20 %) | |
| VCAP1 | 10 V | tantalum | 10 % | |
| Resistor 0603 | | | 5 %, 1 % on `R5`, `R13`, `R55`, `R57`–`R60` | 63 mW |
| Resistor array `RN1`–`RN3` (1206) | | | 1 % | 125 mW |

## Value vs Description policy

| Field | Content | Why |
|-------|---------|-----|
| Value | number or short identity only (`4.7nF`, `100`, `ADS1299IPAG`) | stable grouping in the BOM |
| Description | role and spec | assembly review |
| Spec | spec only, no role | distributor search |
| Footprint | full `Library:Name` | always with the library prefix |

### Description template

```text
{role}: {value} {voltage} {dielectric} {package} ±{tolerance} [{CatalogID}]
```

Examples from the schematic follow.

| Part | Description | Spec |
|------|-------------|------|
| `C3` | `CFilt / DRL 4.7 nF (all C0G): 4.7nF 50V C0G 0603 ±5% [H-PAS-02]` | `4.7nF 50V C0G 5% 0603` |
| `C9` | `ADS1299 VCAP1 reservoir: 100uF 10V tantalum ±10% [H-PAS-04]` | `100uF 10V tantalum 10%` |
| `RN1` | `EMG series-R array: CAY16-1000F4LF 125mW ±1% [H-PAS-02]` | `CAY16-1000F4LF 125mW 1%` |
| `C12` | `HF decouple 100nF: 25V X7R 0402 ±10% [H-PAS-04]` | `100nF 25V X7R 10% 0402` |

## Dielectric rules (must appear in Dielectric and/or Spec)

| Role | Required |
|------|----------|
| sEMG filter and DRL 4.7 nF (`C2`–`C8`), bias feedback 1.5 nF (`C78`), crystal load 15 pF (`C41`, `C42`) | C0G (NP0) only |
| Feed-forward 100 pF of the TPS61252 divider (`C32`) | C0G |
| VCAP1 100 µF of the ADS1299 (`C9`) | C0G or tantalum, never X7R or X5R. On the board: tantalum, Kemet case B (3528) |
| Power and digital bypass (100 nF, 1 µF, 10 µF) | X7R or X5R |
| sEMG series resistors (`RN1`–`RN3`, `R5`) | 1 % |

Generic KiCad descriptions (`Unpolarized capacitor`, `Resistor`) are not enough.

## Parts not fitted and options not on the board

| Catalog | Status on revision 0.0.1 |
|---------|--------------------------|
| `U2` AT24CS64-MAHM | symbol and footprint, not placed (`Populate` = `ALT`). Alternative package of the ID EEPROM `U1` |
| H-IC-13 PCA9546APW (`U_MUX1`) | fitted. CRA and DP share I2C1 through it ([`h04` walkthrough](h04_imu_schematic_build_guide.md)) |
| H-IC-02 REF5025 | not on the board. The ADS1299 uses its internal reference |
| Common-mode capacitor arrays, 470 pF | not on the board |
| H-IC-11, H-CON-04 sync LED driver and connector | not on the board |

## See also

[`h09` footprint table](h09_footprint_master_table.md),
[`04_component_catalog.md`](../04_component_catalog.md),
[`hardware/jtsmm_hat/README.md`](../../hardware/jtsmm_hat/README.md),
[`bom.yaml`](../../hardware/bom/bom.yaml).

<!-- docs-reviewed: 2026-12-17 -->
