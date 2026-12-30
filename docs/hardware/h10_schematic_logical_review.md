<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# h10 — Schematic review of board revision 0.0.1 (record)

Record of the logical review of the KiCad schematics of the HAT (`hardware/jtsmm_hat/`, board
revision 0.0.1), made before the PCB layout. It states what was checked, what was found and
changed, and what is open for the next board revision. The build guides of each sheet explain
the circuits. The layout made after the review is in
[`h10` layout](h10_kicad_pcb_layout_guide.md).

## At a glance

- **Verdict.** No electrical fix was needed before the layout. The sheet structure matches
  [`h02`](h02_custom_hat_shield.md), the power and ground tree matches
  [`h07`](h07_power_grounding_safety.md), the sEMG input network matches
  [`h03`](h03_emg_frontend.md) and the MCU pin map matches
  [`h05`](h05_microcontroller_firmware.md) §1.1.
- **ERC** of 2026-06-12 with 0 errors and 16 warnings (13 library symbol mismatches, 3 intended net
  aliases).
- **Changed after the review.** The star tie `NT_GND_TIE1` entered the schematic, the sEMG
  sheet note names the pin headers.
- **Open for the next revision.** Points found later on the built board, listed in
  [Open for the next revision](#open-for-the-next-revision) and in
  [`IMPROVEMENTS.md`](../../IMPROVEMENTS.md#hat-next-board-revision).

## Method

1. Each `.kicad_sch` was compared with its design note and build guide.
2. The wiring of the root sheet was checked against the
   [`h02` HAT+ walkthrough](h02_hat_plus_schematic_build_guide.md).
3. `kicad-cli sch erc hardware/jtsmm_hat/jtsmm_hat.kicad_sch` was run on the whole project.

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
| Power | pass. The root wires `HAT_5V0` to `+5V_IN`, `HAT_GND` to `GND_IN` and `ALDO1_SENSE` from `power` to `emg`. The rails `+5VA`, `+3V3D`, `AGND`, `DGND` are global power symbols |
| SPI and ADS1299 control | pass, all eight nets wired between `mcu` and `emg` |
| Trigger | pass, `TRIG_PIO` from `mcu` to `trigger_io` |
| IMU | pass, I2C, INT, NRST, mux reset and LED nets wired between `mcu` and `imu_connectors` |
| Unused Pi GPIOs | pass, no-connect flags on the exported but unused header pins |
| `SYNC_LED_PIO` (GPIO14) | pass, no-connect flag on the root. Revision 0.0.1 has no sync LED driver |

## Sheet `hat_plus`, Raspberry Pi HAT+ interface

| Check | Result |
|-------|--------|
| Pi header | `J1`, a 2 × 20 socket (Samtec HLE) that takes the pins of the board below. The stack passes through to the M.2 HAT+ |
| Power | pass, pins 2 and 4 to `HAT_5V0`, ground pins to `HAT_GND` |
| No Pi 3.3 V for the front end | pass. The HAT makes its own `+3V3D` (`U_DLDO1`, TPS73633). Only the ID EEPROM runs from the Pi 3.3 V (`HAT_3V3`) |
| ID EEPROM | `U1` AT24CS64 on the ID pins of the Pi (GPIO0 and GPIO1, `J1` pins 27 and 28), 3.9 kΩ pull-ups `R3` (SDA) and `R2` (SCL), `R4` on WP. `U2` is an alternative package and is not placed |
| Mounting holes | `H1`–`H4` |

Many `GPIOxx` labels on this sheet exist for completeness of the template. Only the ID pins and
the power nets are wired on the root.

## Sheet `power`, power tree and ground domains

| Check | Result |
|-------|--------|
| Digital 3.3 V | `U_DLDO1` TPS73633, `EN` to `VIN`, 10 nF on NR (`C28`), decoupling on IN and OUT |
| Analog 5 V | `U_BOOST1` TPS61252 (about 6.5 V) feeds `U_ALDO1` ADP7142AUJZ-5.0, which makes `+5VA`. The boost converter is on DGND |
| Remote sense | `ALDO1_SENSE` tied to `+5VA` at the load, intended (ERC net alias) |
| Pi return | `GND_IN` tied to DGND at the sheet entry, intended (the Pi ground is the digital return) |
| Ground domains | separate `AGND` and `DGND`, one tie only (next row) |
| Star tie | net tie `NT_GND_TIE1` (`Device:NetTie_2`) on the `emg` sheet, at `U_ADS1` ([`h07`](h07_power_grounding_safety.md) §2.2). The reviewed schematic had no tie symbol. The tie was planned on the PCB only |
| Status LEDs | `LED_5VIN1`, `LED_3V3D_OK1`, `LED_6V5D_PG1`, `LED_5VA_OK1` |

## Sheet `emg`, ADS1299 front end

| Check | Result |
|-------|--------|
| Supplies | `+5VA` to AVDD, `+3V3D` to DVDD, AVSS and VREFN to AGND |
| Input protection | TPD4E1B06 arrays `D5`–`D7` on the inputs, `D8` on the DRL lead, ground to AGND |
| Common-mode chokes | DLW21SN900SQ2L, `FL1`–`FL6` on the six channels, `FL7` on the DRL lead |
| Series resistors | 100 Ω per input in the arrays `RN1`–`RN3`, `R5` on the DRL lead |
| Differential filter | 4.7 nF C0G across each input pair at the package (`C3`–`C8`) |
| DRL and bias | as in TI SBAS499 Fig. 33 and 34: `J_EMG_DRL1`, `R5`, `D8`, `FL7`, `R6` to IN8N, `C2` 4.7 nF RFI, BIASREF to AGND, BIASIN to BIASOUT, `R8` with `C78` to BIASINV. `TP_BIASOUT1` on the IN8N net. IN7P, IN7N and IN8P not connected |
| Test pads | `TP_ADS_DRDY1`, `TP_AGND1`, `TP_VREFP1`, `TP_BIASOUT1`, `TP_VCAP1` |
| Decoupling | per supply pin, VCAP1 100 µF (`C9`), VREFP 10 µF and 0.1 µF |
| Strap pins | CLKSEL high through `R10` (internal oscillator, CLK not connected), unused GPIO1 to GPIO4 to DGND through 10 kΩ (`R7`, `R9`, `R11`, `R12`), RESV1 to DGND |
| sEMG connector | pin headers (option 0): `J_EMG_N1` (1 × 6), `J_EMG_P1` (1 × 6), `J_EMG_DRL1` (1 × 1), 13 pins ([`h03`](h03_emg_frontend.md) §10.2.0) |
| SPI and control | hierarchical labels to the `mcu` sheet |

The sheet note names the pin headers (it named DIN jacks before the review).

## Sheet `mcu`, RP2350A, flash, USB, debug

| Check | Result |
|-------|--------|
| Core supply | `VREG_VIN` from `+3V3D`, 3.3 µH (`L2`) from `VREG_LX` to DVDD, RC filter on `VREG_AVDD` (`R39` 33 Ω, `C40` 4.7 µF) |
| Decoupling | 0402 100 nF on the `+3V3D` pads (`C47`, `C48`, `C50`, `C51`, `C67`–`C71`) and on DVDD (`C64`, `C65`) ([`h05`](h05_mcu_schematic_build_guide.md) §1.1.2) |
| Flash and clock | W25Q128JVP, 12 MHz crystal ABM8-272-T3 with 15 pF load capacitors and 1 kΩ (`R53`) on XOUT ([`h05`](h05_mcu_schematic_build_guide.md) §1.3) |
| USB | USB-C `J_USB1` with USBLC6-2SC6 (`U_USB_ESD1`), DM and DP to the RP2350A |
| SWD | `J_SWD1` for the Raspberry Pi Debug Probe |
| Buttons | `SW_RESET1`, `SW_BOOTSEL1`, `SW_USER1` (GPIO10), `SW_USER2` (GPIO11) with pull-ups |
| SPI to ADS1299 | GPIO0 MISO, GPIO2 SCK, GPIO3 MOSI, GPIO5 CS, GPIO6 to GPIO9 DRDY, RESET, PWDN, START |
| Exports | I2C0 (MTA, GPIO20 and GPIO21), I2C1 (GPIO18 and GPIO19), IMU INT and NRST, mux reset, IMU LEDs, `TRIG_PIO` (GPIO13), `SYNC_LED_PIO` (GPIO14, not connected on the root) |

## Sheet `trigger_io`, camera trigger

| Check | Result |
|-------|--------|
| Parts | two 74LVC2G241 (`U_CSI_1`, `U_TP_1`), `J_TRIG_CSI1` and `J_TRIG_CSI2`, dividers of 1.5 kΩ and 1.8 kΩ (`R57`/`R58`, `R59`/`R60`), `R55` to `TP_TRIG1`, five test pads, `LED_TRIG1` |
| `TRIG_PIO` | input from `mcu`, to the buffer inputs. Three buffer outputs are used, `U_TP_1` pin 6 is not connected |
| Options | sync LED driver, isolated USB camera output, BNC jack: not on the board ([`h06` walkthrough](h06_trigger_io_schematic_build_guide.md)) |
| Power | `+3V3D` and `DGND` only |

## Sheet `imu_connectors`, IMU connectors

| Check | Result |
|-------|--------|
| I2C switch | `U_MUX1`, NXP PCA9546APW (symbol `TCA9546APW`, pin-compatible) on I2C1. Channel 0 to CRA, channel 1 to DP, channels 2 and 3 unused. MTA directly on I2C0 |
| Connectors | three 7-pin JST-SH (`J_IMU_MTA1`, `J_IMU_CRA1`, `J_IMU_DP1`) |
| Pull-ups | 2.2 kΩ to `+3V3D` on I2C0 (`R42`, `R46`) and on I2C1 before the switch (`R48`, `R49`), none on the switch channels. 10 kΩ on mux reset (`R47`) and IMU reset (`R50`) |
| Shield | pin 7 to AGND (label `IMU_SHLD`, ERC net alias) |
| Signal ground | pin 2 to DGND |
| LEDs | `LED_MTA1`, `LED_CRA1`, `LED_DP1`, driven from the `mcu` sheet |

Matches the [`h04` walkthrough](h04_imu_schematic_build_guide.md) and
[`h07`](h07_power_grounding_safety.md) §2.3.

## ERC summary (2026-06-12)

0 errors and 16 warnings, all accepted.

| Warning | Count | Sheet | Reason |
|---------|------:|-------|--------|
| `lib_symbol_mismatch` | 13 | root | library symbols differ from the stock KiCad libraries |
| `multiple_net_names` `GND_IN` / `DGND` | 1 | power | the Pi return enters the digital domain |
| `multiple_net_names` `+5VA` / `ALDO1_SENSE` | 1 | emg | remote sense of the analog LDO |
| `multiple_net_names` `AGND` / `IMU_SHLD` | 1 | imu_connectors | the IMU shield pin lands on AGND |

## Findings and changes

| # | Item | Kind | Outcome |
|---|------|------|---------|
| 1 | ERC before fabrication | info | run on 2026-06-12, 0 errors |
| 2 | sEMG sheet note named DIN jacks | cosmetic | changed, the note names the pin headers |
| 3 | `h06` called `trigger_io` a stub | docs | changed, the build guide describes the built sheet |
| 4 | Sync LED | option | not on the board. A build with it needs a driver, a `SYNC_LED_PIO` port on `trigger_io` and the root wire |
| 5 | Isolated USB camera output, BNC jack | option | not on the board |
| 6 | Star ground tie | change | the tie, planned on the PCB only, entered the schematic as net tie `NT_GND_TIE1` on the `emg` sheet |
| 7 | PCB layout | next step | made after the review, `jtsmm_hat.kicad_pcb` revision 0.0.1 ([`h10` layout](h10_kicad_pcb_layout_guide.md)) |

## Open for the next revision

The review did not catch these points. They came up on the built board and in the documentation
revision of December 2026.

- **Board changes** in [`IMPROVEMENTS.md`](../../IMPROVEMENTS.md#hat-next-board-revision).
  sEMG channels 2, 4 and 6 have crossed inputs (`J_EMG_P1` pin k reaches INkN), the `J_SWD1`
  pin order differs from the Debug Probe cable, the sEMG headers have no AGND pin for the cable
  shields, the trigger needs only the two camera outputs and a 1.8 V or 3.3 V jumper, the
  power-good LED of the boost converter is dim.
- **Exposed pad of the RP2350A.** The board has four vias (0.4 mm drill) from the pad to DGND.
  The pre-layout checklist of [`h10` layout](h10_kicad_pcb_layout_guide.md) §5.2 asked for nine
  or more. Add vias on the next revision.
- **Field texts.** The Description of `C64` and `C65` says `+3V3` pad, but both sit on DVDD.
  `C32` says NR pin filter, but it is the feed-forward capacitor of the boost divider. `R5` says
  input series resistor, but it is on the DRL lead. The value of `U_MUX1` reads `TCA9546APW`,
  the fitted part is the PCA9546APW. These fields do not change the board.

## See also

[`h02` HAT design](h02_custom_hat_shield.md),
[`h07` power and grounding](h07_power_grounding_safety.md),
[`h03` sEMG front end](h03_emg_frontend.md),
[`h05` firmware](h05_microcontroller_firmware.md),
[`h10` layout](h10_kicad_pcb_layout_guide.md),
[schematic conventions](_schematic_build_guide_conventions.md),
[`IMPROVEMENTS.md`](../../IMPROVEMENTS.md).

<!-- docs-reviewed: 2026-12-17 -->
