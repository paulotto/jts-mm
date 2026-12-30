<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# an01 — Cohort and data quality

Who was recorded and analysed in the dataset study, which takes entered, and how the quality
control (QC) measured every EMG, IMU and optical recording and the electrode check before each
take. Quality is flagged per channel and never used to exclude data. Stages `qc` (per
participant) and `qc_cohort` (cohort), code in `biomech/cohort.py` and `biomech/qc/`,
parameters `stages.qc.*` in `biomech/etc/biomech.yaml` (the study's `study.yaml` overrides
none of them).

## At a glance

| Item | Value |
|---|---|
| Analysed | `\numCohortNAll` (14) participants, nobody excluded since the cohort of 14 (D17) |
| Reported in the papers | `\numCohortN` (13) adults (reporting population, D35), `\numCohortFemale` (7) female, `\numCohortMale` (6) male, age mean `\numCohortAgeMean` (30.8) years, SD `\numCohortAgeSd` (11.5), range `\numCohortAgeMin` (23)–`\numCohortAgeMax` (57) |
| Subsets | jaw-IMU data in 13 of the 14, plausible condyle points in 11 of the 14 (run r24, `stats_kinematics:subjects`) and in `\numCondylesPlausible` (10) adults (an02), 2 of the 14 also in the systems study (T1, T2, an14) |
| EMG usability | shape: SNR ≥ 6 dB, amplitude: in addition ≤ 10 % of the reference effort masked (§3.2) |
| Electrode impedance | median `\numImpMedian` (22 kΩ), quartiles `\numImpQone` (15)–`\numImpQthree` (38) kΩ before the motion take, nothing excluded on it (§3.4) |

The EMG cleaning chain and its symbols are in [an03](an03_emg_processing.md) §2, the
statistics primitives (Spearman, bootstrap, Holm, Wilcoxon) in [an07](an07_statistics.md).

## Notation

| Symbol | Meaning |
|---|---|
| $t_k$ | sample time stamp of a stream (µs or s), $k$ in write order |
| $[t_0,t_1]$ | a phase window (master clock) |
| $\mathcal T$, $N_\mathcal T$ | the motion phases of the motion take (§3), number of EMG samples in them |
| $y_n$, $x_n$ | cleaned / raw EMG sample (an03 notation), $f_s$ the EMG sampling rate |
| $E^u_n$ | unmasked 150-ms RMS envelope (an03 §2.4–2.5) |
| $\ell_n$ | 1–20 Hz level of the raw signal (an03 §2.4) |
| $M_n$, $h^r_n$ | dilated analysis mask (an03 §2.4), undilated hit of rule $r$ |
| $f_0$ | grid (line) frequency of the motion take |
| $Z$, $\lvert Z\rvert$ | electrode–skin impedance, its magnitude (kΩ) |
| $p$, $m$ | participant, muscle |

## 1. Cohort manifest

The participant information is **sex and age, encoded in the session folder names**
(`session_<sNN>_<m|f>_<age>[_mvc][_<tag>]_<UTC>_<id8>`, `cohort.py:_SESSION_RE`). There are no
anthropometric, clinical, dental or handedness data. The study's `cohort.yaml` copies sex and
age once. `biomech cohort check` re-parses the folder names and fails on any disagreement, a
missing `session.h5`, a missing motion take (or MVC take of an included participant while
`require_mvc` is true), a take listed under the wrong kind, a participant listed twice, and an
exclusion without a reason (`cohort.py:Cohort.validate`). *(Shortened in the public version:
participant privacy.)*

```bash
biomech cohort draft --data-dir data/pilot_study/jtsmm_data --study icorr2027   # starting point
biomech cohort check --config experiments/dataset_study/study.yaml
```

**Privacy.** Demographics are reported in aggregate only (`Cohort.demographics()`,
`qc_cohort.demographics`: n, n female, n male, age mean, SD (ddof 1), min and max of the
included participants). With about 13 people, age plus sex identifies them.

> **Paper wording.** Participant information was limited to sex and age, which are reported in
> aggregate only.

## 2. Inclusion and repeated takes

- **Primary takes.** The first complete motion take and the first complete MVC (maximal
  voluntary contraction) take per participant. Later takes are listed under `secondary` and
  never pooled. s02's later takes are secondary.
- **Exclusions** are a human decision recorded in the manifest with a reason, never drafted
  automatically.
- **Dataset study.** Nobody is excluded since the cohort of 14 (D17, 2026-10-21), so the
  analysis of record has n = 14. It is included now, its missing mandible-IMU orientation is a
  documented unavailable unit, and the papers leave it out through the `reporting_population`
  run (an07 *Reporting population*). *(Shortened in the public version: participant privacy.)*
- **Recording days** (an20). Six days within two weeks, one to four participants per day, the
  same firmware, recorder configuration and protocol, the stereo rig recalibrated between
  sessions. From the fifth day on (s10–s14) the recorder stored the calibration in use and the
  tag corners. The artefacts give day 1 … 6 (dates withheld), per take in
  `acquisition_cohort:per_session`.

## 3. QC stage (`qc`, `qc_cohort`)

`qc` runs per participant on both takes (`qc/report.py`, `qc/metrics.py`). It reads only the
phase windows and takes about 5–13 s per participant, mostly the EMG cleaning, which the
participant's `emg` and `timing` units reuse (`ctx.emg_prep`, an08). The motion phases
$\mathcal T$ are `rest`, `open_close`, `protrusion_retrusion`, `left_right`, `chewing` and
`free_motion` of the motion take (`report.py:MOTION_PHASES`).

| Table | One row per | Main columns |
|---|---|---|
| `sessions` | take | `duration_s`, `n_phases`, `missing_phases`, `n_mcu_logs` (firmware log events), integrity-report counts (`integrity_overall`, `_errors`, `_warnings`, `emg_precheck`, `hdf5_check`) |
| `phases` | phase | `phase`, `kind`, `t_start_us`, `t_end_us` (master µs), `phase_s` |
| `emg` | muscle | the EMG metrics of §3.1 and the flags of §3.2 |
| `emg_check` | take × muscle | the pre-take EMG check (§3.4) |
| `imu` | IMU slot × stream | `n`, `rate_hz`, `nonmono_n`, `coverage`, `coverage_min_phase`, `acc0_frac` (§3.3) |
| `optical` | body × phase (calibration holds included) | `n_frames`, `lock_frac` |
| `imu_intervals` | IMU stream | `rate_hz`, `interval_median_ms`, `interval_p01_ms`, `interval_p99_ms`, `interval_max_ms`, `long_interval_pct` (> 1.5 × median) |
| `imu_coverage` | IMU stream × phase | `coverage_pct` (samples present / expected at the median interval, at most 100 %) |
| `timeline_lanes` | stream lane | `lane`, `kind`, `rate_hz`, `lock_pct` (optical), `t0_us` (first phase start) |
| `timeline_segments` | covered interval | `lane`, `t0_s`, `t1_s` (a gap > 3 sample intervals splits a bar, optical: lock runs, `phase` for the protocol lane) |

The last four tables and two array families feed the views `data_imu_quality`,
`data_timeline` and `data_tracking_scene` (`qc/streams.py`), so these render without the
recorded session. `timeline__<body>__t_s` / `__fit_rms_mm` hold the optical fit residual
(stored by the capture as `reprojection_rms` with `rms_kind = kabsch_mm`, the RMS of the rigid
tag fit in mm) as min and max per bin, at most 4000 points (`RMS_BUDGET`).
`scene__<phase>__<body>__xyz` / `__key` hold the body origins in the reference camera frame,
thinned with stride $\max(1,\lfloor n/1500\rfloor)$ (`SCENE_MAX_FRAMES`), and three key poses.

`qc_cohort` adds `demographics`, `emg_flags` (channels not usable for shape or amplitude,
rest-noise limited, or with `mask_frac_task` > 0.01), `overview` (per participant
`emg_unusable_amplitude_n`, `emg_rest_noise_limited_n`, mean `emg_mask_frac_task`,
`lock_<body>` = unweighted mean of `lock_frac` over the motion phases, `quat_cov_<slot>`), and
the impedance tables `impedance` and `impedance_assoc` (§3.4).

### 3.1 EMG metrics (`report.py:emg_table`)

- **Grid frequency** `line_hz` (`take_line_hz`, an03 §2.1), from the first
  `signals.emg.line_hz_window_s` = 60 s of the take, on the channel with the largest raw SD.
  The nominal grid (`signals.emg.nominal_line_hz`, 50 Hz) is tried first, then 60 Hz, and if
  neither tone passes the acceptance test the nominal value is used. The MVC take gets its own
  value for its cleaning (not stored). An estimate on the short rest window latched onto noise
  (48.7 Hz on s01), and `remove_mains` then fitted the wrong frequency.
- **Cleaning** as in an03 (robust mains fit, 20–450 Hz zero-phase band-pass, artifact masks, no
  spike suppression).
- **Rest statistics** (motion take, `rest` phase, `EmgPrep.rest`, an03 §2.8):

  $$
  \texttt{rest\_rms\_uv}=\sqrt{\frac{1}{\lvert V\rvert}\sum_{n\in V}(y_n-\bar y_V)^2},\ V=\{n\in\text{rest}:\lnot M_n\},\qquad \texttt{rest\_env\_median\_uv}=\operatorname{median}_{n\in\text{rest}}E^u_n,\qquad \texttt{rest\_lf\_uv}=\operatorname{median}_{n\in\text{rest}}\ell_n .
  $$

  `rest_rms_uv` uses only the samples **outside** the analysis mask (NaN if all are masked,
  formerly all samples). `rest_env_median_uv` uses the envelope **without** any mask.
  `rest_lf_uv`, from the **raw** signal, is the scale of the low-frequency rule.
- **Reference amplitude.** `ref_p95_uv` is the 95th percentile of the masked 150-ms envelope in
  `mvc_opening` (digastric) or `mvc_closing` (masseter, temporalis), named in `ref_phase`.
  `ref_max1s_uv`, `ref_mask_frac` and `ref_mask_frac_effort` (an03 §2.6) are NaN without an MVC
  take. `ref_uv` (the normalization reference, the largest activity recorded, D11),
  `ref_source` (`mvc`, or `task` when a task exceeded the reference contraction) and
  `mvc_over_task` are defined in an03 §2.7. The SNR and the usability flags keep the frozen
  MVC/RVC (reference voluntary contraction) p95.
- **SNR** (signal-to-noise ratio, `metrics.py:snr_db`), reference level over resting envelope
  level,

  $$
  \texttt{snr\_db}=20\log_{10}\frac{A_\text{ref}}{\texttt{rest\_env\_median\_uv}},\qquad A_\text{ref}=\begin{cases}\texttt{ref\_p95\_uv}&\text{if finite}\\ \texttt{ref\_uv}&\text{otherwise (}\texttt{ref\_from\_task}=\text{True)}\end{cases}
  $$

  NaN when either operand is non-finite or ≤ 0. Without an MVC/RVC reference the task maximum
  `ref_uv` sets the SNR, but the amplitude family still needs a valid MVC/RVC reference.
- **Mains share** (`jtsmm.emg.mains.mains_share` via `metrics.py:channel_mains_share`), on the
  motion take's `rest` phase, `mains_share_raw` from the raw and `mains_share_clean` from the
  cleaned signal. Per channel the mean is removed and a Hann window $w_n$ applied over the
  sample index ($N$ phase samples, no resampling), $P(f_j)=\lvert\mathrm{rfft}(x\cdot w)\rvert^2_j$
  with $f_j=jf_s/N$, and

  $$
  S=\frac{\sum_{f_j\in B\cap H}P(f_j)}{\sum_{f_j\in B}P(f_j)},\qquad B=\{f_j\in[20,450]\ \text{Hz}\},\qquad H=\bigcup_{k\in\mathcal K}\{f_j:\lvert f_j-kf_0\rvert\le 1.5\ \text{Hz}\},
  $$

  with $\mathcal K=\{k\le 9: kf_0<\min(452\ \text{Hz},f_s/2)\}$ (the fitted harmonics, an03
  §2.2). $S=0$ for < 16 samples or zero in-band power. Above about 0.5 interference dominates,
  below about 0.1 the channel is clean, as in [`s09`](../software/s09_mains_removal.md) §5.
- **Lead-off.** $\texttt{leadoff\_frac}=\frac{1}{N_\mathcal T}\sum_{n\in\mathcal T}\mathbf{1}[\text{P or N comparator bit set}]$,
  monitored during the recordings (`mcu.emg.leadoff.during_recording: true`).
- **Mask shares** (masks built per phase window, an03 §2.4):

  $$
  \texttt{mask\_frac\_task}=\frac{1}{N_\mathcal T}\sum_{n\in\mathcal T}M_n,\qquad \texttt{mask\_<rule>\_frac}=\frac{1}{N_\mathcal T}\sum_{n\in\mathcal T}h^{r}_n .
  $$

  $M$ is the union of `signals.emg.mask.analysis_rules` (default `rail`, `leadoff`,
  `envelope`). $h^r$ is reported for every rule (`rail`, `leadoff`, `envelope`, `lowfreq`),
  whether it excludes samples or only flags them (0 if not evaluated). Rules overlap and
  dilation adds samples, so the shares do not add up to `mask_frac_task`, and the `lowfreq`
  rule is not part of it under the default rules (low-frequency artifact flag, D14).

> **Paper wording.** Signal quality was described per channel by the resting noise (standard
> deviation of the cleaned signal at rest), the SNR (20·log10 of the 95th percentile of the
> reference-contraction envelope over the median resting envelope), the share of resting
> in-band power within ±1.5 Hz of the line harmonics, the share of samples with electrode
> lead-off, and the share of masked samples.

### 3.2 Usability instead of exclusion

Nothing is excluded (analysis plan §3 and its amendment on the low-frequency artifact rule).
Each channel gets flags (`stages.qc.usability.*`), and each analysis family takes what it needs.

| Flag | Definition | Used by |
|---|---|---|
| `usable_shape` | $\texttt{snr\_db}$ finite and ≥ `snr_min_db` (6 dB) | waveform shape, co-activation, SPM, spectral cohort |
| `usable_amplitude` | `usable_shape`, `ref_p95_uv` finite and `ref_mask_frac_effort` ≤ `ref_mask_max` (0.10), so ≤ 10 % of the MVC/RVC effort samples (unmasked envelope ≥ 25 % of the unmasked reference p95) in the analysis mask (amplitude usability, D9) | levels in % of the largest activity recorded (activation map, LMM, rest %), clench indices |
| `rest_noise_limited` | `rest_rms_uv` > `rest_noise_uv` (20 µV) | QC reporting only (`emg_flags`, `emg_rest_noise_limited_n`). The cohort `rest_activity` table keeps these channels |
| `lowfreq_flag` | `mask_lowfreq_frac` > `lowfreq_flag_frac` (0.10) (D14) | QC reporting only, the viewer shows the samples as "flagged (kept)". Its effect is a sensitivity analysis (`emg.mask_sensitivity`, `biomech sensitivity lowfreq_mask`, an03 §2.4) |
| `mask_*_frac` | share of task samples hit per rule (§3.1) | reporting |

A NaN `ref_mask_frac_effort` (no effort samples) makes `usable_amplitude` False. Timing
usability is decided per cycle (an05 §3). A channel-cycle with more than
`stages.emg.cycle_mask_max` (0.10) of its samples masked is NaN in the cycle profiles (an03
§3). Decoding uses all channels and masks only rail and lead-off (amendment on the decoding
inputs).

> **Paper wording.** No channel was excluded. A channel entered waveform-shape analyses when its
> SNR was at least 6 dB, and amplitude analyses when, in addition, no more than 10 % of its
> reference-contraction effort was masked.

### 3.3 IMU and optical metrics (`report.py:imu_table`, `optical_table`, `metrics.py`)

- **`rate_hz`**: $1/\operatorname{median}(\Delta t)$ over the unique, sorted time stamps.
- **`coverage`**: the share of motion-phase time outside sample gaps longer than
  `stages.qc.imu.gap_s` (50 ms). Per phase, with $t_{(1)}<\dots<t_{(K)}$ the unique stamps in
  $[t_0,t_1]$ and $g$ the differences of $(t_0,t_{(1)},\dots,t_{(K)},t_1)$,

  $$
  \mathrm{cov}=1-\frac{\sum_{g>\texttt{gap\_s}}g}{t_1-t_0},
  $$

  then averaged over the motion phases weighted by duration (`coverage_min_phase` the worst
  phase). The stretches before the first and after the last sample count as gaps, so a stream
  that stops shows up. For the participant recorded outside the protocol the mandible
  quaternion coverage is 0.0, its accelerometer 1.0.
- **`nonmono_n`**: $\#\{k: t_{k+1}-t_k\le 0\}$, sanitized in IMU preprocessing (an04).
- **`acc0_frac`**: share of motion-phase samples with sensor accuracy 0.
- **`lock_frac`**: share of optical frames with a finite pose, per body
  (`stages.qc.optical.bodies` = `mta`, `cra`) and phase. `mta` and `cra` are the slot names of
  the jaw array (mandibular tracking array) and the head array (cranial reference array). The
  optical pose and the IMU of an array carry the same name
  ([naming table](../README.md#naming-and-the-hardware-stack)). The head array (`cra`) is not
  tracked during the mandibular landmark holds by design.

### 3.4 Electrode impedance and the pre-take EMG check (`qc/impedance.py`)

Before each take the recorder ran `jtsmm emg check` and stored the result in the session
(`/meta/emg_check_json`, `/meta/emg_check_passed`), computed at the time by
`jtsmm/emg/impedance.py` and `jtsmm/emg/check.py`. The cohort tables are descriptive
(electrode impedance and jaw geometry, D21). Per muscle channel the check records:

- **|Z|** (`jtsmm.emg.impedance.estimate_impedance`). The ADS1299 AC lead-off current is a
  ±$I$ square wave at $f_t=f_\text{CLK}/2^{16}$ = 31.25 Hz, evaluated at
  $31.25\ \text{Hz}\times$ the ADC clock ratio measured from the time stamps. Its fundamental
  across the electrode pair has the amplitude $V_\text{tone}=\tfrac{4}{\pi}IZ_\text{loop}$
  ($Z_\text{loop}$ the loop through both electrodes and the series resistors), so

  $$
  \lvert Z\rvert=\frac{V_\text{tone}}{\tfrac{4}{\pi}\,I_\text{lead-off}}-R_\text{protect},\qquad R_\text{protect}=0.2\ \text{k}\Omega\ (2\times 100\ \Omega\text{ series resistors}),
  $$

  with $I_\text{lead-off}$ = `mcu.emg.leadoff.current_na` (6 nA default, 6 or 24 nA allowed).
  $V_\text{tone}$ is the least-squares amplitude $\sqrt{a^2+b^2}$ of a sine/cosine pair at
  $f_t$, fitted at the real sample times with an intercept, a linear trend and the mains
  harmonics below $\min(450\ \text{Hz},0.45f_s)$ as nuisance terms. The tone must exceed 4 × the
  median amplitude at 12 neighbouring frequencies ($f_t\pm k/T$, $k$ = 3…8, $T$ the capture
  duration, > 2 bins from mains), and $\lvert Z\rvert\ge 1$ kΩ, otherwise |Z| = n/a. All six
  pairs are measured at once, each with its own current source and sink. Contact limit 50 kΩ
  (`CONTACT_Z_MAX_KOHM`).
- **Noise** (`check.py:_bandpass_rms_no_mains`), a capture of a few seconds with lead-off off,
  mains removed (`remove_mains` at the capture's grid frequency, constant amplitude), then the
  20–450 Hz RMS by Parseval, $\sqrt{\sum_{f_j\in[20,450]}\gamma_j\lvert X_j\rvert^2/N^2}$ ($X$
  the rfft of the mean-removed capture, $\gamma_j=2$ except DC and Nyquist). Limit 10 µV
  (`NOISE_LIMIT_DEFAULT_UV`), 15 µV on the digastric channels CH3–4
  (`NOISE_LIMIT_BY_MUSCLE_UV`). This is the current code. Before 2026-11-09 the code keyed the
  15 µV limit to CH5–6, from an earlier montage, and the stored checks of the dataset
  recordings carry that older verdict. `noise_ok` and `noise_fail_n` below read the stored
  verdict ([cv03 §5.2](../calibration_validation/cv03_emg_setup_mvc.md#52-baseline-noise)).
- **Line peak**, the least-squares amplitude of the line tone (limit 50 µV,
  `LINE_PEAK_LIMIT_UV`).

The DRL (driven right leg, the bias and reference) electrode cannot be measured (CH8 reads the
bias node, IN8P is unwired).

**Bench check of the |Z| scale** (impedance scale on the bench (B1), 2026-11-04, change-log
entry written before the measurement). Resistors of nominal 10, 22, 47 and 100 kΩ (1 %,
multimeter values as the truth) across INxP–INxN of each channel in turn, cables as for a
participant, only that channel powered (`--active-channels n`), the bias drive sensing that
channel only (`--bias-channels n`), the DRL lead on the resistor's N side. Two captures per
resistor (re-seated), at 6 nA (the dataset's current) and 24 nA. A settings comparison before
the series (all channels powered, no DRL lead) read the same |Z| within 0.01 kΩ. <!-- num-ok: bench settings comparison (pre1 captures), printed by the bench script -->
At 6 nA the channel scale $k=\sum\lvert Z\rvert R/\sum R^2$ ($R$ the resistor value) has the
median `\numBenchImpK` (0.95), range `\numBenchImpKMin`–`\numBenchImpKMax` (0.92–0.99), the
largest single error is `\numBenchImpMaxErr` (8.5 %), and the two captures agree within
`\numBenchImpRepeat` (0.2 %). The stored |Z| stand (decision rule ±10 %). The error falls with
the resistance (a few percent high at 10 kΩ, up to `\numBenchImpMaxErr` (8.5 %) low at
100 kΩ), so near the contact limit |Z| reads a few percent low. Divided by the channel's k, the
median would be `\numBenchImpMedianScaled` (23 kΩ) (recorded `\numImpMedian` (22 kΩ),
descriptive, `--store`). The dataset paper no longer counts channels above the check's former
contact limit (not a recording criterion and without a source, 2026-11-09), the systems paper
keeps its bench sensitivity counts. Tables
`hardware/bench/tables/emg_impedance_{captures,channels,sensitivity}.csv`
(`scripts/bench/emg_impedance_bench.py`).

**Bench check of the board noise** (board noise on the bench (B2), 2026-11-04). Every channel's
inputs shorted and joined to the DRL input, dataset settings, the check's noise measurement
(`jtsmm emg check --no-impedance`, four captures). The board noise is `\numBenchNoiseMedian`
(0.5 µV) RMS (at most `\numBenchNoiseChannelMax` (0.6 µV) per channel) with no measurable line
peak, `\numBenchNoiseRatio` (0.03) of the participants' check noise `\numBenchNoiseVivoMedian`
(11.8 µV). The in-vivo check noise is therefore electrode, cable and participant noise (the
worn electrode cables cannot be shorted and were not tested). The check's noise and line limits
are design values without a source and are not reported in the dataset paper. Tables
`hardware/bench/tables/emg_noise_{captures,channels}.csv` (`scripts/bench/emg_noise_bench.py`).

**Tables.**

- **`qc:emg_check`** (`impedance.py:check_table`), per participant, take and muscle: `z_kohm`,
  `z_quality`, `contact_ok` (|Z| ≤ 50 kΩ), `noise_rms_uv`, `noise_total_uv` (without mains
  removal), `noise_ok`, `line_peak_uv`, `line_ok`, `check_passed` (whole check),
  `line_hz_check`. The takes are ordered by session creation time (`order`, `minutes` since the
  first check), and the electrodes stay on between them.
- **`qc_cohort:impedance`** (`impedance.py:summary`), per take and muscle and over all muscles:
  median, quartiles and range of |Z|, `above_limit_n` (measured channels above 50 kΩ, channels
  without a value not counted), `noise_fail_n`, `line_fail_n`, `takes_passed_n` / `takes_n`.
  The change from the first to the second take (same electrodes) uses the participant as the
  unit,

  $$
  \Delta_{pm}=Z^{(2)}_{pm}-Z^{(1)}_{pm},\qquad \tilde\Delta_p=\operatorname{median}_m\Delta_{pm}.
  $$

  The rows `second_minus_first` store `minutes_median` and `n_channels`. Row `all` holds the
  spread of $\tilde\Delta_p$, `n_negative` and the two-sided Wilcoxon signed-rank test against
  0 (`wilcoxon_p`, an07 §16.1). The median change was `\numImpDrop` (−4.0 kΩ) within
  `\numImpDropMinutes` (3) minutes, negative in all `\numImpDropNegative` (13) participants,
  p = `\numImpDropP` (2.4e-04). Row `all_channels` holds the $\Delta_{pm}$ pairs, descriptive
  only (the six channels of a participant are not independent).
- **`qc_cohort:impedance_assoc`** (`impedance.py:associations`, method in an07 §16.1), the check
  against the recorded rest signal of the motion take. Relations x → y: |Z| against `snr_db`,
  `rest_rms_uv`, `rest_lf_uv` and `mains_share_raw` (Holm family `check_vs_recorded`, 4 tests),
  check noise against `rest_rms_uv` and line peak against `mains_share_raw` (`check_vs_check`,
  2 tests). Per relation over the channels with both values: the pooled Spearman ρ
  (`rho_pooled`, participant-cluster CI `rho_pooled_lo/hi`), the within-participant and
  within-muscle rank correlations (`rho_within_pid`, `rho_within_muscle`), and the **rank
  slope** with participant and muscle as fixed effects (`rho_adj`, a slope, not a correlation,
  with `p_adj` and `p_holm`). The pooled ρ mixes differences between participants and between
  muscles into the association. The slope asks whether a channel with a higher |Z| than its
  participant's and muscle's usual one records a different rest signal. |Z| against
  `rest_lf_uv`: pooled ρ `\numImpLfRho` (0.50) (CI `\numImpLfRhoCI` ([0.33, 0.66])), slope
  `\numImpLfSlope` (0.36), Holm p `\numImpLfPHolm` (0.055). |Z| against `snr_db`: pooled ρ
  `\numImpSnrRho` (−0.44), slope `\numImpSnrSlope` (0.00), Holm p `\numImpSnrPHolm` (1.00).

**Nothing is excluded on the check.** The check judged the contact, `qc:emg` judges the
recorded data. Almost every check "failed" on the strict noise limit, without any consequence
for the recorded channels.

> **Paper wording.** Electrode–skin impedance was measured before each recording from the
> amplifier's 31.25-Hz AC lead-off current (least-squares tone amplitude, corrected for the
> square-wave fundamental and the on-board series resistance). Its association with the
> recorded resting signal was assessed with Spearman correlations and with a rank regression
> including participant and muscle as fixed effects (Holm-corrected). The change between the
> first and second recording was tested with the Wilcoxon signed-rank test on the median
> change of each participant.

## See also

[an03 EMG processing](an03_emg_processing.md),
[an04 IMU processing](an04_imu_processing.md),
[an07 statistics](an07_statistics.md) (reporting population),
[an20 acquisition quality](an20_acquisition_quality.md),
[analysis plan](../../experiments/dataset_study/analysis_plan.md) §3,
[glossary of codes](README.md#glossary).

<!-- docs-reviewed: 2026-12-17 -->
