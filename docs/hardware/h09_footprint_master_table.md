<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# h09 — Footprints of the HAT (table)

Which footprint each part of the HAT uses on board revision 0.0.1 (`hardware/jtsmm_hat/`), which
footprints come from the project library, and where a stock default would be wrong. Read it to
check a footprint, to replace a part or to prepare the next board revision. Values and LCSC
numbers are in [`production/bom.csv`](../../hardware/jtsmm_hat/production/bom.csv), catalog
IDs and prices in [`04_component_catalog.md`](../04_component_catalog.md).

## At a glance

| Item | Revision 0.0.1 |
|------|----------------|
| Parts on the six sheets (power symbols not counted) | 217 |
| Placed on the PCB | 216. `U2`, the alternative package of the ID EEPROM, has a footprint but is not placed |
| Footprint differs between schematic and PCB | none (compared 2026-12-17) |
| Libraries | stock KiCad, except four footprints in `libs/jtsmm.pretty` and `J1` in `libs/Connector_Samtec_Reverse.pretty` |
| 100 nF capacitors | 28 in 0402 and `C1` in 0603 ([100 nF capacitors](#100-nf-capacitors-0402)) |
| sEMG connector | pin headers H-CON-01CY, 13 pins in `J_EMG_N1`, `J_EMG_P1`, `J_EMG_DRL1` |

## Footprints from the project library

A stock default does not fit these parts. The schematic carries the footprint, so an update of
the PCB from the schematic keeps it.

| Refs | Sheet | Part | Footprint | Note |
|------|-------|------|-----------|------|
| `FL1`–`FL7` | emg | Murata DLW21SN900SQ2L common-mode choke | `jtsmm:FIL_Murata_DLW21SN900SQ2L` | land from the Murata data (SnapEDA) |
| `D5`–`D8` | emg | TI TPD4E1B06DRLR ESD array | `jtsmm:TPD4E1B06DRLR_SOT50P160X60-6N` | SOT-563 land (SnapEDA) |
| `RN1`–`RN3` | emg | Bourns CAY16-1000F4LF, 4 × 100 Ω array (1206) | `jtsmm:Bourns_RESCAF80P320X160X60-8N` | land of the CAY16 datasheet |
| `L2` | mcu | Abracon AOTA-B201610S3R3-101-T, 3.3 µH, core supply of the RP2350A | `jtsmm:AOTAB201610S3R3101T` | 2016 size, polarity dot |
| `L1` | power | Abracon AOTA-B201610S1R0MT, 1 µH, boost converter (LCSC C25914177) | `jtsmm:AOTAB201610S3R3101T` | same land as `L2`. The footprint name is that of the 3.3 µH part |
| `J1` | hat_plus | Samtec HLE-120-02-L-DV-BE-A, 2 × 20 socket | `Connector_Samtec_Reverse:Samtec_HLE-120-02-xxx-DV-BE-A_2x20_P2.54mm_Horizontal_Reverse` | soldered by hand, no LCSC number in `bom.csv` |

The stock default would also be wrong for `C9`, the 100 µF on VCAP1 of the ADS1299. A 0603
land cannot hold it. It is a tantalum capacitor on the stock footprint
`Capacitor_Tantalum_SMD:CP_EIA-3528-21_Kemet-B`.

## 100 nF capacitors (0402)

All 100 nF capacitors but one are the same part, Murata GRM155R71C104KA88D (LCSC C71629) on
`Capacitor_SMD:C_0402_1005Metric`, 28 in all.

| Refs | Sheet | Place |
|------|-------|-------|
| `C47`, `C48`, `C50`, `C51`, `C67`–`C71` | mcu | `+3V3D` pads of the RP2350A, all on B.Cu |
| `C64`, `C65` | mcu | DVDD (1.1 V core, net `VREG_FB`) of the RP2350A, on B.Cu |
| `C43`, `C49`, `C52` | mcu | flash VCC, USB VBUS at `U_USB_ESD1`, `+5V_IN` at `LED_USER1` |
| `C12`, `C13`, `C14`, `C22` | emg | ADS1299 supplies |
| `C25`, `C27`, `C33`, `C38` | power | regulators |
| `C53`, `C55`, `C57`, `C59` | imu_connectors | IMU connectors and `U_MUX1` |
| `C60`, `C62` | trigger_io | pin 8 of `U_CSI_1` and `U_TP_1` |

`bom.csv` lists these in two lines with the same LCSC number, because six of them carry the
value `0.1uF` (`C12`–`C14`, `C22`, `C25`, `C27`). `C1`, the bypass of the ID EEPROM on
`hat_plus`, is the only 100 nF in 0603 (GRM188R71C104KA01D, LCSC C77055).

The 0402 size is needed at the RP2350A pads, where the Raspberry Pi hardware design guide asks
for the capacitors next to the pins. For the other 100 nF it saves board area and keeps one BOM
line. Electrically it makes no difference. Capacitors of 1 µF and more stay in 0603 or 0805,
except the two 4.7 µF `C45` and `C66` at the core regulator. The C0G filter capacitors, the
crystal load capacitors and `C9` are not 0402 either.

## Per-sheet footprint quick reference

All footprints below are in the stock KiCad libraries unless they link to the project
library. The tables leave out resistors (`Resistor_SMD:R_0603_1608Metric`), LEDs
(`LED_SMD:LED_0603_1608Metric`), test pads (`TestPoint:TestPoint_Pad_D1.0mm`) and capacitors
whose size is given in [100 nF capacitors](#100-nf-capacitors-0402) or in the table of the
RP2350A capacitors.

### `hat_plus`

| Part | Footprint |
|------|-----------|
| `J1` Pi header socket | see [project library](#footprints-from-the-project-library) |
| `U1` ID EEPROM AT24CS64-SSHM | `Package_SO:SOIC-8_3.9x4.9mm_P1.27mm` |
| `U2` AT24CS64-MAHM (alternative, not placed) | `Package_DFN_QFN:DFN-8-1EP_3x2mm_P0.5mm_EP1.3x1.5mm` |
| `A1` address jumper | `Jumper:SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm` |
| `H1`–`H4` | `MountingHole:MountingHole_3.2mm_M3_DIN965` |

### `power`

| Part | Footprint |
|------|-----------|
| `U_BOOST1` TPS61252 | `Package_SON:WSON-8-1EP_2x2mm_P0.5mm_EP0.9x1.6mm`. KiCad 10.0.8 names this stock footprint `Texas_DSG0008A_WSON-8-1EP_2x2mm_P0.5mm_EP0.9x1.6mm`, so the ERC warns that the old name is not in the library |
| `U_ALDO1` ADP7142AUJZ-5.0 | `Package_TO_SOT_SMD:TSOT-23-5` |
| `U_DLDO1` TPS73633 | `Package_TO_SOT_SMD:SOT-23-5` |
| `L1` 1 µH | see [project library](#footprints-from-the-project-library) |
| `C24`, `C26`, `C29`, `C34`, `C37` 10 µF, `C30`, `C31` 22 µF | `Capacitor_SMD:C_0805_2012Metric` |
| `C35`, `C36` 2.2 µF (ADP7142 input and output, GRM188R61A225KE34D) | `Capacitor_SMD:C_0603_1608Metric` |
| `C32` 100 pF C0G (feed-forward of the boost divider), `C28` 10 nF | `Capacitor_SMD:C_0603_1608Metric` |

### `emg`

| Part | Footprint |
|------|-----------|
| `U_ADS1` ADS1299IPAG | `Package_QFP:TQFP-64_10x10mm_P0.5mm` |
| `D5`–`D8`, `FL1`–`FL7`, `RN1`–`RN3` | see [project library](#footprints-from-the-project-library) |
| `C2`–`C8` 4.7 nF C0G, `C78` 1.5 nF C0G | `Capacitor_SMD:C_0603_1608Metric` |
| `C9` 100 µF tantalum | `Capacitor_Tantalum_SMD:CP_EIA-3528-21_Kemet-B` |
| `NT_GND_TIE1` AGND to DGND star tie | `NetTie:NetTie-2_SMD_Pad0.5mm`, copper only, not in the BOM |
| `J_EMG_N1`, `J_EMG_P1` | `Connector_PinHeader_2.54mm:PinHeader_1x06_P2.54mm_Vertical` |
| `J_EMG_DRL1` | `Connector_PinHeader_2.54mm:PinHeader_1x01_P2.54mm_Vertical` |

### `mcu`

| Part | Footprint |
|------|-----------|
| `U_MCU1` RP2350A | `Package_DFN_QFN:QFN-60-1EP_7x7mm_P0.4mm_EP3.4x3.4mm` |
| `U_FLASH1` W25Q128JVP | `Package_SON:WSON-8-1EP_6x5mm_P1.27mm_EP3.4x4.3mm` |
| `L2` 3.3 µH | see [project library](#footprints-from-the-project-library) |
| `Y1` 12 MHz, Abracon ABM8-272-T3 | `Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm` |
| `C41`, `C42` 15 pF C0G load capacitors | `Capacitor_SMD:C_0603_1608Metric` |
| `J_USB1` USB-C, GCT USB4105-GF-A | `Connector_USB:USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal` |
| `U_USB_ESD1` USBLC6-2SC6 | `Package_TO_SOT_SMD:SOT-23-6` |
| `J_SWD1` | `Connector_JST:JST_SH_SM03B-SRSS-TB_1x03-1MP_P1.00mm_Horizontal` |
| `LED_USER1` WS2812B-2020 | `LED_SMD:LED_WS2812B-2020_PLCC4_2.0x2.0mm` |
| `Q1` AO3400A | `Package_TO_SOT_SMD:SOT-23` |
| `SW_RESET1`, `SW_BOOTSEL1`, `SW_USER1`, `SW_USER2` | `Button_Switch_SMD:SW_SPST_CK_RS282G05A3` |
| `C39` 10 µF bulk | `Capacitor_SMD:C_0805_2012Metric` |

The capacitors at the RP2350A are all on B.Cu around `U_MCU1`
([`h05`](h05_mcu_schematic_build_guide.md) §1.1.2).

| Refs | Role | Footprint | Part |
|------|------|-----------|------|
| `C45` | 4.7 µF input of the core regulator (`VREG_VIN`, `+3V3D`) | 0402 | GRM155R61E475ME15D (LCSC C2858031) |
| `C66` | 4.7 µF output of the core regulator at `L2` (DVDD) | 0402 | GRM155R61E475ME15D (LCSC C2858031) |
| `C46`, `C40` | 4.7 µF on DVDD and on `VREG_AVDD` (behind `R39`, 33 Ω) | 0603 | GRM188R61A475KE15D (LCSC C71633) |
| `C47`, `C48`, `C50`, `C51`, `C64`, `C65`, `C67`–`C71` | 100 nF at the pads, nine on `+3V3D`, two (`C64`, `C65`) on DVDD | 0402 | GRM155R71C104KA88D (LCSC C71629) |

### `imu_connectors`

| Part | Footprint |
|------|-----------|
| `J_IMU_MTA1`, `J_IMU_CRA1`, `J_IMU_DP1` | `Connector_JST:JST_SH_SM07B-SRSS-TB_1x07-1MP_P1.00mm_Horizontal` |
| `U_MUX1` I2C switch, NXP PCA9546APW,118 (symbol value `TCA9546APW`) | `Package_SO:TSSOP-16_4.4x5mm_P0.65mm` |

### `trigger_io`

| Part | Footprint |
|------|-----------|
| `U_CSI_1`, `U_TP_1` SN74LVC2G241DCUR (LCSC C10430) | `Package_SO:VSSOP-8_2.3x2mm_P0.5mm` |
| `C61`, `C63` 1 µF (GRM188R71E105KA12D, LCSC C15849) | `Capacitor_SMD:C_0603_1608Metric` |
| `J_TRIG_CSI1`, `J_TRIG_CSI2` | `Connector_JST:JST_SH_SM02B-SRSS-TB_1x02-1MP_P1.00mm_Horizontal` |

## Not on the board

These parts have no footprint on revision 0.0.1 and none in the project library.

- Upgrade crystal ABM8-12.000MHZ-12-B1U-T (H-PAS-01-UPG). It would use the footprint of `Y1` with 18 pF
  load capacitors.
- Common-mode capacitor arrays (TDK CKCA43, 4 × 470 pF) on the sEMG inputs.
- Larger tantalum capacitor (case D) for VCAP1, in case 100 µF is not available in case B.
- DIN 42802 touch-proof jacks for the sEMG leads (H-CON-01F).
- Sync LED driver and its connector (H-IC-11, H-CON-04).
- EMI shield can over the ADS1299 (H-MECH-01, [`h10` layout](h10_kicad_pcb_layout_guide.md#54-optional-emi-shield-can-h-mech-01)).

## See also

[`h09` field conventions](h09_component_field_conventions.md),
[`04_component_catalog.md`](../04_component_catalog.md),
[`h10` layout](h10_kicad_pcb_layout_guide.md), the per-sheet schematic walkthroughs (Step 0 of
each), [`hardware/jtsmm_hat/README.md`](../../hardware/jtsmm_hat/README.md).

<!-- docs-reviewed: 2026-12-17 -->
