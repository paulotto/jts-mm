<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# Schematic walkthroughs — conventions (reference)

Which walkthrough belongs to which KiCad sheet of the HAT, how the walkthroughs are built, and the
global net names. Read it before you write or revise a walkthrough. The KiCad project is
`hardware/jtsmm_hat/` (KiCad 10, board revision 0.0.1).

## Document pairing

| Walkthrough | Design note | KiCad sheet or file |
|-------------|-------------|---------------------|
| [`h02_hat_plus_schematic_build_guide.md`](h02_hat_plus_schematic_build_guide.md) | [`h02_custom_hat_shield.md`](h02_custom_hat_shield.md) §8 | `sheets/hat_plus.kicad_sch` and the root sheet `jtsmm_hat.kicad_sch` |
| [`h02_hat_plus_eeprom_flashing.md`](h02_hat_plus_eeprom_flashing.md) | [`h02_custom_hat_shield.md`](h02_custom_hat_shield.md) bring-up | `eeprom/jtsmm_hat_eeprom_vert.txt`, `eeprom/jtsmm_hat_eeprom_hori.txt` |
| [`h07_power_schematic_build_guide.md`](h07_power_schematic_build_guide.md) | [`h07_power_grounding_safety.md`](h07_power_grounding_safety.md) | `sheets/power.kicad_sch` |
| [`h05_mcu_schematic_build_guide.md`](h05_mcu_schematic_build_guide.md) | [`h05_microcontroller_firmware.md`](h05_microcontroller_firmware.md), [`h08_rp2350_flashing.md`](h08_rp2350_flashing.md) | `sheets/mcu.kicad_sch` |
| [`h04_imu_schematic_build_guide.md`](h04_imu_schematic_build_guide.md) | [`h04_imu_subsystem.md`](h04_imu_subsystem.md) | `sheets/imu_connectors.kicad_sch` |
| [`h04_imu_cable_assembly.md`](h04_imu_cable_assembly.md) | cable and shield, off the board | none |
| [`h04_imu_kicad_implementation.md`](h04_imu_kicad_implementation.md) | KiCad checklist of the 7-pin IMU connectors | `sheets/imu_connectors.kicad_sch` |
| [`h03_emg_schematic_build_guide.md`](h03_emg_schematic_build_guide.md) | [`h03_emg_frontend.md`](h03_emg_frontend.md) | `sheets/emg.kicad_sch` |
| [`h06_trigger_io_schematic_build_guide.md`](h06_trigger_io_schematic_build_guide.md) | [`h02`](h02_custom_hat_shield.md) §7, [`h06_synchronization.md`](h06_synchronization.md) §3 | `sheets/trigger_io.kicad_sch` |
| [`h10_schematic_logical_review.md`](h10_schematic_logical_review.md) | all design notes h02 to h07 (review record) | all sheets |
| [`h10_kicad_pcb_layout_guide.md`](h10_kicad_pcb_layout_guide.md) | [`h02`](h02_custom_hat_shield.md) §3 to §5, [`h07`](h07_power_grounding_safety.md) §2 | `jtsmm_hat.kicad_pcb` |

Paths in the last column are relative to `hardware/jtsmm_hat/`.

## Page form

The revised [trigger I/O walkthrough](h06_trigger_io_schematic_build_guide.md) is the model. A
walkthrough has, in this order:

1. title `hNN — <sheet> (schematic walkthrough)`, the target `.kicad_sch` and one to three
   sentences on what the sheet does.
2. "At a glance" and, where it helps, the circuit as an ASCII diagram (legend below).
3. Step 0, parts and footprints with the board references
   ([`04_component_catalog.md`](../04_component_catalog.md)).
4. Steps 1 to N in capture order, as built on revision 0.0.1.
5. the hierarchical labels (child sheet pin to root sheet).
6. ERC and `PWR_FLAG` notes (the power sheet drives the global nets).
7. options that are not on revision 0.0.1, in one short section.
8. a short pointer to the layout ([`h10` layout](h10_kicad_pcb_layout_guide.md)) and "See also".

Other pages cite the step numbers, so keep them when you shorten a walkthrough. Parts are named
by their board reference (`U_CSI_1`, `R57`). Design-time names appear only in the mapping table
of the trigger I/O walkthrough.

## Footprint audit (project-wide)

After Step 0, check the footprints and fields against:

| Document or tool | Role |
|------------------|------|
| [`h09_footprint_master_table.md`](h09_footprint_master_table.md) | footprint index across all sheets |
| [`h09_component_field_conventions.md`](h09_component_field_conventions.md) | BOM fields Spec, Voltage, Power, CatalogID, Dielectric |

## Net naming (project-wide)

| Net | Meaning |
|-----|---------|
| `+5V_IN` | 5 V from the Pi header (via `hat_plus`), input of the power sheet. Feeds `U_DLDO1` and the boost converter |
| `+6.5V` | output of the boost converter `U_BOOST1` (TPS61252), input of the analog regulator `U_ALDO1` |
| `+5VA` | clean 5.0 V from `U_ALDO1` (ADP7142) for the ADS1299 AVDD |
| `ALDO1_SENSE` | remote sense line of `U_ALDO1`, a hierarchical label from the power sheet to the `emg` sheet, where it joins `+5VA` at the ADS1299 (ERC reports two names for one net, intended) |
| `+3V3D` | 3.3 V digital from `U_DLDO1` (TPS73633). Feeds the RP2350A supplies and its core regulator input, the flash, the ADS1299 DVDD, the trigger buffers and pin 1 of the IMU connectors |
| `HAT_3V3` | the Pi's own 3.3 V on the `hat_plus` sheet (header pins 1 and 17). Supplies the HAT ID EEPROM and its pull-ups only |
| `AGND` | analog ground. Also pin 7 of the IMU connectors (cable drain, tied at the HAT only) |
| `DGND` | digital ground. Joined to `AGND` at one point (`NT_GND_TIE1`) |

The RP2350A core supply (1.1 V, `DVDD`) is a local net between `L2` and the core pins, not a
global label. Do not use `+3V3A`. The analog rail is `+5VA`.

## Diagram legend (reuse in every walkthrough)

```text
A ──┬── 100nF ── B      capacitor from A to B
    └──► PIN            A also connects to PIN
[100Ω]                  series component
```

## See also

[docs index](../README.md),
[trigger I/O walkthrough](h06_trigger_io_schematic_build_guide.md),
[`h10` schematic review](h10_schematic_logical_review.md),
[`hardware/jtsmm_hat/`](../../hardware/jtsmm_hat/README.md).

<!-- docs-reviewed: 2026-12-17 -->
