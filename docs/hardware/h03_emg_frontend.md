<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# h03 — sEMG front end (design note)

How the surface EMG (sEMG) is amplified and digitized on the HAT, board revision 0.0.1, and
with which settings the recordings were made. Read it before you change the input network, the
bias drive or the ADS1299 registers. The KiCad sheet is explained in the
[schematic walkthrough](h03_emg_schematic_build_guide.md), the electrode cables in
[`h03` cables](h03_emg_cable_assembly.md).

Surface EMG of the masticatory muscles is about 10 µV to 1.5 mV, with most of its energy
between 20 and 450 Hz, while mains pickup at 50 Hz can be far larger. The front end follows the
OpenBCI Cyton idea, one TI ADS1299 with an active bias drive (driven right leg, DRL), on its own
board.

## At a glance

| Item | As built and as recorded |
|------|--------------------------|
| ADC | ADS1299 (`U_ADS1`), 8 channels, 24 bit, internal 4.5 V reference |
| Supplies | `+5VA` (AVDD, unipolar 0 to 5 V), `+3V3D` (DVDD) |
| Channels | CH1 to CH6 muscles, CH7 powered down, CH8 carries the DRL electrode on `IN8N` |
| Sampling, gain | 4000 samples/s, gain 6 on CH1 to CH6. Six channels are streamed and stored |
| Input network per leg | 100 Ω (resistor arrays `RN1` to `RN3`), ESD array, common-mode choke, 4.7 nF C0G across each pair |
| Patient connectors | pin headers `J_EMG_P1`, `J_EMG_N1` (1 × 6) and `J_EMG_DRL1` (1 × 1) |
| Polarity | **channels 2, 4 and 6 are crossed on the board** (§2), their raw signal has the opposite sign |
| Lead-off | DC comparators, 6 nA, on CH1 to CH6 during recording. The AC tone only in `jtsmm emg check` |
| Mains removal | in software only, the stored data are raw. The live viewer uses `mains_mode: track` ([`s09`](../software/s09_mains_removal.md)), the analysis a harmonic fit ([`an03`](../analysis/an03_emg_processing.md)) |
| Cables | three shielded 2-channel cables and a DRL lead, built by hand ([`h03` cables](h03_emg_cable_assembly.md)) |
| Bench noise | about 0.5 µV RMS per channel with shorted inputs (§11) |

The settings live in `mcu.emg` of [`software/jtsmm/etc/jtsmm.yaml`](../../software/jtsmm/etc/jtsmm.yaml)
and are explained in [`s08`](../software/s08_runtime_configuration.md).

## 1. ADS1299 in one paragraph

The ADS1299 is an 8-channel, 24-bit sigma-delta ADC for biopotentials. All channels sample at
the same instant. Each has its own programmable gain amplifier (PGA, gain 1, 2, 4, 6, 8, 12 or
24). The chip adds a bias amplifier for the DRL electrode, a 4.5 V reference, lead-off
detection, an internal oscillator (2.048 MHz) and an SPI interface with a data-ready pin
(`DRDY`).

The analog supply must be 4.75 to 5.25 V (SBAS499 §7.3). The board runs the chip unipolar,
AVDD = `+5VA`, AVSS = `AGND` = 0 V, DVDD = `+3V3D`. The internal reference is used, so
VREF = 4.5 V between `VREFP` and `VREFN`. This is the operating point at which TI specifies the
chip (AVDD 5 V, DVDD 3.3 V, VREF 4.5 V), so the datasheet values apply directly.

## 2. Channel assignments

The muscles of CH1 to CH6 are the montage of
[an03 §1](../analysis/an03_emg_processing.md#1-montage), the one montage table of the project:
CH1 masseter right, CH2 temporalis right, CH3 digastric right, CH4 digastric left, CH5 masseter
left, CH6 temporalis left. Sessions recorded before the hardware check of 2026-11-03 stored CH3
and CH4 with swapped names, and the readers correct that on read. Electrode placement is in
[`op02`](../operations/op02_subject_preparation.md) §3.

| Channel | Use | Register (`CHnSET`) |
|---------|-----|---------------------|
| CH1 to CH6 | muscles | gain 6, normal input (`0x30`) |
| CH7 | not connected on the board | powered down (`0x81`) |
| CH8 | DRL electrode on `IN8N`, `IN8P` not connected | bias drive routed to `IN8N` (`0x67`, MUX = 111). Powered down (`0x81`) when the bias drive is off |

The recorder streams CH1 to CH6 (`stream_channels: 6`). CH8 is read only during the DRL check
of `jtsmm emg check` (§6).

**Pin map and the crossing of channels 2, 4 and 6.** `J_EMG_P1` is meant for the
non-inverting inputs (`INxP`) and `J_EMG_N1` for the inverting inputs (`INxN`), and the pins of
the header symbols carry these names. On revision 0.0.1 the resistor arrays cross the even
channels:

| Channel | `J_EMG_P1` pin k reaches | `J_EMG_N1` pin k reaches | Array elements | ESD array |
|---------|--------------------------|--------------------------|----------------|-----------|
| CH1 | `IN1P` (pin 16) | `IN1N` (pin 15) | `RN1` R1, R2 | `D5` |
| CH2 | **`IN2N` (pin 13)** | **`IN2P` (pin 14)** | `RN1` R3, R4 | `D5` |
| CH3 | `IN3P` (pin 12) | `IN3N` (pin 11) | `RN2` R1, R2 | `D6` |
| CH4 | **`IN4N` (pin 9)** | **`IN4P` (pin 10)** | `RN2` R3, R4 | `D6` |
| CH5 | `IN5P` (pin 8) | `IN5N` (pin 7) | `RN3` R1, R2 | `D7` |
| CH6 | **`IN6N` (pin 5)** | **`IN6P` (pin 6)** | `RN3` R3, R4 | `D7` |
| DRL | `J_EMG_DRL1` reaches `IN8N` (pin 1) | | `R5` | `D8` |

The ADS1299 records V(`INxP`) − V(`INxN`). On CH1, CH3 and CH5 that is the `J_EMG_P1` electrode
minus the `J_EMG_N1` electrode. On CH2, CH4 and CH6 it is the other way round, so the raw signal
of the even channels has the opposite sign. Neither the recorder nor the readers nor the
analysis flip it. The analyses use rectified envelopes and amplitudes, which do not depend on the
sign, and all sessions were wired the same way. Which electrode of a pair went to `J_EMG_P1` was
not documented ([`h03` cables](h03_emg_cable_assembly.md)), so the absolute polarity of the
recorded waveforms is unknown for every channel. The fix for the next revision is in
[`IMPROVEMENTS.md`](../../IMPROVEMENTS.md).

### 2.1 HAT connector and cables

Six bipolar channels need twelve signal wires, the DRL electrode one more, so the HAT has 13
pins, in two 1 × 6 headers and one single pin (2.54 mm pitch). The recordings used three
self-made shielded cables grouped by region (right face, left face, chin) and a DRL lead. The
headers have no ground pin, so the cable shields reach `AGND` through pin 7 of the unused IMU
connector `J_IMU_DP1`. How the cables are built and which pin takes which wire is in
[`h03` cables](h03_emg_cable_assembly.md). The connector and cable options of the design study
are in §10.2.

## 3. PGA gain choice

Gain 6 was used for all recordings (`mcu.emg.default_gain`, or `--gain` on `jtsmm record` and
`jtsmm view`). One gain applies to CH1 to CH6. CH8 always uses gain 24.

With VREF = 4.5 V the differential full scale is ±VREF / gain, ±0.75 V at gain 6. One step
(LSB) is

```text
LSB = VREF / (gain × 2^23) = 4.5 V / (6 × 2^23) ≈ 89.4 nV      (22.4 nV at gain 24)
```

The recorder converts counts to µV with the same formula (`lsb_uv()` in
`software/jtsmm/jtsmm/config/catalog.py`), so a clean signal looks the same at any gain. The
gain changes only the headroom and the quantization step.

Why 6 and not 24:

- **Headroom.** The input is DC-coupled up to the PGA. The 20 Hz high-pass exists only in
  software (viewer and analysis). Electrode offset, gel drift and motion artifacts from jaw movement therefore reach
  the PGA undivided. At gain 6 the full scale is about 500 times the largest expected EMG
  (1.5 mV). At gain 24 it is ±187.5 mV, about 125 times, and offsets of tens to a few hundred
  mV are plausible during active jaw movement.
- **Noise.** At gain 6 the step of 89 nV is far below the noise of the electrode-skin contact
  (several µV in vivo, §11). Gain 24 lowers the step but not the measured noise.

Gain 24 can help in quiet baseline captures with fresh electrodes and no jaw movement, at the
cost of headroom.

<a id="4-input-network"></a>

## 4. Input protection and filter network

Each leg (`INxP` and `INxN`) has a 100 Ω series resistor and an ESD diode. Each pair has one
common-mode choke and one 4.7 nF C0G capacitor across the two inputs:

```text
J_EMG_P1 pin ──[100 Ω, RNx]──┬── choke FLx 1→2 ──┬──► ADS1299 INxP
                             D5..D7 (to AGND)     │
                                              4.7 nF C0G (C3..C8), across the pair
                             D5..D7 (to AGND)     │
J_EMG_N1 pin ──[100 Ω, RNx]──┴── choke FLx 4→3 ──┴──► ADS1299 INxN
```

(For CH2, CH4 and CH6 the two header pins swap, §2.)

| Part | Board refs | Value | Role |
|------|------------|-------|------|
| Series resistors | `RN1` to `RN3` (12 legs), `R5` (DRL) | Bourns CAY16-1000F4LF, 4 × 100 Ω 1 %. `R5` 100 Ω 0603 | limit the ESD current, form the RC filter with `CFilt` |
| ESD arrays | `D5` to `D7` (EMG), `D8` (DRL, one of four channels used) | TPD4E1B06 | clamp discharges from the cables |
| Common-mode chokes | `FL1` to `FL6` (EMG), `FL7` (DRL) | Murata DLW21SN900SQ2L, 90 Ω at 100 MHz | suppress radio-frequency common-mode noise |
| `CFilt` | `C3` to `C8` | 4.7 nF C0G 0603 (GRM1885C1H472JA01D) | differential anti-alias and RFI filter |

Why this network:

- **Differential capacitor.** The ADS1299 datasheet (SBAS499 §10.2.2) recommends one capacitor
  across the pair instead of one per leg to ground. Common-mode rejection (CMRR) then does not
  depend on the match of two capacitors. With 2 × 100 Ω and 4.7 nF the corner is about
  170 kHz, far above the EMG band and below the modulator frequency of the chip (512 kHz).
  C0G is required because its capacitance does not change with voltage.
- **100 Ω only.** The resistor mainly limits the ESD current. Its noise and drop into the
  PGA input of more than 1 GΩ are negligible.
- **TPD4E1B06.** It has 0.7 pF and at most 0.5 nA leakage per line, so it neither degrades CMRR
  nor adds offset to the DC-coupled input. Its ground pin goes to `AGND`, it has no supply pin.
  OpenBCI uses the same part.
- **Choke.** The DLW21 suppresses radio-frequency common-mode noise from the cables (§4.3). It
  does nothing at 50 Hz.

There are no common-mode capacitors from the legs to ground on the board.

### 4.1 Using resistor arrays

The twelve series resistors are three 4-element arrays (`RN1` to `RN3`, Bourns CAY16-1000F4LF,
1206 size, isolated elements) instead of twelve discretes. The elements of one array share a
substrate, so the two legs of a pair match more closely in value and temperature than two
separate 1 % resistors. Only this match matters for CMRR, not the absolute tolerance.

The filter capacitors stay discrete 4.7 nF C0G parts. Capacitor arrays exist in C0G only up to
about 1 nF, and the X7R arrays of the OpenBCI design are not suited to the differential
capacitor (SBAS499 §12.1).

On revision 0.0.1 the array wiring crosses the inputs of channels 2, 4 and 6 (§2).

### 4.2 OpenBCI Cyton input filter vs this design

| | OpenBCI Cyton | This HAT |
|---|---|---|
| Series resistor | 2.2 kΩ per leg, discrete | 100 Ω per leg, array |
| Filter capacitor | 1 nF X7R per leg to `AGND` | 4.7 nF C0G across the pair |
| Corner | about 72 kHz per leg | about 170 kHz differential |
| Common-mode choke | no | DLW21 per pair |

The Cyton values belong to its per-leg topology. Do not copy the 2.2 kΩ into this design without
changing the capacitors. TI's ADS1299 evaluation board uses a still slower differential network
(about 5 kΩ with 4.7 nF).

### 4.3 Line frequency (50/60 Hz) vs RF CM

| Mechanism | What it rejects |
|-----------|-----------------|
| Differential input of the ADS1299 | voltages common to both legs |
| DRL bias drive (§5) | the remaining common-mode voltage of the body |
| Matched legs and differential `CFilt` | loss of CMRR through part mismatch, radio frequencies |
| DLW21 chokes | radio-frequency common mode (FM, Wi-Fi, cable pickup), not 50 Hz |
| Shielded twisted-pair cables | capacitive pickup from mains fields |
| Mains removal in software | the remaining line tone and its harmonics ([`s09`](../software/s09_mains_removal.md)) |

If mains noise dominates, check the DRL electrode first, then the cable shield wire on
`J_IMU_DP1` pin 7, then the electrode contact (`jtsmm emg check`).

## 5. Bias-drive (DRL) circuit

The DRL electrode follows the MUX topology of SBAS499 §9.3.2.4 (Fig. 33). The bias amplifier
drives the body through channel 8. The DRL lead gets the same protection as an EMG leg (100 Ω,
ESD, choke) and then 220 kΩ to `IN8N`.

### 5.1 On-chip bias network

| Pin | On the board | Firmware |
|-----|--------------|----------|
| `BIAS_SENSP`, `BIAS_SENSN` | registers, no pins | CH1 to CH6 feed the bias amplifier (`mcu.emg.bias.channels`, default all six), CH7 and CH8 never |
| `BIASREF` (60) | `AGND`, not used | `CONFIG3 = 0xEC`: reference buffer on, `BIASREF_INT = 1` (internal mid-supply, 2.5 V), bias amplifier on. Never `0xE4`, which would drive the body to the 0 V rail (SBAS499C §10.1.3) |
| `BIASIN` (62) | tied to `BIASOUT` | closes the loop at the pins |
| `BIASINV` (61) | `R8` 1 MΩ parallel to `C78` 1.5 nF C0G to `BIASOUT` | feedback of the bias amplifier |
| `BIASOUT` (63) | only `R8`, `C78` and `BIASIN`, no shunt capacitor | |

The firmware writes `CONFIG3 = 0xE0` (reference only) first, waits 150 ms, and switches the bias
amplifier on last, after `BIAS_SENSP` and `BIAS_SENSN` are set.

### 5.2 Patient DRL path → IN8N

```text
J_EMG_DRL1 ──[R5 100 Ω]──┬── FL7 1→2 ──┬──[R6 220 kΩ]──┬──► IN8N (pin 1)
                         D8 IO1        C2 4.7 nF C0G    TP_BIASOUT1
                         (to AGND)     to AGND
FL7 pins 3 and 4, D8 IO2 to IO4, IN8P (pin 2): not connected
```

The net at `IN8N` is `IN8N_BIASOUT`. With `CH8SET` MUX = 111 the chip routes its bias drive to
`IN8N` (SBAS499 Fig. 33). `R6` limits the current into the body to at most about 23 µA
(5 V / 220 kΩ). The DRL electrode sat on the forehead in the recordings.

`TP_BIASOUT1` is on the `IN8N` side of `R6`, not on the `BIASOUT` pin. It shows the driven body
voltage. To probe the bias amplifier itself, use `R8` or `C78`.

### 5.3 CH7, optional bias readback (not implemented)

`IN7P` and `IN7N` are not connected. The chip could route `BIASIN` to CH7 to read the bias
voltage (SBAS499 Fig. 34). The firmware does not implement this and rejects
`bias.ch7_readback: true`. CH7 stays powered down.

## 6. Lead-off detection

The ADS1299 can push a small current into each input and compare the resulting voltage with a
threshold (lead-off detection).

**During recording (as recorded).** DC excitation, 6 nA (`leadoff.current_na`), comparators on
CH1 to CH6 (`leadoff.during_recording: true`, `leadoff.ac_tone: false`). On a connected
electrode the DC current adds only a constant offset, which the 20 Hz high-pass of the viewer and the analysis removes. A lost
electrode drives its input to the rail and the comparator trips. The firmware lights
`LED_EMG_LO1` (GPIO29) and the viewer marks the channel. Every sample's comparator bits are
stored in `/emg/leadoff_status` (columns `statp_mask`, `statn_mask`, bit i = CH(i+1), CH1 to CH6
only, [`s02`](../software/s02_data_pipeline.md) §8). `--no-leadoff` on `jtsmm record` or
`jtsmm view` switches the comparators off.

**AC tone, for impedance only.** `jtsmm emg check` and `jtsmm emg impedance` run their own short
session with the AC tone (31.2 Hz, derived from the chip clock). The tone amplitude gives the
electrode-skin impedance, |Z| ≈ V_tone / I − 0.2 kΩ (the series network of §4,
`R_PROTECT_KOHM` in `jtsmm/emg/impedance.py`). The tone lies inside the EMG band, so it must
never run during a recording. `config/validate.py` flags a configuration with both
`during_recording` and `ac_tone`. Only 6 and 24 nA are allowed for skin contact. The µA settings
of the chip would drive the PGA into the rails.

**DRL check (best effort).** In normal acquisition `IN8N` is driven by the bias amplifier, so the
comparator and the CH8 data always look connected. `jtsmm emg check` therefore adds a 2 s
sub-session that powers down CH1 to CH6, switches the bias drive off, sets CH8 to a normal input
at gain 24 (`0x60`) and drives 24 µA into `IN8N` (`leadoff.probe_drl`). The host then judges the
contact from the noise (RMS) of CH8. Because `IN8P` is not connected, neither the comparator nor
the noise rule separates a connected from an open DRL electrode in every case. On the bench the
comparator never tripped, and the RMS of the same open state varied between runs
(`software/jtsmm/jtsmm/emg/check.py`). Check the DRL electrode by eye as well. The viewer shows
the DRL contact as n/a.

## 7. Sample rate and filtering

| Rate | `CONFIG1` | Use |
|------|-----------|-----|
| 4000 samples/s | `0x92` | default, all recordings |
| 2000 samples/s | `0x93` | earlier default |
| 1000, 500, 250 samples/s | `0x94`, `0x95`, `0x96` | supported. `jtsmm emg check` uses 250 for its DC lead-off part |

8000 and 16000 samples/s are not supported by the firmware.

The digital filter of the chip is a sinc³ filter. At 4000 samples/s it attenuates 500 Hz by
0.7 dB, at 2000 samples/s by 2.7 dB, which is why the default moved to 4000. Together with the
analog filter of §4 the anti-aliasing is ample. The stored data are the raw samples. The live
viewer filters them on the fly, and the analysis filters them offline (mains removal by a
harmonic fit, then a 20 to 450 Hz band-pass). Neither uses a notch filter. The two chains are
described in [`s04`](../software/s04_emg_signal_processing.md),
[`s09`](../software/s09_mains_removal.md) and [`an03`](../analysis/an03_emg_processing.md).

## 8. SPI interface

The ADS1299 is on SPI0 of the RP2350A. The pin map of the whole HAT is in
[`h05`](h05_microcontroller_firmware.md) §1.1. The EMG part:

| Signal | RP2350A | On the board |
|--------|---------|--------------|
| SCLK | GPIO2 | 22 Ω series resistor `R19` |
| DIN (MOSI) | GPIO3 | `R20` 22 Ω |
| DOUT (MISO) | GPIO0 | `R18` 22 Ω |
| /CS | GPIO5 | `R61` 22 Ω, pull-up `R21` 10 kΩ |
| /DRDY | GPIO6 | test pad `TP_ADS_DRDY1` |
| /RESET | GPIO7 | pull-up `R22` 10 kΩ |
| /PWDN | GPIO8 | pull-up `R23` 10 kΩ, held high by the firmware |
| START | GPIO9 | |

The series and pull-up resistors sit on the `mcu` sheet. SPI mode 1 (CPOL 0, CPHA 1). Register
access runs at 500 kHz, the data stream at 4 MHz, the highest rate at which the DMA transfer
still meets the command decode time of the chip.

Each falling `DRDY` edge marks a new sample. The firmware stamps the edge on the master clock
and reads the command byte and 27 data bytes (status word and eight channels of 24 bit) by DMA.
At 4 MHz these 28 bytes take about 56 µs, well inside the 250 µs between samples. The timing
achieved is in [`h06` synchronization](h06_synchronization.md).

## 9. Power and reference

- **AVDD = 5 V** from `+5VA`, the low-noise analog rail (boost to 6.5 V and the LDO
  ADP7142AUJZ-5.0, [`h07`](h07_power_grounding_safety.md) §1). Its sense line `ALDO1_SENSE`
  joins `+5VA` on the `emg` sheet, at the chip.
- **DVDD = 3.3 V** from `+3V3D` (TPS73633).
- **VREF = 4.5 V** from the internal reference (`CONFIG3.PD_REFBUF = 1`). `VREFN` is on `AGND`.
  There is no reference IC on the board.
- **One `AGND`/`DGND` tie**, the net tie `NT_GND_TIE1` at the ADS1299
  ([`h07`](h07_power_grounding_safety.md) §2.2).

Decoupling as built (all to `AGND` on the analog side, to `DGND` on the digital side), with the
values of the SBAS499 pin table:

| Pin(s) | Parts | Value |
|--------|-------|-------|
| AVDD 19, 21, 22, 56, 59 and AVDD1 54 | `C18`, `C19`, `C74` to `C77` | 1 µF each, plus `C17` 10 µF and `C14` 100 nF on `+5VA` |
| DVDD 48, 50 | `C21`, `C79` | 1 µF each, plus `C20` 10 µF and `C22` 100 nF on `+3V3D` |
| VREFP 24 | `C16`, `C13` | 10 µF and 100 nF to `VREFN` (`AGND`) |
| VCAP1 28 | `C9` | 100 µF tantalum (T491B107K010AT) |
| VCAP2 30 | `C10` | 1 µF |
| VCAP3 55 | `C11`, `C12` | 1 µF and 100 nF |
| VCAP4 26 | `C15` | 1 µF |

`VCAP1` uses tantalum on purpose. SBAS499 §11 advises against class-2 ceramics there because
their piezoelectric effect adds noise. Straps: `CLKSEL` to `+3V3D` through `R10` 10 kΩ (internal
oscillator), `GPIO1` to `GPIO4` to `DGND` through `R7`, `R9`, `R11`, `R12` (10 kΩ each), `RESV1`
and `DAISY_IN` to `DGND`. `CLK`, `SRB1`, `SRB2`, `RESERVED` and the two `NC` pins are open.

**Power-up.** SBAS499 §11.1 allows the first reset only after tPOR = 2^18 clock periods
(128 ms) and after `VCAP1` has passed 1.1 V. The firmware waits 150 ms after `/PWDN` goes high,
then resets the chip, enables the reference, waits another 150 ms and writes the configuration.
Every written register is read back and checked ([`h05`](h05_microcontroller_firmware.md)
§3.4).

### 9.1 Bench test pads

Five pads on the `emg` sheet, `TestPoint_Pad_D1.0mm`, near the ADS1299. Their place among all
pads of the board is in [`h02`](h02_custom_hat_shield.md) §6.1.

| Pad | Net | Use |
|-----|-----|-----|
| `TP_ADS_DRDY1` | `ADS_DRDY` | 4 kHz data-ready pulses on the scope |
| `TP_VREFP1` | `VREFP` | about 4.5 V against `TP_AGND1` |
| `TP_AGND1` | `AGND` | ground for analog measurements (not `DGND`) |
| `TP_BIASOUT1` | `IN8N_BIASOUT` | driven body voltage, after `R6` (§5.2) |
| `TP_VCAP1` | `VCAP1` | ramp of `VCAP1` at power-up |

There are no pads on the patient inputs, where they would pick up hum.

## 10. Electrode and patient-cable details

- **Electrodes.** Ambu BlueSensor P-00-S, pre-gelled Ag/AgCl with snap, single use. Skin
  preparation and placement are in [`op02`](../operations/op02_subject_preparation.md).
- **Cables as built.** Three Belden 8723 cables (two individually shielded twisted pairs each),
  1.5 m, a 1.5 m DRL lead and a shield wire to `J_IMU_DP1` pin 7. The shields are connected at
  the HAT end only. The last 5 to 10 cm to the snaps are unshielded so the wires reach electrodes
  20 to 30 mm apart. Details in [`h03` cables](h03_emg_cable_assembly.md).

### 10.1 Cable parasitics, length budget, and cable type

A design estimate, not a measurement. Each conductor adds capacitance to its shield,
C = C' × L, typically 40 to 120 pF/m. With 80 pF/m and 1.5 m this is about 120 pF. It sits
before the 100 Ω series resistor and forms a pole near 1/(2π × 100 Ω × 120 pF) ≈ 13 MHz, at 3 m
still about 6.6 MHz. The wire resistance (well below 1 Ω) is negligible against the 100 Ω and the
electrode impedance. Cable length therefore does not limit the EMG band. What limits it in
practice is mains pickup on the unshielded parts and movement of the cables.

| Segment | Guideline |
|---------|-----------|
| Shielded cable, collar to HAT | 1.2 to 1.5 m (1.5 m as built), up to 2 m without new checks |
| Unshielded pigtail at the electrode | 5 to 10 cm |
| Longer cables or a new cable type | measure C' of a sample and repeat `jtsmm emg check` with shorted inputs (§13) |

The extension cable `E-03` of the [component catalog](../04_component_catalog.md) belongs to
Option F (§10.2.4) and was not built. Each channel needs its own shielded twisted pair. A cable
with only an overall shield (for example Belden 9506) does not meet this.

### 10.2 Patient harness and HAT connector architectures

The design study compared five ways to bring the 13 conductors to the HAT. Revision 0.0.1 has
the pin headers of Option 0, and the recordings used them with shielded cables grouped as in
Option B. Options A, B with circular connectors, C and F are not on the board. All options keep
the input network of §4.

| Option | HAT connector | Cables | Status |
|--------|---------------|--------|--------|
| 0, pin headers | 13 pins, 2.54 mm (`H-CON-01CY`) | 13 snap leads to Dupont sockets (`E-02CY`), or shielded cables | on the board, used with shielded cables |
| A, single trunk | one 14-pin circular connector (`H-CON-01T`) | one 6 + 1 cable with a breakout at the collar (`E-02T`) | not built |
| B, regional | three 4-pin and one 2-pin circular connector (`H-CON-01R`) | three 2-channel cables and a DRL lead (`E-02R`) | grouping used, connectors not built |
| C, per channel | seven 2-pin circular connectors (`H-CON-01C`) | six 2-snap cables and a DRL lead (`E-02C`) | not built |
| F, DIN | 13 touch-proof DIN 42802 jacks (`H-CON-01F`) | 13 shielded single leads (`E-02F`) | not built |

In regional cables, muscles close together share a cable, homologous muscles of
both sides never do, and no cable crosses the face. Two individually shielded pairs in one cable
behave like two separate cables, because the noise is mainly common-mode pickup and not
crosstalk between pairs.

#### 10.2.0 Option 0, pin headers (H-CON-01CY / E-02CY)

The HAT side as built: `J_EMG_P1` and `J_EMG_N1` (1 × 6) and `J_EMG_DRL1` (1 × 1), 2.54 mm
headers on a vertical footprint, one pin per conductor, pin map in §2. On the board of the
recordings right-angle (90°) headers sit in these footprints, so the pins point sideways
([`h02`](h02_custom_hat_shield.md#10-manufacturing) §10). The OpenBCI snap leads (unshielded) fit
for a first bench test with short leads. The recordings used shielded cables instead. The
headers have no shield pin and are not touch-proof, so keep them for bench and research use
([`h07`](h07_power_grounding_safety.md) §3).

#### 10.2.1 Option A, single trunk (H-CON-01T / E-02T)

Not built. One 14-pin circular receptacle (for example LEMO `ECG.1B.314.CLN`), pins 1 to 12 for
CH1 to CH6 (P, N), pin 13 DRL, shell to `AGND`. Best shield continuity, but a custom cable.

#### 10.2.2 Option B, regional cables (H-CON-01R / E-02R)

Not built as a connector option. Three 4-pin receptacles (for example LEMO `ECG.1B.304.CLN`)
and one 2-pin receptacle for the DRL, each shell to `AGND`. Cable `J_R` would carry CH1 and CH2,
`J_DIG` CH3 and CH4, `J_L` CH5 and CH6, in the order P, N, P, N. The hand-made cables of the
recordings follow this grouping.

#### 10.2.3 Option C, one cable per channel (H-CON-01C / E-02C)

Not built. Seven 2-pin receptacles (for example LEMO `ECG.1B.302.CLN`) for six channels and the
DRL. Ready-made LEMO-to-snap cables exist, but seven connectors do not fit one board edge.

#### 10.2.4 Option F, DIN jacks (H-CON-01F / E-02F)

Not built. Thirteen touch-proof DIN 42802 jacks with shielded single leads. Touch-proof on the
device side, but too wide for one board edge.

## 11. Expected performance

Measured on the recorded board with all inputs shorted and joined to the DRL input
([`an01`](../analysis/an01_cohort_and_quality.md), table
[`emg_noise_channels.csv`](../../hardware/bench/tables/emg_noise_channels.csv)), the noise RMS
from 20 to 450 Hz with mains removed is about 0.5 µV per channel (four captures, channel medians 0.5 to
0.55 µV, no measurable line peak). The same measurement in the pre-take checks of the
participants gave a median of about 11.8 µV. The noise in vivo therefore comes from electrodes,
skin, cables and the participant, not from the board.

For the chip specifications (input-referred noise, CMRR, crosstalk, input bias current) see the
ADS1299 datasheet. They were not measured separately on this board.

## 12. Component-level alternatives

Alternatives that are not on revision 0.0.1. The harness options are in §10.2.

| Option | Trade-off |
|--------|-----------|
| ADS1298 instead of the ADS1299 | similar 8-channel part, needs firmware changes |
| ADS131M08 | 32 kSPS, but no bias amplifier, so the DRL needs an external op-amp |
| INA333 with MCP3564 | cheaper, but no lead-off detection and no integrated bias drive |
| Galvanic isolation (isolated SPI and USB, isolated DC-DC) | about 30 EUR more, the path to a medical-grade version ([`h07`](h07_power_grounding_safety.md) §4) |
| External reference (REF5045 for 4.5 V) | only if the internal reference is ever switched off (`PD_REFBUF = 0`). No footprint on the board |
| Common-mode capacitors from each leg to `AGND` | at most a tenth of `CFilt` (SBAS499 §10.2.2). No footprints on the board |
| Shield can over the front end | no footprint on the board |
| `AGND` pins at the sEMG headers, a footprint for right-angle headers, straight channels 2, 4, 6 | planned for the next revision ([`IMPROVEMENTS.md`](../../IMPROVEMENTS.md)) |

## 13. Validation on the bench

What was checked on the recorded board:

- **Self-test** (`selftest` on the serial port, [`h05`](h05_microcontroller_firmware.md) §3.3).
  It initializes the ADS1299 and reads the ID register once (expected `0x3E`).
- **Register readback.** Every configuration is read back register by register. A mismatch
  makes the configuration fail with the register named in the log.
- **Internal test signal** (`mcu.emg.test_signal.enabled`). A square wave of ±1.875 mV at about
  1 Hz appears on every channel at the channel's own gain.
- **Shorted-input noise** (§11) with `jtsmm emg check --no-impedance`, as in
  [`h00`](h00_build_guide.md) §5.
- **Impedance reading** against known resistors (bench tables
  `hardware/bench/tables/emg_impedance_*.csv`, [`an01`](../analysis/an01_cohort_and_quality.md)).

Not measured were the crosstalk between channels, the suppression of 50 Hz by the DRL compared
with bias off, and the exact ramp of `VCAP1` (the 150 ms waits of §9 are
generous).

## 14. References

- TI ADS1299 datasheet (SBAS499C).
- OpenBCI Cyton: [specifications and schematic](https://docs.openbci.com/Cyton/CytonSpecs/).
- Couby, OpenBCI hardware in KiCad: <https://github.com/Couby/OpenBCI_hardware_KiCAD>.

## See also

[`h03` schematic walkthrough](h03_emg_schematic_build_guide.md),
[`h03` cables](h03_emg_cable_assembly.md), [`h07` power and grounding](h07_power_grounding_safety.md),
[`h05` firmware](h05_microcontroller_firmware.md), [`s04` EMG processing](../software/s04_emg_signal_processing.md),
[`s09` mains removal](../software/s09_mains_removal.md), [`an03` sEMG analysis](../analysis/an03_emg_processing.md),
[`op02` participant preparation](../operations/op02_subject_preparation.md).

<!-- docs-reviewed: 2026-12-17 -->
