<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# h02 — HAT+ sheet and root sheet (schematic walkthrough)

This page explains two sheets of the KiCad project on board revision 0.0.1. The first connects the
board to the Raspberry Pi and holds the ID memory. The second, the root sheet, joins all other sheets.
Read it to check or change these connections. The whole board is described in
[`h02`](h02_custom_hat_shield.md).

## At a glance

| Block | Main point |
|---|---|
| Pi socket `J1` | supplies the board with 5 V and connects the ID memory. The other Pi GPIOs are not used |
| ID memory `U1` | tells Raspberry Pi OS which board is on the header, I2C address 0x50 |
| Root sheet | six sheet symbols and their wires, no parts |

## Part A — `hat_plus.kicad_sch`

The sheet `sheets/hat_plus.kicad_sch` comes from the Raspberry Pi HAT+ template for KiCad.

### Step 0 — Parts

| Ref | Part or value | Role |
|---|---|---|
| `J1` | Samtec HLE-120-02-L-DV-BE-A (LCSC C6207203), 2×20 | Pi socket, soldered by hand |
| `U1` | AT24CS64-SSHM-B, SOIC-8 | ID memory, 64 kbit |
| `U2` | AT24CS64-MAHM-T, DFN-8 | same memory in another package, not fitted |
| `R1` | 3.9 kΩ | pulls address pin A0 of `U1` to `DGND` |
| `R2`, `R3` | 3.9 kΩ (RC0603FR-073K9L) | pull-ups of `ID_SCL` and `ID_SDA` |
| `R4` | 3.9 kΩ | pull-up of the write-protect pin (WP) |
| `A1` | solder jumper, open | connects A0 to `HAT_3V3` when closed |
| `C1` | 100 nF | decoupling of `HAT_3V3` |
| `WP1`, `GND1` | test pads, bottom side | shorted while the memory is written |
| `H1` to `H4` | M3 mounting holes, 3.2 mm | HAT+ positions |

The footprint of `J1` is `Samtec_HLE-120-02-xxx-DV-BE-A_2x20_P2.54mm_Horizontal_Reverse`.

### Step 1 — Pi 40-pin socket

| `J1` pins | Net | Goes to |
|---|---|---|
| 2, 4 | `+5V_IN` (sheet pin `HAT_5V0`) | `power` sheet, the only supply of the HAT |
| 6, 9, 14, 20, 25, 30, 34, 39 | `DGND` (sheet pin `HAT_GND`) | `power` sheet (`GND_IN`) |
| 1, 17 | `HAT_3V3` | `U1`, `C1` and `R2` to `R4` only |
| 27, 28 | `GPIO0_ID_SDA0`, `GPIO1_ID_SCL0` | `U1` |
| all others | `GPIOxx` sheet pins | not connected |

The 3.3 V of the Pi feeds only the ID memory. The digital part of the HAT has its own 3.3 V
(`+3V3D`). The NPN trigger cables also take 3.3 V from header pins 1 and 17
([trigger cables](h06_trigger_cable_assembly.md)).

### Step 2 — HAT ID EEPROM

```text
J1 pin 27 ID_SDA ──┬── U1 pin 5 SDA        HAT_3V3 ──┬── U1 pin 8 VCC, C1 to DGND
                   └── R3 3.9k ── HAT_3V3            ├── R4 3.9k ── U1 pin 7 WP ── WP1
J1 pin 28 ID_SCL ──┬── U1 pin 6 SCL                  └── A1 (open) ──┐
                   └── R2 3.9k ── HAT_3V3                            │
U1 pin 1 A0 ─────────────────────────────────────────────────────────┴── R1 3.9k ── DGND
U1 pins 2 A1, 3 A2, 4 GND ── DGND                              GND1 ── DGND
```

- **Address.** All address pins are low, which gives 0x50. Closing the jumper `A1` gives 0x51.
- **Write protection.** `R4` holds WP high, so writes are ignored. Shorting `WP1` to `GND1` allows
  them.
- `U2` sits on the same nets as `U1`.

The [EEPROM page](h02_hat_plus_eeprom_flashing.md) describes how to program `U1`.

### Step 3 — Sheet pins of `hat_plus`

The sheet symbol has one pin for every Pi GPIO of the template. Only `HAT_5V0` and `HAT_GND` are wired
on the root sheet. `HAT_3V3`, `GPIO0_ID_SDA0`, `GPIO1_ID_SCL0` and all other pins end at the symbol.

## Part B — Root sheet `jtsmm_hat.kicad_sch`

The root sheet wires the six sheets together. The rails `+5VA`, `+3V3D`, `AGND` and `DGND` are global
symbols and need no wires here.

```text
   Pi ── J1 ──► hat_plus ── HAT_5V0, HAT_GND ──► power ── ALDO1_SENSE ──► emg
                                                  (+5VA, +3V3D, AGND, DGND as global symbols)

   mcu ◄── ADS_SPI_*, ADS_* ──► emg
   mcu ─── TRIG_PIO ──────────► trigger_io
   mcu ◄── IMU_*, I2C_MUX_RST, LED_IMU_* ──► imu_connectors
```

### Root nets

| Net | From | To | Note |
|---|---|---|---|
| `HAT_5V0` → `+5V_IN` | `hat_plus` | `power` | 5 V from the Pi |
| `HAT_GND` → `GND_IN` | `hat_plus` | `power` | joins `DGND` on the `power` sheet |
| `ALDO1_SENSE` | `power` | `emg` | sense input of `U_ALDO1`, joins `+5VA` at the load |
| `ADS_SPI_CLK`, `ADS_SPI_MOSI`, `ADS_SPI_CS` | `mcu` | `emg` | SPI of the ADS1299 |
| `ADS_RESET`, `ADS_PWDN`, `ADS_START` | `mcu` | `emg` | control of the ADS1299 |
| `ADS_SPI_MISO`, `ADS_DRDY` | `emg` | `mcu` | data and data-ready |
| `TRIG_PIO` | `mcu` (GPIO13) | `trigger_io` | camera trigger |
| `IMU_MTA_SDA`, `IMU_MTA_SCL` | `mcu` (I2C0) | `imu_connectors` | jaw IMU, direct |
| `IMU_CRA_SDA`, `IMU_CRA_SCL` | `mcu` (I2C1) | `imu_connectors` | to `U_MUX1`, which serves `J_IMU_CRA1` and `J_IMU_DP1` |
| `IMU_MTA_INT`, `IMU_CRA_INT`, `IMU_DP_INT` | `imu_connectors` | `mcu` | `IMU_DP_INT` on GPIO12 |
| `IMU_NRST` | `mcu` (GPIO22) | `imu_connectors` | shared IMU reset, pull-up `R50` 10 kΩ |
| `I2C_MUX_RST` | `mcu` (GPIO23) | `imu_connectors` | reset of `U_MUX1`, pull-up `R47` 10 kΩ |
| `LED_IMU_MTA_ACT`, `LED_IMU_CRA_ACT`, `LED_IMU_DP_ACT` | `mcu` (GPIO26 to GPIO28) | `imu_connectors` | `LED_MTA1`, `LED_CRA1`, `LED_DP1` |

`SYNC_LED_PIO` (GPIO14) is a pin of the `mcu` symbol that is not wired. All other LEDs and buttons stay
within their own sheets.

### Checks

| Check | Pass |
|---|---|
| Socket | `J1` clears the M.2 HAT+ below, with square pins ([`h02`](h02_custom_hat_shield.md) §11.5) |
| 5 V path | `HAT_5V0` → `+5V_IN` → regulators |
| Root sheet | sheet symbols and wires only |
| ERC | no open sheet pins except the unused Pi pins of `hat_plus` and `SYNC_LED_PIO` |

To draw a new revision, start with `hat_plus` and `power`, then `mcu`, `imu_connectors`, `emg` and
`trigger_io`. Wire the root sheet last and run ERC on the whole project.

## See also

- [`h02` HAT design](h02_custom_hat_shield.md)
- [EEPROM page](h02_hat_plus_eeprom_flashing.md)
- [connector map](h00_build_guide.md#2-hat)
- [schematic conventions](_schematic_build_guide_conventions.md)
- [`h10` schematic review](h10_schematic_logical_review.md)

<!-- docs-reviewed: 2026-12-30 -->
