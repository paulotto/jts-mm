<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# h07 — Power, grounding and patient safety (design note)

This page explains how the HAT is powered, why it has two grounds, and what protects the
participant. Read it before you change the power sheet, the ground planes or the power setup of a
session. How each part is wired is in the [power walkthrough](h07_power_schematic_build_guide.md).

> [!WARNING]
> JTS-MM is a research instrument, not a medical device. It is not certified to IEC 60601-1, and
> the sEMG front end is not galvanically isolated. With electrodes on a participant, run the
> Raspberry Pi from the battery only and connect no mains-powered device to it (§3).

## At a glance

| Item | As built and used |
|------|-------------------|
| Supply in the recordings | USB-C power bank, then a 5 V / 5 A power module, then the Pi 5 |
| Supply on the bench | Raspberry Pi 27 W mains supply, never with a participant connected |
| HAT input | 5 V from pins 2 and 4 of the Pi header. The USB-C socket of the HAT carries data only |
| Rails on the HAT | 3.3 V digital (`+3V3D`), 5.0 V analog (`+5VA`), 1.1 V core of the RP2350A |
| Grounds | `AGND` (sEMG front end) and `DGND` (everything else), joined at one point |
| Patient current limit | 220 kΩ in the bias path, 100 Ω per signal input |
| HAT load | about 200 mA at 5 V (design estimate, not measured) |

## 1. Power tree

The HAT takes 5 V from the Raspberry Pi and makes two clean supplies from it, one for the digital
parts and one for the sEMG converter.

```text
Recordings:  power bank ──USB-C──► power module (5 V / 5 A) ──► Pi 5 USB-C
Bench only:  mains ──► Pi 27 W supply ────────────────────────► Pi 5 USB-C

Pi header pins 2, 4 ──► +5V_IN ──┬──► U_DLDO1 ──► +3V3D (3.3 V)
                                 │       ├──► RP2350A ──► core switcher, L2 ──► DVDD 1.1 V
                                 │       ├──► ADS1299 DVDD
                                 │       ├──► U_MUX1, U_CSI_1, U_TP_1, QSPI flash
                                 │       └──► pin 1 of the IMU connectors
                                 ├──► U_BOOST1 ──► +6.5V ──► U_ALDO1 ──► +5VA (5.0 V) ──► ADS1299 AVDD
                                 └──► LED_5VIN1, LED_USER1, LED_CAP1

Pi header pins 1, 17 ──► HAT_3V3 ──► ID EEPROM only
```

| Part | Product |
|------|---------|
| Power bank (`C-09`) | Hama High Power 150 W, 24000 mAh |
| Power module (`C-08`) | Geekworm TB-25, 5 V / 5 A |
| Bench supply (`C-02`) | Raspberry Pi 27 W USB-C, SC1112 |
| `U_DLDO1`, `U_BOOST1`, `U_ALDO1` | TPS73633, TPS61252, ADP7142 |

The power module does not tell the Pi that it can give 5 A. The installer therefore sets
`usb_max_current_enable=1` ([`s01`](../software/s01_pi5_software_stack.md)). The cameras get their
power from the Pi through the ribbon cables.

**Why the voltage goes up first and then down.** The sEMG converter resolves signals of a few
microvolts, so its supply must be quiet. A linear regulator (LDO) removes noise, but its output is
always lower than its input. It cannot make 5.0 V from the 5 V of the Pi.

A switching boost converter therefore first raises the voltage to about 6.45 V. The LDO `U_ALDO1` then makes a clean
5.0 V and removes most of the switching ripple. The remaining ripple was not measured (§6).

The ADS1299 needs 4.75 to 5.25 V at its analog supply (datasheet SBAS499 §7.3). Its 4.5 V reference
is made inside the chip ([`h03`](h03_emg_frontend.md) §9).

**Core supply of the RP2350A.** The microcontroller makes its own 1.1 V core voltage with a small
switching regulator and the inductor `L2`. Details are in the
[`h05` MCU sheet](h05_mcu_schematic_build_guide.md) §1.1.

### 1.1 Current budget (design estimate)

None of these currents was measured. They are estimates from the datasheets with margin.

| Load | Source | Typical | Max |
|------|--------|---------|-----|
| HAT total at 5 V | Pi header pins 2, 4 | about 200 mA | about 270 mA |
| `+3V3D` (RP2350A, ADS1299 DVDD, two IMUs, logic, LEDs) | `U_DLDO1` | 100 mA | 160 mA |
| `+5VA` (ADS1299 AVDD, one LED) | `U_ALDO1` | 35 mA | 65 mA |
| Camera trigger outputs | `+3V3D` | below 5 mA | 10 mA |
| NPN trigger cables | Pi header pins 1, 17, not the HAT | about 10 mA per camera | |

The HAT needs about 1.0 to 1.2 W, which is small against the 5 A supply of the Pi 5.

### 1.2 Infrared rings (not on the board)

The board does not supply infrared ring lights. The printed tags work under visible light. A ring
kit for retroreflective markers would need its own external 5 V supply, about 200 to 250 mA per
ring (estimate).

### 1.3 Power-up

All rails come up as soon as 5 V arrives, without sequencing. Four LEDs show the chain in this
order: `LED_5VIN1`, `LED_3V3D_OK1`, `LED_6V5D_PG1`, `LED_5VA_OK1`. What a dark LED means is in the
[walkthrough](h07_power_schematic_build_guide.md) Step 8.

The ADS1299 accepts its supplies in either order but must not be reset too early. The datasheet
(§11.1) asks for at least 128 ms and for VCAP1 (`C9`) above 1.1 V. The firmware waits 150 ms
([`h05`](h05_microcontroller_firmware.md) §3.4).

### 1.4 Decoupling

A decoupling capacitor sits next to a chip and delivers short current peaks, so they do not
disturb the supply of the other parts.

| Node | Capacitors | Return |
|------|------------|--------|
| `+5V_IN`, inputs of `U_DLDO1` and `U_BOOST1` | `C24`, `C29` 10 µF, `C25` 100 nF | `DGND` |
| `+3V3D` at `U_DLDO1` | `C26` 10 µF, `C27` 100 nF | `DGND` |
| Noise-reduction pin of `U_DLDO1` | `C28` 10 nF | `DGND` |
| `+6.5V`, boost output | `C30`, `C31` 22 µF | `DGND` |
| `+6.5V`, LDO input | `C34` 10 µF, `C35` 2.2 µF, `C33` 100 nF | `AGND` |
| `+5VA`, LDO output | `C36` 2.2 µF, `C37` 10 µF, `C38` 100 nF | `AGND` |
| IMU connectors | 100 nF and 1 µF per connector (`C53` to `C58`) | `DGND` |
| USB VBUS (powers nothing) | `C49` 100 nF, ESD array `U_USB_ESD1` | `DGND` |

The capacitors of the ADS1299 are in [`h03`](h03_emg_frontend.md) §9, those of the RP2350A in the
[`h05` MCU sheet](h05_mcu_schematic_build_guide.md).

## 2. Grounding discipline

**The problem.** All currents return to their source through the ground. The microcontroller, USB
and the boost converter switch large currents quickly. If these currents flowed through the ground
of the sEMG front end, they would shift its zero level and appear as noise.

**The idea.** The board keeps two grounds, `AGND` for the sensitive front end and `DGND` for
everything else. They meet at exactly one point, at the sEMG converter. The digital return currents
then have no path through the analog ground.

### 2.1 Ground domains

| Domain | What is on it |
|--------|---------------|
| `AGND` | ADS1299 AVSS with its VCAP, VREFP and supply capacitors, bias filter `C2`, ESD arrays `D5` to `D8`, `U_ALDO1` with `C33` to `C38`, pin 7 of the IMU connectors (shields), `TP_AGND1` |
| `DGND` | RP2350A, USB-C, `U_DLDO1`, `U_BOOST1` with `C30` and `C31`, trigger buffers, `U_MUX1`, panel LEDs, ADS1299 DGND, pin 2 of trigger and IMU connectors, ground pins of the Pi header |

The inner layer `In1.Cu` is split into an `AGND` plane under the analog extension and a `DGND`
plane under the rest. The outline is in [`h10`](h10_kicad_pcb_layout_guide.md) §3.2.

### 2.2 The star tie

The net tie `NT_GND_TIE1` is the only connection between `AGND` and `DGND` on the board. It sits
between pad 32 (AVSS) and pad 31 (DGND) of the ADS1299. A second tie would let part of the digital
current flow through `AGND`, so do not add one.

The tie controls noise. It is not a safety barrier.

### 2.3 Shield grounding

A cable shield catches interference and carries it to ground. Connect every shield to `AGND` at the
HAT end only and leave the far end open. A shield grounded at both ends forms a loop. The magnetic
field of the mains drives a 50 Hz current through this loop, which is large against the microvolt
sEMG signal.

| Cable | Shield at the HAT | Far end |
|-------|-------------------|---------|
| sEMG, three cables | drain wires joined to one wire, pin 7 of `J_IMU_DP1` | cut back and insulated ([`h03` cables](h03_emg_cable_assembly.md)) |
| IMU, two cables | braid on pin 7 of the plug | cut back ([`h04` cables](h04_imu_cable_assembly.md)) |
| Trigger cables, DRL lead | unshielded | |

The sEMG shields use the free IMU connector because the sEMG pin headers have no `AGND` pin.

> [!NOTE]
> Do not bond shields to `DGND`. In the IMU cables the signal return (pin 2) is `DGND` and the
> shield (pin 7) is `AGND`. This is intended. Shield current reaches `DGND` only through the star
> tie and stays out of the digital return.

### 2.4 Layout guidelines (ADS1299 SBAS499 §12.1 compliance)

| Rule of the datasheet | On the HAT |
|-----------------------|------------|
| Separate analog and digital sections | ADS1299, sEMG headers and `U_ALDO1` on the analog extension, all other active parts on the HAT core |
| Split ground joined at the converter | `NT_GND_TIE1` at the ADS1299, which sits on the boundary |
| Fill void areas | copper fills on all four layers ([`h10`](h10_kicad_pcb_layout_guide.md) §2) |
| Continuous return paths | rule for any change. No trace crosses the split away from the ADS1299 |
| Bypass capacitors at the pin | rule for any change. Same layer as the chip, no via in between |
| Differential C0G capacitor at the inputs | 4.7 nF per channel (`C3` to `C8`), after the chokes `FL1` to `FL6` |

## 3. Patient-safety analysis (research-grade, not certified)

**The question.** Which currents could reach the participant, and what limits them? Current can flow
if an electrode connects to a voltage source, in the worst case to mains through the supply of the
Pi.

The system touches the participant through:

- **12 sEMG electrodes**, two for each of the six channels. Each input has 100 Ω in series
  (`RN1` to `RN3`) and no further current limit.
- **1 bias (DRL) electrode** on the forehead, with `R6` (220 kΩ) in series.
- **Printed plastic parts** without electrical contact. These are the teeth attachment (PETG) that
  carries the jaw array, and the head array (both arrays PLA). The IMU breakouts sit inside the
  arrays and do not touch the skin.

The measures:

1. **Bias current limit.** The bias output of the ADS1299 stays within the 0 to 5 V of the analog
   rail. Through `R6` the current is therefore at most 5 V / 220 kΩ ≈ 23 µA DC (Ohm's law). This
   bound lies above the DC limit for normal condition and below the DC limit under a single
   fault (§3.1). The resistor alone therefore does not show compliance.
2. **Connectors.** Snaps at the electrode end, Dupont sockets on bare 2.54 mm pins at the HAT.
   **The HAT pins are not touch-proof. Plug and unplug the cables only with the system off, and
   never connect a cable end to anything but the HAT.**
3. **Battery supply during recordings (as built).** The Pi 5 runs from the power bank through the
   5 V / 5 A power module. No mains-powered device is connected while electrodes are on the
   participant. The mains supply is for the bench only. If a mains-tied peripheral must be connected
   during a session, put a USB isolator rated for the purpose between it and the Pi.
4. **No mains-powered equipment within reach of the participant.** The operator works on a separate
   laptop and reaches the Pi over Wi-Fi (SSH).

### 3.1 What this does not give us

- **No certification** for clinical use. No IEC 60601-1 test was done, and no leakage current was
  measured.
- **The HAT is not isolated.** On a mains supply, a fault in the supply (5 V shorted to mains) would
  reach the HAT and, through the electrode cables, the participant. `R6` limits only the bias path.
  The signal inputs have 100 Ω each. This is why the recordings ran from a battery.

For comparison, IEC 60601-1 limits patient leakage current and patient auxiliary current of type BF
applied parts as follows. These are reference values, not measured properties of JTS-MM.

| Condition | DC | AC |
|-----------|----|----|
| Normal condition | 10 µA | 100 µA |
| Single fault | 50 µA | 500 µA |

> [!WARNING]
> The system must not be used during electrosurgery, defibrillation or any other high-voltage
> procedure.

### 3.2 Recommended operator practices

The binding checklist for ethics files and operator training is
[`op04`](../operations/op04_emg_study_safety_sop.md).

- The operator laptop may be on mains, but it connects to the Pi only over Wi-Fi and does not touch
  the participant.
- The participant sits on a non-conductive chair. No conductive jewellery near the electrodes.
- Each session uses fresh single-use Ag/AgCl electrodes.

## 4. Path to a v2 medically-isolated variant

Not on revision 0.0.1. A board with medical-grade isolation would add:

1. An isolated 5 V to 5 V DC-DC converter between the Pi and the analog domain (for example CUI
   PDS1-S5-S5-S).
2. A digital isolator on the SPI lines between ADS1299 and RP2350A (for example ADuM3151).
3. An isolated USB link (ADuM3160) or an isolated UART instead of the plain USB link.
4. A larger bias resistor, 470 kΩ instead of 220 kΩ, which halves the bound of §3.

The parts and ratings would have to be chosen against IEC 60601-1. A rough estimate is 40 % more
board area, 30 EUR more parts and one week of firmware work.

## 5. Other noise sources handled in the layout

| Source | Measure |
|--------|---------|
| Switch nodes of the boost and the core switcher | small copper islands on `B.Cu` over `DGND` |
| Voltage drop between `U_ALDO1` and the ADS1299 | sense line `ALDO1_SENSE`, so the LDO regulates the voltage at the load |
| Reference noise | reference inside the ADS1299, 10 µF and 100 nF at VREFP, no long reference trace |
| USB supply current | VBUS powers nothing on the HAT |

The crystal and its load capacitors are in the [`h05` MCU sheet](h05_mcu_schematic_build_guide.md) §1.3.

## 6. Acceptance criteria (power and grounding)

Check the three supplies on every new board with a multimeter against `TP_DGND_PWR1`, before you
connect a cable or flash the firmware. When and how to power the board is in
[`h02`](h02_custom_hat_shield.md#12-bring-up-bench-script) §12.

| Test pad | Expected | If not |
|----------|----------|--------|
| `TP_5VIN1` | 4.8 to 5.2 V | check the supply and the header pins 2 and 4 |
| `TP_3V3D1` | 3.135 to 3.465 V | switch off, look for a short on `+3V3D` and check `U_DLDO1` |
| `TP_5VA1` | 4.75 to 5.25 V | look at `LED_6V5D_PG1`. If it is on, check `U_ALDO1` and `+5VA`, if off the boost converter |

The 1.1 V core has no test pad. It is fine when `LED_HB1` blinks, USB enumerates and the debug probe
connects.

The following targets were set for the design. Only the sEMG noise was measured on the bench.

| Target | Limit |
|--------|-------|
| Ripple on `+5VA`, 10 Hz to 100 MHz, scope AC-coupled | below 500 µVpp, no boost switching frequency visible |
| Ripple on `+3V3D` | below 5 mVpp |
| sEMG noise with shorted inputs | [`h03`](h03_emg_frontend.md) §13, measured median 0.5 µV on all six channels, no line peak ([table](../../hardware/bench/tables/emg_noise_channels.csv)) |
| sEMG spectrum with the DRL on 100 kΩ to `AGND` | no 50 Hz peak |
| Trigger pulse on `TP_TRIG1` | 3.0 to 3.3 V, fall time below 100 ns |

## 7. Operator-visible interlocks

The firmware rejects a trigger rate outside 1 to 200 Hz and a pulse that is not shorter than the
period. The check before a take blocks the recording on a bad electrode contact, unless you override
it. Nothing stops a running take when an electrode comes off or the clock fit is poor. Check both
before a session ([`h03`](h03_emg_frontend.md) §6, [`h06`](h06_synchronization.md)).

## See also

- [Power walkthrough](h07_power_schematic_build_guide.md)
- [`op04` safety procedure](../operations/op04_emg_study_safety_sop.md)
- [`h03` sEMG front end](h03_emg_frontend.md)
- [`h10` layout](h10_kicad_pcb_layout_guide.md)
- [`02` bill of materials](../02_components_bom.md)

<!-- docs-reviewed: 2026-12-30 -->
