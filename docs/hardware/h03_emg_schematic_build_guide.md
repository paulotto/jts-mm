<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# h03 — sEMG sheet (schematic walkthrough)

How the sEMG front end is built on the KiCad sheet `hardware/jtsmm_hat/sheets/emg.kicad_sch` of
board revision 0.0.1: the ADS1299 with its supplies and straps, six input channels, the DRL
path, five test pads and the ground tie. Read it to check, repair or modify this part of the
HAT. The reasons for the values and the register settings are in the
[design note](h03_emg_frontend.md), the electrode cables in [`h03` cables](h03_emg_cable_assembly.md).

## At a glance

- **ADC:** `U_ADS1`, ADS1299IPAG (TQFP-64), unipolar supply `+5VA` / `AGND`, digital `+3V3D`,
  internal 4.5 V reference.
- **Inputs:** headers `J_EMG_P1` and `J_EMG_N1` (1 × 6) for CH1 to CH6, `J_EMG_DRL1` (1 × 1) for
  the DRL electrode on `IN8N`. Per leg 100 Ω (`RN1` to `RN3`), ESD (`D5` to `D7`), one choke per
  pair (`FL1` to `FL6`) and 4.7 nF across each pair (`C3` to `C8`).
- **Warning:** on this revision the resistor arrays cross the inputs of **channels 2, 4 and
  6** (Step 2).
- **DRL path:** `R5`, `D8`, `FL7`, `C2`, `R6` to `IN8N`. Bias loop `R8`, `C78` at the chip.
- **Not on this board revision:** a reference IC, common-mode capacitors to ground, circular
  patient connectors with a shield contact, a shield can (last section).

## How to read the diagrams

```text
A ──┬── 1µF ── B        a 1 µF capacitor from node A to node B
    └──► PIN            node A also connects to PIN
[100Ω]                  a series part in the line
1→2, 4→3                the two windings of a common-mode choke
```

ADS1299 pin numbers are those of the TQFP-64 package and the KiCad symbol
`Analog_ADC:ADS1299`.

## Step 0 — Library and footprint setup

Parts on the `emg` sheet as captured (values, MPNs and LCSC numbers are in the symbol fields).
The footprint rules of the whole board are in [`h09`](h09_footprint_master_table.md#emg).

| Ref | Part / value | Symbol | Footprint |
|-----|--------------|--------|-----------|
| `U_ADS1` | ADS1299IPAGR | `Analog_ADC:ADS1299` | `Package_QFP:TQFP-64_10x10mm_P0.5mm` |
| `RN1` to `RN3` | Bourns CAY16-1000F4LF, 4 × 100 Ω 1 % | `Device:R_Pack04` | `jtsmm:Bourns_RESCAF80P320X160X60-8N` |
| `D5` to `D8` | TPD4E1B06DRLR | `jtsmm:TPD4E1B06` | `jtsmm:TPD4E1B06DRLR_SOT50P160X60-6N` |
| `FL1` to `FL7` | Murata DLW21SN900SQ2L | `Device:Filter_EMI_CommonMode` | `jtsmm:FIL_Murata_DLW21SN900SQ2L` |
| `C2` to `C8` | 4.7 nF C0G 50 V (GRM1885C1H472JA01D) | `Device:C` | 0603 |
| `C78` | 1.5 nF C0G (GRM1885C1H152JA01D) | `Device:C` | 0603 |
| `C9` | 100 µF tantalum 10 V (T491B107K010AT) | `Device:C` | `Capacitor_Tantalum_SMD:CP_EIA-3528-21_Kemet-B` |
| `C10`, `C11`, `C15`, `C18`, `C19`, `C21`, `C74` to `C77`, `C79` | 1 µF X7R | `Device:C` | 0603 |
| `C12` to `C14`, `C22` | 100 nF X7R (GRM155R71C104KA88D) | `Device:C` | 0402 |
| `C16`, `C17`, `C20` | 10 µF X5R | `Device:C` | 0805 |
| `R5` | 100 Ω 1 % | `Device:R` | 0603 |
| `R6` | 220 kΩ | `Device:R` | 0603 |
| `R8` | 1 MΩ | `Device:R` | 0603 |
| `R7`, `R9` to `R12` | 10 kΩ | `Device:R` | 0603 |
| `J_EMG_P1`, `J_EMG_N1` | 1 × 6 pin header | `Connector:Conn_01x06_Pin` | `PinHeader_1x06_P2.54mm_Vertical` |
| `J_EMG_DRL1` | 1 × 1 pin header | `Connector:Conn_01x01_Pin` | `PinHeader_1x01_P2.54mm_Vertical` |
| `NT_GND_TIE1` | net tie, copper only, no BOM line | `Device:NetTie_2` | `NetTie:NetTie-2_SMD_Pad0.5mm` |
| `TP_ADS_DRDY1`, `TP_VREFP1`, `TP_AGND1`, `TP_BIASOUT1`, `TP_VCAP1` | test pad | `Connector:TestPoint` | `TestPoint:TestPoint_Pad_D1.0mm` |

KiCad notes:

- The `jtsmm` symbol and footprint libraries are registered in the project's `sym-lib-table`
  and `fp-lib-table`. Custom footprints go into `libs/jtsmm.pretty`.
- The TPD4E1B06 has six pins: IO1, IO2, GND (pin 3), IO3 (pin 4), IO4 (pin 5) and NC (pin 6).
  It has no supply pin. The `TPD4E004`, sometimes named as an alternative, needs a supply and has
  another pinout.
- Power comes from the global symbols `jtsmm:+5VA`, `jtsmm:+3V3D`, `jtsmm:AGND` and
  `jtsmm:DGND` of the power sheet ([`h07` walkthrough](h07_power_schematic_build_guide.md)).
- The SPI series resistors (`R18` to `R20`, `R61`, 22 Ω) and the pull-ups on `/CS`, `/RESET`
  and `/PWDN` (`R21` to `R23`, 10 kΩ) are on the `mcu` sheet
  ([`h05` walkthrough](h05_mcu_schematic_build_guide.md)).

## Step 1 — Capture the ADS1299 core (power + reference + control)

The chip runs unipolar, AVDD = `+5VA`, AVSS = `AGND` = 0 V. There is no negative rail. The
analog supply must be 4.75 to 5.25 V (SBAS499 §7.3).

### 1a. Analog supply + decoupling (AVDD / AVSS)

```text
+5VA ──┬── 10µF C17 ── AGND
       ├── 100nF C14 ── AGND
       ├── 1µF ×6 (C18, C19, C74 to C77) ── AGND     one per AVDD pin
       └──► AVDD 19, 21, 22, 56, 59 and AVDD1 54

AGND ──► AVSS 20, 23, 32, 57, 58 and AVSS1 53
```

SBAS499 asks for 1 µF at each AVDD pin and a star connection of `AVDD1`/`AVSS1` to the
`AVDD`/`AVSS` pins (§11). On the schematic all of them sit on `+5VA` and `AGND`. The star and the
one capacitor per pad are a matter of the layout (Step 6).

The hierarchical label `ALDO1_SENSE` on this sheet is the sense line of the analog LDO
(`U_ALDO1`). It joins `+5VA` here, at the load. ERC reports the two names on one net as an
intentional warning ([`h10` review](h10_schematic_logical_review.md)).

### 1b. Digital supply + decoupling (DVDD / DGND)

```text
+3V3D ──┬── 10µF C20 ── DGND
        ├── 100nF C22 ── DGND
        ├── 1µF C21, 1µF C79 ── DGND     one per DVDD pin
        └──► DVDD 48, 50

DGND ──► DGND 33, 49, 51
```

### 1c. Internal 4.5 V reference (VREFP / VREFN)

```text
VREFN (25) ──► AGND
VREFP (24) ──┬── 10µF C16 ── AGND (= VREFN)
             ├── 100nF C13 ── AGND
             └── TP_VREFP1
```

The firmware enables the internal reference buffer (`CONFIG3.PD_REFBUF = 1`, despite its name
1 means on). There is no reference IC on the sheet.

### 1d. Internal regulator capacitors (VCAP1 to VCAP4)

```text
VCAP1 (28) ──┬── 100µF C9 (tantalum) ── AGND
             └── TP_VCAP1
VCAP2 (30) ──── 1µF C10 ── AGND
VCAP3 (55) ──── 1µF C11 ∥ 100nF C12 ── AGND
VCAP4 (26) ──── 1µF C15 ── AGND
```

The values are those of the SBAS499 pin table. `C9` is tantalum because class-2 ceramics on
`VCAP1` add noise through their piezoelectric effect (SBAS499 §11). Its 100 µF sets the time the
firmware waits before the first reset ([design note](h03_emg_frontend.md) §9).

### 1e. AGND/DGND star tie (`NT_GND_TIE1`)

The only connection between `AGND` and `DGND` on the board is this net tie
([`h07`](h07_power_grounding_safety.md) §2.2):

```text
AGND ── NT_GND_TIE1 pin 1
DGND ── NT_GND_TIE1 pin 2
```

On the PCB it sits between `U_ADS1` pad 32 (`AVSS`) and pad 31 (`RESV1`, on `DGND`), with short
traces and one via per net into the inner planes ([`h10`](h10_kicad_pcb_layout_guide.md) §3.1).
Do not add a second tie or a 0 Ω resistor elsewhere.

### 1f. Control + SPI → hierarchical labels

| ADS1299 pin | Hierarchical label | RP2350A ([`h05`](h05_microcontroller_firmware.md) §1.1) |
|-------------|--------------------|------------------------------------------------------|
| SCLK (40) | `ADS_SPI_CLK` | GPIO2 |
| DIN (34) | `ADS_SPI_MOSI` | GPIO3 |
| DOUT (43) | `ADS_SPI_MISO` | GPIO0 |
| /CS (39) | `ADS_SPI_CS` | GPIO5 |
| /DRDY (47) | `ADS_DRDY`, also `TP_ADS_DRDY1` | GPIO6 |
| /RESET (36) | `ADS_RESET` | GPIO7 |
| /PWDN (35) | `ADS_PWDN` | GPIO8 |
| START (38) | `ADS_START` | GPIO9 |

Straps and unused pins, as in the SBAS499 pin table:

```text
CLKSEL (52) ──[10k R10]── +3V3D       internal oscillator
GPIO1 (42) ──[10k R7]── DGND
GPIO2 (44) ──[10k R9]── DGND
GPIO3 (45) ──[10k R11]── DGND
GPIO4 (46) ──[10k R12]── DGND
RESV1 (31), DAISY_IN (41) ── DGND
CLK (37), NC (27, 29), RESERVED (64), SRB1 (17), SRB2 (18) ── no-connect flags
```

## Step 2 — Build ONE input channel, then array it

Each channel uses two elements of a resistor array, two lines of an ESD array, one choke and
one capacitor:

```text
J_EMG_P1 pin 1 ──[RN1 R1, 100Ω]──┬── FL1 1→2 ──┬──► IN1P (16)
                                 D5 IO1        │
                                              C3 4.7nF C0G
                                 D5 IO2        │
J_EMG_N1 pin 1 ──[RN1 R2, 100Ω]──┴── FL1 4→3 ──┴──► IN1N (15)

D5 GND (pin 3) ── AGND
```

The capacitor sits across the pair and not from each leg to ground. SBAS499 §10.2.2 recommends
this because CMRR then does not depend on the match of two capacitors. The local labels `IN1P`
to `IN6N` name the nets between the chokes and the ADS1299.

The six channels:

| Channel | `J_EMG_P1` pin k via | reaches | `J_EMG_N1` pin k via | reaches | ESD | Choke | `CFilt` |
|---------|----------------------|---------|----------------------|---------|-----|-------|---------|
| CH1 | `RN1` R1 | `IN1P` (16) | `RN1` R2 | `IN1N` (15) | `D5` IO1, IO2 | `FL1` | `C3` |
| CH2 | `RN1` R3 | **`IN2N` (13)** | `RN1` R4 | **`IN2P` (14)** | `D5` IO4, IO3 | `FL2` | `C4` |
| CH3 | `RN2` R1 | `IN3P` (12) | `RN2` R2 | `IN3N` (11) | `D6` IO1, IO2 | `FL3` | `C5` |
| CH4 | `RN2` R3 | **`IN4N` (9)** | `RN2` R4 | **`IN4P` (10)** | `D6` IO4, IO3 | `FL4` | `C6` |
| CH5 | `RN3` R1 | `IN5P` (8) | `RN3` R2 | `IN5N` (7) | `D7` IO1, IO2 | `FL5` | `C7` |
| CH6 | `RN3` R3 | **`IN6N` (5)** | `RN3` R4 | **`IN6P` (6)** | `D7` IO4, IO3 | `FL6` | `C8` |

> **Crossed channels.** For CH2, CH4 and CH6 the header pins named `IN2P`, `IN4P`, `IN6P` on
> `J_EMG_P1` reach the inverting inputs, and the `J_EMG_N1` pins the non-inverting ones. The
> crossing is in the wiring of the array pins 3 to 6. The raw signal of these channels therefore
> has the opposite sign. What that means for the recordings is in the
> [design note](h03_emg_frontend.md) §2. To build the channels straight, swap the nets on pins 3
> and 4 (or 5 and 6) of `RN1` to `RN3` ([`IMPROVEMENTS.md`](../../IMPROVEMENTS.md)).

**CH7 and CH8.** `IN7P` (4), `IN7N` (3) and `IN8P` (2) carry no-connect flags. They are not tied
to `+5VA` or `AGND`, the firmware powers unused channels down. `IN8N` (1) takes the DRL path of
Step 3.

## Step 2b — Patient connectors (Option 0)

The patient connectors on revision 0.0.1 are plain pin headers, Option 0 of the
[design study](h03_emg_frontend.md) §10.2:

| Item | As captured |
|------|-------------|
| Symbols | `Connector:Conn_01x06_Pin` × 2 (`J_EMG_P1`, `J_EMG_N1`), `Connector:Conn_01x01_Pin` (`J_EMG_DRL1`) |
| Footprints | `PinHeader_1x06_P2.54mm_Vertical` × 2, `PinHeader_1x01_P2.54mm_Vertical` |
| Pin names | `J_EMG_P1` pins 1 to 6 named `IN1P` to `IN6P`, `J_EMG_N1` pins named `IN1N` to `IN6N`, `J_EMG_DRL1` pin named `DRL` (the even channels are crossed, Step 2) |
| Shield | no shield pin. The cable shields go to pin 7 of `J_IMU_DP1` (`AGND`) on the `imu_connectors` sheet ([`h03` cables](h03_emg_cable_assembly.md)) |
| Catalog ID | `H-CON-01CY` |

The other connector options would change only these symbols and footprints, not the filter
nets.

## Step 3 — DRL / bias-drive network

```text
J_EMG_DRL1 ──[R5 100Ω]──┬── FL7 1→2 ──┬──[R6 220k]──┬──► IN8N (1)    net IN8N_BIASOUT
                        D8 IO1        C2 4.7nF      TP_BIASOUT1
                        (GND → AGND)  to AGND
FL7 pins 3, 4 and D8 IO2, IO3, IO4, NC: no-connect flags

At U_ADS1:
BIASREF (60) ── AGND
BIASOUT (63) ──┬──[R8 1M ∥ C78 1.5nF]──► BIASINV (61)
               └──► BIASIN (62)              net BIASOUT (local label)
```

| Ref | Value | Connection |
|-----|-------|------------|
| `J_EMG_DRL1` | 1-pin header | DRL electrode |
| `R5` | 100 Ω 1 % | header to `D8` IO1 and `FL7` pin 1 |
| `D8` | TPD4E1B06 | IO1 only, ESD of the DRL lead |
| `FL7` | DLW21SN900SQ2L | one winding (1 to 2) in series, pins 3 and 4 open |
| `C2` | 4.7 nF C0G | node between `FL7` and `R6` to `AGND` |
| `R6` | 220 kΩ | to `IN8N`, limits the current into the body to about 23 µA |
| `R8`, `C78` | 1 MΩ, 1.5 nF C0G | `BIASOUT` to `BIASINV`, feedback of the bias amplifier |
| `TP_BIASOUT1` | test pad | on `IN8N_BIASOUT`, not on the `BIASOUT` pin |

`BIAS_SENSP`, `BIAS_SENSN` and the routing of the bias drive to `IN8N` (`CH8SET` MUX = 111) are
registers. The firmware values (`CONFIG3 = 0xEC`, never `0xE4`) are in the
[design note](h03_emg_frontend.md) §5.1.

Checks before ERC:

1. The DRL path ends at `IN8N`, not at `BIASOUT`.
2. `BIASIN` (62) is wired directly to `BIASOUT` (63).
3. `BIASREF` (60) is on `AGND`, not open.
4. The `BIASOUT` net holds only `R8`, `C78` and `BIASIN`.

## Step 4 — Annotate and ERC

1. **Tools → Annotate Schematic** only for new parts. Keep the existing references.
2. **Inspect → Electrical Rules Checker.** Expect no errors. Points to look at:
   - the 18 no-connect flags (Steps 1f, 2 and 3),
   - `GPIO1` to `GPIO4` on 10 kΩ to `DGND`, not on no-connect flags,
   - the `+5VA` / `ALDO1_SENSE` warning (Step 1a), which is intended,
   - no `PWR_FLAG` on this sheet. The power sheet drives the global nets.

## Step 5 — Footprints + push to PCB

1. **Tools → Assign Footprints** as in the Step 0 table. Check the ADS1299, choke, array and ESD
   lands against [`h09`](h09_footprint_master_table.md).
2. **Tools → Update PCB from Schematic.**

## Step 6 — EMG PCB layout (analog-critical)

The board-level rules are in [`h10`](h10_kicad_pcb_layout_guide.md) and the SBAS499 layout
checklist in [`h07`](h07_power_grounding_safety.md) §2.4. For this sheet:

- Keep the input networks close to the ADS1299 inputs, about 5 mm or less, with the P and N
  legs short and symmetric, in the order array, ESD, choke, `CFilt`, pin from the header.
- One 1 µF at each physical AVDD and DVDD pad, on the same layer, with no via between capacitor
  and pin. `C9` and the `VREFP` capacitors at the package.
- Route the `AVDD1`/`AVSS1` star explicitly.
- All analog parts over `AGND`, SPI and `DRDY` over `DGND`. The only connection is
  `NT_GND_TIE1` (Step 1e).
- Keep digital lines and the boost converter of the power sheet away from the input networks.
  Only the LDO output `+5VA` enters the analog area.
- No test pads on the patient inputs.

## Step 7 — EMG lead-off indicator (on `mcu` sheet)

The lead-off LED is not on this sheet. `LED_EMG_LO1` (yellow, 0603) with `R28` (470 Ω) hangs on
GPIO29 of the RP2350A on the `mcu` sheet ([`h05` walkthrough](h05_mcu_schematic_build_guide.md)).
The firmware lights it when a comparator of CH1 to CH6 reports a lost electrode.

## Pre-capture verification checklist

| Check | Pass |
|-------|------|
| Analog supply | AVDD and AVDD1 on `+5VA`, AVSS and AVSS1 on `AGND`, 4.75 to 5.25 V measured |
| Digital supply | DVDD on `+3V3D`, DGND pins on `DGND`, `NT_GND_TIE1` the only tie |
| Reference | `VREFN` on `AGND`, `C16` and `C13` from `VREFP`, no reference IC |
| VCAPs | `C9` 100 µF tantalum, `C10`, `C15` 1 µF, `C11` with `C12` |
| Input network | per leg array element, ESD, choke. Per pair 4.7 nF C0G across the inputs |
| Channel order | CH2, CH4, CH6 crossed as in Step 2 (or straightened on purpose) |
| CH7, CH8 | `IN7P`, `IN7N`, `IN8P` open with flags, `IN8N` on the DRL path |
| DRL and bias | `R5`, `D8`, `FL7`, `C2`, `R6` to `IN8N`. `BIASREF` on `AGND`, `BIASIN` on `BIASOUT`, `R8` with `C78` to `BIASINV` |
| Straps | `CLKSEL` 10 kΩ to `+3V3D`, `GPIO1` to `GPIO4` 10 kΩ to `DGND`, `RESV1` and `DAISY_IN` on `DGND` |
| Labels | the eight `ADS_*` labels match [`h05`](h05_microcontroller_firmware.md) §1.1 |

## Common mistakes

| Mistake | Fix |
|---------|-----|
| `CFilt` from each leg to ground | one capacitor across `INxP` and `INxN` |
| X7R or X5R as `CFilt` | C0G only |
| X7R ceramic on `VCAP1` | tantalum or C0G |
| `BIASREF` open, or `CONFIG3 = 0xE4` in firmware | `BIASREF` on `AGND`, `CONFIG3 = 0xEC` |
| DRL lead to `BIASOUT` | DRL to `IN8N` through `R6` |
| Spare inputs tied to `+5VA` or `AGND` | leave them open, the firmware powers the channels down |
| Unused `GPIO1` to `GPIO4` on no-connect flags | 10 kΩ to `DGND` |
| A second `AGND`/`DGND` tie | only `NT_GND_TIE1` |
| Via between a bypass capacitor and its pin | capacitor on the pin, via behind it |

## Options not on revision 0.0.1

None of these has a symbol on the sheet or a footprint on the board:

| Option | Note |
|--------|------|
| External reference (REF5045, 4.5 V) | only with the internal buffer off (`PD_REFBUF = 0`). REF5025 (2.5 V) would waste almost half the range |
| Common-mode capacitors to `AGND` | at most a tenth of `CFilt`, C0G (for example a 470 pF array) |
| Circular patient connectors or DIN jacks with shield contacts | Options A, B, C and F of the [design note](h03_emg_frontend.md) §10.2 |
| `AGND` pins at the sEMG headers, a footprint for right-angle headers | [`IMPROVEMENTS.md`](../../IMPROVEMENTS.md) |
| Shield can over the front end | |

## See also

[`h03` design note](h03_emg_frontend.md), [`h03` cables](h03_emg_cable_assembly.md),
[`h07` power and grounding](h07_power_grounding_safety.md),
[`h05` MCU sheet](h05_mcu_schematic_build_guide.md), [`h09` footprints](h09_footprint_master_table.md),
[schematic conventions](_schematic_build_guide_conventions.md).

<!-- docs-reviewed: 2026-12-17 -->
