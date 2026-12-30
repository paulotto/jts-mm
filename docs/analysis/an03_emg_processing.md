<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# an03 — sEMG processing, normalization and outcomes

This page describes how the surface EMG (sEMG) of the dataset study becomes numbers. It covers
which cable records which muscle, how the signal is cleaned and normalized, and how the muscle
outcomes are computed. The timing of muscle activity against motion is on
[an05](an05_timing_and_onsets.md).

## At a glance

| Step | What happens | Section |
|---|---|---|
| Mains removal | the line frequency is measured, 9 harmonics are fitted and subtracted | 2.1, 2.2 |
| Band-pass | 20 to 450 Hz, zero phase | 2.3 |
| Artifact mask | bad samples are left out, never replaced | 2.4 |
| Envelope | moving RMS over 150 ms | 2.5 |
| Normalization | % of the largest activity recorded for the channel | 2.7 |
| Usability | each analysis uses only the channels that suit it | 3 |
| Outcomes | activation, co-contraction, waveforms, spectra | 4, 5 |

## 1. Montage

This is the one montage table of the project. It maps the electrode cables to the participant's
muscles.

| Channel | Muscle (name in the files) | Name in files before 2026-11-03 |
|---|---|---|
| CH1 | `masseter_r` | same |
| CH2 | `temporalis_r` | same |
| CH3 | `digastric_r` | `digastric_l` |
| CH4 | `digastric_l` | `digastric_r` |
| CH5 | `masseter_l` | same |
| CH6 | `temporalis_l` | same |
| CH7, CH8 | bias readback, driven right leg | same |

The digastrics open the jaw (**openers**). The masseters and temporales close it (**closers**).

> [!NOTE]
> A hardware check on 2026-11-03 found the two digastric names exchanged. Earlier files keep the
> old names, and every reader of this project corrects them. If you read `channel_names` from
> such a file yourself, exchange the two digastrics.

- **Results before the correction** have the two digastric sides exchanged. Pooled opener and
  closer results are not affected.
- **Side check.** The closer sides agree with side-labelled Delsys sensors wherever the two sides
  can be told apart. The digastrics are active on both sides together, so the data cannot confirm
  their sides ([an14](an14_system_validation.md)).
- **Polarity.** The HAT crosses the inputs of channels 2, 4 and 6, so their raw signal has the
  opposite sign ([h03](../hardware/h03_emg_frontend.md)). Nothing flips it back. The measures on
  this page do not depend on the sign.

## 2. Offline chain

Each protocol phase is cleaned on its own, from the raw signal in µV and the recorded time
stamps. The sampling rate $f_s$ is 4000 Hz. The steps run in the order of the sections below.

Three signals appear in all formulas. $x_n$ is the raw sample at time $t_n$, $\tilde x_n$ the
sample after mains removal, and $y_n$ the sample after the band-pass.

### 2.1 Line frequency

**Question and idea.** What is the exact mains frequency during the recording? The grid is only nominally at
50 Hz and wanders by some hundredths of a hertz. The hum also appears at multiples of this frequency
(harmonics), and at the ninth one an error is nine times larger. The frequency is therefore measured from the
strongest hum in the recording, to about 0.01 Hz or better.

1. **Per take.** The estimate uses the first 60 s and the channel with the largest standard
   deviation. A Hann-windowed spectrum is searched within ±2 Hz of 50 Hz. A parabola through the
   log power of the three top bins refines the peak to about 0.002 Hz.
2. **Tone test.** The estimate is accepted within ±0.3 Hz of the nominal value. The fitted tone
   must also be at least 5 times as large as the median of 12 neighbouring frequencies.
3. **Fallback.** The 60 Hz grid is tried next. If neither is accepted, the nominal 50 Hz is used.
4. **Per phase.** The same estimate is repeated within ±0.1 Hz of the take value. If it fails,
   the take value stays.

### 2.2 Mains removal

**Question and idea.** How can the hum be removed without removing muscle activity? A notch filter cuts out
everything around 50 Hz and its harmonics, muscle activity included. Here the hum itself is modelled. It is a
sum of steady sine waves of known frequency, and a least-squares fit finds their size and phase. Only these
waves are subtracted, so the irregular muscle activity at the same frequencies stays.

The fit runs per channel in blocks of 1 s at the real sample times.

```math
\tilde x_n=x_n-\hat h_n,\qquad x_n=\underbrace{\sum_{k=1}^{9}\sum_{m=0}^{M}P_m(\tau_n)\bigl[a_{km}\sin(2\pi kf_0t_n)+b_{km}\cos(2\pi kf_0t_n)\bigr]}_{h_n}+c_0+d\,(t_n-\bar t)+e_n
```

Here $f_0$ is the line frequency, $k$ the harmonic and $P_m$ the Legendre polynomial of order $m$
on the block time $\tau\in[-1,1]$. Offset $c_0$ and slope $d$ are fitted but not subtracted. On a
50 Hz grid the nine harmonics reach 450 Hz.

**Robust weights.** An ordinary fit takes part of a muscle burst for hum and spreads the error over
the whole block. Two reweighted passes prevent this. Each sample gets the weight

```math
w_n=\frac{1}{\max(\rho_n,\,Q_{10}(\rho))^2},
```

where $\rho_n$ is the 50 ms moving RMS of the previous residual and $Q_{10}$ its 10th percentile.

**Changing hum amplitude.** Cable or electrode motion modulates the hum. The order $M$ from 0 to 3
lets the amplitude vary within the block. It is chosen per block and channel by the Bayesian information
criterion, which rewards a better fit and penalizes extra terms,

```math
\mathrm{BIC}_M=n\ln\frac{\mathrm{RSS}_M}{n}+q_M\ln n,\qquad q_M=2+18\,(M+1),
```

with $n$ samples in the block, nine harmonics and the weighted residual sum of squares
$\mathrm{RSS}_M$. The order with the smallest value wins.

> [!NOTE]
> Fast and strong modulation (1.5 Hz and more at 50 % depth) is only partly removed. In synthetic
> tests 1.4 to 3.8 µV remained. More about the limits is on
> [s09](../software/s09_mains_removal.md).

### 2.3 Band-pass

**Question and idea.** Which part of the signal comes from the muscle? Surface EMG lies between about 20 and
450 Hz. Below that, the signal mostly shows moving electrodes and cables, above it mostly noise. The band-pass
keeps only the range between.

The filter is a 4th-order Butterworth band-pass from 20 to 450 Hz. It runs forward and backward, so it shifts
nothing in time, and the two passes together give −6 dB at the corners. The 20 Hz corner is the
standard remedy for movement artifact (De Luca et al. 2010, J Biomech 43:1573). Artifact above 20 Hz
stays in the signal, which is why the next step exists.

### 2.4 Artifact masks

**Question and idea.** Which samples can be trusted? A saturated amplifier or a loose electrode gives values
that no filter can repair. Such samples are marked and left out of every statistic. They are never set to zero
or replaced by invented values. Four rules are evaluated per channel and phase.

| Rule | A sample is hit when | Effect |
|---|---|---|
| `rail` | the raw value reaches 99 % of the ADC full scale | masked |
| `leadoff` | the lead-off detection of the amplifier is set | masked |
| `envelope` | the 150 ms envelope exceeds 3 times the reference contraction | masked |
| `lowfreq` | the 1–20 Hz level exceeds 10 times rest and 3 times the 20–450 Hz level | flagged only |

The mask grows by 0.1 s on both sides of every hit.

**Envelope rule.** The scale is the 95th percentile of the reference contraction (§2.6). The rule
is off when a task exceeded that contraction, because it would then remove real activity.

**Low-frequency rule.** The 1–20 Hz level is a 250 ms moving RMS of the raw signal. The rule only
flags, because its hits show no systematic sign of contamination (§7). Masking them would keep only
951<!-- \numEmgMaskKeptLowfreq --> of 1422<!-- \numEmgMaskCycles --> opener and closer
channel-cycles. The run `biomech sensitivity lowfreq_mask` shows the effect on all results.

### 2.5 Envelope and normalization

**Question and idea.** How strongly is the muscle active at a given moment? The raw EMG swings around zero, so
its plain average says nothing. The root mean square (RMS) over a short window gives a smooth curve of the
signal strength, the envelope. A window of 150 ms is a compromise between a calm curve and a fast response.

Only valid samples enter the envelope $E_n$, so a masked stretch neither raises nor lowers it. It is then
expressed in percent of the channel's reference.

```math
E_n=\sqrt{\frac{\sum_{j}v_{n+j}\,y_{n+j}^2}{\sum_{j}v_{n+j}}},\qquad e_n=100\,\frac{E_n}{R_c}\ [\%]
```

The sums run over the window, $v$ is 1 for a valid sample and 0 otherwise, and $R_c$ is the
reference of channel $c$ (§2.7). $E_n$ is missing where less than half of the window is valid.
The *unmasked* envelope $E^u_n$ is the same RMS over all samples.

The envelope is a measure of electrical activity, not of force. Percent values can be compared between
channels and people only as far as their references can.

### 2.6 Reference contractions (MVC take)

The size of an EMG signal in µV depends on skin, electrodes and tissue, not only on the muscle. Each
participant therefore performs reference contractions, and the task activity is related to them. Masseter and
temporalis use a maximal clench (maximal voluntary contraction, MVC). The digastric uses opening the mouth as
hard as possible without resistance, which is not a true maximum.

| Quantity | Definition |
|---|---|
| `ref_p95_uv` | 95th percentile of the envelope in the reference phase |
| `ref_max1s_uv` | largest 1 s mean of the envelope, used in sensitivity analyses |
| `mvc_max_uv` | largest envelope value in the reference phase |
| `ref_mask_frac_effort` | masked share of the effort samples ($E^u$ at least 25 % of its 95th percentile) |

While the reference phase itself is masked, the envelope rule uses the 95th percentile of $E^u$
in that phase.

### 2.7 Normalization reference, the largest activity recorded

Every channel is normalized to the largest activity recorded for it, in the reference contraction
or in any task (normalization rule, D11).

```math
R_c=\max\bigl(\text{largest envelope in the reference contraction},\ \text{largest envelope in any task}\bigr)
```

The reason is that some reference contractions were not maximal. A percentage of a weak reference would
overstate the activity in the tasks. In
12<!-- \numEmgRefFromTaskDigastric --> digastric channels a task exceeded the reference
contraction. With this rule no normalized value exceeds 100 %.

- The tasks are open-close, protrusion-retrusion, laterotrusion, chewing and free motion. Their
  envelopes are masked without the envelope rule.
- The column `ref_source` says where the maximum came from (`mvc`, `task` or `none`). A channel
  with `task` is flagged, not excluded.
- The reference contraction was 1.78<!-- \numEmgMvcOverTaskMasseter --> times the task maximum for
  the masseter, 2.89<!-- \numEmgMvcOverTaskTemporalis --> times for the temporalis and
  1.20<!-- \numEmgMvcOverTaskDigastric --> times for the digastric (medians over participants).
- The setting `signals.emg.reference` also offers `p95` and `max1s`. Both are reported as
  alternatives.

### 2.8 Rest statistics

The `rest` phase of the motion take gives three levels per channel.

| Quantity | Definition | Used for |
|---|---|---|
| Rest RMS | standard deviation of $y$ over the unmasked samples | rest activity |
| Rest envelope | median of the unmasked envelope $E^u$ | signal-to-noise ratio |
| Rest low-frequency level | median of the 1–20 Hz level | rule `lowfreq` |

### 2.9 Centred windows, filter phase, causal chain

**No time shift.** All filters of the offline chain are zero-phase, and all centred windows have an
odd number of samples, $2\lfloor T f_s/2\rfloor+1$ for a duration $T$. An even window would shift
the signal by half a sample.

**Causal chain.** The offline chain reads future samples. Quantities that stand for a real-time
controller use the causal chain of the live viewer instead
([s04](../software/s04_emg_signal_processing.md)). These are the causal onset times and the
closer-release detector on an05.

- The causal filter starts 2 s before each phase, and this warm-up is discarded.
- Masked samples are replaced by the last valid sample before filtering, so an artifact does not
  ring through the filter. They are masked again afterwards.

## 3. Usability per analysis family

A channel is judged for each kind of analysis, not kept or dropped as a whole. The flags are
defined in [an01](an01_cohort_and_quality.md) §3.

| Flag | Meaning |
|---|---|
| `usable_shape` | signal-to-noise ratio of at least 6 dB |
| `usable_amplitude` | also at most 10 % of the reference effort masked |
| `rest_noise_limited` | rest RMS above 20 µV, reported only |
| `lowfreq_flag` | more than 10 % of the task and rest samples hit by `lowfreq`, reported only |

| Analysis | Channels used |
|---|---|
| Activation, mixed model, clench indices | `usable_amplitude` |
| Co-contraction, waveforms, spectra across participants | `usable_shape` |
| Rest activity | all in µV, `usable_amplitude` in % |
| Activity relevance (§4.1) | all, shown with the signal-to-noise ratio |
| Onset timing | decided per cycle (an05 §3) |
| Decoding | all, only `rail` and `leadoff` masked |

**Channel-cycles.** A channel is left out of a movement cycle when more than 10 % of the cycle's
samples are masked. All 1422<!-- \numEmgMaskCycles --> opener and closer channel-cycles of
open-close and chewing pass. Shorter masked gaps are bridged linearly in the waveforms only.

## 4. Outcomes

All outcomes are computed per participant first and then summarized over the cohort. The summaries,
confidence intervals and tests are defined in [an07](an07_statistics.md).

**Activation.** Per task and muscle the median and the 95th percentile of $e_n$.

**Mixed model.** How much of the activation is due to the task and how much to the muscle? The values of one
participant belong together, since some people are more active everywhere. The model gives each participant an
own level $u_p$ and estimates the effects of task and muscle on top of it. The `rest` phase is left out.

```math
\ln\bigl(\max(\text{median}_{pjm},\,0.1)\bigr)=\mu+\alpha_j+\gamma_m+(\alpha\gamma)_{jm}+u_p+\varepsilon_{pjm}
```

Here $p$ is the participant, $j$ the task and $m$ the muscle. $\mu$ is the overall level, $\alpha_j$ and
$\gamma_m$ the effects of task and muscle, $(\alpha\gamma)_{jm}$ their interaction and $\varepsilon$ the
residual. The median is in %, and the logarithm turns effects into ratios. The fit needs at least 5
participants. A fit without finite likelihood and standard errors is reported as not
converged.

**Clench indices.** Is the clench symmetric, and which muscle dominates? The indices compare the 95th
percentiles of the clench in µV. They set right ($R_m$) against left ($L_m$), and mean masseter ($\bar M$)
against mean temporalis ($\bar T$). Zero means balance, a positive value more activity on the right or in the
masseter.

```math
\mathrm{asym}_m=100\,\frac{R_m-L_m}{R_m+L_m},\qquad \mathrm{AcI}=100\,\frac{\bar M-\bar T}{\bar M+\bar T}
```

A participant counts only if all four closers are amplitude-usable and reached their maximum in
the clench.

**Co-contraction index.** Do openers and closers work at the same time? The index is the shared part of opener
activity $O_n$ and closer activity $C_n$ in a cycle. It is 0 % when they take turns and 100 % when both are
equally active all the time. $O_n$ and $C_n$ are the means of the shape-usable channels, in %. The index is also
given for the opening and the closing half.

```math
\mathrm{CCI}=200\,\frac{\sum_n\min(O_n,C_n)}{\sum_n(O_n+C_n)}\ [\%]
```

**Cycle waveforms.** Each valid cycle of open-close and chewing with at least 0.1 s of EMG is
resampled to 101 points.

**Waveform tests.** Where in the cycle do two curves differ? Testing each of the 101 points alone would give
many false alarms. Statistical parametric mapping (SPM) tests the curve as a whole and reports the stretches
that differ (α = 0.05, [an07](an07_statistics.md) §10). Two paired *t* tests on participant means are
confirmatory, with Holm correction and at least 5 participants.

1. Left against right masseter over the chewing cycle.
2. Openers against closers over the open-close cycle, each scaled to its own maximum.

Differences between participants (analysis of variance) and left-right tests within participants
are descriptive.

### 4.1 Activity relevance

**Question and idea.** Is a muscle really active in a task? In unloaded tasks some muscles stay near rest, and a
small value there is noise, not activation. Each muscle is therefore marked as **active** or **near rest** per participant and task. Near-rest
values are marked in figures and tables, never dropped (activity rule, D19).

```math
\text{active}\iff Q_{95}(e)\ \ge\ \max\bigl(\mu_\text{rest}+3\,s_\text{rest},\ 5\,\%\bigr)
```

$Q_{95}(e)$ is the 95th percentile of the normalized envelope in the task, $\mu_\text{rest}$ and
$s_\text{rest}$ are its mean and standard deviation at rest. In open-close, for example, the right
masseter is active in 11<!-- \numActiveMasseterROpenClose --> participants and the right digastric
in 13<!-- \numActiveDigastricROpenClose -->.

## 5. Frequency domain

**Question and idea.** Which frequencies does the EMG contain, and do they differ between muscles and people?
The spectrum splits the signal into its frequencies and shows how much power each one carries. One spectrum of
a short piece is very noisy, so the spectra of many pieces are averaged. This analysis is exploratory
(frequency content and movement bandwidth, X1).

**Spectrum.** The power spectral density $P(f)$ is the mean over 0.5 s segments with a Hann window
and 50 % overlap, which gives 2 Hz resolution. A segment with any masked sample is skipped.

**Descriptors.** All use the bins from 20 to 450 Hz.

- The mean frequency is $\mathrm{MNF}=\sum f\thinspace P(f)\thinspace /\sum P(f)$.
- The median frequency (MDF) is the first bin at which half of the power is reached.
- Band shares are the power in 20–50, 50–100, 100–200 and 200–450 Hz over the total.

**Spread.** Per task and muscle the standard deviation of the mean frequency between participants
is divided by the pooled standard deviation between segments within participants. Spectral shape
depends on electrode placement and tissue as much as on the muscle.

**Tests along frequency.** SPM runs on the log share of the power in 44 bins of 10 Hz from 20 to
460 Hz. It compares left and right masseter in chewing and the participants with each other.

**Display products.** The raw and mains-free spectra and the 2 s examples of each step are only
drawn in the data views ([an10](an10_data_atlas.md)). Their mains step uses a constant hum
amplitude per block, not the order chosen in §2.2.

## 6. Parameters

The settings are in `software/biomech/biomech/etc/biomech.yaml` under `signals.emg`,
`stages.emg` and `stages.emg_relevance`. The dataset study overrides none of them.

| Key | Value | Meaning |
|---|---|---|
| `nominal_line_hz`, `line_hz_window_s` | 50 Hz, 60 s | line frequency (§2.1) |
| `line_hz_per_phase` | true | refine it per phase |
| `robust_mains`, `mains_amp_order` | true, `auto` | mains fit (§2.2) |
| `bandpass_hz`, `filter_order` | 20–450 Hz, 4 | band-pass |
| `envelope_s` | 0.15 s | envelope window |
| `reference` | `max_recorded` | normalization (§2.7) |
| `mask.env_factor`, `mask.rail_frac` | 3, 0.99 | rules `envelope` and `rail` |
| `mask.lf_factor`, `mask.lf_ratio` | 10, 3 | rule `lowfreq` |
| `mask.lf_band_hz`, `mask.lf_window_s` | 1–20 Hz, 0.25 s | low-frequency level |
| `mask.dilate_s` | 0.1 s | growth of the mask |
| `mask.analysis_rules` | `rail`, `leadoff`, `envelope` | rules that mask |
| `cycle_mask_max` | 0.10 | largest masked share of a channel-cycle |
| `k_sd`, `min_pct` | 3, 5 % | activity rule (§4.1) |

## 7. Low-frequency mask validation

This exploratory check asked whether samples hit by the `lowfreq` rule are still contaminated
after the band-pass. There is no systematic sign of it, but the result is not clear-cut.

- Each channel and task is cut into 0.25 s windows. *Hit* windows have more than half of their
  samples hit by the rule, *clean* windows have no hit of any rule.
- Two measures are compared, the power share in 20–40 Hz and the mean frequency. The rule is
  called conservative when both medians of the hit windows lie within the interquartile range of
  the clean windows.
- Hit windows tend to fall into movement and clean windows into holds, so activity confounds the
  comparison.

In run r24a, 137 channel-task pairs qualified and 54 % of them were conservative. The median <!-- num-ok: record of run r24a -->
differences were +0.003 in the 20–40 Hz share and +2.7 Hz in mean frequency. <!-- num-ok: record of run r24a -->
The other pairs did not meet the criterion, but the median differences are close to zero, so the hits
do not shift the signal in one direction.

## Where it is in the code

Paths are relative to `software/biomech/biomech/`, the mains fit is in `software/jtsmm/jtsmm/`.

| Step | File |
|---|---|
| Line frequency, mains fit | `emg/mains.py` (jtsmm) |
| Chain, references, rest levels | `emg/pipeline.py`, `emg/prepare.py` |
| Artifact masks, masked envelope | `emg/artifacts.py` |
| Causal chain | `emg/causal.py` |
| Outcomes per participant (stage `emg`) | `emg/analysis.py`, `spectral.py` |
| Activity rule (stage `emg_relevance`) | `emg/relevance.py` |
| Cohort tables (stage `stats_emg`) | `stats/cohort_emg.py` |

## See also

- [s04 EMG signal processing](../software/s04_emg_signal_processing.md), the live chain
- [cv03 EMG setup and MVC](../calibration_validation/cv03_emg_setup_mvc.md), electrodes and
  reference contractions
- [an05 timing](an05_timing_and_onsets.md), onsets and decoding
- [an07 statistics](an07_statistics.md), intervals and tests
- [Glossary of codes](README.md#glossary)

<!-- docs-reviewed: 2026-12-30 -->
