<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-FileCopyrightText: 2026 David Stebich
SPDX-License-Identifier: CC-BY-4.0
-->

# cv03 — EMG setup and MVC calibration

This page covers the two checks that make muscle signals comparable between participants. First the
contact of every electrode is tested, then each muscle is contracted as hard as possible once
(maximum voluntary contraction, MVC). Both happen before the motion take, with the same electrodes.

## 1. Why a reference contraction

Electrodes on the skin measure a small voltage that grows with the activity of the muscle below. The
amplitude of this surface EMG (sEMG) differs by a factor of 5 to 10 between people, even for the same
muscle and effort. It also changes when electrodes are placed again. A value in microvolts therefore says
little on its own.

The analysis gives each signal in percent of a reference, so 50 % means half of the strongest activity of
this muscle in this session.

```math
a(t) = 100\,\% \cdot \frac{e(t)}{e_{\mathrm{ref}}}
```

Here $e(t)$ is the envelope of the channel, a smoothed amplitude, and $e_{\mathrm{ref}}$ the largest
envelope of this channel in the reference contraction or in any task. The MVC take makes sure that a strong
contraction is recorded. If the participant does not contract fully, the reference is too small and all
percentages are too high.

## 2. Order of the setup

You need the recorder on battery supply ([`op04`](../operations/op04_emg_study_safety_sop.md)), the material
list of [`op02`](../operations/op02_subject_preparation.md), and the experiment name of the participant in
the configuration ([`op01`](../operations/op01_setup_checklist.md)).

1. Prepare the skin ([`op02`](../operations/op02_subject_preparation.md#2-skin-preparation-procedure)).
2. Place the electrodes ([`op02`](../operations/op02_subject_preparation.md#3-electrode-placement-with-landmarks)).
3. Lead and fix the cables ([`op02`](../operations/op02_subject_preparation.md#6-cable-management)).
4. Run `jtsmm emg check` until all channels pass (§5).
5. Record the MVC take (§6).
6. Run `jtsmm emg check` once more.

## 3. Electrode placement (per muscle)

| Muscle | Channels | Placement |
|--------|----------|-----------|
| Masseter | CH1 right, CH5 left | [`op02` §3.1](../operations/op02_subject_preparation.md#3-electrode-placement-with-landmarks) |
| Anterior temporalis | CH2 right, CH6 left | `op02` §3.2 |
| Anterior digastric | CH3 right, CH4 left | `op02` §3.3 |
| Bias electrode (DRL) | separate lead | forehead, `op02` §3.4 |

The digastric is the hardest placement, because the neighbouring platysma and mylohyoid muscles
are easily recorded with it. The montage of the analysis is in
[`an03`](../analysis/an03_emg_processing.md).

## 4. Contact target

A well-prepared electrode has an impedance below 10 kΩ, and both electrodes of a pair should be
similar. `jtsmm emg impedance` prints the estimate per channel in kΩ. The impedance panel of the
live viewer needs the test tone `leadoff.ac_tone: true`, which must stay off for recordings.

## 5. Signal-quality checks before recording

The participant sits relaxed. Run the check on the Pi. It takes about 15 s.

```bash
jtsmm emg check
```

It prints one row per channel with `PASS` or `FAIL` and ends with `overall: PASS`. If a channel fails,
prepare its site again and repeat the check. If all channels fail, look for a missing bias electrode or a
mains-powered device ([`op03`](../operations/op03_troubleshooting.md#2-emg-quality-issues)).

| Check | Pass |
|-------|------|
| Contact (§5.1) | impedance at most 50 kΩ, input not at its limit |
| Baseline noise (§5.2) | below 10 µV, digastric below 15 µV |
| Mains (§5.3) | peak at 50 Hz below 50 µV |
| Bias electrode | reported in the row `bias amp (DRL)` |

### 5.1 Lead-off detection

The front end sends a tiny current through each electrode for 5 s. With a good contact the voltage hardly
changes. With a loose electrode the input drifts to its limit. A channel fails when its input is stuck at its limit,
floats, or has an impedance above 50 kΩ. A hit of the lead-off comparator alone gives only a
warning.

### 5.2 Baseline noise

The participant relaxes for 5 s. The noise is the RMS value between 20 and 450 Hz after the mains
hum is removed. The limit is 10 µV for masseter and temporalis and 15 µV for the digastric, where
skin movement under the chin adds noise.

> [!NOTE]
> The stored checks of recordings before 9 November 2026 applied the 15 µV limit to CH5 and CH6
> instead of the digastric channels CH3 and CH4.

### 5.3 Line-frequency check

A 50 Hz peak above 50 µV points to a missing bias electrode, a grounding problem or switching
electronics nearby. See [`op03`](../operations/op03_troubleshooting.md).

## 6. MVC protocol

Record one MVC take per participant. It records sEMG without cameras.

```bash
jtsmm record --mvc --subject <code>
```

1. Explain the task of the phase to the participant.
2. Press SPACE, say "now", and let the participant contract for about 10 s.
3. Press SPACE to end the phase. The prompt names the next one.
4. Watch the live viewer. The signal must rise clearly above rest and must not clip.
5. After the second phase the take stops by itself.

| Phase | Muscles | Task, about 10 s |
|-------|---------|------------------|
| `mvc_opening` | anterior digastric | open the mouth as hard as possible, without resistance |
| `mvc_closing` | masseter, temporalis | clench as hard as possible, teeth in contact, no cotton rolls |

- Without resistance the digastric does not reach its maximum, so its reference is submaximal.
- The file stores both phases in `/phases` with `kind: mvc`. The analysis reads `/emg` between their
  start and end times.
- Each channel is normalized to the largest activity in the reference contraction or in any task,
  after motion artifacts are removed ([`an03`](../analysis/an03_emg_processing.md)).

## 7. Validation acceptance criteria

- [ ] All six channels rise clearly above their noise during the MVC phases.
- [ ] All six channels pass the lead-off check before the MVC take (part of `jtsmm record`).
- [ ] All six channels pass it again after the take (`jtsmm emg check`).

Do not remove or replace electrodes between the MVC take and the motion take. If an electrode falls
off, stop, prepare the site again and repeat the MVC take, because the reference depends on the
electrode position.

## See also

- [`op02` participant preparation](../operations/op02_subject_preparation.md)
- [`h03` sEMG front end](../hardware/h03_emg_frontend.md)
- [`an03` sEMG processing](../analysis/an03_emg_processing.md)
- [SENIAM recommendations for surface EMG](http://www.seniam.org/)

<!-- docs-reviewed: 2026-12-30 -->
