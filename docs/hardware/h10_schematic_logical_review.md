<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# h10 — Schematic review of board revision 0.0.1 (record)

This is the record of a review of the HAT schematics, made before the PCB layout. It
lists what was checked, what was changed and what is open for the next board. To learn how a circuit
works, read the [walkthrough of its sheet](_schematic_build_guide_conventions.md#document-pairing).

## At a glance

| Item | Result |
|------|--------|
| Verdict | no electrical fix needed before the layout |
| Agreement with the design notes | sheet structure, power and ground tree, sEMG input network and MCU pin map all match |
| ERC of 2026-06-12 | 0 errors, 16 accepted warnings |
| Changed after the review | star tie `NT_GND_TIE1` added to the schematic, sEMG sheet note corrected |
| Open | points found later on the built board, listed [below](#open-for-the-next-revision) |

## Method

1. Each `.kicad_sch` was compared with its design note and walkthrough.
2. The wiring of the root sheet was checked against the
   [`h02` HAT+ walkthrough](h02_hat_plus_schematic_build_guide.md).
3. The electrical rules check (ERC) of `kicad-cli` was run on the whole project.

```mermaid
flowchart LR
  hat_plus["hat_plus\nPi 5 V / GND"]
  power["power\n+5VA +3V3D"]
  emg["emg\nADS1299"]
  mcu["mcu\nRP2350A"]
  trig["trigger_io\n74LVC2G241"]
  imu["imu_connectors\nI2C switch"]
  hat_plus --> power
  power --> emg
  power --> mcu
  power --> trig
  power --> imu
  mcu <-->|"ADS SPI"| emg
  mcu -->|"TRIG_PIO"| trig
  mcu <-->|"I2C0, I2C1, INT"| imu
```

## Root sheet `jtsmm_hat.kicad_sch`

| Check | Result |
|-------|--------|
| No ICs on the root | pass, sheet symbols and wires only |
| Power | pass, `HAT_5V0` to `+5V_IN`, `HAT_GND` to `GND_IN`, `ALDO1_SENSE` from `power` to `emg`, rails as global symbols |
| SPI and ADS1299 control | pass, all eight nets wired between `mcu` and `emg` |
| Trigger | pass, `TRIG_PIO` from `mcu` to `trigger_io` |
| IMU | pass, I2C, INT, reset, mux reset and LED nets wired |
| Unused Pi GPIOs | pass, no-connect flags |
| `SYNC_LED_PIO` (GPIO14) | pass, no-connect flag, no sync LED driver on this revision |

## Sheet `hat_plus`, Raspberry Pi HAT+ interface

| Check | Result |
|-------|--------|
| Pi header | `J1`, a 2 × 20 socket (Samtec HLE) that takes the pins of the board below |
| Power | pass, pins 2 and 4 to `HAT_5V0`, ground pins to `HAT_GND` |
| No Pi 3.3 V for the front end | pass, only the ID EEPROM runs from `HAT_3V3` |
| ID EEPROM | `U1` AT24CS64 on `J1` pins 27 and 28, pull-ups `R3` (SDA) and `R2` (SCL) 3.9 kΩ, `R4` on WP. `U2` not placed |
| Mounting holes | `H1`–`H4` |

Many `GPIOxx` labels exist only for completeness of the template. The root wires the ID pins and the
power nets.

## Sheet `power`, power tree and ground domains

| Check | Result |
|-------|--------|
| Digital 3.3 V | `U_DLDO1` TPS73633, `EN` to `VIN`, 10 nF on NR (`C28`) |
| Analog 5 V | `U_BOOST1` TPS61252 (about 6.5 V, on `DGND`) feeds `U_ALDO1` ADP7142, which makes `+5VA` |
| Remote sense | `ALDO1_SENSE` tied to `+5VA` at the load, intended |
| Pi return | `GND_IN` tied to `DGND` at the sheet entry, intended |
| Ground domains | `AGND` and `DGND` separate, one tie |
| Star tie | `NT_GND_TIE1` on the `emg` sheet at `U_ADS1`. The reviewed schematic had no tie symbol, the tie was planned on the PCB only |
| Status LEDs | `LED_5VIN1`, `LED_3V3D_OK1`, `LED_6V5D_PG1`, `LED_5VA_OK1` |

## Sheet `emg`, ADS1299 front end

| Check | Result |
|-------|--------|
| Supplies | `+5VA` to AVDD, `+3V3D` to DVDD, AVSS and VREFN to `AGND` |
| Input protection | TPD4E1B06, `D5`–`D7` on the inputs, `D8` on the DRL lead, to `AGND` |
| Common-mode chokes | DLW21SN900SQ2L, `FL1`–`FL6` on the channels, `FL7` on the DRL lead |
| Series resistors | 100 Ω per input (`RN1`–`RN3`), `R5` on the DRL lead |
| Differential filter | 4.7 nF C0G across each input pair (`C3`–`C8`) |
| DRL path | as in TI SBAS499 Fig. 33 and 34: `J_EMG_DRL1`, `R5`, `D8`, `FL7`, `R6` to IN8N, `C2` 4.7 nF |
| Bias amplifier | BIASREF to `AGND`, BIASIN to BIASOUT, `R8` with `C78` to BIASINV, `TP_BIASOUT1` on the IN8N net |
| Unused inputs | IN7P, IN7N and IN8P not connected |
| Test pads | `TP_ADS_DRDY1`, `TP_AGND1`, `TP_VREFP1`, `TP_BIASOUT1`, `TP_VCAP1` |
| Decoupling | per supply pin, VCAP1 100 µF (`C9`), VREFP 10 µF and 0.1 µF |
| Strap pins | CLKSEL high through `R10` (internal oscillator), GPIO1 to GPIO4 to `DGND` through 10 kΩ (`R7`, `R9`, `R11`, `R12`), RESV1 to `DGND` |
| sEMG connector | pin headers `J_EMG_N1` (1 × 6), `J_EMG_P1` (1 × 6), `J_EMG_DRL1` (1 × 1) |
| SPI and control | hierarchical labels to the `mcu` sheet |

## Sheet `mcu`, RP2350A, flash, USB, debug

| Check | Result |
|-------|--------|
| Core supply | `VREG_VIN` from `+3V3D`, `L2` 3.3 µH from `VREG_LX` to DVDD, `R39` 33 Ω and `C40` 4.7 µF on `VREG_AVDD` |
| Decoupling | 100 nF 0402 on the `+3V3D` pads (`C47`, `C48`, `C50`, `C51`, `C67`–`C71`) and on DVDD (`C64`, `C65`) |
| Flash and clock | W25Q128JVP, crystal ABM8-272-T3 (12 MHz) with 15 pF capacitors and `R53` 1 kΩ on XOUT |
| USB | `J_USB1` with ESD protection `U_USB_ESD1` (USBLC6-2SC6) |
| SWD | `J_SWD1` for the Raspberry Pi Debug Probe |
| Buttons | `SW_RESET1`, `SW_BOOTSEL1`, `SW_USER1` (GPIO10), `SW_USER2` (GPIO11) with pull-ups |
| SPI to ADS1299 | GPIO0 MISO, GPIO2 SCK, GPIO3 MOSI, GPIO5 CS, GPIO6 to GPIO9 DRDY, RESET, PWDN, START |
| I2C | I2C0 on GPIO20 and GPIO21 (MTA), I2C1 on GPIO18 and GPIO19 |
| Other exports | IMU INT and reset, mux reset, IMU LEDs, `TRIG_PIO` (GPIO13), `SYNC_LED_PIO` (GPIO14) |

## Sheet `trigger_io`, camera trigger

| Check | Result |
|-------|--------|
| Buffers | two 74LVC2G241 (`U_CSI_1`, `U_TP_1`), three outputs used, `U_TP_1` pin 6 not connected |
| Outputs | `J_TRIG_CSI1`, `J_TRIG_CSI2` with dividers 1.5 kΩ / 1.8 kΩ (`R57`/`R58`, `R59`/`R60`), `R55` to `TP_TRIG1` |
| Indicators | five test pads, `LED_TRIG1` |
| Options | sync LED driver, isolated USB camera output and BNC jack are not on the board |
| Power | `+3V3D` and `DGND` only |

## Sheet `imu_connectors`, IMU connectors

| Check | Result |
|-------|--------|
| I2C switch | `U_MUX1` (PCA9546APW) on I2C1, channel 0 to CRA, channel 1 to DP. MTA directly on I2C0 |
| Connectors | three 7-pin JST-SH (`J_IMU_MTA1`, `J_IMU_CRA1`, `J_IMU_DP1`) |
| I2C pull-ups | 2.2 kΩ on I2C0 (`R42`, `R46`) and on I2C1 before the switch (`R48`, `R49`), none on the channels |
| Reset pull-ups | 10 kΩ on mux reset (`R47`) and IMU reset (`R50`) |
| Shield and signal ground | pin 7 to `AGND`, pin 2 to `DGND` |
| LEDs | `LED_MTA1`, `LED_CRA1`, `LED_DP1`, driven from the `mcu` sheet |

## ERC summary (2026-06-12)

0 errors and 16 warnings, all accepted.

| Warning | Count | Sheet | Reason |
|---------|------:|-------|--------|
| `lib_symbol_mismatch` | 13 | root | symbols differ from the stock KiCad libraries |
| `multiple_net_names` `GND_IN` / `DGND` | 1 | power | the Pi return enters the digital domain |
| `multiple_net_names` `+5VA` / `ALDO1_SENSE` | 1 | emg | remote sense of the analog LDO |
| `multiple_net_names` `AGND` / `IMU_SHLD` | 1 | imu_connectors | the IMU shield pin lands on `AGND` |

## Findings and changes

| # | Item | Outcome |
|---|------|---------|
| 1 | ERC before fabrication | run on 2026-06-12, 0 errors |
| 2 | sEMG sheet note named DIN jacks | changed, the note names the pin headers |
| 3 | `h06` called `trigger_io` a stub | changed, the walkthrough describes the built sheet |
| 4 | Sync LED | not on the board, needs a driver, a `SYNC_LED_PIO` port on `trigger_io` and the root wire |
| 5 | Isolated USB camera output, BNC jack | not on the board |
| 6 | Star ground tie | entered the schematic as net tie `NT_GND_TIE1` on the `emg` sheet |
| 7 | PCB layout | made after the review ([`h10` layout](h10_kicad_pcb_layout_guide.md)) |

## Open for the next revision

The review did not catch these points. They came up on the built board and in December 2026.

- **Crossed sEMG inputs.** Channels 2, 4 and 6 have swapped inputs (`J_EMG_P1` pin k reaches INkN).
- **SWD pin order.** `J_SWD1` differs from the cable of the Debug Probe.
- **Shield pin.** The sEMG headers have no `AGND` pin for the cable shields.
- **Trigger.** Only the two camera outputs and a 1.8 V or 3.3 V jumper are needed.
- **Power-good LED.** The LED of the boost converter is dim.
- **Exposed pad of the RP2350A.** It has four vias to `DGND`, the checklist asks for nine or more
  ([`h10` layout](h10_kicad_pcb_layout_guide.md) §5.2).

The planned changes are in [`IMPROVEMENTS.md`](../../IMPROVEMENTS.md#hat-next-board-revision).

Some symbols carry wrong field texts, which do not change the board:

| Part | Field says | Correct |
|------|------------|---------|
| `C64`, `C65` | `+3V3` pad | DVDD |
| `C32` | NR pin filter | feed-forward capacitor of the boost divider |
| `R5` | input series resistor | resistor of the DRL lead |
| `U_MUX1` | `TCA9546APW` | PCA9546APW fitted |

## See also

- [`h10` layout](h10_kicad_pcb_layout_guide.md)
- [`h02` HAT design](h02_custom_hat_shield.md)
- [Schematic conventions and list of walkthroughs](_schematic_build_guide_conventions.md)
- [`IMPROVEMENTS.md`](../../IMPROVEMENTS.md)

<!-- docs-reviewed: 2026-12-30 -->
