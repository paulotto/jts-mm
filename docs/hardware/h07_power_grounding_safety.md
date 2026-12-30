<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# h07 — Power, grounding and patient safety (design note)

How the HAT of board revision 0.0.1 is powered, how its grounds are split, and what protects
the participant. Read it before you change the power sheet, the ground planes or the power
setup of a session. The capture of the power sheet in KiCad is in the
[power walkthrough](h07_power_schematic_build_guide.md).

> **Warning.** JTS-MM is a research instrument, not a medical device. It is not certified to
> IEC 60601-1, and the sEMG front end is not galvanically isolated. With electrodes on a
> participant, run the Raspberry Pi from the battery only and connect no mains-powered device
> to it (§3).

## At a glance

| Item | As built and used |
|------|-------------------|
| Supply in the recordings | USB-C power bank (Hama High Power 150 W, 24000 mAh, BOM `C-09`) → Geekworm TB-25 power module, 5 V / 5 A (`C-08`) → Raspberry Pi 5 |
| Supply on the bench | Raspberry Pi 27 W USB-C supply SC1112 (`C-02`) from mains, never with a participant connected |
| HAT input | 5 V from pins 2 and 4 of the Pi header (`+5V_IN`). The USB-C socket `J_USB1` carries data only, its VBUS powers nothing |
| Rails on the HAT | `+3V3D` (3.3 V, `U_DLDO1` TPS73633), `+6.5V` (boost `U_BOOST1` TPS61252), `+5VA` (5.0 V, `U_ALDO1` ADP7142, fed from `+6.5V`), RP2350A core 1.1 V from its on-chip switcher with `L2` |
| Grounds | `AGND` (sEMG front end) and `DGND` (everything else), joined once by `NT_GND_TIE1` at the ADS1299 |
| Patient current limit | `R6` (220 kΩ) in the bias (DRL) path. 100 Ω per signal input (`RN1` to `RN3`) |
| HAT load | about 200 mA at 5 V (design estimate, not measured) |

<a id="1-power-tree"></a>

## 1. Power tree

```text
Recordings:  power bank C-09 ──USB-C──► power module C-08 (5 V / 5 A) ──► Pi 5 USB-C
Bench only:  mains ──► Pi 27 W supply SC1112 (C-02) ──────────────────► Pi 5 USB-C

Pi header pins 2, 4 ──► +5V_IN ──┬──► U_DLDO1 TPS73633 ──► +3V3D (3.3 V)
                                 │       ├──► RP2350A 3.3 V pins and VREG_VIN ──► on-chip buck ──► L2 3.3 µH ──► DVDD 1.1 V
                                 │       ├──► ADS1299 DVDD
                                 │       ├──► U_MUX1 (PCA9546APW), U_CSI_1, U_TP_1, QSPI flash
                                 │       └──► pin 1 of the IMU connectors (BNO085 breakouts)
                                 ├──► U_BOOST1 TPS61252 ──► +6.5V ──► U_ALDO1 ADP7142 ──► +5VA (5.0 V) ──► ADS1299 AVDD
                                 └──► LED_5VIN1, LED_USER1 (RGB), LED_CAP1 (via R27, switched by Q1)

Pi header pins 1, 17 ──► HAT_3V3 ──► ID EEPROM only
```

The battery path has no USB power delivery, so the Pi does not learn that the supply gives
5 A. The installer therefore sets `usb_max_current_enable=1`
([`s01`](../software/s01_pi5_software_stack.md)). The cameras get their power from the Pi over
the ribbon cables, not from the HAT. The NPN trigger cables of the InnoMaker cameras take 3.3 V
straight from Pi header pin 1 or 17, about 10 mA per camera
([`h06` cables](h06_trigger_cable_assembly.md)).

**Why boost, then LDO.** The ADS1299 needs AVDD − AVSS = 4.75 to 5.25 V (SBAS499 §7.3), and
its specifications hold at 5 V. A linear regulator cannot make 5.0 V from the 5 V of the
header. The boost `U_BOOST1` raises it to about 6.45 V (`R13` 787 kΩ, `R14` 180 kΩ,
V_FB = 1.2 V), and the low-noise LDO `U_ALDO1` makes `+5VA` from that. There is no LC filter
between the two. The boost output capacitors `C30` and `C31` (22 µF) return to `DGND`, the LDO
input capacitors `C33` to `C35` to `AGND`. The power-supply rejection of the LDO is what keeps
the switching ripple off `+5VA` (ripple not measured, §6). `+5VA` feeds AVDD only. The 4.5 V
reference comes from the internal reference buffer of the ADS1299, which the firmware enables
([`h03`](h03_emg_frontend.md) §9).

**RP2350A core supply.** The RP2350A makes its 1.1 V core voltage (DVDD) with an on-chip
switching regulator fed from `+3V3D`. It switches at `VREG_LX` into `L2` (3.3 µH). DVDD has
`C46`, `C66` (4.7 µF) and `C64`, `C65` (100 nF), `VREG_AVDD` is fed through `R39` (33 Ω) with
`C40` (4.7 µF). The switch node stays on the `DGND` side. Details in
[`h05` MCU sheet](h05_mcu_schematic_build_guide.md) §1.1.

### 1.1 Current budget (design estimate)

None of these currents was measured. They are datasheet-based estimates with margin.

| Load | Source | Typical | Max | Notes |
|------|--------|---------|-----|-------|
| **HAT total at 5 V** | Pi header pins 2, 4 | about 200 mA | about 270 mA | about 1.0 to 1.2 W, small against the 5 A supply of the Pi 5 |
| `+3V3D` | `U_DLDO1` | 100 mA | 160 mA | RP2350A with its core switcher, ADS1299 DVDD, two IMUs, mux, buffers, flash, LEDs |
| `+5VA` | `U_BOOST1` + `U_ALDO1` | 35 mA | 65 mA | ADS1299 AVDD and `LED_5VA_OK1` |
| Camera trigger outputs | `+3V3D` via `U_CSI_1` | below 5 mA | 10 mA | dividers `R57`/`R58` and `R59`/`R60` |
| NPN trigger cables | Pi header pins 1, 17 | about 10 mA per camera | | not drawn from the HAT |

### 1.2 Infrared rings (not on the board)

The board has no infrared ring driver and supplies no ring current. The printed tags work under
visible light. An infrared ring kit for retroreflective markers would need its own external
5 V supply, about 200 to 250 mA per ring (estimate). The other options are in §4.

### 1.3 Power-up

All rails come up as soon as 5 V arrives. The enable pins of the three regulators are tied to
their inputs, so there is no sequencing. Four panel LEDs on the `power` sheet show the chain
(`LED_5VIN1`, `LED_3V3D_OK1`, `LED_6V5D_PG1` on the power-good output of the boost,
`LED_5VA_OK1`), see [walkthrough](h07_power_schematic_build_guide.md) Step 8. Each rail has a
10 µF bulk capacitor (`C24` and `C29` on `+5V_IN`, `C26` on `+3V3D`, `C34` on `+6.5V`, `C37`
on `+5VA`).

The ADS1299 accepts AVDD and DVDD in either order. SBAS499 §11.1 asks for the first reset only
after t_POR = 2^18 clock periods (128 ms at 2.048 MHz) and once VCAP1 (`C9`, 100 µF tantalum)
is above 1.1 V. The firmware waits 150 ms after `PWDN` goes high before it pulses `RESET`
(`firmware/jtsmm/src/drivers/ads1299.c`). The sequence is described in
[`h05`](h05_microcontroller_firmware.md) §3.4.

### 1.4 Infrared ring driver (not on the board)

Not on revision 0.0.1, no footprint. See §1.2 and §4.

<a id="15-decoupling"></a>

### 1.5 Decoupling

Decoupling of the `power` sheet and of the other supply points on the HAT, as built:

| Node | Capacitors | Return |
|------|------------|--------|
| `+5V_IN`, inputs of `U_DLDO1` and `U_BOOST1` | `C24`, `C29` 10 µF, `C25` 100 nF | `DGND` |
| `+3V3D` at `U_DLDO1` | `C26` 10 µF, `C27` 100 nF | `DGND` |
| NR pin of `U_DLDO1` | `C28` 10 nF | `DGND` |
| `+6.5V`, boost output | `C30`, `C31` 22 µF | `DGND` |
| `+6.5V`, LDO input | `C34` 10 µF, `C35` 2.2 µF, `C33` 100 nF | `AGND` |
| `+5VA`, LDO output | `C36` 2.2 µF, `C37` 10 µF, `C38` 100 nF | `AGND` |
| IMU connectors | 100 nF + 1 µF per connector (`C53` to `C58`) | `DGND` |
| USB VBUS | `C49` 100 nF and `U_USB_ESD1` (USBLC6-2SC6), VBUS powers nothing | `DGND` |

The per-pin capacitors of the ADS1299 (1 µF at each supply pin, VCAP1 = 100 µF, VREFP 10 µF
+ 100 nF) are listed in [`h03`](h03_emg_frontend.md) §9, those of the RP2350A in
[`h05` MCU sheet](h05_mcu_schematic_build_guide.md). For any change keep the rule of SBAS499
§12.1. No via between a bypass capacitor and its pin, capacitor on the same layer as the IC,
as close as possible.

<a id="2-grounding-discipline"></a>

## 2. Grounding discipline

<a id="21-ground-domains"></a>

### 2.1 Ground domains

The board has two ground nets. The inner layer `In1.Cu` (L2) is split into an `AGND` plane
under the analog extension with the ADS1299 and a `DGND` plane under the HAT core. The
boundary is stepped. Its outline is in [`h10`](h10_kicad_pcb_layout_guide.md).

| Domain | What is on it |
|--------|---------------|
| `AGND` | ADS1299 AVSS pins and their decoupling, VCAP and VREFP capacitors, the DRL filter `C2`, the ESD arrays `D5` to `D8`, `U_ALDO1` with `C33` to `C38`, pin 7 of the three IMU connectors (cable shields), `TP_AGND1` |
| `DGND` | RP2350A with the return of its core switcher, USB-C ground and shell, `U_DLDO1`, `U_BOOST1` with `C30` and `C31`, trigger buffers and pin 2 of the trigger connectors, pin 2 of the IMU connectors, `U_MUX1`, all panel LED cathodes, the ground pins of the Pi header, the ADS1299 DGND pins |

The ground of the Pi (`GND_IN` on the `power` sheet) is `DGND`. There is no separate
`IMU_SHLD` net. Pin 7 of the IMU connectors is `AGND`.

<a id="22-the-star-tie"></a>

### 2.2 The star tie

A single KiCad net tie (`NT_GND_TIE1`, `Device:NetTie_2` on the `emg` sheet) connects `AGND`
and `DGND` at the ADS1299. On the PCB it sits between pad 32 (`AVSS`) and pad 31 (`RESV1`,
`DGND`), with short traces to those pads and vias into the `In1.Cu` planes. It is the only
connection between the two domains on the board. All ground pins of the Pi header are `DGND`.

The reason is the return current. Switching currents of the RP2350A, its core switcher, USB
and the boost flow in `DGND` back to their sources. With several ties, part of them would flow
through `AGND` and add noise to the sEMG reference. With one tie at the ADC their path is
known.

<a id="23-shield-grounding"></a>

### 2.3 Shield grounding

Cable shields go to `AGND` at the HAT end only. The far end stays open. A shield grounded at
both ends would form a ground loop that can drive 50 Hz current through the cable, which is
large against the microvolt sEMG signal.

- **sEMG cables.** The drain wires of the three Belden cables are joined to one wire. It ends
  in a 7-pin JST housing, position 7 only, plugged into `J_IMU_DP1`, the free IMU connector,
  because the sEMG pin headers have no `AGND` pin. At the electrode end the shields are cut
  back and insulated ([`h03` cables](h03_emg_cable_assembly.md)).
- **IMU cables.** The braid is on pin 7 of the 7-pin JST-SH plug, which is `AGND` on the HAT.
  It is not on pin 2 (`DGND`) ([`h04` cables](h04_imu_cable_assembly.md)).
- **Trigger cables and the DRL lead** are unshielded. The trigger connectors have no shield
  pin.

> **Do not bond shields to `DGND`.** The signal return of the IMU cables (pin 2) is `DGND`,
> their shield (pin 7) is `AGND`. This asymmetry is intended. Shield current reaches `DGND`
> only through the star tie and stays out of the digital return.

### 2.4 Layout guidelines (ADS1299 SBAS499 §12.1 compliance)

| SBAS499 §12.1 rule | On the HAT |
|--------------------|------------|
| **Separate analog and digital sections** | The analog extension holds the ADS1299 (top), the sEMG and DRL pin headers and `U_ALDO1` (bottom). The digital part holds the RP2350A and `L2` (bottom), `U_BOOST1` and `L1`, `U_DLDO1`, USB-C, the trigger and the IMU connectors |
| **Split ground joined at the ADC** | `In1.Cu` split into `AGND` and `DGND`, joined only by `NT_GND_TIE1` at the ADS1299 (§2.2). The ADS1299 sits on the boundary |
| **Fill void areas** | `F.Cu` has `AGND` and `+3V3D` fills. `B.Cu` has `DGND` and `AGND` fills and small islands for `+3V3D`, `+5VA`, `+5V_IN`, the boost switch node and the core supply of the RP2350A. `In2.Cu` carries `+3V3D`, `+5VA` and a DVDD island |
| **Continuous return paths** | Rule for any change. Route no trace across the split away from the ADS1299 |
| **Bypass capacitors at the pin, no via** | Rule for any change (§1.5) |
| **Differential C0G capacitor across the inputs** | 4.7 nF C0G per channel across INxP and INxN (`C3` to `C8`), after the common-mode chokes `FL1` to `FL6` ([`h03`](h03_emg_frontend.md) §4) |

Geometry in [`h02`](h02_custom_hat_shield.md) §3 and [`h10`](h10_kicad_pcb_layout_guide.md).

## 3. Patient-safety analysis (research-grade, not certified)

The system touches the participant through:

- 12 sEMG electrodes, two for each of the six channels. Each input has 100 Ω in series
  (`RN1` to `RN3`) and no further current limit.
- 1 bias (DRL) electrode on the forehead, with `R6` (220 kΩ) in series.
- The jaw array (mandibular tracking array, MTA) on the teeth and the head array (cranial
  reference array, CRA). Both are printed PETG parts without electrical contact. Their IMU
  breakouts sit inside the arrays and do not touch the skin.

Current can reach the participant if an electrode connects to a voltage source, in the worst
case to mains through the supply of the Pi. The measures:

1. **Bias current limit.** The bias output of the ADS1299 stays within the 0 to 5 V of the
   analog rail. Through `R6` the current is therefore at most 5 V / 220 kΩ ≈ 23 µA DC. This
   bound lies above the DC limit for normal condition and below the DC limit under a single
   fault (§3.1). The resistor alone therefore does not show compliance.
2. **Connectors.** Snaps at the electrode end, Dupont sockets on bare 2.54 mm pins at the HAT
   ([`h03` cables](h03_emg_cable_assembly.md)). **The HAT pins are not touch-proof. Plug and
   unplug the cables only with the system off, and never connect a cable end to anything but
   the HAT.**
3. **Battery supply during recordings (as built).** The Pi 5 runs from the power bank through
   the 5 V / 5 A power module. No mains-powered device is connected while electrodes are on the
   participant. The mains supply is for the bench only. If a mains-tied peripheral must be
   connected during a session, put a USB isolator rated for the purpose between it and the Pi.
4. **No mains-powered equipment within reach of the participant.** The operator works on a
   separate laptop and reaches the Pi over Wi-Fi (SSH) ([`op04`](../operations/op04_emg_study_safety_sop.md)).

### 3.1 What this does not give us

- No certification for clinical use. No IEC 60601-1 test was done, and no leakage current was
  measured.
- **The HAT is not isolated.** On a mains supply, a fault in the supply (5 V shorted to mains)
  would reach the HAT and, through the electrode cables, the participant. `R6` limits only the
  bias path. The signal inputs have 100 Ω each. This is why the recordings ran from a battery.
- For comparison, IEC 60601-1 limits patient leakage current and patient auxiliary current of
  type BF applied parts to 10 µA DC and 100 µA AC in normal condition, and to 50 µA DC and
  500 µA AC under a single fault. These are reference values, not measured properties of
  JTS-MM.
- **The system must not be used during electrosurgery, defibrillation or any other
  high-voltage procedure.**

### 3.2 Recommended operator practices

The checklist for ethics files and operator training is
[`op04`](../operations/op04_emg_study_safety_sop.md).

- The operator laptop may be on mains, but it connects to the Pi only over Wi-Fi and does
  not touch the participant ([`op04`](../operations/op04_emg_study_safety_sop.md) E1).
- The participant sits on a non-conductive chair. No conductive jewellery near the electrodes.
- Each session uses fresh single-use Ag/AgCl electrodes.

## 4. Path to a v2 medically-isolated variant

Not on revision 0.0.1. A future board that needs medical-grade isolation would add:

1. An isolated 5 V to 5 V DC-DC converter (for example CUI PDS1-S5-S5-S) between the Pi 5 V
   and the analog domain.
2. A digital isolator on the SPI lines between the ADS1299 and the RP2350A (for example
   ADuM3151).
3. An isolated USB link (ADuM3160) or an isolated UART instead of USB-CDC.
4. A larger bias series resistor, 470 kΩ instead of 220 kΩ, which halves the bound of §3.

A rough estimate of the cost is about 40 % more board area, about 30 EUR more parts and about one
week of firmware work. The parts and ratings would have to be chosen against IEC 60601-1.

Other blocks without a footprint on the board are an infrared ring driver (§1.2), a
sync LED driver and an isolated USB camera trigger
([trigger walkthrough](h06_trigger_io_schematic_build_guide.md) Step 4).

## 5. Layout-induced power problems we explicitly designed away

Besides the ground tie (§2.2) and the separation of the switchers (§2.4):

1. **Switch nodes.** The switch nodes of the boost and of the RP2350A core switcher are small
   `B.Cu` islands over `DGND`.
2. **LDO accuracy at the load.** The sense pin of `U_ALDO1` is routed as `ALDO1_SENSE` to
   `+5VA` at the ADS1299, so the LDO regulates the voltage at the load.
3. **Reference noise.** VREF is internal to the ADS1299. No external reference IC, no long
   reference traces. VREFP has 10 µF + 100 nF and the test pad `TP_VREFP1`.
4. **Crystal load.** `Y1` is the ABM8-272-T3 (12 MHz, C_L = 10 pF) with 15 pF C0G capacitors
   (`C41`, `C42`) and `R53` (1 kΩ, fitted) in series on `XOUT`. Another crystal needs its load
   capacitors recalculated ([`h05` MCU sheet](h05_mcu_schematic_build_guide.md) §1.3).
5. **USB VBUS.** VBUS powers nothing on the HAT. It sees only `C49` and the ESD array, so no
   supply current from the USB cable flows on the board.

## 6. Acceptance criteria (power and grounding)

Targets for bring-up. Only the sEMG noise was measured on the bench, the other lines are
checks without a recorded result.

- [ ] `TP_5VIN1` 4.8 to 5.2 V, `TP_3V3D1` 3.135 to 3.465 V, `TP_5VA1` 4.75 to 5.25 V
  (SBAS499 §7.3). The RP2350A core (1.1 V) has no test pad. It is fine when `LED_HB1` blinks,
  USB enumerates and SWD connects ([`h02`](h02_custom_hat_shield.md) §6.1).
- [ ] Ripple on `+5VA` below 500 µVpp from 10 Hz to 100 MHz (scope, AC-coupled), no boost
  switching frequency visible after the LDO. Ripple on `+3V3D` below 5 mVpp.
- [ ] Noise with the inputs shorted at the sEMG pin headers within the target of
  [`h03`](h03_emg_frontend.md) §13. Bench result of `jtsmm emg check`: median 0.5 µV on all
  six channels, no line peak
  ([`emg_noise_channels.csv`](../../hardware/bench/tables/emg_noise_channels.csv)).
- [ ] No 50 Hz peak in the sEMG spectrum with the DRL connected to a 100 kΩ resistor to `AGND`.
- [ ] Trigger pulse on `TP_TRIG1` 3.0 to 3.3 V, fall time below 100 ns
  ([trigger walkthrough](h06_trigger_io_schematic_build_guide.md) Step 2c).

## 7. Operator-visible interlocks

The firmware rejects a trigger configuration with a rate outside 1 to 200 Hz or a pulse width
not shorter than the period (`firmware/jtsmm/src/drivers/trigger_timing.c`). There is no
interlock on lead-off or on the quality of the clock fit. Check both before a session
([`h03`](h03_emg_frontend.md) §6, [`h06` synchronization](h06_synchronization.md)).

## See also

[Power walkthrough](h07_power_schematic_build_guide.md), [`h02` HAT design](h02_custom_hat_shield.md),
[`h03` sEMG front end](h03_emg_frontend.md), [`h05` MCU sheet](h05_mcu_schematic_build_guide.md),
[`h10` layout](h10_kicad_pcb_layout_guide.md), [`op04` safety SOP](../operations/op04_emg_study_safety_sop.md),
[`02` BOM](../02_components_bom.md).

<!-- docs-reviewed: 2026-12-17 -->
