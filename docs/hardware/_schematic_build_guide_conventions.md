<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# Schematic walkthroughs — conventions (reference)

Each KiCad sheet of the HAT has a walkthrough page. This page lists which walkthrough belongs to
which sheet, the common form of a walkthrough and the global net names. Read it before you write or
revise one. The KiCad project is `hardware/jtsmm_hat/` (KiCad 10, board revision 0.0.1).

## Document pairing

Paths in the last column are relative to `hardware/jtsmm_hat/`.

| Walkthrough or guide | Design note | KiCad sheet or file |
|-------------|-------------|---------------------|
| [`h02` HAT+](h02_hat_plus_schematic_build_guide.md) | [`h02`](h02_custom_hat_shield.md) | `sheets/hat_plus.kicad_sch`, root sheet `jtsmm_hat.kicad_sch` |
| [`h02` EEPROM](h02_hat_plus_eeprom_flashing.md) | [`h02`](h02_custom_hat_shield.md) | `eeprom/jtsmm_hat_eeprom_vert.txt`, `eeprom/jtsmm_hat_eeprom_hori.txt` |
| [`h03` sEMG](h03_emg_schematic_build_guide.md) | [`h03`](h03_emg_frontend.md) | `sheets/emg.kicad_sch` |
| [`h04` IMU](h04_imu_schematic_build_guide.md), [connector notes](h04_imu_kicad_implementation.md) | [`h04`](h04_imu_subsystem.md) | `sheets/imu_connectors.kicad_sch` |
| [`h05` MCU](h05_mcu_schematic_build_guide.md) | [`h05`](h05_microcontroller_firmware.md), [`h08`](h08_rp2350_flashing.md) | `sheets/mcu.kicad_sch` |
| [`h06` trigger I/O](h06_trigger_io_schematic_build_guide.md) | [`h02`](h02_custom_hat_shield.md), [`h06`](h06_synchronization.md) | `sheets/trigger_io.kicad_sch` |
| [`h07` power](h07_power_schematic_build_guide.md) | [`h07`](h07_power_grounding_safety.md) | `sheets/power.kicad_sch` |
| [`h10` review record](h10_schematic_logical_review.md) | h02 to h07 | all sheets |
| [`h10` layout](h10_kicad_pcb_layout_guide.md) | [`h02`](h02_custom_hat_shield.md), [`h07`](h07_power_grounding_safety.md) §2 | `jtsmm_hat.kicad_pcb` |

## Page form

The [trigger I/O walkthrough](h06_trigger_io_schematic_build_guide.md) is the model. A walkthrough
has this order:

1. Title `hNN — <sheet> (schematic walkthrough)`, the target `.kicad_sch` and what the sheet does.
2. "At a glance" and, where it helps, the circuit as a diagram.
3. Step 0 with the parts and footprints by board reference.
4. Steps 1 to N in capture order, as built on revision 0.0.1.
5. The hierarchical labels from the child sheet to the root sheet.
6. ERC (electrical rules check) and `PWR_FLAG` notes. The power sheet drives the global nets.
7. Options that are not on revision 0.0.1, in one short section.
8. A pointer to the layout and "See also".

Keep the step numbers when you shorten a walkthrough, because other pages cite them. Name parts by
their board reference (`U_CSI_1`, `R57`).

## Net naming (project-wide)

| Net | Meaning |
|-----|---------|
| `+5V_IN` | 5 V from the Pi header, input of `U_DLDO1` and the boost converter |
| `+6.5V` | output of the boost converter `U_BOOST1`, input of `U_ALDO1` |
| `+5VA` | clean 5.0 V from `U_ALDO1` for the ADS1299 AVDD |
| `ALDO1_SENSE` | sense line of `U_ALDO1`, joins `+5VA` at the ADS1299. ERC reports two names for one net, which is intended |
| `+3V3D` | 3.3 V digital from `U_DLDO1` for all logic, the ADS1299 DVDD and pin 1 of the IMU connectors |
| `HAT_3V3` | 3.3 V of the Pi (header pins 1 and 17), for the ID EEPROM and its pull-ups only |
| `AGND` | analog ground, also pin 7 (shield) of the IMU connectors |
| `DGND` | digital ground, joined to `AGND` at one point (`NT_GND_TIE1`) |

The 1.1 V core supply of the RP2350A (`DVDD`) is a local net, not a global label. Do not use
`+3V3A`.

## Diagram legend (reuse in every walkthrough)

```text
A ──┬── 100nF ── B      capacitor from A to B
    └──► PIN            A also connects to PIN
[100Ω]                  series component
```

## Footprint audit (project-wide)

After Step 0, check the footprints against the [footprint table](h09_footprint_master_table.md) and
the fields against the [field conventions](h09_component_field_conventions.md).

## See also

- [Docs index](../README.md)
- [`hardware/jtsmm_hat/`](../../hardware/jtsmm_hat/README.md)
- [Component catalog](../04_component_catalog.md)

<!-- docs-reviewed: 2026-12-30 -->
