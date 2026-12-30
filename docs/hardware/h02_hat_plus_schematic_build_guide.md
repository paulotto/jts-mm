<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# h02 — HAT+ sheet and root sheet (schematic walkthrough)

How the Pi socket, the HAT ID EEPROM and the root sheet of the KiCad project are built on board
revision 0.0.1 (`hardware/jtsmm_hat/sheets/hat_plus.kicad_sch` and
`hardware/jtsmm_hat/jtsmm_hat.kicad_sch`). Read it to check or change how the sheets connect.
The board as a whole is described in [`h02`](h02_custom_hat_shield.md), the programming of the
EEPROM in the [EEPROM page](h02_hat_plus_eeprom_flashing.md).

## At a glance

- **Pi socket:** `J1`, Samtec HLE-120-02-L-DV-BE-A, 2×20 bottom-entry. Pins 2/4 feed `+5V_IN`,
  the ground pins `DGND`, pins 1/17 (3.3 V) only the EEPROM, pins 27/28 the EEPROM bus. All other
  Pi GPIOs are not connected.
- **HAT ID EEPROM:** `U1` (AT24CS64-SSHM-B, SOIC-8) at I2C address 0x50, supplied from the Pi's
  3.3 V (`HAT_3V3`), not from the HAT's own `+3V3D`.
- **Root sheet:** six sheet symbols and wires, no parts. The power rails are global power
  symbols and need no root wires.

## Part A — `hat_plus.kicad_sch`

The sheet comes from the Raspberry Pi HAT+ KiCad template.

### Step 0 — Parts

| Ref | Part / value | Role |
|-----|--------------|------|
| `J1` | Samtec HLE-120-02-L-DV-BE-A (LCSC C6207203), footprint `Samtec_HLE-120-02-xxx-DV-BE-A_2x20_P2.54mm_Horizontal_Reverse` | Pi socket, soldered by hand ([`h02`](h02_custom_hat_shield.md) §11.5.1) |
| `U1` | AT24CS64-SSHM-B, SOIC-8 | HAT ID EEPROM, 64 kbit |
| `U2` | AT24CS64-MAHM-T, DFN-8 | same EEPROM in another package, footprint only (DNP) |
| `R2`, `R3` | 3.9 kΩ (RC0603FR-073K9L) | pull-ups of `ID_SCL` and `ID_SDA` to `HAT_3V3` |
| `R4` | 3.9 kΩ | pull-up of the EEPROM's WP pin to `HAT_3V3` |
| `R1` | 3.9 kΩ | pull-down of the EEPROM's A0 pin to `DGND` |
| `A1` | solder jumper, open | bridges A0 to `HAT_3V3` |
| `C1` | 100 nF | decoupling of `HAT_3V3` at the EEPROM |
| `WP1`, `GND1` | test pads, bottom side | WP pin and `DGND`, shorted while the EEPROM is written |
| `H1` to `H4` | M3 mounting holes, 3.2 mm | HAT+ positions |


### Step 1 — Pi 40-pin socket

| `J1` pins | Net | Goes to |
|-----------|-----|---------|
| 2, 4 | `+5V_IN` (sheet pin `HAT_5V0`) | `power` sheet, the only supply of the HAT |
| 6, 9, 14, 20, 25, 30, 34, 39 | `DGND` (sheet pin `HAT_GND`) | `power` sheet (`GND_IN`) |
| 1, 17 | `HAT_3V3` | `U1`, `C1` and `R2` to `R4` only |
| 27, 28 | `GPIO0_ID_SDA0`, `GPIO1_ID_SCL0` | `U1` |
| all others | `GPIOxx` sheet pins | not connected on the root sheet |

The digital part of the HAT gets 3.3 V from its own LDO (`+3V3D`), not from the Pi
([`h07`](h07_power_grounding_safety.md)). The NPN trigger cables of the InnoMaker cameras take
3.3 V from Pi header pins 1 and 17 ([`h06` cables](h06_trigger_cable_assembly.md)).

### Step 2 — HAT ID EEPROM

```text
J1 pin 27 ID_SDA ──┬── U1 pin 5 SDA        HAT_3V3 ──┬── U1 pin 8 VCC, C1 to DGND
                   └── R3 3.9k ── HAT_3V3            ├── R4 3.9k ── U1 pin 7 WP ── WP1
J1 pin 28 ID_SCL ──┬── U1 pin 6 SCL                  └── A1 (open) ──┐
                   └── R2 3.9k ── HAT_3V3                            │
U1 pin 1 A0 ─────────────────────────────────────────────────────────┴── R1 3.9k ── DGND
U1 pins 2 A1, 3 A2, 4 GND ── DGND                              GND1 ── DGND
```

- **Address:** A2 and A1 are on `DGND`, A0 is pulled to `DGND` by `R1`. That gives 0x50. Closing
  the jumper `A1` sets A0 high and the address to 0x51.
- **Write protection:** `R4` holds WP high, so the EEPROM ignores writes. Shorting `WP1` to
  `GND1` enables writing.
- `U2` sits on the same nets as `U1` and is not fitted.

Programming `U1` after assembly, with the settings in
[`hardware/jtsmm_hat/eeprom/`](../../hardware/jtsmm_hat/eeprom/), is described on the
[EEPROM page](h02_hat_plus_eeprom_flashing.md).

### Step 3 — Sheet pins of `hat_plus`

The sheet symbol on the root has `HAT_5V0`, `HAT_GND`, `HAT_3V3`, `GPIO0_ID_SDA0`,
`GPIO1_ID_SCL0` and one pin for every other Pi GPIO of the template. Only `HAT_5V0` and `HAT_GND`
are wired on the root. The others end at the sheet symbol.

## Part B — Root sheet `jtsmm_hat.kicad_sch`

The root sheet holds the six sheet symbols (`hat_plus`, `power`, `emg`, `mcu`, `trigger_io`,
`imu_connectors`) and the wires between their sheet pins. It has no parts. Rails (`+5VA`,
`+3V3D`, `AGND`, `DGND`) are global power symbols on the sheets and connect without root wires.

### Root nets

| Net | From | To | Note |
|-----|------|----|------|
| `HAT_5V0` → `+5V_IN` | `hat_plus` | `power` | 5 V from the Pi |
| `HAT_GND` → `GND_IN` | `hat_plus` | `power` | joins `DGND` on the `power` sheet |
| `ALDO1_SENSE` | `power` | `emg` | sense input of `U_ALDO1`, joins `+5VA` on the `emg` sheet (remote sense) |
| `ADS_SPI_CLK`, `ADS_SPI_MOSI`, `ADS_SPI_CS`, `ADS_RESET`, `ADS_PWDN`, `ADS_START` | `mcu` | `emg` | SPI and control of the ADS1299 |
| `ADS_SPI_MISO`, `ADS_DRDY` | `emg` | `mcu` | |
| `TRIG_PIO` | `mcu` (GPIO13) | `trigger_io` | camera trigger |
| `IMU_MTA_SDA`, `IMU_MTA_SCL` | `mcu` (I2C0) | `imu_connectors` | jaw IMU, direct |
| `IMU_CRA_SDA`, `IMU_CRA_SCL` | `mcu` (I2C1) | `imu_connectors` | to `U_MUX1`, which serves `J_IMU_CRA1` and `J_IMU_DP1` |
| `IMU_MTA_INT`, `IMU_CRA_INT`, `IMU_DP_INT` | `imu_connectors` | `mcu` | `IMU_DP_INT` on GPIO12 |
| `IMU_NRST` | `mcu` (GPIO22) | `imu_connectors` | shared IMU reset, `R50` 10 kΩ pull-up |
| `I2C_MUX_RST` | `mcu` (GPIO23) | `imu_connectors` | reset of `U_MUX1`, `R47` 10 kΩ pull-up |
| `LED_IMU_MTA_ACT`, `LED_IMU_CRA_ACT`, `LED_IMU_DP_ACT` | `mcu` (GPIO26 to GPIO28) | `imu_connectors` | `LED_MTA1`, `LED_CRA1`, `LED_DP1` |

`SYNC_LED_PIO` (GPIO14) is a sheet pin of `mcu` only and is not wired
([trigger walkthrough](h06_trigger_io_schematic_build_guide.md) Step 1). The DP connector adds no
MCU pins. It shares the CRA bus through `U_MUX1` ([`h04` walkthrough](h04_imu_schematic_build_guide.md)).
The other panel LEDs and buttons are local to the `mcu`, `trigger_io` and `power` sheets.

```text
   Pi ── J1 ──► hat_plus ── HAT_5V0, HAT_GND ──► power ── ALDO1_SENSE ──► emg
                                                  (+5VA, +3V3D, AGND, DGND as global symbols)

   mcu ◄── ADS_SPI_*, ADS_* ──► emg
   mcu ─── TRIG_PIO ──────────► trigger_io
   mcu ◄── IMU_*, I2C_MUX_RST, LED_IMU_* ──► imu_connectors
```

### Checks

| Check | Pass |
|-------|------|
| Socket | `J1` clears the M.2 HAT+ below, with square pins ([`h02`](h02_custom_hat_shield.md) §11.5) |
| 5 V path | `HAT_5V0` → `+5V_IN` → regulators |
| Root sheet | sheet symbols and wires only |
| ERC | no dangling sheet pins except the unused Pi GPIOs of `hat_plus` and `SYNC_LED_PIO` |

Order in which the sheets are best drawn: `hat_plus`, `power`
([`h07` walkthrough](h07_power_schematic_build_guide.md)), `mcu` and `imu_connectors`
([`h05`](h05_mcu_schematic_build_guide.md), [`h04`](h04_imu_schematic_build_guide.md)), `emg`
([`h03`](h03_emg_schematic_build_guide.md)), `trigger_io`
([`h06`](h06_trigger_io_schematic_build_guide.md)), then the root wires and ERC of the whole
project.

## See also

[`h02` HAT design](h02_custom_hat_shield.md), [EEPROM page](h02_hat_plus_eeprom_flashing.md),
[`h00` connector map](h00_build_guide.md#2-hat),
[schematic conventions](_schematic_build_guide_conventions.md),
[`h10` schematic review](h10_schematic_logical_review.md).

<!-- docs-reviewed: 2026-12-17 -->
