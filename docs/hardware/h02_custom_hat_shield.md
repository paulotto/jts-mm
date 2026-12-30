<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# h02 — Custom HAT (design note)

The HAT is the only custom electronics of JTS-MM. It sits on the Raspberry Pi 5, reads the muscle
and inertial sensors, triggers the cameras and stamps everything with one clock. This page
describes board revision 0.0.1 as a whole and how to bring up a new board. To build one, follow the
[build guide](h00_build_guide.md).

## At a glance

| Topic | On revision 0.0.1 |
|---|---|
| Board | 100 × 56.5 mm, four layers, ENIG finish |
| Muscle activity (sEMG) | six channels, ADS1299 converter ([`h03`](h03_emg_frontend.md)) |
| Inertial sensors (IMU) | two BNO085 on cables, a third connector is free ([`h04`](h04_imu_subsystem.md)) |
| Cameras | one hardware trigger for two cameras ([`h06`](h06_synchronization.md)) |
| Microcontroller | RP2350A, holds the master clock ([`h05`](h05_microcontroller_firmware.md)) |
| Link to the Pi | one USB connection for data and commands |
| Power | 5 V from the Pi header only ([`h07`](h07_power_grounding_safety.md)) |

The pins of all connectors are in the [connector map](h00_build_guide.md#2-hat).

## 1. Goals

The board does four things.

1. It records six sEMG channels with about 1 µV RMS noise or less. The bench median is 0.5 µV
   ([table](../../hardware/bench/tables/emg_noise_channels.csv)).
2. It reads two IMUs over I2C.
3. It triggers both cameras from the microcontroller clock.
4. It sends every record to the Pi over USB with the 64-bit time stamp `t_master_us`.

It does not power the cameras, drive infrared lights or store data, and it has no radio. It also
does **not isolate the participant** from the supply, so sessions run on battery
([`h07`](h07_power_grounding_safety.md) §3).

<a id="2-form-factor-and-mechanical-fit"></a>

## 2. Form factor and mechanical fit

The board is a standard HAT+ with a 35 mm extension for the sEMG front end.

| Feature | Value |
|---|---|
| HAT+ core | 65 × 56.5 mm (x = 0 to 65 mm), digital part and Pi socket |
| Extension | 35 mm (x = −35 to 0 mm) at the pin-1 end of the socket, sEMG front end |
| Mounting holes | four, 3.2 mm, 58 × 49 mm pitch, at the HAT+ positions |
| Notch | 10 × 16 mm (x = 47.5 to 57.5 mm) for the Pi 5 connectors J3 and J4 |
| Pi socket | `J1`, Samtec HLE-120-02-L-DV-BE-A, 2×20, pins enter from below (§11.5.1) |
| Stack, bottom to top | Pi 5, active cooler, M.2 HAT+ with SSD (optional), this HAT |
| Height | about 14 mm above the Pi with the M.2 HAT+, enough for the active cooler |

All connectors are on the top side.

| Connector | Type | Use |
|---|---|---|
| `J_EMG_P1`, `J_EMG_N1` | 1×6 pin header, 2.54 mm | sEMG electrodes ([`h03`](h03_emg_frontend.md) §2) |
| `J_EMG_DRL1` | 1×1 pin header | bias electrode (driven right leg, DRL) |
| `J_IMU_MTA1` | JST-SH, 7 pins | jaw IMU, on I2C0 |
| `J_IMU_CRA1` | JST-SH, 7 pins | head IMU, behind the I2C multiplexer `U_MUX1` |
| `J_IMU_DP1` | JST-SH, 7 pins | free, also behind `U_MUX1`. Pin 7 grounds the sEMG cable shields |
| `J_TRIG_CSI1`, `J_TRIG_CSI2` | JST-SH, 2 pins | camera trigger on pin 1 (about 1.8 V), `DGND` on pin 2 |
| `J_USB1` | USB-C | data link to the Pi. Its 5 V line powers nothing |
| `J_SWD1` | JST-SH, 3 pins | flashing and debugging (§11.3) |

The bottom side carries the RP2350A with its flash and crystal, the three regulators and the two
pads `GND1` and `WP1` of the ID memory. The buttons are `SW_RESET1`, `SW_BOOTSEL1`, `SW_USER1`
(GPIO10) and `SW_USER2` (GPIO11).

<a id="21-connector-count-vs-board-area-rough-fit"></a>

### 2.1 Connector count vs. board area (rough fit)

The extension exists because the sEMG front end does not fit on the HAT+ core. The Pi socket keeps
out about 51 × 35 mm there and leaves a rim of 7 to 12 mm. The ADS1299 with its filters needs
about 25 × 20 mm.

The 13 electrode contacts decide how much edge a patient connector needs. The options are explained
in [`h03`](h03_emg_frontend.md) §10.2.

| Option | Connector | Space |
|---|---|---|
| **0, on the board** | 13 header pins | about 33 mm in one row |
| A | one circular trunk connector | one M12 hole |
| B | four circular connectors, by face region | about 48 mm, split over two edges |
| C | seven circular connectors, one per channel | needs an edge extension or two rows |
| F | 13 touch-proof DIN jacks | 130 to 156 mm, does not fit |

<a id="3-pcb-stack-up"></a>

## 3. PCB stack-up

Four layers on standard 1.6 mm FR4 (JLCPCB).

| Layer | Use |
|---|---|
| L1, top | connectors, ADS1299, signal tracks |
| L2, ground | `AGND` under the extension, `DGND` under the core and the strip of the power LEDs |
| L3, power | `+5VA` under the extension, `+3V3D` under the core, a small 1.1 V zone at the microcontroller |
| L4, bottom | RP2350A, regulators, digital signal tracks |

`+5V_IN` has no plane. It runs in tracks and a small zone on the bottom layer.

| Track or via | Size |
|---|---|
| Signal tracks | 0.2 mm |
| USB pair, `ADS_RESET`, `ADS_PWDN`, short stubs at the ADS1299 and a few supply pads | 0.15 mm (design-rule minimum) |
| Power, ground and HAT+ template tracks | 0.25 to 0.6 mm |
| Signal vias | 0.55 / 0.3 mm |
| Power, ground and template vias | 0.7 / 0.4 mm, at the template and on `+5V_IN` also 0.8 / 0.4 mm |
| Crystal tracks | `XIN` about 12 mm, `XOUT` about 8 mm with `R53`, on the bottom layer |

USB runs at Full Speed (12 Mbit/s), so the pair needs no controlled impedance.

<a id="4-floor-plan"></a>

## 4. Floor plan

Muscle signals are more than a thousand times smaller than the voltages of the digital parts. Every switching
digital circuit also sends current pulses back through the ground, and these move the ground voltage
by a little. If the sensitive amplifier shared that ground, it would measure the pulses too. The board
therefore separates analog and digital parts along one line at x ≈ 0 and joins their grounds at a
single point, the star ground.

```
        +-------------------------------------------+
        |  [sEMG pin headers: 2× 1×6 + 1× 1×1]      |
        |  ---------------------------------------- |
        |          [ESD + RFI filter array]         |
        |          [common-mode chokes]             |
        |          [ADS1299]                        |   ← analog part
        |          [VREF capacitors, +5VA LDO]      |
        |  ---------------------------------------- |
        |  star ground tie at the ADS1299           |
        |  ---------------------------------------- |
        |   [RP2350A + flash + crystal + L2]        |
        |   [digital LDO, +6.5 V boost, USB-C]      |   ← digital part
        |   [IMU JST-SH 7-pin × 3 + I2C mux]        |
        |   [trigger buffers + test pads]           |
        |   [40-pin Pi socket J1]                   |
        +-------------------------------------------+
```

- **Ground.** The analog ground `AGND` and the digital ground `DGND` meet only at the net tie
  `NT_GND_TIE1`, at pads 31 and 32 of the ADS1299. No digital return current crosses the analog part.
- **Switching regulators.** Both are in the digital part. The boost converter `U_BOOST1` feeds the
  analog regulator, and only the clean `+5VA` enters the analog part. The core regulator of the
  RP2350A switches through `L2` (3.3 µH).
- **LEDs and buttons.** The four power LEDs form a column at x ≈ −8.5 mm. The microcontroller and
  IMU LEDs are at x ≈ 15 mm, except `LED_HB1` near `SW_USER2`. `SW_RESET1` and `SW_BOOTSEL1` sit
  next to the socket.

The check against TI's layout rules for the ADS1299 is in
[`h07`](h07_power_grounding_safety.md) §2.4.

## 5. Signal isolation strategy

The board has no isolation barrier. The Pi powers the HAT, so there is no separate domain to
isolate. A medical-grade version would need an isolated supply, SPI and USB link
([`h07`](h07_power_grounding_safety.md) §4).

Three measures keep interference low instead.

- The analog and digital grounds meet at a single point (§4).
- Common-mode chokes (`FL1` to `FL7`) sit in every sEMG input and in the DRL path.
- The bias amplifier of the ADS1299 drives the DRL electrode.

## 6. Power

All power comes from the 5 V pins 2 and 4 of the Pi header. The estimated draw is 200 mA (about
1 W, not measured). The power tree is in [`h07`](h07_power_grounding_safety.md).

| Rail | Made by | Feeds |
|---|---|---|
| `+5V_IN` | Pi header | `U_BOOST1` and `U_DLDO1` |
| about 6.5 V | boost converter `U_BOOST1` (TPS61252) | `U_ALDO1` only |
| `+5VA`, 5.0 V | LDO `U_ALDO1` (ADP7142AUJZ-5.0) | analog supply of the ADS1299 |
| `+3V3D`, 3.3 V | LDO `U_DLDO1` (TPS73633DBV) | RP2350A, flash, trigger buffers, I2C multiplexer, IMU connectors, ADS1299 digital supply |
| 1.1 V | on-chip regulator of the RP2350A with `L2` | RP2350A core |

The ADS1299 needs 4.75 to 5.25 V on its analog supply (SBAS499 §7.3). An LDO cannot make a clean
5 V from 5 V, so the boost converter raises the voltage first.

> [!WARNING]
> The board has no reverse-polarity protection.

<a id="61-debug-access-leds-vs-test-pads"></a>

### 6.1 Debug access: LEDs vs test pads

LEDs show at a glance that a rail is present or the firmware runs. Test pads give exact voltages
and timing with a multimeter or an oscilloscope.

#### LED panel

| LED | Shows |
|---|---|
| `LED_5VIN1` | 5 V from the Pi |
| `LED_3V3D_OK1` | `+3V3D` present |
| `LED_6V5D_PG1` | boost converter good |
| `LED_5VA_OK1` | `+5VA` present |
| `LED_HB1` | firmware heartbeat |
| `LED_CAP1` | sEMG streaming (GPIO24 through `Q1`) |
| `LED_FAULT1`, `LED_EMG_LO1` | fault, lost electrode |
| `LED_USER1` | programmable colour (WS2812B-2020, GPIO4) |
| `LED_TRIG1` | trigger pulses on `TRIG_PIO` (GPIO13) |
| `LED_MTA1`, `LED_CRA1`, `LED_DP1` | IMU activity (GPIO26 to GPIO28) |

#### Test pad map

The board has 14 round 1.0 mm pads on the top side, each with its name printed next to it.

| Pad | Net | Where |
|---|---|---|
| `TP_TRIG1` | buffered trigger | after `R55` (50 Ω) |
| `TP_DGND_TRIG1` | `DGND` | scope ground of the trigger pads |
| `TP_CSI1` | camera 1 trigger | after the divider, pin 1 of `J_TRIG_CSI1` |
| `TP_CSI2` | camera 2 trigger | after the divider, pin 1 of `J_TRIG_CSI2` |
| `TP_TRIG_PIO1` | `TRIG_PIO` | before the buffers |
| `TP_5VIN1` | `+5V_IN` | after the input capacitor |
| `TP_3V3D1` | `+3V3D` | output of `U_DLDO1` |
| `TP_5VA1` | `+5VA` | output of `U_ALDO1` |
| `TP_DGND_PWR1` | `DGND` | ground of the power pads |
| `TP_ADS_DRDY1` | `ADS_DRDY` | data-ready pin of the ADS1299 |
| `TP_VREFP1` | reference, 4.5 V | at the ADS1299 |
| `TP_AGND1` | `AGND` | near the star tie |
| `TP_BIASOUT1` | `IN8N_BIASOUT` | DRL path after `R6`, not the raw `BIASOUT` pin |
| `TP_VCAP1` | `VCAP1` | at the ADS1299 |

**Ground for the scope.** Use `TP_DGND_TRIG1` for the trigger pads and `TP_DGND_PWR1` for the power
pads. Use `TP_AGND1`, not `DGND`, for `TP_VREFP1` and analog ripple.

**Where to find them.** The power pads form a row at the top edge of the extension
(x ≈ −12 to −2 mm). The sEMG pads surround the ADS1299. The trigger pads are at x ≈ 51 to 56 mm,
y ≈ 22 to 34 mm.

**Signals without a pad.**

| Signal | Probe it here |
|---|---|
| IMU buses | pins 3 (SDA), 4 (SCL) and 5 (interrupt) of the IMU connector, cable off |
| Patient inputs | the sEMG headers |
| USB, SWD | `J_USB1`, `J_SWD1` |
| SPI bus | text commands `ads_status` and `ads_regs` |
| RP2350A core supply | no access on purpose, a stub would disturb the regulator |

## 7. Trigger I/O sheet (`trigger_io.kicad_sch`)

One output of the microcontroller triggers both cameras. The circuit is explained in the
[trigger walkthrough](h06_trigger_io_schematic_build_guide.md), the timing in
[`h06`](h06_synchronization.md) §3.

### 7.1 On revision 0.0.1

| Block | Parts | Notes |
|---|---|---|
| Source | GPIO13, net `TRIG_PIO` | 40 Hz with 12 ms low time in the recordings |
| Camera outputs | `U_CSI_1` (74LVC2G241), dividers `R57`/`R58` and `R59`/`R60` (1.5 kΩ / 1.8 kΩ) | about 1.8 V |
| Scope output | `U_TP_1` (74LVC2G241), `R55` (50 Ω), `TP_TRIG1` | second buffer output (pin 6) not connected |
| LED | `LED_TRIG1` (amber), `R52` (470 Ω) | on `TRIG_PIO` |

The 1.8 V suit the Raspberry Pi Global Shutter Camera. The InnoMaker cameras of the recordings need
3.3 to 5 V and got [cables with an NPN switch](h06_trigger_cable_assembly.md).

### 7.1b Options not on revision 0.0.1

The board has no sync LED driver, no isolated output for a USB camera, no BNC jack and no ESD
protection on the trigger connectors
([walkthrough, Step 4](h06_trigger_io_schematic_build_guide.md#step-4--options-not-on-revision-001)).
The firmware drives a sync LED line on GPIO14, but it ends unconnected.

### 7.2 Not on the HAT

There are no drivers for infrared lights. The system tracks printed tags in visible light.

### 7.3 Schematic sheet checklist (`trigger_io`)

Keep these points on a new revision.

- Each camera output has its own series resistor and divider. The outputs are never tied.
- Pin 6 of `U_TP_1` carries a no-connect flag.
- All trigger returns go to `DGND`, none to `AGND`.
- The series resistors `R57` and `R59` are the only protection of the outputs.
- The silkscreen names both connectors, `LED_TRIG1` and the five trigger pads.

### 7.4 Layout (trigger region, top layer)

- The trigger parts sit at the short edge of the core (x ≈ 49 to 62 mm, y ≈ 20 to 36 mm), between
  the USB-C connector and the ID memory.
- No trigger copper runs under the ADS1299.
- The trigger cables leave about 90 mm away from the patient cables.

## 8. KiCad project layout

The project is in [`hardware/jtsmm_hat/`](../../hardware/jtsmm_hat/README.md). The root sheet
`jtsmm_hat.kicad_sch` holds only the six sheet symbols and their wires.

| Sheet in `sheets/` | Page | Content | Explained in |
|---|---|---|---|
| `hat_plus` | 2 | Pi socket, ID memory | [walkthrough](h02_hat_plus_schematic_build_guide.md) |
| `power` | 3 | `+5VA` and `+3V3D` | [walkthrough](h07_power_schematic_build_guide.md) |
| `emg` | 4 | ADS1299, patient headers | [walkthrough](h03_emg_schematic_build_guide.md) |
| `mcu` | 5 | RP2350A, USB-C | [walkthrough](h05_mcu_schematic_build_guide.md) |
| `trigger_io` | 6 | camera trigger | [walkthrough](h06_trigger_io_schematic_build_guide.md) |
| `imu_connectors` | 7 | IMU connectors, I2C multiplexer | [walkthrough](h04_imu_schematic_build_guide.md) |

The schematic follows Figures 73 and 75 of the ADS1299 data sheet (SBAS499). The sEMG input network
was compared with the [OpenBCI KiCad project](https://github.com/Couby/OpenBCI_hardware_KiCAD).

<a id="9-design-rule-check-drc-policy"></a>

## 9. Design rule check (DRC) policy

Before you order a board, these points must hold.

- DRC reports no errors, and no silkscreen lies on pads.
- Every signal track has a continuous return path on the ground layer.
- Zones connect solidly to their pads. Thermal reliefs on `DGND` are fine for parts soldered by hand.
- The USB-C connector keeps at least 0.3 mm from the board edge.

<a id="10-manufacturing"></a>

## 10. Manufacturing

| Item | Revision 0.0.1 |
|---|---|
| Board | JLCPCB, four layers, 1.6 mm FR4, ENIG |
| Placed by the factory | every SMT part except `J1`, including the ADS1299 |
| Soldered by hand | Pi socket `J1`, headers `J_EMG_P1`, `J_EMG_N1`, `J_EMG_DRL1` |
| Files | [`production/`](../../hardware/jtsmm_hat/production/) (Gerber and drill archive, BOM, placement, netlist) |

The board of the recordings has right-angle (90°) headers in the vertical sEMG footprints, so the
cables leave flat. If you order several boards, bring up one with §12 before you power the others.

<a id="11-design-review-checklist"></a>

## 11. Design-review checklist

Check a new revision against these points of revision 0.0.1. The planned changes are in
[`IMPROVEMENTS.md`](../../IMPROVEMENTS.md#hat-next-board-revision).

### 11.1 Power and grounding

- The nearest capacitor of each regulator pin is 1.4 to 1.9 mm away. The boost output capacitors
  `C30` and `C31` (2× 22 µF) are about 7 mm from the pin.
- The analog supply of the ADS1299 measures 4.75 to 5.25 V. AVDD − DVDD stays within −2.1 to +3.6 V.
- Both switching regulators sit in the digital part.
- `AGND` and `DGND` meet only at `NT_GND_TIE1`. No fast digital track runs under the analog ground.
- The bypass capacitors of the ADS1299 sit at their pins on the same layer, with no via in between.

### 11.2 ADS1299 input network

Values and reasons are in [`h03`](h03_emg_frontend.md) §4, §5 and §9.

| Part of the circuit | Keep |
|---|---|
| Each input | 100 Ω (`RN1` to `RN3`), ESD array (`D5` to `D7`), choke (`FL1` to `FL6`) |
| Each pair | 4.7 nF C0G across the inputs (`C3` to `C8`), never X7R, none to `AGND` |
| DRL path | `R5` (100 Ω), `D8`, `FL7`, `C2` (4.7 nF C0G) to `AGND`, `R6` (220 kΩ) to `IN8N` |
| Bias loop | `R8` (1 MΩ) parallel to `C78` (1.5 nF), `BIASIN` on `BIASOUT`, `BIASREF` on `AGND` |
| Reference and straps | internal 4.5 V, `C9` 100 µF tantalum on `VCAP1`, `CLKSEL` high, `RESV1` on `DGND` |

**Fix:** the arrays swap the two inputs of channels 2, 4 and 6, so their raw signal has the opposite
sign ([`h03`](h03_emg_frontend.md) §2).

### 11.3 MCU

- The buttons can be reached on the stack. The BOOTSEL and flash select net has `R51` (10 kΩ) to
  `+3V3D`.
- `J_SWD1` has `DGND` on pin 1, SWCLK on pin 2 and SWDIO on pin 3. The Debug Probe cable has another
  order ([`h08`](h08_rp2350_flashing.md) §2). It carries no power.
- The crystal `Y1` (ABM8-272-T3, 12 MHz) has 15 pF capacitors (`C41`, `C42`) and `R53` (1 kΩ) in
  series with XOUT.
- All decoupling capacitors sit around the RP2350A on the bottom side. Its exposed pad has four vias.
- The USB pair stays away from the analog part.

### 11.4 IMU and trigger

- All three IMU connectors have `AGND` on pin 7 for a cable shield.
- `U_MUX1` is a PCA9546APW (the schematic says TCA9546APW). The head IMU is on its channel 0.
- The reset of `U_MUX1` is on GPIO23 and held high by `R47` (10 kΩ). The firmware does not drive it.
- Check the trigger polarity with a scope at `TP_TRIG1` against `TP_CSI1` and `TP_CSI2`
  ([`h06`](h06_synchronization.md) §3.5).

### 11.5 Mechanical

- Outline, socket and mounting holes are at the HAT+ positions (§2), with copper kept away from the
  holes.
- With an M.2 HAT+ in the stack, the pins must reach through it into `J1`.
- When fully stacked, `i2cdetect -y 0` shows a stable `50`, the address of the ID memory.

<a id="1151-stacking-pins-below-j1"></a>

#### 11.5.1 Stacking pins (below J1)

The pins come from below the HAT. Do not solder a pin header onto `J1` (LCSC C6207203).

| Stack | Pins below `J1` |
|---|---|
| Pi 5, then JTS-MM | the Pi's own GPIO pins |
| Pi 5, M.2 HAT+, then JTS-MM | a 13.3 mm stacking extension instead of the flush header of the M.2 kit |

> [!TIP]
> Use an extension with **square** 0.025″ (0.64 mm) pins, for which the socket is made (for example
> Samtec TSW or MTSW).

The recordings used a BerryBase RPI-CGST-133 with thin rectangular pins (0.64 × 0.40 mm), which made
intermittent contact on the bench. The idle voltages looked normal, but `i2cdetect` found nothing
and `dmesg` showed `SDA stuck at low`. The [EEPROM page](h02_hat_plus_eeprom_flashing.md#4-troubleshooting)
helps to find such a fault.

### 11.6 Documentation

- The title block names board, revision, date and designer.
- Reference names, pin 1 marks and test pad names are on the silkscreen.
- The BOM has manufacturer part numbers.

## 12. Bring-up bench script

Bring up a new board in this order, so a fault shows up before it can damage the next part. **You
need** a loupe, a multimeter, a 5 V bench supply, the Debug Probe and a computer with the recorder
software. An oscilloscope and a function generator help with steps 9 and 13. The short commands such as `info` are text commands on the
serial port of the firmware ([how to open it](../../firmware/jtsmm/README.md#bench-verification)).

1. **Look** for solder bridges at the ADS1299, the RP2350A and the USB-C connector with a loupe.
2. **Measure** `TP_5VIN1` against `TP_DGND_PWR1`. Expect 1 kΩ or more, not 0 Ω.
3. **Power** the board from a bench supply, not yet on the Pi: +5 V on header pins 2 and 4, ground on
   pin 6, current limit 0.5 A. Check the polarity first, because the board has no reverse-polarity
   protection. The four power LEDs light. `TP_3V3D1` reads about 3.3 V and `TP_5VA1` about 5.0 V.
4. **Flash** the firmware with the Debug Probe, two contacts of its cable swapped
   ([`h08`](h08_rp2350_flashing.md)). `LED_HB1` blinks.
5. **Connect USB.** Within about 2 s the serial port `/dev/ttyACM0` appears.
6. **Send `info`.** It returns the version (`jtsmm <version>-prod`) and the last reset reason.
7. **Send `ads_regs` and `ads_status`.** The ID register reads 0x3E. If not, measure `TP_VREFP1`
   against `TP_AGND1` (about 4.5 V) and check the pulses at `TP_ADS_DRDY1`.
8. **Record the test signal**, after step 10. `jtsmm record` stops when an enabled IMU does not answer. Set `mcu.emg.test_signal.enabled: true`
   ([`s08`](../software/s08_runtime_configuration.md)) and make a short take with the command below.
   All six channels show a square wave of about ±1.9 mV at 1 Hz. Switch the setting off again.
9. **Check gain and noise.** Feed a known signal into one channel and compare the amplitude. With
   the inputs shorted, the noise is below 1 µV RMS.
10. **Connect the IMUs.** `selftest` and `imu_status` report each one. In `jtsmm view` the
    orientation follows the sensor smoothly.
11. **Write the ID memory** `U1` if you want to use it ([EEPROM page](h02_hat_plus_eeprom_flashing.md)).
12. **Move to the Pi.** Switch the supply off, put the HAT on the Pi 5 and repeat steps 6 to 10.
13. **Check the trigger.** Start it with `jtsmm trigger`. With the scope ground on `TP_DGND_TRIG1`,
    `TP_TRIG_PIO1` shows about 3.3 V and `TP_CSI1` about 1.8 V (1.1 V with an NPN cable). Then check
    rate and polarity as in [`h06`](h06_synchronization.md) §3.5.

The take of step 8:

```bash
jtsmm record --duration 10 --no-optical-track --no-use-experiment-plan --no-emg-check --port /dev/ttyACM0
```

The text command `trig_start` also starts the trigger. It uses the applied configuration, or 30 Hz
with 12 ms low time when none was applied.

**If a step fails,** do not go on to the next one.

| Step | Look here |
|---|---|
| 2, 3 | solder bridges, swapped supply wires, the pads of §6.1 |
| 4 | [`h08`](h08_rp2350_flashing.md#62-flash-to-the-hat) §6.2 |
| 5, 6 | [`op03`](../operations/op03_troubleshooting.md#1-boot--enumeration-issues) §1 |
| 7 to 9 | [`op03`](../operations/op03_troubleshooting.md#2-emg-quality-issues) §2 |
| 10 | [`op03`](../operations/op03_troubleshooting.md#3-imu-issues) §3 |
| 13 | [`op03`](../operations/op03_troubleshooting.md#4-camera-issues) §4 |

## See also

- [`h00` build guide](h00_build_guide.md)
- [`h07` power and grounding](h07_power_grounding_safety.md)
- [`h10` layout guide](h10_kicad_pcb_layout_guide.md)
- [KiCad project](../../hardware/jtsmm_hat/README.md)
- [`IMPROVEMENTS.md`](../../IMPROVEMENTS.md)

<!-- docs-reviewed: 2026-12-30 -->
