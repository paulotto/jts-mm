<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# h04 — IMU connectors (KiCad notes)

How the three 7-pin IMU connectors are captured on
[`imu_connectors.kicad_sch`](../../hardware/jtsmm_hat/sheets/imu_connectors.kicad_sch) of board
revision 0.0.1. The full sheet is walked through in
[`h04_imu_schematic_build_guide.md`](h04_imu_schematic_build_guide.md), the footprints of the
board are listed in [`h09_footprint_master_table.md`](h09_footprint_master_table.md).

## Connectors as built

| Item | On the board |
|------|--------------|
| References | `J_IMU_MTA1` (jaw IMU), `J_IMU_CRA1` (head IMU), `J_IMU_DP1` (pointer, no IMU in the recordings) |
| Receptacle | JST `SM07B-SRSS-TB`, 7 pins, 1.0 mm pitch, horizontal SMD |
| Symbol | `Connector:Conn_01x07_Pin` |
| Footprint | `Connector_JST:JST_SH_SM07B-SRSS-TB_1x07-1MP_P1.00mm_Horizontal` |
| Pins 1 to 6 | `+3V3D`, `DGND`, SDA, SCL, INT, `IMU_NRST` ([Step 1](h04_imu_schematic_build_guide.md#step-1--7-pin-jst-pinout-all-jacks)) |
| Pin 7 | cable shield. Sheet label `IMU_SHLD`, connected to the global `AGND`, not to `DGND` |
| I²C pull-ups | on this sheet only, upstream of the mux (`R42`, `R46` on I2C0, `R48`, `R49` on I2C1). None on `mcu` |

A 6-pin `SM06B` would have no contact for the shield. All other footprints on the sheet are
0603 resistors and LEDs, 0402 for the 100 nF capacitors, and TSSOP-16 for the mux `U_MUX1`.

## Cable side

The mating plug is on the cable: a JST `SHR-07V-S-B` housing with `SSH-003T-P0.2-H` contacts.
At the breakout the wires are soldered to the pads, without a connector. The braid ends on
pin 7 at the HAT and is cut back at the breakout. Build and test:
[`h04_imu_cable_assembly.md`](h04_imu_cable_assembly.md).

## See also

[`h04` design note](h04_imu_subsystem.md),
[`h04` sheet walkthrough](h04_imu_schematic_build_guide.md),
[`h04` cables](h04_imu_cable_assembly.md),
[`h07` power and grounding](h07_power_grounding_safety.md).

<!-- docs-reviewed: 2026-12-17 -->
