<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# h03 — sEMG front end (design note)

The front end is the part of the board that turns the tiny voltages of the chewing muscles into
numbers. This page explains how it works, why it is built this way and which settings the recordings
used. Read it before you change the input circuit, the bias electrode or the converter settings. To
build the cables, see [`h03` cables](h03_emg_cable_assembly.md).

## At a glance

| Item | As built and as recorded |
|---|---|
| Converter | TI ADS1299, 8 channels, 24 bit, internal 4.5 V reference |
| Channels | CH1 to CH6 muscles, CH7 off, CH8 drives the bias electrode |
| Rate and gain | 4000 samples per second, gain 6 |
| Input circuit | 100 Ω, ESD protection, choke and 4.7 nF per pair |
| Lost electrodes | detected during the recording with a 6 nA direct current |
| Mains removal | only in software, the stored data are raw |
| Noise of the board | about 0.5 µV RMS per channel |

[`s08`](../software/s08_runtime_configuration.md) explains the settings (block `mcu.emg`).

> [!WARNING]
> On this board revision the inputs of **channels 2, 4 and 6 are swapped**. Their raw signal has the
> opposite sign (§2). This does not interfere with the processing of the EMG signal, because the envelope,
> the onsets and the spectrum do not depend on the sign. It matters only when you compare the raw
> waveforms of two channels.

## The idea

The question is how strongly a muscle is active at each moment. An active muscle produces a voltage of
about 10 µV to 1.5 mV on the skin above it, mostly between 20 and 450 Hz. The mains wiring of a room
puts a 50 Hz voltage on the whole body that can be far larger.

Three ideas make the small signal visible.

1. **Measure a difference.** Each muscle has two electrodes. The mains voltage is almost the same at
   both, so it cancels when the amplifier subtracts one from the other. The muscle signal differs
   between them and stays. The voltage that both share is called the common-mode voltage.
2. **Push the body voltage down.** A further electrode on the forehead feeds the common-mode voltage
   back into the body with the opposite sign. This is the bias electrode, by tradition called the
   driven right leg (DRL).
3. **Keep both sides equal.** Subtraction works only if both paths treat the signal alike. Unequal
   electrode contacts or parts turn a part of the common voltage into a false signal.

The remaining mains tone is removed in software. The measurement fails when an electrode is loose. It
also cannot tell a muscle from its neighbour (crosstalk). The
[theory page](../05_theory.md#6-muscle-signals) explains how the signal becomes muscle activity.

## 1. ADS1299 in one paragraph

The ADS1299 is made for small body signals and contains almost the whole front end. It has eight
amplifiers with adjustable gain and eight 24-bit converters that sample at the same instant. It also
has the bias amplifier, a voltage reference, the detection of lost electrodes and an SPI interface.
The chip runs on 5 V analog (0 to 5 V, no negative rail) and 3.3 V digital. TI specifies it at exactly
this operating point, so the data sheet values (SBAS499) apply directly.

## 2. Channel assignments

| Channel | Use | Setting (`CHnSET`) |
|---|---|---|
| CH1, CH2 | masseter right, temporalis right | gain 6 (`0x30`) |
| CH3, CH4 | digastric right, digastric left | gain 6 (`0x30`) |
| CH5, CH6 | masseter left, temporalis left | gain 6 (`0x30`) |
| CH7 | not connected | off (`0x81`) |
| CH8 | bias electrode on `IN8N` | bias drive (`0x67`), off (`0x81`) without it |

The montage is defined in [`an03`](../analysis/an03_emg_processing.md#1-montage) §1. Sessions recorded
before 2026-11-03 stored CH3 and CH4 with swapped names, and the software corrects this when it reads
them. The electrode placement is in [`op02`](../operations/op02_subject_preparation.md) §3.

**Pin map and the swapped channels.** `J_EMG_P1` was meant for the positive inputs and `J_EMG_N1` for
the negative ones. The resistor arrays swap them on the even channels.

| Channel (pin k) | `J_EMG_P1` reaches | `J_EMG_N1` reaches |
|---|---|---|
| CH1 | `IN1P` (16) | `IN1N` (15) |
| CH2, swapped | `IN2N` (13) | `IN2P` (14) |
| CH3 | `IN3P` (12) | `IN3N` (11) |
| CH4, swapped | `IN4N` (9) | `IN4P` (10) |
| CH5 | `IN5P` (8) | `IN5N` (7) |
| CH6, swapped | `IN6N` (5) | `IN6P` (6) |

`J_EMG_DRL1` reaches `IN8N` (1). The parts of each path are in the
[schematic walkthrough](h03_emg_schematic_build_guide.md#step-2--build-one-input-channel-then-array-it),
Step 2.

The chip records the voltage at `INxP` minus the voltage at `INxN`. The raw signal of CH2, CH4 and CH6
therefore has the opposite sign. No software flips it. The published analyses use the signal strength,
which does not depend on the sign.

The recordings do not document which electrode of a pair was on `J_EMG_P1`. The absolute sign of their
waveforms is therefore unknown on every channel. The next board revision fixes the wiring
([`IMPROVEMENTS.md`](../../IMPROVEMENTS.md)).

### 2.1 HAT connector and cables

Twelve wires for six channels and one for the bias electrode end on 13 header pins. The headers have no
ground pin, so the cable shields reach `AGND` through pin 7 of the free connector `J_IMU_DP1`
([`h03` cables](h03_emg_cable_assembly.md)).

## 3. PGA gain choice

The gain sets how much the signal is amplified before the converter. A high gain gives finer steps but
less room for slow voltage shifts. All recordings used gain 6, because movement of the jaw shifts the
electrode voltage far more than the muscle does.

The full scale is $\pm V_\mathrm{ref}/g$ and one step of the converter is

```math
\mathrm{LSB} = \frac{V_\mathrm{ref}}{g \cdot 2^{23}} .
```

Here $V_\mathrm{ref}$ = 4.5 V is the reference and $g$ the gain. The recorder converts the counts to µV
with this formula, so a clean signal looks the same at every gain.

| | Gain 6 (recordings) | Gain 24 |
|---|---|---|
| Full scale | ±0.75 V | ±187.5 mV |
| Room above the largest muscle signal (1.5 mV) | about 500 times | about 125 times |
| One step | 89.4 nV | 22.4 nV |

- **Headroom decides.** The electrode offset, drying gel and motion reach the amplifier in full, and
  shifts of up to a few hundred mV are plausible. At gain 24 they can push the amplifier to its limit,
  and the signal is lost.
- **Finer steps bring nothing.** The noise of the skin contact is several µV, far above one step at
  gain 6.

One gain applies to CH1 to CH6 (`mcu.emg.default_gain`, or `--gain` on the command line). CH8 always
uses gain 24.

<a id="4-input-network"></a>

## 4. Input protection and filter network

The parts between the header and the chip have two tasks. They protect the chip from static discharge,
and they stop radio signals that the converter would otherwise mix into the muscle band.

```text
J_EMG_P1 pin ──[100 Ω, RNx]──┬── choke FLx 1→2 ──┬──► ADS1299 INxP
                             D5..D7 (to AGND)     │
                                              4.7 nF C0G (C3..C8), across the pair
                             D5..D7 (to AGND)     │
J_EMG_N1 pin ──[100 Ω, RNx]──┴── choke FLx 4→3 ──┴──► ADS1299 INxN
```

(On CH2, CH4 and CH6 the two header pins swap, §2.)

| Part | Refs | Value | Role |
|---|---|---|---|
| Series resistors | `RN1` to `RN3`, `R5` (bias lead) | Bourns CAY16-1000F4LF, 4 × 100 Ω, 1 % | limit the discharge current |
| ESD arrays | `D5` to `D7`, `D8` (bias lead) | TPD4E1B06, 0.7 pF, at most 0.5 nA leakage | lead discharges to `AGND` |
| Common-mode chokes | `FL1` to `FL6`, `FL7` (bias lead) | Murata DLW21SN900SQ2L, 90 Ω at 100 MHz | block radio signals common to both wires |
| Filter capacitor | `C3` to `C8` | 4.7 nF C0G, 0603 (GRM1885C1H472JA01D) | removes high frequencies from the difference |

The two resistors $R$ and the capacitor $C$ form a low-pass filter with the corner frequency

```math
f_c = \frac{1}{2\pi \cdot 2R \cdot C} = \frac{1}{2\pi \cdot 200\ \Omega \cdot 4.7\ \mathrm{nF}} \approx 170\ \mathrm{kHz} .
```

This is far above the muscle signal and well below the 1.024 MHz at which the converter samples
internally.

**Why one capacitor across the pair.** Two capacitors to ground, one per wire, are never exactly equal.
Their difference would turn common-mode voltage into a false signal. One shared capacitor avoids this
(SBAS499 §10.2.2). It must be of the type C0G, whose capacitance does not change with the voltage.

### 4.1 Using resistor arrays

Both resistors of a pair sit in one array. They match better than two single resistors, and only
this match matters for the cancellation. C0G capacitor arrays end at about 1 nF, so the capacitors are
single parts.

### 4.2 OpenBCI Cyton input filter vs this design

The design follows the OpenBCI Cyton board, but with another filter. Do not mix the values of the two.

| | OpenBCI Cyton | This HAT |
|---|---|---|
| Series resistor | 2.2 kΩ per wire | 100 Ω per wire |
| Capacitor | 1 nF X7R from each wire to ground | 4.7 nF C0G across the pair |
| Corner | about 72 kHz per wire | about 170 kHz for the difference |
| Common-mode choke | no | yes |

### 4.3 Line frequency (50/60 Hz) vs RF CM

| Measure | Helps against |
|---|---|
| Difference of two electrodes | everything common to both |
| Bias electrode (§5) | the common voltage of the body, mainly 50 Hz |
| Equal parts in both wires | false signals from the common voltage |
| Chokes | radio signals (FM, Wi-Fi), not 50 Hz |
| Shielded twisted pairs | mains fields picked up by the cable |
| Software ([`s09`](../software/s09_mains_removal.md)) | the remaining mains tone and its multiples |

If mains noise dominates a recording, check in this order the bias electrode, the shield wire in
`J_IMU_DP1` and the contact of the electrodes (`jtsmm emg check`).

## 5. Bias-drive (DRL) circuit

The bias amplifier averages the signals of the six channels, inverts the result and drives it into the
body. The common voltage of the body then settles near the middle of the supply (2.5 V), where the
amplifiers work best. The loop needs a good contact at the bias electrode. When it is open, the common
voltage drifts and all channels become noisy at once.

The chip drives the electrode through channel 8 (SBAS499 §9.3.2.4, Fig. 33). The electrode sat on the
forehead in the recordings.

### 5.1 On-chip bias network

| Pin or register | On the board | Setting |
|---|---|---|
| `BIAS_SENSP`, `BIAS_SENSN` | registers | CH1 to CH6 feed the loop (`mcu.emg.bias.channels`), CH7 and CH8 never |
| `BIASREF` (60) | `AGND`, not used | the chip makes its own 2.5 V |
| `BIASIN` (62) | tied to `BIASOUT` | closes the loop |
| `BIASINV` (61) | `R8` 1 MΩ parallel to `C78` 1.5 nF C0G to `BIASOUT` | feedback, keeps the loop stable |
| `BIASOUT` (63) | `R8`, `C78` and `BIASIN` only | no capacitor to ground |

The firmware writes `CONFIG3 = 0xE0` (reference on), waits 150 ms, and switches the bias amplifier on
last with `CONFIG3 = 0xEC`.

> [!WARNING]
> Never use `CONFIG3 = 0xE4`. It would drive the body to the 0 V rail instead of 2.5 V
> (SBAS499C §10.1.3).

### 5.2 Patient DRL path → IN8N

```text
J_EMG_DRL1 ──[R5 100 Ω]──┬── FL7 1→2 ──┬──[R6 220 kΩ]──┬──► IN8N (pin 1)
                         D8 IO1        C2 4.7 nF C0G    TP_BIASOUT1
                         (to AGND)     to AGND
FL7 pins 3 and 4, D8 IO2 to IO4, IN8P (pin 2): not connected
```

The resistor `R6` limits the current into the body to about 23 µA (5 V / 220 kΩ). `CH8SET` routes the
bias drive to `IN8N` (MUX = 111). The test pad `TP_BIASOUT1` shows the driven body voltage. To measure
the bias amplifier itself, probe `R8` or `C78`.

### 5.3 CH7, optional bias readback (not implemented)

The chip could read the bias voltage back on CH7. The firmware does not support this and rejects
`bias.ch7_readback: true`.

## 6. Lead-off detection

The question is whether an electrode still touches the skin. The chip sends a tiny known current through
the electrode. With good contact the current causes only a small voltage. With a lost electrode the
voltage runs to the supply limit, and a comparator reports it.

**During a recording** the current is a constant 6 nA (`leadoff.current_na`). It adds only a constant
offset, which the later 20 Hz high-pass filter removes. When an electrode is lost, `LED_EMG_LO1` lights
and the viewer marks the channel. The result of every sample is stored in `/emg/leadoff_status`
([`s02`](../software/s02_data_pipeline.md) §8). `--no-leadoff` switches the detection off.

**Before a recording** `jtsmm emg check` measures the contact as an impedance. It sends an alternating
current of 31.2 Hz with the amplitude $I$ and reads the voltage $V$ of this tone,

```math
|Z| \approx \frac{V}{I} - 0.2\ \mathrm{k\Omega} .
```

$|Z|$ is the impedance of the electrode contact, and 0.2 kΩ is the share of the two series resistors.
The tone lies inside the muscle band, so it must never run during a recording. The configuration check
flags this combination. Only 6 and 24 nA are allowed on the skin. The µA settings of the chip would
overload the amplifier.

**The bias electrode cannot be checked reliably.** During a recording the amplifier drives it, so it
always looks connected. `jtsmm emg check` runs a short extra test with the bias drive off
(`leadoff.probe_drl`), but it does not recognize every open electrode. Check the bias electrode by eye
as well. The viewer shows its contact as n/a.

## 7. Sample rate and filtering

A converter must sample much faster than the signal changes, and everything above half the sampling rate
must be removed first. The chip does both. It samples internally at 1.024 MHz and averages down with a
sinc³ filter, which weakens high frequencies.

| Rate | `CONFIG1` | Loss at 500 Hz | Use |
|---|---|---|---|
| 4000 samples per second | `0x92` | 0.7 dB | default, all recordings |
| 2000 samples per second | `0x93` | 2.7 dB | possible |
| 1000, 500, 250 samples per second | `0x94`, `0x95`, `0x96` | | 250 is used by `jtsmm emg check` |

At 4000 samples per second the filter hardly touches the muscle band, which is why this rate was chosen.
The firmware does not support 8000 and 16000.

**The stored data are the raw samples.** The live viewer filters a copy
([`s04`](../software/s04_emg_signal_processing.md)). The analysis fits and subtracts the mains tone and
then keeps 20 to 450 Hz ([`an03`](../analysis/an03_emg_processing.md)). Neither uses a notch filter.

## 8. SPI interface

The microcontroller reads the converter over SPI. The full pin map is in
[`h05`](h05_microcontroller_firmware.md) §1.1.

| Signal | RP2350A | On the board |
|---|---|---|
| SCLK | GPIO2 | `R19` 22 Ω in series |
| DIN (MOSI) | GPIO3 | `R20` 22 Ω in series |
| DOUT (MISO) | GPIO0 | `R18` 22 Ω in series |
| /CS | GPIO5 | `R61` 22 Ω in series, pull-up `R21` 10 kΩ |
| /DRDY | GPIO6 | test pad `TP_ADS_DRDY1` |
| /RESET | GPIO7 | pull-up `R22` 10 kΩ |
| /PWDN | GPIO8 | pull-up `R23` 10 kΩ |
| START | GPIO9 | |

SPI mode 1, registers at 500 kHz, data at 4 MHz. Each falling edge of /DRDY marks a new sample. The
firmware polls this line and stamps the moment at which it sees the edge with the master clock. Reading
one sample takes about 56 µs of the 250 µs between two samples ([`h06`](h06_synchronization.md)).

## 9. Power and reference

| Supply | Value | Source |
|---|---|---|
| AVDD | 5.0 V, allowed 4.75 to 5.25 V | `+5VA`, a quiet regulator of its own ([`h07`](h07_power_grounding_safety.md) §1) |
| DVDD | 3.3 V | `+3V3D` |
| Reference | 4.5 V | inside the chip (`CONFIG3.PD_REFBUF = 1`), `VREFN` on `AGND` |
| Ground | one connection of `AGND` and `DGND` | `NT_GND_TIE1` at the chip |

Every supply pin has a capacitor close to it that delivers short current pulses.

| Pins | Parts | Value |
|---|---|---|
| AVDD 19, 21, 22, 56, 59, AVDD1 54 | `C18`, `C19`, `C74` to `C77` | 1 µF each, plus `C17` 10 µF and `C14` 100 nF |
| DVDD 48, 50 | `C21`, `C79` | 1 µF each, plus `C20` 10 µF and `C22` 100 nF |
| VREFP 24 | `C16`, `C13` | 10 µF and 100 nF |
| VCAP1 28 | `C9` | 100 µF tantalum (T491B107K010AT) |
| VCAP2 30 | `C10` | 1 µF |
| VCAP3 55 | `C11`, `C12` | 1 µF and 100 nF |
| VCAP4 26 | `C15` | 1 µF |

`C9` is tantalum on purpose. Large ceramic capacitors turn vibration into noise (SBAS499 §11).

The fixed pins (straps) are in the
[schematic walkthrough](h03_emg_schematic_build_guide.md#1f-control--spi--hierarchical-labels), Step 1f.

**Power-up.** The chip needs at least 128 ms before its first reset, and `VCAP1` must have passed 1.1 V.
The firmware waits 150 ms, resets the chip, switches the reference on, waits again and writes the
settings ([`h05`](h05_microcontroller_firmware.md) §3.4).

### 9.1 Bench test pads

Five pads sit around the chip ([map](h02_custom_hat_shield.md#61-debug-access-leds-vs-test-pads)).
`TP_ADS_DRDY1` shows pulses at 4 kHz while streaming. `TP_VREFP1` reads about 4.5 V against
`TP_AGND1`, the ground for all analog measurements. `TP_BIASOUT1` shows the driven body voltage and
`TP_VCAP1` the ramp of `VCAP1` at power-up.

## 10. Electrode and patient-cable details

The recordings used pre-gelled Ag/AgCl snap electrodes (Ambu BlueSensor P-00-S, single use) and three
Belden 8723 cables of 1.5 m, each with two shielded twisted pairs. How to make them is on the
[cable page](h03_emg_cable_assembly.md).

### 10.1 Cable parasitics, length budget, and cable type

Cable length does not limit the muscle signal. A wire has a capacitance to its shield, about 80 pF per
metre, so 1.5 m give about 120 pF. Together with the 100 Ω resistor this filters only above 13 MHz (a
design estimate). What limits a cable in practice is mains pickup on the unshielded ends and movement.

| Segment | Guideline |
|---|---|
| Shielded cable | 1.2 to 1.5 m, up to 2 m without new checks |
| Unshielded ends at the electrodes | 5 to 10 cm |
| Longer or other cable | measure its capacitance and repeat the noise check (§13) |

Each channel needs its own shielded twisted pair. A cable with only one overall shield (for example
Belden 9506) does not meet this.

### 10.2 Patient harness and HAT connector architectures

The design study compared five ways to connect the 13 wires. The board has the pin headers of option 0,
and the recordings used them with shielded cables grouped as in option B. Codes are from the
[catalog](../04_component_catalog.md).

| Option | Connector on the HAT | Cables | Status |
|---|---|---|---|
| 0, pin headers | 13 pins, 2.54 mm (`H-CON-01CY`) | snap leads (`E-02CY`) or shielded cables | **on the board** |
| A, one trunk | one 14-pin circular (`H-CON-01T`) | one cable with a breakout (`E-02T`) | not built |
| B, by region | three 4-pin and one 2-pin circular (`H-CON-01R`) | three 2-channel cables and a DRL lead (`E-02R`) | grouping used |
| C, per channel | seven 2-pin circular (`H-CON-01C`) | six 2-snap cables and a DRL lead (`E-02C`) | not built |
| F, DIN jacks | 13 touch-proof DIN 42802 (`H-CON-01F`) | 13 shielded single leads (`E-02F`) | not built |

Muscles close together share a cable. Muscles of the two sides never do, and no cable crosses the face.

#### 10.2.0 Option 0, pin headers (H-CON-01CY / E-02CY)

`J_EMG_P1` and `J_EMG_N1` have six pins each and `J_EMG_DRL1` one (pin map in §2). The board of the
recordings has right-angle headers in the vertical footprints. The headers are not touch-proof, so use
them only for bench work and research ([`h07`](h07_power_grounding_safety.md) §3).

#### 10.2.1 Option A, single trunk (H-CON-01T / E-02T)

One 14-pin receptacle (LEMO `ECG.1B.314.CLN`), pins 1 to 12 for CH1 to CH6 (P, N), pin 13 DRL, shell on
`AGND`. Best shield, but a custom cable.

#### 10.2.2 Option B, regional cables (H-CON-01R / E-02R)

Three 4-pin receptacles (LEMO `ECG.1B.304.CLN`) for the channel pairs 1 and 2, 3 and 4, 5 and 6, in the
order P, N, P, N. One 2-pin receptacle for the DRL. Shells on `AGND`.

#### 10.2.3 Option C, one cable per channel (H-CON-01C / E-02C)

Seven 2-pin receptacles (LEMO `ECG.1B.302.CLN`). Ready-made snap cables exist, but seven connectors do
not fit on one board edge.

#### 10.2.4 Option F, DIN jacks (H-CON-01F / E-02F)

Thirteen touch-proof jacks, with the extension cable `E-03`. Too wide for one board edge.

## 11. Expected performance

The board itself adds almost no noise. The noise in a recording comes from skin, electrodes and cables.

| Condition (20 to 450 Hz, mains removed) | Noise RMS |
|---|---|
| Bench, all inputs shorted, four captures | about 0.5 µV (channel medians 0.5 to 0.55 µV) |
| On participants before the recordings | median about 11.8 µV |

Sources: [bench table](../../hardware/bench/tables/emg_noise_channels.csv) and
[`an01`](../analysis/an01_cohort_and_quality.md).

## 12. Component-level alternatives

None of these is on revision 0.0.1.

| Option | Trade-off |
|---|---|
| ADS1298 | similar converter, needs firmware changes |
| ADS131M08 | 32 000 samples per second, but no bias amplifier |
| INA333 with MCP3564 | cheaper, but no lead-off detection and no bias drive |
| Galvanic isolation | about 30 EUR more, needed for a medical-grade version ([`h07`](h07_power_grounding_safety.md) §4) |
| External 4.5 V reference (REF5045) | only with the internal reference off (`PD_REFBUF = 0`) |
| Capacitors from each wire to `AGND` | at most a tenth of the filter capacitor (SBAS499 §10.2.2) |

## 13. Validation on the bench

Repeat these checks after a change of the board or the firmware.

| Check | How | Expected |
|---|---|---|
| Self-test | `selftest` on the serial port ([`h05`](h05_microcontroller_firmware.md) §3.3) | ID register reads `0x3E` |
| Settings | the firmware reads every register back | no register named in the log |
| Test signal | `mcu.emg.test_signal.enabled` | square wave of ±1.875 mV at about 1 Hz on every channel |
| Noise | shorted inputs, `jtsmm emg check --no-impedance` ([`h00`](h00_build_guide.md) §5) | about 0.5 µV RMS |
| Impedance | known resistors instead of electrodes | see [`hardware/bench/tables/`](../../hardware/bench/tables/) |

Not measured were the crosstalk between channels, the effect of the bias electrode on the 50 Hz and the
exact ramp of `VCAP1`.

## 14. References

TI, ADS1299 data sheet (SBAS499C). [OpenBCI Cyton](https://docs.openbci.com/Cyton/CytonSpecs/).
[OpenBCI in KiCad](https://github.com/Couby/OpenBCI_hardware_KiCAD) by Couby.

## See also

- [`05` theory in plain words](../05_theory.md)
- [`h03` schematic walkthrough](h03_emg_schematic_build_guide.md)
- [`h03` cables](h03_emg_cable_assembly.md)
- [`h07` power and grounding](h07_power_grounding_safety.md)
- [`an03` sEMG analysis](../analysis/an03_emg_processing.md)

<!-- docs-reviewed: 2026-12-30 -->
