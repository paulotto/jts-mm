<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# an01 — Cohort and data quality

This page explains who was recorded in the dataset study and how the quality of every recording was
measured. It covers the muscle signals, the inertial sensors, the cameras and the electrode contact.
Poor signals are flagged and never deleted, and each analysis then uses only the channels that suit
it.

## At a glance

| Item | Value |
|---|---|
| Analysed | 14<!-- \numCohortNAll --> participants (D17) |
| Reported in the papers | 13<!-- \numCohortN --> adults (D35), 7<!-- \numCohortFemale --> female and 6<!-- \numCohortMale --> male |
| Age of the adults | mean 30.8<!-- \numCohortAgeMean --> years, SD 11.5<!-- \numCohortAgeSd -->, range 23<!-- \numCohortAgeMin --> to 57<!-- \numCohortAgeMax --> |
| Jaw IMU data | 13 of the 14 participants |
| Plausible condyle points | 11 of the 14 participants, 10<!-- \numCondylesPlausible --> of the adults |
| Also in the validation study | 2 participants (T1, T2) |
| Electrode impedance | median 22 kΩ<!-- \numImpMedian -->, quartiles 15<!-- \numImpQone --> to 38 kΩ<!-- \numImpQthree --> |

## 1. Cohort manifest

The manifest `cohort.yaml` lists every participant with the takes to use. It is the only place where
a participant can be excluded.

The study knows only the sex and age of a participant, and no body measures or clinical, dental or
handedness data. The recorder has no field for sex and age, so they are part of the session folder
name.

```text
session_<sNN>_<m|f>_<age>[_mvc][_<tag>]_<UTC>_<id8>      e.g. session_s01_f_99_mvc_...
```

The part after `session_` is the setting `session.experiment.name`. Set it before each
participant ([own recordings](README.md#12-your-own-recordings)).

1. **Write a draft** of the manifest from the session folders, then edit it by hand.

   ```bash
   biomech cohort draft --data-dir data/pilot_study/jtsmm_data --study icorr2027
   ```

2. **Check it** against the folders.

   ```bash
   biomech cohort check --config experiments/dataset_study/study.yaml
   ```

A correct manifest prints no line with `PROBLEM`, and the last line shows the number of included
participants. The check fails when sex or age disagree with the folder name, a take or its `session.h5` is
missing, a take is listed under the wrong kind, a participant appears twice, or an exclusion has no
reason.

> [!NOTE]
> Sex and age are reported only for the whole group. In a group of about 13 people they would
> identify a person.

## 2. Inclusion and repeated takes

- **First take counts.** The first complete motion take and the first complete take of maximal
  voluntary contractions (MVC) are used. Later takes are listed as `secondary` and never pooled.
- **Exclusion is a human decision** with a written reason. The software never proposes one.
- **Nobody is excluded** in the dataset study. The analysis therefore has 14 participants.
- **The papers report 13 adults.** One participant was recorded outside the protocol and has no jaw
  IMU orientation. The run `reporting_population` leaves this participant out.
- **Recording days.** The takes come from six days within two weeks, with one to four participants
  per day ([an20](an20_acquisition_quality.md)).

## 3. Quality control (stages `qc` and `qc_cohort`)

The quality control measures each channel during the movement tasks, from rest to free motion, and
stores the result as a table. No later step has to read the raw recording to judge a signal.

| Table of stage `qc` | One row per | Content |
|---|---|---|
| `sessions`, `phases` | take, phase | duration, missing phases, start and end times |
| `emg` | muscle | metrics (§3.1) and flags (§3.2) |
| `emg_check` | take and muscle | electrode check before the take (§3.4) |
| `imu`, `imu_intervals`, `imu_coverage` | IMU stream | rate, gaps, coverage (§3.3) |
| `optical` | tag array and phase | share of tracked frames (§3.3) |
| `timeline_lanes`, `timeline_segments` | data stream | the bars of the timeline plot |

`biomech describe --config <study.yaml> qc` explains every column.

### 3.1 EMG metrics

**Question.** Is the muscle signal strong enough compared with its background, and what disturbs it?

**Idea.** A good channel is quiet at rest and strong during a contraction. The ratio of the two
levels is the signal-to-noise ratio (SNR). The background has several causes, so the control also
measures how much of it is mains hum and how often the electrode lost contact. The signal is
cleaned first as in [an03](an03_emg_processing.md).

**Signal-to-noise ratio.** With the reference level $A_\text{ref}$ and the resting level
$A_\text{rest}$ of the envelope,

```math
\text{SNR} = 20\log_{10}\frac{A_\text{ref}}{A_\text{rest}}\ \text{dB}.
```

$A_\text{ref}$ is the 95th percentile of the envelope in the reference contraction, and
$A_\text{rest}$ is the median envelope in the rest phase. An SNR of 6 dB means that the contraction
is twice as high as rest. Without a reference contraction the largest activity of the tasks is used.

**Mains share.** Mains hum sits at the line frequency $f_0$ (near 50 Hz) and its multiples. The
mains share is the part of the signal power that lies there,

```math
S = \frac{\text{power within } \pm 1.5\ \text{Hz of } f_0, 2f_0, \dots, 9f_0}{\text{power from 20 to 450 Hz}} .
```

It is measured at rest with a Hann window, before and after cleaning. Below about 0.1 the channel is
clean, and above about 0.5 the hum dominates ([s09](../software/s09_mains_removal.md)).

| Metric | Column | Definition |
|---|---|---|
| Resting noise | `rest_rms_uv` | SD of the cleaned signal at rest, without masked samples |
| Resting level | `rest_env_median_uv` | median envelope at rest, no mask |
| Slow drift at rest | `rest_lf_uv` | median 1 to 20 Hz level of the raw signal |
| Reference | `ref_p95_uv` | 95th percentile of the envelope in the MVC phase of the muscle |
| Lead-off | `leadoff_frac` | share of task samples with a lost electrode contact |
| Masked share | `mask_frac_task` | share of task samples left out as artifacts |
| Share per mask rule | `mask_<rule>_frac` | hits of one rule, also when the rule only flags |

The shares per rule do not add up to the masked share, because rules overlap and the mask is
widened around each hit.

### 3.2 Usability instead of exclusion

Each analysis needs a different quality. The shape of an activation curve survives a weak
reference contraction, but its height in percent does not. Every channel therefore gets separate
flags, and each analysis checks only the flag it needs.

| Flag | Rule | Used for |
|---|---|---|
| `usable_shape` | SNR at least 6 dB | curve shape, co-contraction, spectra |
| `usable_amplitude` | also a reference with at most 10 % masked effort samples (D9) | activation levels in % |
| `rest_noise_limited` | resting noise above 20 µV | report only |
| `lowfreq_flag` | more than 10 % of the samples hit by the low-frequency rule (D14) | report only |

An effort sample is one where the envelope of the reference contraction reaches at least 25 % of
its 95th percentile. Three further rules apply.

- The onset analysis decides per movement cycle ([an05](an05_timing_and_onsets.md)).
- A cycle with more than 10 % masked samples in a channel is left out of the cycle curves.
- Intent decoding uses all channels and masks only samples that are physically missing (A3).

### 3.3 IMU and optical metrics

**Question.** Did a sensor stop or lose the target during a task?

**Idea.** A complete stream has a sample at regular short intervals. Every interval that is much
longer than normal is lost time. Coverage is the share of the task without such gaps.

**Formula.** For a phase from $t_0$ to $t_1$, with $g$ the intervals between neighbouring samples,

```math
\text{coverage} = 1 - \frac{\sum_{g>50\ \text{ms}} g}{t_1-t_0} .
```

The time before the first and after the last sample counts as an interval too, so a sensor that
stops early is noticed. The value for the take is the mean over the phases, weighted by their
duration.

| Metric | Column | Meaning |
|---|---|---|
| Rate | `rate_hz` | 1 / median interval |
| Backward stamps | `nonmono_n` | samples not later than the one before, repaired in [an04](an04_imu_processing.md) |
| Accuracy 0 | `acc0_frac` | share of samples that the sensor itself calls unreliable |
| Optical lock | `lock_frac` | share of camera frames in which the array was found |

The slot names `mta` and `cra` are the jaw array and the head array
([naming table](../README.md#naming-and-the-hardware-stack)). The head array is not tracked while
the landmarks of the lower jaw are touched. This is by design and not a fault.

### 3.4 Electrode impedance and the pre-take EMG check

**Question.** How good is the contact between electrode and skin before the take?

**Idea.** The amplifier sends a tiny known current through the two electrodes of a muscle. By Ohm's
law the voltage it causes is proportional to the resistance of the contact, called impedance for an
alternating current. Dry skin or a loose electrode gives a high value, which can let in more noise. The
recorder makes this check before every take (`jtsmm emg check`) and stores it with the session.

**Formula.** The current is a square wave of $\pm I$ with $I = 6$ nA at 31.25 Hz. The analysis looks
only at the sine wave of that frequency in the signal, with the amplitude $V$. A square wave
contains such a sine wave that is $4/\pi$ times as high as the square wave itself, so

```math
\lvert Z\rvert = \frac{V}{\tfrac{4}{\pi}\, I} - R_\text{protect},
\qquad R_\text{protect} = 0.2\ \text{k}\Omega .
```

$R_\text{protect}$ is the resistance on the board (2 × 100 Ω). $V$ comes from a least-squares fit of a
sine and a cosine, together with an offset, a trend and the mains harmonics.

**When it fails.** The value is reported as missing when the tone is not at least 4 times higher than
at the neighbouring frequencies, or when $\lvert Z\rvert$ is below 1 kΩ. The bias electrode cannot
be measured this way.

| Check | Limit |
|---|---|
| Impedance | 50 kΩ |
| Noise, 20 to 450 Hz without mains | 10 µV, digastric 15 µV |
| Peak at the line frequency | 50 µV |

> [!NOTE]
> The stored checks of the dataset recordings applied the 15 µV limit to CH5 and CH6 instead of the
> digastric channels CH3 and CH4 ([cv03 §5.2](../calibration_validation/cv03_emg_setup_mvc.md#52-baseline-noise)).
> `noise_ok` and `noise_fail_n` contain these stored verdicts.

**Nothing is excluded on this check.** It judges the contact before the take, while §3.1 judges the
recorded data. Almost every check failed on the strict noise limit, without any consequence for the
recorded channels.

#### Is the impedance value correct?

Resistors of 10, 22, 47 and 100 kΩ (1 %) were measured in place of the electrodes on every channel,
twice each (impedance scale on the bench, B1).

| Result at 6 nA | Value |
|---|---|
| Measured / true value, median of the channels | 0.95<!-- \numBenchImpK -->, range 0.92 to 0.99<!-- \numBenchImpKMin \numBenchImpKMax --> |
| Largest single error | 8.5 %<!-- \numBenchImpMaxErr -->, inside the accepted 10 % |
| Difference of the two captures | within 0.2 %<!-- \numBenchImpRepeat --> |

The stored values are used as they are. Near the contact limit they read a few percent too low.
Corrected with the factor of each channel, the median would be
23 kΩ<!-- \numBenchImpMedianScaled --> instead of 22 kΩ<!-- \numImpMedian -->.

#### Does the noise come from the board?

With shorted inputs the board noise is 0.5 µV<!-- \numBenchNoiseMedian --> RMS, at most
0.6 µV<!-- \numBenchNoiseChannelMax --> per channel (board noise on the bench, B2). The check on
participants reads 11.8 µV<!-- \numBenchNoiseVivoMedian -->. The noise on participants therefore comes
from electrodes, cables and the body. The worn cables were not tested separately. The raw values are
in `hardware/bench/tables/`.

#### Does the impedance change, and does it matter?

**Change between the takes.** The electrodes stay on between the first and the second take. For each
participant the change is the median over the six muscles, because channels of one person are not
independent. A Wilcoxon signed-rank test compares these changes with zero. The median change
was −4.0 kΩ<!-- \numImpDrop --> within 3<!-- \numImpDropMinutes --> minutes, and the
impedance fell in all 13<!-- \numImpDropNegative --> participants (p = 2.4e-04<!-- \numImpDropP -->).

**Link to the recorded signal.** The Spearman correlation $\rho$ asks whether channels with a higher
impedance also have more drift or a lower SNR. It mixes differences between people and muscles into
the answer. The rank slope removes them. It asks whether a channel is worse when its impedance is
higher than usual for this person and this muscle ([an07](an07_statistics.md) §16.1).

| Impedance against | $\rho$ | Rank slope | p (Holm) |
|---|---|---|---|
| Slow drift at rest | 0.50<!-- \numImpLfRho --> | 0.36<!-- \numImpLfSlope --> | 0.055<!-- \numImpLfPHolm --> |
| SNR | −0.44<!-- \numImpSnrRho --> | 0.00<!-- \numImpSnrSlope --> | 1.00<!-- \numImpSnrPHolm --> |

The link to the SNR disappears once person and muscle are taken into account. The link to slow drift
keeps its direction but is not significant after the Holm correction. The remaining relations are in `qc_cohort:impedance_assoc`, and
the values per muscle and take are in `qc_cohort:impedance`.

## Paper wording

> **Participants.** Participant information was limited to sex and age, which are reported in
> aggregate only.

> **Channels.** No channel was excluded. A channel entered waveform-shape analyses when its SNR was
> at least 6 dB, and amplitude analyses when, in addition, no more than 10 % of its
> reference-contraction effort was masked.

> **Impedance.** Electrode–skin impedance was measured before each recording from the amplifier's
> 31.25-Hz AC lead-off current (least-squares tone amplitude, corrected for the square-wave
> fundamental and the on-board series resistance).

## Where it is in the code

| Step | File in `software/biomech/biomech/` |
|---|---|
| Manifest, draft and check | `cohort.py` |
| Metrics and usability flags | `qc/metrics.py`, `qc/report.py` |
| Timeline and interval tables | `qc/streams.py` |
| Impedance tables and associations | `qc/impedance.py` |
| Thresholds | `stages.qc` in `etc/biomech.yaml` |
| Bench checks | `scripts/bench/emg_impedance_bench.py`, `scripts/bench/emg_noise_bench.py` (repository root) |

The check itself is part of the recorder, in `software/jtsmm/jtsmm/emg/`.

## See also

- [an03](an03_emg_processing.md) cleaning and normalization of the sEMG
- [an04](an04_imu_processing.md) processing of the IMU data
- [an20](an20_acquisition_quality.md) frame drops, clocks and stereo calibration
- [Analysis plan](../../experiments/dataset_study/analysis_plan.md) §3

<!-- docs-reviewed: 2026-12-30 -->
