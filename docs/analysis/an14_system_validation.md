<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# an14 — System validation against Qualisys and Delsys

This page defines how the validation study compares JTS-MM (the open-source multimodal jaw
tracking system of this project) with Qualisys Oqus motion capture (200 Hz) and Delsys Trigno <!-- num-ok: instrument setting -->
Avanti sEMG (≈ 4.37 kHz) in the two comparison participants T1 and T2, with each rule as the <!-- num-ok: instrument setting -->
code computes it (`software/biomech/biomech/validation/`, stage group `validation`). The
Sensors paper and its supplement report the results from the pinned snapshot v23 (run r25). In short, the
clock link holds to about half a millisecond, landmark marking causes most of the rotation
difference, a slow wander of the head array causes most of the rest, IMU fusion reduces it, and
the sEMG profiles of the two systems correlate across sessions.

## At a glance

Results of the pinned snapshot as the Sensors paper reports them, T1 / T2. The section column
refers to this page, the last column to the section of the Sensors supplement with the details.

| Part | Result | Section | Sensors supplement |
|---|---|---|---|
| **Time base** | camera-frame interval SD `\numFrameIntervalSdPOne` / `\numFrameIntervalSdPTwo` (2.7 / 2.5 µs), Qualisys clock drift `\numClockDriftPOne` / `\numClockDriftPTwo` (13.5 / 12.2) ppm with offset SE `\numClockOffsetSePOne` / `\numClockOffsetSePTwo` (0.54 / 0.59 ms) | §3, §11e | S2 |
| **Bench** | mean step error of JTS-MM on the step ladder `\numLadderJtsmmFrontalFar` to `\numLadderJtsmmFrontalNear` (−0.26 to −0.12 mm), static precision along the camera axis `\numBenchPrecTriFarZ` (0.10 mm) | §8b, §11h | S3 |
| **Marking** | tooth points `\numMarkPointTeethPOne` / `\numMarkPointTeethPTwo` (8.8 / 7.5 mm) RMS, condyle points `\numMarkPointCondylePOne` / `\numMarkPointCondylePTwo` (11.5 / 15.6 mm), maxillary frame `\numMarkFrameMaxPOne` / `\numMarkFrameMaxPTwo` (3.6 / 7.7°) | §10 | S4 |
| **Motion, own frames** | incisor `\numOwnIncisorPOne` / `\numOwnIncisorPTwo` (3.34 / 4.29 mm), rotation `\numOwnRotationPOne` / `\numOwnRotationPTwo` (5.87 / 4.89°) RMS | §6 | S5 |
| **Motion, frames aligned** | incisor `\numAlignedIncisorPOne` / `\numAlignedIncisorPTwo` (1.99 / 3.54 mm), rotation `\numAlignedRotationPOne` / `\numAlignedRotationPTwo` (1.07 / 1.60°) RMS over the pooled movement tasks | §6.4 | S5 |
| **Cycle features** | median equivalence margin of the amplitude `\numMarginAmpAlignedPOne` / `\numMarginAmpAlignedPTwo` (1.1 / 1.8 mm), inside the application bound `\numBoundAppMm` (2.0 mm). The margins of the rotation and condyle excursions exceed their bounds (`\numBoundAppDeg` (1.2°), 2.0 mm) and meet them only in T1 with fusion (`\numMarginRotationFusedPOne` (0.9°), `\numMarginCondyleFusedPOne` (0.9 mm)) | §7 | S5 |
| **Budget** | Qualisys share of the observed incisor variance in the movement tasks `\numBudgetShareIncisorTasksPOne` / `\numBudgetShareIncisorTasksPTwo` (2 / 30 %) | §6.3, §11b | S5 |
| **Rest** | JTS-MM incisor scatter at rest `\numRestIncisorJtsPOne` / `\numRestIncisorJtsPTwo` (1.64 / 1.83 mm) against Qualisys `\numRestIncisorQualisysPOne` / `\numRestIncisorQualisysPTwo` (0.12 / 0.72 mm), mostly a slow wander | §11j | S5 |
| **Fusion** | the Kalman smoother lowers the aligned incisor difference (median over the held-out tasks, so not the pooled value above) from `\numFusionOpticalIncisorPOne` / `\numFusionOpticalIncisorPTwo` (2.02 / 3.55 mm) to `\numFusionKalmanIncisorPOne` / `\numFusionKalmanIncisorPTwo` (0.84 / 2.89 mm) | §9 | S6 |
| **sEMG** | median profile correlation, open-close `\numEmgProfileROpenClosePOne` / `\numEmgProfileROpenClosePTwo` (0.71 / 0.86), chewing `\numEmgProfileRChewingPOne` / `\numEmgProfileRChewingPTwo` (0.88 / 0.85) | §8a | S8 |
| **Fitness for purpose** | best-fit hinge residual JTS-MM `\numHingeFitJtsmmOpenPOne` / `\numHingeFitJtsmmOpenPTwo` (3.02 / 2.68 mm) against Qualisys `\numHingeFitQualisysOpenPOne` / `\numHingeFitQualisysOpenPTwo` (1.82 / 1.19 mm), peak opening velocity of the dataset chain `\numPeakRatioOpenPOne` / `\numPeakRatioOpenPTwo` (0.88 / 0.76) of Qualisys | §11.2, §11b | S7 |

## Study, data and code

- **Study.** A separate study from the dataset study (an01–an13). Files in
  `experiments/jtsmm_validation/`: `study.yaml`, `cohort.yaml`, `reference.yaml`,
  `analysis_plan.md` (frozen 2026-10-22, tag `validation-plan-frozen`), `change_log.md` (its
  deviations and added analyses VD, errata EV and later entries) and `paper_systems.yaml`.
  The [glossary](README.md#glossary-of-codes) explains every code.
- **Participants.** T1 (s10) and T2 (s14) (comparison participants T1 and T2). The code, the
  stored tables and the macro names call them P1 and P2 (`…POne`, `…PTwo`). Ethics: TU
  Darmstadt ethics approval EK 73/2026 (consent and data handling in
  `docs/operations/op02_subject_preparation.md`).
- **Reporting rule for n = 2 (per-participant values, EV8, decided by the authors 2026-10-29
  and 2026-10-30).** Every result per participant plus their mean as a descriptive summary. No
  interval, test or equivalence verdict on the mean, and the frames or cycles of the two
  participants are never pooled into one bootstrap or RMS. Where the mean is quoted, both
  values are stated with it. The one exception is the jaw-IMU lever arm, one physical constant
  estimated from both hand-eye sessions. T1 and T2 are two separate reference measurements,
  without ranking, and the error budget explains their differences. *(Shortened in the public
  version: recording dates are not published.)*
- **Store.** `data/analysis/jtsmm_validation/`. The paper reads the frozen snapshot v23 (run
  r25, release v1.1.2, no value different from v22 of release v1.1.1), pinned in
  `paper_systems.yaml` and in the `cite:` block of the dataset study.
- **Code.** `software/biomech/biomech/validation/` (`selection`, `sync`, `registration`,
  `anatomy`, `tip`, `quality`, `evaluate`, `landmarks`, `kinematics`, `agreement`, `fusion`,
  `emg`, `emg_side`, `trueness`, `sampling`, `lever` (re-exports `biomech/imu/lever.py`),
  `accel`, `hinge`, `budget`, `assoc_faults`, `calrepeat`, `diagnostics`, `synthetic`,
  `stages`, `stages_ref`, `stages_camerafree`), the fusion estimators in
  `software/jtsmm/jtsmm/imu/fusion.py` and `software/jtsmm/jtsmm/imu/position.py`, the readers
  in `biomech/io/reference.py` and the views in `viz/views/validation*.py`.
- **Elsewhere.** Generic statistics (Bland–Altman, CCC, ICC(A,1), bootstrap variants, SPM, CMC)
  are defined in [an07](an07_statistics.md), SE(3) primitives, the maxillary frame and the
  hinge fits in [an02](an02_frames_and_kinematics.md), the IMU preprocessing and the
  camera-free estimators in [an04](an04_imu_processing.md). The Methods of the Sensors paper
  and its supplement give the wording. This page gives the rules and parameters.

Abbreviations: HP / MP / CT = head plate (head array), mouthpiece (jaw array), calibration
tool (pointer), MVC = maximal voluntary contraction, TMJ = temporomandibular joint, CI =
confidence interval, SPM = statistical parametric mapping, CCC = concordance correlation
coefficient, ICC = intraclass correlation coefficient, CMC = coefficient of multiple
correlation, TKEO = Teager–Kaiser energy operator.

## Snapshots (history)

Each entry of the change log names the snapshot its results come from. `v1` (2026-10-22) is the
record before the label-swap and still-window errata. `v16` to `v19` are the pins of the
revision rounds (20 Nov to 9 Dec), `v21` (2026-12-09) brought the fusion with the hand-eye
mounting, `v22` (2026-12-11) belongs to release v1.1.1, and `v23` (2026-12-18, same values) to
release v1.1.2 and is the current pin. `paper_systems.yaml` keeps the earlier pins. *(Shortened
in the public version: recording dates are not published.)*

## 0. Notation and conventions

| Symbol | Meaning |
|---|---|
| $t_S$, $t_Q$, $t_D$ | time on the JTS-MM master clock (exposure centre of a frame), on the Qualisys clock, on the Delsys clock (s) |
| $c$, $\alpha$, $t_{\mathrm{ref}}$ | clock offset (Qualisys minus master at $t_{\mathrm{ref}}$, s), relative clock-rate error (reported in ppm), centring time |
| $T_{S,b}(t)$, $T_{Q,b}(t)$ | pose (4×4, mm) of body $b$ in the world frame of JTS-MM ($W_S$) or of Qualisys ($W_Q$), that is ${}^{W_S}T_{b}$ and ${}^{W_Q}T_{b}$, with $b$ ∈ {HP, MP, CT} the head array, jaw array and pointer of [an02 §0](an02_frames_and_kinematics.md#0-notation-and-rigid-body-primitives-kinematicsse3py-kinematicsderivativespy) |
| $R(T)$, $p(T)$ | rotation and translation part of a pose |
| $X$, $Y_b$ | world registration ${}^{W_Q}T_{W_S}$ and body registration (JTS-MM body frame in the Qualisys body frame), $T_{Q,b} \approx X\,T_{S,b}\,Y_b$ |
| $\mathrm{Log}$, $\mathrm{Exp}$ | rotation vector of a rotation matrix and its inverse (rad) |
| $\angle(R)$ | geodesic angle $\lVert\mathrm{Log}\,R\rVert$ |
| $F_{\max}$, $F_{\mathrm{mand}}$ | anatomical frames in their body frames, ${}^{\mathrm{HP}}T_{\max}$ and ${}^{\mathrm{MP}}T_{\mathrm{mand}}$ (from the digitized teeth) |
| $M(t)$ | jaw-in-head motion ${}^{\max}T_{\mathrm{mand}} = F_{\max}^{-1}\,T_{\mathrm{HP}}^{-1}\,T_{\mathrm{MP}}\,F_{\mathrm{mand}}$ of one system, with $T_b$ its $T_{S,b}$ or $T_{Q,b}$ |
| $A$, $B$ | constant maxillary and mandibular frame alignment, $M_Q \approx A\,M_S\,B$ |
| $p_{\mathrm{inc}}$, $p_{\mathrm{tmj}}$ | lower incisor ($= p(M)$, origin of the mandibular frame) and condyle points in the maxillary frame (mm) |
| $\theta$ | opening angle, the $y$ component (maxillary lateral axis) of $\mathrm{Log}(R(M)\,R(M_{\mathrm{rest}})^\top)$ (deg), the $\theta_y$ of an02 §3 relative to the rest pose |
| $e_i$, $d_j$ | per-frame difference JTS-MM minus Qualisys, per-cycle feature difference JTS-MM minus Qualisys |
| $\sigma_{\mathrm{obs}}$, $\sigma_{\mathrm{ref}}$, $\sigma_{\mathrm{JTS}}$ | observed difference, Qualisys uncertainty (σ_Q in the paper, `sigma_ref` in the code), the JTS-MM part |
| $n$, $n_{\mathrm{eff}}$, $\rho_1$ | number of cycles, effective sample size, lag-1 autocorrelation |

**Conventions.** The RMS of 3-D differences is $\sqrt{\tfrac1N\sum_i\lVert e_i\rVert^2}$. The
bias-removed (dynamic) RMS is $\sqrt{\sum_{a\in\{x,y,z\}} s_a^2}$ with $s_a$ the SD (ddof 1) of
the component $a$. All intervals are 95 %, and a percentile bootstrap uses the 2.5 and 97.5 % <!-- num-ok: definition -->
quantiles of the replicates. Kinematic differences are JTS-MM minus Qualisys, sEMG differences
Delsys minus JTS-MM (sign conventions, VD25). Segments are the held-out movement tasks
(`open_close`, `protrusion_retrusion`, `left_right`, `chewing`, `free_motion`) and `rest`, each
trimmed by 0.5 s at both ends and cut 0.5 s before the first CT appearance <!-- num-ok: definition -->
(`selection.movement_intervals`, analysis plan §2). The landmark holds and the two sync
windows are reported, never pooled.

## 1. Design in one paragraph

T1 and T2 each performed the dataset protocol once (the task battery of an01 §3, with the landmark holds of an02 §2
and the two sync windows) while both systems tracked the head plate,
the mouthpiece and the calibration tool.

- **No hardware sync between the systems.** The clock is an affine model fitted to the CT
  motion of two sync windows (start in `mand_point_1`, end in the last `free_motion`), and the
  CT is never one of the compared bodies.
- **Comparison in anatomical frames.** Each system builds its own maxillary and mandibular
  frames from its own measurement of the same digitized teeth (`*_point_1` incisor, `_2` left,
  `_3` right second molar), and the jaw-in-head motion $M$ of the two systems is compared at
  the lower incisor, the condyle points and in rotation. No transform between the systems' head
  or jaw bodies is fitted on the evaluation data. The world transform cancels in
  $T_{\mathrm{head}}^{-1}T_{\mathrm{jaw}}$, and constant marker offsets (flat disks, spheres)
  are rigid in the body frame and cancel too.
- **Two separate verifications** of the landmark marking (VD4). (I) Point marking (§10) is how
  accurately JTS-MM digitizes the tooth and condyle points and the anatomical frames built from
  them, with Qualisys as the comparison. (II) Motion (§6–7) is the jaw-in-head agreement after
  the constant frame alignment, which removes the marking difference on purpose. The result in
  each system's own frames (the primary outcome) combines both.
- **Reported alongside** are the Qualisys uncertainty propagated from Qualisys-internal data,
  the error budget, the robustness to every clock and tip variant and a tracking-only
  decomposition.
- **sEMG** is compared across sessions (JTS-MM dataset take against the Delsys comparison
  take of the same participant), each system normalized to its own largest activity recorded
  (D11), here the MVC.

## 2. Stages

| Stage | Reads | Stores | Rule |
|---|---|---|---|
| `ref_sync` | comparison take, QTM `.mat` | `sync`, `sync_methods`, `registration`, `heldout`, `sliding_lag`, `windows`, `clock_variants`, `clock_criteria`; arrays (edges, sliding lags, CT visibility, CT \|ω\|, cross-correlation curves, CT sync paths) | §3 |
| `ref_tip` | `ref_sync` | `tip_estimates`, `tip_decision`, `landmarks` (both systems on the common still window; Qualisys with the primary, shared and own-origin tip), `landmark_distances`, `landmark_symmetry`, `ct_geometry`, `hold_residuals` | §4 |
| `ref_quality` | `ref_sync`, `ref_tip`, QTM calibration report | `calibration`, `consistency`, `viewing`, `marker_geometry`, `label_correction`, `sigma_ref`, `availability`; arrays (per-frame consistency, gate, CT label flags, `gate_at_s`) | §5 |
| `ref_landmarks` | `ref_sync`, `ref_tip`, `ref_quality`, `ref_kinematics` | `landmark_errors`, `landmark_precision`, `landmark_distances`, `frame_errors`, `landmark_sigma_ref`, `marking_summary`, `hold_attribution`, `registration` | §10 |
| `ref_kinematics` | the three above | `segments` (gated and ungated, own frames), `segments_aligned`, `frame_offsets`, `segments_aligned_freemotion`, `segments_filtered`, `robustness`, `budget`, `decomposition`, `attribution`, `tracking_only_*`; per-frame arrays of both systems | §6, §11.4 |
| `ref_agreement` | `ref_kinematics` | `cycles`, `features`, `waveforms` (own frames), `cycles_aligned`, `features_aligned`, `waveforms_aligned`, `features_fused`, `features_fused_aligned`; mean, SD and difference curves | §7, §9.5 |
| `ref_emg` | `ref_sync`, dataset takes, Delsys CSVs | `mvc`, `mvc_segments`, `activation`, `relevance`, `quality`, `spectra`, `profiles`, `spm_clusters`, `timing_*`, `timing_compare`, `delta_check`, `timeline`, `cycles`; profile arrays | §8a, §11.3 |
| `ref_trueness` (cohort) | ladder recordings | `slots`, `trueness`, `precision`, `summary`, `files`, `notes`, `scale`, `pnp_trueness`, `pnp_precision` | §8b, §11h |
| `ref_fusion` | `ref_sync`, `ref_tip`, `ref_quality`, IMU streams (quaternions, accelerometer), hand-eye mountings | `segments`, `paired`, `dropout`, `tau`, `calibration`, `diagnostics`, `imu_opening`, `smoothness`, `rest` | §9, §11.1, §11a |
| `ref_sampling` | `ref_sync`, `ref_tip`, `ref_kinematics`, `ref_agreement` | `peaks`, `bias`, `peak_ratio_open`, `spectrum_unfiltered` (primary), `spectrum` (before the spectrum erratum) | §11.2 |
| `ref_imu_lever` (cohort), `ref_imu_accel` | hand-eye sessions, `ref_sync` | `lever`, `repeatability`; `accel`, `calibration` | §11a |
| `ref_camerafree` | `ref_sync`, `ref_tip`, `ref_quality` | `cf_val_summary`, `cf_val_segments`, `cf_val_noninferiority`, `cf_val_drift` | §11b |
| `ref_hinge` | `ref_kinematics`, `ref_agreement` | `hinge`, `hinge_diff` | §11b |
| `ref_budget` (cohort) | `ref_kinematics`, `ref_landmarks`, `ref_quality` | `budget`, `marking_holds`, `marking_causes`, `marking_gap` | §11b |
| `ref_emg_side` | `ref_emg` | `side_check` | §11b |
| `ref_assoc`, `ref_assoc_cohort` (cohort) | comparison take, dataset take | `cameras`, `counters`, `lag`, `lag_windows`, `recording`, `fault_runs`; `levels`, `limits`, `baseline`, `summary` | §11e |
| `ref_cal_repeat` (cohort) | the ten pivot and ten hand-eye runs | `pivot_runs`, `pivot_poses`, `imu_runs`, `summary`, `notes` | §11f |
| `ref_diagnostics` | `ref_kinematics`, `ref_fusion` | `frame_timing`, `frame_gaps`, `mounting_*`, `dyncal_*` | §11k |

<a id="3-clock-and-camera-frame-timing-v1-v6-vd19"></a>

## 3. Clock and camera frame timing

### 3.1 Camera frame times

The JTS-MM camera trigger marks the start of the global-shutter exposure, and the pose belongs
to the middle of the exposure,

$$
t_S = t_{\mathrm{trig,cam0}} + \tfrac12\,t_{\exp}.
$$

Next to the fitted drift $\alpha$, the stage reports the residual drift of the JTS-MM camera
frame assignment from the session's own sync report (`sync:cam_assign_drift_ppm`).

- **Parameters:** `stages.ref_sync.exposure_s` = 0.012 (so +6 ms); `frame_s` = 0.025. <!-- num-ok: method parameter -->
- **Code:** `validation/sync.py:frame_times`; `validation/stages.py:_assign_drift`.

### 3.2 Time model and sync windows

The two systems run on independent clocks. An affine model (offset plus rate error) maps
master time onto Qualisys time. It is centred on $t_{\mathrm{ref}}$ so that $c$ and $\alpha$
are nearly uncorrelated,

$$
t_Q = t_S + c + \alpha\,(t_S - t_{\mathrm{ref}}),
\qquad
t_S = \frac{t_Q - c + \alpha\,t_{\mathrm{ref}}}{1+\alpha},
$$

with $t_{\mathrm{ref}}$ the mean time of the CT-visible JTS-MM frames inside the two sync
windows. Stored: `offset_s` $= c$, `alpha_ppm` $= 10^6\alpha$, `tau_s` $= t_{\mathrm{ref}} + c$
(the form $t_Q = (1+\alpha)(t_S - t_{\mathrm{ref}}) + \tau$), `t_ref_s`.

**Sync windows.** The first CT visibility episode inside the first `mand_point_1` phase
(`sync_start`) and inside the last `free_motion` phase (`sync_end`), padded by 0.5 s and <!-- num-ok: method parameter -->
clipped to the phase. Visibility runs separated by less than 2.5 s of invisibility form one <!-- num-ok: method parameter -->
episode (on and off bursts plus about 25 s of continuous motion). <!-- num-ok: method parameter -->

- **Parameters:** `reference.yaml: sync.start_phase` = `mand_point_1`, `sync.end_phase` =
  `free_motion`; `stages.ref_sync.sync_pad_s` = 0.5; episode gap 2.5 s (code default). <!-- num-ok: method parameter -->
- **Code:** `validation/sync.py:TimeModel`; `validation/selection.py:sync_windows`.

### 3.3 Coarse estimates: visibility edges and angular-speed correlation

**Edge vote.** Rise (reappearance) and fall (disappearance) times of the CT are the midpoints
between the last invisible and the first visible frame and vice versa. Edges whose bracketing
frames are more than 1.5 frame periods apart are skipped. The coarse lag is the median of the
largest cluster (±`edge_tol_s`) of same-type differences $t_{Q,j} - t_{S,i}$, searched within
`lag_hint_s` ± `hint_range_s` (`sync_methods`, method `edge_vote`).

**Edge least squares.** Over mutually nearest matched edges $k$,

$$
t_{Q,k} - t_{S,k} = c + \alpha\,(t_{S,k} - t_{\mathrm{ref}}) + s_k\,\delta,
\qquad s_k = +1 \text{ (rise)},\ -1 \text{ (fall)},
$$

where $\delta$ absorbs the threshold bias of the two visibility detectors (rises late, falls
early). Ordinary least squares with 3.5 robust-SD trimming ($1.4826\cdot$MAD), 5 re-matching
rounds, $\mathrm{Cov} = s^2(A^\top A)^{-1}$, and $\alpha$ only when the edges span more than 30 s <!-- num-ok: method parameter -->
(method `edges`).

**Angular-speed cross-correlation.** Per sync window, the squared CT angular speed of each
system over a fixed difference quotient,

$$
w(t) = \left(\frac{\angle\!\left(R(t+\Delta)\,R(t)^\top\right)}{\Delta}\right)^{2},
$$

on a 1-ms grid with a centred 0.1-s moving mean, and the Pearson correlation $\rho(L)$ of
$w_S(t)$ with $w_Q(t+L)$ over $L$ in the edge lag ± `xcorr_half_range_s`. The lag is the
parabolic peak (method `xcorr_ct_<window>`, and a line through the window lags gives
`xcorr_ct`). $|\omega|^2$ is used because white pose noise adds a constant to
$\mathrm{E}|\omega|^2$ that the correlation removes. The approximate SE
$\mathrm{var}(\hat L) \approx (1-\rho_{\max})/(-\rho''\,N_{\mathrm{eff}})$ only screens windows.

- **Parameters:** `stages.ref_sync`: `hint_range_s` = 5.0, `edge_tol_s` = 0.05 (edge least
  squares match tolerance $\max(2\cdot0.05, 0.08)$ = 0.1 s), `xcorr_half_range_s` = 0.3, <!-- num-ok: method parameter -->
  `speed_baseline_s` $=\Delta$ = 0.1 (both systems); grid gaps 3.5 frame periods.
- **Code:** `validation/sync.py:visibility_edges`, `coarse_offset_from_edges`, `fit_edges`,
  `speed_series`, `xcorr_lag`, `synchronise`.

### 3.4 Joint fine fit with the registration (primary clock)

The clock and the world registration are fitted together on the CT alone (clock from the
pointer alone), because the head and jaw bodies are unsafe in the sync windows, where the CT
moves next to them. The Qualisys pose stream is interpolated with a $C^2$ spline per run of
valid frames (cubic for positions, `RotationSpline` for rotations, no gap bridged, queries
within 2.5 ms of a run end dropped). The residual of JTS-MM frame $i$ in a sync window is <!-- num-ok: method parameter -->

$$
r_i =
\begin{bmatrix}
\big(p(X\,T_{S,\mathrm{CT}}(t_i)\,Y_{\mathrm{CT}}) - p(\hat T_{Q,\mathrm{CT}}(t_i'))\big)/\sigma_p \\[2pt]
\mathrm{Log}\big(R(\hat T_{Q,\mathrm{CT}}(t_i'))^\top R(X\,T_{S,\mathrm{CT}}(t_i)\,Y_{\mathrm{CT}})\big)/\sigma_R
\end{bmatrix},
\qquad
t_i' = t_i + c + \alpha\,(t_i - t_{\mathrm{ref}}),
$$

and $(c, \alpha, X, Y_{\mathrm{CT}})$ minimise $\sum_i \lVert W_i^{1/2} r_i\rVert^2$ (left
perturbations $X \leftarrow \mathrm{Exp}(\xi_R)X$, $p \leftarrow p + \xi_p$). Robust IRLS in
up to 5 rounds. Round 1 is plain least squares behind a loose gate ($3\cdot10\,\sigma$). Later
rounds apply Huber weights $w = \min(1, k/\lVert r\rVert)$ separately to the position and the
rotation part, and frames beyond $10\,\sigma$ get weight 0 (gross outliers such as a flipped
pose branch). From round 2 the scales are re-estimated per body,
$\sigma \leftarrow \sigma\cdot\mathrm{median}\lVert r\rVert/1.538$ (the median norm of a 3-D
standard normal, floor $0.2\,\sigma_0$). The time columns of the Jacobian are
$\partial r/\partial t'$ (central difference, step 0.2 ms) times $\partial t'/\partial(c,\alpha)$. <!-- num-ok: method parameter -->
Parameter covariance $\Sigma = s^2 (J^\top J)^{-1}$, $s^2 = \sum r^2/(N - P)$ (`se_offset_ms`,
`se_alpha_ppm`, and per transform `se_rot_deg`, `se_trans_mm` in `registration`). The SEs used
before the HAC estimator of §3.5 multiply these by $\sqrt{(1+\bar\rho_1)/(1-\bar\rho_1)}$,
$\bar\rho_1$ the lag-1 autocorrelation of the whitened residuals in time order, clipped to
[0, 0.95] (`se_inflation_ar1`, `*_ar1`, `*_ac`).

Start values come from the edge or correlation model. $X$ and $Y_{\mathrm{CT}}$ start in closed
form from $A_i = X B_i Y$: the rotation of $X$ from RANSAC and Kabsch on paired relative
rotations, which satisfy $\mathrm{Log}(R_{A_i}R_{A_j}^\top) = R_X\,\mathrm{Log}(R_{B_i}R_{B_j}^\top)$,
$R_Y$ the robust chordal mean of $(R_X R_{B_i})^\top R_{A_i}$, and the translations by linear
least squares with 3-SD trimming. After the fit, the head and jaw registrations are
$Y_b = \operatorname{robust\,mean}_i\big[(X\,T_{S,b}(t_i))^{-1}\,\hat T_{Q,b}(t_i')\big]$ over the
sync-window frames (rotation from the chordal mean of the largest cluster within 3°, <!-- num-ok: method parameter -->
translation from the median).

- **Parameters:** `stages.ref_sync`: `sigma_pos_mm` = 0.3, `sigma_rot_deg` = 0.15,
  `huber_k` = 2.5, `fit_bodies` = `ct`; gate 10 σ, 5 IRLS rounds (code defaults).
- **Code:** `validation/sync.py:PoseSpline`, `fit_fine`, `synchronise`;
  `validation/registration.py:init_xy`, `y_given_x`, `pose_residuals`, `huber_weights`.

### 3.5 Clock uncertainty

**Per-window offsets** (clock drift uncertainty, VD19). For each sync window $w$, with $X$, $Y$
and the clock fixed, the residual time shift that best explains the whitened 6-DoF CT residuals
is one Gauss–Newton step,

$$
\hat\delta_w = -\frac{\sum_i j_i^\top r_i}{\sum_i j_i^\top j_i},
\qquad j_i = \frac{\partial r_i}{\partial t'},
$$

with frames beyond $10\,\sigma$ left out. Its SE is a Newey–West (HAC) SE of the scores
$u_i = j_i^\top(r_i + \hat\delta_w j_i)$ in time order,

$$
\mathrm{SE}_{\mathrm{HAC}}(\hat\delta_w) = \frac{\sqrt{\hat V}}{\sum_i j_i^\top j_i},
\qquad
\hat V = \sum_i u_i^2 + 2\sum_{l=1}^{L}\Big(1 - \frac{l}{L+1}\Big)\sum_i u_i\,u_{i-l},
$$

with the Bartlett bandwidth
$L = \max\big(\lceil 1.1447\,(\hat a\,n)^{1/3}\rceil,\ \lfloor 4\,(n/100)^{2/9}\rfloor\big)$,
$\hat a = 4\hat\rho^2/\big((1-\hat\rho)^2(1+\hat\rho)^2\big)$, $\hat\rho$ the lag-1 autocorrelation of
$u$ clipped to [0, 0.97], $L \le n-1$ (Andrews AR(1) plug-in, at least the Newey–West fixed
rule).

**Offset and drift SEs.** Weighted least squares of $\hat\delta_w$ on $t_w - t_{\mathrm{ref}}$
($t_w$ the mean frame time of the window) with weights $1/\mathrm{SE}_w^2$ and no $\chi^2$
rescaling, $\mathrm{Cov} = (A^\top W A)^{-1}$. With two windows this is exactly

$$
\mathrm{SE}_\alpha = \frac{\sqrt{\mathrm{SE}_1^2 + \mathrm{SE}_2^2}}{t_2 - t_1},
$$

and with three or more windows the delete-one-window jackknife SE is added
(`se_alpha_ppm_jk`). Stored as `se_offset_ms_hac`, `se_alpha_ppm_hac` for the chosen clock
(`sync`) and each variant (`clock_variants`).

**Position-only window lags** (used by the criteria of §3.7):
$\ell_w = \sum_i e_i\cdot v_i / \sum_i v_i\cdot v_i$, $e_i$ the CT tip position difference and
$v_i$ the Qualisys spline velocity, with `se_ms_hac` from the scores
$u_i = (e_i - \ell_w v_i)\cdot v_i$ as above and `se_ms_ar1` the white-noise SE
$\sqrt{s^2/\sum v\cdot v}$ times the AR(1) factor of the residual norms.

- **Code:** `validation/sync.py:window_offsets`, `drift_from_windows`, `window_lags`,
  `newey_west_var`, `hac_bandwidth`.

### 3.6 Sliding-window lag lines (checks of the affine model)

Across the whole take, in 15-s windows every 5 s, the lag is re-estimated around the model in <!-- num-ok: method parameter -->
two ways. (i) The $|\omega|^2$ correlation of the MP and HP, free of frames. A window counts
when $\rho \ge 0.5$, the peak ratio is at least 1.2, the peak is not at the edge of the ±0.1-s
search and the approximate SE is at most 3 ms. (ii) The registered poses, Gauss–Newton on a <!-- num-ok: method parameter -->
shift $\delta$ with $\delta \mathrel{+}= \sum e\cdot v/\sum v\cdot v$. A window counts when its
SE is at most 3 ms and the RMS speed at least 5 mm/s. The residual lags are fitted by a <!-- num-ok: method parameter -->
weighted line in $t - t_{\mathrm{ref}}$ (weights $1/\mathrm{SE}^2$, outliers beyond 4 robust
SD dropped, covariance scaled by $\max(\chi^2/\mathrm{dof}, 1)$). Its slope (ppm) must equal
$\alpha$ and its intercept be near 0. A quadratic term (curvature, unstable clocks) and jumps
of more than 10 ms between neighbouring windows (dropped frames) are reported <!-- num-ok: method parameter -->
(`sync:sliding_omega_*`, `sliding_pose_*`, `sliding_lag`).

- **Parameters:** `stages.ref_sync.sliding_win_s` = 15.0, `sliding_step_s` = 5.0.
- **Code:** `validation/sync.py:sliding_lags`, `sliding_pose_lags`, `lag_line`.

### 3.7 Clock variants, pre-registered criteria and the choice

**Variants** (`clock_variants`, each re-scored with the same primary outcome):
- `ct` (primary): the CT-only fit of §3.4;
- `joint`: CT, MP and HP fitted jointly;
- `two_stage`: CT-only, then the MP and HP frames of the sync windows whose position and
  rotation differences under the CT-only solution lie within 3 robust SD of their median,
  refitted jointly;
- `hybrid`: the CT-only clock with the `two_stage` registration;
- `tukey`: CT-only with the Tukey biweight ($c$ = 4.685) instead of Huber;
- `sliding_omega`, `sliding_pose` (sensitivity, `stages.ref_sync.sliding_variant: both`):
  offset $c + $ intercept and drift = slope of the respective lag line, with the CT-only
  registration. They never choose the clock.

**Criteria** (`clock_criteria`, none uses an agreement outcome):
1. `windows_within_tol`: $|\ell_w| \le 1$ ms in every window;
2. `windows_agree`: $|\ell_1 - \ell_2| \le 2\sqrt{\mathrm{SE}_1^2 + \mathrm{SE}_2^2}$ with the
   AR(1)-inflated window SEs;
3. `sliding_consistent`: $|b_\omega - \alpha| \le 2\sqrt{\mathrm{SE}_{b_\omega}^2 + \mathrm{SE}_\alpha^2}$
   with the fit-covariance SE of $\alpha$;
4. synthetic recovery: `tests/test_v_sync.py`.

`pass` = 1 ∧ 2 ∧ 3. The same checks with the HAC window SEs and the HAC drift SE of §3.5
(`windows_agree_hac`, `sliding_consistent_hac`, `pass_hac`) are reported, but the choice keeps
the pre-registered SEs.

**Rule** (`choose_clock`, clock selection). `ct` if it passes, otherwise `two_stage` if it
passes, otherwise `ct`. In the pinned run T2 fails the sliding check in every variant, so `ct`
stays primary. The sliding-window sensitivity of T2 was fixed before the run: an erratum only
if a headline value of T2 moves by more than 0.3 mm or 0.3°. Re-scored with a sliding-window <!-- num-ok: pre-specified criterion -->
time model, the headline values of T2 change by at most `\numClockRescoreMaxMmPTwo` /
`\numClockRescoreMaxDegPTwo` (0.002 mm / 0.007°), so the time model stays.

- **Code:** `validation/sync.py:clock_variants`, `sliding_variant`, `clock_criteria`,
  `choose_clock`; `validation/stages.py:run_ref_sync`.

### 3.8 Held-out validation of the clock and registration

On the held-out movement intervals, per interval and body, the stage stores the position RMS
and 95th percentile of $p(X T_S Y_b) - p(\hat T_Q)$, the bias per axis, the rotation RMS and
the residual lag $\sum e\cdot v/\sum v\cdot v$ (near 0 when the time model holds). It adds the
jaw-in-head pose free of the world frame (`body` = `MP|HP`),
$Y_{\mathrm{HP}}^{-1}T_{S,\mathrm{HP}}^{-1}T_{S,\mathrm{MP}}Y_{\mathrm{MP}}$ against
$T_{Q,\mathrm{HP}}^{-1}T_{Q,\mathrm{MP}}$ ($X$ cancels). Pooled over the movement tasks as
$\sqrt{\sum_k n_k\,\mathrm{RMS}_k^2/\sum_k n_k}$ (`sync:heldout_*_rms_*`).

**What the jaw-in-head residual measures, and why it is large for T2.** Each body agrees
closely with Qualisys on the held-out intervals. The position RMS at the body origin, mouthpiece
/ head plate, is `\numHeldoutMpPosPOne` / `\numHeldoutHpPosPOne` (2.44 / 2.39 mm) for T1 and
`\numHeldoutMpPosPTwo` / `\numHeldoutHpPosPTwo` (0.58 / 0.73 mm) for T2. The jaw-in-head
position is `\numHeldoutRelPosPOne` / `\numHeldoutRelPosPTwo` (4.08 / 16.67 mm) and its rotation
`\numHeldoutRelRotPOne` / `\numHeldoutRelRotPTwo` (2.33 / 2.17 °) for T1 / T2. The jaw-in-head
position is the mouthpiece origin expressed in the head-plate frame, so it carries the
orientation difference of the head plate between the systems times the distance between the
two body origins. For T2 the residual is almost entirely a constant x/y offset per interval
(RMS ≈ |bias|), and per interval it equals the head-plate rotation residual times a constant
(`ref_sync:heldout`, six intervals: 3.8 to 4.1 mm per degree, a lever of about 0.2 m, and the <!-- num-ok: derived diagnostic ratio, not a paper result -->
recorder's integrity summary of the take puts the two plate origins 0.18 to 0.22 m apart). <!-- num-ok: integrity.json HP_MP dist_mm, diagnostic -->
The head-plate rotation residual pooled over the movement tasks is 1.4° for T1 and 4.1° for T2, <!-- num-ok: pooled in val_table_methods' note -->
while its position stays below 1 mm. <!-- num-ok: pooled in val_table_methods' note -->

The rotation lies mostly about the long axis $u_1$ of the nearly collinear Qualisys head
cluster (Qualisys head cluster, VD31, corrected 2026-11-13, see §11i). A rigid rotation of a
nearly collinear cluster about its long axis changes the inter-marker distances only in second
order, so the consistency check of §5.1 cannot see it. About $u_1$ lie
`\numRefHeadHeldoutLongAxisPOne` / `\numRefHeadHeldoutLongAxisPTwo` of
`\numRefHeadHeldoutTotalPOne` / `\numRefHeadHeldoutTotalPTwo` (share of the mean square
`\numRefHeadHeldoutLongSharePOne` / `\numRefHeadHeldoutLongSharePTwo`), mostly constant within
each interval (`\numRefHeadHeldoutConstSharePOne` / `\numRefHeadHeldoutConstSharePTwo` of the
mean square, same sign in every interval, size changing between the T2 intervals). It is 10–20 <!-- num-ok: ratio of the values quoted beside it -->
times what random Qualisys marker noise gives about $u_1$ (`\numRefHeadMcLongAxisPOne` /
`\numRefHeadMcLongAxisPTwo`), so it is a slowly varying bias, not marker noise.

**Which system carries it is not identified.** The weak axis of the JTS-MM head array (its two
tags lie on one baseline, so rotation about the baseline rests on the 30-mm tag side alone) lies <!-- num-ok: tag side, hardware definition -->
within `\numRefHeadAxisAnglePOne` / `\numRefHeadAxisAnglePTwo`° of $u_1$ and carries the same
share (`\numRefHeadHeldoutJtsAxisSharePOne` / `\numRefHeadHeldoutJtsAxisSharePTwo`). Both systems
are weakest about nearly the same axis (the Qualisys flat markers sit on the JTS-MM plate), and
T1, whose Qualisys cluster is well conditioned ($s_2$ = `\numRefHeadSvTwoPOne` mm against
`\numRefHeadSvTwoPTwo` mm for T2), shows the same pattern at a third of the size. The pose noise
of the JTS-MM arrays (§11i) bounds the JTS-MM random part. The maxillary frame difference of the
marking is not about this axis (share about $u_1$ `\numMarkFrameMaxLongSharePOne` /
`\numMarkFrameMaxLongSharePTwo`). The time model is not involved: the residual lag of the
mouthpiece is about −1 ms in every interval, and the clock's quality is the offset SE (§3.5). <!-- num-ok: heldout lag_resid_ms, diagnostic -->

The jaw-in-head residual is therefore a frame diagnostic of the body registrations, not a
measure of the clock or of the motion agreement, since the motion outcome (§6) uses the marked
anatomical frames, not $Y$. `val_table_methods` reports the per-body residuals (`ref_sync:sync`)
next to it and says so in its note. `scripts/audit_recompute/vd31_head_cluster.py` recomputes
the per-frame head-plate residual and reproduces every stored interval.

- **Code:** `validation/sync.py:evaluate_intervals`, `_err_row`;
  `validation/registration.py:relative_pose_pair`.

## 4. CT tip

The JTS-MM CT pose is the pivot-calibrated tip (`/meta ct_tip_body_mm`). The Qualisys CT origin
was also moved to a pivot-calibrated tip in QTM, `\numCtOriginCentroidPOne` /
`\numCtOriginCentroidPTwo` (200.7 / 200.8 mm, T1 / T2) from the marker centroid.

**Estimates** of the tip $d$ in the Qualisys CT frame (`tip_estimates`):
- `shared`: the JTS-MM tip is the origin of $T_{S,\mathrm{CT}}$, so with
  $T_{Q,\mathrm{CT}} = X T_{S,\mathrm{CT}} Y_{\mathrm{CT}}$ it lies at
  $d = -R(Y_{\mathrm{CT}})^\top p(Y_{\mathrm{CT}})$, covariance
  $R_Y^\top(\mathrm{SE}_t^2 I)R_Y$ with the inflated translation SE of $Y_{\mathrm{CT}}$;
- `hold_pivot_qualisys`, `hold_pivot_jtsmm`: within each landmark hold $h$ the tip rests on a
  tooth fixed in the body, so the CT pose relative to that body,
  $G_{h,i} = T_{\mathrm{body}}^{-1}T_{\mathrm{CT}}$, satisfies $R(G_{h,i})\,d + p(G_{h,i}) = q_h$,
  solved by linear least squares in $(d, q_1, \dots, q_H)$ over all still frames;
- `tooth_holds` (replaces `cross_system`): per hold the chordal-mean Qualisys CT rotation
  $\bar R_{Q,h}$ and the median of $X p_S - p(T_{Q,\mathrm{CT}})$ over the common still frames,
  then $\bar R_{Q,h}\,d - c = \mathrm{med}_h(X p_S - p_Q)$ by least squares in $(d, c)$ with a
  free world offset $c$ (at least 3 holds), per-hold residuals in `hold_residuals`;
- `distances` (free of frames): the Qualisys landmark is $q_n(d) = \bar R_n d + \bar t_n$ (mean
  CT pose in the body over the still frames), and $d$ minimises
  $\sum_{(a,b)}\big(\lVert q_a(d) - q_b(d)\rVert - \lVert p^S_a - p^S_b\rVert\big)^2$ over the
  same-body landmark pairs (Levenberg–Marquardt);
- `pivot_qualisys`: the Qualisys pivot calibration (`reference.yaml: ct_pivot`), covariance
  $\mathrm{rms}^2/n_{\mathrm{poses}}\,I$.

The estimates from the data carry a bootstrap covariance over the holds (the holds are the
sampling units, 400 replicates, at least 3 distinct holds each).

**Decision** (`tip_decision`, the pointer tip rule):
1. if the Qualisys pivot recording used the same QTM body definition as the take (marker
   centroid within 1 mm), the own tip is primary with $d$ = the pivot offset (route a); <!-- num-ok: pre-specified criterion -->
2. else the own tip ($d = 0$) is primary if verified, that is, at least one estimate from the
   data is informative (bootstrap SE below 2 mm on every axis) and every informative one <!-- num-ok: pre-specified criterion -->
   contains $d = 0$ in its 95 % region ($d^\top\Sigma^{-1}d$ against $\chi^2_3$); <!-- num-ok: pre-specified criterion -->
3. else the shared tip. The other tips are sensitivity variants (`robustness`, factor `tip`).

**Applied (route a).** The pivot recordings of both systems verify the own tip
(`reference.yaml: ct_pivot`, the same QTM body definition, marker centroids
`\numTipPivotCentroidPOne` / `\numTipPivotCentroidPTwo` (0.01 / 0.05 mm) apart, Qualisys pivot
offset d = `\numTipPivotDx`, `\numTipPivotDy`, `\numTipPivotDz` (−0.51, 0.97, 0.37 mm)), so it
is primary. After the label correction (§5.2) the CT definition re-estimated from correctly
labelled take frames matches the pivot recording's marker by marker (largest difference
`\numTipPivotTemplatePOne` / `\numTipPivotTemplatePTwo` (0.13 / 0.12 mm)), and the pivot
recording has no swaps. The tooth-hold estimate, `\numTipToothDxPOne`, `\numTipToothDyPOne`,
`\numTipToothDzPOne` (−1.2, −1.2, 0.2 mm) for T1 and `\numTipToothDxPTwo`, `\numTipToothDyPTwo`,
`\numTipToothDzPTwo` (−1.3, −1.5, 2.9 mm) for T2, lies within a few millimetres of the pivot
tip. Its per-hold residuals (T1 `\numTipHoldResidMinPOne` to `\numTipHoldResidMaxPOne` (1.4 to 8.1 mm), T2 `\numTipHoldResidMinPTwo` to `\numTipHoldResidMaxPTwo` (1.7 to 9.2 mm)) are
hold-specific errors, not a tip offset.

- **Code:** `validation/tip.py:shared_tip`, `hold_pivot`, `tooth_holds`, `distance_tip`,
  `hold_bootstrap`, `verify_own`, `decide`; `validation/evaluate.py:run_ref_tip`,
  `pivot_record`.

## 5. Reference quality

### 5.1 Rigid-body consistency and the gate

A rigid marker cluster has constant inter-marker distances. Deviations, large marker residuals
and missing or gap-filled markers flag frames where the Qualisys pose itself is unreliable. Per
Qualisys frame and body, with $D_{jk}(t)$ the distance of markers $j, k$,

$$
\Delta_{jk}(t) = D_{jk}(t) - \mathrm{median}_t\,D_{jk},
\qquad
\Delta_{\max}(t) = \max_{j<k}|\Delta_{jk}(t)|.
$$

**Gate** (the reference-quality gate). A frame is gated when, for HP or MP, any marker is
missing (type code 0) or gap-filled (code 2), $\Delta_{\max}$ exceeds 0.5 mm, or a marker <!-- num-ok: method parameter -->
residual exceeds 1.0 mm. The gate is carried to the JTS-MM frames by the nearest Qualisys frame <!-- num-ok: method parameter -->
(`gate_at_s`). Results are reported with and without the gate (`segments.gated`).

**Steps.** Frames where an inter-marker distance jumps between consecutive frames by more than
$\max(5\cdot1.4826\,\mathrm{MAD}, 0.3\ \mathrm{mm})$ (cameras starting or stopping to see a
marker, `consistency.n_steps`).

- **Parameters:** `quality.GATE_DIST_MM` = 0.5, `GATE_RESID_MM` = 1.0 (code constants).
- **Code:** `validation/quality.py:consistency`, `steps`; `validation/evaluate.py:run_ref_quality`.

### 5.2 Label correction

- **The swap (label swaps, EV1).** The CT marker triangle is nearly isosceles
  (`ref_tip:ct_geometry`, sides 1–2 / 1–3 / 2–3: `\numCtSideOneTwoPOne` /
  `\numCtSideOneThreePOne` / `\numCtSideTwoThreePOne` (60.1 / 74.4 / 75.9 mm) in T1's take,
  `\numCtSideOneTwoPTwo` / `\numCtSideOneThreePTwo` / `\numCtSideTwoThreePTwo` (60.1 / 74.5 / 76.2 mm) in T2's). QTM swaps the labels of markers 1 and 2 in about a quarter to a third of the
  CT frames and still fits its body to them, turned by half a turn, which moves the tip by
  several millimetres.
- **The correction** (`io.reference.fix_label_swaps`, applied when the take is read). A body is
  label-ambiguous when a marker permutation changes no template distance by more than 3 mm. HP <!-- num-ok: method parameter -->
  and MP are not, so only the CT is corrected. Per tracked run, the labelling is decided by the
  informative frames of the inter-marker distances against the measured geometry. Distorted
  runs take the labelling that continues a decided neighbour across a gap of at most 1 s <!-- num-ok: method parameter -->
  (rotation jump below 45° against above 135°). Runs that stay undecided keep the QTM labels and <!-- num-ok: method parameter -->
  are flagged. Swapped frames are refit to the definition (Kabsch).
- **Counts** (`label_correction`), swapped / all / undecided CT frames: T1
  `\numCtSwappedPOne` / `\numCtFramesPOne` / `\numCtUndecidedPOne` (7083 / 26787 / 661), T2
  `\numCtSwappedPTwo` / `\numCtFramesPTwo` / `\numCtUndecidedPTwo` (8128 / 26978 / 113).

### 5.3 Viewing direction and marker geometry

**Viewing direction.** Each camera's unit line of sight from the body origin, expressed in the
body frame, as azimuth $\arctan2(v_y, v_x)$ and elevation $\arcsin v_z$, with $\Delta_{\max}$ and
the residual binned in 30° × 30° cells over the movement frames (`viewing`, the signature of <!-- num-ok: method parameter -->
the angle-dependent centroid bias of flat markers).

**Marker geometry** (`marker_geometry`). The singular values $s_1 \ge s_2 \ge s_3$ of the
centred body-frame marker template, the triangle sides and the smallest triangle height
$2\cdot\mathrm{area}/\text{longest side}$. A nearly collinear cluster (small $s_2$, T2's head
body with smallest triangle height `\numRefHeadHeightPTwo` (6.4 mm)) determines rotation about
its long axis poorly ($\sigma_{\mathrm{rot}} \propto \sigma_m/s_2$).

- **Code:** `validation/quality.py:viewing_directions`, `viewing_bins`, `template`,
  `marker_geometry`.

### 5.4 Marker noise and the reference uncertainty $\sigma_{\mathrm{ref}}$

**Marker noise.** For independent isotropic marker noise $\sigma_m$ per axis, the variance of
an inter-marker distance along the pair is $2\sigma_m^2$, so per body and segment, over the
frames that pass the gate,

$$
\hat\sigma_m = \frac{\mathrm{SD}\{\Delta_{jk}(t)\}_{j<k,\,t}}{\sqrt2}
\quad(\texttt{sigma\_marker\_mm}).
$$

**Monte Carlo.** Per segment (up to 100 Qualisys frames, evenly subsampled) and draw
$k = 1..200$, Gaussian noise $\mathcal N(0, \hat\sigma_m^2)$ is added to each marker of the HP and
MP templates and both bodies are refit by Kabsch, giving small pose errors $\Delta H_k$,
$\Delta J_k$ and

$$
M_k = F_{\max}^{-1}\,\Delta H_k^{-1}\,(T_{Q,\mathrm{HP}}^{-1}T_{Q,\mathrm{MP}})\,\Delta J_k\,F_{\mathrm{mand}}.
$$

$\sigma_{\mathrm{ref}}$ is the RMS over draws and frames of the 3-D incisor displacement
$\lVert p(M_k) - p(M_0)\rVert$, of the condyle displacement (both condyles pooled) and of the
rotation angle $\angle(R(M_k)R(M_0)^\top)$ (`sigma_ref`: `sigma_ref_incisor_mm`,
`sigma_ref_tmj_mm`, `sigma_ref_rot_deg`), in the Qualisys anatomical frames with the primary
tip. This white-noise model overstates the Qualisys part in T2, where the observed orientation
scatter of the arrays is far below the prediction (observed Qualisys scatter, §11k, Sensors
paper, Results).

- **Parameters:** 200 draws, at most 100 frames per segment, seed from the `seeds:` block of `software/biomech/biomech/etc/biomech.yaml`.
- **Code:** `validation/quality.py:sigma_marker`, `sigma_ref`, `_kabsch`.

### 5.5 Availability

Per segment and system the fraction of frames in which HP and MP are both valid, the number of
dropout runs and their median and maximum duration (`availability`).

- **Code:** `validation/quality.py:availability`.

## 6. Primary outcome, error budget and frame alignment

### 6.1 Per-frame outcome

At the JTS-MM frame times, both systems' jaw-in-head motion in their own anatomical frames,
Qualisys through the chosen clock (spline, no gap bridging):

$$
M_S = F_{\max,S}^{-1}\,T_{S,\mathrm{HP}}^{-1}T_{S,\mathrm{MP}}\,F_{\mathrm{mand},S},
\qquad
M_Q = F_{\max,Q}^{-1}\,\hat T_{Q,\mathrm{HP}}^{-1}\hat T_{Q,\mathrm{MP}}\,F_{\mathrm{mand},Q},
$$

where each $F$ is the maxillary-type frame built from that system's incisor and second-molar
points (origin at the incisor, $y$ from the right to the left molar, $x$ anterior orthogonal to
$y$, $z = x \times y$, an02 §3). Per frame:
- incisor difference $e_i = p(M_S) - p(M_Q)$ (maxillary axes);
- condyle differences $e^{\mathrm{tmj}}_i = M_S\,c_S - M_Q\,c_Q$, $c$ the condyle point in the
  system's mandibular frame;
- rotation difference $\angle\big(R(M_S)R(M_Q)^\top\big)$;
- rotation vectors since each system's own mean rest pose,
  $\phi_X(t) = \mathrm{Log}\big(R(M_X(t))R(\bar M_{X,\mathrm{rest}})^\top\big)$ (chordal mean).

- **Code:** `validation/anatomy.py:anatomical_frames`, `jaw_in_head`, `points_of`,
  `rotation_error_deg`; `validation/evaluate.py:outcome`, `rot_rel_rest`.

### 6.2 Per-segment agreement

Per segment, with and without the gate (`segments`, column `gated`), over the frames where both
incisors and the rotation difference are finite:
- per-axis bias $\bar e_a$ and SD $s_a$ (ddof 1);
- 3-D RMS $\sqrt{\overline{\lVert e\rVert^2}}$ (`incisor_rms_mm`);
- bias-removed RMS $\sqrt{s_x^2+s_y^2+s_z^2}$ (`incisor_dyn_rms_mm`);
- rotation RMS of the geodesic difference (`rot_rms_deg`), the bias-removed rotation RMS
  $\sqrt{\sum_a \mathrm{var}(\phi_{S,a}-\phi_{Q,a})}$ (`rot_dyn_rms_deg`) and the rotation bias
  per axis;
- condyle RMS and bias-removed RMS per side (`tmj_left_*`, `tmj_right_*`);
- incisor range of motion $\lVert P_{95}(p_Q) - P_5(p_Q)\rVert$ (per-axis percentiles) and the
  RMS as % of it (`incisor_rel_pct`).

The movement tasks are also pooled (`movement_pooled`). Holds and sync windows are reported,
never pooled.

- **Code:** `validation/evaluate.py:segment_stats`, `segment_list`, `run_ref_kinematics`.

### 6.3 Error budget per segment

If the Qualisys noise and the JTS-MM error are independent, the observed difference splits in
quadrature. Per gated segment and outcome the stage compares incisor `incisor_dyn_rms_mm` with
`sigma_ref_incisor_mm`, rotation `rot_dyn_rms_deg` with `sigma_ref_rot_deg`, and condyle
`tmj_dyn_rms_mm` with `sigma_ref_tmj_mm`. For the condyle both condyles are pooled on both
sides, $\sigma_{\mathrm{obs}}^{\mathrm{TMJ}} = \sqrt{\tfrac12\big(\sigma_{L}^2 + \sigma_{R}^2\big)}$
with $\sigma_{L,R}$ = `tmj_{left,right}_dyn_rms_mm` (one side alone when the other is missing),
like $\sigma_{\mathrm{ref}}$ of §5.4 (condyle row of the error budget, EV13, before that the left
condyle alone was compared with the pooled $\sigma_{\mathrm{ref}}$). Then

$$
\sigma_{\mathrm{obs}}^2 = \sigma_{\mathrm{JTS}}^2 + \sigma_{\mathrm{ref}}^2,
\qquad
\hat\sigma_{\mathrm{JTS}} =
\begin{cases}
\sqrt{\sigma_{\mathrm{obs}}^2 - \sigma_{\mathrm{ref}}^2} & \sigma_{\mathrm{ref}} < \sigma_{\mathrm{obs}} \ (\text{separable}),\\
\text{NaN} & \text{otherwise (not resolvable)},
\end{cases}
$$

with `ratio` $=\sigma_{\mathrm{obs}}/\sigma_{\mathrm{ref}}$ and `adequate` = ratio ≥ 3 (`budget`).
§11b adds the Qualisys share $\sigma_{\mathrm{ref}}^2/\sigma_{\mathrm{obs}}^2$ and the marking
rows.

- **Parameters:** ratio 3 (`quality.budget` default; `stages.ref_budget.adequacy_ratio` = 3.0
  for the cohort table).
- **Code:** `validation/quality.py:budget`; `validation/evaluate.py:run_ref_kinematics`.

### 6.4 Frame alignment

**Model** (frames aligned, VD3). The two systems' anatomical frames differ by constant rigid
offsets, because their markings of the same teeth differ,

$$
M_Q(t) \approx A\,M_S(t)\,B,
$$

$A$ maxillary, $B$ mandibular. **Leave-one-task-out.** For each movement task $h$, $A_h$ and
$B_h$ are fitted on the gated-clean frames of the other movement tasks (at least 50 frames),
in closed form (`init_xy`, §3.4) and then by robust refinement

$$
(A_h, B_h) = \arg\min \sum_i \big\lVert W_i^{1/2}\,r(A\,M_{S,i}\,B,\ M_{Q,i})\big\rVert^2
$$

with the whitened 6-DoF residual of §3.4 ($\sigma_p$ = 0.3 mm, $\sigma_R$ = 0.15°, Huber <!-- num-ok: method parameter -->
$k$ = 2.5, 4 IRLS rounds), and applied to task $h$, so a task never shapes its own alignment.
After alignment both systems live in the Qualisys anatomical frames: the condyle points are
those of the Qualisys mandibular frame carried by both, and the rotation vectors refer to one
shared Qualisys rest pose. The segment statistics of §6.2 are then recomputed
(`segments_aligned`). Fold stability and the in-sample fit are in `frame_offsets` (rotation
angle and translation norm of $A$ and $B$). The same offsets follow independently from the
marked points (§10).

The alignment removes the marking difference, so it measures motion tracking only, and §10
verifies the marking itself. Own frames and frames aligned are reported with equal weight (own
frames and frames aligned, VD5).

**Sensitivity** (free-motion alignment, VD7). $A$ and $B$ fitted on `free_motion` alone, a
fixed calibration segment that is never scored, and applied to the four protocol tasks
(`segments_aligned_freemotion`, pooled as `protocol_pooled`).

- **Code:** `validation/registration.py:init_xy`, `register_paired`;
  `validation/evaluate.py:run_ref_kinematics`, `aligned_pooled`.

### 6.5 Robustness, decomposition and attribution

**Robustness** (`robustness`). The pooled gated movement outcome (incisor RMS and bias-removed
RMS, rotation RMS, and the frame-aligned incisor and rotation RMS with the alignment refitted
leave-one-task-out on that outcome) under every clock variant (§3.7, factor `clock`) and the
shared and own-origin Qualisys tips (§4, factor `tip`).

**Decomposition** (`decomposition`, `tracking_only_*`). End-to-end (own anatomical frames)
against tracking-only, where the Qualisys jaw-in-head pose is mapped into the JTS-MM body
frames, $Y_{\mathrm{HP}}\,T_{Q,\mathrm{HP}}^{-1}T_{Q,\mathrm{MP}}\,Y_{\mathrm{MP}}^{-1}$, with
$Y_b$ fitted leave-one-task-out (`y_given_x` on the other movement tasks) and both expressed in
the JTS-MM maxillary frame at the JTS-MM landmarks.

**Attribution** (`attribution`, descriptive). Spearman correlation over the pooled movement
frames of the per-frame incisor difference with the Qualisys $\Delta_{\max}$, CT visibility,
the JTS-MM tag count and reprojection RMS of HP and MP, and the Qualisys incisor speed.

- **Code:** `validation/evaluate.py:run_ref_kinematics`, `aligned_pooled`;
  `validation/kinematics.py:run_ref_kinematics` (tracking-only).

## 7. Cycle agreement

Analysis plan §5.

### 7.1 Cycles and features

**Cycles** are found on the Qualisys incisor signal of each held-out movement task (opening
$-z$ in `open_close` and `chewing`, protrusion $+x$, laterotrusion $\pm y$ per side) with the
dataset's rule (`kinematics.cycles.detect`: peaks with prominence at least 0.3 of the 5–95 % <!-- num-ok: method parameter -->
range, at least 0.4 s apart, start and end at the minima between peaks). Open-close and chewing <!-- num-ok: method parameter -->
cycles are flagged when the start-to-end difference exceeds 20 % of the amplitude (cycle-return <!-- num-ok: method parameter -->
fraction, EV10). Only `ok` cycles complete (finite) in both systems and with no gated frame are
kept, and the same windows are cut from both systems.

**Features** per cycle $[a, b]$ with signal $s(t) = \pm p_{\mathrm{inc},\mathrm{axis}}(t)$, both
systems:
- amplitude $\max_t s(t) - s(a)$ (`amp_mm`);
- incisor excursion $\max_t\lVert p_{\mathrm{inc}}(t) - p_{\mathrm{inc}}(a)\rVert$ (`excursion_mm`);
- peak speed $\max_t\lVert\Delta p_{\mathrm{inc}}\rVert/\Delta t$ over first differences at the <!-- num-ok: method parameter -->
  optical frame rate (`peak_speed_mm_s`);
- rotation excursion $\max_t\lVert\phi(t) - \phi(a)\rVert$ (`rot_excursion_deg`);
- condyle excursion, the larger of the two sides (`tmj_excursion_mm`).

- **Parameters:** `stages.kinematics.cycles` (dataset): `min_period_s` = 0.4,
  `prominence_frac` = 0.3, `max_nan_frac` = 0.1, `return_frac` = 0.2 (`find_cycles` uses the
  same values as its defaults).
- **Code:** `validation/agreement.py:find_cycles`, `cycle_features`, `run_ref_agreement`.

### 7.2 Feature agreement per participant and task

With $d_j$ = JTS-MM minus Qualisys of cycle $j$ (in time order of the cycle starts), $\bar d$
and $s$ = SD (ddof 1):

**Bland–Altman.** Bias $\bar d$, limits of agreement $\bar d \pm 1.96\,s$, LoA CIs from the
cycle percentile bootstrap (2000 replicates, $\bar d^* \pm 1.96\,s^*$).

**Bias CI** (effective-sample-size interval, EV6, primary). A $t$-interval with the effective
sample size of the autocorrelated cycle differences,
$\bar d \pm t_{0.975,\nu}\,s/\sqrt{n_{\mathrm{eff}}}$ with
$n_{\mathrm{eff}} = n(1-\hat\rho_1)/(1+\hat\rho_1)$, $\hat\rho_1$ the lag-1 autocorrelation
clipped to $[0, 0.99]$ and $\nu = \max(n_{\mathrm{eff}} - 1, 1)$. Formulas in
[an07](an07_statistics.md) §17.1 (columns `bias_ci_lo/hi`, `rho1`, `n_eff`, `t_df`). The
sensitivities are the independent-cycle percentile bootstrap (the interval before this erratum,
`*_boot`) and the moving-block bootstrap with overlapping blocks of 2 successive cycles
(`*_mbb`).

**Concordance and reliability** (formulas in an07 §17.3). Lin's CCC with $1/n$ moments
(concordance with 1/n moments, EV9, since 2026-10-31, before with $n-1$ moments), ICC(A,1)
(McGraw and Wong, two-way, absolute agreement, single measurement, $k$ = 2 systems) and Pearson
$r$. `tests/test_r10_reference_impl.py` checks the CCC formula with a worked example
($\rho_c$ = 5/6).

**Equivalence.** For features in mm or deg, the bias CI must lie strictly inside $\pm\Delta$,
the metrological bound $\Delta$ = `\numBoundMetroMm` / `\numBoundMetroDeg` (0.5 mm / 0.5°) or
the application bound $\Delta$ = `\numBoundAppMm` / `\numBoundAppDeg` (2.0 mm / 1.2°), from the
dataset requirements as frozen (`agreement.TOL`; `equivalent_metrology`,
`equivalent_application`). The bound-free **equivalence margin** (VD13) is the smallest
symmetric bound containing the CI, $\max(|\mathrm{lo}|, |\mathrm{hi}|)$ (`equiv_margin`, with the
sensitivities `equiv_margin_boot`, `equiv_margin_mbb`). The verdict changes that the
effective-sample-size interval caused are listed in the change log (2026-10-29), and the
pre-specified rule is kept.

- **Parameters:** 2000 bootstrap replicates, block 2 cycles, seed = study `seed` (42).
- **Code:** `validation/agreement.py:ba_boot`, `n_effective`, `bias_t_interval`,
  `moving_block_means`, `ccc`, `icc_a1`, `margin`.

### 7.3 Waveforms

Per task and channel (incisor $x$, $y$, $z$, rotation-vector components $x$, $y$, $z$), each
cycle is linearly time-normalized to 101 samples, as absolute values (`abs`, the
frame-definition offset included) and as displacement from the cycle start (`disp`,
displacement from the cycle start, VD2, where node 0 is zero by construction and is excluded):
- **paired SPM $t$-test** JTS-MM against Qualisys over cycles (spm1d, $\alpha$ = 0.05,
  two-tailed, at least 5 cycles), cluster ranges stored as `"[(start %, end %, p)]"`
  (significance bars);
- **mean difference** $\bar D(\tau)$ with a 95 % band that is, at every node, the same <!-- num-ok: definition -->
  effective-sample-size $t$-interval as the feature bias (waveform bands, EV14). With the $n$
  cycle differences $D_i(\tau)$ in time order, the lag-1 autocorrelation $\hat\rho_1(\tau)$
  clipped to $[0, 0.99]$ and $n_{\mathrm{eff}}(\tau) = n\,\frac{1-\hat\rho_1(\tau)}{1+\hat\rho_1(\tau)}$,

  $$
  \bar D(\tau) \pm t_{0.975,\,\max(n_{\mathrm{eff}}-1,\,1)}\,
  \frac{s_D(\tau)}{\sqrt{n_{\mathrm{eff}}(\tau)}}
  $$

  (`pointwise_t_band`, a node without spread gets $\bar D$ itself). The independent-cycle
  bootstrap band used before (2000 replicates) stays as the sensitivity `equiv_margin_boot`.
  `mean_diff_rms` $=\sqrt{\overline{\bar D(\tau)^2}}$;
- **share of the cycle inside each bound**, the fraction of nodes whose band lies inside
  $\pm\Delta$ (`frac_inside_metrology`, `frac_inside_application`), and the band's equivalence
  margin $\max_\tau\max(|\mathrm{lo}(\tau)|, |\mathrm{hi}(\tau)|)$;
- **CMC between the systems** (Kadaba, an07) per cycle on the pair of curves, median over
  cycles (`cmc_median`).

Participant is a fixed factor, and nothing is pooled across participants.

**Limitation.** SPM treats the correlated successive cycles as independent, so its clusters are
anti-conservative. Read them as the location of systematic differences, with the effective-n band
as the inference.

- **Code:** `validation/agreement.py:run_ref_agreement`, `pointwise_t_band`, `normalise`,
  `cmc_pair`; `biomech/stats/waveforms.py:paired_t`, `cmc`.

## 8. EMG and bench metrology

In the Sensors paper, the sEMG part of the comparison with the commercial instruments and the
bench.

### 8a. EMG comparability

Analysis plan §2.4, stage `ref_emg`.

**Design.** Across sessions: the JTS-MM dataset take against the Delsys comparison take of the
same participant (the comparison takes carry no usable JTS-MM EMG), 7 days (T1) and 1 day (T2)
apart. The differences include electrode type and placement, day-to-day variation and the
hardware chain, so the comparison shows method comparability of normalized shapes, levels,
onsets and signal quality, not agreement of the same contraction.

**Delsys timeline.** The Trigno base triggers QTM, $t_Q = t_D - \delta$, and QTM time maps to the
master clock through the `ref_sync` model, so

$$
t_S = \frac{(t_D - \delta) - c + \alpha\,t_{\mathrm{ref}}}{1+\alpha}.
$$

$\delta$ (QTM start latency, candidates 0 and the hidden QTM trigger event at 0.74 s) is chosen <!-- num-ok: method parameter -->
by the pre-stated plausibility test `delta_check`. Per task window (`open_close`, `chewing`) and
muscle group, the group-mean envelope (each channel scaled by its window median, 100-Hz grid,
$\delta$ = 0 assumed) is correlated with the Qualisys jaw speed and angle at lags
$L \in [-1.5, 1.5]$ s. A candidate implies the lead $L_{\mathrm{peak}} + \delta$, and the
candidate whose implied lead lies in [0, 250] ms in most opener correlations wins (ties: higher
mean windowed peak $r$, no vote: inconclusive, $\delta$ = 0). Clock-rate differences between
Trigno and QTM are not modelled. Stored: `delta_check`, `timeline`.

**Front ends as used (2026-11-13).** Delsys: Trigno Avanti sensors (four parallel silver bars,
10 mm inter-electrode distance, Delsys specification), sensor modes 84 (4370 Hz) and 40 <!-- num-ok: hardware specification -->
(2148 Hz, `Dig_Right`) per the CSV headers, both with the hardware band 20–450 Hz (the authors, <!-- num-ok: hardware specification -->
from the Trigno Discover sensor-mode settings, the band is not written into the files).
JTS-MM: Ambu BlueSensor P pre-gelled Ag/AgCl snap electrodes, the two of a channel next to each
other along the fibres (about 20–30 mm centre to centre, photographs, op02), ADS1299 at 4 kSPS, <!-- num-ok: hardware specification -->
gain 6, DC-coupled. Both then pass the common band-pass `\numEmgBandLow`–`\numEmgBandHigh` Hz.

**Resampling.** Each Delsys channel is put on one uniform grid at the JTS-MM EMG rate:
zero-phase 8th-order Butterworth low-pass at $0.45\,f_{\mathrm{out}}$ when downsampling, then
cubic-spline interpolation (flat to well below 1 % up to 450 Hz, while linear interpolation of the <!-- num-ok: method parameter -->
2148-Hz sensor would cost 1.3 dB at 450 Hz). The rates are in `timeline:delsys_rates_hz`. <!-- num-ok: method parameter -->

**Same chain for both systems.** Both systems go through the unchanged dataset EMG code
(`EmgPrep`: mains fit, 20–450 Hz zero-phase band-pass, analysis masks, masked 150-ms RMS <!-- num-ok: method parameter -->
envelope, normalization to the largest activity recorded over the MVC phases and the tasks,
an03 §2.7). Each Delsys MVC file (opening then closing effort) is split where the active group
changes. With $\hat E_c(t)$ the smoothed (1 s) envelope of channel $c$ scaled to its file maximum <!-- num-ok: method parameter -->
and $g(t) = \overline{\hat E}_{\mathrm{openers}} - \overline{\hat E}_{\mathrm{closers}}$, the
split is the extremum of $\sum_{t'\le t} g(t')$ (maximum for opening first, minimum for closing
first). With several MVC files the per-channel reference comes from the file with the largest
MVC activity.

- **Parameters:** `validation/emg.py:DEFAULTS` (no study overrides): `delta_candidates_s` =
  [0, 0.74], `xcorr_half_range_s` = 1.5, `xcorr_grid_hz` = 100, `lead_window_s` = [0, 0.25],
  `speed_baseline_s` = 0.05, `full_scale_uv` = 11000, `ct_guard_s` = 0.5, `mvc_smooth_s` = 1.0;
  the dataset's `signals.emg`, `stages.emg.cycle_mask_max` = 0.10, `stages.timing`,
  `stages.qc.usability`, `stages.emg_relevance`.
- **Code:** `validation/emg.py:delta_check`, `qualisys_jaw`, `resample_channel`,
  `delsys_take`, `segment_mvc`, `MultiMvcPrep`, `prepare_sides`.

**Cycle profiles.** Per system, cycle and channel, the normalized envelope (% of that system's
own maximum) between cycle start and end, time-normalized to 101 points. A channel-cycle with a
masked share above `cycle_mask_max` is NaN and dropped. JTS-MM cycles come from the dataset
take's own kinematic cycles, Delsys cycles from the comparison take's JTS-MM optics (same
detection, optical times +6 ms). Channels are paired by name (JTS-MM montage of an03 §1 against <!-- num-ok: method parameter -->
the side-labelled Delsys sensors), so the side check (§11b) bears on every per-side value.

**Profile agreement** (`profiles`, per participant, profile key = task (and movement side in
`left_right`) and muscle, at least 2 cycles per system), with $\bar y_J(\tau)$, $\bar y_D(\tau)$
the ensemble means and $D(\tau) = \bar y_D(\tau) - \bar y_J(\tau)$ (percentage points of each
system's own maximum, Delsys minus JTS-MM):
- shape correlation `r` = Pearson $r(\bar y_J, \bar y_D)$ over the 101 points (free of level
  and gain);
- between-system CMC of the two mean curves (Kadaba), with $m$ = 2 curves of $T$ = 101 points,
  $\mathrm{CMC} = \sqrt{1 - \dfrac{\sum_{c,\tau}(y_{c\tau}-\bar y_\tau)^2/(T(m-1))}{\sum_{c,\tau}(y_{c\tau}-\bar y)^2/(mT-1)}}$,
  undefined when the radicand is negative (`cmc_defined` = false, §11.3);
- `rms_diff_pct` $=\sqrt{\overline{D(\tau)^2}}$, `mean_diff_pct` $=\overline{D(\tau)}$, and the
  within-system CMCs;
- two-sample SPM $t$-test (Welch, unequal variances, cycles as repetitions, at least 3 per
  system, $\alpha$ = 0.05): `spm_h0reject`, `spm_zstar`, clusters in `spm_clusters`.

- **Code:** `validation/emg.py:cycle_profiles`, `compare_profiles`, `profile_r`,
  `ttest2_spm`; `biomech/stats/waveforms.py:cmc`.

**Timing comparison** (`timing_*`, `timing_compare`). Both systems go through the dataset's
onset analysis (`timing.lead.analyse`: TKEO, Hodges and envelope detectors, `first` and `drive`
rules, the event-aligned ensemble and the release detector, an05). The mechanical onset is the
optical velocity onset for both systems. The optical opening angle (frames shifted +6 ms to the <!-- num-ok: method parameter -->
exposure centre) is interpolated onto a 200-Hz grid (gaps of at most 0.1 s) and differentiated <!-- num-ok: method parameter -->
there (`mech_arrays`), so the onset is a velocity-threshold crossing on that grid from a signal
measured every frame. For Delsys the Qualisys opening angle (rotation vector projected on the
principal axis of the open-close motion) is a second source. Across sessions there is no
per-cycle pairing: per task, direction and source, the median lead of each system, their IQRs
and the difference of medians $\Delta = \mathrm{med}(\ell_D) - \mathrm{med}(\ell_J)$ with a
percentile bootstrap CI (cycles resampled within each system, 2000 replicates).
`timing_compare` uses the TKEO detector and the primary rule (`stages.timing.onset_rule` =
`drive`). The onsets and summaries of every detector and both rules are in `timing_onsets`,
`timing_summary`. EMG onsets are found at the EMG rate, so their resolution is below 1 ms. <!-- num-ok: method parameter -->

- **Code:** `validation/emg.py:mech_arrays`, `timing_tables`, `lead_comparison`.

**Signal quality, spectra, levels** (`quality`, `spectra`, `mvc`, `activation`): the dataset's
EMG quality table, MNF, MDF and band shares, MVC levels per file and task activation per system.

### 8b. Bench ladder: trueness, precision, accuracy

Analysis plan §2.5, stage `ref_trueness` (bench ladder trueness and precision).

**Data.** Qualisys: the `EvalArraz` rigid body in the QTM exports
`trueness-{orientation}-{distance}-d{mm}.mat` and `precision-{distance}.mat` (the stray
`trueness-lateral-far-d2000015` ignored). JTS-MM: capture sessions (`session.h5`) of the array.
The array position is the centroid of all corners of tags 35 and 41 (`markers_3d`, only frames
with every corner). The slots are the still plateaus (rolling 1-s SD at most 0.25 mm on every <!-- num-ok: method parameter -->
axis for at least 3 s, neighbours closer than 5 mm merged), projected on the first principal <!-- num-ok: method parameter -->
axis of the plateau means and mapped to the `\numLadderStep` (20 mm) grid from the first slot.

**Static samples.** Per slot the central 80 % (analysis plan §2), with the slot mean $\bar p_k$ with <!-- num-ok: method parameter -->
nominal (hand-measured) position $s_k$.

**Metric line.** $\bar p_k \approx c + s_k\,u$ with $\lVert u\rVert = 1$ and the scale fixed to
the ruler (direction free, so a rigid tilt of the ladder is absorbed). The least-squares
solution is

$$
u = \frac{\sum_k (s_k - \bar s)\,\bar p_k}{\big\lVert\sum_k (s_k - \bar s)\,\bar p_k\big\rVert},
\qquad c = \bar{\bar p} - \bar s\,u .
$$

**Trueness** is the mean step error with a $t$-CI over the steps (consecutive steps share a
slot, so the CI is approximate),

$$
\varepsilon_k = \lVert\bar p_{k+1} - \bar p_k\rVert - (s_{k+1} - s_k),
\qquad
\text{trueness} = \bar\varepsilon \pm t_{0.975,\,K-1}\,\frac{s_\varepsilon}{\sqrt K}.
$$

Also stored: the line residuals $\bar p_k - (c + s_k u)$ (RMS, max, `slot_mean_resid_sd_mm` with
$S-2$ dof), the spacing error from the reference slot $\lVert\bar p_k - \bar p_0\rVert - |s_k - s_0|$,
and the **scale error** of a free-scale fit, $100\,(\beta - 1)$ % with $\beta$ the OLS slope of
$(\bar p_k - \bar{\bar p})\cdot u$ on $s_k$.

**Static precision** (repeatability), pooled over slots per axis $a$,
$\sigma_a = \sqrt{\sum_k (n_k - 1)\,s_{k,a}^2 / \sum_k (n_k - 1)}$ and
$\sigma_{3\mathrm{D}} = \sqrt{\sigma_x^2 + \sigma_y^2 + \sigma_z^2}$.

**Accuracy** is the RMS of the total error of every static sample against its nominal position
on the line, $\sqrt{\overline{\lVert p_{k,i} - (c + s_k u)\rVert^2}}$ (trueness and precision
together).

**30-s takes and drift.** Per take a per-axis linear trend $p_a(t) = \beta_{0a} + \beta_{1a}(t - \bar t)$
is removed. Precision is the SD of the residuals (ddof 2), 3-D $\sqrt{\sum_a\sigma_a^2}$, next to
the raw SD, and the drift is $60\,\lVert\beta_1\rVert$ mm/min and $\lVert\beta_1\rVert\,T$ over
the take (`precision`).

- **Parameters:** `validation/trueness.py:DEFAULTS`: `static_central` = 0.8,
  `precision_central` = 1.0, `ci` = 0.95, `reference_mm` = 0, `qualisys_body` = `EvalArraz`;
  `reference.yaml`: `qualisys_ladder_dir`, `jtsmm_ladder_dir`; plateau rule 1 s / 0.25 mm / 3 s / <!-- num-ok: method parameter -->
  20 mm (code defaults). <!-- num-ok: method parameter -->
- **Code:** `validation/trueness.py:metric_line`, `t_ci`, `ladder_metrics`,
  `precision_metrics`, `summary_table`, `plateaus`, `array_centroid`, `jtsmm_session_ladder`.

## 9. Optical and IMU fusion

Code: `jtsmm/imu/fusion.py`, `jtsmm/imu/position.py` and `biomech/validation/fusion.py`. The
plan listed the fusion as exploratory, and it became a secondary result scored
leave-one-task-out (fusion as a secondary result, VD8) with its settings fixed in advance.

**Estimators** (the key is the `estimator` column of the stored tables):

| Estimator (key) | Orientation | Position |
|---|---|---|
| optics alone (`F0`), hold last pose (`F0_hold`) | optical, SLERP between valid frames, or the last valid frame | optical, linear between frames |
| IMU alone (`I`) | IMU through the fold's calibration, no optical correction (§11.1) | optical, linear |
| complementary filter (`F1`) | SO(3) complementary filter (causal) | optical, linear |
| Kalman smoother (`F2`), causal Kalman filter (`F2_causal`) | error-state Kalman filter with RTS smoother, or forward only | optical, linear |
| Kalman smoother + position (`F2P`, `F2P_causal`) | as `F2` / `F2_causal` | accelerometer-fused, Kalman and RTS or forward (§9.3) |
| head IMU only (`F2_head`, `F2_head_causal`) | head array as `F2` / `F2_causal`, jaw orientation optical | optical, linear |
| in-take mounting (`F1_intake`, `F2_intake`) | as `F1` / `F2` with the IMU mounting fitted in the fold | optical, linear |

Every estimator keeps the IMU mounting of the take's hand-eye calibration fixed and fits only
the world alignment, drift and lag (fusion with the hand-eye mounting, VD51, from snapshot v21,
run r23). The
mounting fitted in the take, the calibration of the paper up to v19, stays as the `_intake`
variants. The in-take fit of the head-IMU mounting differed from the hand-eye mounting by tens of
degrees, because the head barely turns in the training tasks, and it failed for a large head
turn in T2 (head-IMU calibration for large head turns, VD50, an audit before the change). The
`_intake` variants only run when the take has a hand-eye mounting (`reference.yaml:
imu_mounting`, or a mounting embedded in the take).

### 9.1 Calibration (per leave-one-task-out fold, JTS-MM optical only)

**Model** per body, with $R_{\mathrm{opt}} = {}^{C}R_{M}$ the optical orientation of the marker
body $M$ in the camera frame $C$ and $R_{\mathrm{imu}} = {}^{W_I}R_{\mathrm{chip}}$ the chip's game
rotation vector in the IMU world $W_I$,

$$
R_{\mathrm{opt}}(t) = \mathrm{Exp}\big(w\,(t - t_{\mathrm{ref}})\big)\;Z\;R_{\mathrm{imu}}(t + \lambda)\;X,
$$

with $Z = {}^{C}R_{W_I}$, the mounting $X = {}^{\mathrm{chip}}R_{M}$, $\lambda$ the IMU lag and $w$
the slow drift of the IMU world (mostly heading). The fit uses the training frames only (the sync
windows plus the other movement tasks, disjointness asserted). $X$ is the hand-eye mounting,
$X = R_{\mathrm{mount}}^\top$. $Z$ starts as the robust chordal mean of
$R_{\mathrm{opt}}X^\top R_{\mathrm{imu}}^\top$, a coarse lag scan follows (2-ms grid, truncated
mean square), then robust Gauss–Newton (Huber on the residual angle, hard rejection beyond
$\max(5\cdot\mathrm{median}, 1°)$) over $Z$, $w$ (only when the training span is at least 60 s) <!-- num-ok: method parameter -->
and $\lambda$ on the residual $\mathrm{Log}(R_{\mathrm{opt}}R_{\mathrm{pred}}^\top)$. The lag is
pooled over the two IMUs by inverse-variance weighting and the calibration refitted at it. The
`_intake` variants fit $X$ as well, started from body-frame relative rotations of nearby frame
pairs (RANSAC Kabsch, the heading drift cancels).

**Settings from the sensors** (fusion noise settings, VD1, never tuned against Qualisys):
- optical rotation noise from the structure function of the calibration residual on the
  training frames, $D(\Delta) = 2\sigma^2 + q\Delta + c\Delta^2$ per axis (robust variance of
  $r(t+\Delta) - r(t)$, non-negative least squares),
  $\Sigma_{\mathrm{opt}} = \mathrm{diag}(\sigma)\,C\,\mathrm{diag}(\sigma)$ with $\sigma_a^2$ at
  least the rest value (rest second differences / 6); IMU increment noise
  $q_\theta = \max(\bar q, q_{\mathrm{rest}})$; drift prior
  $\mathrm{SD}(b_0)^2 = \mathrm{SE}_w^2 + \max(\bar c, f^2/3)$; drift random walk
  $q_b = \max(\lVert w\rVert, f)^2/(3T)$ ($f$ = 0.25°/min floor, $T$ the training span, at <!-- num-ok: method parameter -->
  least 60 s); <!-- num-ok: method parameter -->
- per-frame measurement scale
  $s_k = \operatorname{clip}\big(\operatorname{clip}((\mathrm{rms}_k/\mathrm{rms}_{\mathrm{ref}})^2, \tfrac14, 16)\cdot\tfrac{n_{\mathrm{tags,ref}}}{n_{\mathrm{tags},k}}\cdot\tfrac{n_{\mathrm{cam,ref}}}{n_{\mathrm{cam},k}},\ \tfrac14, 50\big)$;
- innovation gate at the $\chi^2_3$ quantile 0.999.

- **Parameters:** `validation/fusion.py:DEFAULTS` (no study override): `lag_range_s` =
  (−0.05, 0.08), `lag_mode` = `pooled`, `noise_source` = `train_structure`, `gate_prob` = 0.999,
  `reset_s` = 1.0, `rest_trim_s` = 0.5, `imu_max_gap_s` = `qc.imu.gap_s`; the calibration seed
  from the `seeds:` block.
- **Code:** `jtsmm/imu/fusion.py:calibrate` (`X_fixed`), `residual_structure`,
  `settings_from_sensors`, `quality_scale`; `validation/fusion.py:prepare`.

#### Record of run v18: the derived fusion settings

The stage does not store the derived noise settings. For run v18 (in-take mounting)
`scripts/audit_recompute/j42_fusion_settings.py` re-derived them for all folds (2026-11-26,
`data/analysis/logs/j42/fusion_settings_v18.csv`). During motion the optical noise was 2 to 7
times its rest value, and $q_\theta$ 4 to 8 times the chip's own noise at rest, so most of the
"IMU noise" the filter allows is slowly wandering optical error, learnt from the training frames.
The floor set the drift prior in 19 of 20 fold-body pairs, and the optical noise differed 2 to 4
to 1 between its axes, which were correlated (0.72 to 0.86).

### 9.2 Optics alone, complementary filter and Kalman smoother

**Propagation.** Between optical frames $a$ and $b$ the IMU increment in the marker frame is
$D_{ab} = X^\top R_{\mathrm{imu}}(t_a+\lambda)^\top R_{\mathrm{imu}}(t_b+\lambda)\,X$. Nothing is
propagated across an IMU gap.

**Optics alone** (`F0`, offline): $R(t) = R_a\,\mathrm{Exp}\big(f\,\mathrm{Log}(R_a^\top R_b)\big)$,
$f = (t - t_a)/(t_b - t_a)$ (SLERP), and `F0_hold` keeps $R(t) = R_a$.

**Complementary filter** (`F1`, causal):

$$
R^- = R\,D_{ab},\qquad y = \mathrm{Log}\big(R_{\mathrm{opt},b}\,(R^-)^\top\big),\qquad
R \leftarrow \mathrm{Exp}(\kappa\,y)\,R^-,\quad \kappa = 1 - e^{-\Delta t/\tau},
$$

with $\tau = \arg\min_\tau J(\tau)$ on a log grid in [0.02, 5] s,
$J(\tau) = \sigma^2\frac{\kappa}{2-\kappa} + q\,\Delta t\,\frac{(1-\kappa)^2}{1-(1-\kappa)^2} + \frac13\Big(b\,\Delta t\,\frac{1-\kappa}{\kappa}\Big)^2$
(optical noise passed through, IMU random-walk tracking error, lag error of an uncompensated
drift $b$). Innovations with $\lVert y\rVert^2 > \chi^2_3\,v$ (predicted spread $v$) are
rejected, and consistent rejection for 1 s re-initializes. <!-- num-ok: method parameter -->

**Kalman smoother** (`F2`, error-state Kalman filter on SO(3) with a drift-rate state). Nominal
state $(R, b)$, error state $x = [\delta\theta, \delta b]$ with
$R_{\mathrm{true}} = \mathrm{Exp}(\delta\theta)\,R$ (camera frame). Between consecutive valid
optical frames ($\Delta t$, IMU path angle $\vartheta$):

$$
R^- = \mathrm{Exp}(b\,\Delta t)\,R\,D_{ab},\qquad
F = \begin{bmatrix} I & \Delta t\,I\\ 0 & I\end{bmatrix},\qquad
Q = \begin{bmatrix}\big(q_\theta\Delta t + s_f^2\vartheta^2/3 + q_b\Delta t^3/3\big)I & q_b\tfrac{\Delta t^2}{2}I\\ q_b\tfrac{\Delta t^2}{2}I & q_b\Delta t\,I\end{bmatrix}
$$

(without an IMU link $D = I$ and the attitude variance grows by
$(\text{lost\_rate}\,\Delta t)^2$). Measurement $y = \mathrm{Log}(R_{\mathrm{opt}}(R^-)^\top) = H x + v$,
$H = [I\ 0]$, $\mathrm{Cov}(v) = s_k\,\Sigma_{\mathrm{opt}}$, $S = P_{\theta\theta} + s_k\Sigma_{\mathrm{opt}}$,
$\mathrm{NIS} = y^\top S^{-1}y$. Frames with NIS above $\chi^2_{3,0.999}$ are gated (logged, not
used). Update $K = P H^\top S^{-1}$, $\delta x = K y$, $R \leftarrow \mathrm{Exp}(\delta x_\theta)R$,
$b \leftarrow b + \delta x_b$, Joseph-form covariance. The RTS smoother,
$G_k = P_k F_{k+1}^\top (P^-_{k+1})^{-1}$, is applied to the error between the smoothed and the
predicted state, and the forward pass alone is the causal Kalman filter (`F2_causal`). Queries
between frames interpolate the smoothed states (forward and backward IMU propagation blended
geodesically). In these estimators the position stays optical (linear interpolation).

- **Code:** `jtsmm/imu/fusion.py:f0_optical`, `f1_complementary`, `tau_cost`, `f2_kalman`.

### 9.3 Position fusion

The Kalman smoother + position (`F2P`, position fusion, VD6):

- **Gravity.** The BNO085 records the raw `accelerometer` (250 Hz, chip frame, **gravity <!-- num-ok: method parameter -->
  included**). Gravity is removed with the chip's own game-rotation-vector orientation (world
  $z$ up), $a_{\mathrm{iw}} = R_{\mathrm{imu}}(t)\,f(t) - g$, $g$ = (0, 0, 9.80665) m/s², so its
  heading drift does not matter.
- **World mapping.** $a = \mathrm{Exp}\big(w(t' - t_{\mathrm{ref}})\big)\,Z\,a_{\mathrm{iw}}$ at the
  optical-clock time $t' = t_{\mathrm{imu}} - \lambda$, in mm/s².
- **Filter.** Per axis (shared dynamics) a Kalman filter on $x = [p, v, b_a]$ (position,
  velocity, world-frame accelerometer bias), driven by the latest acceleration sample $u$
  (zero-order hold) and corrected by the optical positions:

$$
x_{k+1} = \begin{bmatrix}1 & \Delta t & -\tfrac12\Delta t^2\\ 0 & 1 & -\Delta t\\ 0 & 0 & 1\end{bmatrix} x_k
+ \begin{bmatrix}\tfrac12\Delta t^2\\ \Delta t\\ 0\end{bmatrix} u_k,
\qquad
Q = q_a\begin{bmatrix}\Delta t^3/3 & \Delta t^2/2 & 0\\ \Delta t^2/2 & \Delta t & 0\\ 0 & 0 & 0\end{bmatrix} + \mathrm{diag}(0, 0, q_b\Delta t),
$$

  measurement $z = p + \nu$, $\nu \sim \mathcal N(0, r_p^2)$, $P_0 = \mathrm{diag}(r_p^2, 200^2, 500^2)$,
  RTS smoother (`F2P`) or forward only (`F2P_causal`), run in a window of the fold ± 5 s. <!-- num-ok: method parameter -->
- **Settings from the JTS-MM data.** $r_p$ = RMS over axes of the optical position SD about its
  median at rest (at least 0.05 mm). $q_a = \hat\sigma_a^2\,\Delta t_{\mathrm{frame}}$ with <!-- num-ok: method parameter -->
  $\hat\sigma_a$ the robust SD (1.4826 MAD, median removed) of IMU minus optical acceleration on
  the training frames (optical from a local quadratic fit over ±3 frames, IMU averaged over each
  frame interval). $q_b = 20^2$ (mm/s³)²·s (fixed physical scale).
- **Limitations.** A tilt error of $\delta$ leaks $g\sin\delta$ (about 171 mm/s² per degree), <!-- num-ok: physical constant (g sin 1°) -->
  and the bias state absorbs its slowly varying part. The lever arm of the accelerometer from the
  body origin ($\dot\omega\times r + \omega\times(\omega\times r)$) is not modelled.

- **Code:** `jtsmm/imu/position.py:world_acceleration`, `settings_from_data`, `position_kf`;
  `validation/fusion.py:fuse`.

### 9.4 Evaluation

- Two metrics per estimator, of equal value: the §6 metric in each system's own frames (incisor
  RMS, rotation RMS, bias-removed rotation RMS = RMS of
  $\lVert(\phi_S - \phi_Q) - \overline{(\phi_S - \phi_Q)}\rVert$ over the fold's evaluated
  frames), and frames aligned ($A$, $B$ fitted on the optical-only poses of the other tasks, so
  fusion never shapes the alignment).
- At the optical frame times (`query` = `frames`) and at the 200-Hz Qualisys frames inside the <!-- num-ok: instrument setting -->
  fold (`query` = `ref200`, exact Qualisys poses, no spline).
- **Paired against the optics** (`paired`): per-frame differences
  $\Delta_i = \mathrm{err}_{E,i} - \mathrm{err}_{F0,i}$ pooled over the folds, mean and 95 % CI <!-- num-ok: method parameter -->
  from a bootstrap over `\numFusionBlockS` (1 s) blocks of frames (1000 replicates),
  $\bar\Delta^* = \sum_{\text{blocks}}\sum_i\Delta_i / \sum_{\text{blocks}} n_b$.
- **Dropouts** (`dropout`): optical gaps of 0.1, 0.25, 0.5, 1 and 2 s placed back to back inside <!-- num-ok: method parameter -->
  each held-out task (0.25 s from its ends, 1 s of untouched frames between gaps), removed from <!-- num-ok: method parameter -->
  every estimator's input (the optics included), scored on the dropped frames only, the
  calibration not refitted.
- **τ curve** (`tau`, descriptive, never used for selection): the complementary filter with
  τ ∈ {0.05, 0.1, 0.2, 0.5, 1, 2} s.
- **Diagnostics:** NIS mean and share inside the $\chi^2_{3,0.95}$ quantile, gated frames,
  calibration lag, RMS, inlier fraction, heading drift, τ, $r_p$, $\hat\sigma_a$. The share of
  frames the innovation gate rejected inside the held-out tasks is an audit (rejected frames in
  the held-out tasks, VD44, `scripts/audit_recompute/vd44_gated_in_tasks.py`): head
  `\numGatedTaskHeadMinPOne` to `\numGatedTaskHeadMaxPOne` (0.2 to 0.9 %) and jaw
  `\numGatedTaskJawMinPOne` to `\numGatedTaskJawMaxPOne` (0.0 to 1.3 %) in T1, head
  `\numGatedTaskHeadMinPTwo` to `\numGatedTaskHeadMaxPTwo` (0.3 to 4.5 %) and jaw
  `\numGatedTaskJawMinPTwo` to `\numGatedTaskJawMaxPTwo` (0.0 to 0.2 %) in T2.
- **Rest** (`rest`, arrays `rest_incisor_{F0,F2,F2_causal}_mm`, fusion at rest, VD48): the
  Kalman smoother and the causal filter calibrated on the sync windows and all movement tasks and
  evaluated on the rest phase, which no fold leaves out (§11j).

- **Code:** `validation/evaluate.py:run_ref_fusion`, `_block_ci`;
  `validation/fusion.py:dropout_masks`.

**Results** (Sensors paper, Results, and supplement S6). The Kalman smoother lowers the aligned
incisor difference (median over the tasks) from `\numFusionOpticalIncisorPOne` /
`\numFusionOpticalIncisorPTwo` (2.02 / 3.55 mm) to `\numFusionKalmanIncisorPOne` /
`\numFusionKalmanIncisorPTwo` (0.84 / 2.89 mm) and the rotation difference from
`\numFusionOpticalRotationPOne` / `\numFusionOpticalRotationPTwo` (1.06 / 1.62°) to
`\numFusionKalmanRotationPOne` / `\numFusionKalmanRotationPTwo` (0.45 / 1.31°). Per frame, the
incisor difference changes by `\numFusionPairedIncisorPOne` / `\numFusionPairedIncisorPTwo` (−0.92 / −0.37 mm). The causal filter keeps most of the gain (`\numFusionCausalIncisorPOne` /
`\numFusionCausalIncisorPTwo` (0.93 / 2.89 mm)). The position fusion adds little
(`\numFusionPositionIncisorPOne` / `\numFusionPositionIncisorPTwo` (0.78 / 2.93 mm)) but bridges
gaps: over `\numDropoutGap` (0.5 s) gaps it leaves `\numDropoutPositionHalfPOne` /
`\numDropoutPositionHalfPTwo` (1.3 / 4.3 mm) against `\numDropoutOpticalHalfPOne` /
`\numDropoutOpticalHalfPTwo` (5.4 / 6.6 mm) for interpolating the optics. With the in-take
mounting the fused rotation differs by `\numFusionIntakeRotationPOne` /
`\numFusionIntakeRotationPTwo` (0.47 / 1.53°).

### 9.5 Head IMU only and fused ranges of motion

Both were defined before computing (head IMU only and fused ranges of motion, VD42,
2026-11-24/25) to check two unchecked claims of an earlier evaluation of the recording system.

**Definitions.**
- `F2_head` / `F2_head_causal`: the head array's Kalman smoother or causal filter with the jaw
  array's optical orientation, so the jaw-in-head pose contains no jaw-IMU data except the lag,
  which is pooled over both IMUs. Same folds, calibration, settings, outcomes and pairing against
  the optics as `F2` (`ref_fusion:segments`, `paired`). The rule it tests: a reference for a
  model that takes the jaw IMU as input must not contain that IMU.
- Fused ranges of motion (`ref_agreement:features_fused`, `features_fused_aligned`): the
  cycle-feature statistics of §7 (bias with the effective-n t interval, equivalence margin, CCC,
  ICC) with the `F2` jaw-in-head poses (`ref_fusion` arrays `fused_F2__*`) in place of the
  optics, on the same cycles (found on the unchanged Qualisys signal). The rest pose stays
  optical (fusion runs in the movement folds only). The paper uses the aligned frames.
- Code: `validation/evaluate.py:run_ref_fusion` (estimators), `fused_trajectories`;
  `validation/stages.py:ref_agreement_stage`. Recompute: `recipes/val_fit.py:_fusion`
  (`fusionHead*`, `fusionPairedHead*`), `recipes/val_agree.py:_margins` (`margin*Fused*`,
  `equiv*N*`, `protAmpBias*`).

**Results** (pinned run, aligned frames, median over the tasks).
- **Head IMU only.** Incisor RMS `\numFusionHeadIncisorPOne` / `\numFusionHeadIncisorPTwo` (0.85 / 2.91 mm), about that with both IMUs. Per frame the incisor difference changes by
  `\numFusionPairedHeadIncisorPOne` (−0.88 mm), CI `\numFusionPairedHeadIncisorPOneCI` ([−0.94, −0.82]), in T1 and by `\numFusionPairedHeadIncisorPTwo` (−0.36 mm), CI
  `\numFusionPairedHeadIncisorPTwoCI` ([−0.43, −0.29]), in T2, so the incisor gain comes from
  the head array. The rotation gains less without the jaw IMU, paired
  `\numFusionPairedHeadRotationPOne` / `\numFusionPairedHeadRotationPTwo` (−0.30 / −0.13°)
  against `\numFusionPairedRotationPOne` / `\numFusionPairedRotationPTwo` (−0.48 / −0.22°) with
  both, and median rotation RMS `\numFusionHeadRotationPOne` / `\numFusionHeadRotationPTwo` (0.70 / 1.48°). The causal filter of the head array gives `\numFusionHeadCausalIncisorPOne` /
  `\numFusionHeadCausalIncisorPTwo` (0.96 / 2.91 mm).
- **Fused ranges of motion**, equivalence margin optics to fused. T1: amplitude
  `\numMarginAmpAlignedPOne` to `\numMarginAmpFusedPOne` (1.1 to 0.4 mm), rotation excursion
  `\numMarginRotationAlignedPOne` to `\numMarginRotationFusedPOne` (2.1 to 0.9°), condyle
  excursion `\numMarginCondyleAlignedPOne` to `\numMarginCondyleFusedPOne` (3.4 to 0.9 mm), pairs
  of task and feature inside the application bound `\numEquivAlignedNPOne` to
  `\numEquivFusedNPOne` (7 to 15) of `\numEquivPairsNPOne` (16). T2 (cycles only in open-close and
  protrusion): amplitude `\numMarginAmpAlignedPTwo` to `\numMarginAmpFusedPTwo` (1.8 to 2.3 mm),
  rotation `\numMarginRotationAlignedPTwo` to `\numMarginRotationFusedPTwo` (2.5 to 3.0°),
  condyle `\numMarginCondyleAlignedPTwo` to `\numMarginCondyleFusedPTwo` (3.6 to 4.5 mm), pairs
  `\numEquivAlignedNPTwo` to `\numEquivFusedNPTwo` (3 to 1) of `\numEquivPairsNPTwo` (8).
- **Protrusion.** The fusion lowers the scatter of the differences in every pair of both
  participants but shortens the protrusion in both. The protrusion amplitude bias goes from
  `\numProtAmpBiasAlignedPOne` to `\numProtAmpBiasFusedPOne` (1.57 to −0.49 mm) in T1, which
  removes the optical overestimate, and from `\numProtAmpBiasAlignedPTwo` to
  `\numProtAmpBiasFusedPTwo` (−1.33 to −3.10 mm) in T2, where the optics already fell short of
  Qualisys.
- **Post hoc diagnostic** (defined before computing, `scripts/audit_recompute/j42_range_shortening.py`,
  `derived:range_shortening`, recipe `val_agree._range_shortening`), the same zero-phase
  low-pass on all three series. T1's optical overestimate of the protrusion amplitude is noise
  between frames: its bias is `\numRangeProtBiasOpticalSixPOne` (0.69 mm) after the
  `\numRestSplitHz` (6 Hz) cut-off of the dataset chain and `\numRangeProtBiasOpticalLowPOne` (−0.06 mm) after `\numRangeLowpassHz` (3 Hz). The fusion also shrinks the protrusion
  displacement itself, by `\numRangeProtShrinkPOne` / `\numRangeProtShrinkPTwo` (4 / 2 %). T2's
  shortfall predates the fusion, as its low-passed optics reach `\numRangeProtOpticalSharePTwo` (80 %) of the Qualisys protrusion displacement (T1 `\numRangeProtOpticalSharePOne` (96 %)).
  With T2's nearly collinear Qualisys head markers, which system is right there stays open.
- **Record of run v18** (in-take mounting). T2's Qualisys showed more rotation during protrusion <!-- num-ok: record of run v18, data/analysis/logs/j42 -->
  than JTS-MM (1.21 against 0.92°), the opposite of T1 (0.82 against 1.26°). The <!-- num-ok: record of run v18, data/analysis/logs/j42 -->
  accelerometer-fused position shrank the protrusion by the same share as the orientation fusion <!-- num-ok: record of run v18, data/analysis/logs/j42 -->
  (3.9 / 4.1 % in T1 / T2), so the shrink came through the fused orientation, not the position. <!-- num-ok: record of run v18, derived:range_shortening -->
- **Consequences.** A reference for intent models can be fused with the head IMU only. Fused
  ranges of motion agree better in one participant only, so the dataset keeps its optical poses.
  The Sensors paper (supplement S6, Discussion) concludes that ranges of motion must be compared
  between equally filtered signals and that the reference needs characterising per take.

## 10. Point-marking accuracy

Section (I) of the paper, landmark marking. `biomech/validation/landmarks.py`, stage
`ref_landmarks`. Per participant, not pooled.

### 10.1 Registration of the body frames between the systems

The sync fit's $X$ trades translation against $Y_{\mathrm{CT}}$, because the CT is waved about a
point near its tip. Its $X$ differs by `\numRegXSyncShiftPOne` / `\numRegXSyncShiftPTwo` (16 / 9 mm, T1 / T2) from the tip-based one. So $X$ is refit from the two pivot-calibrated tips over
the sync-window motion (robust Kabsch, $\mathrm{tip}_Q \approx X\,\mathrm{tip}_S$, frames beyond
median + 4·1.4826 MAD dropped, 5 rounds, tip RMS `\numRegTipRmsPOne` / `\numRegTipRmsPTwo` (1.8 / 3.4 mm)), and the body registration given that $X$ from the body poses outside the sync windows,
$Y_b = \operatorname{robust\,mean}_i (X T_{S,b,i})^{-1}T_{Q,b,i}$ (`y_given_x`). It is
independent of the landmarks (`registration`).

- **Code:** `validation/landmarks.py:x_from_tips`, `y_from_bodies`.

### 10.2 Point error with CIs

Per landmark $n$ (median CT tip in the body frame over the common still window of both systems,
shared still windows, EV2), the JTS-MM point mapped into the Qualisys body frame minus the
Qualisys point, along the Qualisys anatomical axes $F$ (anterior, left, superior):

$$
e_n = F^\top\big(Y_b^{-1}\,p^S_n - p^Q_n\big)\quad(\texttt{e\_anterior/left/superior\_mm}),\qquad
\lVert e_n\rVert\ (\texttt{e\_mm}).
$$

95 % CIs by a joint bootstrap (400 replicates): moving-block resampling (0.25-s blocks) of each <!-- num-ok: method parameter -->
hold's frames in both systems (median of the resample) combined with draws of $Y_b$ (chordal
means of moving-block resamples, 1-s blocks, of the per-frame estimates
$(X T_{S,b,i})^{-1}T_{Q,b,i}$ outside the sync windows). The absolute errors include the
registration uncertainty (a few mm). **Accuracy:**
$\mathrm{RMS}_{\mathrm{teeth}} = \sqrt{\overline{\lVert e_n\rVert^2}}$ over the six teeth and
over the two condyle points (`marking_summary`), `\numMarkPointTeethPOne` /
`\numMarkPointTeethPTwo` (8.8 / 7.5 mm) and `\numMarkPointCondylePOne` /
`\numMarkPointCondylePTwo` (11.5 / 15.6 mm).

### 10.3 Summaries free of the registration

- within-body distance differences $\lVert p^S_a - p^S_b\rVert - \lVert p^Q_a - p^Q_b\rVert$
  (`landmark_distances`, RMS over tooth pairs `rms_dist_diff_teeth_mm`);
- the angle errors of the anatomical frames, $\angle\big(R(F_Q)^\top R(Y_b^{-1}F_S)\big)$, and
  their origin distance, with bootstrap CIs (200 replicates), checked against the offsets of the
  frame alignment estimated from motion (median over the leave-one-task-out folds, median frame
  offsets, EV4, `frame_errors`);
- the incisor offset at rest the frames cause: with $\bar G$ the mean Qualisys
  $T_{\mathrm{HP}}^{-1}T_{\mathrm{MP}}$ at rest,
  $\lVert p(F_{\max,Q}^{-1}\bar G F_{\mathrm{mand},Q}) - p(\tilde F_{\max}^{-1}\bar G\tilde F_{\mathrm{mand}})\rVert$,
  $\tilde F = Y^{-1}F_S$ (`rest_incisor_offset_mm`, `rest_rotation_offset_deg`).

### 10.4 Static precision, $\sigma_{\mathrm{ref}}$, attribution

- **Static precision** (`landmark_precision`), both systems: the 3-D RMS deviation of the hold's
  tip positions from their mean (`sd_mm`) and the median distance from their median (`mad_mm`).
- **$\sigma_{\mathrm{ref}}$ per landmark.** Monte Carlo (300 draws) at the hold's mean poses:
  marker noise $\hat\sigma_m$ (§5.4, of that hold segment) on the CT and the body template,
  Kabsch refits, and the pivot tip drawn from $\mathcal N(d, \mathrm{diag}(\mathrm{SE}^2))$.
  $\sigma_{\mathrm{ref}}$ is the RMS 3-D displacement of the Qualisys landmark (conservative, no
  averaging over the hold frames), `ratio` $=\lVert e_n\rVert/\sigma_{\mathrm{ref}}$, with the
  teeth summary $\sqrt{\overline{\sigma_{\mathrm{ref},n}^2}}$ and `adequacy_teeth`.
- **Attribution** (`hold_attribution`, descriptive), per hold: the CT orientation disagreement
  $\vartheta = \angle\big(\overline{R(X T_{S,\mathrm{CT}}Y_{\mathrm{CT}})^\top R(T_{Q,\mathrm{CT}})}\big)$
  (mean rotation over the hold) and the tip error it predicts over the lever,
  $\vartheta\cdot\lVert\bar m_{\mathrm{CT}}\rVert$ ($\bar m$ the CT marker centroid in the tip
  frame), the JTS-MM CT and body tag counts and reprojection RMS, the Qualisys CT cluster
  deviation and the smallest Qualisys viewing obliquity of the CT plate.

- **Code:** `validation/landmarks.py:run_ref_landmarks`, `y_bootstrap`, `_sigma_ref_hold`,
  `hold_attribution`; `validation/anatomy.py:digitize`, `common_windows`.

## 11. IMU alone, sampling, EMG relevance and the dataset chain

### 11.1 IMU alone

Stage `ref_fusion`, estimator `I` (IMU alone, VD10). The calibrated head and jaw IMUs alone,
with no optical correction (the same leave-one-task-out calibration with the hand-eye mounting
as the fusion, fitted on JTS-MM optics only):
$R_I(t) = \mathrm{Exp}(w(t - t_{\mathrm{ref}}))\,Z\,R_{\mathrm{imu}}(t+\lambda)\,X$ per body,
combined into $M_I$ with the optical positions. Table `ref_fusion:imu_opening`, per participant
and task, compares the opening angle $\theta = [\mathrm{Log}(R(M)\,R(\bar M_{\mathrm{rest}})^\top)]_y$
since each system's own mean rest pose (the dataset convention, `_opening_deg`) for IMU alone
against Qualisys, JTS-MM optics against Qualisys and IMU alone against optics. With
$\Delta\theta_i$ the per-frame difference it stores the RMSE $\sqrt{\overline{\Delta\theta^2}}$,
the bias $\overline{\Delta\theta}$, the SD (ddof 1) and the Qualisys range. The IMU-alone rotation
difference is also in the fusion arrays (`err_rot_I_deg`, `err_rot_aligned_I_deg`). The opening
angle of the IMUs alone differs from Qualisys by `\numOpenImuQualisysRmsePOne` /
`\numOpenImuQualisysRmsePTwo` (0.52 / 1.53°) RMS (median over the tasks), the optics by
`\numOpenOpticalQualisysRmsePOne` / `\numOpenOpticalQualisysRmsePTwo` (1.25 / 1.49°), partly as
a per-task offset of either sign (median `\numOpenImuQualisysBiasPOne` /
`\numOpenImuQualisysBiasPTwo` (0.2 / −1.0°)).

- **Code:** `validation/evaluate.py:run_ref_fusion`, `_opening_deg`;
  `jtsmm/imu/fusion.py:Calibration.predict`.

### 11.2 Rate and filter bias

Stage `ref_sampling`, `validation/sampling.py` (sampling rate and filter chain, VD9). On the
cycles of `ref_agreement`, three pipelines compute the per-cycle peak opening and closing
angular velocity ($\max_t\dot\theta$, $\max_t(-\dot\theta)$, open_close and chewing) and the
peak incisal speed $\max_t\lVert\dot p_{\mathrm{inc}}\rVert$, each from jaw-in-head poses through
a zero-phase 2nd-order Butterworth low-pass (`se3.lowpass`, translations and rotation vectors
about the segment mean rotation) and a Savitzky–Golay derivative (`derivatives`), $\theta$
relative to the first valid rest frame:
- `ref200`: Qualisys at 200 Hz, 20 Hz low-pass, 35 ms Savitzky–Golay (the comparison); <!-- num-ok: method parameter -->
- `ref40`: Qualisys at the JTS-MM frame times through the dataset chain (6 Hz low-pass, 0.15 s <!-- num-ok: method parameter -->
  Savitzky–Golay);
- `jtsmm`: JTS-MM through the dataset chain.

`bias` holds per task, quantity and pipeline the median over cycles of the ratio
$\rho_j = \mathrm{peak}_{j}^{\mathrm{pipe}}/\mathrm{peak}_{j}^{\mathrm{ref200}}$ (finite, positive,
at least 3 cycles) with a cycle-bootstrap CI of the median (2000 replicates). The reported peak
ratio is the dataset chain on Qualisys (`ref40 / ref200`) for the opening angular velocity in
open_close, per participant (`peak_ratio_open`), `\numPeakRatioOpenPOne` /
`\numPeakRatioOpenPTwo` (0.88 / 0.76) with CIs `\numPeakRatioOpenPOneCI` ([0.87, 1.10]) and
`\numPeakRatioOpenPTwoCI` ([0.74, 0.82]). The other ratios stay in `bias`.

**Movement bandwidth** (`spectrum_unfiltered`, primary, opening-rate spectrum, EV7). The opening
rate from the unfiltered 200-Hz Qualisys opening angle by central differences, <!-- num-ok: instrument setting -->
$\dot\theta_i = (\theta_{i+1} - \theta_{i-1})/(t_{i+1} - t_{i-1})$. Per task the Welch PSD (Hann,
512 samples, 50 % overlap, mean removed per run, averaged over the finite runs weighted by their <!-- num-ok: method parameter -->
segment counts) minus the noise floor $N(f)$ measured the same way on the rest phase,
$P_c(f) = \max(P(f) - N(f), 0)$. From the cumulative $C(f) = \sum_{f'\le f}P_c/\sum P_c$ follow
$f_{50}$, $f_{95}$, $f_{99}$ and the share above the Nyquist frequency of the optics,
$\sum_{f>20}P_c/\sum P_c$. `spectrum` keeps the earlier values from the filtered `ref200` chain,
which removes most power above that frequency by itself.

**Reading** (addendum, 2026-10-31). The unfiltered spectrum is dominated by noise above the
movement band (the rest-phase floor underestimates the marker noise during movement), so the
unfiltered $f_{95}$ is not quoted as a movement bandwidth. Reported are the share of power above
the Nyquist frequency in the movement tasks, a value that includes noise and therefore
overstates the movement content (largest over open-close, chewing and free motion
`\numBandAboveTwentyMaxPOne` / `\numBandAboveTwentyMaxPTwo` (0.068 / 0.329), T2's the chewing
value, corrected 2026-11-01 from P2's free-motion value `\numBandAboveTwentyFreePTwo` (0.16)), and
$f_{50}$, with $f_{95}$ bracketed by the filtered spectrum and the dataset's coherence-weighted
IMU bandwidth. The peak-velocity ratio is unaffected. It is a caveat next to the dataset's
velocity requirement, never a correction, and the dataset study tests the cut-off with its own
sensitivity runs (low-pass sensitivity, D20).

- **Parameters:** `sampling.PIPELINES` = {`ref200`: (20 Hz, 0.035 s), `ref40`: (6 Hz, 0.15 s), <!-- num-ok: method parameter -->
  `jtsmm`: (6 Hz, 0.15 s)}; Welch `nperseg` = 512, split 20 Hz (code constants). <!-- num-ok: method parameter -->
- **Code:** `validation/sampling.py:_chain`, `cycle_peaks`, `bias`, `peak_ratio_open`,
  `spectrum_unfiltered`, `central_rate`, `_welch_runs`, `spectrum`.

**Resolutions.** The peak incisal speed of `ref_agreement:cycles` is the maximum of first
differences at the optical frame rate for both systems (`agreement.py`), so both are biased
alike, and the per-cycle peaks at 200 Hz in `ref_sampling:peaks` are the sensitivity. The <!-- num-ok: instrument setting -->
mechanical onsets of §8a come from a signal measured every frame, while the dataset uses the IMU
angular velocity (an05).

### 11.3 EMG relevance and CMC

Stage `ref_emg` (muscles active in both systems, VD11). `relevance` applies the dataset's
activity rule (D19) per system: a muscle × task cell is active when its task p95 is at least the
rest mean + 3 SD of the rest envelope and at least 5 % of the largest activity recorded. Profile <!-- num-ok: method parameter -->
agreement is interpreted for active cells. Kadaba's CMC has no real value when the curves differ
more in level than they vary in shape (the radicand $1 - \mathrm{num}/\mathrm{den} < 0$), so
`cmc_defined` = false and the views print "undefined" with a footnote, never "n/a". The Pearson
$r$ in `profiles` is the companion free of offsets (it removes each curve's mean). The relevance
parameters are read from the study's `stages.emg_relevance` block (EMG relevance parameters,
EV11, formerly the function defaults, identical values).

- **Parameters:** `stages.emg_relevance`: `k_sd` = 3.0, `min_pct` = 5.0.
- **Code:** `validation/emg.py:compare`; `biomech/emg/relevance.py:relevance`.

### 11.4 Agreement after the dataset chain

Stage `ref_kinematics`, table `segments_filtered` (dataset filter chain, VD12). The jaw-in-head
poses go through the dataset's pose processing (`evaluate.dataset_chain`: gaps of at most 0.5 s <!-- num-ok: method parameter -->
bridged by SE(3) interpolation, then the zero-phase 2nd-order 6-Hz Butterworth on the <!-- num-ok: method parameter -->
translations and on the rotation vectors relative to each valid segment's mean rotation,
`se3.lowpass`, `signals.kinematics`), applied to both systems (`both`, the measurement error of
the processed signal) or to JTS-MM only (`jtsmm_only`, noise reduction and filter attenuation
together). The gated agreement (`incisor_rms_mm`, `incisor_dyn_rms_mm`, `rot_rms_deg`,
`rot_dyn_rms_deg`) is recomputed per movement task and pooled, in own frames and with the
primary leave-one-task-out alignment (not refitted).

- **Parameters:** `signals.kinematics` (dataset; `evaluate.DATASET_CHAIN` defaults
  `max_gap_s` = 0.5, `lowpass_hz` = 6.0, `lowpass_order` = 2).
- **Code:** `validation/evaluate.py:dataset_chain`, `filtered_agreement`.

## 11a. Equivalence margin, hand-eye mounting, lever arm, smoothing, accelerometer

### Equivalence margin

`ref_agreement`. `equiv_margin` is the smallest symmetric bound containing the 95 % CI of a <!-- num-ok: definition -->
feature bias, $\max(|\mathrm{lo}|, |\mathrm{hi}|)$, or the whole band of a waveform's mean
difference, $\max_\tau\max(|\mathrm{lo}(\tau)|, |\mathrm{hi}(\tau)|)$ (§7). The pre-specified
verdicts against the two bounds stay.

### Hand-eye mounting

`ref_fusion` (hand-eye mounting before each take, VD14). Each take uses the latest hand-eye
session before it (`reference.yaml`: global `imu_mounting`, per-participant override), and
every fusion estimator keeps that mounting fixed, $X = R_{\mathrm{mount}}^\top$ (§9).
`calibration:mounting_vs_intake_deg` is $\angle(X_{\mathrm{intake}}^\top X_{\mathrm{mount}})$,
the angle between the in-take and the hand-eye mounting, `\numMountIntakeHeadPOne` /
`\numMountIntakeHeadPTwo` (38 / 93°) for the head IMU and `\numMountIntakeJawPOne` /
`\numMountIntakeJawPTwo` (8.7 / 9.9°) for the jaw IMU (median over the folds). Between the two
hand-eye sessions the head IMU was remounted (`\numLeverMountChangeHead` (176°)), the jaw IMU
not (`\numLeverMountChangeJaw` (1.2°), `ref_imu_lever:repeatability`). *(Shortened in the
public version: recording dates are not published.)*

- **Code:** `validation/stages.py:imu_mounting_files`; `validation/fusion.py:load_mounting`.

### IMU lever arm

Stage `ref_imu_lever`, `biomech/imu/lever.py` (IMU lever arm, VD15). The hand-eye calibration
fits only the mounting rotation. The accelerometer comparison and a position fusion that models
the IMU site also need the IMU position $r$ on its plate (body frame, from the optical body
origin). In each plate's tumbling phase of the hand-eye session, the accelerometer's specific
force (chip frame, gravity included) is

$$
f = R_{cb}\,R_{wb}^\top\big(\ddot p_b + \ddot R_{wb}\,r - g_w\big) + b_f,
\qquad R_{cb} = R_{\mathrm{mount}}^\top,
$$

with the optical body pose $(R_{wb}, p_b)$, the unknown gravity vector $g_w$ in the (unlevelled)
camera frame and an accelerometer bias $b_f$. This is linear in $(r, g_w, b_f)$, so per frame
three rows

$$
\big[\,R_{cb}R_{wb}^\top\ddot R_{wb}\ \ \big|\ -R_{cb}R_{wb}^\top\ \ \big|\ \ I\,\big]
\begin{bmatrix} r\\ g_w\\ b_f\end{bmatrix} = f - R_{cb}R_{wb}^\top\ddot p_b,
$$

solved by ordinary least squares over all frames. Derivatives: the optical positions and the
nine rotation-matrix entries are low-passed (4th-order Butterworth, zero phase, at $f_c$) on
gap-free 40-Hz runs (at least 1.5 s, steps at most 30 ms, 0.25 s dropped at each end) and <!-- num-ok: method parameter -->
differentiated twice by central second differences,
$\ddot x_i = (x_{i+1} - 2x_i + x_{i-1})/\Delta t^2$. $R_{wb}$ is the nearest rotation of the
filtered matrix, and the accelerometer is low-passed at the same $f_c$ and interpolated.
**Uncertainty:** OLS SEs from $s^2(M^\top M)^{-1}$ and a bootstrap over 1-s blocks of frames
(1000 replicates, percentile CI). **Checks:** $\lVert g_w\rVert/9806.65$ (`g_ratio`), the cut-off
sweep spread (`fc_spread_mm`, largest per-axis range over the sweep), the 95 % angular-rate band <!-- num-ok: method parameter -->
(`motion_f95_hz`), and the between-session difference of each IMU's lever arm with the mounting
change (`repeatability`). Validated on a synthetic session (`tests/test_v_lever.py`). Both lever
arms repeat between the sessions, jaw `\numLeverJawRepeat` (5 mm) at a `\numLeverMountChangeJaw` (1.2°) mounting change and head `\numLeverHeadRepeat` (4 mm) after the `\numLeverMountChangeHead` (176°) remount.

- **Parameters:** `biomech/imu/lever.py:DEFAULTS`: `fc_hz` = 6.0, `fc_sweep_hz` = [4, 8],
  `n_boot` = 1000, `block_s` = 1.0, `edge_s` = 0.25, `min_run_s` = 1.5, `max_gap_s` = 0.03;
  `reference.yaml: imu_mounting_sessions`.
- **Code:** `biomech/imu/lever.py:design`, `fit`, `motion_band_hz`, `run_ref_imu_lever`.

### Smoothing and jitter

`ref_fusion:smoothness`, `evaluate.smoothness_row` (smoothness, VD16, jitter, VD18). For the raw
optics (`F0`), the optics with a 6-Hz low-pass (`F0_lp6`, zero-phase 4th-order Butterworth on <!-- num-ok: method parameter -->
runs of at least 1 s at the optical rate, interpolated to 200 Hz), the Kalman smoother, the <!-- num-ok: method parameter -->
position fusion and Qualisys, at the 200-Hz Qualisys frames of the frame-aligned incisor <!-- num-ok: instrument setting -->
trajectory $x(t)$, with $\mathrm{HP}_{6}(x) = x - \mathrm{LP}_{6\,\mathrm{Hz}}(x)$ (4th-order
zero-phase Butterworth per finite run of at least 1 s): <!-- num-ok: method parameter -->

$$
\texttt{jitter\_rms\_mm} = \mathrm{RMS}\,\lVert\mathrm{HP}_6(x)\rVert,
\qquad
\texttt{jitter\_err\_rms\_mm} = \mathrm{RMS}\,\lVert\mathrm{HP}_6(x - x_Q)\rVert,
\qquad
\texttt{err\_rms\_mm} = \mathrm{RMS}\,\lVert x - x_Q\rVert .
$$

The reported jitter is the content above `\numFusionSmoothHz` (6 Hz) of the estimator's
difference to Qualisys (`jitter_err_rms_mm`), per participant. The estimator's own content above
the cut-off stays as smoothness (`jitter_rms_mm`, which a low-pass wins by construction). The
Qualisys noise sets a floor under the jitter of the difference (T2: Qualisys's own content
`\numSmoothQualisysPTwo` (0.40 mm)), stated with it. In open-close the low-pass lowers the
incisor difference only to `\numSmoothErrLowpassOpenClosePOne` /
`\numSmoothErrLowpassOpenClosePTwo` (1.57 / 3.31 mm), against `\numSmoothErrKalmanOpenClosePOne`
/ `\numSmoothErrKalmanOpenClosePTwo` (0.83 / 2.88 mm) with the IMUs, so most of the fusion gain
lies below the cut-off. View `val_fusion_smoothing`.

- **Code:** `validation/evaluate.py:smoothness_row`, `_jitter_rms`, `_lowpass_runs`,
  `run_ref_fusion`.

### Accelerometer against Qualisys

Stage `ref_imu_accel`, `validation/accel.py` (accelerometer against Qualisys, VD17).

**Qualisys acceleration.** The lever arm of the IMU (JTS-MM body frame) carried into the
Qualisys body frame, $r_Q = Y_b^{-1}r_J$. The site $p(t) = T_{Q,b}(t)\,r_Q$ at 200 Hz, low-passed <!-- num-ok: instrument setting -->
at $f_c$ (4th-order zero-phase, gap-free runs of at least 1 s) and differentiated twice by <!-- num-ok: method parameter -->
central differences, $\ddot p$.

**Model** (chip frame, gravity included):

$$
f(t + \lambda) = R\,R_{Q,b}(t)^\top\big(\ddot p(t) - g_Q\big) + b_f,
\qquad \lVert g_Q\rVert = 9806.65\ \mathrm{mm/s^2}\ \text{(direction fitted)},
$$

$R$ constant (orientation of the Qualisys body frame in the chip frame), started from
$R_{\mathrm{mount}}^\top R(Y_b)$. Fitted leave-one-task-out on the other movement tasks plus
rest (training frames thinned to 50 Hz) by alternating least squares ($g_Q, b_f$ linear given <!-- num-ok: method parameter -->
$R$, then $\lVert g_Q\rVert$ fixed, $R$ by Kabsch given $g_Q, b_f$, 15 rounds) on a lag grid
(−40 to 80 ms, 5-ms steps), then a joint Levenberg–Marquardt refinement at the best lag. <!-- num-ok: method parameter -->
**Outcomes** per held-out task, dynamic acceleration (gravity removed, chip frame), with the
Qualisys value $a_{\mathrm{ref}} = R R_Q^\top\ddot p$:
- `sensor`: $a_{\mathrm{meas}} = f - b_f + R R_Q^\top g_Q$ (isolates the accelerometer);
- `own_orientation`: $f - b_f - R_{\mathrm{imu}}^\top\hat g$ with the IMU's own orientation and
  $\hat g$ the training mean of $R_{\mathrm{imu}}(f - b_f)$ (adds the gravity leak of the IMU's
  tilt error);
- `no_lever`: `sensor` with $r = 0$ (refitted, checks the lever arm on independent data).

Per outcome $\mathrm{RMS}\lVert a_{\mathrm{meas}} - a_{\mathrm{ref}}\rVert$,
$\mathrm{RMS}\lVert a_{\mathrm{ref}}\rVert$,
$r^2_{\mathrm{dyn}} = 1 - \sum\lVert e\rVert^2/\sum\lVert a_{\mathrm{ref}} - \bar a_{\mathrm{ref}}\rVert^2$,
the band-mean 3-D magnitude-squared coherence over 0.5–$f_c$ Hz
($|\sum_a S_{xy,a}|^2/(\sum_a S_{xx,a}\sum_a S_{yy,a})$, Welch 256 samples), and the rest-phase
RMS of both as noise floors. Views `val_imu_accel`, `val_table_imu_accel`.

- **Parameters:** `validation/accel.py:DEFAULTS`: `fc_hz` = 6.0, `fc_sweep_hz` = [4, 10],
  `lag_grid_ms` = [−40, 80, 5], `n_iter` = 15, `fit_rate_hz` = 50, `g_mm_s2` = 9806.65,
  `fit_scale` = false, `coh_band_lo_hz` = 0.5, `coh_nperseg` = 256.
- **Code:** `validation/accel.py:site_acceleration`, `fit`, `evaluate_body`, `_scores`,
  `_coherence`; `validation/stages_ref.py:ref_imu_accel_stage`.

## 11b. Camera-free estimators, hinge models, error budget, EMG side check

### Camera-free estimators against Qualisys

Stage `ref_camerafree`, `validation/stages_camerafree.py` (camera-free estimators on the
comparison takes, VD20). Exploratory, a systems-paper item on fitness for purpose that the
dataset paper cites. Per participant, the mean formed in the views. The estimators are defined
in an04 and `biomech/imu/camerafree.py`, and this section gives the scoring.

- **Inputs:** the take's IMU streams on a 200 Hz master-clock grid, the hand-eye mounting of the <!-- num-ok: method parameter -->
  take (§11a), the lever arms from the same hand-eye session (primary cut-off, point estimate),
  the landmark frame from the JTS-MM holds (`ref_tip` landmarks), and the closed pose $T_c$, the
  chordal-mean JTS-MM optical pose over the rest phase after the dataset chain (the rest pose of
  ICORR).
- **Steps of camera removal:** the optics (`F0`), the in-take fit (`E1`, 7 parameters on the
  take's free_motion against the JTS-MM optics), mountings calibrated once with optical or IMU
  heading (`E2a`, `E2b`), resets at detected rest poses (`E3a`, `E3b`, causal, primary `E3b`),
  the condyle hinge (`E4hinge`), the own model (`E4own`, ridge model on the JTS-MM optical
  free_motion), accelerometers (`E5`), accelerometers + own model (`E6`, per-axis model SD =
  3-D CV RMS / √3 and per-measurement SDs since an erratum of the dataset study, an04
  §7.10–§7.11). The generic model (`E4gen`) is not computed (it would need the dataset
  participants' optical couplings).
- **Scoring.** Every trajectory (estimates through a 2nd-order 6-Hz low-pass at 200 Hz, then <!-- num-ok: method parameter -->
  interpolated to the JTS-MM frame times, the optics and Qualisys) goes through the dataset
  chain. Per held-out movement task (free_motion not scored) the frame alignment $(A, B)$ is
  fitted on the optical-only poses of the other movement tasks, and gated frames are left out.
  With $\tilde M = A M B$ and $\tilde T_c = A T_c B$, the opening error and the geodesic rotation
  error since each system's own closed pose are

$$
e_\theta = \big[\mathrm{Log}(R(\tilde M)R(\tilde T_c)^\top)\big]_y - \big[\mathrm{Log}(R(M_Q)R(Q_c)^\top)\big]_y,
\qquad
e_{\mathrm{geo}} = \angle\big(R(\tilde M)R(\tilde T_c)^\top\,(R(M_Q)R(Q_c)^\top)^\top\big),
$$

  and the incisor error $p(\tilde M) - p(M_Q)$ (translation steps and the optics only). Per
  segment `rmse_open_deg`, `bias_open_deg`, `rmse_geo_deg`, `rmse_inc_mm` (`cf_val_segments`).
- **Non-inferiority to the optics** (`cf_val_noninferiority`). Per-frame paired difference of
  the absolute error, $\Delta_i = \lvert e_{\theta,E,i}\rvert - \lvert e_{\theta,F0,i}\rvert$ for
  the rotation steps and
  $\Delta_i = \lVert e_{\mathrm{inc},E,i}\rVert - \lVert e_{\mathrm{inc},F0,i}\rVert$ for the
  translation steps, pooled over the scored tasks. Mean and 95 % CI by resampling 1-s blocks of <!-- num-ok: method parameter -->
  frames with replacement (1000 replicates). Non-inferior when the upper CI bound is below the
  margin.
- **Drift** (`cf_val_drift`). OLS slope (deg/min) of `E2`'s signed opening error against time
  since calibration (the rest-phase centre) and of `E3`'s against time since the end of the last
  anchor, with a 1-s block-bootstrap CI of the slope. The anchor-residual diagnostic splits
  `E3`'s residuals into heading and tilt parts (`cf_val_summary`).
- Nothing is tuned on Qualisys. The IMU dynamic calibration (an04 §1) was on in these takes too.
- **Values**, T1 / T2:
  - opening RMSE optics `\numCfOpenRmseOpticalPOne` / `\numCfOpenRmseOpticalPTwo` (1.06 / 1.29°),
    anchored (`E3b`) `\numCfOpenRmseAnchoredPOne` / `\numCfOpenRmseAnchoredPTwo` (1.02 / 1.08°),
    calibrated (`E2b`) `\numCfOpenRmseCalibratedPOne` / `\numCfOpenRmseCalibratedPTwo` (0.68 / 1.50°);
  - every rotation estimator non-inferior at the opening margin; anchored minus optics in
    degrees, T1 `\numCfOpenDiffAnchoredPOne` (0.05), CI `\numCfOpenDiffAnchoredPOneCI` ([−0.07, 0.15]), T2 `\numCfOpenDiffAnchoredPTwo` (−0.19), CI `\numCfOpenDiffAnchoredPTwoCI` ([−0.30, −0.09]);
  - incisor RMSE optics `\numCfIncRmseOpticalPOne` / `\numCfIncRmseOpticalPTwo` (1.5 / 3.6 mm),
    own model `\numCfIncRmseOwnPOne` / `\numCfIncRmseOwnPTwo` (7.1 / 5.5 mm);
  - no translation estimator non-inferior at the incisor margin; own model minus optics in mm,
    T1 `\numCfIncDiffOwnPOne` (5.3), CI `\numCfIncDiffOwnPOneCI` ([4.6, 6.0]), T2
    `\numCfIncDiffOwnPTwo` (1.5), CI `\numCfIncDiffOwnPTwoCI` ([1.0, 2.0]).

- **Parameters:** `stages.ref_camerafree`: `margin_open_deg` = 0.5, `margin_inc_mm` = 1.0,
  `primary_e3` = `E3b`, `calibration_task` = `free_motion`; code defaults `grid_hz` = 200,
  `block_s` = 1.0, `n_boot` = 1000, `ridge_log10_lambda` = [−8, 2, 21], `ridge_folds` = 5,
  `pseudo_hz` = 5.
- **Code:** `validation/stages_camerafree.py:run_ref_camerafree`, `_block_ci`, `_slope`,
  `ref_camerafree_stage`.

### The dataset's hinge models on both systems

Stage `ref_hinge`, `validation/hinge.py` (hinge models on Qualisys, VD21), exploratory. The
dataset fits a fixed hinge to the JTS-MM openings (misalignment of a fixed hinge against its
noise, C1). Fitting the same models to the Qualisys trajectories of the same openings separates
anatomical motion that is not a hinge (present in both) from what JTS-MM tracking error adds.
**Data:** `ref_agreement` cycles of open_close and chewing, start to peak, each system in its own
maxillary frame, three points per frame (incisor $a_1$ and both condyle points $a_2, a_3$). Per
opening the closed pose $A$ is the start frame, with up to 30 subsampled later frames $B$. An
opening needs a tracked start and at least 4 tracked frames, a fit at least 10 stacked frames.
**Models** (an02 §6): the best-fit fixed axis $(n, s)$ with per-frame angles $\vartheta_i$,

$$
\min_{n,s,\{\vartheta_i\}}\sum_{i,k}\big\lVert \mathrm{Rot}_{n}(\vartheta_i)(a_k - s) + s - b_{ik}\big\rVert^2
$$

(started at the condyle midpoint and the condyle line), and the axis fixed through the two
condyle points (angles only). **Outcomes** per participant and task (table `hinge`): the incisor
RMS residual of both models (`hinge_fit_mm`, `hinge_tmj_mm`), the best-fit axis's distance from
the condyle midpoint $\lVert(\bar c - s)\times n\rVert$ (`axis_to_condyles_mm`) and the largest
fitted opening angle. `hinge_diff` holds JTS-MM minus Qualisys. The Qualisys residual shows the
anatomical deviation from a hinge, and the difference is what JTS-MM tracking error adds to the
dataset's hinge residual (an06 §4). Values, open_close, JTS-MM / Qualisys:
- best-fit hinge T1 `\numHingeFitJtsmmOpenPOne` / `\numHingeFitQualisysOpenPOne` (3.02 / 1.82 mm),
  T2 `\numHingeFitJtsmmOpenPTwo` / `\numHingeFitQualisysOpenPTwo` (2.68 / 1.19 mm);
- hinge through the condyle points T1 `\numHingeTmjJtsmmOpenPOne` / `\numHingeTmjQualisysOpenPOne` (8.58 / 8.57 mm), T2 `\numHingeTmjJtsmmOpenPTwo` / `\numHingeTmjQualisysOpenPTwo` (5.67 / 4.61 mm);
- best-fit axis from the condyle midpoint T1 `\numHingeAxisJtsmmOpenPOne` /
  `\numHingeAxisQualisysOpenPOne` (39 / 47 mm), T2 `\numHingeAxisJtsmmOpenPTwo` /
  `\numHingeAxisQualisysOpenPTwo` (26 / 12 mm).

Chewing has T1 only (T2's chewing openings all contain gated frames: `\numRefGatedChewPTwo` (53 %) of its frames are gated, jaw-plate inter-marker distances up to `\numRefDevMaxChewPTwo` (0.94 mm) from their median, `ref_quality:consistency`). A read-only audit without the gate
(`scripts/audit_recompute/hinge_ungated.py`, run 2026-11-01 on the run of that day, v10, the
stored gated values have not changed since) applies the same cycle rule on the same held-out
intervals with and without the gate, and its gated rows reproduce the stored table. The ungated
values are an audit, not a stored result, and are recorded in the change log. The conclusions
hold without the gate, so the paper says "with the Qualisys quality gate, and without it the
conclusions are unchanged", without numbers.

- **Parameters:** `stages.kinematics.hinge.max_frames_per_cycle` = 30 (dataset);
  `min_frames` = 10 (code default).
- **Code:** `validation/hinge.py:opening_points`, `run_ref_hinge`;
  `biomech/kinematics/hinge_fit.py:fit_hinge`, `hinge_through`.

### Error budget per participant

Stage `ref_budget` (cohort), `validation/budget.py` (error budget per participant, VD22),
descriptive. Built from tables the participant stages already store, nothing recomputed from
the recordings.

- `budget`: per participant, part and segment the observed JTS-MM against Qualisys difference
  split in quadrature, $\sigma_{\mathrm{obs}}^2 = \sigma_{\mathrm{JTS}}^2 + \sigma_{\mathrm{ref}}^2$
  (§6.3). Motion rows come from the `ref_kinematics` budget (bias-removed RMS per gated segment,
  incisor and condyle in mm, rotation in deg), marking rows from the marking summary (RMS point
  error of the teeth and of the condyle points, with $\sigma_{\mathrm{ref}}$ of those
  landmarks). Columns `sigma_jts_corrected` $=\sqrt{\sigma_{\mathrm{obs}}^2 - \sigma_{\mathrm{ref}}^2}$,
  `ratio` $=\sigma_{\mathrm{obs}}/\sigma_{\mathrm{ref}}$, `adequate` (ratio ≥ `adequacy_ratio` = 3)
  and

$$
\texttt{ref\_var\_share} = \min\!\Big(\frac{\sigma_{\mathrm{ref}}^2}{\sigma_{\mathrm{obs}}^2},\ 1\Big),
$$

  the share of the observed variance the Qualisys part alone accounts for. `separable` means
  $\sigma_{\mathrm{ref}} < \sigma_{\mathrm{obs}}$ (both finite), and only then can the JTS-MM part
  be resolved. Otherwise `sigma_jts_corrected` is NaN (not 0, `quality.budget` and
  `budget._separability` both set NaN), the share is 1 and `reason` = "reference noise >=
  observed difference: JTS-MM part not resolvable". The pinned run has such rows for T2, four
  segments with `\numBudgetUnresolvedRowsPTwo` (12) rows, all holds and sync windows
  (`mand_point_1`, `max_point_1`, `max_point_2`, `sync_start`). Views and macros skip these rows
  (a single row prints "--", the figure marks the line with † and draws no JTS-MM bar).
- `marking_holds`: per participant and hold the marking error $\lVert e_n\rVert$, the CT
  orientation disagreement $\vartheta$ and the tip error it predicts, and whether the hold's CT
  labels were swapped (share of relabelled CT frames at least `swap_frac_min` = 0.5).
- `marking_causes`: per participant the marking frame errors next to their candidate causes,
  the median over the jaw's holds of $\vartheta$ and of the predicted tip error, the lever
  $\mathrm{median}(\text{predicted tip}/\vartheta)$ (`ref_landmarks:hold_attribution`), the
  Qualisys head cluster geometry (smallest triangle height, $s_2/s_1$ near 0 = nearly
  collinear, `ref_quality:marker_geometry`), label-swapped holds per jaw and
  $\sigma_{\mathrm{ref}}$ of the teeth.
- `marking_gap`: each of those quantities for the participant with the smaller and the one with
  the larger maxillary frame error, their difference and ratio (`pid_smaller` / `pid_larger`,
  `value_*`, `larger_minus_smaller`, `larger_over_smaller`), descriptive, without ranking.
- The addendum in the change log (2026-10-30, before reporting): the per-hold CT orientation
  does not explain T2's larger maxillary frame error. What differs for T2 is the nearly collinear
  Qualisys head cluster, the label-swapped holds and the teeth $\sigma_{\mathrm{ref}}$, and T2's
  motion budget was then dominated by the Qualisys part (the shares of the pinned snapshot
  follow below).

In the movement tasks the observed incisor difference is `\numBudgetObsIncisorTasksPOne` /
`\numBudgetObsIncisorTasksPTwo` (2.06 / 2.35 mm), the Qualisys share
`\numBudgetShareIncisorTasksPOne` / `\numBudgetShareIncisorTasksPTwo` (2 / 30 %) and the JTS-MM
part `\numBudgetJtsIncisorTasksPOne` / `\numBudgetJtsIncisorTasksPTwo` (2.05 / 1.98 mm) (median
over the tasks). The budget is adequate in T1, not in T2, where §5.4 explains why the Qualisys
share is overstated.

- **Parameters:** `stages.ref_budget`: `adequacy_ratio` = 3.0, `swap_frac_min` = 0.5,
  `head_body` = `HP`.
- **Code:** `validation/budget.py:error_budget`, `_share`, `_separability`, `marking_holds`,
  `marking_causes`, `marking_gap`, `run_ref_budget`.

### EMG side check against Delsys

Stage `ref_emg_side`, `validation/emg_side.py` (digastric side check, VD23), descriptive, read
from the stored `ref_emg` arrays only. Per participant, profile (task, and side of the movement
in `left_right`) and muscle pair (`pairs`: masseter, temporalis, digastric), with $\bar y^J_a$ and
$\bar y^D_b$ the ensemble-mean cycle profiles (% of each system's own maximum, cycles with a
masked point dropped as in §8a, at least `min_cycles` = 2 cycles per system and side) of JTS-MM
side $a$ and Delsys side $b$, the four shape correlations
$r(a, b) = \mathrm{Pearson}(\bar y^J_a, \bar y^D_b)$, $a, b \in \{R, L\}$, and the side index

$$
\mathrm{SI} = \tfrac12\big[r(R,R) + r(L,L) - r(R,L) - r(L,R)\big] \in [-2, 2],
$$

+2 the sides as in the code, −2 swapped, about 0 not identifiable. Only tasks in which the two
sides act differently are informative (`side_tasks`: `left_right`, column `side_informative`).
Table `side_check` (columns `n_jtsmm_*`, `n_delsys_*`, `r_rr`, `r_ll`, `r_rl`, `r_lr`,
`side_index`, `reason`).

The sides are confirmed where the data can tell them apart, and never clearly swapped (left_right,
side index for the left / right side of the movement): T1 temporalis
`\numSideIndexTemporalisLeftPOne` / `\numSideIndexTemporalisRightPOne` (1.60 / 1.63), T2 masseter
`\numSideIndexMasseterLeftPTwo` / `\numSideIndexMasseterRightPTwo` (1.71 / 1.67), T2 temporalis
`\numSideIndexTemporalisLeftPTwo` / `\numSideIndexTemporalisRightPTwo` (0.66 / 0.73). T1
masseter is not identifiable (`\numSideIndexMasseterLeftPOne` / `\numSideIndexMasseterRightPOne` (−0.09 / 0.02), both sides co-activate in that participant's left_right task), so its side rests
on T2 and on the Delsys comparison (corrected 2026-11-02). The digastrics co-activate (index near
0), so the data cannot verify their side. The cable-label check on the hardware (the authors,
2026-11-03) confirmed the closers and found the digastrics swapped: CH3 is the right, CH4 the
left digastric (an03 §1, digastric sides, EV12). The code and the readers were corrected the
same day. Before, the digastric values of `ref_emg_side` and of the JTS-MM to Delsys digastric
pairing were computed with the swapped names.

- **Parameters:** `stages.ref_emg_side`: `pairs` = [masseter, temporalis, digastric],
  `min_cycles` = 2, `side_tasks` = [left_right].
- **Code:** `validation/emg_side.py:side_index`, `side_check`, `run_ref_emg_side`.

## 11d. Integration of the earlier evaluation of the recording system

§11e–§11h port the earlier evaluation of the recording system after a review of each method,
recomputed with the project's code (injected faults, VD26, calibration repeatability, VD27, and one
camera, VD28). The dataset counterpart is the acquisition quality (X11) of
[an20](an20_acquisition_quality.md), integrated under the work-plan entry J14. Every check
against the original evaluation scripts is listed per section. The letters 11c and 11g are not
used, so the section numbers cited in the papers and the other pages stay valid.

### 11e. Frame-trigger association under injected faults

Stages `ref_assoc`, `ref_assoc_cohort`, code `validation/assoc_faults.py`.

- **What.** The recorded camera and trigger streams of the comparison take and of the dataset
  take of each participant, replayed in host arrival order (trigger events 2 ms after their edge, <!-- num-ok: method parameter (fault levels, replay timing) -->
  frames 40 ms after their trigger) through the recorder's own <!-- num-ok: method parameter (fault levels, replay timing) -->
  `jtsmm.sync.clock_align.ClockAligner` (unchanged since the recordings), with injected faults:
  extra single camera drops (0–50 %), ten bursts of 1–60 dropped frames per camera, lost <!-- num-ok: method parameter (fault levels, replay timing) -->
  trigger events (0–10 %), Gaussian jitter on the trigger time (SD 0–4 ms) and on the sensor <!-- num-ok: method parameter (fault levels, replay timing) -->
  time stamps (SD 0–6 ms), late trigger events (0–500 ms plus an exponential share). Ten seeds <!-- num-ok: method parameter (fault levels, replay timing) -->
  per level and take. The first frame of each camera is anchored to its recorded trigger (the
  start-up anchoring is not under test). Each delivered frame is correct, on a wrong trigger,
  or unassigned.
- **Checks.** Without faults the replay reproduces the recorded assignment of every frame
  (`\numFaultCleanCorrect` (100 %)). Without the cadence step `\numFaultCadenceOffWrong` (100 %)
  of cam0's frames go to a wrong trigger (cam0 delivers two frames at the
  start of a take and then none for about 20 periods, before the map of the timestamps holds the
  four frames it needs, so its third frame gets the next trigger and the rest of the take stays
  shifted), as in the earlier evaluation. Synthetic streams in `tests/test_r8_j14_acquisition.py`.
- **Result** (`\numFaultTakes` (4) takes, `\numFaultSeeds` (10) seeds). No wrong assignment with
  up to `\numFaultDropTol` (50 %) extra drops, `\numFaultLossTol` (10 %) lost trigger events
  (their frames stay unassigned, by design) or trigger events `\numFaultDelayTol` (500 ms) late.
  Bursts up to `\numFaultBurstTol` (20) frames are tolerated. From `\numFaultBurstFail` (29)
  frames on (the gap reaches the 30 periods the cadence step bridges) `\numFaultBurstWrong` (86 %) of the frames go to a wrong trigger on average and the offset persists. Jitter is
  tolerated up to SD `\numFaultTrigJitTol` (2.0 ms) on the trigger time and `\numFaultSensJitTol` (1 ms) on the sensor time stamps. All limits are far above the recorded conditions (longest
  burst 4 frames, an20, trigger period jitter a few µs).
- **Against the earlier evaluation** (other takes). Same limits for drops, lost and late events,
  bursts (at most 20 tolerated) and sensor jitter (1 ms). The trigger-jitter limit was 0.5 ms <!-- num-ok: comparison with the earlier evaluation, verification record -->
  there (single runs at 1 ms failed), so this limit depends on the take: quote it as "at least <!-- num-ok: comparison with the earlier evaluation, verification record -->
  0.5 ms, up to 2 ms in the comparison participants' takes". <!-- num-ok: value of the earlier evaluation, verification record -->
- **Also stored** (`ref_assoc:cameras`, `lag`): the acquisition quality of both takes. Drop rates
  of the comparison takes 3.23 / 2.82 % (T1) and 3.36 / 3.03 % (T2), as in the earlier <!-- num-ok: verification record (equal to the earlier evaluation) -->
  evaluation. IMU-to-camera lag of the jaw IMU (|ω|, exposure centre) `\numImuCamLagPOne` /
  `\numImuCamLagPTwo` (3.4 / 4.9 ms). The lag of the fusion calibration (`\numImuOptLagPOne` /
  `\numImuOptLagPTwo` (5.2 / 2.7 ms), orientation, both IMUs pooled, median over the held-out
  tasks) is a different estimator, in which the head IMU, which barely rotates, pulls the pooled
  value. For the system's IMU latency quote the |ω| lag.

### 11f. Calibration repeatability

Stage `ref_cal_repeat`, code `validation/calrepeat.py`, a side note.

- **What.** Ten consecutive pivot calibrations (19–20 poses each) and ten hand-eye calibrations
  of both IMU mountings, refitted by pivot least squares and
  `jtsmm.imu.mounting.fit_session_slot` (Park–Martin).
- **Result.** Tip SD over the runs `\numTipRepeatSd` (0.97 mm) (3-D), largest deviation from the
  mean tip `\numTipRepeatMax` (1.6 mm). Pivot residual `\numTipRepeatRmsMin` (1.6 mm) to
  `\numTipRepeatRmsMax` (2.2 mm) per run, rising with the tool's tilt (Spearman `\numTipTiltRho` (0.32)), from oblique views of the markers amplified by the 229-mm lever to the tip. IMU <!-- num-ok: tool geometry, hardware definition -->
  mountings: RMS deviation from the mean `\numMountRepeatJaw` (0.9°) (jaw) and
  `\numMountRepeatHead` (0.8°) (head), largest `\numMountRepeatJawMax` (1.2°) /
  `\numMountRepeatHeadMax` (1.1°).
- **Against the earlier evaluation.** Pivot identical (it used the same fit). IMU 0.82 / 0.80° <!-- num-ok: value of the earlier evaluation, verification record -->
  there, from the runs' stored fits. Refitted with today's fit code (revised since those runs)
  single runs move by up to 0.6°, and the spread is 0.86 / 0.77°. <!-- num-ok: values of the earlier evaluation, verification record -->

### 11h. Single camera against stereo, the ladder scale error

Stage `ref_trueness`, a side note.

- **What.** The ladder and 30-s takes of §8b also with single-camera PnP of cam0 (slots from the
  triangulated plateaus of the same frames; `pnp_trueness`, `pnp_precision`), and for all
  systems the scale error of the free-scale fit with its CI, relative to Qualisys on the same
  ladder, and its share of the squared residual to the metric line (`ref_trueness:scale`).
- **Result.** Residual to the metric line: single camera `\numBenchTruenessPnpMin` (1.4 mm) to
  `\numBenchTruenessPnpMax` (2.8 mm), stereo `\numBenchTruenessTriMin` (0.35 mm) to
  `\numBenchTruenessTriMax` (0.79 mm). 30-s precision along the camera axis at far range
  `\numBenchPrecPnpFarZ` (1.3 mm) with one camera against `\numBenchPrecTriFarZ` (0.10 mm) with
  stereo. The stereo scale error relative to Qualisys is `\numBenchScaleTriMin` (−1.5 %) to
  `\numBenchScaleTriMax` (−0.7 %) and explains `\numBenchScaleShareMin` (65 %) to
  `\numBenchScaleShareMax` (99 %) of the squared stereo residual. Without it at most
  `\numBenchNoScaleTriMax` (0.35 mm) remain, close to Qualisys. Distances are measured
  systematically short by about 0.7 % (a baseline calibration effect, 0.3 mm over a 40-mm <!-- num-ok: derived: 0.7 % of a 40-mm opening -->
  opening).
- **Against the earlier evaluation.** Stereo and PnP precision and the scale errors equal its
  values, PnP trueness 1.35–2.84 mm (earlier evaluation 1.36–2.82 mm). <!-- num-ok: values of the earlier evaluation, verification record -->

## 11i. Arrays, tags, head cluster, hinge floor and wording

Post hoc and descriptive, first run on v15 (2026-11-13) without a re-run of the pipeline, by the
audit scripts `scripts/audit_recompute/vd29_array_noise.py`, `vd30_tag_viewing.py`,
`vd31_head_cluster.py`, `vd32_hinge_floor.py` (outputs in `<store>/audit/`, derived tables
`array_noise`, `tag_viewing`, `head_cluster`, `hinge_floor`). The definitions and the two
amendments of the first two are in the change log. Every script reproduces the stored stage
values it starts from (refit poses with the tracker's trimmed Kabsch to 0.001° / 0.001 mm, the <!-- num-ok: reproduction tolerance -->
own-frame points, the bench SDs, the hinge residuals and `sigma_ref` exactly, the held-out
head-plate RMS to 1e-14°). <!-- num-ok: reproduction tolerance -->

- **Lever arms and pose noise (VD29).** Lever arms of the arrays and their pose noise on three
  scales: Monte Carlo from the corner residual (not a noise estimate, bench ratio k
  `\numBenchKTheta`), bench-calibrated (lower) and rest jitter (upper). $\sigma_p$ at the incisor
  `\numSigmaPIncisorBenchPOne`–`\numSigmaPIncisorRestPOne` mm (T1) and
  `\numSigmaPIncisorBenchPTwo`–`\numSigmaPIncisorRestPTwo` mm (T2), head-array share
  `\numCraShareIncisorRestPOne` / `\numCraShareIncisorRestPTwo`, tag-model corner offsets up to
  `\numTagCornerOffsetMaxMtaPOne` mm.
- **Viewing geometry of the tags (VD30).** Head tags at `\numTagIncidenceHpPOne` /
  `\numTagIncidenceHpPTwo`° incidence against `\numTagIncidenceMpPOne` /
  `\numTagIncidenceMpPTwo`° for the jaw tags. Rule verdict "not supported" ((iii) not evaluable,
  confounded with the image size).
- **Qualisys head cluster** (§3.8).
- **Hinge noise floor on Qualisys (VD32).** The Qualisys best-fit residual lies above its P99
  floor in T1 only (`\numHingeFloorFitRatioPOne` / `\numHingeFloorFitRatioPTwo`), the condyle
  axis in both (`\numHingeFloorTmjRatioPOne` / `\numHingeFloorTmjRatioPTwo`).
- **Qualisys and Delsys by name (VD33).** Labels, titles and captions of the systems export name
  the comparison systems (Qualisys, Delsys) instead of "reference", say "difference" instead of
  "error" for a measured disagreement between the systems, and write the Qualisys part of the
  uncertainty as σ_Q (the code and the stored columns keep `sigma_ref`). "Error" stays where a
  true value is known (the bench step and scale error, the sEMG front end against its test
  input), in statistical terms (standard error, error budget, RMSE as a metric name) and in
  identifiers (view ids, labels, macro names). "Reference" stays where it means something else
  (the EMG normalization reference, the clock's reference time, a reference pose, a reference
  electrode). Text that is not rendered (descriptions in the catalog, the texts of the numbers
  files) was left as it was, and no string of the conference export changed.

## 11j. Rest against motion and task-matched effect ratios

Rest against motion (VD43), added post hoc in the review rounds of the Sensors paper
(2026-11-27 / 2026-11-30). Descriptive, from the stored tables and arrays of the pinned run, no
stage change (`viz/derived_systems.py`).

**`derived:rest_motion`, per participant.**
- `inc_rest`, `inc_move`, `inc_ratio` and `rot_*`: the bias-removed RMS difference to Qualisys,
  $\sqrt{\sum_a \operatorname{Var}(d_a)}$ over the axes $a$ of the incisor difference
  $\mathbf d = \mathbf p_S - \mathbf p_Q$ (each system in its own frames), or of the difference of
  the rotation vectors, in the rest phase and over the pooled frames of the five movement tasks
  (`ref_kinematics:segments`, gated rows), and their ratio, `\numMotionRestRatioIncisorPOne` /
  `\numMotionRestRatioIncisorPTwo` (1.25 / 1.46) for the incisor. The dataset study cites the
  largest of the four ratios as its motion-to-rest factor (addendum to the hinge null with 1000
  simulations, D24).
- `jts_rest_sd3_mm`, `qual_rest_sd3_mm`: the 3-D SD of each system's own incisor
  $\mathbf p_S$, $\mathbf p_Q$ over the rest frames of the budget (phase rest, evaluated, not
  gated), `\numRestIncisorJtsPOne` / `\numRestIncisorJtsPTwo` (1.64 / 1.83 mm) against
  `\numRestIncisorQualisysPOne` / `\numRestIncisorQualisysPTwo` (0.12 / 0.72 mm). Qualisys tells
  how still the jaw was, and JTS-MM holds its own slow and fast pose scatter on top.
- `jts_low_share_pct`: with $\mathbf p_S^{\text{lp}}$ the zero-phase 2nd-order Butterworth
  low-pass of the rest incisor at `REST_SPLIT_HZ` (the pose low-pass of the dataset chain, frames
  in sequence), $100\,\operatorname{Var}(\mathbf p_S^{\text{lp}}) /
  \big(\operatorname{Var}(\mathbf p_S^{\text{lp}}) + \overline{\lVert\mathbf p_S -
  \mathbf p_S^{\text{lp}}\rVert^2}\big)$, `\numRestIncisorLowSharePOne` /
  `\numRestIncisorLowSharePTwo` (86 / 84 %).
- `lag_resid_tasks_ms`: the largest absolute residual lag of the jaw array over the five
  movement tasks (`ref_sync:heldout`, §3.8), `\numClockLagResidTasksPOne` /
  `\numClockLagResidTasksPTwo` (2.0 / 1.7 ms).
- The fused columns (since v21): the slow anterior wander at rest falls from
  `\numRestSlowJtsPOne` / `\numRestSlowJtsPTwo` (1.42 / 1.44 mm) to `\numRestSlowFusedPOne` /
  `\numRestSlowFusedPTwo` (0.90 / 0.80 mm) with the Kalman smoother (Qualisys
  `\numRestSlowQualisysPOne` / `\numRestSlowQualisysPTwo` (0.09 / 0.61 mm)).

**Why it matters.** The pose noise of the arrays from the lever arms (§11i, `pose_jitter`) is a
second-difference estimate, so it returns only the part of the noise that is uncorrelated from
frame to frame. The rest-phase difference to Qualisys is about twice that value, and most of the
JTS-MM scatter at rest lies below the cut-off of the dataset chain. The remaining tracking
difference is therefore mostly a slow wander of the optical poses that is present without
movement, carried mostly by the head array (`\numRestHeadSharePOne` / `\numRestHeadSharePTwo` (91 / 92 %) of the slow anterior wander, sources of the slow wander at rest, VD47). The paper
states this instead of "arises during movement".

**`derived:effect_ratio`, per participant and range of motion.** The dataset median
(`requirements:requirements` of the pinned dataset store) over the equivalence margin of the
matching cycle feature (`ref_agreement:features_aligned`): `ratio_median` with the median margin
over the tasks with cycles (the figure `val_errors_vs_effects`, smallest
`\numEffectRatioMedianMin` (2.8)), `ratio_task` with the margin of the matching task alone
(open-close for opening, opening rotation and condyle excursion). The task-matched ratio is the
stricter reading and falls below two where a task has few cycles (the margin widens with
$t_{0.975,\nu}$ at $\nu = 1$).

Recipes: `scripts/audit_recompute/recipes/val_review.py`, `val_agree`, `val_budget_bench`.

## 11k. Other additions and errata

The change log of the validation plan defines each of these, and the
[README of the study](../../experiments/jtsmm_validation/README.md#from-the-paper-to-the-code)
maps them to their code.

- **Stored diagnostics (VD24).** Values once quoted from audit scripts became stage results of
  `ref_diagnostics` (`validation/diagnostics.py`): frame timing and gaps, the mounting
  diagnostics and the IMU dynamic calibration.
- **Observed Qualisys scatter (VD34)** against the Monte Carlo prediction
  (`scripts/audit_recompute/vd34_qualisys_noise.py`), the **tag model from the takes (VD35)**
  (`vd35_tag_model.py`), and the **scaled hinge noise floor (VD36)**, the hinge floor of §11i
  with the marker noise scaled by the observed ratio.
- **Backward IMU stamps (VD37), delivered IMU rate (VD38), seed spread (VD39, 20 seeds), sEMG
  stamp scatter (VD40)** and **one visible seed (VD41)**: every seeded computation draws its own
  stream from the study seed 42.
- **Head tilt against the head IMU (VD45)** (`vd45_head_tilt.py`) and the **pivot calibration in
  both systems (VD46)**, the pivot recording of both systems at once, refitted
  (`scripts/bench/pivot_simultaneous_bench.py`).
- **Tag-line noise term (VD49)**, a Kalman smoother with extra variance along each tag line
  (`vd49_tagline_fusion.py`), not adopted because it removes the wander in neither take.
- **Typed value of the position fusion (EV3)**: a hand-typed value corrected, in-text numbers
  generated from then on. **Order of the MVC recordings (EV5)**: the Delsys MVC recording of T2
  came before the JTS-MM one (wording).

## 12. Views

Paper set: `experiments/jtsmm_validation/paper_systems.yaml`, in metrology order (bench,
synchronisation, (I) point marking, (II) motion with the error budget, fitness for purpose,
(III) EMG, an13). Dashboards: the "System validation" domain of the viewer when it is opened on the
validation study.

| View | Shows |
|---|---|
| `val_sync_overview`, `val_sync_windows`, `val_sync_lag`, `val_sync_ct3d`, `val_sync_residuals` | sync diagnostics (§3) |
| `val_kin_timeseries`, `val_kin_planes`, `val_kin_orient`, `val_kin_3d` | both systems over the take, every segment coloured and labelled (§6) |
| `val_kin_aligned_timeseries` | frames aligned, of equal weight with the own-frame `val_kin_timeseries`: JTS-MM after the leave-one-task-out frame alignment against Qualisys, with position and rotation difference (§6.4) |
| `val_fusion_timeseries`, `val_fusion_dropout`, `val_fusion_segments`, `val_fusion_tau`, `val_fusion_spectrum` | fusion estimators against Qualisys (own frames and aligned), dropout bridging of rotation and incisor (§9) |
| `val_table_segments_aligned_freemotion` | alignment sensitivity, offsets from free motion only (§6.4) |
| `val_kin_waveforms`, `val_kin_agreement` | cycles with SPM bars and equivalence bands, feature bias (§7) |
| `val_robustness`, `val_decomposition` | clock and tip robustness, end-to-end against tracking-only (§6.5) |
| `val_ref_quality`, `val_ref_angle`, `val_error_budget`, `val_availability` | Qualisys data quality per body with the gates, budget, availability (§5–6); `val_table_calibration`: the QTM calibration report |
| `val_tip` | CT tip estimates and decision (§4) |
| `val_marking_accuracy`, `val_marking_frames`, `val_marking_precision`, `val_tip_holds`, `val_table_marking` | point-marking accuracy (§10) |
| `val_emg_profiles`, `val_emg_timing`, `val_emg_mvc`, `val_emg_quality`, `val_emg_delta` | EMG comparison (§8a) |
| `val_trueness`, `val_precision` | bench ladder trueness, precision, drift (§8b) |
| `val_imu_alone`, `val_sampling`, `val_table_filtered` | IMU alone against Qualisys, rate and filter bias with the Qualisys bandwidth, agreement after the dataset chain (§11) |
| `val_fusion_smoothing`, `val_table_imu_lever` | raw optics against a 6-Hz low-pass (the dataset's cut-off, per finite run) against IMU fusion and Qualisys, jitter of the difference; IMU lever arms (§11a) |
| `val_imu_accel`, `val_table_imu_accel` | accelerometer against Qualisys at the IMU site (§11a) |
| `val_camerafree`, `val_table_camerafree` | camera-free estimators against Qualisys next to the optics, non-inferiority, drift (§11b) |
| `val_hinge`, `val_table_hinge` | the dataset's hinge models on both systems, JTS-MM minus Qualisys (§11b) |
| `val_budget`, `val_table_budget`, `val_table_marking_gap` | error budget per participant (Qualisys and JTS-MM part), the marking frame-error gap and its candidate causes (§11b) |
| `val_emg_side`, `val_table_emg_side` | EMG side check of the montage against Delsys, side index per task and muscle pair (§11b) |
| `val_bench`, `val_table_ladder`, `val_setup`, `val_table_methods`, `val_kin_error_ecdf`, `val_digitization`, `val_table_segments_both`, `val_table_features_both`, `val_table_emg_agreement` | bench trueness and precision; setup and clock link; methods table; per-frame difference own against aligned; digitization symmetry; own and aligned agreement side by side; EMG agreement table |
| `val_marking_combined`, `val_motion_agreement`, `val_sync_combined` | condensed paper figures (2026-11-05, `viz/views/validation_condensed.py`): point marking (landmark error, point budget, frame errors), motion agreement (per-frame difference own against aligned, incisor budget, feature bias against the bounds), clock link (lane, CT visibility and edges, start-window speed, residual lag); the source views stay |
| `val_table_integrity`, `val_table_emg_bench`, `val_table_fitness` | recording integrity per take (dropped frames, assignment drift, valid poses; sEMG and IMU sample loss not stored), the sEMG front end on the bench per channel (impedance scale on the bench, B1, and board noise on the bench, B2), fitness for purpose in one table (hinge models, camera-free opening, sampling chain) |
| `val_table_*` | the stored tables (`val_table_emg_<table>` and `val_table_trueness_<table>` for `ref_emg` / `ref_trueness`) |

## See also

- [`experiments/jtsmm_validation/analysis_plan.md`](../../experiments/jtsmm_validation/analysis_plan.md)
  and [`change_log.md`](../../experiments/jtsmm_validation/change_log.md): the frozen plan and
  every deviation, addition and erratum.
- [an02](an02_frames_and_kinematics.md) (frames and hinge fits), [an03](an03_emg_processing.md)
  (EMG chain and montage), [an04](an04_imu_processing.md) (IMU and camera-free estimators),
  [an06](an06_uncertainty_and_validation.md) (uncertainty), [an07](an07_statistics.md)
  (statistics), [an20](an20_acquisition_quality.md) (acquisition quality of the dataset).
- [`docs/optical/04_migration_from_qualisys.md`](../optical/04_migration_from_qualisys.md): what
  the comparison means for replacing Qualisys.
- [Glossary of codes](README.md#glossary-of-codes).

<!-- docs-reviewed: 2026-12-17 -->
