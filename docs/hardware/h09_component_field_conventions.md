<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# h09 — Component fields of the schematic (conventions)

Every symbol in the HAT schematic carries text fields that say what to buy and how to fit it. This
page lists the fields, how they are written and how they become the order files. Read it before you
add or replace a part. The footprints are in the [footprint table](h09_footprint_master_table.md).

> [!NOTE]
> Every capacitor in a signal path (filter, crystal load, feed-forward) must be C0G. The capacitance
> of X7R and X5R parts changes with the voltage across them, which distorts the signal.

## Project custom fields

| Field | Purpose | Example |
|-------|---------|---------|
| Value | number or short identity only | `4.7nF`, `ADS1299IPAG` |
| Footprint | full `Library:Name` | `Capacitor_SMD:C_0603_1608Metric` |
| Description | role and specification, for the assembly review | see below |
| Spec | one search string for a distributor, no role | `4.7nF 50V C0G 5% 0603` |
| MPN | manufacturer part number | `GRM1885C1H472JA01D` |
| LCSC Part # | stock number at JLCPCB / LCSC | `C85980` |
| CatalogID | row of the [component catalog](../04_component_catalog.md) | `H-PAS-02` |
| Dielectric | capacitor class | `C0G`, `X7R`, `X5R`, `tantalum` |
| Voltage, Tolerance, Power | ratings | `50V`, `5%`, `63mW` |
| Populate | build option | `YES`, or `ALT` for `U2`, which is not placed |

## Spec field format

| Component | Pattern | Example on the board |
|-----------|---------|----------------------|
| Capacitor | `{value} {voltage} {dielectric} {tolerance} {package}` | `4.7nF 50V C0G 5% 0603` (`C2`–`C8`) |
| Tantalum capacitor | `{value} {voltage} tantalum {tolerance}` | `100uF 10V tantalum 10%` (`C9`) |
| Resistor | `{value} {power} {tolerance} {package}` | `100 63mW 1% 0603` (`R5`) |
| Resistor array | `{MPN} {power} {tolerance}` | `CAY16-1000F4LF 125mW 1%` (`RN1`–`RN3`) |

The description follows this template. A generic text such as `Resistor` is not enough.

```text
{role}: {value} {voltage} {dielectric} {package} ±{tolerance} [{CatalogID}]
CFilt / DRL 4.7 nF (all C0G): 4.7nF 50V C0G 0603 ±5% [H-PAS-02]
```

## Ratings and dielectrics

| Type | Parts | Rating |
|------|-------|--------|
| Signal capacitors | `C2`–`C8` 4.7 nF, `C78` 1.5 nF, `C41`, `C42` 15 pF, `C32` 100 pF | 50 V, C0G (NP0) only, 5 % |
| Bypass | 10 nF to 1 µF | 25 V, X7R, 10 % |
| Bulk | 2.2 µF to 22 µF | 10 V or 16 V (`C45`, `C66` 25 V), X5R, 10 % (`C30`, `C31`, `C45`, `C66` 20 %) |
| VCAP1 of the ADS1299 | `C9` 100 µF | 10 V, tantalum, 10 %. C0G would also work, X7R and X5R never |
| Resistors | 0603 | 63 mW, 5 %, but 1 % for `R5`, `R13`, `R55`, `R57`–`R60` |
| Resistor arrays | `RN1`–`RN3` | 125 mW, 1 % |

Package sizes are in the [footprint table](h09_footprint_master_table.md#100-nf-capacitors-0402).

## JLCPCB assembly

JLCPCB fits the SMT parts and finds them by their LCSC number (`Cxxxxx`), which is not the
manufacturer part number. The KiCad Fabrication Toolkit writes the order files. How to order is in
[`jtsmm_hat/README.md`](../../hardware/jtsmm_hat/README.md#order).

| Deliverable | File in `hardware/jtsmm_hat/` |
|-------------|--------|
| Gerber and drill files | `production/JTS-MM_EMG_IMU_HAT_0.0.1.zip` |
| Placement | `production/positions_correct.csv` |
| Parts with LCSC numbers | [`production/bom.csv`](../../hardware/jtsmm_hat/production/bom.csv) |

You solder four parts by hand, because they have no LCSC number:

| Part | Buy |
|------|-----|
| `J1`, Pi header socket | Samtec HLE-120-02-L-DV-BE-A |
| `J_EMG_N1`, `J_EMG_P1`, sEMG headers | Amphenol 77311-118-06LF |
| `J_EMG_DRL1`, DRL pin | Amphenol 77311-118-01LF |

For the sEMG headers the LCSC column names the series `PPH1-06-UA`, which is not an order number.
Special parts such as the ADS1299 and the Murata chokes are often extended parts at JLCPCB, with a
higher fee. Test pads, mounting holes and the net tie `NT_GND_TIE1` are copper on the board, not
parts to order.

**AISLER** is the alternative. It reads the `MPN` field from the board file, which goes up with the
AISLER Push plugin for KiCad.

## Parts not on the board

| Catalog | Status on revision 0.0.1 |
|---------|--------------------------|
| `U2` AT24CS64-MAHM | footprint only, alternative package of the ID EEPROM `U1` |
| `H-IC-02` REF5025 | not on the board, the ADS1299 uses its internal reference |
| Common-mode capacitor arrays, 470 pF | not on the board |
| `H-IC-11`, `H-CON-04` sync LED driver and connector | not on the board |

## See also

- [Footprint table](h09_footprint_master_table.md)
- [Component catalog](../04_component_catalog.md)
- [HAT project and ordering](../../hardware/jtsmm_hat/README.md)
- [`bom.yaml`](../../hardware/bom/bom.yaml)

<!-- docs-reviewed: 2026-12-30 -->
