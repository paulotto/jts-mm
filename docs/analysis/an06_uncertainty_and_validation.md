<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# an06 — Uncertainty and validation

How the dataset pipeline quantifies measurement uncertainty and how it enters the claims. The
core is a Monte Carlo null for the misalignment of a fixed hinge against its noise (C1): a
perfect hinge, perturbed with each participant's own pose noise and refitted like the data,
shows how large a residual tracking noise alone produces. Against the pre-specified in-vivo
null, the best-fit fixed hinge lies above the noise in `\numHingeAboveInvivo` (11) of
`\numHingeTested` (13) adults (cohort p `\numHingeInvivoP` (0.009)). The post hoc hinge through
the condyle points (hinge at the joint, D33) exceeds its own in-vivo null in
`\numTmjInvivoAbove` (12) of `\numTmjInvivoTested` (13) adults.
Code in `biomech/uncertainty/montecarlo.py` (stage `uncertainty`) and
`biomech/kinematics/clinical.py`.

## At a glance

| Null (tag, §3) | Hinge axis | Above the null (13 adults) | Cohort p |
|---|---|---|---|
| `bench` | best fit | `\numHingeAboveBench` (13) of `\numHingeTested` (13) | |
| `invivo` (pre-specified primary) | best fit | `\numHingeAboveInvivo` (11) of `\numHingeTested` (13), ratio `\numHingeRatio` (1.18) | `\numHingeInvivoP` (0.009) |
| `invivo_slow` | best fit | `\numHingeSlowAbove` (6) of `\numHingeSlowTested` (13) | `\numHingeSlowP` (0.55) |
| `invivo_motion` | best fit | `\numHingeMotionAbove` (2) of `\numHingeMotionTested` (13) | `\numHingeMotionP` (0.99) |
| `invivo_teeth` | teeth-only refit | `\numHingeTeethAbove` (11) of `\numHingeTeethTested` (13) | `\numHingeTeethP` (0.0085) |
| `bench_tmj` | through the condyle points | `\numTmjBenchAbove` (13) of `\numTmjBenchTested` (13), ratio `\numTmjBenchRatio` (40.89) | `\numTmjBenchP` (0.0001) |
| `invivo_tmj` | through the condyle points | `\numTmjInvivoAbove` (12) of `\numTmjInvivoTested` (13), ratio `\numTmjInvivoRatio` (3.91) | `\numTmjInvivoP` (0.0002) |

The ratio is the cohort median of the observed hinge residual divided by the 99th percentile of
its null, per participant (§3, above 1 means above the noise). The hinge models (fits,
residuals) are in an02 §6, the statistics (Monte Carlo p, signed-rank
test of log ratios, BCa interval) in an07 §1–§4 and §14, the validation against Qualisys and
Delsys in an14. TMJ is the temporomandibular joint, BCa the bias-corrected and accelerated
bootstrap, P99 the 99th percentile, MAD the median absolute deviation.

## Notation

Rigid-body notation follows an02 §0. ${}^{A}T_{B}$ is the pose of frame B in frame A and maps
points from B to A (code `T_a_from_b`).

| Symbol | Meaning |
|---|---|
| $T_t = {}^{\mathrm{Max}}T_{\mathrm{MP}}(t) = \begin{bmatrix} R_t & \mathbf t_t \\ 0 & 1\end{bmatrix}$ | pose of the jaw array MP in the maxillary frame Max at frame $t$ (SE(3)), $T^{\text{raw}}$ unsmoothed, $T$ low-passed |
| $\theta_t$ | measured opening angle $\theta_y$ (an02 §3) at frame $t$ of an opening, relative to its start pose $T_0$ |
| $(\hat{\mathbf n}, \mathbf s)$ | hinge axis, unit direction and a point on it |
| $\operatorname{Exp}(\mathbf r)$ | rotation matrix of the rotation vector $\mathbf r$ (Rodrigues, an02 §0) |
| $P_\ell$ | hinge points in the mandibular frame, $\ell \in$ {incisor, left molar, right molar, left condyle, right condyle} (`HINGE_POINTS`) |
| $F$ | stacked frames of the openings used by a fit (≤ `max_frames_per_cycle` = 30 per opening after its start) |
| $r^{(M)}$ | incisor RMS residual of hinge model $M$ (`hinge_fit`, `hinge_tmj`, `rot_trans`, `hinge_teeth`) |
| $r^*_b$, $b = 1..N$ | the same residual on null simulation $b$, $N$ = `stages.uncertainty.n_sims` = 1000 |
| $\hat q_{0.99}$ | P99 of the finite null draws, linear interpolation (`numpy.percentile`) |
| $\boldsymbol\epsilon^{\mathrm{rot}}_t$, $\boldsymbol\epsilon^{\mathrm{tr}}_t$ | pose noise, rotation vector (deg) and translation (mm) per frame |
| $f_s$ | pose sampling rate (40 Hz) |
| $w$ | odd window length in frames, `odd_window(h, f_s)` $=2\lfloor h f_s/2\rfloor+1$ (an02 §1, 41 frames for $h$ = 1 s) |
| $s$ | participant seed, `participant_seed(seed, pid)` (an07, Seeds) |

<a id="1-reference-validation-g-stage-validation"></a>

## 1. Validation against a reference system (stage `validation`)

The analysis plan foresaw a comparison with Qualisys and Delsys inside the dataset study for
participants flagged `reference_subset` in `cohort.yaml` (the participant block of the session
plan with landmarks, MVC and motion battery recorded by both systems,
[cv05 §6](../calibration_validation/cv05_reference_validation_protocol.md#6-session-plan-blocks),
clocks registered with `docs/calibration_validation/cv05_sync_estimation.py`). No dataset
participant is flagged, so the stage reports `no_reference_data`
(`stats/cohort_misc.py:validation_status`) and the backup checks of §2 apply. The comparison is the separate **validation study**
(`experiments/jtsmm_validation/`, participants T1 and T2, an14, the systems paper). The dataset
paper cites it for the accuracy of JTS-MM and never pools its results.

## 2. Backup checks (always run)

| Check | Where | What it gives |
|---|---|---|
| Monte Carlo noise floor (§3), with the variants of the hinge null with 1000 simulations (D24), the teeth-only hinge and plausible subset (D25) and the hinge at the joint (D33) | stage `uncertainty`, cohort `stats_kinematics.hinge_noise_tests` | per participant above the null's P99, ratio, Monte Carlo p, cohort k of n and signed-rank test (an07 §14) |
| In-vivo stability floor (§3a) | `kinematics.anatomy` | the participant's own pose fluctuation at rest |
| Step-ladder trueness | systems study (an14 §8) | trueness and precision of both systems on the 20-mm ladder |
| Cross-modal validity | `imu`, `timing` | IMU against optical angle per estimator (an04 §4), lead per mechanical onset source (an05 §2, §3) |
| EMG onset robustness (3 detectors × 4 mechanical sources × 3 onset rules) | `stats_timing.timing_spec`, `variability.spec_curve` | specification curve of the opening lead (36 variants, an07 §11) |
| Qualisys check of the hinge models (§4) | systems study, stage `ref_hinge` | how much of the C1 residual is anatomy and how much tracking error (cited, n = 2) |

The spread of the open-close opening lead over the 36 variants is 3.64 times its
between-participant SD (run r24a, `variability:spec_curve`). Including the participant
recorded outside the protocol (14 analysed), the best-fit hinge is above its in-vivo null in
`\numHingeAboveInvivoAll` (12) of `\numHingeTestedAll` (14) (ratio `\numHingeRatioAll` (1.20)).

**Rule for claims.** C1 and the lead of muscle activity over motion (C2) are claimed only where
they exceed the propagated noise floor. For C1 the noise is propagated through the whole chain
(pose noise, low-pass, frame subsample, hinge refit), and the decision is
$r_{\text{obs}} > \hat q_{0.99}$ per participant, graded by the Monte Carlo p and the ratio
$r_{\text{obs}}/\hat q_{0.99}$. Over the cohort the count k of n and the signed-rank test of
$\log(r_{\text{obs}}/\hat q_{0.99})$ treat each participant as one observation (an07 §14).
For C2 the chance null of the lead (window bias, an05 §3.0) and the surrogate nulls of the
order of muscle and motion events (an05 §3.3) play the role of the noise floor. The CI of the
observed residual (§3) is reported, not used in the decision. Design values carry
order-statistic bounds (an07 §13).

## 3. Monte Carlo noise floor of the hinge residual (`uncertainty/montecarlo.py`, stage `uncertainty`)

A hinge fitted to noisy poses never has zero residual. Only a residual above the null
distribution under "a perfect hinge, measured with this participant's noise" is evidence of
non-hinge motion. The stage uses the openings and hinge data of the kinematics stage (an02 §6):
`ok` open_close cycles (`kinematics/coupling.py:openings`, ≥ 5 valid frames and a valid start),
at most `hinge.max_frames_per_cycle` = 30 frames per opening, spread evenly over its valid
frames.

**Observed residual.** `obs_<model>_mm` is the incisor RMS of `hinge_fit`, `hinge_tmj`,
`rot_trans` and the teeth-only `hinge_teeth` (D25) (`hinge_fits`, an02 §6),

$$
r^{(M)}_{\text{obs}} = \sqrt{\frac{1}{F}\sum_{f=1}^{F}\big\lVert \hat{\mathbf p}^{(M)}_f - \mathbf p_f\big\rVert^2},
$$

with $\mathbf p_f$ the incisor position at stacked frame $f$ and $\hat{\mathbf p}^{(M)}_f$ the
model's prediction from the opening's start pose.

**Null hypothesis, a perfect hinge** (`null_distributions`).

- *Ideal poses.* Per opening, with the **measured** opening angle $\theta_t$ (radians) and the
  fitted `hinge_fit` axis $(\hat{\mathbf n}, \mathbf s)$,

  $$
  T^{\text{ideal}}_t = H(\theta_t)\,T_0,\qquad
  H(\theta) = \begin{bmatrix} R(\theta) & \mathbf s - R(\theta)\mathbf s \\ 0 & 1 \end{bmatrix},\qquad
  R(\theta) = \operatorname{Exp}(\theta\,\hat{\mathbf n}),
  $$

  with $T_0$ the measured start pose. Frames with NaN θ (untracked) stay NaN, and an opening
  whose start pose is invalid gives no ideal poses.
- *Noise* (`_noisy`), left-multiplied per frame, $T'_t = \delta T_t\,T_t$ with $\delta T_t$
  the noise pose,

  $$
  R'_t = \operatorname{Exp}(\boldsymbol\epsilon^{\mathrm{rot}}_t)\,R_t,\qquad
  \mathbf t'_t = \operatorname{Exp}(\boldsymbol\epsilon^{\mathrm{rot}}_t)\,\mathbf t_t + \boldsymbol\epsilon^{\mathrm{tr}}_t .
  $$

  Bench noise is white, $\boldsymbol\epsilon^{\mathrm{rot}}_t \sim \mathcal N(0, \sigma_r^2 I_3)$
  and $\boldsymbol\epsilon^{\mathrm{tr}}_t \sim \mathcal N(0, \sigma_t^2 I_3)$ independently per
  frame. In-vivo noise is a block bootstrap of the participant's own rest residuals
  (`ResidualNoise`, below, erratum on the in-vivo null from rest residuals).
- *Padding and low-pass* (erratum on the filtered bench null). The data were low-passed as
  whole phases (an02 §1), so the null pads each ideal opening with `PAD_S` = 1 s of hinge motion
  on both sides (θ reflected about the first and last frame, `np.pad` `mode="symmetric"`,
  start and peak are turning points), adds noise to every frame, low-passes once with
  `se3.lowpass` (the data's `lowpass_hz` and `lowpass_order`), and then cuts the opening out.
  Formerly each bare opening was filtered alone, with edge transients.
- *Guards.* No opening, or fewer than `MIN_FRAMES` = 10 valid frames in total, makes all
  `n_sims` draws NaN. A draw whose stacked frames are fewer than 10 stays NaN.
- *Refit.* The same frame subsample, then **`hinge_fit` only**, started at the true
  $(\hat{\mathbf n}, \mathbf s)$. The incisor RMS is one draw $r^*_b$, **1000** per noise level
  (D24, formerly 100). All openings are low-passed for all draws at once
  (`se3.lowpass_batch`, identical to filtering per draw).

**Noise levels.**

| Tag | Null hinge axis | Noise | Compared with | Plan |
|---|---|---|---|---|
| `bench` | best fit (`hinge_fit`) | white, $\sigma_t = 0.182/\sqrt3$ mm and $\sigma_r = 0.126°/\sqrt3$ per axis | `obs_hinge_fit_mm` | pre-specified |
| `invivo` | best fit | the participant's rest residuals (1-s running-median high-pass), resampled in 1-s blocks | `obs_hinge_fit_mm` | **pre-specified primary** |
| `invivo_slow` | best fit | rest residuals high-passed by a 3-s running median (`SLOW_HP_S`), resampled in 3-s blocks, noise down to about 0.3 Hz kept | `obs_hinge_fit_mm` | D24 sensitivity (`slow_noise: true`) |
| `invivo_motion` | best fit | the 1-s rest residuals × `motion_noise_scale` = 1.78 | `obs_hinge_fit_mm` | D24 sensitivity |
| `invivo_teeth` | best fit, refitted with the teeth-only hinge | the same draws as `invivo` | `obs_hinge_teeth_mm` | D25 sensitivity (`teeth_null: true`) |
| `bench_tmj` | through the two condyle points | as `bench` | `obs_hinge_tmj_mm` | D33, post hoc (`tmj_null: true`) |
| `invivo_tmj` | through the two condyle points | as `invivo` | `obs_hinge_tmj_mm` | D33, post hoc |

- **Bench values** (`BENCH_T_MM` = 0.182 mm, `BENCH_R_DEG` = 0.126°) are the 3-D precisions of
  the optical predecessor system (IEEE SENSORS 2025), derived there from in-vivo jaw movements
  of four participants against Qualisys, not a bench test of JTS-MM (the papers say "white
  noise at the precision of the predecessor system"). Split over the axes,
  $\sigma_{\text{axis}} = \sigma_{3D}/\sqrt3$.
- **In-vivo residuals** (`kinematics/clinical.py:rest_residuals`) come from the
  **unsmoothed** rest poses $T^{\text{raw}}_k$ (valid frames of the rest phase), in the same
  left-multiplied parametrization as the injected noise. With $\bar R$ the rotation mean and
  $\bar{\mathbf t}$ the mean translation,

  $$
  \delta R_k = R_k\bar R^{\top},\qquad
  \mathbf e_k = \big[\operatorname{rotvec}(\delta R_k)\ (\text{deg}),\ \ \mathbf t_k - \delta R_k\,\bar{\mathbf t}\ (\text{mm})\big] \in \mathbb R^6 .
  $$

  Per run of consecutive tracked frames (runs shorter than $w$ dropped) the centred running
  median is subtracted, $\tilde{\mathbf e}_k = \mathbf e_k - \operatorname{med}_{\lvert j-k\rvert \le (w-1)/2}\,\mathbf e_j$
  (`scipy.ndimage.median_filter`, edges `nearest`), $w$ = `odd_window(REST_HP_S = 1 s, f_s)`.
  This removes slow movement (swallowing, posture drift) and keeps the fast fluctuation.
- **Block bootstrap** (`ResidualNoise.draw`). Blocks of $w$ residual frames, each from a run
  drawn with probability proportional to its length and a uniform start, are concatenated
  over the padded opening and multiplied by `scale` (1, or `motion_noise_scale` for
  `invivo_motion`). The null so keeps the measured size *and* the frame-to-frame correlation,
  which white noise would miss, making the null too narrow.
- **Motion-noise scale** (addendum to D24). `\numHingeMotionScale` (1.78) is the largest of the
  four motion-to-rest ratios of the system-to-reference difference in the systems study
  (`ref_kinematics:segments`, movement pooled against rest: incisor `\numMotionRestRatioIncisorPOne`
  (1.25) / `\numMotionRestRatioIncisorPTwo` (1.46), rotation `\numMotionRestRatioRotationPOne`
  (1.30) / `\numMotionRestRatioRotationPTwo` (1.78), T1 / T2), a cited constant
  (`uncertainty.motion_noise_scale`, null = not computed). The ratio contains Qualisys noise and
  pose-dependent error, so the variant is conservative.
- **The slow and motion variants are conservative beyond measurement noise** (D33). They
  resample the participant's rest-pose fluctuation, whose P99 (`\numHingeInvivoNoiseMin`–`\numHingeInvivoNoiseMax`
  (0.4–2.8 mm) across participants) lies far above the bench tracking precision
  (`\numHingeBenchNoise` (0.13 mm) P99). It is mostly physiological motion of the resting jaw,
  which the motion variant multiplies further.
- **Condyle-hinge nulls** (hinge at the joint (D33), post hoc, `condyle_axis`,
  `null_distributions(..., through_condyles=True)`). The pre-specified C1 outcome is the
  residual of the *best-fit* axis, which may sit anywhere (`\numHingeAxisQualisysOpenPTwo`–`\numHingeAxisQualisysOpenPOne`
  (12–47 mm) from the condyle midpoint in the Qualisys takes, §4), where a rotation reproduces
  most of the forward condylar translation. It tests "no fixed axis at all". The anatomically
  specific form tests "not a hinge at the TMJ", with a perfect hinge about the axis through
  the condyle points as the null. With $\mathbf c_L$, $\mathbf c_R$ the condyle points at each
  opening's closed (start) pose, averaged over the $F$ stacked frames of the hinge data
  (`hinge_data`, so each opening weighs by its picked frames, exactly as `hinge_through` gets
  the axis of the observed `hinge_tmj`, an02 §6),

  $$
  \hat{\mathbf n}_{\text{TMJ}} = \frac{\mathbf c_L - \mathbf c_R}{\lVert\mathbf c_L - \mathbf c_R\rVert},\qquad
  \mathbf s_{\text{TMJ}} = \tfrac12(\mathbf c_L + \mathbf c_R).
  $$

  The axis points left minus right like the maxillary $+y$ axis, so a positive measured opening
  angle rotates the ideal jaw open as in the data (erratum on the axis of the condyle-hinge
  null. Before it the axis was right minus left and the ideal motion closed the jaw, a mirrored
  geometry under anisotropic noise). The null is rebuilt with the measured opening angles and
  the same noise, padding and filter. Each draw is refitted about the fixed axis through the
  (noisy) condyle points with only the angles free (`hinge_through`) and compared with the
  observed `hinge_tmj` residual (none without an opening with a valid start and ≥ 3 frames).
- **Without usable rest residuals** the floor SDs of §3a, which come from the same residuals
  (`pose_noise_residual`), are NaN too. The nulls `invivo`, `invivo_teeth`, `invivo_motion` and
  `invivo_tmj` are then NaN and the participant counts as untested for them (`above_*` False,
  `p_mc_*` NaN). Only `invivo_slow` falls back to white noise of the floor SDs, when the 1-s
  residuals exist but no rest run reaches 3 s. Without a rest phase `kinematics` writes no
  `floor_*` columns and the participant is untested. Earlier noise models (the SD of the
  quietest 1 s, then a first-difference estimator that assumed white noise) were biased low and
  withdrawn before reporting.

**Decision per tag** (`summarize`, the observed model per tag as in the table, `model_of`):

$$
\texttt{above} = \mathbb 1\big[r_{\text{obs}} > \hat q_{0.99}\big],\qquad
\texttt{ratio} = \frac{r_{\text{obs}}}{\hat q_{0.99}}\ (\text{NaN if } \hat q_{0.99} \le 0),\qquad
p_{\text{MC}} = \frac{1 + \#\{b : r^*_b \ge r_{\text{obs}}\}}{1 + N},
$$

over the $N$ finite draws (`n_sims_<tag>`). $\hat q_{0.99}$ lies between the 990th and 991st
of 1000 sorted draws, so it rests on about the 10 largest. `above_<tag>` is the pre-specified
rule, `null_<tag>_p50_mm` and `_p99_mm` are stored. $p_{\text{MC}}$ is at least 1/1001 (an07
§3.1). Without any finite draw `null_*`, `ratio_*`, `p_mc_*` are NaN and `above_*` False.

> **Paper wording.** "For each participant, a perfect hinge was simulated with the measured
> opening angles about the fitted axis, perturbed frame by frame with that participant's own
> pose noise at rest (block-resampled to keep its temporal correlation), low-pass filtered and
> refitted like the data (1000 simulations). The observed residual was called above noise when
> it exceeded the 99th percentile of the simulated residuals. The Monte-Carlo p value is
> $(k+1)/(N+1)$."

**CI of the observed residual** (`observed_ci`), `n_boot` = 100 draws, seed $s + 2$, each with

- a landmark perturbation of each of the five hinge points,
  $P^{(b)}_\ell = P_\ell + \sigma_\ell\,\mathbf z$ with $\mathbf z \sim \mathcal N(0, I_3)$,
  $\sigma_\ell = \max(\texttt{tooth\_sd\_mm} = 2\ \text{mm},\ \mathrm{MAD}_\ell)$ for the lower
  incisor and molars and $\max(\texttt{tmj\_sd\_mm} = 5\ \text{mm},\ \mathrm{MAD}_\ell)$ for the
  condyles ($\mathrm{MAD}_\ell$ the landmark's 3-D digitization MAD, used as a per-axis SD, 0
  when unknown),
- a cycle bootstrap, openings resampled with replacement,
- a refit of all three models, warm-started from the full-data fits (`hinge_fits(A, B, init)`,
  an02 §6, erratum on the exact rotation and translation fit), the incisor RMS per model.

`obs_<model>_ci_lo/hi` = $[Q_{0.025}, Q_{0.975}]$ of the draws ($Q_p$ the empirical
$p$-quantile), a coarse percentile interval with 100 draws. No CI for `hinge_teeth`, none with
fewer than 10 stacked frames, and resamples with fewer than 10 frames are skipped.

> **Paper wording.** "The uncertainty of the observed residual was obtained by perturbing the
> hinge landmarks (SD 2 mm for teeth, 5 mm for the palpated condyles, at least their
> digitization MAD) and resampling the openings (percentile interval of 100 draws)."

**Outputs.** Table `uncertainty.hinge_noise`, one row per participant (`n_openings`,
`n_frames`, `obs_*`, `null_*`, `above_*`, `ratio_*`, `p_mc_*`, `n_sims_*`, CI columns, a NaN
row with a `note` below 2 openings or 10 frames), arrays `null__<tag>` and `ci__<model>`. The
stage reuses the pose chain of the `kinematics` unit (`ctx.memo`, an08).

**Seeds** (`hinge_nulls`). $s$ (bench), $s + 1$ (in vivo, `invivo_teeth` reuses its draws),
$s + 2$ (CI), $s + 3$ (slow), $s + 4$ (motion), $s + 5$ (bench_tmj), $s + 6$ (invivo_tmj), so
adding a variant never changes another null. $s$ = `crc32("<seed>:<pid>") & 0x7FFFFFFF` from
the study `seed` (`pipeline.py:participant_seed`, an08 §1), so participants never share draws.

**Cohort** (`stats/cohort_kinematics.py`, method in an07 §14).

- `stats_kinematics.hinge_noise_summary`, the pre-specified row: n, `n_tested_bench`,
  `n_tested_invivo`, `above_bench_n`, `above_invivo_n`, and the median with BCa CI of
  `ratio_invivo`. A participant is tested only when its null exists (finite ratio).
- `stats_kinematics.hinge_noise_tests` (D24, D25, D33), per tag × group `all` /
  `plausible_condyles` (condyle depth check (D18)): `n_tested`, `above_n`, the median ratio
  with BCa CI, the one-sided Wilcoxon test of $\log(r_{\text{obs}}/\hat q_{0.99}) > 0$
  (`wilcoxon_log_ratio_p`), and the median and largest `p_mc`.
- The primary "above the in-vivo noise in k of n" stays, the variants are reported next to it,
  and in the dataset paper the condyle-hinge rows lead C1 (D33). Values beyond the table at the
  top: median ratio CI `\numHingeRatioCI` ([1.09, 1.46]) for the primary null and
  `\numTmjInvivoRatioCI` ([2.29, 10.18]) for the condyle hinge. D18-plausible adults above the
  condyle-hinge null `\numTmjInvivoPlausibleAbove` (10) of `\numTmjInvivoPlausibleTested` (10)
  (ratio `\numTmjInvivoPlausibleRatio` (3.37), p `\numTmjInvivoPlausibleP` (0.0010)). With
  the participant recorded outside the protocol `\numTmjInvivoAboveAll` (13) of
  `\numTmjInvivoTestedAll` (14) (ratio `\numTmjInvivoRatioAll` (3.91), p `\numTmjInvivoPAll`
  (0.0001)).
- Calibration test (`tests/test_r10_c1_null.py`, slow): a perfect hinge with `ResidualNoise`
  noise gives an approximately uniform Monte Carlo p (KS p > 0.01, median 0.3–0.7,
  P(p ≤ 0.05) < 0.15 over 80 replicates).

**Parameters** (`stages.uncertainty`): `n_sims` 1000, `slow_noise` true, `motion_noise_scale`
1.78, `teeth_null` true, `tmj_null` true, `n_boot` 100, `tooth_sd_mm` 2.0, `tmj_sd_mm` 5.0.
Module constants `PAD_S` 1.0 s, `MIN_FRAMES` 10, `SLOW_HP_S` 3.0 s, `BENCH_T_MM` 0.182,
`BENCH_R_DEG` 0.126, `kinematics/clinical.py:REST_HP_S` 1.0 s.

## 3a. In-vivo noise floor (`kinematics/clinical.py:noise_floor`, table `kinematics.anatomy`)

Computed on the rest phase twice, for the smoothed (`_smooth`) and the unsmoothed (`_raw`)
poses, with $\mathbf p_k$ the incisor position and $w_1 = \max(\operatorname{round}(1\,\text{s}\cdot f_s), 5)$ frames:

- `rest_incisor_rms_mm_*`, $\sqrt{\frac1K\sum_k\lVert\mathbf p_k - \bar{\mathbf p}\rVert^2}$ over
  the $K$ frames of the whole rest phase (includes swallowing and posture shifts), and
  `rest_theta_sd_deg_*`, the SD of the opening angle,
- `floor_incisor_rms_mm_*`, the same RMS in the **quietest** window of $w_1$ frames (windows
  stepped by $\lfloor w_1/4\rfloor$, fully tracked windows only, least incisor RMS), and
  `floor_theta_sd_deg_*`, the angle SD in that same window (since the erratum of
  2026-10-18 that also fixed the missing condyle height).
  A descriptive lower bound of rest stability (a minimum over windows, so biased low), reported
  and not used by the null,
- `floor_rot_sd_deg_*_{x,y,z}` and `floor_trans_sd_mm_*_{x,y,z}`, the per-axis SD (ddof 1) of
  the rest residuals $\tilde{\mathbf e}_k$ of §3 over the whole phase (`pose_noise_residual`).
  The `_raw` values are the white-noise fallback of the slow in-vivo null (§3).

> **Paper wording.** "The in-vivo noise floor was the incisor RMS in the quietest 1-s window of
> the rest recording. The fast pose fluctuation at rest (after removing motion slower than a
> 1-s running median) defined each participant's measurement-noise model."

## 4. Qualisys check of the hinge models (systems study, cited)

The dataset cannot separate anatomical non-hinge motion from its own tracking error. The
systems study fits the same two hinge models (the best-fit fixed axis and the axis through the
condyle points, an02 §6) to both systems on the same open_close and chewing openings (hinge
models on Qualisys, VD21). Each system uses its own maxillary frame with three points per
frame (incisor and both condyle points, the dataset fit uses five) and at most 30 frames per
opening as in the dataset (stage `ref_hinge`, `validation/hinge.py`, method, data rules and
parameters in an14 §11b).

Qualisys tracks with sub-millimetre precision, so its residual bounds the anatomical non-hinge
motion. The JTS-MM minus Qualisys difference is what tracking error adds to the dataset's C1
residual. Descriptive, n = 2, per participant plus the mean (an07 §17.5). The dataset paper
cites these values from the systems paper's snapshot and never re-reports them. Open-close,
JTS-MM / Qualisys:

| Quantity | T1 | T2 | Mean difference |
|---|---|---|---|
| Best-fit hinge residual (mm) | `\numHingeFitJtsmmOpenPOne` (3.02) / `\numHingeFitQualisysOpenPOne` (1.82) | `\numHingeFitJtsmmOpenPTwo` (2.68) / `\numHingeFitQualisysOpenPTwo` (1.19) | `\numHingeFitDiffOpenMean` (1.34) |
| Hinge through the condyle points (mm) | `\numHingeTmjJtsmmOpenPOne` (8.58) / `\numHingeTmjQualisysOpenPOne` (8.57) | `\numHingeTmjJtsmmOpenPTwo` (5.67) / `\numHingeTmjQualisysOpenPTwo` (4.61) | `\numHingeTmjDiffOpenMean` (0.54) |
| Qualisys best-fit axis from the condyle midpoint (mm) | `\numHingeAxisQualisysOpenPOne` (47) | `\numHingeAxisQualisysOpenPTwo` (12) | |

Chewing has usable openings for T1 only.

## 5. Error budget and reference uncertainty (systems study, cited)

The decomposition of an observed system-to-reference difference into the reference's own
uncertainty and the JTS-MM part lives in the systems study (error budget per participant,
VD22, an14 §5–§6), not in the dataset pipeline. It is summarized here because the dataset paper
cites it (motion-noise scale above, marking errors). For an outcome with observed difference
SD $\sigma_{\text{obs}}$ and reference uncertainty $\sigma_{\text{ref}}$ (independent errors,
`validation/quality.py:budget`),

$$
\sigma_{\text{obs}}^2 = \sigma_{\text{JTS}}^2 + \sigma_{\text{ref}}^2,\qquad
\hat\sigma_{\text{JTS}} = \sqrt{\sigma_{\text{obs}}^2 - \sigma_{\text{ref}}^2}\ \ (\text{only if } \sigma_{\text{ref}} < \sigma_{\text{obs}}),
$$

with $\sigma_{\text{JTS}}$ the JTS-MM part. `adequate` holds when
$\sigma_{\text{obs}}/\sigma_{\text{ref}} \ge 3$ (`adequacy_ratio`), `ref_var_share` =
$\min(\sigma_{\text{ref}}^2/\sigma_{\text{obs}}^2, 1)$, `separable` =
$\sigma_{\text{ref}} < \sigma_{\text{obs}}$, otherwise `sigma_jts_corrected` is NaN, not 0
(`validation/budget.py:error_budget`, table `ref_budget:budget`). Descriptive, n = 2. In the
condyle row both $\sigma_{\text{obs}}$ and $\sigma_{\text{ref}}$ pool the two condyles (an14
§6.3, condyle row of the error budget, EV13).

> **Paper wording (systems).** "The observed difference was decomposed in quadrature into the
> reference uncertainty and the JTS-MM error,
> $\sigma_{\text{obs}}^2 = \sigma_{\text{JTS}}^2 + \sigma_{\text{ref}}^2$. The JTS-MM part was
> resolved only where the reference uncertainty was smaller than the observed difference."

## See also

[an02 frames and kinematics](an02_frames_and_kinematics.md) §6 (hinge models),
[an07 statistics](an07_statistics.md) §14,
[an14 system validation](an14_system_validation.md),
[an05 timing and onsets](an05_timing_and_onsets.md) (timing nulls),
[analysis plan](../../experiments/dataset_study/analysis_plan.md),
[glossary of codes](README.md#glossary).

<!-- docs-reviewed: 2026-12-17 -->
