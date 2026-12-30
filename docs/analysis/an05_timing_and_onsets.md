<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# an05 — Onsets, EMG-to-motion lead, intent labels and decoding

How the dataset study times muscle activity against jaw motion, labels movement intent and
decodes it. The page defines the muscle and mechanical onsets, the lead of muscle activity over
motion (C2) with its shift null, the detector-free group envelopes, the causal closer-release
detector, the post hoc order of muscle and motion events, the intent labels with their validity
check, and the decoding. Values come from the paper store (run r24a), 13 adults. The
pre-specified lead is **not confirmed**. In open-close the digastric onset preceded the
mechanical onset by `\numLeadOpenFirst` (108 ms) with the first-onset rule and by
`\numLeadOpenDrive` (49 ms) with the driving-burst rule (Holm p `\numLeadOpenFirstPHolm` / `\numLeadOpenDrivePHolm` (0.023 / 0.23)), and the search window
alone produced larger leads (`\numLeadOpenFirstNull` / `\numLeadOpenDriveNull` (327 / 221 ms)).
Code in `software/biomech/biomech/timing/`, `labels/` and `software/ml/`.

## At a glance

| Result (13 adults, run r24a) | Value | § |
|---|---|---|
| **Opening lead, first onset** | open-close `\numLeadOpenFirst` (108 ms), Holm p `\numLeadOpenFirstPHolm` (0.023), chewing `\numLeadChewFirst` (245 ms), Holm p `\numLeadChewFirstPHolm` (0.023) | 3 |
| **Opening lead, driving burst** | open-close `\numLeadOpenDrive` (49 ms), Holm p `\numLeadOpenDrivePHolm` (0.23), chewing `\numLeadChewDrive` (38 ms), Holm p `\numLeadChewDrivePHolm` (0.055) | 3 |
| **Window bias** (median lead of shifted EMG) | open-close `\numLeadOpenFirstNull` / `\numLeadOpenDriveNull` (327 / 221 ms), chewing `\numLeadChewFirstNull` / `\numLeadChewDriveNull` (323 / 216 ms). Every observed lead lies below its null | 3.0 |
| **Usable opener channel-cycles** | `\numDataCTwoUsable` (134) of `\numDataCTwoChannelCycles` (472) (`\numDataCTwoUsableShare` (28 %)), `\numDataCTwoActiveStart` (301) dropped at the start gate | 3 |
| **Group envelopes** | open-close closer release `\numReqCloserRelease` (70 ms) before the opening onset, digastric rise `\numXTwoDigastricRise` (80 ms) after it | 3.1 |
| **Causal closer release** | open-close openings detected `\numXThreeDetectedOpenClose` vs `\numXThreeChanceOpenClose` (80 vs 61 %) at chance, anticipation below its chance level | 3.2 |
| **Order of muscle and motion events** | decision `\numCTwoEDecision` ("not shown", the order was not demonstrated), closers before closing `\numCTwoEHOne` (−26 ms), p `\numCTwoEHOneP` (0.615) | 3.3 |
| **Intent-label validity** | Cohen's κ, participant median `\numLabelKappaMedian` (0.72) against the planned 0.8, boundary-tolerant `\numLabelKappaBoundary` (0.93) | 4.1 |
| **Decoding** | results in [ml05 §9](../ml/ml05_evaluation.md) | 5 |

**Abbreviations.** EMG electromyography, IMU inertial measurement unit, TKEO Teager–Kaiser
energy operator, RMS root mean square, SD standard deviation, IQR interquartile range, BCa
bias-corrected and accelerated (bootstrap), CI confidence interval, IUT intersection-union test,
MVC maximal voluntary contraction, LOSO leave one subject out, SVM support vector machine, LDA
linear discriminant analysis.

**Elsewhere.** EMG cleaning, envelopes and masks are in [an03](an03_emg_processing.md) §2, the
optical opening angle and the cycles in [an02](an02_frames_and_kinematics.md) §3–§4, the IMU
angle, ω and the relative acceleration in [an04](an04_imu_processing.md) §4–§5. The generic
statistics (BCa interval of the median, Wilcoxon, Holm, Monte-Carlo p, intersection-union,
Friedman) are in [an07](an07_statistics.md). The decoding specification is in
[docs/ml](../ml/README.md). Change-log codes are explained in the
[glossary](README.md#glossary) and listed in the
[change log](../../experiments/dataset_study/change_log.md).

## 0. Notation

| Symbol | Meaning |
|---|---|
| $f_s$ | EMG sampling rate (4 kHz). $n$ sample index, $N$ samples of a phase, $T = N/f_s$ phase length (s) |
| $x[n]$ | cleaned (band-passed, mains-free) EMG of one channel, µV, NaN where masked (an03 §2) |
| $\Psi[n]$ | Teager–Kaiser energy, $x[n]^2 - x[n-1]\,x[n+1]$ |
| $s[n]$ | detector signal (non-negative) that a detector thresholds |
| $\mathcal R$ | the channel's labelled `rest` phase. $\bar s_{\mathcal R}$, $\mathrm{SD}_0(s_{\mathcal R})$ mean and SD (ddof 0) of $s$ over $\mathcal R$ |
| $\eta$ | detector threshold, $k_{\mathrm{sd}} = 3$ |
| $w_\tau$ | odd length of a centred smoother of duration $\tau$, $w_\tau = 2\lfloor \tau f_s/2 \rfloor + 1$ (`odd_window`), $h_\tau = (w_\tau-1)/2$ |
| $n_\tau$ | $\mathrm{round}(\tau f_s)$, used as $n_{\mathrm{on}}, n_{\mathrm{off}}, n_{\mathrm{edge}}$ for 25, 50, 50 ms |
| $\theta_{\mathrm{quat}}(t)$, $\theta_{\mathrm{opt}}(t)$ | IMU (calibrated relative quaternion) and optical opening angle relative to the closed pose, deg (an04 §4, an02 §3) |
| $\omega(t)$ | opening angular velocity $\mathrm d\theta_{\mathrm{quat}}/\mathrm dt$ (odd 5-sample centred mean), deg/s, 200 Hz grid |
| $\alpha(t)$ | signed angular acceleration $\mathrm d^2\,\mathrm{LP}_{15}(\theta_{\mathrm{quat}})/\mathrm dt^2$, deg/s² |
| $a_{\mathrm{rel}}(t)$ | jaw-minus-head linear acceleration magnitude, m/s² (§2) |
| $\sigma_d$ | direction sign, $+1$ opening, $-1$ closing |
| $t_\omega, t_{\mathrm{acc}}, t_{\mathrm{opt}}, t_\alpha$ | mechanical onsets from $\omega$, $a_{\mathrm{rel}}$, $\theta_{\mathrm{opt}}$, $\alpha$. $t_{\mathrm{mech}} = \min(t_\omega, t_{\mathrm{acc}})$ |
| $t_{\mathrm{on}}$, $t_{\mathrm{dec}}$ | offline EMG onset, causal decision time |
| $L$ | lead $= t_{\mathrm{event}} - t_{\mathrm{on}}$ (ms, $> 0$ means EMG first) |
| $\Delta_j$ | $j$-th circular shift of the EMG against the motion (samples), $\Delta_j = \mathrm{round}(U_j f_s)$, $U_j \sim \mathcal U[1\,\mathrm s,\ T - 1\,\mathrm s]$ |
| $M$ | number of surrogates (200) |
| $a_k$ | anchor of cycle $k$ for the cycle-shuffle surrogate |
| $\mathrm{IQR}(\cdot)$ | $Q_{75} - Q_{25}$ (numpy linear percentiles) |
| $\pi, \mu, \sigma$ | share, location and SD of the time-locked mixture component |
| $\delta$ | bias margin of the location test, `\numCTwoEDelta` (17 ms) |
| $p_{\mathrm{MC}}$ | Monte-Carlo p value $(1 + \#\{\text{null} \preceq \text{obs}\})/(1 + M')$, $M'$ finite null values |
| $E(t)$ | closer group envelope, dB re rest |
| $\kappa$, $p_o$, $p_e$ | Cohen's kappa, observed and chance agreement |
| $\mathbf x$, $y$, $\hat y$ | a decoding window's feature vector, true and predicted class (7 classes) |

## 1. Onset detectors (`jtsmm/emg/onset.py`)

**Input.** One channel in the analysed window (§3), masked samples NaN. The offline detector
reads the zero-phase cleaned signal (an03 §2), the causal twin the causally cleaned signal of
the same samples (causal EMG chain, an03 §2.9). `detect_onsets` sets NaN to 0 before it
computes the detector signal, and a NaN sample never counts as above threshold. A window
shorter than 16 samples gives no onsets.

**Detector signals** (`detector_signal`), offline (centred, zero-phase) and causal (trailing,
single pass):

$$
\begin{aligned}
\text{tkeo:}\quad & \Psi[n] = x[n]^2 - x[n-1]\,x[n+1]\ \ (\Psi[0]=\Psi[1],\ \Psi[N-1]=\Psi[N-2]),\\
& s[n] = \frac{1}{w_{20}} \sum_{j=-h_{20}}^{h_{20}} \lvert\Psi[n+j]\rvert \quad\text{(offline)},\qquad
  s[n] = \frac{1}{n_{20}} \sum_{j=0}^{n_{20}-1} \lvert\Psi[n-j]\rvert \quad\text{(causal)},\\
\text{hodges\_bui:}\quad & s = H_{50} * \lvert x\rvert,\ \ H_{50} = \text{2nd-order Butterworth low-pass at 50 Hz (sosfiltfilt / sosfilt)},\\
\text{envelope:}\quad & s[n] = \Big(\frac{1}{w_{50}} \sum_{j=-h_{50}}^{h_{50}} x[n+j]^2\Big)^{1/2}\ \text{(offline)},\ \text{trailing over } n_{50} \text{ samples (causal)}.
\end{aligned}
$$

The centred smoothers use the odd length $w_\tau$, because an even centred boxcar shifts the
signal by half a sample (odd smoothing windows erratum). Edges use `mode="nearest"`. The causal
boxcar (`lfilter`, zero initial state) keeps $n_\tau$. The TKEO looks one sample ahead
($x[n+1]$), also in the causal twin.

**Threshold.** Mean plus $k_{\mathrm{sd}}$ SD of the detector signal over the channel's
labelled `rest` phase (`baseline_signal`, each chain on its own rest signal):

$$
\eta = \bar s_{\mathcal R} + k_{\mathrm{sd}}\,\mathrm{SD}_0(s_{\mathcal R}),\qquad
\eta_\Psi = \overline{\lvert\Psi\rvert}_{\mathcal R} + k_{\mathrm{sd}}\,\mathrm{SD}_0(\lvert\Psi\rvert_{\mathcal R}),
$$

with $\eta_\Psi$ the unsmoothed TKEO threshold of the refinement below. Each NaN-free run of the
rest phase is processed on its own and the detector values are pooled (`baseline_values`, masked
samples in the ensembles erratum). Runs shorter than $\max(\mathrm{round}(0.05\,f_s), 16)$
samples are skipped. Before, the runs were concatenated and the seam transients raised the
threshold. A channel needs ≥ 0.5 s of valid rest in both chains (`MIN_REST_S`,
`biomech.timing.lead.build_detector`), otherwise it gets no threshold and is skipped. With fewer
than 8 pooled values there are no onsets.

**Run rules.** A run is a maximal stretch $[a, b)$ with $s[n] > \eta$ and $x[n]$ finite. Runs
are scanned in order. `last_end` is the end of the last run that counted (initially
$-n_{\mathrm{off}}-1$, so the first run passes rule 4).
1. A run that starts in the first 50 ms ($a < n_{\mathrm{edge}}$, `edge_s`) is a filter edge.
   It is dropped and sets `last_end` $= b$.
2. A run shorter than 25 ms ($b - a < n_{\mathrm{on}}$, `min_on_s`) is dropped and does
   **not** update `last_end`, so blips do not restart the quiet period.
3. Offline only. A run that ends in the last 50 ms and is shorter than $2n_{\mathrm{on}}$ is
   dropped, `last_end` unchanged. The causal detector keeps such runs.
4. Any other run is an onset only if $a - \texttt{last\_end} \ge n_{\mathrm{off}}$ (50 ms). It
   sets `last_end` $= b$ either way, so a run rejected for being too close still extends the
   busy period.

**Onset index of an accepted run.**

| Detector | Offline onset | Causal decision |
|---|---|---|
| `tkeo` (primary) | $\hat n = \min\{n \in [a - h_{20},\ a + h_{20}] : \lvert\Psi[n]\rvert > \eta_\Psi\}$ ($h_{20}$ = 10 ms), $a$ if the set is empty (synthetic error ≤ 10 ms) | $a + n_{\mathrm{on}} - 1$ |
| `hodges_bui` | $a$ (about 10 ms early from the zero-phase spread), `smooth_s` unused | $a + n_{\mathrm{on}} - 1$ |
| `envelope` | $\min(a + h_{50},\ b - 1)$, $h_{50}$ = 25 ms | $a + n_{\mathrm{on}} - 1$ |

The causal decision is the sample at which the run has lasted 25 ms, without refinement. The
residual biases differ by detector on purpose, and the spread across the three is reported as a
sensitivity (specification curve, an07).

**Parameters.** `stages.timing.k_sd` = 3 is the only yaml value. `OnsetParams` defaults are
`min_on_s` 25 ms, `min_off_s` 50 ms, `smooth_s` 20 ms, `envelope_s` 50 ms, `edge_s` 50 ms.
Code `onset.py:detector_signal`, `baseline_values`, `baseline_stats`, `detect_onsets`.

## 2. Mechanical onset (`biomech/timing/lead.py`)

**What.** The time the jaw starts to move, per `ok` kinematic cycle (an02 §4) and direction, on
the IMU 200 Hz grid, inside a search window from $t_{\mathrm{start}} - 0.3$ s (`pre_s`) to the
peak for opening, and from $t_{\mathrm{peak}} - 0.1$ s (hard-coded) to $t_{\mathrm{end}}$ for
closing. A window with fewer than 10 samples gives no onset.

**Backward rule** (`_backward_onset`). For the samples $v_i$ of the window, peak index $i_p$ and
threshold $\eta$,

$$
i^\ast = \max\{\, i \le i_p : v_i < \eta \ \text{or}\ v_i = \mathrm{NaN} \,\} + 1,
\qquad t = t_{i^\ast}\ \text{if}\ i^\ast \le i_p,
$$

the first sample at or above $\eta$ after the last sample below it, at or before the peak. There
is no onset if no sample up to the peak is below $\eta$ or if the peak itself is below $\eta$.

| Source | Signal $v$ and peak | Threshold $\eta$ |
|---|---|---|
| $t_\omega$ (`t_omega`) | $v = \sigma_d\,\omega$, $i_p = \arg\max v$ in the window | $\max(\texttt{vel\_frac}\cdot v_{i_p},\ 3\,\mathrm{SD}(\omega_{\mathcal R}))$, `vel_frac` = 0.05, SD = `nanstd` over the `rest` phase (`mechanical_baselines`: `omega_noise`) |
| $t_{\mathrm{acc}}$ (`t_acc`) | $v = a_{\mathrm{rel}}$ restricted to $i \le i_p^{\omega}$, $i_p = \arg\max$ of that, evaluated only if $\omega$ has a finite sample | $\mathrm{med}(a_{\mathcal R}) + \texttt{acc\_k}\cdot 1.4826\,\mathrm{MAD}(a_{\mathcal R})$, `acc_k` = 3, over the whole `rest` phase (`acc_thr`) |
| $t_{\mathrm{opt}}$ (`t_opt`) | $v = \sigma_d\,\mathrm d\theta_{\mathrm{opt}}/\mathrm dt$ (`timebase.gradient` on the IMU grid per gap-free segment, needs > 5 finite samples) | $\texttt{vel\_frac}\cdot v_{i_p}$ (no noise floor), cross-check only |
| $t_\alpha$ (event-order family only, never part of $t_{\mathrm{mech}}$) | $v = \sigma_d\,\alpha$ in the search span below (needs ≥ 3 samples, $v_{i_p} > 0$) | $\max(\texttt{alpha\_frac}\cdot v_{i_p},\ 3\,\mathrm{SD}(\alpha_{\mathcal R}))$, `alpha_frac` = 0.05 |

$\omega$ is the gap-aware derivative of the IMU opening angle with an odd 5-sample centred mean
(`imu.omega_smooth_s` = 20 ms at 200 Hz, an04 §5).

**Primary mechanical onset** (pre-specified, unchanged):

$$
t_{\mathrm{mech}} = \min\big(t_\omega,\ t_{\mathrm{acc}}\big)\quad\text{over the finite values}
$$

(`lead.py:analyse`). If both are NaN, that cycle and direction are skipped.

**Relative acceleration** (an04 §5, `imu/analysis.py:phase_signals`). With
$\mathbf R_{\mathrm{mta}}, \mathbf R_{\mathrm{cra}}$ the game-rotation-vector orientations of the
jaw and head IMUs in their world frames, $\mathbf f_{\mathrm{mta}}, \mathbf f_{\mathrm{cra}}$
their accelerometer readings and $\mathbf R_z(\psi)$ the calibrated heading offset (an04 §3),

$$
a_{\mathrm{rel}} = \big\lVert \mathbf R_z(\psi)\,(\mathbf R_{\mathrm{mta}}\mathbf f_{\mathrm{mta}} - g\,\mathbf e_z) - (\mathbf R_{\mathrm{cra}} \mathbf f_{\mathrm{cra}} - g\,\mathbf e_z) \big\rVert .
$$

**Known artefact of $t_{\mathrm{mech}}$** (mechanical onset and latency disclosure, kept in the
pre-specified test). $a_{\mathrm{rel}}$ is unsigned and unfiltered, with no lever-arm or
rotation correction. Every tilt error of either IMU leaks a fraction of $g$ into it, and head
motion and the residual motion of the previous closing add to it. In back-to-back cycles it can
stay above its rest threshold from the previous closing, so the onset lies long before the
movement. In the audit of the onset-source sensitivity, $a_{\mathrm{rel}}$ was the earliest
source in 58 % of open-close cycles, typically 15–60 ms before ω and more than 200 ms before ω
in about 20 % (audit record). An early mechanical onset shortens every lead. The group envelopes
(§3.1) are aligned to the same $t_{\mathrm{mech}}$. The source rows `lead_omega_ms` and
`lead_opt_ms` (§3) show the leads without it, and the event-order family (§3.3) uses $t_\omega$.

**α onset** (`mechanical_onsets` with `alpha`, event-order family only).

$$
\alpha(t) = \frac{\mathrm d^2}{\mathrm dt^2}\,\big(H_{15}^{(4)} \ast\ast\ \theta_{\mathrm{quat}}\big)(t),
$$

with $H_{15}^{(4)} \ast\ast$ a 4th-order Butterworth low-pass at 15 Hz applied forward and
backward per finite segment (segments not longer than the padding $3(2n_{\mathrm{sos}}+1)$ stay
NaN), then two gap-aware gradients (`lead.py:alpha_signal`). Search spans:
- Opening ($+\alpha$) from 0.05 s (`alpha_guard_s`) after the last sample before the ω peak at
  which $-\omega$ still exceeds the ω onset threshold (the end of the previous closing, so the
  tooth impact at occlusion is excluded, the window start if there is none), to the ω peak.
- Closing ($-\alpha$, the braking of the opening) from the same cycle's opening $t_\omega$ (the
  window start without one) to the closing ω peak.

The rest noise `alpha_noise` = $3\,\mathrm{SD}(\alpha_{\mathcal R})$ (0 without a rest opening
angle). `alpha_cutoff_hz` = 15, `alpha_order` = 4, sensitivity `alpha_sensitivity_hz` = [10, 20].

**Latency chain** (firmware and host-code audit of the mechanical onset and latency disclosure,
not corrected in the lead). The measured lead is $\hat L = L + b$ with
- The EMG stamped per sample at DRDY (ADS1299, 4 kSPS, not batched), sinc group delay ≈ 0.4 ms
  not corrected ($b$ −0.4 ms).
- The BNO085 accelerometer ≈ 5 ms late (accelerometer against Qualisys, VD17) and the game
  rotation vector ≈ 9.5 ms late against the camera trigger (IMU to optical lag erratum). A late
  mechanical stamp makes the lead too large.
- The 200 Hz onset grid, ≈ +2.5 ms (half a step).

Net $b \approx +5 \ldots +8$ ms in favour of "EMG first", with about ±4–5 ms between
participants. The 6 ms exposure-centre offset of the optics affects only `lead_opt_ms`. The
event-order family includes 8 ms in its margin $\delta$ (§3.3).

**Lag measured per take** (acquisition quality, X11, an20 §3). The jaw IMU's angular speed lags
the optics at the exposure centre by a median `\numAcqImuLag` (3.9 ms) (6 ms more against the
trigger edge). `\numAcqImuLagOutliers` (3) takes lag `\numAcqImuLagOutlierMin` (12.7 ms) to
`\numAcqImuLagOutlierMax` (13.4 ms), about `\numAcqImuLagExcess` (9.1 ms) more, constant within
the take, cause not identified. The pre-specified test keeps the uncorrected chain. The
sensitivity variant `imu_latency` removes each participant's measured lag (the `imu` stage
shifts the IMU stamps), which gives open-close opening leads of `\numLeadOpenFirstImuLat` / `\numLeadOpenDriveImuLat` (134 / 20 ms)
against `\numLeadOpenFirst` / `\numLeadOpenDrive` (108 / 49 ms). They move by more than the
shift because the EMG window is anchored at the mechanical onset, and a few milliseconds change
which burst is first in the window (the window bias of §3.0). <!-- num-ok: rounded difference of the macros above -->
The open-close pattern stays (Holm p `\numLeadOpenFirstImuLatPHolm` / `\numLeadOpenDriveImuLatPHolm` (0.016 / 0.32)). The decision on the chewing
first-onset lead changes, the verdict does not (JNER, robustness).

**Filter phase.** Every offline signal that enters a lead is zero-phase or symmetric (EMG
an03 §2, ω and acceleration an04 §5, optical angle an02 §1), so neither side of $L$ is delayed
by its filter. The causal twins and the release detector use the causal EMG chain on purpose,
against the offline mechanical onset as the reference event.

**Parameters.** `stages.timing`: `vel_frac` 0.05, `acc_k` 3, `pre_s` 0.3. `stages.timing.c2e`:
`alpha_cutoff_hz` 15, `alpha_order` 4, `alpha_frac` 0.05, `alpha_guard_s` 0.05. Code
`lead.py:mechanical_onsets`, `_backward_onset`, `_alpha_onset`, `alpha_signal`,
`mechanical_baselines`.

## 3. Lead and real-time budget

**Window.** Per cycle and direction $[t_{\mathrm{mech}} - 0.6\,\mathrm s,\ t_{\mathrm{mech}} +
0.2\,\mathrm s]$ (`emg_pre_s`, `emg_post_s`). A window with fewer than $0.2 f_s$ EMG samples is
skipped. $i_m$ is the first EMG sample at or after $t_{\mathrm{mech}}$. Both detector runs
(offline and causal) see only this window.

**Onset rules.** Both are always computed, and the tables carry a `rule` column.
- `first`, the frozen plan's rule. The first offline onset anywhere in the window, also after
  $t_{\mathrm{mech}}$, $k = \min O$.
- `drive`, the driving-burst rule (D6, `select_onset`). With $O$ the offline onsets of the
  window and $I_k = [k,\ \max(i_m, k+1))$,

  $$
  k^\ast = \max\Big\{ k \in O,\ k \le i_m :\ \frac{1}{\lvert I_k\rvert}\sum_{n \in I_k} \mathbb 1[s[n] > \eta] \ \ge\ 0.5 \Big\},
  \qquad\text{else}\quad k^\ast = \min\{k \in O : k > i_m\},
  $$

  the last onset up to the movement whose burst is still on for ≥ 50 % of the samples to $i_m$,
  else the first onset after it (a negative lead). The first-onset rule picked earlier,
  unrelated bursts. In the pilot 16 % of its leads lay within 150 ms of the window start.
- `drive_taskbase`, a sensitivity. The rule $k^\ast$ with the threshold from this cycle's own
  first 0.3 s of the window (`TASKBASE_S`, −600 … −300 ms),
  $\eta_{\mathrm{tb}} = \bar s_{\mathrm{pre}} + k_{\mathrm{sd}}\,\mathrm{SD}_0(s_{\mathrm{pre}})$
  pooled over the NaN-free runs of those samples ($\eta_\Psi$ likewise, ≥ $0.2 f_s$ finite
  samples needed). The causal twin takes its threshold from the same 0.3 s of the causal chain.
  It enters the specification curve (3 detectors × 4 mechanical sources × 3 rules) and the
  timing tables, not Fig. 2c. Under it the start gate (below) practically never fires.

`stages.timing.onset_rule` (default `drive`) only picks the rule shown in figures, tables and the
specification curve. Both `first` and `drive` are confirmatory (*Aggregation*).

**Causal decision.** $t_{\mathrm{dec}}$ is the first causal decision index $\ge k^\ast$, so that it
belongs to the same burst, NaN if there is none. It runs on the causally cleaned EMG of the
window. Before the causal EMG chain erratum it ran on the zero-phase signal and still looked
ahead by the filter spread.

**Muscles.** Digastric for opening (primary). Masseter and temporalis for closing, descriptive
(closing-direction leads, D5).

**Per channel-cycle** (table `timing.onsets`, ms, $> 0$ means EMG first):

$$
\begin{aligned}
\texttt{lead\_ms} &= t_{\mathrm{mech}} - t_{\mathrm{on}}, &
\texttt{lead\_omega\_ms},\ \texttt{lead\_acc\_ms},\ \texttt{lead\_opt\_ms} &= t_\omega,\ t_{\mathrm{acc}},\ t_{\mathrm{opt}} - t_{\mathrm{on}},\\
\texttt{causal\_delay\_ms} &= t_{\mathrm{dec}} - t_{\mathrm{on}}, &
\texttt{anticipation\_ms} &= t_{\mathrm{mech}} - t_{\mathrm{dec}}
\end{aligned}
$$

and `lead_alpha_ms` $= t_\alpha - t_{\mathrm{on}}$ (event-order family). The anticipation is the
real-time budget, the margin a causally deciding controller would have before the movement.

**A channel-cycle is usable when all of these hold** (`WindowOnsets.__call__`):
- $t_{\mathrm{on}}$ is finite.
- The start gate. Not `active_at_start`, $\mathrm{median}\big(s[0 : n_0]\big) \le \eta$ with
  $n_0 = \lfloor 0.05 f_s \rfloor$ and the rule's threshold (rest threshold under `first` and
  `drive`, $\eta_{\mathrm{tb}}$ under `drive_taskbase`).
- The burst gate, $\texttt{burst\_db} = 20\log_{10}(A/R) \ge$ 6 dB (`burst_min_db`). $A$ is
  the maximum over the whole −600…+200 ms window of the centred 50 ms masked envelope
  (`masked_envelope`, masked samples left out of the RMS, NaN where < 50 % is valid). $R$ is the
  median over the unmasked `rest` samples of the channel's 150 ms masked envelope
  (`signals.emg.envelope_s`). The two lengths differ, and $A$ is not tied to the selected burst
  (wording of thresholds and exclusions erratum).
- The artifact gate, finite share of the window $> 0.9$ (`stages.timing.min_finite_share`,
  samples outside the analysis mask of an03 §2.4).

**Usable counts.** Of the `\numDataCTwoChannelCycles` (472) digastric opening channel-cycles of
both tasks (TKEO, first-onset rule), `\numDataCTwoUsable` (134) are usable
(`\numDataCTwoUsableShare` (28 %)), and `\numDataCTwoActiveStart` (301)
(`\numDataCTwoActiveStartShare` (64 %)) fail the start gate (`c2_gate_flow`, figure
`emg_usability_flow`). Over the window's first 0.3 s the openers' detector signal sits at about
the rest threshold, per-participant median `\numCTwoTaskbaseDbMedian` (0.4 dB), range
`\numCTwoTaskbaseDbMin` to `\numCTwoTaskbaseDbMax` (−3.8 to 6.0 dB) (in-task baseline). In
back-to-back cycles the digastric does not return to rest, and the first 50 ms lie slightly
above a threshold the in-task level already reaches. The signals themselves pass the
shape-usability QC. The pilot (12 participants) showed the same mechanism, and its bursts that
started after +200 ms biased the usable cycles towards early onsets.

**Aggregation.**
- `timing.summary`. Per pid × task × direction × muscle × detector × rule, the median of each
  column over the usable cycles (`n`, plus `n_total`), no minimum count.
- `stats_timing.timing_cohort` (`stats/cohort_misc.py:per_participant_timing`), per task ×
  direction × detector × rule. Per-participant value (pooled opener channel-cycles, D15,
  `stages.stats_timing.aggregation: pooled`) $\tilde L_i$ = median of the column over
  participant $i$'s usable channel-cycles of the direction's muscle group (digastric L/R for
  opening, masseter and temporalis L/R for closing), so every usable channel-cycle weighs the
  same. A participant needs 3 usable channel-cycles (`stages.stats_timing.min_cycles`). Fewer
  are counted in `n_excluded_min_cycles`. The earlier mean over the group's muscles of the
  `summary` medians is the sensitivity variant `c2_muscle_mean` (`aggregation: muscle_mean`,
  `min_cycles: 1`, an08).
- The cohort gets the median of $\tilde L_i$ with a BCa 95 % CI (an07) for each column. Only
  `lead_ms` and `anticipation_ms` also get a one-sided Wilcoxon signed-rank test of
  $\mathrm{median}(\tilde L) > 0$ (n ≥ 5, `stats.core.wilcoxon_one_sample`, $r = z/\sqrt n$).
- Families (column `family`, `p_holm`). *Confirmatory* are the four opening-lead tests
  (`lead_ms`, opening) of `open_close` and `chewing` under `tkeo` and the rules `first` and
  `drive` (`CONFIRMATORY_RULES`), Holm across the four, so the claim needs both rules.
  *Exploratory* is every other tested row, Holm within its metric. *Descriptive* are the
  untested metrics.
- `timing_usability` holds the means of `usable` and `active_at_start`, and `timing_spec` feeds
  the specification curve (an07).
- Sensitivity variants (`experiments/dataset_study/study.yaml`): `c2_symmetric_window` (±0.4 s),
  `d15_min_cycles_2` / `_5`, `burst_3db` / `burst_10db`, `c2_muscle_mean`, `onset_ksd_5`
  (threshold rest mean + 5 SD, §3.4), `imu_latency` (§2).

Code `lead.py:analyse`, `WindowOnsets`, `select_onset`, `build_detector`,
`stats/cohort_misc.py:per_participant_timing`, `timing_tables`, `_timing_family`.

**Result as JNER reports it** (the lead is **not confirmed**).
The digastric lead lay above zero under the first-onset rule but not under the driving-burst
rule, and it did not exceed the window bias of §3.0.
- Open-close. `\numLeadOpenFirst` (108 ms) `\numLeadOpenFirstCI` ([14, 248]), n =
  `\numLeadOpenFirstN` (9), Holm p `\numLeadOpenFirstPHolm` (0.023), first onset.
  `\numLeadOpenDrive` (49 ms) `\numLeadOpenDriveCI` ([−38, 67]), n = `\numLeadOpenDriveN` (8),
  Holm p `\numLeadOpenDrivePHolm` (0.23), driving burst.
- Chewing. `\numLeadChewFirst` (245 ms) `\numLeadChewFirstCI` ([1, 364]), n =
  `\numLeadChewFirstN` (9), Holm p `\numLeadChewFirstPHolm` (0.023), first onset.
  `\numLeadChewDrive` (38 ms) `\numLeadChewDriveCI` ([−10, 188]), n = `\numLeadChewDriveN` (8),
  Holm p `\numLeadChewDrivePHolm` (0.055), driving burst.
- With the in-task threshold (`drive_taskbase`), which keeps the cycles of the start gate, the
  open-close median lead was below zero for all 12 detector and mechanical-source combinations
  (at most `\numLeadTaskbaseMedianMax` (−18 ms)). In chewing `\numLeadTaskbaseChewingAboveN` (5)
  of the 12 medians lay above zero, up to `\numLeadTaskbaseChewingMax` (38 ms). Neither supports
  a lead.
- Robustness. In `\numRobLeadChanged` (9) of `\numRobRuns` (14) sensitivity runs at least one of
  the four decisions changed. With a 5 SD threshold the open-close leads were
  `\numKsdFiveLeadFirst` / `\numKsdFiveLeadDrive` (49 / −18 ms). The comparison with the shift
  null did not change. Observed minus null lay above zero in `\numRobLeadNullExceeded` (0) of
  `\numRobLeadNullRuns` (14) runs (at most `\numRobLeadNullMaxDiff` (−23 ms)).

### 3.0 Shift null of the lead and what it tests

**Why.** The window is asymmetric (−600 … +200 ms), so a burst unrelated to the movement still
yields a positive lead under the `first` rule. The frozen one-sample test against 0 does not test
the procedure's own null. The shift null (D23) is reported next to the frozen test, which stays
primary and unchanged.

**Null per participant** (`timing/lead.py:pseudo_onset_null`, table `timing.lead_null`).
- Construction, circular shift (shift null in open-close, D23a). Both protocol tasks run as
  continuous cycling (`NULL_SHIFT_TASKS` = `chewing`, `open_close`). With the sorted real
  mechanical onsets $t^{\mathrm{real}}_0 < \dots < t^{\mathrm{real}}_{n-1}$ of the direction,
  pseudo-onset $j = 0, \dots, M-1$ ($M$ = `N_NULL` = 200 per task) is

  $$
  t^{(j)} = t^{\mathrm{real}}_{j \bmod n},\qquad
  \text{window samples}\ \ \big(i^{(j)} - \Delta_j + o\big) \bmod N,\quad o = -n_{\mathrm{pre}}, \dots, n_{\mathrm{post}},
  $$

  with $i^{(j)}$ the first EMG sample at or after $t^{(j)}$ and $n_{\mathrm{pre}},
  n_{\mathrm{post}} = \mathrm{round}(0.6 f_s), \mathrm{round}(0.2 f_s)$. The EMG (zero-phase
  signal, causal chain, cleaned signal and mask together) is circularly shifted within the phase
  by $\Delta_j$ (`surrogates.uniform_shifts`, `surrogates.shifted_windows`). One shift per
  pseudo-onset serves both directions. The original branch with pseudo-onsets ≥ 1 s
  (`NULL_GAP_S`) from every real onset, flagged cycle and phase edge is kept for tasks with
  pauses. This protocol has none (12 of 13 participants had no eligible span).
- Same analysis as the observed cycles (`WindowOnsets`, built once per participant by
  `build_detector`).
- Seed `surrogates.null_seed(participant seed, task)` =
  `default_rng([seed & 0x7FFFFFFF, crc32(task)])`. The participant seed is
  `pipeline.participant_seed(seed, pid)`, a stable 32-bit seed from the study seed and the
  participant id (*Seeds* in [an07](an07_statistics.md)).
- Stored per pid × task × direction × detector × rule. `null_kind` (`circular_shift`),
  `lead_null_ms` $= L_{0,i}$ (median lead over the usable pseudo channel-cycles of the muscle
  group, pooled as in §3), `lead_null_muscle_mean_ms`, `anticipation_null_ms`,
  `usable_null_frac`, `n_null`, `n_null_rows`, `n_null_usable`, `null_span_s` ($T - 2$ s).

**Cohort test** (`stats/cohort_misc.py:null_pairs`, `null_test`, table
`stats_timing.timing_null`, columns on the `lead_ms` rows of `timing_cohort`).
- $d_i = \tilde L_i - L_{0,i}$ (`lead_minus_null_ms`). A null with fewer than 3 usable pseudo
  channel-cycles is NaN.
- One-sided Wilcoxon signed-rank of $d > 0$ (`W_null`, `p_null`, `r_null`, n ≥ 5, an07 §2.1)
  and a one-sided sign-flip permutation test of the mean difference (`p_null_perm`, an07 §3.2,
  $B$ = `N_PERM_NULL` = 10 000, study seed, NaN below 5 pairs).
- Holm within the same families as the frozen test (`p_null_holm`, `p_null_perm_holm`).

**What it tests** (window bias, D34). An unrelated burst lands anywhere in the asymmetric window,
so the null median is a fixed window bias, `\numLeadChewDriveNull`–`\numLeadOpenFirstNull`
(216–327 ms) over tasks and rules. For a true, time-locked lead $L$ the expected difference
observed − null is about $L - 250$ ms, so the one-sided test has essentially no power for
physiological leads of tens of milliseconds. It is calibrated but tests "lead > the window bias
of random bursts", and is reported as a quantification of the window bias. $p_{\mathrm{null}}
\approx 1$ also shows that the observed onsets sit closer to the movement than random bursts
(coupling, not order). The regression case `Spec(lead_ms=+50)`
(`tests/test_r10_c2_null.py::test_positive_lead_has_no_power_against_the_d23_null`) documents
the missing power. The coupling test the question needs is the event-order family (§3.3).

**Onset sources.** The pseudo-onsets are the real $t_{\mathrm{mech}}$, so the null belongs to the
primary source. The source rows (`lead_omega_ms`, `lead_opt_ms`) only re-reference the same EMG
onset and get no null of their own. The per-source nulls once promised by the onset-source
sensitivity were withdrawn with the window-bias reading.

### 3.1 Group envelopes (detector-free timing, `biomech/timing/ensemble.py`)

**What.** The group envelopes (X2) use every cycle. Instead of a single-cycle threshold, the
envelope is averaged over cycles aligned to the mechanical onset, and two events are read off
the participant's median curve.

**Curves.**
- Rest level $R_c$, the median over the `rest` phase of channel $c$'s 50 ms centred masked
  envelope (`ensemble.envelope_s`, odd window, masked samples left out of the RMS, NaN where
  < 50 % is valid and at masked samples). Before the masked-samples erratum they were set to 0.
- Task envelope $\mathrm{env}_c(t)$, built the same way per task.
- Aligned dB curve of cycle $k$ on the grid $\tau \in \{-1000, -995, \dots, 1000\}$ ms
  (`window_ms`, `step_ms` = 5), from the nearest EMG sample within 2.5 ms, else NaN:

  $$
  y_{kc}(\tau) = 20\log_{10}\frac{\max(\mathrm{env}_c(t_{\mathrm{mech},k} + \tau),\ 10^{-9})}{R_c}.
  $$

- Group curve $y_k(\tau) = \mathrm{nanmean}_{c \in G}\, y_{kc}(\tau)$, participant curve
  $Y(\tau) = \mathrm{nanmedian}_k\, y_k(\tau)$, from every `ok` cycle with a mechanical onset,
  including cycles whose single-cycle window was skipped.

**Events** (`rise_time`, `release_time`, a NaN sample is never "below"):

| Event | Group | Definition (`stages.timing.ensemble`) |
|---|---|---|
| agonist **rise** | openers for opening, closers for closing | $b = \mathrm{med}_{\tau \in [-600, -300]} Y$, $\tau_{pk} = \arg\max_{\tau \in (-300, 800)} Y$ (may precede the onset), $\Delta = Y(\tau_{pk}) - b$, $t = g_{i^\ast + 1}$ with $i^\ast = \max\{i < i_{pk} : g_i \ge -600,\ Y(g_i) < b + 0.25\,\Delta\}$ |
| antagonist **release** | closers for opening, openers for closing | $b$ as above, $\Delta = b - \min_{\tau \in [-200, 300]} Y$, $t = \min\{g_i \ge -400 : Y(g_i) < b - 0.5\,\Delta\}$, $-400$ = `base_ms[1]` − `release_lookback_ms` (100 ms) |

If $\Delta < 3$ dB (`min_change_db`) there is no event. `change_db` = $\Delta$ (rise) or
$-\Delta$ (release). $\texttt{lead\_ms} = -t$ ($> 0$ means EMG event first).

**Bootstrap.** Percentile 95 % CI from resampling the cycles (`n_boot` 500,
`default_rng(participant seed)`), only with ≥ 3 cycles, NaN unless > 50 % of the resamples find
an event (`boot_found`). The synthetic ground truth (opener lead 60–120 ms) is recovered within
±40 ms.

**Outputs.** Table `timing.ensemble`, arrays `ensemble__<task>__<direction>__<role>` and
`ensemble__grid_ms`, cohort table `stats_timing.ensemble_cohort` (`cohort_misc.ensemble_cohort`,
median with BCa CI, IQR, `n_found`, `n_before`, one-sided Wilcoxon > 0 with n ≥ 5), dashboard
`timing_ensemble`, rows in Fig. 2c.

**Limits.** The events inherit the early bias of $t_{\mathrm{mech}}$ (§2). There is no chance
null here, the event-order family (§3.3) re-aligns the closer release to $t_\omega$ and tests it
against the circular shift. In back-to-back cycles the base window can fall into the previous
closing, so "release before opening" is not separable from "end of the previous closing"
without the cycle-shuffle check (§3.3).

**Reading and values** (run r24a, `stats_timing.ensemble_cohort`). Self-paced opening starts
with the elevators letting go (gravity and the inferior lateral pterygoid, which surface EMG does
not record, start the motion), and the digastric burst follows. The earliest EMG intent cue for
opening is therefore the closer release. In open-close the opener rise lies
`\numXTwoDigastricRise` (80 ms) after the onset ([20, 190], 12 of 13 after), the closer release
`\numReqCloserRelease` (70 ms) before it, `\numReqCloserReleaseCI` ([10, 150]), 7 of
`\numReqCloserReleaseN` (8) before, p = 0.008. In chewing the closer release lies 265 ms before
the onset ([50, 325], n = 7, p = 0.008). JNER reports these envelopes descriptively.

Code `ensemble.py:analyse`, `aligned_db`, `rise_time`, `release_time`, `ensemble_events`,
`stats/cohort_misc.py:ensemble_cohort`.

### 3.2 Causal closer-release detector (`biomech/timing/release.py`)

**What.** What a real-time controller could use from the group envelopes, a detector that sees
only past samples (causal closer-release detector). Parameters (`stages.timing.release`) were
fixed before the pilot data were analysed.

- **Input.** The causally cleaned EMG of each task (an03 §2.9, tracking mains canceller and
  causal band-pass from a 2-s warm-up, analysis mask applied after filtering), so every step uses
  past samples only (causal EMG chain erratum).
- **Envelope** (`causal_db`), per closer $c$ (masseters, temporales) a trailing moving RMS over
  $n_w = \mathrm{round}(0.05 f_s)$ samples without masked samples,

  $$
  \mathrm{env}_c[n] = \Big(\frac{\sum_{j=0}^{n_w-1} v_c[n-j]\,x_c[n-j]^2}{\sum_{j=0}^{n_w-1} v_c[n-j]}\Big)^{1/2},\qquad
  E[n] = \frac{1}{\lvert C\rvert}\sum_{c} 20\log_{10}\frac{\max(\mathrm{env}_c[n], 10^{-9})}{R^{\mathrm{causal}}_c},
  $$

  with $v_c$ = 1 for valid samples, NaN where $\sum v_c < 0.5\,n_w$, the mean over the closers
  with a value, and $R^{\mathrm{causal}}_c$ the median of the 50 ms masked envelope of the
  causally cleaned `rest` phase.
- **Baseline** (`detect`), a lagged running median on a 10 ms decimated copy $E_d[m] = E[m\,q]$,
  $q = \mathrm{round}(0.01 f_s)$,

  $$
  E_{\mathrm{base}}[n] = \mathrm{median}\big\{E_d[m] :\ m_n - l - W + 1 \le m \le m_n - l\big\},\quad
  m_n = \lfloor n/q \rfloor,\ l = \lfloor n_{0.3}/q \rfloor,\ W = \lfloor (n_{0.6} - n_{0.3})/q \rfloor,
  $$

  about $[t - 0.59, t - 0.30]$ s (`base_lo_s` 0.3, `base_hi_s` 0.6), lagged so the drop does not
  lower it. NaN values of $E$ hold the last valid value, values before the first valid one take
  that value, and a baseline window ending before it gives no decision (gaps in the release
  detector erratum, before which NaN took the median of the whole phase).
- **Decision.** $b[n] = \mathbb 1\big[E[n] \le E_{\mathrm{base}}[n] - \texttt{drop\_db}\big]$
  (3 dB). A decision at the sample where a run of $b = 1$ reaches $\mathrm{round}(
  \texttt{hold\_s}\,f_s)$ samples (30 ms), more than `refractory_s` (0.3 s) after the previous
  decision.
- **Per opening cycle** (mechanical onsets of §2). The first decision in
  $[t_{\mathrm{mech}} - 0.6\,\mathrm s,\ t_{\mathrm{mech}} + 0.2\,\mathrm s]$, giving
  $\texttt{anticipation\_ms} = t_{\mathrm{mech}} - t_{\mathrm{dec}}$ and `detected`.
- **False releases.** Decisions with no opening onset in $[t_{\mathrm{dec}} - 0.2,\
  t_{\mathrm{dec}} + 0.6]$ s, $\texttt{false\_per\_min} = n_{\mathrm{false}} /
  ((t_{\mathrm{last}} - t_{\mathrm{first}})/60\,\mathrm s)$.
- **Chance level** (`chance_level`). The decision train is shifted circularly within the task
  phase, $t \mapsto t_0 + ((t - t_0 + U_j) \bmod T)$, by $M$ = 200 shifts $U_j \in [1\,\mathrm s,
  T - 1\,\mathrm s]$ (`surrogates.uniform_shifts`, `shift_times`), and scored against the real
  onsets with the same window. `chance_detected_frac` is the detected share over all shifts ×
  onsets, `chance_anticipation_ms` the median anticipation of the detected ones. The continuous
  cycling leaves no span ≥ 1 s from every onset, so the pseudo-onset branch is kept only for
  tasks with pauses (§3.0). Seed `default_rng(participant seed)` from the study seed (an08 §1),
  the same for every task and sweep setting. With
  `\numXThreeFalsePerMinOpenClose` / `\numXThreeFalsePerMinChewing` (26 / 21) false releases
  per minute a chance decision often falls in the 0.8-s window, which biases the anticipation
  early.
- **Cohort** (`stats/cohort_misc.py:release_cohort`, table `stats_timing.release_cohort`, per
  task × setting). Median anticipation with BCa CI and a one-sided Wilcoxon > 0,
  `detected_frac_median`, `chance_detected_frac_median`, `detected_minus_chance_median`,
  `false_per_min_median`, and the two-sided paired signed-rank test of the anticipation against
  `chance_anticipation_ms` (`_vs_chance`).
- **Sweep.** `drop_db` ∈ {2, 3, 6} dB × `hold_s` ∈ {20, 30, 50} ms, the frozen setting (3 dB,
  30 ms) marked `primary`.
- **Tables.** `timing.release` (per cycle), `timing.release_summary` (per participant × task ×
  setting), `stats_timing.release_cohort`. Shown as the row "causal release" in Fig. 2c and in
  the requirements table.

**What carries a statement.** The anticipation is below its chance level,
`\numReqCausalRelease` (103 ms) against `\numXThreeAnticipationChanceOpenClose` (229 ms), paired
p `\numXThreeAnticipationVsChancePOpenClose` (0.017) in open-close. A decision unrelated to the
opening anticipates more than the real one, so the anticipation is no evidence of an early cue.
Only the detection rate above chance carries a statement, `\numXThreeDetectedOpenClose` vs `\numXThreeChanceOpenClose` (80 vs 61 %) in
open-close and `\numXThreeDetectedChewing` vs `\numXThreeChanceChewing` (78 vs 67 %) in chewing
("detection, not anticipation").

**Relation to the replay** (§5). The stream replay runs one causal filter continuously from the
stream start (mains frequency from the pre-roll) instead of restarting per task, and has its own
rest level (ml08 §4). Its chance level uses the same circular shift with the participant seed
(chance level of the replay erratum).

Code `release.py:causal_db`, `detect`, `_decisions`, `evaluate`, `chance_level`, `analyse`,
`stats/cohort_misc.py:release_cohort`, `_vs_chance`.

### 3.3 Order of muscle and motion events (post hoc)

**Status.** A post hoc family (order of muscle and motion events, the event-order family),
specified before computing (2026-10-30) and validated on synthetic data before any real-data
run. The pre-specified lead rows and their verdict are unchanged. Seen before the entry were the
closing leads of both tasks and the group-envelope release values, so the primary endpoint is
defined task-pooled. Every artefact labels it post hoc. Code `timing/c2e.py` (per participant,
stage `timing`), `timing/surrogates.py`, `timing/locking.py`, `timing/coupling.py`,
`timing/changepoint.py`, `stats/cohort_c2e.py` and `stats/families.py` (cohort,
`stats_timing`). Parameters `stages.timing.c2e` in `etc/biomech.yaml`.

**Why.** The pre-specified test probes the digastric for opening, but self-paced opening starts
with closer relaxation (and the unrecorded inferior lateral pterygoid). Its mechanical onset is
biased early (§2), its gates differ between rules (§3), and its null measures the window bias,
not coupling (§3.0). The family asks the physiologically predicted questions (closers before
closing, closer release before opening) with a primary event free of $a_{\mathrm{rel}}$ and a
test of time-locking against surrogates.

#### Building blocks

- **Mechanical events** (`c2e.cycle_events`, per `ok` cycle in time order, `mechanical_onsets`
  of §2). $t_\omega$ is the primary event. $t_\alpha$ at 15 Hz (10 / 20 Hz as sensitivity) is
  the mechanistic event, $t_{\mathrm{opt}}$ the optical cross-check. Cycle-shuffle anchors are
  $a_k^{\mathrm{open}}$ = `opening_anchor`, the end (`t_end_us`) of the cycle just before in
  time order among all detected cycles of the task, `ok` or flagged (`prev_end_us`, NaN for
  the first cycle), and $a_k^{\mathrm{close}}$ = `closing_anchor`, the same cycle's opening
  $t_\omega$. Before the cycle-shuffle anchor erratum the anchor was the end of the previous
  `ok` cycle, one cycle too early after a flagged cycle (11 of 231 openings, only descriptive
  rows changed).
- **Onsets** (`WindowOnsets.restricted()`, TKEO, `drive_taskbase`, offline only, §1 and §3).
  Window of $n_{\mathrm{pre}} + n_{\mathrm{post}} + 1$ samples around $i_{\mathrm{ref}}$, the
  first EMG sample at or after $t_{\mathrm{event}}$, with the usability gates of §3. With $k$
  the window sample of the selected onset,

  $$
  L = \big(t_{\mathrm{event}} - t_{i_{\mathrm{ref}}}\big) + \frac{n_{\mathrm{pre}} - k}{f_s}.
  $$

  NaN-free windows are evaluated row-wise (`WindowOnsets.batch`, `lead._tkeo_taskbase_rows`,
  identical to the scalar path, `tests/test_r11_c2e_units.py`). Every observed window, including
  the symmetric one, must lie inside the phase ($i_{\mathrm{ref}} - \mathrm{round}(0.6 f_s) \ge
  0$ and $i_{\mathrm{ref}} + \mathrm{round}(0.4 f_s) < N$), otherwise the cycle is not
  evaluated.
- **Further sources in the same windows.** Re-referenced leads $L_{\mathrm{src}} = L +
  (t_{\mathrm{src}} - t_\omega)$ against $t_\alpha$ (15 / 10 / 20 Hz) and $t_{\mathrm{opt}}$
  where finite, the changepoint onsets (below), and the symmetric window ±0.4 s
  (`symmetric_window_s`, the pre-stated fallback).
- **Circular-shift surrogate** (`surrogates.s1_sample_shifts`). $M$ = 200 (`n_surrogates`)
  whole-phase shifts $\Delta_j$ with $U_j \sim \mathcal U[1\,\mathrm s, T - 1\,\mathrm s]$
  (`gap_s`) of the EMG phase (zero-phase EMG, causal chain, cleaned signal and mask together) per
  task. Every real cycle is re-evaluated in every surrogate with the same windows and gates,
  reading sample $(i - \Delta_j) \bmod N$. One shift set serves both directions, every source and
  the release, seed `null_seed(participant seed, "c2e:<task>")`. It keeps the EMG's own
  statistics and destroys every coupling to the motion. Surrogate $j = 0$ is the observed EMG.
- **Cycle-shuffle surrogate** (`surrogates.s2_permutations`, `s2_shuffle`, `n_s2` = 200). With
  anchor $a_k$, EMG event $e_k$ of cycle $k$ (all channels together) and a random permutation
  $\pi$ of the cycles,

  $$
  e^\ast_k = a_k + \big(e_{\pi(k)} - a_{\pi(k)}\big).
  $$

  It keeps everything locked to the rhythm and destroys only the locking to the upcoming onset.
  Seeds `"c2e:s2:<task>:<direction>"` and `"c2e:s2rel:<task>"`.
- **Bias margin** $\delta$, the synthetic location bias of the mixture at a true lead of 0
  (gate G4, 8.6 ms, 8.4–9.1 ms over the simulated leads) plus the 8 ms latency chain (§2),
  rounded up to `\numCTwoEDelta` (17 ms) (`delta_ms`, stored in the `c2e_cohort` column
  `bias_margin_ms`). It was fixed by the synthetic gate before any real-data run.
- **Intersection-union test** (`families.iut`). A hypothesis holds only if its locking part (A)
  and its location part (B) both reject, $p_H = \max(p_A, p_B)$ (NaN if either is NaN), a
  level-α test without further correction (an07).

#### Per-participant statistics (`c2e._stats`, `timing/locking.py`, table `timing.c2e_null`)

One row per participant × scope (each task, and `pooled` with the channel-cycles of both tasks
and surrogate $j$ of each task joined) × direction (closing with the closers, primary, opening
with the digastrics) × source (`omega`, `alpha15`, `alpha10`, `alpha20`, `opt`, `cp`, `sym`,
`release`). Units ms, lead > 0 means EMG first. $\mathcal L_0$ are the usable observed leads
(channel-cycles), $\mathcal L_j$ those of surrogate $j$.

- **Usable count** (`c2e._flag`). `ok` with $\lvert\mathcal L_0\rvert \ge$ 5 (`min_usable`),
  `few_usable` with 3–4 (counted, not tested), `too_few` below, plus `no_phase_or_cycles` /
  `no_mechanical_signal`.
- **Locking, part A** (`locking.locking`). A time-locked EMG has a smaller spread than chance,

  $$
  \lambda = \log\frac{\mathrm{IQR}(\mathcal L_0)}{\mathrm{median}_{j \in J}\ \mathrm{IQR}(\mathcal L_j)},\qquad
  p_{\mathrm{lock}} = \frac{1 + \#\{j \in J : \mathrm{IQR}(\mathcal L_j) \le \mathrm{IQR}(\mathcal L_0)\}}{1 + \lvert J\rvert},
  $$

  $J$ the surrogates with ≥ 5 usable leads. Columns `iqr_obs`, `iqr_null_median`, `log_ratio`
  ($\lambda < 0$ means locked), `p_lock`, `n_surr`.
- **Location, part B** (`locking.mixture_location`). Maximum-likelihood fit to $\mathcal L_0$
  (restricted to $[l_o, l_h]$) of

  $$
  f(l) = \pi\,\mathrm{TN}(l; \mu, \sigma, [l_o, l_h]) + (1 - \pi)\,f_{\mathrm{bg}}(l),\qquad
  \mathrm{TN}(l; \mu, \sigma, [l_o, l_h]) = \frac{\phi\big((l - \mu)/\sigma\big)/\sigma}{\Phi\big((l_h - \mu)/\sigma\big) - \Phi\big((l_o - \mu)/\sigma\big)},
  $$

  with the background density of the pooled surrogate leads on a 1-ms grid,

  $$
  f_{\mathrm{bg}}(l) \propto (1 - \varepsilon)\,\frac{\sum_{v} \big[K_h(l - v) + K_h(l - (2l_o - v)) + K_h(l - (2l_h - v))\big]}{\text{norm}} + \frac{\varepsilon}{l_h - l_o},
  $$

  $K_h$ a Gaussian kernel ($h$ = 20 ms, edge reflection), $\varepsilon$ = 0.02, normalised to sum 1
  over the grid and linearly interpolated (uniform without ≥ 2 surrogate leads). $[l_o, l_h]$ is
  $[-200, +600]$ ms for $t_\omega$, widened by the re-reference offsets for α and optical, and
  $[-400, +400]$ ms for the symmetric window. $\sigma \in [5, 150]$ ms. Start from a grid of
  $\mu$ every 5 ms × 8 log-spaced $\sigma$, with $\pi$ from 25 EM fixed-point steps
  $\pi \leftarrow \frac{1}{n}\sum_i \frac{\pi\,\mathrm{TN}(l_i)}{\pi\,\mathrm{TN}(l_i) + (1-\pi) f_{\mathrm{bg}}(l_i)}$
  from $\pi = 0.5$, then L-BFGS-B over $(\mu, \log\sigma, \pi)$ (the grid point is kept if the
  refinement does not improve on it). $\pi <$ 0.1 (`pi_min`) gives $\mu$ NaN
  (`no_locked_component`), fewer than 5 leads `few_leads`. `loglik_gain` $= \ell(\hat\theta) -
  \sum_i \log f_{\mathrm{bg}}(l_i)$. $\mu$ is the location of the time-locked bursts, free of
  the window bias.
- **Fallback statistic.** `median_ms`, `median_null_ms` (pooled surrogate leads) and
  `median_minus_null_ms`. The synthetic gate showed it unusable as a location (bias 96–179 ms),
  so it is a supporting row only.
- **Cycle-shuffle locking** (`locking.s2_iqr`). $L^\ast_{kc} = (t_{\mathrm{event},k} - a_k) -
  (t_{\mathrm{on},\pi(k)c} - a_{\pi(k)})$, usable flags permuted with the onsets,
  `iqr_s2_median`, `p_s2`.
- **Closer release before opening** (`c2e._release`, `ensemble.release_s1`, source `release`,
  table `timing.c2e_release`). The closer group envelope of §3.1 aligned to the opening
  $t_\omega$ (grid points outside the phase are NaN for every shift). From the median curve the
  release time $t$ and depth $D = b - \min_{[-200, 300]} Y$, and per cycle the release times
  $t_k$ (`release_per_cycle`). Statistics are $\texttt{log\_depth\_ratio} = \log\big(D_0 /
  \mathrm{median}_j D_j\big)$ with `p_depth` ($p_{\mathrm{MC}}$ of $D_j \ge D_0$), the locking of
  the per-cycle release leads $-t_k$ (as part A), `median_ms` $= -t$, and the cycle structure,
  the Theil–Sen slope

  $$
  b = \mathrm{median}_{i < j,\ x_i \ne x_j}\ \frac{y_j - y_i}{x_j - x_i},\qquad x_k = t_{\omega,k} - a_k,\ \ y_k = t_{\mathrm{rel},k} - a_k,
  $$

  against the cycle shuffle ($y$ permuted, $x$ fixed, `b_s2`, `b_null_median`, `p_b_s2`).
  $b \approx 1$ means locked to the upcoming opening, $b \approx 0$ locked to the end of the
  previous closing. `x_sd_ms` = $\mathrm{SD}(x)$, because the shuffle has power only with enough
  variation (G6).
- **α-referenced leads.** Descriptive per participant, the mechanistic event.
- **Continuous coupling** (`timing/coupling.py:coupling`, table `timing.coupling`, per task).
  Electromechanical delay between closer activity and the closing acceleration.
  - EMG feature $e(t)$, per closer $\lvert x\rvert$ through a mask-aware centred 5 ms mean
    (`smooth_s`), mean over the closers, nearest sample on the IMU 200 Hz grid (`emg_feature`).
  - Kinematic feature $-\alpha(t)$ from the unfiltered second derivative of
    $\theta_{\mathrm{quat}}$, masked ±50 ms around each occlusion (`occlusion_mask_s`).
  - Both through the same 4th-order 15 Hz zero-phase Butterworth per finite segment (identical
    $\lvert H\rvert^2$, so the relative lag is unbiased), then residualised, $r_z(t) = z(t) -
    \bar z(\varphi(t))$ with the cycle phase $\varphi = (t - s_c)/(s_{c+1} - s_c)$ and $\bar z$
    the mean over all cycles in 50 phase bins (`n_phase_bins`), interpolated between centres.
  - Correlation at every lag (`lagged_corr`, `center=True`, the helper also behind the IMU lag of the
    agreement of the inertial with the optical opening, C3a),

    $$
    \rho(\ell) = \mathrm{corr}\big(r_{e}[i],\ r_{\alpha}[i + \ell]\big)\ \text{over the pairs where both are finite},\quad
    \lvert\ell\rvert \le \mathrm{round}(150\,\mathrm{ms}/\Delta t),
    $$

    NaN below 200 pairs (`min_pairs`). `emd_lag_ms` $= \Delta t \cdot \arg\max_\ell \rho(\ell)$
    (> 0 means EMG first), `emd_r` $= \max_\ell \rho(\ell)$.
  - Circular-shift null of $\tilde e$ (200 shifts, `np.roll` on the IMU grid, then
    residualised), `p_coupling`. The raw `emd_lag_raw_ms`, `emd_r_raw` are stored and pre-stated
    as not interpretable as onset order.
  - The quotable lag is the stored `emd_lag_ms` (method documents). The supplement figure
    `emg_motion_coupling` (form `xcorr`) correlates the smoothed closer *envelope* with the
    closing acceleration over the cohort. Its peak (about −30 ms, smoothing included) is a <!-- num-ok: read off the supplement figure, not a stored result -->
    picture of the coupling, not a lag estimate, and is not quoted.
- **Variance changepoint** (`timing/changepoint.py:variance_changepoints`, AGLR family after
  Staude et al. 2001). The window's maximum-likelihood change time of a variance increase
  (zero-mean Gaussian model), threshold-free. With $n$ valid samples, $n_1(k), n_2(k)$ the valid
  counts before and from sample $k$ and the mean squares $s_0^2, s_1^2(k), s_2^2(k)$ over the
  window, before and from $k$,

  $$
  \mathrm{LLR}(k) = \tfrac12\big[n\log s_0^2 - n_1\log s_1^2(k) - n_2\log s_2^2(k)\big],\qquad
  \hat k = \arg\max_{k \in [m,\ n_w - m],\ s_2^2 > s_1^2,\ n_1, n_2 \ge \lfloor m/2\rfloor} \mathrm{LLR}(k),
  $$

  $m = \max(\mathrm{round}(\texttt{cp\_min\_seg\_s}\,f_s), 2)$ (50 ms). Usable when $10\log_{10}
  (s_2^2/s_1^2) \ge$ 6 dB and > 90 % of the window is valid. It recovers channel-cycles that
  the threshold detectors reject at the start gate.

#### Hypotheses and multiplicity (`stats/cohort_c2e.py`, table `stats_timing.c2e_cohort`)

Participants with ≥ 5 usable channel-cycles enter a test, `n_flagged` counts those with 3–4.
Signed-rank tests use the exact null where there are no zeros or ties, else the normal
approximation (`wilcoxon_signed`), with BCa CIs of the median. The location test of $v_i$
against a margin $m$ is the signed-rank test of $v_i - m$ (`location_test`), the locking test
the signed-rank test of $\lambda_i$ (`log_ratio_test`).

| Key | Family | Hypothesis | Rows used | Test |
|---|---|---|---|---|
| `h1` | primary | **H1** closers lead closing, task-pooled | `pooled`, closing, `omega` | IUT of A (signed-rank of `log_ratio` < 0) and B (signed-rank of $\mu - \delta > 0$, BCa CI of $\mu$), α = 0.05 |
| `h2`, `h3` | secondary | **H2 / H3** closer release before opening in open-close / chewing | task, opening, `release` | IUT of A (`log_depth_ratio` > 0) and B (release lead $- \delta > 0$), serial gatekeeping (Holm over the two only if H1 is rejected, else "not tested") |
| `p4_alpha` | supporting | closers lead the α onset | pooled, closing, `alpha15` | signed-rank of $\mu - \delta > 0$ |
| `p6_changepoint` | supporting | changepoint onsets lead closing | pooled, closing, `cp` | signed-rank of $\mu - \delta > 0$ |
| `optical` | supporting | closers lead the optical onset | pooled, closing, `opt` | signed-rank of $\mu - \delta > 0$ |
| `symmetric_window` | supporting | median − circular-shift null > 0 | pooled, closing, `sym` | signed-rank of `median_minus_null_ms` > 0 |
| `p5_open_close`, `p5_chewing` | supporting | EMG-to-α lag > 0 | `timing.coupling` | signed-rank of `emd_lag_ms` > 0, note on participants with `p_coupling` ≤ 0.05 |
| `digastric` | supporting | digastric locked to opening (expected negative lead) | pooled, opening, `omega` | signed-rank of `log_ratio` < 0, $\mu$ with BCa CI |
| `s2_h1` | structure | closer locking beyond the rhythm | per task, closing, `omega` | median [BCa CI] of the per-participant mean of $\log(\mathrm{IQR}_{\mathrm{obs}}/\mathrm{IQR}_{\mathrm{S2}})$, cohort p withheld |
| `s2_release_<task>` | structure | release slope $b$ | task, opening, `release` | median Theil–Sen $b$ [BCa CI], note on median SD$(t_\omega - a)$ below 232 ms (`s2_min_sd_ms`), cohort p withheld |
| `decision` | decision | the decision rule below | | |

**Multiplicity.** H1 alone at α = 0.05. H2 / H3 are Holm-adjusted only if $p_{H1} \le \alpha$
(`families.gatekeeping`), else `p_adj` NaN. A post hoc sensitivity (authors' decision
2026-10-31, after the results) adds `p_holm_family`, Holm over the three IUT p values, always
computed and labelled "not the pre-specified procedure". The supporting block gets Holm within
itself (`families.block_holm`) and carries no claim. A supporting row in `supporting_veto` (all
but the digastric) with a CI entirely below 0 is a veto.

**Why the cycle-shuffle cohort p is withheld** (gate decision 2026-10-31). Under rhythm-locked
synthetic EMG the cohort row rejected in 0.095 of 201 null cohorts at nominal 0.05, and the
shuffle has no power for back-to-back cycles (G6). The rows report the effect size, the
per-participant values stay in `c2e_null`, and no claim uses them.

**Decision rule** (`cohort_c2e.decide`).
- "Shown (post hoc)" needs H1 rejected, the BCa lower bound of $\mu$ above $\delta$, no veto row
  and the synthetic gates passed (`gates_passed`).
- "Inconclusive (underpowered)" when H1 is not rejected and `gate_power_40ms` is below 0.5.
- "Not shown" otherwise ("delta not fixed" while $\delta$ is missing).

**Requirements rows** (`stats/requirements.py:_c2e_rows`, evidence `post_hoc`). `c2e_h1_ms`
"closer activation before closing" ($\mu$ of H1 with its CI) and `c2e_h2_ms` "closer release
before opening (null-calibrated)", each with the IUT p, the gatekeeping state and the decision.

#### Synthetic gates (fixed before any real-data run, `tests/test_r11_c2e_synth.py`, slow)

Synthetic participants were built from the cycle timing and usable shares of the store of that
date (run r10, 2026-10-30), without reading any participant lead. The gates are a record of that
date, not recomputed with later stores (change-log entries of 2026-10-30 and 2026-10-31,
`etc/biomech.yaml` `timing.c2e`, tests `test_g1_calibration` …
`test_g6_release_and_s2_identifiability`).

| Gate | Criterion | Result | Status |
|---|---|---|---|
| G1 calibration | uniform per-participant p, cohort type I error ≤ 0.07 over ≥ 200 cohorts of 13 | locking p uniform (KS p = 0.16, P(p ≤ 0.05) = 0.045), H1 type I error 0.055 (locking part 0.070, location part alone 0.40, so only the IUT protects) | pass |
| G2 cycle structure | cycle shuffle not anti-conservative under rhythm-locked EMG | per task 0.046, cohort row 0.095 over 201 cohorts | per task pass, cohort p withheld |
| G3 power | L ∈ {0, 20, 40, 80} ms, jitter 20 / 40 ms | H1 power 0.0 at L = 0, 1.0 at 20 / 40 / 80 ms (jitter 20 ms), 0.95 / 1.0 / 1.0 (jitter 40 ms), `gate_power_40ms` = 1.0 (likely optimistic) | pass |
| G4 bias and coverage | bias → δ, coverage of the bias-corrected BCa CI ≥ 0.90 | bias 8.4–9.1 ms → δ = 17 ms, coverage 0.888 / 0.892 / 0.903 / 0.933 at L = 0 / 20 / 40 / 80 (SE ≈ 0.02) | documented deviation, mixture kept (fallback bias 96–179 ms) |
| G5 artefacts | ω / α leads move < 5 ms under head motion and tilt error, artefact → lag ≈ 0, reflex → lag < 0 | ω and α move 0.0 ms (\|a_rel\| onset 5 ms median, up to 15.5 ms), reflex lag −70 ms, 40 ms torque delay recovered, motion-artefact lag −12.5 ms (criterion ≤ 10 ms) | documented deviation, accepted (biases the coupling towards "EMG after motion") |
| G6 release | release within ±15 ms, cycle-shuffle identifiability | median error −10 ms, P90 \|error\| 10 ms, depth beats the circular shift in 96 %, shuffle power ≥ 0.8 only for SD(t_mech − anchor) ≥ 232 ms | pass, shuffle expected powerless on back-to-back cycles |

`gates_passed: true` (2026-10-31).

**Wording rule.** Under rhythm-locked synthetic EMG H1 rejects in 100 % of cohorts, so in
back-to-back cycles "closers lead closing" cannot be separated from "closer activity keeps the
rhythm". Every statement is about the temporal order within the cycle ("closer activity precedes
the closing onset"), never a causal drive. For H2 / H3 the pre-stated wording "precedes, not
distinguishable from the end of closing" applies whenever the cycle shuffle has no power (median
SD$(t_\omega - \text{anchor})$ < 232 ms).

**Reporting population** (D35). The paper reads the 13-adult store. The excluded participant has
no jaw IMU, so its `timing` stage is skipped and the values are the same with and without it.

**Results** (run r24a, macros `\numCTwoE…`).
- H1, closers lead closing, task-pooled. `\numCTwoEHOne` (−26 ms) `\numCTwoEHOneCI` ([−58,
  113]), n = `\numCTwoEHOneN` (12) (`\numCTwoEHOneFlagged` (1) flagged), IUT p `\numCTwoEHOneP` (0.615) (locking
  `\numCTwoEHOnePLock` (0.575), location `\numCTwoEHOnePLoc` (0.615)). Not rejected, so H2 / H3
  are not tested and the decision is "not shown".
- H2, closer release before opening in open-close, `\numCTwoEHTwo` (118 ms) `\numCTwoEHTwoCI`
  ([48, 142]), n = `\numCTwoEHTwoN` (12). H3 in chewing `\numCTwoEHThree` (282 ms)
  `\numCTwoEHThreeCI` ([68, 360]), n = `\numCTwoEHThreeN` (7). Post hoc Holm over H1–H3,
  `\numCTwoEHOnePHolmFamily` / `\numCTwoEHTwoPHolmFamily` / `\numCTwoEHThreePHolmFamily` (0.615 / 0.004 / 0.031).
- Supporting (Holm within the block). Digastric `\numCTwoEDigastric` (−38 ms)
  `\numCTwoEDigastricCI` ([−60, −22]), p `\numCTwoEDigastricPHolm` (0.028), recruited after the
  onset as predicted. α onset `\numCTwoEAlpha` (−8 ms) `\numCTwoEAlphaCI` ([−59, 82]).
  Changepoint `\numCTwoEChangepoint` (118 ms) `\numCTwoEChangepointCI` ([−45, 344]), p
  `\numCTwoEChangepointPHolm` (0.388). Optical `\numCTwoEOptical` (−37 ms), symmetric window
  `\numCTwoESymmetric` (5 ms). Coupling lag `\numCTwoECouplingOpenClose` (10 ms)
  `\numCTwoECouplingOpenCloseCI` ([−20, 20]) in open-close, `\numCTwoECouplingChewing` (15 ms)
  `\numCTwoECouplingChewingCI` ([5, 95]) in chewing.
- Structure (descriptive). Log IQR ratio against the cycle shuffle `\numCTwoEStructureLocking`
  (−0.41) `\numCTwoEStructureLockingCI` ([−0.69, −0.31]), release slope $b$ `\numCTwoEReleaseSlopeOpenClose` / `\numCTwoEReleaseSlopeChewing` (0.94 / 1.02).

### 3.4 Final look at the onset analysis (2026-11-02)

What was checked before the re-run (final look at the onsets), and what it found. The verdict
on the lead stays "not confirmed", and nothing below is a rescue.

- **Independent recompute.** The four lead tests, the Holm-adjusted p values and H1–H3 were
  re-derived from the stored onsets. Every row passed.
- **Code re-read** (`select_onset`, `WindowOnsets.__call__`, `per_participant_timing`,
  `c2e._release`). No defect. The burst gate looks at the whole window, not only the selected
  burst. This is the gate's definition, stated in §3 and in the caption of the usability flow.
  The finite-share gate became the parameter `stages.timing.min_finite_share` on 2026-11-03
  (same value 0.9). <!-- num-ok: gate definition in the code -->
- **Wording.** The specification curve's reference uses the driving-burst rule, the
  pre-specified rule is the first onset. The caption no longer calls the driving-burst rule
  "primary".
- **Threshold sensitivity** (post hoc). Variant `onset_ksd_5` (rest mean + 5 SD instead of 3 SD), <!-- num-ok: detector threshold definitions (3 SD primary, 5 SD variant; study.yaml) -->
  13-adult base, reported in the robustness table (values in §3).
- **Mechanical onset from ω alone** (because the acceleration term fires early, §2). No extra
  run. The specification curve stores it (`stats_timing:timing_spec`, source ω).
- **Latency chain** (§2). Stated as a bound on the lead, not subtracted.
- **Onset QC figure** (`emg_signal_spectrum`, form `onset_qc`, figure only, no manual onset
  labels). A stratified random sample of cycles per participant with the raw, filtered and TKEO
  traces, the rest threshold, both onset rules, $t_\omega$ and $t_{\mathrm{mech}}$. The open
  acceptance item of s04 (TKEO within a tolerance of a visual onset) stays open.
- **Digastric sides** (digastric sides exchanged erratum). The authors' check of the electrode
  cables (2026-11-03) found the two digastric channel names exchanged. The names are now
  exchanged on read (an03 §1). The opener onsets pool both digastrics and are unaffected.

## 4. Intent labels (`biomech/labels/auto_labels.py`, stage `labels`)

**What.** Ground truth for decoding, the direction of jaw motion at every optical frame (40 Hz),
from the incisal point $\mathbf p(t)$ in the maxillary frame (x anterior, y left, z up, an02 §3).
No manual labels exist, validity is checked in §4.1.

**Velocity** (`_velocity`), per phase and axis.
1. Untracked samples are filled by linear interpolation over the sample index.
2. A 2nd-order Butterworth low-pass at 4 Hz (`vel_cutoff_hz`), zero-phase, only for more than
   15 samples, $\tilde{\mathbf p} = H_4 \ast\ast\ \mathbf p$.
3. $\mathbf v = \mathrm d\tilde{\mathbf p}/\mathrm dt$ by `np.gradient` over the frame times,
   NaN again where the point was untracked.

**Axis** (`AXES`). Open-close and chewing use $u = -v_z$ (OPEN for $u > 0$, CLOSE for
$u < 0$), protrusion_retrusion $u = +v_x$ (PROTRUSION / RETRUSION), left_right $u = +v_y$
(LEFT / RIGHT). Other phases (rest, MVC, …) are all REST.

**Motion** (`_hysteresis`). With $r = P_{95}(\lvert u\rvert)$ over the phase,

$$
m[i] = \begin{cases}
0 & u[i] = \mathrm{NaN},\\
0 & m[i-1] = 1,\ \lvert u[i]\rvert < \texttt{lo\_frac}\cdot r,\\
1 & m[i-1] = 0,\ \lvert u[i]\rvert > \texttt{hi\_frac}\cdot r,\\
m[i-1] & \text{otherwise},
\end{cases}
\qquad \text{class} = \text{pos if } u > 0,\ \text{neg if } u < 0\ \text{where } m = 1,
$$

`hi_frac` = 0.20, `lo_frac` = 0.10, $m[-1] = 0$. In `free_motion` all three axes compete
(free-motion label floor, D16, `axis_scales`). With $r_a = P_{95}(\lvert u_a\rvert)$,

$$
c_a = \max\big(r_a,\ \texttt{axis\_scale\_floor}\cdot \max_b r_b\big),\qquad
z_a = \lvert u_a\rvert / c_a,\qquad a^\ast = \arg\max_a z_a,
$$

and the hysteresis runs on $\max_a z_a$ with thresholds 0.20 / 0.10, the class being the sign
of $u_{a^\ast}$. `axis_scale_floor` = 0.25. With 0 (the previous rule, sensitivity variant
`labels_p95`) a hardly used axis was amplified into spurious LEFT / RIGHT / PROTRUSION labels.
The stage stores `label_agreement` (share of samples changed and κ against the previous rule,
per phase).

**Segments** (`_merge_short`). Segments shorter than 0.1 s (`min_seg_s`, round(0.1
$f_{\mathrm{opt}}$) frames) take the label of their left neighbour (the right one for the first
segment), one at a time, until none is left. Untracked samples are then set to −1.

**Parameters.** `stages.labels`: `vel_cutoff_hz` 4, `hi_frac` 0.20, `lo_frac` 0.10,
`min_seg_s` 0.10, `axis_scale_floor` 0.25. Code `labels/auto_labels.py:label_phase`,
`axis_scales`, `compare_axis_scale`, `label_agreement`, `stages.py:labels_stage`.

**Paper wording.** Intent labels were derived from the optical incisal-point trajectory in the
maxillary frame, low-passed at 4 Hz (zero-phase) and differentiated. Movement along the task
axis (vertical for opening and closing, anteroposterior for protrusion, mediolateral for
laterotrusion) was entered above 20 % and left below 10 % of the phase's 95th-percentile speed.
The sign gave the class, and segments shorter than 0.1 s were merged into their neighbour. In
free motion the axis with the largest speed, normalised by its 95th percentile (floored at a
quarter of the largest axis' value), set the class.

### 4.1 Label validity, kappa against a second rule (stage `labels_check`, `biomech/labels/kappa.py`)

**What.** No manual labels exist, so the stored labels are compared with a second, independent
rule that shares no code with `auto_labels` and uses a different signal and derivative. Since
2026-11-01 this is the cohort stage `labels_check` (depends on `labels`, `kinematics`, table
`labels_check.kappa`). The audit script `scripts/audit_recompute/labels_kappa.py` is a wrapper of
the same code for older snapshots. Macros `labelKappa…` in
`experiments/dataset_study/numbers_dataset.yaml`.

**Second rule** (`second_rule`), per phase, on the frames of the stored labels.
- Derivative by Savitzky–Golay (order 2, first derivative, window $w = \max\big(5,\
  \mathrm{round}(0.25 f_{\mathrm{opt}}) \mathbin{\mathrm{OR}} 1\big)$, 11 frames at 40 Hz,
  `np.gradient` if the phase is not longer than $w$) on linearly gap-filled signals (`_fill`).
- Open-close and chewing use the optical opening angle $\theta$ (`theta_raw_deg`, a rotation,
  not the incisor translation), OPEN if $\dot\theta > +\eta_\theta$, CLOSE if
  $\dot\theta < -\eta_\theta$, else REST (no hysteresis).
- Protrusion_retrusion and left_right use the incisor velocity along the task axis, PROTRUSION /
  RETRUSION if $\pm v_x > \eta_x$, LEFT / RIGHT if $\pm v_y > \eta_y$.
- Free motion and rest. Moving if $\lVert\mathbf v\rVert > \eta_{\mathrm{speed}}$, the class
  from the component with the largest $\lvert v_a\rvert$ and its sign ($+z$ = CLOSE, $-z$ =
  OPEN, no per-axis normalisation).
- Runs shorter than round(0.10 $f_{\mathrm{opt}}$) frames take the label of the preceding run
  (`_merge_runs`), untracked frames −1.

**Thresholds.** `fixed` (set before the first comparison, `FIXED`) $\eta_\theta$ = 10 deg/s,
$\eta_x = \eta_y$ = 5 mm/s, $\eta_{\mathrm{speed}}$ = 8 mm/s. `rest_floor` (declared after that
run showed the fixed speed threshold inside the rest-phase tracking noise of some participants)
raises each threshold to the participant's rest-phase noise floor, $\eta^{\mathrm{rf}} =
\max\big(\eta^{\mathrm{fixed}},\ P_{99}(\lvert\text{rule signal}\rvert \text{ in the rest
phase})\big)$ (`rest_floor`).

**Cohen's kappa** (`kappa`, formula in an07 §16.3). Over the frames labelled by both rules
($\ge 0$), from the normalised 7 × 7 confusion matrix, $\kappa = 1$ when $p_e = 1$. The stage
labels the whole rest phase REST, so its $\kappa$ is 0 whenever the second rule marks any rest
frame as moving.

**Sampling and levels** (`run_variant`). Per participant and phase 10 random 2-s windows
(`windows`, `window_s`, starts uniform in $[0, N - n_w)$, drawn with replacement, union of the
frames, a phase not longer than 2 s used whole). The seed is `seeds.label_kappa_windows`, drawn
from the study seed (`config.seed_of`, the same windows for both variants). Rows (`variant` ×
`scope` × `level`):
- `participant_phase` (sampled frames, also `agreement` = $p_o$ and `kappa_all_frames`).
- `participant` and `overall_sampled` (with `kappa_median_participants`,
  `kappa_min_participants`, `kappa_max_participants`, `n_participants`), each for the scopes
  `all_phases` and `without_rest`.
- `overall_all_frames` (no sampling) and `phase` (participants pooled, sampled).
- `boundary_tolerant`, all frames except the rest phase and frames within ±2 frames (±50 ms,
  `EDGE_FRAMES`) of a label change in either labelling (`near_transition`, frames $i-2 \dots
  i+3$ for a change between $i$ and $i+1$), which separates onset timing from class identity.

Planned target $\kappa \ge 0.8$.

**Values** (run r24a, 13 adults, fixed thresholds). Per-participant median
`\numLabelKappaMedian` (0.72), range `\numLabelKappaMin`–`\numLabelKappaMax` (0.65–0.85). Over
`\numLabelKappaSeedN` (20) other draws of the windows the median ranged
`\numLabelKappaMedianSeedMin`–`\numLabelKappaMedianSeedMax` (0.71–0.74). Pooled over frames
`\numLabelKappa` (0.75), without the rest phase `\numLabelKappaNoRest` (0.77),
boundary-tolerant `\numLabelKappaBoundary` (0.93), rest-floor variant `\numLabelKappaRestFloor`
(0.69). Per phase (median over the participants) open-close `\numLabelKappaOpenClose` (0.85),
laterotrusion `\numLabelKappaLaterotrusion` (0.79), protrusion `\numLabelKappaProtrusion`
(0.79), free motion `\numLabelKappaFreeMotion` (0.68), chewing `\numLabelKappaChewing` (0.72).
The median κ is below the planned 0.8 and the boundary-tolerant κ above it, so the disagreement
lies mainly in the timing of transitions (±50 ms), not in the class.

Code `labels/kappa.py:second_rule`, `rest_floor`, `kappa`, `near_transition`, `run_variant`,
`run_labels_check`, `stages.py:labels_check_stage`.

**Paper wording.** Because no manual labels were available, the automatic labels were compared
with a second, independent rule. It used the opening-angle rate (Savitzky–Golay derivative)
beyond ±10 deg/s for opening and closing, the incisor velocity along the task axis beyond ±5 mm/s for
protrusion and laterotrusion, and the incisor speed beyond 8 mm/s with the dominant axis in free
motion. Agreement was quantified with Cohen's κ on ten random 2-s windows per participant and
phase. Use the `labelKappa…` macros for the values (JNER quotes the participant median and its
range over the seeds).

## 5. Decoding (`software/ml`, stages `ml_windows`, `ml_eval`, `ml_online`)

One implementation (`ml/core`) serves these stages and the `ml` CLI. The full specification is
in docs/ml (ml03–ml08), the results in [ml05 §9](../ml/ml05_evaluation.md). Configuration
`stages.ml_windows`, `stages.ml_eval`, `stages.ml_online` in `etc/biomech.yaml`.

**Windows** (`ml/core/windows.py`, `ml/core/dataset.py:build_windows`). Trailing windows of
$L_w = \mathrm{round}(0.2 f_s)$ EMG samples (200 ms), stride 50 ms, cut per phase. A window
ending at sample $e$ covers $e - L_w + 1 \dots e$. Its label is the label in force at the
window end (`label_at: end`), ignored when the latest label sample is older than 0.1 s.
Rejected are windows spanning a time gap ($t_e - t_{e - L_w + 1} > 1.1 \times$ 200 ms), with a
per-channel masked share > 0.2 (`max_masked`), unlabelled, or with non-finite features.

**EMG chain.** jtsmm's real-time chain (`CausalEmgFilter`, tracking mains canceller, causal
20–450 Hz band-pass) from a 2-s warm-up before each phase (`warmup_s`, discarded), in % of the
channel reference, $x \leftarrow 100\,x/\mathrm{ref}_c$ (`signals.emg.reference`, on the same
causal chain, decoding fixes erratum). Masked samples are zeroed inside the window for the
features.

**EMG features per channel** (`ml/core/features.py`, $W$ the window, $d_i = W_{i+1} - W_i$,
$\epsilon = 10^{-6}$, $\vartheta_c$ = `thr_sigma` × SD of the rest-phase sample differences of
channel $c$, `thr_sigma` = 1):

$$
\begin{aligned}
\mathrm{MAV} &= \tfrac{1}{L_w}\textstyle\sum_i \lvert W_i\rvert, &
\mathrm{RMS} &= \big(\tfrac{1}{L_w}\textstyle\sum_i W_i^2\big)^{1/2}, &
\mathrm{WL} &= \tfrac{1}{L_w - 1}\textstyle\sum_i \lvert d_i\rvert, \quad \text{features } \log(\cdot + \epsilon),\\
\mathrm{ZC} &= \mathrm{mean}_i\ \mathbb 1[W_i W_{i+1} < 0 \wedge \lvert d_i\rvert \ge \vartheta_c], &
\mathrm{SSC} &= \mathrm{mean}_i\ \mathbb 1[d_i d_{i+1} < 0 \wedge (\lvert d_i\rvert \ge \vartheta_c \vee \lvert d_{i+1}\rvert \ge \vartheta_c)], &
\mathrm{WAMP} &= \mathrm{mean}_i\ \mathbb 1[\lvert d_i\rvert \ge \vartheta_c],
\end{aligned}
$$

and with the Hann-windowed periodogram $P(f) = \lvert\mathrm{FFT}(W \cdot \mathrm{hann})(f)\rvert^2$
and $P_{\mathrm{tot}} = \sum_{20 \le f \le 450} P(f) + \epsilon$,

$$
\mathrm{band}_{[l, h)} = \frac{\sum_{l \le f < h} P(f)}{P_{\mathrm{tot}}}\ \ \text{for } [20,50), [50,100), [100,200), [200,450),\qquad
\mathrm{MNF} = \frac{\sum_{20 \le f \le 450} f\,P(f)}{100\,P_{\mathrm{tot}}}\ \ (\text{Hz}/100).
$$

**Relative to rest** (EMG features relative to rest, D13, `ml_windows.window.emg_norm:
rest_relative`, `rest_relative_stats`, `apply_rest_relative`). From the participant's valid
windows of the unlabelled `rest` phase, log-amplitude features $g \leftarrow g -
\mathrm{median}_{\mathrm{rest}}(g)$, count and spectral features $g \leftarrow (g -
\overline{g}_{\mathrm{rest}}) / \max(\mathrm{SD}_{\mathrm{rest}}(g), 10^{-3})$. `mvc` means no
rest normalisation (comparison).

**IMU features** (`ml/core/signals.py:imu_signals`, `features.imu_window_features`). On a
200 Hz grid, for the jaw (MTA) and head (CRA) IMUs, the body-frame angular velocity from the
backward quaternion difference, $\boldsymbol\omega_k = \mathrm{rotvec}(q_{k-1}^{-1} q_k)/\Delta
t$ (deg/s, causal), and the gravity-free acceleration $\mathbf a - R^\top (0, 0, g)$ (m/s²),
12 signals. Per window (last 40 grid samples) the mean and SD (ddof 0) of each, plus the mean
jaw angular speed $\overline{\lVert\boldsymbol\omega_{\mathrm{MTA}}\rVert}$, 25 features. No
hand-eye calibration is needed.

**Scaling** (`ml/fusion/early.py:BlockScaler`, fitted on the training fold). $z_j = (x_j - \bar
x_j)/s_j \cdot w_{b(j)}$ with $w_b = \sqrt{d/(B\,d_b)}$ ($d$ features, $B$ blocks, $d_b$
features of block $b$, $w = 1$ for one block), so every block contributes the total variance
$d/B$.

**Models** (`ml/models/registry.py`). Primary model SVM (`stages.ml_eval.primary_model: svm`),

$$
\hat y(\mathbf z) = \text{one-vs-one vote of } \operatorname{sign}\Big(\sum_i \alpha_i y_i K(\mathbf z_i, \mathbf z) + b\Big),\qquad
K(\mathbf z, \mathbf z') = \exp\big(-\gamma\lVert\mathbf z - \mathbf z'\rVert^2\big),
$$

soft margin $C \in \{0.01, 0.1, 1, 10\}$, $\gamma = m/(d\,\mathrm{Var}(\mathbf Z))$ with $m \in
\{0.25, 1, 4\}$ (`gamma_mult`, $m = 1$ is sklearn's "scale"), `class_weight="balanced"`
(per-class weight $n/(K n_k)$ multiplies $C$). LDA uses the `lsqr` solver, Ledoit–Wolf
shrinkage (`"auto"`) and uniform priors. MLP (64, 32) with early stopping on grouped validation
macro-F1. GRU and late fusion (`late_mean|late_weighted|late_stack:<model>`) exist but are not in
the paper configuration.

**Protocols** (`ml/protocols/evaluate.py`, `folds.py`).
- LOSO (`loso_subject`). Fold $u$ trains on the structured tasks of all other subjects and tests
  on subject $u$'s structured tasks and, separately, its `free_motion`. Training rows are a
  random subsample of 12 000 windows (`max_train`, `subsample`, `default_rng(seed)`).
  Hyperparameters come from an inner `GroupKFold` with $\min(3, \#\text{subjects})$ folds over
  the training subjects, the first grid point with the highest mean inner macro-F1
  (`grouped_search`), then a refit on all training rows. SVM probability calibration and MLP
  early stopping also split by subjects.
- Blocked within-subject (blocked within-subject folds, D4). Per take and phase the windows are
  ranked by time and assigned block $\lfloor \mathrm{rank}\cdot k / m\rfloor$, $k$ = 5. Block $b$
  of every phase is tested together, and training windows within 0.35 s of a test window of the
  same take are dropped (75 % overlap). Each subject's folds use the hyperparameters that the
  nested LOSO search chose for the fold holding that subject out (hyperparameters of the blocked
  folds, D32). The default-hyperparameter run is the sensitivity `ml_eval.blocked_default`.

**Metrics** (`fold_scores`). LOSO gives one row per held-out subject, blocked pools the
predictions of all the subject's folds (balanced accuracy and macro-F1 only).

$$
\mathrm{BA} = \frac{1}{\lvert\mathcal C_y\rvert}\sum_{c \in \mathcal C_y} \frac{\mathrm{TP}_c}{\mathrm{TP}_c + \mathrm{FN}_c},\qquad
\text{macro-F1} = \frac{1}{\lvert\mathcal C_y\rvert}\sum_{c \in \mathcal C_y} \frac{2\,\mathrm{TP}_c}{2\,\mathrm{TP}_c + \mathrm{FP}_c + \mathrm{FN}_c},
$$

$\mathcal C_y$ the classes present in $y_{\mathrm{true}}$ (`balanced_accuracy_score`, F1 with
`labels = unique(y_true)`, `zero_division=0`), so a fold without some class is not penalised.
- Confusion matrix, fixed 7 × 7 (`CLASSES`), summed over the subjects.
- Latency (`latency`). Onsets are non-REST test windows whose preceding window is REST, within
  the same take, phase and gap-free segment (a step > 2 strides starts a new segment). From
  $t_{\mathrm{on}} - 0.5$ s to the end of the labelled run, the hit is the first run of 2
  consecutive windows predicted as that class, latency $= t_{\mathrm{end}}(\text{first window of
  the run}) - t_{\mathrm{on}}$ (negative = early, NaN = not detected). `latency_ms_median` over
  detected onsets, `detected_frac`.
- False activations in the labelled `rest` phase. `fa_frac` = share predicted non-REST,
  `fa_per_min` = REST → movement transitions per minute (a movement in the first window counts
  as one).
- `free_balanced_accuracy`, `free_macro_f1` on the held-out `free_motion` windows (LOSO only).

The cohort table (`ml_eval.summary`) gives the median with BCa CI (an07) per feature set × model
× protocol, for LOSO over `balanced_accuracy`, `macro_f1`, `free_balanced_accuracy`,
`latency_ms_median`, `detected_frac`, `fa_frac`, `fa_per_min`, for `blocked` /
`blocked_default` over `balanced_accuracy` only (`ml/biomech_stages.py:317-329`).

**Permutation test** (`permutation`, `shift_labels`). Each subject's label sequence is circularly
shifted by an integer uniform in $[\lfloor N_u/4 \rfloor, \lfloor 3N_u/4\rfloor)$, which keeps
the label autocorrelation and destroys the feature-label pairing. 100 permutations (`n_perm`),
each a full nested LOSO of LDA on EMG+IMU with the inner folds and `max_train` of the observed
run (permutation test configuration erratum). With $\overline{\mathrm{BA}}$ the cohort mean LOSO
balanced accuracy,

$$
p = \frac{1 + \#\{b : \overline{\mathrm{BA}}{}^{\ast}_b \ge \overline{\mathrm{BA}}_{\mathrm{obs}}\}}{1 + 100}.
$$

Skipped when the observed score is missing (`ml_eval.tests`, row `permutation|lda|emg_imu`).

**Ablations** (feature sets `emg`, `imu`, `emg_imu`, `emg_nodig` without the digastrics,
`emg_nodig_imu`). For `primary_model` on the per-subject LOSO balanced accuracy, complete cases,
≥ 3 feature sets and ≥ 5 subjects, a Friedman test, then two-sided Wilcoxon tests of EMG+IMU
against each other set, Holm-corrected (`stat` = median paired difference,
`ml/biomech_stages.py:ml_eval_stage`).

**Few-shot per-user calibration** (exploratory, `ml/protocols/variants.py`,
`stages.ml_eval.variants.few_shot`). Per LOSO fold and feature set (`imu`, `emg_imu`), mode
`per_phase`. The calibration set is the first $k \in \{0, 20, 50, 100\}$ windows of every phase
of the held-out user (1, 2.5, 5 s per movement), the evaluation set, common to all $k$, the
windows ending more than 0.35 s (`guard_s`) after the $\max(k)$-th window. The SVM (fold
hyperparameters) is refit on the training subsample plus the $n_{\mathrm{cal}} = k \times
\#\text{phases}$ calibration windows, each weighted

$$
w_{\mathrm{user}} = \frac{n_{\mathrm{src}}}{K_{\mathrm{src}}\, n_{\mathrm{cal}}}\quad(\texttt{weight: balanced}),
$$

so the calibration windows together weigh as one average training class ($n_{\mathrm{src}}$
training windows of weight 1, $K_{\mathrm{src}}$ classes, `class_weight="balanced"` multiplies
both). $k = 0$ is the plain LOSO model. `few_shot_tests` (rows `fewshot|svm|emg_imu_vs_imu|k=<k>`)
tests per $k$ the paired difference $\mathrm{BA}_{\mathrm{emg\_imu}} - \mathrm{BA}_{\mathrm{imu}}$
(median, two-sided Wilcoxon, n ≥ 5, Holm over the four $k$), and `variants_summary` adds the
paired gains $\mathrm{BA}(k) - \mathrm{BA}(0)$.

**Pseudo-online replay** (decoding in simulated real time, stage `ml_online`, exploratory,
`ml/online/`, [ml08](../ml/ml08_online.md)). Per held-out participant the take is replayed in
20 ms chunks (`chunk_s`) through the causal chain running continuously from the stream start
(`filter_mode: continuous`, mains frequency from the 60 s before the stream, `line_hz:
preroll`), causal masks, the same features, the fold SVM of `ml_eval` and the causal release
detector of §3.2. A window is emitted in the chunk in which its last sample arrives (waiting at
most 0.1 s for its IMU samples, `imu_max_wait_s`), and $t_{\mathrm{dec}}$ is the stream time at
emission (`t_dec_us`, for EMG-only sets `t_dec_emg_us`).
- Calibration modes (`calibration.modes`). `none`, `first` (the first 100 decodable labelled
  windows after the rest block), `per_phase` (a refit after each phase's 20th window with the
  calibration windows so far), weights $w_{\mathrm{user}}$, scored from 0.35 s after the last
  calibration window.
- Smoothing (`decoder.smooth`, causal, reset to REST at every phase start). Majority over the
  last 3 decodable decisions with counts $c_k$. A movement class is entered when $c_k \ge 2$ and
  $c_k$ exceeds the count of the current class, held while it keeps ≥ 1, REST otherwise.
  Undecodable windows hold the state.
- Accuracy `ba` (smoothed) and `ba_raw` against `balanced_accuracy_offline`, and `ba_free`.
- Decision latency (`decision_latency`). Per REST → class onset of the optical labels
  ($t_{\mathrm{on}}$, class held to $t_{\mathrm{off}}$, REST since $t_{\mathrm{rest}}$) the first
  window ending in $[\max(t_{\mathrm{on}} - 0.5\,\mathrm s, t_{\mathrm{rest}}),\
  t_{\mathrm{off}}]$ at which the smoothed decision enters that class, latency $=
  t_{\mathrm{dec}} - t_{\mathrm{on}}$. `latency_ms_median`, quartiles, `frac_le_150ms` (budget
  150 ms), `frac_anticipatory`, and the offline window-end latency `latency_win_ms_median`.
- False activations, `fa_per_min_rest` in the `rest` phase and `fa_per_min_free` in
  `free_motion` (onsets at REST-labelled windows with no labelled onset within 0.5 s,
  `fa_guard_s`, per minute of REST-labelled windows).
- Real-time factor (`compute_stats`) $\mathrm{RTF} = \sum_c \tau_c / (N_c \cdot 20\,\mathrm{ms})$
  over the chunk processing times $\tau_c$ (the calibration chunk reported apart as
  `calibration_ms`), median / P99 / max chunk time, `emit_delay_ms` = $t_{\mathrm{dec}} -
  t_{\mathrm{end}}$. `feature_deviation` compares stream and offline features.
- Stream release detector (`release_metrics`, columns `x3_*`, table `ml_online.release`). The
  offline definitions on the stream decisions, with the chance level of
  `biomech.timing.release.chance_detection` (`shift=True` in open-close and chewing, seeded with
  the participant seed). Before the chance level of the replay erratum it drew pseudo-onsets in
  every task, so `x3_chance_detected_frac` was not comparable with the offline value. Detected
  `\numXFourDetectedOpenClose` vs `\numXFourChanceOpenClose` (89 vs 62 %) in open-close and
  `\numXFourDetectedChewing` vs `\numXFourChanceChewing` (67 vs 66 %) in chewing, above chance in
  open-close only, as offline.

**Code.** `ml/core/dataset.py:build_windows`, `ml/core/features.py`, `ml/core/signals.py`,
`ml/models/registry.py:SvmClassifier`, `ml/fusion/early.py:BlockScaler`,
`ml/protocols/evaluate.py:fit`, `grouped_search`, `fold_scores`, `latency`,
`false_activations`, `permutation`, `blocked_many`, `ml/protocols/folds.py:make_folds`,
`ml/protocols/variants.py:few_shot_plan`, `user_weight`, `few_shot_tests`,
`ml/biomech_stages.py:ml_eval_stage`, `ml/online/stage.py`, `decoder.py`, `metrics.py`.

**Paper wording.** Decoding used trailing 200-ms windows with a 50-ms stride, labelled by the
intent label at the window end. Per EMG channel, log mean absolute value, log RMS and log
waveform length, zero-crossing, slope-sign-change and Willison-amplitude rates (threshold one
standard deviation of the rest-phase sample differences), four relative band powers (20–450 Hz)
and the mean frequency were computed on the causally filtered EMG and expressed relative to the
participant's rest phase. IMU features were the window mean and standard deviation of the
angular velocity and gravity-free acceleration of both IMUs and the mean jaw angular speed. An
RBF-kernel support vector machine with balanced class weights was evaluated
leave-one-subject-out. C and the kernel width were selected by an inner three-fold
cross-validation grouped by subject (macro-F1). Performance was the balanced accuracy per
held-out participant (cohort median with BCa confidence interval). Above-chance decoding was
tested for linear discriminant analysis on the EMG and IMU features. The cohort mean
leave-one-subject-out balanced accuracy was compared with a null distribution from 100 circular
shifts of each participant's label sequence, each refitted with the same nested
cross-validation. A pseudo-online replay fed the recordings in 20-ms chunks through the causal
processing chain and the same classifiers and measured the decision latency from the labelled
movement onset, false activations at rest and the real-time factor.

## See also

[an03 EMG processing](an03_emg_processing.md) (cleaning, causal chain, montage),
[an04 IMU processing](an04_imu_processing.md) (ω, $a_{\mathrm{rel}}$),
[an07 statistics](an07_statistics.md) (families, IUT, gatekeeping, κ),
[an20 acquisition quality](an20_acquisition_quality.md) (IMU lag per take),
[an13 paper views](an13_paper_views_and_dashboards.md) (Fig. 2c, timing dashboards),
[docs/ml](../ml/README.md) and [ml08 online replay](../ml/ml08_online.md),
[analysis plan](../../experiments/dataset_study/analysis_plan.md),
[change log](../../experiments/dataset_study/change_log.md),
[glossary of codes](README.md#glossary).

<!-- docs-reviewed: 2026-12-17 -->
