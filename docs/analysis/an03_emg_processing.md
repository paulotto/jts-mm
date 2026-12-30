<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# an03 — sEMG processing, normalization and outcomes

How the surface EMG (sEMG) of the dataset study is cleaned, enveloped and normalized, which
channels count for which analysis, and how the activation, co-activation, waveform and spectral
outcomes are computed. Every channel is normalized to the largest activity recorded for it,
because some reference contractions were submaximal (in `\numEmgRefFromTaskDigastric` (12)
digastric channels a task exceeded the reference contraction).
Stages `qc`, `emg`, `emg_relevance` and the cohort stage `stats_emg` (onsets are in
[an05](an05_timing_and_onsets.md)). Code in `software/biomech/biomech/emg/`, `biomech/spectral.py`
and `biomech/stats/cohort_emg.py`, primitives in `jtsmm.emg.mains`.

## At a glance

| Step | What | Section |
|---|---|---|
| Line frequency | measured per take from the first 60 s, refined per phase | §2.1 |
| Mains removal | 9 harmonics up to 450 Hz fitted in 1 s blocks at the real time stamps, robust, only the sinusoids subtracted | §2.2 |
| Band-pass | 20 to 450 Hz, 4th-order Butterworth, `sosfiltfilt` (zero phase) | §2.3 |
| Artifact mask | rail, lead-off, envelope above 3 × reference, widened by 0.1 s. Low-frequency rule only flags | §2.4 |
| Envelope | centred 150 ms moving RMS of the unmasked samples | §2.5 |
| Normalization | % of the largest activity recorded (reference contraction or any task) | §2.7 |
| Outcomes | activation map, linear mixed model (LMM), clench indices, co-contraction, statistical parametric mapping (SPM), activity rule, spectra | §4, §4.1, §5 |

Parameters are `signals.emg.*`, `stages.emg.*` and `stages.emg_relevance.*` in
`software/biomech/biomech/etc/biomech.yaml` (the dataset study's `study.yaml` overrides none of
them), constants in §6. Statistics primitives (bootstrap, Holm, mixed model, SPM) are in
[an07](an07_statistics.md), quality metrics and usability flags in
[an01](an01_cohort_and_quality.md) §3. The steps are summarized for software users in
[`s04`](../software/s04_emg_signal_processing.md), the mains method in
[`s09`](../software/s09_mains_removal.md).

## Notation

| Symbol | Meaning |
|---|---|
| $c$, $n$ | channel (muscle) index, sample index within a phase window |
| $t_n$ | real sample time (s, from `t_master_us`), $\bar t$ its mean over the block or window |
| $f_s$ | nominal EMG rate of `/emg` (`sample_rate_sps`, 4000 Hz in every session) |
| $x_n$, $\tilde x_n$, $y_n$ | raw sample (µV), after mains removal (§2.2), after band-pass (§2.3, unmasked) |
| $f_0$, $f_n$ | line frequency used, nominal line frequency |
| $\mathcal K$, $K$ | set and number of fitted mains harmonics |
| $P_m(\tau)$ | Legendre polynomial of order $m$ on block time $\tau\in[-1,1]$ |
| $\operatorname{odd}(T)$ | centred window length for duration $T$, $2\lfloor T f_s/2\rfloor+1$ samples (an exact even product is rounded up, 600 → 601, `biomech.timebase.odd_window`, an02 §1) |
| $W_E$, $W_L$ | $\operatorname{odd}(0.15\ \text{s}) = 601$ and $\operatorname{odd}(0.25\ \text{s}) = 1001$ samples at 4 kHz |
| $E^{u}_n$, $E_n$ | unmasked and masked moving RMS envelope of $y$ over $W_E$ ($E_n$ NaN where too few samples are valid) |
| $\ell_n$ | 1–20 Hz level of the raw signal (moving RMS over $W_L$) |
| $h^{r}_n$ | hit of artifact rule $r\in\{\text{rail},\text{leadoff},\text{envelope},\text{lowfreq}\}$ (undilated) |
| $M_n$ | analysis mask (dilated union of the analysis rules), $v_n=\lnot M_n\wedge \text{finite}(y_n)$ valid |
| $Q_p(\cdot)$ | $p$-th percentile (linear interpolation, NaN skipped where stated) |
| $P_u$ | $Q_{95}(E^u)$ in the reference phase |
| $R_c$ | normalization reference of channel $c$ (µV, default the largest activity recorded) |
| $e_n$ | normalized envelope $100\,E_n/R_c$ (%) |
| $I_i$ | EMG samples of kinematic cycle $i$ |
| $P(f)$ | one-sided power spectral density (PSD, µV²/Hz) |

## 1. Montage

This is the one montage table of the project. The setup and hardware docs
([cv03 §3](../calibration_validation/cv03_emg_setup_mvc.md#3-electrode-placement-per-muscle),
[h03 §2](../hardware/h03_emg_frontend.md#2-channel-assignments)) point here. It maps the electrode cables to muscles, and the code uses it.

| CH | Muscle (name in the code) | Status |
|---|---|---|
| CH1 | masseter_r | cable label, side confirmed against Delsys (below) |
| CH2 | temporalis_r | cable label, side check |
| CH3 | digastric_r | cable label (hardware check 2026-11-03), **stored as digastric_l before** |
| CH4 | digastric_l | cable label (hardware check 2026-11-03), **stored as digastric_r before** |
| CH5 | masseter_l | cable label, side check |
| CH6 | temporalis_l | cable label, side check |

CH7 = bias_debug, CH8 = DRL (driven right leg, the bias electrode).

- **Names.** The recorder writes a fixed name list into every `session.h5` (`/emg` attribute
  `channel_names`, from `jtsmm.config.catalog.FULL_CHANNEL_NAMES`), and channels are selected
  by name. Lead-off bit *i* belongs to CH(*i*+1). Openers are the digastrics
  (`io.session.OPENERS`), closers masseter and temporalis (`CLOSERS`).
- **Sessions recorded before 2026-11-03.** A hardware check on that day found the digastric
  cables swapped against the recorder's list (CH3 is the right, CH4 the left digastric), and
  the list and the readers were corrected. The 33 earlier sessions with names still store CH3
  as `digastric_l` and CH4 as `digastric_r`. Every reader maps exactly that stored list to the
  table above (`jtsmm.io.session_reader.montage_corrected`, used by the replay viewer, biomech,
  the ML loader and the integrity checker). The impedance table takes the muscle from the
  channel number (`qc/impedance.py`). The 9 older files without names fall back to
  `biomech.io.session.MUSCLES` = `FULL_CHANNEL_NAMES[:6]`. Results computed before the
  correction have swapped per-side digastric values (erratum on the digastric sides, EV12).
  Pooled opener and closer results are unaffected. An earlier list given as the cable labels
  (1 M_L, 2 T_L, 3 D_L, 4 D_R, 5 M_R, 6 T_R) does not describe the cables as checked.
- **Side check against Delsys** (digastric side check, VD23, an14 §11b,
  `validation/emg_side.py`). In the laterotrusion task (`left_right`) the side index of the
  JTS-MM profiles against the side-labelled Delsys sensors is clearly positive for the closers
  wherever the two sides can be told apart (run v22, laterotrusion to the left / right).
  Temporalis of T1
  `\numSideIndexTemporalisLeftPOne` / `\numSideIndexTemporalisRightPOne` (1.60 / 1.63),
  masseter of T2 `\numSideIndexMasseterLeftPTwo` / `\numSideIndexMasseterRightPTwo` (1.71 / 1.67),
  temporalis of T2 `\numSideIndexTemporalisLeftPTwo` / `\numSideIndexTemporalisRightPTwo` (0.66 / 0.73).
  The masseter of T1 is not identifiable (`\numSideIndexMasseterLeftPOne` /
  `\numSideIndexMasseterRightPOne` (-0.09 / 0.02)), and no index is clearly negative. So the
  closer sides of the code are right, provided the Delsys sensors were placed by their labels.
  The digastrics co-activate on both sides (mean index `\numSideIndexDigastricLeftMean` /
  `\numSideIndexDigastricRightMean` (0.07 / 0.08)), so their side cannot be checked from the
  data. As the closers agree, the cable labels give the participant's sides.
- **Polarity.** The resistor arrays on the HAT cross the inputs of channels 2, 4 and 6, so
  their raw signal has the opposite sign ([`h03`](../hardware/h03_emg_frontend.md) §2), and
  nothing in the recorder, the readers or the analysis flips it. The analyses on this page use amplitude measures
  (envelopes, RMS, percentiles, power spectra), which do not depend on the sign, so they are
  unaffected.

## 2. Offline chain

Each phase window is processed on its own (`emg/prepare.py:EmgPrep._clean_uncached`, memoized
per take and phase) from raw µV, the real sample times `t_master_us` and the nominal `/emg`
rate $f_s$. The order is line frequency, mains removal, band-pass, artifact masks, masked
envelope, references and normalization (`emg/pipeline.py:clean`). Older references to "an03 §2
step N" mean §2.N below. The chain is zero-phase (§2.9).

> **Paper wording (chain overview).** sEMG was sampled at 4 kHz. Each protocol phase was
> processed separately. Power-line interference was removed by fitting and subtracting the
> line frequency and its harmonics up to 450 Hz, the signal was band-pass filtered (20–450 Hz,
> fourth-order Butterworth, zero phase), artifacts were masked rather than removed or
> replaced, and the amplitude envelope was the 150-ms moving RMS of the unmasked samples.

### 2.1 Line frequency

The mains model needs the line frequency to about 0.01 Hz. The grid wanders (50.016 and
49.986 Hz within an hour in the pilot), and a frequency error $\delta f$ becomes $k\,\delta f$
at harmonic $k$, nine times larger at 450 Hz.

- **Take value.** The window is the first `signals.emg.line_hz_window_s` = 60 s from the start
  of the take's first phase (`emg/prepare.py:_line_hz`), on the channel with the largest raw SD
  there (`pipeline.py:take_line_hz`). `measure_line_hz` is tried at $f_n$ =
  `signals.emg.nominal_line_hz` (50 Hz), then at the other grid (60 Hz). If neither is
  accepted, $f_0 = f_n$. Motion and MVC take get their own value.
- **Estimate** (`jtsmm/emg/mains.py:estimate_line_hz`). On a uniform grid (step $1/f_s$ from the
  first to the last stamp, linear interpolation of $x$, used for the FFT only), the first
  $N\le 120\ \text{s}\cdot f_s$ samples, mean removed, Hann window $w_n$:

  $$
  P_j=\Bigl|\sum_{n=0}^{N-1} w_n\,(x_n-\bar x)\,e^{-i2\pi jn/N}\Bigr|^2,\qquad f_j=j\,\frac{f_s}{N},\qquad \Delta f=\frac{f_s}{N}.
  $$

  The peak bin $j^{\star}=\arg\max_{|f_j-f_n|\le 2\,\text{Hz}}P_j$ is refined by the vertex of
  a parabola through the log power (a Hann main lobe is close to a Gaussian, whose log is a
  parabola), with $a,b,c=\ln P_{j^{\star}-1},\ln P_{j^{\star}},\ln P_{j^{\star}+1}$:

  $$
  \hat f=f_{j^{\star}}+\operatorname{clip}\!\Bigl(\tfrac12\,\frac{a-c}{a-2b+c},\,-\tfrac12,\,\tfrac12\Bigr)\Delta f\quad(\text{offset }0\text{ unless }a-2b+c<0).
  $$

  Precision is about 0.002 Hz from 5 s of data.
- **Acceptance** (`mains.py:measure_line_hz`, maximal deviation $\Delta$ = 0.3 Hz for the take
  value). Reject if $|\hat f-f_n|>\Delta$. Then a tone test at the real sample times over the
  whole window, by least squares

  $$
  x_n=a\sin(2\pi f t_n)+b\cos(2\pi f t_n)+c_0+d\,(t_n-\bar t)+\varepsilon_n,\qquad A(f)=\sqrt{a^2+b^2},
  $$

  with the noise level $\tilde A=\operatorname{median}\{A(\hat f\pm k/T)\}_{k=3,\dots,8}$
  (12 values, $T$ = uniform-grid duration $N_\text{grid}/f_s$). Accepted if $A(\hat f)>0$ and
  $A(\hat f)\ge 5\,\tilde A$. Fewer than 64 samples or $f_n\ge f_s/2$ are not accepted.
- **Per phase** (`pipeline.py:refine_line_hz`, `signals.emg.line_hz_per_phase` = true).
  `measure_line_hz` on the phase's largest-SD channel with $f_n$ = the take value and
  $\Delta$ = 0.1 Hz, otherwise the take value. With 0.05 Hz drift over 5 min this lowered the
  late residual of a synthetic take from 1.44 to 0.55 µV. The rest window alone latched onto
  noise (48.7 Hz in one pilot take), hence the 60 s take value with the tone test.

### 2.2 Mains removal

The interference is fitted and subtracted instead of notched, so broadband EMG at the harmonic
frequencies stays, and refitting per block tracks amplitude and phase drift
(`jtsmm.emg.mains.remove_mains` with `robust=True`, `amp_order="auto"`). Measured effect and
limits are in [`s09`](../software/s09_mains_removal.md).

- **Blocks.** Per channel and abutting block, at the real sample times. Block length
  $B=\max(\operatorname{round}(1\ \text{s}\cdot f_s),\,2n_\text{sin}+4)$ samples with
  $n_\text{sin}=2K(M_\text{max}+1)$, which is 4000 samples at 4 kHz. A remainder shorter than
  $B$ is merged into the previous block, and a block with fewer than $n_\text{sin}+4$ samples is
  left unchanged.
- **Model.** With $t$ the time since the block's first sample (s) and
  $\tau=2t/t_\text{last}-1\in[-1,1]$:

  $$
  \tilde x_n=x_n-\hat h_n,\qquad x_n=\underbrace{\sum_{k\in\mathcal K}\sum_{m=0}^{M}P_m(\tau_n)\bigl[a_{km}\sin(2\pi kf_0t_n)+b_{km}\cos(2\pi kf_0t_n)\bigr]}_{h_n}+c_0+d\,(t_n-\bar t)+e_n .
  $$

  - Harmonics (`harmonic_numbers`) are
    $\mathcal K=\{k\in 1,\dots,9: k f_0<\min(450+2\ \text{Hz},\,f_s/2)\}$, so 9 at 50 Hz (at
    50.02 Hz the 9th sits at 450.18 Hz and is still fitted). Higher harmonics lie above the
    band-pass and are not fitted (fitting them changed the RMS by at most 0.3 %).
  - $c_0$ and $d$ are nuisance terms, fitted but **not subtracted** (an electrode DC offset is
    not orthogonal to a sinusoid at gappy time stamps). Only $\hat h_n$ is subtracted.
- **Robust weights** (robust mains removal, D8, `signals.emg.robust_mains` = true). Starting
  from the ordinary fit, 2 reweighted passes (`_robust_weights`, `_reweighted_fit`). Each pass
  uses the residual $r_n$ of the previous fit and $W_r=\operatorname{odd}(0.05\ \text{s})$ = 201
  samples:

  $$
  \rho_n=\sqrt{\frac{1}{W_r}\sum_{|j|\le (W_r-1)/2} r_{n+j}^2}\ \ (\text{zeros beyond the block}),\qquad \rho_\text{fl}=Q_{10}(\rho),\qquad w_n=\frac{1}{\max(\rho_n,\rho_\text{fl})^2},
  $$

  then the weighted least-squares refit $\hat\beta=\arg\min_\beta\sum_n w_n\,(x_n-D_n\beta)^2$
  with design matrix $D$ (unweighted if $\rho_\text{fl}$ is non-finite or ≤ 0). An ordinary fit
  explains part of a burst as hum and subtracts that error over the whole block, which raised a
  synthetic baseline from 3 to 5 µV next to bursts and made onsets early by 30–130 ms.
- **Amplitude modulation** (`signals.emg.mains_amp_order` = `auto`, an integer fixes $M$).
  With `auto` ($M_\text{max}$ = 3) the weights are computed once per block from the robust fit
  of the order-0 model. With these weights the columns are nested per channel (nuisance, order 0
  for all $k$, order 1, and so on) and the Bayesian information criterion

  $$
  \mathrm{BIC}_M=n\ln\!\frac{\mathrm{RSS}_M}{n}+q_M\ln n,\qquad q_M=2+2K(M+1),\qquad M=0,\dots,3,
  $$

  with $n$ the block samples and $\mathrm{RSS}_M$ the weighted residual sum of squares, gives
  $\hat M=\arg\min\mathrm{BIC}_M$. All RSS come from one Cholesky factor of the weighted Gram
  matrix, $D_w^\top D_w=LL^\top$, $Lz=D_w^\top x_w$,
  $\mathrm{RSS}_q=\lVert x_w\rVert^2-\lVert z_{1..q}\rVert^2$ (floored at $10^{-300}$). If the
  factorization fails, a ridge $10^{-10}\operatorname{tr}(G)/p$ is added. The chosen order's
  coefficients solve $L_{1..q,1..q}^\top\beta=z_{1..q}$. Without it, hum modulated by cable or
  electrode motion leaves a residual locked to the movement (synthetic 3 µV EMG, 1 Hz and 30 %
  modulation, 2.41 µV with $M=0$ and 0.88 µV with BIC, steady hum 0.42 µV either way). Strong,
  fast modulation (≥ 1.5 Hz at 50 % depth) is only partly captured (1.4–3.8 µV residual).
  Such stretches show in the envelope mask, the low-frequency flag and the QC column
  `mains_share_clean`.

### 2.3 Band-pass

Limits the signal to the sEMG band. The 20 Hz high-pass is the standard remedy for movement
artifact (De Luca et al. 2010, J Biomech 43:1573).

$$
y=\mathcal F^{\leftarrow}\bigl\{\mathcal F^{\rightarrow}\{\tilde x\}\bigr\},\qquad |H_\text{eff}(f)|=|H_\text{BW}(f)|^2,
$$

with $\mathcal F^{\rightarrow}$ and $\mathcal F^{\leftarrow}$ the forward and the time-reversed
pass of $H_\text{BW}$ = `butter(4, [lo, hi], 'band')`, a 4th-order Butterworth band-pass (4
poles per edge, 8 in total) in second-order sections, applied with `sosfiltfilt` (zero phase,
−6 dB at the corners). $lo=\max(20,0.1)$ Hz, $hi=\min(450\ \text{Hz},\,0.98\,f_s/2)$. Not
applied when $hi\le lo$ or the window has fewer than $3(2\cdot\text{order}+1)$ samples.
Parameters `signals.emg.bandpass_hz` = [20, 450], `filter_order` = 4, code
`pipeline.py:bandpass`.

### 2.4 Artifact masks

Samples that are physically missing, saturated or grossly corrupted are excluded. Masked samples
become NaN, never zero or interpolated values, so no statistic uses invented data
(`emg/artifacts.py:artifact_mask`, `signals.emg.mask.*`). Every rule is evaluated per channel
and phase window.

| Rule | Hits sample $n$ when |
|---|---|
| `rail` | $\lvert x_n\rvert\ge \rho_\text{rail}\cdot\text{LSB}_c\cdot(2^{23}-1)$, $\rho_\text{rail}$ = `rail_frac` = 0.99, per-channel least significant bit $\text{LSB}_c$ from `/emg` (ADC saturated) |
| `leadoff` | the channel's P or N lead-off comparator bit is set |
| `envelope` | $E^u_n>k_E\,R^\text{env}_c$, $k_E$ = `env_factor` = 3 |
| `lowfreq` | $\ell_n>k_\ell\,\tilde\ell^\text{rest}_c$ **and** $\ell_n>k_r\,E^{lf}_n$, $k_\ell$ = `lf_factor` = 10, $k_r$ = `lf_ratio` = 3 (the low-frequency artifact rule added by amendment) |

with

$$
E^u_n=\sqrt{\frac{1}{W_E}\sum_{|j|\le (W_E-1)/2}y_{n+j}^2},\qquad \ell_n=\sqrt{\frac{1}{W_L}\sum_{|j|\le (W_L-1)/2}\bigl(\mathcal B_{1\text{–}20}\{x-\operatorname{med}(x)\}\bigr)_{n+j}^2},\qquad E^{lf}_n=\sqrt{\frac{1}{W_L}\sum_{|j|\le (W_L-1)/2}y_{n+j}^2},
$$

nearest-value padding at the window edges, $W_E$ = odd(`mask.envelope_s` = 0.15 s),
$W_L$ = odd(`mask.lf_window_s` = 0.25 s).

- **Envelope rule scale** $R^\text{env}_c$ (`EmgPrep.envelope_rule_ref`). The channel's
  reference-phase `ref_p95_uv` (§2.6) in every phase served by `EmgPrep.phase`, **only where the
  reference contraction holds the channel's maximum** (`ref_source = mvc`, D11). The rule is off
  where a task exceeded it, because there it would cut physiological activity, and while the
  task maxima are determined (§2.7). While the reference contractions themselves are processed,
  the scale is $P_u$, the unmasked p95 of $E^u$ in that phase. Off where the scale is
  non-finite or ≤ 0.
- **Low-frequency level** (`artifacts.py:lowfreq_level`). $\mathcal B_{1\text{–}20}$ =
  `butter(2, mask.lf_band_hz = [1, 20] Hz, 'band')` (2 poles per edge) forward and backward on
  the raw signal minus its per-window median.
  $\tilde\ell^\text{rest}_c=\operatorname{median}_n\ell_n$ over the motion take's `rest`
  (`rest_lf_uv`). Off where $\tilde\ell^\text{rest}_c$ is non-finite or ≤ 0, and for windows
  shorter than 64 samples. $E^{lf}$ is unmasked.

**Roles of the rules** (low-frequency artifact flag, D14). Every rule is computed and kept
(`MaskResult.hits`, per-rule counts), but only the rules in $\mathcal R_a$ =
`mask.analysis_rules` (default `[rail, leadoff, envelope]`, the physically missing, saturated
or grossly corrupted samples) form the **analysis mask**

$$
m_n=\bigvee_{r\in\mathcal R_a}h^r_n,\qquad M_n=\bigvee_{|j|\le k_d}m_{n+j},\qquad k_d=\operatorname{round}(\texttt{dilate\_s}\cdot f_s)=400\ \text{samples},
$$

which widens the mask by ±0.1 s within the phase window (cumulative-sum window,
`artifacts.dilate_rows`, identical to a box `binary_dilation`). Per-rule counts
(`mask_<rule>_frac`, an01 §3) use the undilated hits.

The low-frequency rule is a QC flag (`mask_lowfreq_frac`, and `lowfreq_flag` in
`qc/report.py` above 10 % of the motion-take samples, rest included, an01 §3), shown as
"flagged (kept)" in the viewer. Excluding its samples is a sensitivity analysis
(`biomech sensitivity lowfreq_mask`, an08 §1, the whole pipeline with `analysis_rules: [rail,
leadoff, envelope, lowfreq]`, `base: reporting_population`, `skip_stages: [ml_windows,
camerafree]`, every cohort table compared) and the per-participant table
`emg.mask_sensitivity` (§4). Movement artifact sits below 20 Hz, and the standard remedy is the
high-pass of §2.3 plus rejecting clearly corrupted data. Masking by a low-frequency ratio is not
standard, would keep only `\numEmgMaskKeptLowfreq` (951) of `\numEmgMaskCycles` (1422) opener and
closer channel-cycles, and hits samples without a contamination signature (§7). A former 150 µV
spike zeroing was removed because it lowered MVC references by up to 9 %.

> **Paper wording.** Samples were masked (excluded, not replaced) when the ADC was saturated
> (≥ 99 % of full scale), when the amplifier's lead-off detection flagged the electrode, or
> when the 150-ms RMS envelope exceeded three times the channel's reference-contraction level
> (only for channels whose reference contraction held their largest activity, otherwise this
> rule was not applied). Masks were extended by 0.1 s on both sides. Samples with strong
> 1–20 Hz content (more than ten times the resting level and three times the concurrent
> 20–450 Hz envelope) were flagged but kept, and excluding them was analysed as a sensitivity
> analysis.

### 2.5 Envelope and normalization

The amplitude measure is the centred moving RMS over the valid samples only, so a masked
stretch neither enters nor zeroes the envelope (`artifacts.py:masked_envelope`,
`signals.emg.envelope_s` = 0.15 s):

$$
E_n=\sqrt{\frac{\sum_{|j|\le (W_E-1)/2}v_{n+j}\,y_{n+j}^2}{\sum_{|j|\le (W_E-1)/2}v_{n+j}}},\qquad E_n=\text{NaN if }\frac{1}{W_E}\sum_{|j|\le (W_E-1)/2}v_{n+j}<0.5,
$$

with $v_n=\lnot M_n\wedge\text{finite}(y_n)$ and nearest-value padding. Normalized,

$$
e_n=100\,\frac{E_n}{R_c}\ \ [\%],\qquad e_n\le 100\,\%\text{ by construction (§2.7).}
$$

Code `prepare.py:EmgPrep._phase_uncached` (fields `env` and `norm` of `PhaseEmg`).

### 2.6 Reference contractions (MVC take)

Per channel the reference-contraction level comes from phase `mvc_closing` for masseter and
temporalis, a clench (maximal voluntary contraction, MVC), and from `mvc_opening` for the
digastric, opening the mouth as hard as possible without resistance (reference voluntary
contraction, RVC, not a true maximum). Code `prepare.py:EmgPrep.refs`. In the reference phase the signal is cleaned
(§2.1–2.3), the unmasked envelope $E^u$ and $P_u=Q_{95}(E^u)$ are computed, then the mask (§2.4,
envelope rule against $3P_u$) and the masked envelope $E$ (§2.5).

| Column | Definition |
|---|---|
| `ref_p95_uv` | $Q_{95}\{E_n:\ E_n\text{ finite}\}$ (`nanpercentile`, linear) |
| `ref_max1s_uv` (sensitivity) | $\max_i \bar E_{[i,\,i+L)}$, $L=\lfloor f_s\rfloor$ samples (1 s), over windows fully inside the phase, $\bar E$ the mean of the window's finite $E_n$, defined if ≥ 50 % valid (`max_window_mean`) |
| `ref_mask_frac` | $\frac{1}{N}\sum_n M_n$ over the phase (dilated analysis mask) |
| `ref_mask_frac_effort` | $\lvert\{n: M_n\}\cap\mathcal E\rvert/\lvert\mathcal E\rvert$ with $\mathcal E=\{n: E^u_n\ge 0.25\,P_u\}$ (`REF_EFFORT_FRAC`), so artifacts in the pauses between efforts do not count (amplitude usability, D9). NaN if $\mathcal E=\emptyset$ |
| `mvc_max_uv` | $\max_n E_n$ over the finite $E_n$ of the reference phase, NaN when every sample is masked |

All are NaN without an MVC take or without the reference phase.

### 2.7 Normalization reference, the largest activity recorded

`signals.emg.reference` = `max_recorded` (largest activity recorded, D11, `EmgPrep.reference`,
`EmgPrep.ref_uv`). A reference-contraction value is valid only if the person contracted
maximally, and in the pilot some did not (one masseter clenched to 44 µV with a median of 20 µV
and a rest level of 16 µV, while chewing reached 95 µV, 270 % of the clench reference). The
reference is therefore the largest activity recorded for the channel:

$$
R_c=\operatorname{fmax}\bigl(\texttt{mvc\_max\_uv},\ \texttt{task\_max\_uv}\bigr),\qquad \texttt{task\_max\_uv}=\max_{\phi\in\Phi_T}\max_n E^{(\phi)}_n,
$$

with $\Phi_T$ = `REFERENCE_TASKS` = `open_close`, `protrusion_retrusion`, `left_right`,
`chewing`, `free_motion` of the motion take. The task envelopes $E^{(\phi)}$ use the analysis
rules **without** the envelope rule, whose scale is the reference being determined. fmax
ignores a NaN operand. Hence every $e_n\le 100\,\%$.

- `ref_source` is `mvc` when the reference contraction holds the maximum (`mvc_max_uv` finite
  and not exceeded), `task` when a task exceeded it (a failed or submaximal reference
  contraction, flagged and not excluded) or when there is no reference value, and `none` when
  neither exists. `task_max_phase` names the task.
- `mvc_over_task` = `mvc_max_uv` / `task_max_uv`. Per participant the mean of left and right,
  its median over participants is `\numEmgMvcOverTaskMasseter` (1.78) for the masseter,
  `\numEmgMvcOverTaskTemporalis` (2.89) for the temporalis and `\numEmgMvcOverTaskDigastric` (1.20)
  for the digastric.
- Alternatives are `p95` ($R_c$ = `ref_p95_uv`, kept as a specification-curve variant) and
  `max1s` ($R_c$ = fmax of the largest 1 s mean over the reference phase and the tasks).

> **Paper wording.** Reference contractions were a maximal clench (masseter, temporalis) and
> mouth opening as hard as possible without resistance (digastric, submaximal). Because some participants did not
> reach their maximum there, each channel was normalized to the largest envelope value recorded
> in the reference contraction or in any task, and channels whose maximum occurred in a task
> were flagged. The 95th percentile of the reference contraction and the largest 1-s mean were
> reported as alternatives.

### 2.8 Rest statistics

From the motion take's `rest` phase (`EmgPrep.rest`):

$$
\sigma^\text{rest}_c=\sqrt{\frac{1}{\lvert V\rvert}\sum_{n\in V}\bigl(y_n-\bar y_V\bigr)^2},\quad V=\{n:\lnot M_n\},\qquad \tilde E^\text{rest}_c=\operatorname{median}_n E^u_n,\qquad \tilde\ell^\text{rest}_c=\operatorname{median}_n\ell_n .
$$

- `rms_uv` = $\sigma^\text{rest}$ (`rest_rms_uv` in `qc.emg` and `emg.activation`), the SD
  (ddof 0) of the cleaned rest signal over the samples **outside** the rest phase's analysis
  mask, so a rail or lead-off stretch does not inflate the noise level. NaN when every sample of
  a channel is masked.
- `env_median_uv` = $\tilde E^\text{rest}$, the median of the **unmasked** 150 ms envelope over
  all rest samples (the SNR denominator, an01 §3).
- `lf_uv` = $\tilde\ell^\text{rest}$, the median 1–20 Hz level of the raw rest signal (the scale
  of the `lowfreq` rule).

### 2.9 Centred windows, filter phase, causal chain

**Centred windows.** Every centred moving window of the chain (envelopes $E$ and $E^u$, the
low-frequency level $\ell$ and $E^{lf}$, the robust mains burst envelope $\rho$) has the odd
sample count $\operatorname{odd}(T)=2\lfloor Tf_s/2\rfloor+1$ (`biomech.timebase.odd_window`,
twin `jtsmm.emg.onset.odd_window`), so 0.15 s at 4 kHz gives 601 samples. An even-length
centred mean is asymmetric and shifts its output by half a sample.

**Filter phase.** The offline chain (§2.2–2.5) is zero-phase (fitted harmonic subtraction,
forward and backward band-pass, symmetric centred windows). It reads future samples and gives
all offline outcomes, including the offline onsets (an05). Quantities that stand for what a
real-time controller could do use the causal chain instead.

**Causal chain** (`emg/causal.py:causal_clean`, `EmgPrep.causal(phase)`) for the causal onset
twins (`t_decision_us`, `causal_delay_ms`, `anticipation_ms`) and the causal closer-release
detector (an05 §3, §3.2). It is `jtsmm.viewer.processing.CausalEmgFilter(mains_mode="track")`
fed through `process_timed` ([`s04`](../software/s04_emg_signal_processing.md) §10), with the
band edges of `signals.emg.bandpass_hz` and the phase's offline line frequency
(`EmgPrep.phase_line_hz`). It starts `WARMUP_S` = 2 s before the phase and the warm-up is
discarded, as in `ml.core.signals.causal_emg`. Masked raw samples (the phase's analysis mask,
in the warm-up rail hits and non-finite samples) are first replaced by the channel's last valid
sample (`hold_fill`, 0 before any), so an artifact does not ring through the IIR sections, and
the analysis mask is applied again (NaN) after filtering. The rows are those of
`EmgPrep.phase(phase)`.

## 3. Usability per analysis family

The analysis plan ([`analysis_plan.md`](../../experiments/dataset_study/analysis_plan.md) §3.1)
fixes which channels each family uses. The flags come from the `qc.emg` table (definitions in
an01 §3).

| Flag | Meaning |
|---|---|
| `usable_shape` | SNR ≥ 6 dB |
| `usable_amplitude` | also `ref_mask_frac_effort` ≤ 10 % |
| `rest_noise_limited` | rest RMS > 20 µV, reporting only |
| `lowfreq_flag` | more than 10 % of the motion-take samples (rest included) hit by the low-frequency rule, reporting only |

| Family | Data used |
|---|---|
| Rest activity | `rest_rms_uv` all channels, rest level (% of max recorded) `usable_amplitude` only. `rest_noise_limited` is not applied |
| Activation map, LMM, clench indices | `usable_amplitude` |
| Activity relevance (§4.1) | all channels (descriptive, shown with the SNR) |
| Co-activation, SPM, spectral cohort | `usable_shape` |
| Timing | decided per cycle (an05) |
| Decoding | all channels, only rail and lead-off masked (decoding inputs amendment). The causal reference segments use the analysis rules without the envelope rule |

**Channel-cycles.** For kinematic cycle $i$ with EMG samples $I_i$ (§4, cycle profiles):

$$
\phi_{ci}=\frac{1}{\lvert I_i\rvert}\sum_{n\in I_i}M_{nc},\qquad \phi_{ci}>\texttt{stages.emg.cycle\_mask\_max}\ (0.10)\ \Rightarrow\ \text{channel-cycle set to NaN}.
$$

The low-frequency flag does not count. $\phi_{ci}$ is stored as `masked_<muscle>` in
`emg.cycles`. All `\numEmgMaskCycles` (1422) opener and closer channel-cycles of `open_close` and
`chewing` pass the rule (run r24a). Below the threshold a cycle's masked samples stay NaN, and
`time_normalize` (`kinematics/cycles.py`) **bridges them by linear interpolation** onto the
101-point grid. Masked samples at the start or end of a cycle stay NaN at the profile ends. So
profiles and SPM contain interpolated values over gaps of at most 10 % of a cycle. Per-cycle
means and the CCI use the samples at the EMG rate and skip NaN, without bridging.

## 4. Outcomes

Stage `emg` per participant, cohort stage `stats_emg`. Cohort summaries use `describe`
(`stats/core.py`, an07 §1), which gives n, mean ± SD (ddof 1), median, IQR, min and max, and a
95 % bias-corrected and accelerated (BCa) bootstrap CI (4000 resamples, config seed 42, only for n ≥ 4 with non-zero range) of the mean or
the median as stated. Where BCa fails or returns NaN bounds the percentile interval is used and
flagged `ci_percentile`.

- **Activation map** (`activation`, `emg/analysis.py:_analyse`). Per motion phase (including
  `rest`) and muscle, over the phase samples at the EMG rate (masked samples NaN, skipped):

  $$
  \texttt{median\_pct}=\operatorname{median}_n e_n,\qquad \texttt{p95\_pct}=Q_{95}(e_n),\qquad \texttt{mask\_frac}=\tfrac1N\textstyle\sum_n M_n .
  $$

  Cohort `activation_cohort` is describe(`median_pct`) of the `usable_amplitude` channels per
  task and muscle (CI of the median). Display arrays per phase on a 100 Hz grid (first EMG
  sample at or after each grid time) are `<phase>__t_us`, `__norm_pct`, `__env_uv`, `__masked`.
- **References** (`refs`). Per muscle `ref_phase`, `p95_uv`, `max1s_uv`, `mask_frac`, `ref_uv`,
  `ref_source`, `mvc_max_uv`, `task_max_uv`, `task_max_phase`, `mvc_over_task` and the two
  usability flags (§2.6–2.7).
- **Mask sensitivity** (`mask_sensitivity`). Per task (not `rest`) and muscle, under the
  primary `analysis_rules` (`rules`) and with `lowfreq` switched in or out (`alt_rules`,
  `EmgPrep.with_mask_rules`). Columns `mask_frac(_alt)`, `median_pct(_alt)` (each variant
  normalized with its own reference, which depends on the mask), and for `open_close` and
  `chewing` the `ok` cycles with at least max(round(`MIN_CYCLE_EMG_S`·$f_s$), 2) samples
  (`n_cycles`) and how many pass `cycle_mask_max` (`kept`, `kept_alt`).
- **LMM** (`activation_lmm`, `stats/core.py:mixed_model`, an07 §6). Rows are
  `usable_amplitude` channels, task ≠ rest, finite `median_pct`, fitted only with at least 5
  participants:

  $$
  \ln\bigl(\max(\texttt{median\_pct}_{pjm},\,0.1)\bigr)=\mu+\alpha_j+\gamma_m+(\alpha\gamma)_{jm}+u_p+\varepsilon_{pjm},\quad u_p\sim\mathcal N(0,\sigma_u^2),\ \varepsilon\sim\mathcal N(0,\sigma^2),
  $$

  with participant $p$, task $j$ and muscle $m$ (`log_pct ~ C(task) * C(muscle)`, statsmodels
  `mixedlm`, REML). Optimizers lbfgs, bfgs, powell and nm are tried in turn, and a fit counts
  only with a finite log-likelihood and all fixed-effect SEs finite and below 10³ (lbfgs once
  returned llf = +inf with an intercept SE of 4.7·10⁶ as converged). Without an accepted fit a
  single row `status = not converged` with `formula`, `n_participants`, `n_obs` and `note`
  replaces the fixed-effect table, and the other `stats_emg` tables are still written.
- **Rest activity** (`rest_activity`). Per muscle `rest_rms_uv` (µV, all channels) and
  `rest_pct` (rest `median_pct`, `usable_amplitude` channels only), describe with the CI of the
  median.
- **Specification curve** (`spec`). `median_pct` in `open_close` and `chewing` normalized by the
  largest activity recorded (primary), the reference-contraction p95 and the largest 1 s mean.
  Masks and envelope are the same, only $R_c$ differs.
- **Clench indices** (`indices`, from the `ref_p95_uv` values of `mvc_closing`, µV):

  $$
  \mathrm{asym}_m=100\,\frac{R_m-L_m}{R_m+L_m}\ [\%]\ (m=\text{masseter, temporalis}),\qquad \mathrm{AcI}=100\,\frac{\bar M-\bar T}{\bar M+\bar T}\ [\%],
  $$

  with $R_m$, $L_m$ the right and left p95 of muscle $m$ and $\bar M$, $\bar T$ the
  NaN-skipping means of the right and left masseter and temporalis p95. `usable` only if all
  four closers are `usable_amplitude` **and** their clench holds their maximum (`ref_source =
  mvc`), because the indices compare the clench contractions themselves. Cohort describe over
  usable participants (CI of the mean).
- **Cycle profiles** (101 points). Kinematic cycles of `open_close` and `chewing` with `ok`, EMG
  samples $I_i=\{n: t^\text{start}_i\le t_n\le t^\text{end}_i\}$ with
  $\lvert I_i\rvert\ge\max(\operatorname{round}(0.1\ \text{s}\cdot f_s),2)$
  (`MIN_CYCLE_EMG_S`), the channel-cycle rule of §3, and `time_normalize` (linear over the
  sample index, not the time stamps):

  $$
  \hat e_i(p)=\operatorname{interp}\Bigl(\tfrac{p}{100};\ \bigl\{\tfrac{k}{\lvert I_i\rvert-1},\,e_{n_k}\bigr\}_{k:\,e_{n_k}\text{ finite}}\Bigr),\qquad p=0,\dots,100,
  $$

  NaN outside the first and last finite sample. The opening angle is normalized the same way.
- **Co-activation** (Winter's co-contraction index, CCI, per cycle, `cycles`, `analysis.py:cci`). $O_n$ is the mean of
  the shape-usable digastrics, $C_n$ the mean of the shape-usable closers (normalized %,
  NaN-skipping across channels):

  $$
  \mathrm{CCI}=200\,\frac{\sum_{n\in S}\min(O_n,C_n)}{\sum_{n\in S}(O_n+C_n)}\ [\%],\qquad S=\{n\in I_i:\ O_n,C_n\text{ finite}\}.
  $$

  The opening half holds the samples with $t_n\le t^\text{peak}_i$ (peak opening), the closing
  half those after, in `open_close` and `chewing`. NaN without a usable opener and closer or
  with a zero denominator. Cohort `cci` takes per participant the median over cycles, then
  describe per task (CI of the mean).
- **SPM** (`spm`, `stats/cohort_emg.py:spm_tests`, spm1d, α = 0.05, two-tailed). A curve with any
  NaN node is dropped. Tests and inference are in an07 §10.
  - Confirmatory, parametric paired t on subject means (NaN-skipping mean over cycles), n ≥ 5,
    Holm over the two tests on each test's smallest cluster p (1 without a cluster).
    `h0reject` means `p_holm` < 0.05, `h0reject_raw` is the unadjusted spm1d decision. Test 1
    is masseter L vs R over the chewing cycle (both shape-usable). Test 2 is openers vs closers
    over the open-close cycle, each the mean of its shape-usable channels per cycle, then over
    cycles, divided by its own maximum, $\bar e^\text{pk}(p)=\bar e(p)/\max_{p'}\bar e(p')$.
  - Variability and robustness of the data (S2). A one-way ANOVA across participants (cycles as
    repetitions, at least 3 complete cycles and 3 participants) on the opening angle
    (`open_close`) and on masseter_r activity (`chewing`, shape-usable), and a
    single-participant nonparametric paired t of masseter L vs R in chewing (at least 6
    complete cycles, min(1000, 2ⁿ) permutations seeded per participant), with a count of
    significant participants.
  - Variance ratio and CMC (an07).

### 4.1 Activity relevance

Stage `emg_relevance` (`emg/relevance.py:relevance`, activity rule, D19). In the unloaded tasks
some muscles stay near rest (the closers during open-close), and a low normalized value there is
noise, not activation. Each participant × task × muscle cell is classified as **active** or
**near rest**, marked in figures and tables and never dropped. The rule was fixed before any
value was computed. Per channel, over the rest-phase samples $n\in\mathcal V_\text{rest}$ that
are finite and outside the analysis mask:

$$
\mu_c=\frac{1}{\lvert\mathcal V_\text{rest}\rvert}\sum_{n\in\mathcal V_\text{rest}}e_n,\qquad s_c=\sqrt{\frac{1}{\lvert\mathcal V_\text{rest}\rvert-1}\sum_{n\in\mathcal V_\text{rest}}(e_n-\mu_c)^2},\qquad \theta_c=\max\bigl(\mu_c+k\,s_c,\ \pi_\text{min}\bigr),
$$

$$
\text{active}_{cj}\iff Q_{95}\bigl(e^{(j)}\bigr)_c\ge\theta_c,
$$

with $Q_{95}(e^{(j)})$ = `emg:activation.p95_pct` of task $j$ (not rest), $k$ =
`stages.emg_relevance.k_sd` = 3 and $\pi_\text{min}$ = `min_pct` = 5 %. Table `relevance` holds
`rest_mean_pct`, `rest_sd_pct`, `threshold_pct`, `p95_pct`, `active` and `reason` ("below rest
+ k SD", "below 5 %", or "no data" when the p95 or the threshold is non-finite). The paper views
(`emg_landscape`, `table_emg_activation`) show per task and muscle the median `p95_pct` over the
participants and the count of participants in whom the muscle is active, and per muscle the SNR
(`qc:emg.snr_db`) and `emg:refs.mvc_over_task`. In open-close, for example, the right masseter
is active in `\numActiveMasseterROpenClose` (11) and the right digastric in
`\numActiveDigastricROpenClose` (13) participants.

> **Paper wording.** A muscle was considered active in a task when the 95th percentile of its
> normalized envelope during the task reached both the resting mean plus three standard
> deviations and 5 % of the largest recorded activity. Otherwise it was reported as near rest.

## 5. Frequency domain

Exploratory (frequency content and movement bandwidth, X1), `biomech/spectral.py`.

- **Spectra** (`spectral.py:welch_masked`, called from `analysis.py:_spectra`). Per motion
  phase and MVC phase, on the cleaned EMG $y$. Segments of
  $L=\operatorname{round}(0.5\ \text{s}\cdot f_s)$ = 2000 samples, hop $L/2$, starting at sample
  0. A segment $s$ is used for a channel only if none of its samples is masked ($M$) or
  non-finite. Per segment, with Hann window $w$:

  $$
  P_s(f_j)=\gamma_j\,\frac{\bigl|\sum_{l=0}^{L-1}w_l\,(y_{s+l}-\bar y_s)\,e^{-i2\pi jl/L}\bigr|^2}{f_s\sum_l w_l^2},\qquad \gamma_j=\begin{cases}1&j=0\text{ or }j=L/2\\2&\text{else}\end{cases},\qquad P(f_j)=\frac{1}{\lvert\mathcal S\rvert}\sum_{s\in\mathcal S}P_s(f_j),
  $$

  with $\mathcal S$ the clean segments ($P$ = NaN without any) and resolution $f_s/L$ = 2 Hz.
  Stored for 10–500 Hz (`emg.spectral`, arrays `spectral__<phase>__psd`, `spectral__freq`).
- **Descriptors**, mean and median frequency (MNF, MDF) and band shares (`mean_median_freq`,
  `band_shares`, bins
  $\mathcal F=\{f_j\in[20,450]\ \text{Hz}\}$):

  $$
  \mathrm{MNF}=\frac{\sum_{\mathcal F}f_j\,P(f_j)}{\sum_{\mathcal F}P(f_j)},\qquad \mathrm{MDF}=\min\Bigl\{f_k\in\mathcal F:\ \frac{\sum_{f_j\le f_k}P(f_j)}{\sum_{\mathcal F}P(f_j)}\ge 0.5\Bigr\}\ (\text{no interpolation}),
  $$

  $$
  \texttt{share\_<lo>\_<hi>}=\frac{\sum_{lo\le f_j<hi}P(f_j)}{\sum_{\mathcal F}P(f_j)}\quad\text{for }[20,50),[50,100),[100,200),[200,450)\ \text{Hz}
  $$

  (half-open, so the 450 Hz bin is only in the denominator). `mnf_sd_within_hz` is the SD
  (ddof 1) of the per-segment MNF (MNF of each $P_s$), `n_windows` the number of clean
  segments. NaN where the in-band power is zero or NaN.
- **Cohort** (`stats_emg.spectral_cohort`, `cohort_emg.py:spectral_tables`, shape-usable
  channels, per task and muscle, over participants $p$):

  $$
  \mathrm{SD}_\text{between}=\operatorname{SD}_{p}(\mathrm{MNF}_p)\ (\text{ddof }1),\qquad \mathrm{SD}_\text{within}=\sqrt{\operatorname{mean}_p\,\texttt{mnf\_sd\_within}_p^2},\qquad \texttt{between\_over\_within}=\frac{\mathrm{SD}_\text{between}}{\mathrm{SD}_\text{within}}
  $$

  plus `mnf_mean_hz` and `mdf_mean_hz`. Spectral shape depends on electrode placement,
  inter-electrode distance and tissue as much as on the muscle, which argues for standardized
  electrode protocols (S2).
- **SPM along frequency** (`stats_emg.spectral_spm`) on the per-segment spectral shape of
  `open_close`, `chewing` and `mvc_closing` (arrays `spectral__<phase>__win`,
  `analysis.py:coarse_log_shape`), in 44 bins $b$ of 10 Hz from 20 to 460 Hz, each
  $[lo,lo+10)$ (`COARSE_EDGES`). Per segment

  $$
  \bar P_{s,b}=\operatorname{mean}_{f_j\in b}P_s(f_j),\qquad S_{s,b}=\log_{10}\frac{\bar P_{s,b}}{\sum_{b'}\bar P_{s,b'}} ,
  $$

  and the participant curve is the NaN-skipping mean of $S_{s,\cdot}$ over the segments. The
  tests are masseter L vs R in chewing (paired t on participant means, n ≥ 5) and the
  participants ANOVA on masseter_r in chewing (complete segments as repetitions, at least 3 per
  participant), which shows where in frequency participants differ. Clusters are reported in Hz
  at bin centres (25 to 455 Hz) and drawn as grey bars above the curves.
- **Mains-removal spectra and chain examples** (`emg.analysis.chain_products`, display only, for
  the data views `data_emg_spectra` and `data_emg_chain`, [an10](an10_data_atlas.md)). Per
  phase the Welch PSD (`scipy.signal.welch`, Hann, 1 s segments, 50 % overlap, constant
  detrend, ≤ 500 Hz) of the raw EMG (median removed) and after mains removal at the phase's line
  frequency (`mains__<phase>__raw_psd`, `__demained_psd`, `__line_hz`). For `rest`,
  `open_close` and `chewing` a 2 s example of every channel at each step (raw, mains removed,
  band-passed, masked envelope in % of max recorded, analysis mask, `chain__<phase>__*`),
  starting 0.4 s before the first movement onset of the phase, or 1 s into the phase when it
  has no cycles (`analysis.py:chain_window`). The "mains removed" step here is recomputed with
  a constant-amplitude model per block (`amp_order` 0, robust weights as configured), not the
  BIC-selected order of §2.2. The band-passed step is the analysis signal $y$.

## 6. Hard-coded parameters

Constants that are not configuration keys. Values stated in the text above are not repeated.

| Constant | Value | Where |
|---|---|---|
| `DEFAULT_BLOCK_S`, `DEFAULT_HARMONICS` | 1 s, 9 | `jtsmm/emg/mains.py` |
| `EMG_BAND`, `HARMONIC_MARGIN_HZ` | 20–450 Hz, 2 Hz | `mains.py` |
| `robust_env_s`, `floor_q`, `n_iter` | 0.05 s, 10th percentile, 2 | `mains.py` `remove_mains`, `_robust_weights`, `_reweighted_fit` |
| `AUTO_MAX_ORDER` | 3 | `mains.py` |
| `max_seconds`, `min_snr` | 120 s, 5 | `mains.py` `estimate_line_hz`, `measure_line_hz` |
| `_SHARE_HALF_HZ` (mains share) | ±1.5 Hz in 20–450 Hz | `mains.py` `mains_share` |
| `REF_EFFORT_FRAC`, `REFERENCE_TASKS` | 0.25, five tasks (§2.7) | `biomech/emg/prepare.py` |
| `MASK_WIN_S`, `MIN_CYCLE_EMG_S` | 0.25 s (≥ 16 samples), 0.1 s (≥ 2 samples) | `biomech/emg/analysis.py` |
| `GRID_HZ`, `COARSE_EDGES` | 100 Hz, 20–460 Hz in 10 Hz | `analysis.py` |
| `CHAIN_WINDOW_S`, `CHAIN_LEAD_S` | 2 s, 0.4 s | `analysis.py` |
| `WARMUP_S` | 2 s | `biomech/emg/causal.py` |
| LMM floor, minimum participants | 0.1 %, 5 | `stats/cohort_emg.py` `activation_tables` |

## 7. Low-frequency mask validation

Exploratory (`mask_validation`, `analysis.py:mask_validation`, cohort
`cohort_emg.py:mask_validation_table`). Does the low-frequency rule hit samples whose
band-passed EMG is still contaminated? Per channel and task (not `rest`, only where the rule
hits at all) the cleaned signal is cut into consecutive non-overlapping windows of
$n_w=\max(\lfloor 0.25\,f_s\rfloor,16)$ = 1000 samples from the phase start (a trailing
remainder is dropped, at least 4 windows needed). *Masked* windows have more than 50 % of their
samples hit by the low-frequency rule. *Clean* windows have no sample hit by **any** rule,
analysis or flag-only, and none inside the dilated (±0.1 s) analysis mask
(`MaskResult.any_hit`, undilated hits or analysis mask). The low-frequency hits are not in the
analysis mask, so "not masked" would not mean clean. A channel-task needs at least 2 masked and
4 clean windows. Per window $w$, with $P_w$ the Hann-windowed periodogram of the mean-removed
window:

$$
\mathrm{sh}_w=\frac{\sum_{20\le f_j<40}P_w(f_j)}{\sum_{20\le f_j\le 450}P_w(f_j)},\qquad \mathrm{MNF}_w=\frac{\sum_{20\le f_j\le 450}f_j\,P_w(f_j)}{\sum_{20\le f_j\le 450}P_w(f_j)} .
$$

The pre-stated rule calls the low-frequency rule *conservative* for a channel-task when
$\operatorname{median}_\text{masked}(\mathrm{sh})\in[Q_{25},Q_{75}]_\text{clean}(\mathrm{sh})$
**and**
$\operatorname{median}_\text{masked}(\mathrm{MNF})\in[Q_{25},Q_{75}]_\text{clean}(\mathrm{MNF})$.
The cohort table `stats_emg.mask_validation` gives overall (`muscle = all`) and per muscle the
conservative share and the median masked minus clean differences of the per-channel-task
medians. Activity confounds the comparison, since masked windows fall in movement and clean
ones include holds.

In run r24a (13 adults, a dated record of 2026-12-11, no paper macro) 137 channel-tasks
qualified, 54 % of them conservative, with median differences of +0.003 in the 20–40 Hz <!-- num-ok: record of run r24a -->
share and +2.7 Hz in MNF, so the hit samples show no contamination signature. <!-- num-ok: record of run r24a -->
Together with the channel-cycles the rule would remove (§2.4), this is why the rule only flags.

## See also

- [`s04` EMG signal processing](../software/s04_emg_signal_processing.md) and
  [`s09` mains removal](../software/s09_mains_removal.md), the chain for software users
- [`h03` EMG front end](../hardware/h03_emg_frontend.md), channels, gain and polarity
- [`cv03` EMG setup and MVC](../calibration_validation/cv03_emg_setup_mvc.md), the reference
  contractions
- [an01](an01_cohort_and_quality.md) quality and usability flags,
  [an05](an05_timing_and_onsets.md) onsets, [an07](an07_statistics.md) statistics,
  [an10](an10_data_atlas.md) data views
- [Glossary of codes](README.md#glossary)

<!-- docs-reviewed: 2026-12-17 -->
