<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# h02 — Custom HAT (design note)

The HAT is the only custom electronics of JTS-MM. This page describes board revision 0.0.1 as a
whole: what it does, its outline and layers, the floor plan, power, debug access, the trigger
region, the KiCad project, how it was built and how a new board is brought up. Each subsystem
has its own page: sEMG in [`h03`](h03_emg_frontend.md), IMUs in [`h04`](h04_imu_subsystem.md),
microcontroller and firmware in [`h05`](h05_microcontroller_firmware.md), synchronization in
[`h06`](h06_synchronization.md), power and patient safety in
[`h07`](h07_power_grounding_safety.md), flashing in [`h08`](h08_rp2350_flashing.md).

## At a glance

- **Board:** 100 × 56.5 mm, four layers, ENIG. The HAT+ core (65 × 56.5 mm) carries the Pi
  socket and the digital part, a 35 mm extension the sEMG front end.
- **Function:** six sEMG channels (ADS1299), two BNO085 IMUs on cables, the hardware trigger of
  two cameras, all stamped by one RP2350A and sent to the Raspberry Pi 5 over one USB link.
- **Power:** 5 V from the Pi header only, `+5VA` (boost and LDO) for the ADS1299, `+3V3D` (LDO)
  for the digital part (§6).
- **Stack:** Pi 5, active cooler, M.2 HAT+ with the NVMe drive, then this HAT on top. The socket
  `J1` takes the Pi's pins directly or through a 13.3 mm stacking extension (§11.5.1).
- **Not on the board:** a sync LED output, an isolated USB camera trigger, a BNC jack, infrared
  ring drivers, circular sEMG connectors, a shield can, galvanic isolation (§2.1, §7.1b).
- **Pins of all connectors:** the connector map of [`h00`](h00_build_guide.md#2-hat).

## 1. Goals

The HAT does four things:

1. Record six sEMG channels with an ADS1299, with in-band noise of about 1 µV RMS or less (bench
   median 0.5 µV,
   [`emg_noise_channels.csv`](../../hardware/bench/tables/emg_noise_channels.csv)).
2. Read two BNO085 IMUs on external boards over shielded cables.
3. Trigger two cameras from a PIO program of the RP2350A, so every frame has a known time on
   the microcontroller clock.
4. Send everything to the Pi 5 over one USB connection, binary records on a vendor bulk
   endpoint and text commands on a CDC serial port. Every record carries the 64-bit time stamp
   `t_master_us` ([`h06`](h06_synchronization.md)).

It does not:

- Power the cameras. They get their supply from the Pi over the CSI ribbon cable. The NPN
  trigger cables of the InnoMaker cameras take 3.3 V from pins 1 and 17 of the Pi header
  ([`h06` cables](h06_trigger_cable_assembly.md)).
- Drive infrared rings (the tags are printed, [`h01`](h01_camera_subsystem.md)), store data or
  use radio.
- Isolate the participant from the supply. The recordings ran from a power bank
  ([`h07`](h07_power_grounding_safety.md) §3 and §4, §5 here).

<a id="2-form-factor-and-mechanical-fit"></a>

## 2. Form factor and mechanical fit

- **Outline:** 100 × 56.5 mm. The HAT+ core (x = 0 to 65 mm) has the four 3.2 mm mounting holes
  (58 × 49 mm pitch) and the 2×20 socket at the HAT+ positions. The 35 mm extension
  (x = −35 to 0 mm) at the pin-1 end of the socket carries the sEMG front end and the electrode
  pin headers (§2.1). A 10 × 16 mm notch in the edge opposite the socket (x = 47.5 to 57.5 mm)
  leaves room for the Pi 5 connectors J3 and J4.
- **Socket:** `J1`, a Samtec HLE-120-02-L-DV-BE-A 2×20 bottom-entry socket on the top side. The
  pins of the board below enter from the bottom (§11.5.1).
- **Panel:** buttons `SW_RESET1` (RUN), `SW_BOOTSEL1`, `SW_USER1` (GPIO10), `SW_USER2`
  (GPIO11), and 13 LEDs (§6.1).
- **Connectors on the top side** (pins in [`h00`](h00_build_guide.md#2-hat)):
  - sEMG `J_EMG_P1`, `J_EMG_N1` (1×6 each) and `J_EMG_DRL1` (1×1), 2.54 mm pin headers, option 0
    of [`h03`](h03_emg_frontend.md) §10.2. On channels 2, 4 and 6 pin k of `J_EMG_P1` reaches the
    inverting input `INkN`, so their raw signal has the opposite sign (§11.2). ADS1299 channels 7
    and 8 have no patient connection.
  - IMU `J_IMU_MTA1` (I2C0), `J_IMU_CRA1` and `J_IMU_DP1` (both behind the I2C multiplexer
    `U_MUX1`), 7-pin JST-SH with pin 7 on `AGND`. Two IMUs are used. In the recordings pin 7 of
    the free `J_IMU_DP1` grounded the sEMG cable shields.
  - Trigger `J_TRIG_CSI1` and `J_TRIG_CSI2`, 2-pin JST-SH, pin 1 the divided trigger (about
    1.8 V), pin 2 `DGND` (§7).
  - USB-C `J_USB1` at the short edge (x = 65 mm), the data link to the Pi.
  - SWD `J_SWD1`, 3-pin JST-SH with a pin order other than the Debug Probe cable (§11.3).
- **Stack height:** with the M.2 HAT+ in between, the HAT sits about 14 mm above the Pi 5 board,
  enough for the active cooler.

```
        +--------------------------+
        |        Custom HAT        |   ← top
        | ADS1299 + RP2350A + IMU  |
        |  JSTs (BNO085 off-board) |
        +--------------------------+
        |     M.2 HAT+ + NVMe      |
        +--------------------------+
        |     Active Cooler        |
        +--------------------------+
        |       Raspberry Pi 5     |   ← bottom
        +--------------------------+
```

The top side carries the ADS1299 with its input network, all connectors, the I2C multiplexer,
the trigger buffers, the HAT ID EEPROM, all LEDs and buttons and the 14 test pads. The bottom side
carries the RP2350A with flash, crystal and `L2`, the three regulators with the boost inductor
`L1`, the transistor `Q1` of the capture LED, their passives and the EEPROM pads `GND1` and `WP1`.

The USB lines of the RP2350A run through `R35`/`R36` and the ESD array `U_USB_ESD1` to `J_USB1`.
`VBUS` of `J_USB1` reaches only `U_USB_ESD1` and `C49` and powers nothing
([`h05` walkthrough](h05_mcu_schematic_build_guide.md) §1.5).

<a id="21-connector-count-vs-board-area-rough-fit"></a>

### 2.1 Connector count vs. board area (rough fit)

Six differential channels and the driven right leg (DRL) need 13 patient contacts. On the HAT+
core the 2×20 socket keeps out about 51 × 35 mm and leaves a rim of 7 to 12 mm. The ADS1299 with
its filters needs about 25 × 20 mm, the RP2350A with flash and regulators about 18 × 15 mm,
USB-C, SWD and panel about 15 × 10 mm. The front end did not fit beside the other blocks, hence
the 35 mm extension away from the Pi's USB and Ethernet ports. The HAT+ specification fixes only
the holes and the socket position. The small IMU and trigger JSTs fit on the rim of the core.

The patient connector options of [`h03`](h03_emg_frontend.md) §10.2 and their space:

| Option | Connector | Space | On revision 0.0.1 |
|--------|-----------|-------|-------------------|
| **0** | 13 pin-header pins (`H-CON-01CY`) | about 33 mm in one row | yes |
| **A** | one shielded circular trunk (`H-CON-01T`) | one M12 hole | not on the board |
| **B** | four regional circular (`H-CON-01R`) | 4× M12, about 48 mm, split 2 + 2 over two edges | not on the board |
| **C** | seven per-channel circular (`H-CON-01C`) | 7× M12, needs an edge extension or two rows | not on the board |
| **F** | 13 touch-proof DIN jacks (`H-CON-01F`) | 130 to 156 mm in one row, does not fit | not on the board |

<a id="3-pcb-stack-up"></a>

## 3. PCB stack-up

Four layers, JLCPCB standard 1.6 mm FR4:

| Layer | Use |
|-------|-----|
| L1 (top, signal) | parts of the top side (§2), analog and digital signal tracks |
| L2 (inner, ground) | `AGND` under the extension (x < 0), `DGND` under the HAT+ core and the strip of the power LEDs. Joined only by the net tie `NT_GND_TIE1` on the top layer at `U_ADS1` pads 31/32 (star ground) |
| L3 (inner, power) | `+5VA` under the extension, `+3V3D` under the HAT+ core, a small zone of the 1.1 V core supply at the MCU. `+5V_IN` has no plane on this layer (tracks and a small zone on the bottom layer) |
| L4 (bottom, signal) | parts of the bottom side (§2), digital signal tracks (SPI, QSPI, GPIO) |

Tracks and drills as routed:

- Signal tracks are 0.2 mm (1153 of 1699 segments). The 105 segments of 0.15 mm are the USB
  D+/D− pair, `ADS_RESET`, `ADS_PWDN` and short stubs at the ADS1299 inputs and a few supply
  pads. Power, ground and HAT+ template tracks are 0.25 to 0.6 mm. The project's design-rule
  minimum is 0.15 mm. The `USB` net class says 0.2 mm with 0.4 mm gap, but USB Full Speed
  (12 Mbit/s) needs no controlled impedance.
- Minimum drill 0.3 mm. Vias are 0.55 / 0.3 mm for signals, 0.7 / 0.4 mm for power, ground and
  HAT+ template nets, 0.8 / 0.4 mm at the HAT+ template and on `+5V_IN`.
- The 12 MHz crystal tracks are on the bottom layer. `XIN` has about 12 mm of track, `XOUT`
  about 8 mm including the series resistor `R53`.

<a id="4-floor-plan"></a>

## 4. Floor plan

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

The analog part is the 35 mm extension with the ADS1299, about one third of the length. The
digital part is the HAT+ core. The ground layer (L2) is split along the same line (x ≈ 0) and
joined only at the net tie `NT_GND_TIE1` at the ADS1299 pads 31/32
([`h07`](h07_power_grounding_safety.md) §2.2). All return currents pass this one point, and
digital switching noise stays out of the analog ground.

The board has two switching regulators, both in the digital part on `DGND`. The boost converter
`U_BOOST1` (TPS61252, about 6.5 V) feeds the analog LDO, and only the LDO output `+5VA` crosses
into the analog part. The on-chip core regulator of the RP2350A switches through `L2` (3.3 µH)
at the MCU on the bottom side. The layout follows TI's recommended placement for the ADS1299
(SBAS499 §12.1, Figure 79). The point-by-point check is in
[`h07`](h07_power_grounding_safety.md) §2.4.

All panel parts are on the top side. The four power LEDs form a column at the top of the
extension (x ≈ −8.5 mm). The MCU and IMU LEDs share one column at x ≈ 15 mm, except `LED_HB1`
near `SW_USER2`. `SW_RESET1` and `SW_BOOTSEL1` sit next to the socket, `LED_TRIG1` in the trigger
region (§7.4).

## 5. Signal isolation strategy

The SPI bus between the ADS1299 and the RP2350A is not isolated. The HAT is powered by the Pi,
so there is no isolated domain to protect, and the ADS1299 reference design (SBAS499 Figure 75)
also uses non-isolated SPI with a star ground. Medical-grade isolation would need an isolated
DC-DC converter, SPI bridge and USB link ([`h07`](h07_power_grounding_safety.md) §4).

The board relies instead on the star ground tie, on common-mode chokes (`FL1` to `FL7`, Murata
DLW21) on every sEMG input and the DRL path, and on the DRL electrode driven by the ADS1299 bias
amplifier. During recordings the Pi ran from a power bank, with no mains-powered device
connected ([`h07`](h07_power_grounding_safety.md) §3).

## 6. Power

The power tree and current budget are in [`h07`](h07_power_grounding_safety.md). On the HAT:

- `+5V_IN` comes from Pi header pins 2 and 4. There is no reverse-polarity protection.
- `+5VA` (5.0 V) feeds ADS1299 AVDD only. The ADS1299 needs AVDD − AVSS = 4.75 to 5.25 V
  (SBAS499 §7.3), and an LDO cannot make 5 V from 5 V. So the boost converter `U_BOOST1`
  (TPS61252) makes about 6.5 V and the fixed LDO `U_ALDO1` (ADP7142AUJZ-5.0) regulates it to
  5.0 V. Its sense input (`ALDO1_SENSE`) connects to `+5VA` on the `emg` sheet.
- `+3V3D` (3.3 V) comes from the LDO `U_DLDO1` (TPS73633DBV, `EN` tied to `VIN`, 10 nF on `NR`).
  It feeds the RP2350A and its flash, the trigger buffers, the I2C multiplexer, the IMU
  connectors and ADS1299 DVDD.
- The RP2350A core (1.1 V, `DVDD`) comes from its on-chip switching regulator with `L2`. The
  ADS1299 makes its 4.5 V reference internally ([`h03`](h03_emg_frontend.md) §9).
- The draw is estimated at about 200 mA at 5 V (about 1 W, not measured), well within the
  budget of the Pi header.

<a id="61-debug-access-leds-vs-test-pads"></a>

### 6.1 Debug access: LEDs vs test pads

LEDs show at a glance that a rail is present, the firmware runs or the trigger toggles. Test
pads give numbers, also before any firmware runs. A multimeter measures voltages, an
oscilloscope timing, a logic analyzer the buses. The capture of the pads is in the
[`h07` walkthrough](h07_power_schematic_build_guide.md) Step 5, the
[trigger walkthrough](h06_trigger_io_schematic_build_guide.md) Step 2c and
[`h10`](h10_kicad_pcb_layout_guide.md) §6.

#### LED panel

| Ref | Sheet | Shows |
|-----|-------|-------|
| `LED_5VIN1`, `LED_3V3D_OK1`, `LED_6V5D_PG1`, `LED_5VA_OK1` | `power` | 5 V from the Pi, `+3V3D` present, boost power-good, `+5VA` present |
| `LED_HB1`, `LED_CAP1`, `LED_FAULT1`, `LED_EMG_LO1`, `LED_USER1` | `mcu` | heartbeat, sEMG streaming (`Q1` from GPIO24), fault, lead-off, programmable RGB (WS2812B-2020 on GPIO4) |
| `LED_TRIG1` | `trigger_io` | pulses on `TRIG_PIO` (GPIO13) |
| `LED_MTA1`, `LED_CRA1`, `LED_DP1` | `imu_connectors` | IMU activity (GPIO26 to GPIO28, set by the firmware) |

LEDs cannot show a rail voltage under load, the 4 kHz `ADS_DRDY` timing or the trigger level at
the camera.

#### Test pad map

All pads are `TestPoint:TestPoint_Pad_D1.0mm` (1.0 mm round, copper only) on the top side with
their reference on the silkscreen (catalog H-CON-05 in
[`04_component_catalog.md`](../04_component_catalog.md)). There are 14, not counting the HAT+
template pads `GND1` and `WP1` on the bottom. In the table the first five pads are on the
`trigger_io` sheet, the next four on `power`, the last five on `emg`. The `mcu` and
`imu_connectors` sheets have none.

| Ref | Net | Where | Other probe point |
|-----|-----|-------|-------------------|
| `TP_TRIG1` | buffered trigger (unnamed net) | after `R55` (50 Ω) |  |
| `TP_DGND_TRIG1` | `DGND` | scope ground of the trigger pads | Pi GND, `GND1` |
| `TP_CSI1` | camera 1 trigger (unnamed net) | after the divider, at `J_TRIG_CSI1` pin 1 | `J_TRIG_CSI1` pin 1, cable off |
| `TP_CSI2` | camera 2 trigger (unnamed net) | as `TP_CSI1` for camera 2 | `J_TRIG_CSI2` pin 1 |
| `TP_TRIG_PIO1` | `TRIG_PIO` | before the buffers | compare with `LED_TRIG1` and `TP_TRIG1` |
| `TP_5VIN1` | `+5V_IN` | after the input bulk capacitor | Pi header pins 2/4 against GND |
| `TP_3V3D1` | `+3V3D` | output of `U_DLDO1` | `J_IMU_MTA1` pin 1 against pin 2 |
| `TP_5VA1` | `+5VA` | output of `U_ALDO1` | rail side of `R31`, the resistor of `LED_5VA_OK1` |
| `TP_DGND_PWR1` | `DGND` | in the power cluster | `TP_DGND_TRIG1` |
| `TP_ADS_DRDY1` | `ADS_DRDY` | DRDY pin of the ADS1299 | text commands `selftest`, `ads_drdy_watch` |
| `TP_VREFP1` | VREFP pin (unnamed net) | at the ADS1299 |  |
| `TP_AGND1` | `AGND` | near the star tie |  |
| `TP_BIASOUT1` | `IN8N_BIASOUT` | DRL path after `R6`, not the raw `BIASOUT` pin | `R8`/`C78`, or pin 63 for the bias amplifier |
| `TP_VCAP1` | VCAP1 pin (unnamed net) | at the ADS1299 |  |

The IMU buses have no pads. Probe `IMU_MTA_SDA` and `IMU_MTA_SCL` (I2C0) at `J_IMU_MTA1` pins 3
and 4 and `IMU_MTA_INT` (GPIO16) at pin 5 with the cable off, the CRA and DP buses at the same
pins of `J_IMU_CRA1` and `J_IMU_DP1` (behind the multiplexer).

No pads on USB D+/D− (use `J_USB1`), on the patient inputs `INxP/N` (the pin headers serve), on
`VBUS`, or on the core supply `DVDD` of the RP2350A, where a stub would couple into the on-chip
regulator loop (`L2`, `C45`, `C66`). SWD goes through `J_SWD1`. The SPI bus is checked with the
text commands `ads_status` and `ads_regs` and with `TP_ADS_DRDY1`.

#### Physical placement

The four power pads sit in a row at the top edge of the extension (x ≈ −12 to −2 mm). The sEMG
pads are around the ADS1299, `TP_BIASOUT1` to its left, `TP_ADS_DRDY1` to its right (x ≈ 4 mm),
`TP_VREFP1`, `TP_VCAP1` and `TP_AGND1` below it. The trigger pads are in the trigger region
(x ≈ 51 to 56 mm, y ≈ 22 to 34 mm, positions in Step 2c of the
[trigger walkthrough](h06_trigger_io_schematic_build_guide.md)).

Scope ground for the trigger pads is `TP_DGND_TRIG1` (5.3 mm to `TP_TRIG_PIO1`, 5.7 mm to
`TP_CSI1`, 7.8 mm to `TP_CSI2`, 11.8 mm to `TP_TRIG1`), for the power pads `TP_DGND_PWR1` (9 to
12 mm). Use `TP_AGND1`, not `DGND`, as the return for `TP_VREFP1` and for analog ripple.

#### Signal integrity

Pads sit directly on the power rails. On slow digital nets (DRDY at 4 kHz, I2C, INT, trigger)
their stubs stay below 3 to 5 mm. The analog pads are in the analog part, away from the inputs.
With short stubs the pads cost board edge and silkscreen, not measurable signal quality.

## 7. Trigger I/O sheet (`trigger_io.kicad_sch`)

Optical tracking uses printed tags in visible light, so the HAT needs exact trigger timing and no
high-current infrared drivers. The circuit is described step by step in the
[trigger I/O walkthrough](h06_trigger_io_schematic_build_guide.md), the timing in
[`h06` synchronization](h06_synchronization.md) §3.

### 7.1 On revision 0.0.1

| Block | Parts | Notes |
|-------|-------|-------|
| Trigger source | GPIO13 `TRIG_PIO`, PIO program `trigger_gen` | 40 Hz with 12 ms low time in the recordings ([`h05`](h05_microcontroller_firmware.md) §1.1, §4.1) |
| Camera buffers | `U_CSI_1` (74LVC2G241), dividers `R57`/`R58` and `R59`/`R60` (1.5 kΩ / 1.8 kΩ) | about 1.8 V on pin 1 of `J_TRIG_CSI1` and `J_TRIG_CSI2`, pin 2 `DGND` |
| Scope buffer | `U_TP_1` (74LVC2G241), gate 2 through `R55` (50 Ω) to `TP_TRIG1` | gate 1 output (pin 6) not connected |
| Test pads | `TP_TRIG1`, `TP_DGND_TRIG1`, `TP_CSI1`, `TP_CSI2`, `TP_TRIG_PIO1` | §6.1 |
| Panel LED | `LED_TRIG1` (amber) with `R52` (470 Ω) on `TRIG_PIO` | |

The divided 1.8 V suits the Raspberry Pi Global Shutter Camera. The InnoMaker IMX296 cameras of
the recordings need 3.3 to 5 V on an optocoupler input, so their cables have an NPN switch fed
with 3.3 V from Pi header pins 1 and 17 ([`h06` cables](h06_trigger_cable_assembly.md)).

### 7.1b Options not on revision 0.0.1

A sync LED driver for webcams without trigger input (Track A,
[`h06`](h06_synchronization.md) §4), an isolated output for a USB camera (Arducam UC-599), a BNC
jack and ESD protection of the trigger connectors have no symbol or footprint on the board. They
are described in Step 4 of the [trigger I/O walkthrough](h06_trigger_io_schematic_build_guide.md).
The firmware toggles GPIO14 (`SYNC_LED_PIO`) for the sync LED, but the pin ends unconnected at
the port of the `mcu` sheet.

### 7.2 Not on the HAT

Infrared illumination is not part of the system. The board has no ring drivers (`RING_PWR`,
`RING_PWM`). Rings would add cost, heat and interference near the sEMG front end.

### 7.3 Schematic sheet checklist (`trigger_io`)

As built, and to keep on a new revision (full ERC list in Step 8 of the
[trigger walkthrough](h06_trigger_io_schematic_build_guide.md)):

- One series resistor and one divider per camera output (`R57`, `R59`), outputs never tied.
- `U_TP_1` pin 6 carries a no-connect flag.
- All trigger returns (`J_TRIG_CSI1/2` pin 2, cathode of `LED_TRIG1`) on `DGND`, none on `AGND`.
- The 1.5 kΩ series resistors are the only protection of the camera outputs. There is no ESD
  array.
- The silkscreen names `J_TRIG_CSI1`, `J_TRIG_CSI2`, `LED_TRIG1` and the five trigger pads.

### 7.4 Layout (trigger region, top layer)

- The buffers, dividers, JSTs and the five pads (§6.1) are on the top side at the short edge of
  the HAT+ core (x ≈ 49 to 62 mm, y ≈ 20 to 36 mm), between the USB-C connector and the HAT ID
  EEPROM. `LED_TRIG1` is there too.
- No trigger copper runs under the ADS1299.
- The trigger cables leave at the short edge opposite the electrode pin headers, about 90 mm
  away from the patient cables.

## 8. KiCad project layout

The KiCad project is in `hardware/jtsmm_hat/`:

```
hardware/jtsmm_hat/
├── jtsmm_hat.kicad_pro
├── jtsmm_hat.kicad_sch       # page 1, root (sheet symbols and wires only)
├── jtsmm_hat.kicad_pcb
├── fp-lib-table, sym-lib-table
├── libs/                     # project symbols and footprints (e.g. Samtec HAT+ socket)
├── sheets/
│   ├── hat_plus.kicad_sch    # page 2, Pi 40-pin socket and HAT ID EEPROM (template)
│   ├── power.kicad_sch       # page 3, +5V_IN → +5VA (TPS61252 + ADP7142) and +3V3D (h07)
│   ├── emg.kicad_sch         # page 4, ADS1299 and patient pin headers (h03)
│   ├── mcu.kicad_sch         # page 5, RP2350A and USB-C (h05)
│   ├── trigger_io.kicad_sch  # page 6, camera trigger (§7, h06)
│   └── imu_connectors.kicad_sch  # page 7, three 7-pin JST-SH and I2C multiplexer (h04)
├── eeprom/                   # HAT ID EEPROM settings and images (h02 EEPROM page)
├── audit/                    # footprint audit
├── plot/                     # board renders (top, bottom)
└── production/               # Gerber and drill archive, BOM, placement, netlist
```

The root sheet holds no parts, only the six sheet symbols and the wires of the shared nets
([`hat_plus` walkthrough](h02_hat_plus_schematic_build_guide.md) Part B).

Design references used when the schematic was drawn: TI ADS1299 data sheet (SBAS499) Figures 73
and 75, and the Couby OpenBCI KiCad project at
<https://github.com/Couby/OpenBCI_hardware_KiCAD> as a check of the sEMG input network. Early
notes also name Adafruit's open KiCad designs of BNO085 and RP2350 boards.

<a id="9-design-rule-check-drc-policy"></a>

## 9. Design rule check (DRC) policy

Before a board is ordered, the following should hold. A new revision is checked the same way.

- No DRC errors (electrical or footprint), no silkscreen on pads.
- Every signal track has a continuous return path on the ground layer.
- Zones connect to their pads solidly, as on revision 0.0.1. Thermal reliefs on `DGND` are
  acceptable for hand-soldered parts ([`h10`](h10_kicad_pcb_layout_guide.md) §6). The ADS1299
  TQFP-64 has no exposed pad.
- The USB-C connector keeps at least 0.3 mm from the board edge.
- ENIG finish (§10).

<a id="10-manufacturing"></a>

## 10. Manufacturing

Build record of revision 0.0.1:

- PCB: JLCPCB, four layers, ENIG, 1.6 mm FR4, no castellated edges.
- Assembly: JLCPCB placed every SMT part, including the ADS1299 (TQFP-64). Soldered by hand: the
  Pi socket `J1` and the sEMG pin headers `J_EMG_P1`, `J_EMG_N1`, `J_EMG_DRL1`
  ([`04_component_catalog.md`](../04_component_catalog.md) §5 and §6). On the board of the
  recordings a right-angle (90°) 2.54 mm pin header sits in each vertical footprint, so the
  pins point sideways and the cables leave flat.
- Production files: [`hardware/jtsmm_hat/production/`](../../hardware/jtsmm_hat/production/)
  (Gerber and drill archive, BOM, placement, netlist).
- Bring up the first assembled board with §12 before the others are powered.

<a id="11-design-review-checklist"></a>

## 11. Design-review checklist

Revision 0.0.1 was built and used for all recordings. This section records it per area, so a
new revision can be checked against it. Changes planned for the next revision are listed in
[`IMPROVEMENTS.md`](../../IMPROVEMENTS.md#hat-next-board-revision) and are not repeated here.

### 11.1 Power and grounding

- Regulator capacitors as in the [`h07` walkthrough](h07_power_schematic_build_guide.md). On the
  board the nearest capacitor of each regulator pin is 1.4 to 1.9 mm away (pad centre to pad
  centre). Only the boost output capacitors `C30`/`C31` (2× 22 µF) are about 7 mm from VOUT.
- Before the ADS1299 is enabled, AVDD − AVSS measures 4.75 to 5.25 V and AVDD − DVDD stays within
  −2.1 to +3.6 V (SBAS499 §7.3).
- Both switching regulators sit in the digital part on `DGND` (§4).
- `+5V_IN` comes straight from header pins 2/4. There is no reverse-polarity protection.
- `AGND` and `DGND` meet only at `NT_GND_TIE1` (`Device:NetTie_2`, `emg` sheet, `U_ADS1` pads
  32/31). No fast digital track runs under the analog ground. The outer layers carry local
  zones, no full ground pour, and each ground zone is stitched to its own plane on `In1.Cu`
  ([`h10`](h10_kicad_pcb_layout_guide.md) §3.3). The ADS1299 bypass capacitors sit at their pins on the same
  layer, with no via in between (SBAS499 §12.1).

### 11.2 ADS1299 input network

The network is described in [`h03`](h03_emg_frontend.md) §4, §5 and §9. The points that a new
revision must keep or fix:

- Per input 100 Ω in the arrays `RN1` to `RN3` (CAY16-1000F4LF), 4.7 nF C0G across INxP–INxN
  (`C3` to `C8`, never X7R), ESD arrays `D5` to `D7` (TPD4E1B06), choke `FL1` to `FL6`. No
  common-mode capacitors to `AGND`.
- The arrays cross the inputs of channels 2, 4 and 6. Pin k of `J_EMG_P1` reaches `INkN`, so the
  raw signal of these channels has the opposite sign. The analyses use amplitudes, so the
  recordings are not affected. The fix is listed in [`IMPROVEMENTS.md`](../../IMPROVEMENTS.md).
- DRL path `J_EMG_DRL1`, `R5` (100 Ω), `D8`, `FL7`, `R6` (220 kΩ) to IN8N, with `C2` (4.7 nF C0G)
  to `AGND`. BIASINV to BIASOUT through `R8` (1 MΩ) ∥ `C78` (1.5 nF), BIASIN tied to BIASOUT,
  BIASREF to `AGND`. `TP_BIASOUT1` sits on the IN8N / DRL net.
- Internal 4.5 V reference. VCAP1 is the 100 µF tantalum `C9`. `CLKSEL` is pulled high (internal
  oscillator), `RESV1` goes straight to `DGND`.

### 11.3 MCU

- Buttons `SW_BOOTSEL1`, `SW_RESET1` (RUN), `SW_USER1` and `SW_USER2` are reachable on the stack
  ([`h05` walkthrough](h05_mcu_schematic_build_guide.md) Step 6). RUN has the internal pull-up,
  the BOOTSEL / flash CS net `R51` (10 kΩ) to `+3V3D`. The firmware debounces the user buttons.
- SWD on `J_SWD1`, a 3-pin JST-SH with pin 1 `DGND`, pin 2 SWCLK, pin 3 SWDIO, in another order
  than the Debug Probe cable ([`h08`](h08_rp2350_flashing.md) §2). The debug cable carries no power. The board needs 5 V from
  the header. There is no 2×5 ARM header, and the Debug Probe does not need one
  ([`h08`](h08_rp2350_flashing.md) §4.3).
- Crystal `Y1` (ABM8-272-T3, 12 MHz) with 15 pF `C41`/`C42` and 1 kΩ `R53` in series with XOUT
  ([`h05` walkthrough](h05_mcu_schematic_build_guide.md) §1.3).
- RP2350A decoupling all on the bottom side around `U_MCU1`, with four vias in the exposed pad
  ([`h05` walkthrough](h05_mcu_schematic_build_guide.md) §1.1.2).
- USB D+ and D− routed as a pair away from the analog part.

### 11.4 IMU and trigger

- Three keyed 7-pin JST-SH connectors with pin 7 on `AGND`. Two carry IMUs. Pin 7 of the free
  `J_IMU_DP1` grounded the sEMG cable shields in the recordings.
- `U_MUX1` (PCA9546APW, symbol value TCA9546APW) is fitted. The CRA connector is reached through
  its channel 0. Its RESET is wired to GPIO23 and held high by `R47` (10 kΩ). The firmware does
  not drive GPIO23 ([`imu_connectors` walkthrough](h04_imu_schematic_build_guide.md) Step 8.4).
- Trigger parts as in §7.1. Polarity is checked with a scope at `TP_TRIG1` against
  `TP_CSI1`/`TP_CSI2` (§12 step 13, [`h06`](h06_synchronization.md) §3.5).

### 11.5 Mechanical

- Outline, socket and the four 3.2 mm non-plated mounting holes (58 × 49 mm pitch, with copper
  keep-out) as in §2, at the HAT+ positions.
- With the M.2 HAT+ in between, the pins below `J1` must reach through it (§11.5.1).
- Check the mate when fully stacked: `i2cdetect -y 0` shows a stable `50` at 0x50 (the HAT ID
  EEPROM), not only with flying leads.

<a id="1151-stacking-pins-below-j1"></a>

#### 11.5.1 Stacking pins (below J1)

`J1` is a Samtec HLE-120-02-L-DV-BE-A bottom-entry socket (LCSC C6207203). The male pins come
from below the HAT. Do not solder a pin header onto `J1`.

| Stack | Pins below `J1` |
|-------|-----------------|
| Pi 5, then JTS-MM | the Pi's own GPIO pins |
| Pi 5, M.2 HAT+, then JTS-MM | a 13.3 mm stacking extension on the Pi, instead of the flush header of the M.2 kit |

> **Use square pins.** The HLE socket is made for square 0.025″ (0.64 mm) posts. The recordings
> used a BerryBase RPI-CGST-133 extension with thin rectangular pins (0.64 × 0.40 mm). On the
> bench it made intermittent contact. A multimeter showed normal idle levels on pins 1, 27 and
> 28, but `i2cdetect` was empty and `dmesg` showed `SDA stuck at low`. Flying leads to the same
> nets worked. Use square posts (Samtec TSW / MTSW, or a stacking header made for square pins),
> or short jumpers on the critical nets until such pins are at hand.

### 11.6 Documentation

For each revision, the schematic title block names board, revision, date and designer. Reference
designators, pin 1 marks and test pad names are on the silkscreen, and the BOM in `production/`
has manufacturer part numbers. Each assembled board gets its HAT ID EEPROM `U1` programmed
([EEPROM page](h02_hat_plus_eeprom_flashing.md)).

## 12. Bring-up bench script

The order for a newly assembled board. Text commands go to the firmware's CDC serial port
([`firmware/jtsmm/`](../../firmware/jtsmm/README.md)), `jtsmm` commands run on the host.

1. Look for solder bridges on the ADS1299, USB-C and RP2350A with a loupe.
2. Measure `TP_5VIN1` to `TP_DGND_PWR1` with a multimeter. Expect 1 kΩ or more, not 0 Ω.
3. Apply 5 V from a bench supply to header pins 2/4, HAT not on the Pi yet (USB-C does not power
   the board). The power LEDs light (5V, 3V3, 6.5 V power-good, 5VA). `TP_3V3D1` reads about
   3.3 V, `TP_5VA1` about 5.0 V.
4. Connect the Debug Probe (GND, SWCLK, SWDIO only, first two contacts swapped, §11.3) and flash
   the firmware over SWD ([`h08`](h08_rp2350_flashing.md)). `LED_HB1` blinks.
5. Connect `J_USB1` to the host. Within about 2 s a CDC serial port (`/dev/ttyACM0`) and a
   vendor bulk interface appear.
6. In a terminal on `/dev/ttyACM0`, `info` returns the version (`jtsmm <version>-prod`) and the
   last reset reason.
7. `ads_regs` and `ads_status` show the ADS1299 registers (ID = 0x3E). If not, measure
   `TP_VREFP1` against `TP_AGND1` (about 4.5 V) and check DRDY at `TP_ADS_DRDY1` with a scope or
   with `ads_drdy_watch`.
8. Enable the internal test signal in the configuration (`mcu.emg.test_signal.enabled: true`,
   [`s08`](../software/s08_runtime_configuration.md)) and record a short take,
   `jtsmm record --duration 10 --no-optical-track --no-use-experiment-plan --no-emg-check --port /dev/ttyACM0`.
   The firmware sets `INT_CAL` in CONFIG2 and switches all channels to the internal square
   wave of ±(VREFP − VREFN) / 2400 ≈ ±1.9 mV at f_CLK / 2²¹ ≈ 1 Hz, seen on the six recorded
   channels.
9. With a function generator on one channel, check the gain (gain × Vin against count × LSB),
   and with the input shorted the noise floor (below 1 µV RMS).
10. Connect the IMUs. `selftest` (which also probes the IMUs) and `imu_status` report each slot.
    In `jtsmm view` the orientation follows a rotated sensor smoothly.
11. If `U1` was not programmed by the assembler, flash the HAT ID EEPROM
    ([EEPROM page](h02_hat_plus_eeprom_flashing.md)).
12. Power down, put the HAT on the Pi 5 and repeat steps 6 to 10 on the Pi.
13. Start the trigger with `jtsmm trigger` or `trig_start`. A bare `trig_start` uses the applied
    configuration (40 Hz, 12 ms low with the template
    [`jtsmm.yaml`](../../software/jtsmm/etc/jtsmm.yaml)), or the firmware boot preset of
    30 Hz / 12 ms when none was applied. On the scope (ground `TP_DGND_TRIG1`), `TP_TRIG_PIO1`
    shows about 3.3 V, `TP_CSI1` about 1.8 V (1.1 V with the NPN cable). Check rate, polarity
    and `trigger_mode` as in [`h06`](h06_synchronization.md) §3.5.

If a step fails, [`op03`](../operations/op03_troubleshooting.md) has the usual remedies.

## See also

[`hat_plus` walkthrough](h02_hat_plus_schematic_build_guide.md),
[HAT ID EEPROM](h02_hat_plus_eeprom_flashing.md), [`h00` build guide](h00_build_guide.md),
[trigger I/O walkthrough](h06_trigger_io_schematic_build_guide.md),
[`h07` power and grounding](h07_power_grounding_safety.md),
[`h10` layout guide](h10_kicad_pcb_layout_guide.md),
[schematic conventions](_schematic_build_guide_conventions.md),
[`hardware/jtsmm_hat/`](../../hardware/jtsmm_hat/README.md),
[`IMPROVEMENTS.md`](../../IMPROVEMENTS.md).

<!-- docs-reviewed: 2026-12-17 -->
