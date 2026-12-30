<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# an04 — IMU processing, wearable opening and camera-free jaw pose

How the dataset study processes the two jaw-system inertial measurement units (IMUs). The
page covers preprocessing, the in-take calibration against the optics, the IMU opening angle
and incisal opening, the IMU signals for timing and decoding, the movement bandwidth, and the
study of tracking the jaw without cameras. For the 13 adults the IMU incisal opening
agrees with the optics within `\numReqImuLoaGeneric` (3.8 mm) with the generic opening model,
the movement bandwidth is `\numReqBandwidth` (8.4 Hz), and without cameras the opening angle
stays within its bound of `\numCfOpenBound` (1.2°) (`\numCfOpenEThreeB` (0.88°) with resets)
while the incisor position exceeds its bound of `\numCfIncBound` (2.0 mm)
(`\numCfIncEFourOwnRot` (4.3 mm) with the own model). The bounds were fixed in the plan
(§7.15). Code lives in
`software/biomech/biomech/imu/`. Symbols are listed in §0.

**Abbreviations.** BCa = bias-corrected and accelerated (bootstrap), CI = confidence interval,
RMS(E) = root mean square (error), SD = standard deviation, MAD = median absolute deviation,
LOSO = leave one subject out, OLS = ordinary least squares, MOVER = method of variance
estimates recovery, RTS = Rauch–Tung–Striebel (smoother), `cra` / `mta` = slot names of the
head array (cranial reference array) and the jaw array (mandibular tracking array). On this page
they name the IMU of the array, elsewhere also its optical pose
([naming table](../README.md#naming-and-the-hardware-stack)).

## At a glance

| Stage | Scope | Code | Parameters |
|---|---|---|---|
| `imu` | participant | `biomech/imu/preprocess.py`, `calibration.py`, `analysis.py`, with `jtsmm.imu.batch`, `jtsmm.imu.tilt`, `jtsmm.imu.mounting` | `stages.imu` in `software/biomech/biomech/etc/biomech.yaml` (`calibration_phase` = `free_motion`, `grid_hz` = 200, `quasi_static_tol` = 0.05, `tau_s` = 1.0, `omega_smooth_s` = 0.02), `stages.qc.imu.gap_s` = 0.05 |
| `stats_imu` | cohort | `biomech/stats/cohort_misc.py:imu_tables` | none |
| `camerafree` | participant | `biomech/imu/camerafree.py` (methods), `biomech/imu/stage_camerafree.py` (stage), `biomech/imu/lever.py` (lever arms), `jtsmm.imu.position.position_kf` | `stages.camerafree` in `experiments/dataset_study/study.yaml` (code defaults `stage_camerafree.DEFAULTS`) |
| `camerafree_cohort` | cohort | `biomech/stats/cohort_camerafree.py` | `stages.camerafree_cohort` (`exclude_generic` = [], `n_boot` = 4000) |
| `imu_dyncal` | participant, after `camerafree` | `biomech/imu/stage_dyncal.py`, `biomech/imu/dyncal.py` (helpers shared with the validation stage `ref_diagnostics`) | hard-coded in `dyncal.DEFAULTS` (§1) |
| `imu_dyncal_cohort` | cohort | `biomech/imu/stage_dyncal.py:transition_test` | `STILL_MIN_S` = 2 s (module constant) |

Frames, θ_y, `T_closed`, the pose low-pass and the opening model are in
[an02](an02_frames_and_kinematics.md), the statistics in [an07](an07_statistics.md). The
validation study's fusion filters, hand-eye mounting before each take (VD14), IMU lever arm
(VD15) and camera-free estimators on the comparison takes (VD20) are in
[an14](an14_system_validation.md) §9, §11a and §11b. Codes in parentheses are explained in the
[glossary](README.md#glossary).

## 0. Notation

Rotations follow ${}^{a}\mathbf R_{b}$, the orientation of frame $b$ in frame $a$, which maps
vectors from $b$ to $a$ (code `R_a_from_b`). Poses ${}^{a}\mathbf T_{b}$ likewise.

| Symbol | Meaning |
|---|---|
| $\mathbf R_{\mathrm{cra}}(t),\ \mathbf R_{\mathrm{mta}}(t)$ | orientation of the head and jaw BNO085 chip in its own IMU world, ${}^{W_{\mathrm{cra}}}\mathbf R_{\mathrm{cra}}$ and ${}^{W_{\mathrm{mta}}}\mathbf R_{\mathrm{mta}}$, from the game rotation vector. Each world has a gravity-aligned $z$ and an arbitrary heading |
| $\mathbf f_{\mathrm{cra}}(t),\ \mathbf f_{\mathrm{mta}}(t)$ | raw accelerometer (specific force, gravity included), chip frame, m/s² |
| $g = 9.80665$ m/s², $\mathbf e_z = (0,0,1)^\top$ | gravity and the world vertical |
| $\mathbf R_z(\psi)$ | rotation by $\psi$ about $\mathbf e_z$. The heading offset $\psi$ turns the jaw IMU's world into the head IMU's world |
| $\mathbf A = {}^{\mathrm{max}}\mathbf R_{\mathrm{cra}}$ | head-IMU mounting composed with the maxillary landmark frame |
| $\mathbf X = {}^{\mathrm{mta}}\mathbf R_{\mathrm{mp}}$ | jaw-IMU mounting on the mandibular plate (mp) |
| $\mathbf M(t) = \mathbf R_{\mathrm{cra}}^\top \mathbf R_z(\psi)\, \mathbf R_{\mathrm{mta}}$ | pure-IMU relative orientation, ${}^{\mathrm{cra}}\mathbf R_{\mathrm{mta}}$ |
| $\mathbf R_{\mathrm{opt}}(t)$ | optical jaw orientation ${}^{\mathrm{max}}\mathbf R_{\mathrm{mp}}$ (kinematics `<phase>__T`, 40 Hz, 6 Hz zero-phase low-pass) |
| $\mathbf T_{\mathrm{closed}}$ | kinematics closed reference pose, the start of an open_close cycle (an02 §4) |
| $\mathbf T_{\mathrm{ref}}$ | camera-free rest reference pose, the optical mean pose over the rest phase (§7.1) |
| $\operatorname{Log}:SO(3)\to\mathbb R^3$, $\operatorname{Exp}$ | rotation vector of a rotation and its inverse (`scipy` `as_rotvec` / `from_rotvec`) |
| $[\mathbf v]_y$ | $y$ component in the maxillary frame |
| $\theta(\mathbf R) = [\operatorname{Log}\mathbf R]_y$ | opening angle (deg) of a rotation relative to the closed pose, θ_y of an02 §3 (a rotation-vector component, not an Euler angle) |
| $\mathcal P(\mathbf S) = \mathbf U\operatorname{diag}(1,1,\det \mathbf U\mathbf V^\top)\mathbf V^\top$ | nearest rotation to $\mathbf S = \mathbf U\boldsymbol\Sigma\mathbf V^\top$ (Frobenius) |
| $\operatorname{cm}\{\mathbf R_i\} = \mathcal P(\sum_i \mathbf R_i)$ | chordal mean of rotations (`camerafree._chordal_mean`) |
| $\mathcal R$ | grid samples of the rest phase |
| $\mathbf p_0$, $\mathbf c_0$ | lower incisor and condyle midpoint at the rest reference pose (maxillary frame, mm) |
| $\boldsymbol\tau(t)$ | condyle-midpoint translation since that pose (maxillary frame, mm) |
| $\mathbf r_{\mathrm{cra}}, \mathbf r_{\mathrm{mta}}$ | lever arms, the IMU site in its plate's optical body frame (mm) |
| $\mathbf s_{\mathrm{cra}}, \mathbf s_{\mathrm{mta},0}$ | IMU sites in the maxillary frame (head, and jaw at the rest reference pose) |
| $\Delta t$ | grid step (5 ms at 200 Hz) |
| $\operatorname{RMS}(x) = \sqrt{\tfrac1n\sum x_k^2}$ | over the finite samples |

## 1. What was recorded

Each BNO085 (jaw `mta`, head `cra`) delivers two streams. The hardware is in
[h04](../hardware/h04_imu_subsystem.md) §6.3.

- **Game rotation vector.** Quaternions $(w,x,y,z)$ of the chip in its IMU world, requested at
  390 Hz and delivered at `\numAcqImuQuatDelivered` (352 Hz) (reports over the time span, median
  over participants and both IMUs), from `\numAcqImuQuatDeliveredMin` to
  `\numAcqImuQuatDeliveredMax` (350 to 399 Hz) over takes and IMUs. There is no magnetometer, so
  the two IMUs have independent headings. Their worlds differ by a rotation $\mathbf R_z(\psi)$
  about the common vertical.
- **Accelerometer with gravity.** Requested at 250 Hz, delivered at `\numAcqImuAccelDelivered` (245 Hz).
- **No gyroscope stream** (h04 §6.3 gives the reason). Angular rates come from differences of
  the quaternions.

### Dynamic calibration

The firmware enables the BNO085 dynamic calibration of accelerometer, gyroscope and
magnetometer with every configuration (`firmware/jtsmm/src/domain/imu_config.c`), and it was on
in every recording. The sensor may then update its gyroscope offset and accelerometer
calibration while it detects stillness, silently (the accuracy flag stays 3). A possible effect
is a step, or a change of the heading drift rate, after still periods. The switch
(`mcu.imu_<slot>.dynamic_calibration`, default on, stored per take in `/meta/mcu_config_json`)
and the rule for new studies are in [cv02 §7](../calibration_validation/cv02_imu_calibration.md).
No biomech code reads it, and the analysis needs no IMU calibration step in either mode.

**Audit** (stored audits, J4.6, stages `imu_dyncal` and `imu_dyncal_cohort`). Does the opening
error step after still periods? The error trace is `open_deg__E2a` − `open_deg__opt` of the
`camerafree` arrays (optical-heading opening minus the low-passed optical angle, §7.4), kept
only at the rest poses that the primary resets step detects (`closed` array, §7.7). The helpers
(`imu/dyncal.py:dyncal_trace`) also serve the validation study, and
`scripts/audit_recompute/imu_dyncal.py` recomputes the audit independently. Parameters are
hard-coded in `dyncal.DEFAULTS`.

- **Still.** Both IMUs turn slower than 2°/s for at least 2 s (geodesic quaternion increments on
  a 100 Hz grid, 0.2 s centred running mean).
- **Steps.** Medians over 0.25 s blocks, changes between blocks at most 1 s apart, robust SD =
  1.4826 MAD of the changes. A step is a change above max(0.25°, 5 robust SD), aligned when it
  falls in a still period or up to 2 s after one. Drift is the OLS slope (deg/min) inside the
  still periods (median of the per-period slopes), outside them and over the whole trace.
- **Transition jump.** For consecutive phases with at least 5 error samples each, the median of
  the first 1 s of the next phase minus that of the last 1 s of the previous one, minus the
  whole-trace drift times the gap (`dyncal.py:phase_jumps`).
- **Test** (`imu_dyncal_cohort:dyncal_transition_test`, read by the `dyncal*` macros). The
  |residual| after at least `STILL_MIN_S` = 2 s of stillness in the gap against the others,
  two-sided Mann–Whitney, descriptive. A participant-level version
  (`derived:dyncal_participants`) uses an exact Wilcoxon signed-rank test. Per-take tables:
  `dyncal_summary`, `dyncal_periods`, `dyncal_transitions`. No stage reads them.

**Results** (run r24, the 13 takes with a jaw IMU).
- **No step aligned with stillness.** No change exceeded its take's step threshold (0.76° to
  4.2°, largest change 0.37° to 2.4°), over 6 to 21 still periods per take (24 to 119 s). In the
  validation takes an audit script found 3 steps for T2, none near a still period,
  a weak check because that trace hardly covers still periods.
- **Transitions.** Median |residual jump| `\numDyncalJumpStill` (0.62°) after at least
  `\numDyncalStillMin` (2 s) of stillness against `\numDyncalJumpOther` (0.31°), over
  `\numDyncalStillN` / `\numDyncalOtherN` (25 / 29) transitions, p `\numDyncalJumpP` (0.06). Per
  participant (`\numDyncalPpN` / `\numDyncalPpRecorded` (12 / 13) with both kinds) the medians are
  `\numDyncalPpStill` vs `\numDyncalPpOther` (0.76° vs 0.35°), p `\numDyncalPpP` (0.18). With one
  mounting for every take (run r17a) the same IMU data gave 0.48° vs 0.34°, p 0.20. <!-- num-ok: values of run r17a, the mounting rule changed after it -->
  A step inside the sensor would show under both mounting rules, so the larger difference comes
  from the mounting by take date, a posture-dependent residual that changes most when movement
  resumes after rest. The per-take fit of §3 removes most mounting error and shows no clear step.
- **Drift.** Outside still periods the opening error drifts by a median 0.06°/min. Inside them
  the slopes (median −0.89°/min, 4 of 13 positive) come from short noise-dominated windows. The
  relative heading $\psi$, re-fitted at the rest poses, drifts by −9.4 to +5.6°/min (median
  −2.6°/min, audit script), and the audit cannot tell how much of that the calibration caused or
  failed to correct. The pure-IMU $\mathbf M(t)$ changes by a median 0.35° to 0.48° per still
  period (rest, idle gaps, landmark holds), micro-motion included.

**What it affects.** Fits per take (§3) absorb it, and the resets restart at every rest pose.
The camera-free steps without resets and the IMU-alone results of the validation study (IMU
alone, VD10, and VD20) carry it together with the ordinary gyroscope-bias drift.

## 2. Preprocessing (`imu/preprocess.py`)

**Accuracy and time stamps.** Samples with accuracy 0 are dropped first, for quaternions and
accelerations separately. `jtsmm.imu.batch.sanitize_stream` then sorts the time stamps
(stable) and drops repeated ones, keeping the first, so every stream is strictly increasing.
Up to `\numAcqImuStampBackQuatMax` (0.63 %) of the orientation intervals of a take step
backwards (median `\numImuNonmonoQuat` (777) per recording and IMU), mostly from the BNO085's own
report timing above 200 Hz. [h05](../hardware/h05_microcontroller_firmware.md) §12.1 gives the
cause and bounds the effect of sorting on the orientation. `calibration.dropped_*` counts both
the accuracy-0 samples and the removed duplicate stamps (raw count minus kept samples).

**Resampling** onto a `grid_hz` = 200 Hz grid per phase, $t_k = t_{\mathrm{start}} + k\cdot
5000\,\mu$s, end exclusive.
- Quaternions are normalized and made sign-continuous ($\mathbf q_i \to -\mathbf q_i$ when
  $\mathbf q_{i-1}\cdot\mathbf q_i < 0$, `quat_prepare`), then interpolated by SLERP between the
  bracketing samples $j, j+1$ (`quat_resample`), with $\operatorname{Log}_q$ the rotation vector
  of a quaternion,
  $$
  \mathbf q(t) = \mathbf q_j \otimes \operatorname{Exp}_q\!\bigl(u\,\operatorname{Log}_q(\mathbf q_j^{*}\otimes\mathbf q_{j+1})\bigr),\qquad u = \frac{t - t_j}{t_{j+1}-t_j}.
  $$
- Accelerations are interpolated linearly per axis (`ImuStream.accel_at`).

Both are NaN outside the stream's span and where the bracketing source samples are more than
`stages.qc.imu.gap_s` = 0.05 s apart (`GAP_S` / `GAP_US`, read from the package default of the
same parameter that sets the QC coverage). Rotation matrices come from
`jtsmm.imu.batch.quat_to_matrix` (Hamilton convention).

## 3. One-time in-take calibration (`imu/calibration.py`)

The two game rotation vectors have independent headings, and the IMU mountings were not known
when the dataset was processed. The jaw orientation in the maxillary frame is therefore
modelled from the two IMUs with three unknown constant rotations, fitted per participant
against the optics on one task and tested on all others. This is the model of the agreement of
the inertial with the optical opening (C3a) and of the in-take fit step of §7.3,
$$
{}^{\mathrm{max}}\hat{\mathbf R}_{\mathrm{mp}}(t) = \mathbf A\,\mathbf R_{\mathrm{cra}}(t)^\top\,\mathbf R_z(\psi)\,\mathbf R_{\mathrm{mta}}(t)\,\mathbf X = \mathbf A\,\mathbf M(t)\,\mathbf X ,
$$
with parameters $\mathbf x = (\boldsymbol a, \psi, \boldsymbol\xi)\in\mathbb R^7$,
$\mathbf A = \operatorname{Exp}(\boldsymbol a)$ and $\mathbf X = \operatorname{Exp}(\boldsymbol\xi)$.

**Data.** The `calibration_phase` = `free_motion` task (about 15 s), with the optical
$\mathbf R_{\mathrm{opt}}$ (`<phase>__T` of the kinematics stage) and both quaternions resampled
at the optical frame times. Frames where all three are finite are used (at least 30), evenly
subsampled to at most 800 ($\lfloor\mathrm{linspace}\rfloor$ indices).

**Residual and cost.** Per sample $i$ the rotation vector of the error rotation (rad),
$$
\mathbf r_i(\mathbf x) = \operatorname{Log}\bigl(\hat{\mathbf R}_i(\mathbf x)^\top\mathbf R_{\mathrm{opt},i}\bigr)\in\mathbb R^3,\qquad
\min_{\mathbf x}\ \tfrac12\sum_i\lVert\mathbf r_i(\mathbf x)\rVert^2 ,
$$
reported as `rms_deg` $=\frac{180}{\pi}\sqrt{\frac1n\sum_i\lVert\mathbf r_i\rVert^2}$.

**Starts.**
- $\mathbf X$ from Park–Martin $\mathbf A_{ij}\mathbf X' = \mathbf X'\mathbf B_{ij}$
  (`jtsmm.imu.mounting.park_martin_axxb`) on random sample pairs (declared seed
  `seeds.imu_calibration_fit`, its own stream of the study seed, *Seeds* in [an07](an07_statistics.md)), with optical relative
  rotation $\mathbf A_{ij} = \mathbf R_{\mathrm{opt},i}^\top\mathbf R_{\mathrm{opt},j}$ of at least 3°
  and IMU relative rotation $\mathbf B_{ij} = \mathbf R_{\mathrm{mta},i}^\top\mathbf R_{\mathrm{mta},j}$
  (at most 400 pairs, at least 20). The solution
  $\mathbf X' = \mathcal P\bigl(\sum \operatorname{Log}\mathbf A_{ij}\,\operatorname{Log}\mathbf B_{ij}^\top\bigr) = {}^{\mathrm{mp}}\mathbf R_{\mathrm{mta}}$
  is refused when the IMU rotation axes are nearly collinear, and $\mathbf X = \mathbf X'^\top$.
  Six random rotations are added as further starts for $\mathbf X$.
- Each $\mathbf X$ start is combined with $\psi\in\{0, 45, \dots, 315\}°$, and $\mathbf A$ starts
  at the chordal mean (`Rotation.mean`) of $\mathbf R_{\mathrm{opt},i}\,(\mathbf M_i(\psi)\mathbf X)^\top$.

**Refinement.** The 4 starts with the lowest mean squared residual are refined by
Levenberg–Marquardt (`scipy.optimize.least_squares(method="lm")`), and the lowest final cost
wins (`init` = `park_martin` or `random`). $\mathbf A$ and $\psi$ are separable only when the
head rotates. The prediction needs only their product.

**Drift** (`calibration.drift_quat_deg_per_min`). The OLS slope × 60 of
$\theta_{\mathrm{quat}}(t)-\theta_{\mathrm{opt}}(t)$ (§4) against time (s), over all finite grid
samples of all experiment phases pooled, the calibration phase included (`numpy.polyfit`,
degree 1, more than 10 samples).

**Stored.** Table `imu:calibration` (`rms_deg`, `n`, `init`, `psi_deg`, `X_rv{x,y,z}_deg`,
`A_rv{x,y,z}_deg`, `dropped_*`, `drift_quat_deg_per_min`). Code: `calibration.py:fit`,
`_residual`, `_park_martin_X`, and `analysis.py:analyse`.

## 4. Opening-angle estimators (about $+y$ of the maxillary frame, against the optical closed pose)

All three estimators are relative to $\mathbf T_{\mathrm{closed}}$ (an02 §4, with rotation
$\mathbf R_{\mathrm{closed}}$) and use the opening angle $\theta$ of an02 §3. Code:
`analysis.py:phase_signals`.

| Estimator | Definition | Character |
|---|---|---|
| `quat` | $\theta_{\mathrm{quat}}(t) = \bigl[\operatorname{Log}(\hat{\mathbf R}(t)\,\mathbf R_{\mathrm{closed}}^\top)\bigr]_y$ with the calibrated prediction $\hat{\mathbf R}$ of §3 | smooth, drift 0.1 to 1.0 °/min in absolute value (run r24, −1.00 to +0.61 °/min) |
| `tilt` | gravity seen by both IMUs, $\mathbf g_h = \mathbf A\,\hat{\mathbf f}_{\mathrm{cra}}$ and $\mathbf g_m = \mathbf R_{\mathrm{closed}}\mathbf X^\top\hat{\mathbf f}_{\mathrm{mta}}$ with $\hat{\mathbf f} = \mathbf f/\lVert\mathbf f\rVert$, $\theta_{\mathrm{tilt}} = -\angle_y(\mathbf g_h\to\mathbf g_m)$ | free of heading and drift, meaningful only while both IMUs are quasi-static |
| `comp` | complementary fusion, increments of `quat` and level of `tilt` ($\tau$ = `tau_s` = 1 s) | causal |

- **Signed angle about $y$** (`jtsmm.imu.tilt.signed_angle_about`). Both vectors are projected
  onto the plane normal to $\mathbf e_y$, $\mathbf u_\perp = \mathbf u - (\mathbf u\cdot\mathbf e_y)\mathbf e_y$,
  and $\angle_y(\mathbf a\to\mathbf b) = \operatorname{atan2}\bigl((\mathbf a_\perp\times\mathbf b_\perp)\cdot\mathbf e_y,\ \mathbf a_\perp\cdot\mathbf b_\perp\bigr)$.
  A body rotation by $+\theta$ turns the gravity it sees by $-\theta$, hence the sign.
- **Quasi-static** (`jtsmm.imu.tilt.quasi_static`, stored per sample as `quasi_static`).
  $\bigl\lvert\lVert\mathbf f\rVert - g\bigr\rvert \le$ `quasi_static_tol`$\cdot g$ (0.05) for both IMUs.
- **`comp`** (`jtsmm.imu.tilt.complementary`). It starts at $\theta_{\mathrm{tilt}}[k_0]$, with
  $k_0$ the first sample where $\theta_{\mathrm{quat}}$ is finite and the tilt is valid, then
  $$
  \theta[k] = \begin{cases}\alpha\,(\theta[k-1] + \Delta\theta_{\mathrm{quat}}[k]) + (1-\alpha)\,\theta_{\mathrm{tilt}}[k], & \text{quasi-static},\\ \theta[k-1] + \Delta\theta_{\mathrm{quat}}[k], & \text{otherwise},\end{cases}\qquad \alpha = \frac{\tau}{\tau + \Delta t},
  $$
  with $\Delta\theta_{\mathrm{quat}}[k] = 0$ when either neighbour is NaN.
- **Optical reference $\theta_{\mathrm{opt}}$.** The kinematics `<phase>__theta_deg` ($\theta$
  against $\mathbf T_{\mathrm{closed}}$), linearly interpolated onto the grid. It is NaN where the
  bracketing optical frames are more than 2.5 median optical frame intervals apart
  (`_optical_gap_us`, 62.5 ms at 40 Hz).

**Agreement** (`imu:agreement`, per experiment phase, `is_calibration` marks `free_motion`).
- `rmse_<est>_deg` $=\operatorname{RMS}(\theta_{\mathrm{est}}-\theta_{\mathrm{opt}})$ and
  `bias_<est>_deg`, the mean of the same difference, over the samples where both are finite
  (`agreement`). For `tilt` only the quasi-static samples count.
- `quasi_static_frac`.
- `lag_ms`, the lag $L^\ast$ of $\theta_{\mathrm{quat}}$ behind $\theta_{\mathrm{opt}}$ (> 0 = IMU
  late) at the maximum of the uncentred normalized cross-correlation of their derivatives
  $a = \dot\theta_{\mathrm{opt}}$ and $b = \dot\theta_{\mathrm{quat}}$,
  $$
  c(L) = \frac{\sum_i a_i\,b_{i+L}}{\sqrt{\sum_i a_i^2\,\sum_i b_{i+L}^2}},\qquad \lvert L\rvert\,\Delta t \le 100\ \mathrm{ms}.
  $$
  Each sum runs over the pairs where both are finite (at least 50 pairs per lag and 50 common
  samples, else NaN). The derivatives are taken per gap-free segment (`timebase.gradient`, NaN
  stays NaN). Code: `_lag_ms`, `timing.coupling.lagged_corr` and `peak_lag`.
- The cohort (`stats_imu.imu_agreement_cohort`, `cohort_misc.imu_tables`) leaves out the
  calibration phase. Per task and estimator it gives the median RMSE over participants with its
  95 % BCa CI (`stats.core.describe`, an07), `rms_deg` and `drift_quat_deg_per_min` likewise,
  and `lag_ms` pooled over all test phases.

**Cycle values** (`imu:cycles`), per `ok` kinematics cycle of the phase with at least 10 grid
samples in $[t_{\mathrm{start}}, t_{\mathrm{end}}]$.
- $\theta_{\mathrm{peak}} = \max_t\bigl(x(t) - x(t_{\mathrm{start}})\bigr)$ for $\theta_{\mathrm{opt}}$
  and each estimator (`theta_peak_<est>_deg`). For `tilt`, $x - x(t_{\mathrm{start}})$ is masked to
  the quasi-static samples, while the start value itself is taken unmasked.
- `rmse_cycle_<est>_deg` $=\operatorname{RMS}\bigl[(x - x_{\mathrm{start}}) - (\theta_{\mathrm{opt}} - \theta_{\mathrm{opt,start}})\bigr]$,
  and `opening_opt_mm`, the kinematics cycle's `opening_mm`.

## 4a. IMU opening model and the agreement of the inertial with the optical opening

The wearable outcome is incisal opening in mm. Each cycle's IMU peak angle is converted to
opening with the participant's optical rotation-to-opening coupling and compared with the
optical opening of the same cycle, the agreement of the inertial with the optical opening (C3a).

**Coupling model** (kinematics `opening_model`, an02 §6, `kinematics/analysis.py:_opening_fit`).
OLS without intercept over all finite frames of the participant's `ok` open_close opening
halves, with $\theta$ and opening ($-\Delta z$ of the incisor) relative to each cycle start,
$$
\widehat{O}(\theta) = a_1\,\theta + a_2\,\theta^2,\qquad (a_1,a_2) = \arg\min\sum_k\bigl(O_k - a_1\theta_k - a_2\theta_k^2\bigr)^2 .
$$
It is applied to $\theta_{\mathrm{peak}}$ of each IMU cycle (§4) in three ways.
- **Own opening model out of sample** (D26, `opening_subject_<est>_mm`,
  `analysis.py:own_model_openings`, all estimators). A cycle whose frames entered the fit gets the
  leave-one-cycle-out coefficients (`kinematics:opening_model_loco`, NaN when the other cycles hold
  fewer than 10 frames), every other cycle the full model.
- **Own opening model in sample** (`opening_subject_insample_<est>_mm`), a sensitivity.
- **Generic opening model, leave one subject out** (`opening_loso_<est>_mm`, `quat` and `comp`,
  `stats_imu:imu_opening_cycles`). For participant $i$ the coefficients
  $\bar a_m^{(-i)} = \frac{1}{N-1}\sum_{j\ne i} a_{m,j}$ average every other participant with
  optics (`loso_n_others`). This is the pre-specified outcome, reported first.

**Agreement** (`stats_imu:imu_opening_ba`, `cohort_misc.imu_tables`), per task (open_close,
chewing), estimator (`quat`, `comp`) and model (`loso`, `subject`, `subject_insample`), with
$d = \widehat O - O_{\mathrm{opt}}$ per cycle. Repeated-measures Bland–Altman
(`stats.core.bland_altman_rm`, an07) gives the bias $\mu$, $s^2 = s_b^2 + s_w^2$ and the limits
$\mu \pm 1.96\,s$ with participant-cluster bootstrap CIs. The user-facing error is the larger
absolute limit $\lvert\mu\rvert + 1.96s$ (`max_abs_loa`) with its MOVER 95 % CI
(`max_abs_loa_ci_lo/hi`, an07). The cluster-bootstrap percentile CI (`max_abs_loa_boot_ci_*`) is
kept for comparison and under-covers with 13 clusters. `subject_bias_sd` and
`subject_abs_bias_median` describe the per-participant mean differences.

**Requirement rows** (`stats/requirements.py:_imu_loa_rows`, open_close, `quat`):
`imu_opening_loa_loso_mm`, `imu_opening_loa_subject_mm` (in-sample value in the note) and
`imu_angle_rmse_deg` (median RMSE with BCa CI). Results (run r24a, the 13 adults, all with IMU,
`\numImuOpeningCycles` (126) open-close cycles):
- generic opening model `\numReqImuLoaGeneric` (3.8 mm), MOVER upper bound `\numReqImuLoaGenericUpper` (6.3 mm),
- own opening model `\numReqImuLoaOwn` (3.1 mm), upper bound `\numReqImuLoaOwnUpper` (4.3 mm),
- angle RMSE `\numReqImuRmse` (0.8°) [0.5, 1.2].

With the participant recorded outside the protocol also in the generic training set (run r24,
excluded from the reporting population, D35) the generic limit is `\numReqImuLoaGenericAll` (3.92 mm),
and the other two values are equal.

## 5. Signals for timing and decoding

- **ω** (`<phase>__omega_dps`). `timebase.gradient` of $\theta_{\mathrm{quat}}$ (`numpy.gradient`
  per finite run), then a centred moving mean of `odd_window`(`omega_smooth_s`, `grid_hz`) = 5
  samples (25 ms, `uniform_filter1d`, `mode="nearest"`, shorter runs use their largest odd
  length). Resampling, differences and the odd, symmetric mean are all zero-phase, as the lead
  requires (an02 §1). Only `comp` is causal, and it does not enter the lead.
- **Opening angle $\theta_{\mathrm{quat}}$** (`<phase>__theta_quat`, §4), the calibrated
  jaw-in-head rotation in which head rotation cancels. ω and α are its derivatives.
- **Acceleration magnitude** (`<phase>__acc_rel_ms2`). Gravity is removed per IMU in its own
  world with its own game rotation vector, $\mathbf a^{\mathrm{lin}} = \mathbf R\,\mathbf f - g\,\mathbf e_z$,
  and the jaw value is turned into the head IMU's world with $\psi$ of §3,
  $\lVert\mathbf R_z(\psi)\,\mathbf a^{\mathrm{lin}}_{\mathrm{mta}} - \mathbf a^{\mathrm{lin}}_{\mathrm{cra}}\rVert$.
  It is unsigned and unfiltered, without lever-arm or rotation (centripetal, tangential)
  correction. A tilt error $\delta$ of either IMU leaks $g\sin\delta$ (about 0.17 m/s² per
  degree), which is why it can fire early as a mechanical onset (an05 §2).
  [s05](../software/s05_imu_processing.md) §3.1 compares the orientations used to remove gravity.
- **Signed angular acceleration α** (`timing/lead.py:alpha_signal`, computed in the `timing`
  stage). $\theta_{\mathrm{quat}}$ through a zero-phase 4th-order Butterworth low-pass at
  `stages.timing.c2e.alpha_cutoff_hz` = 15 Hz (10 and 20 Hz as sensitivity) per finite segment
  (segments not longer than the padding, 3·(2·n_sections + 1) samples, stay NaN), then the
  gap-aware second derivative, deg/s², > 0 = accelerating the opening. Its rest noise is 3 SD over
  the `rest` phase. Only the post hoc family on the order of muscle and motion events uses it
  (an05 §3.3), never the pre-specified t_mech.
- **Decoding inputs** (an05 §5) need no calibration, the body-frame angular velocity by backward
  differences and the gravity-free acceleration of both IMUs.

## 6. Movement bandwidth (exploratory)

The frequency content and movement bandwidth (X1) say how fast a controller must follow the
jaw. The IMU is used because the optical poses are low-passed at 6 Hz. `imu:bandwidth`
(`analysis.py:movement_bandwidth`, `spectral.py`) gives, per experiment phase (`rest` and
`free_motion` included, at least 4 s of finite samples), the frequencies below which 50, 95 and
99 % of the power of ω (§5) lie (`f50_hz`, `f95_hz`, `f99_hz`).
- **PSD** (`welch_masked`). 4 s Hann segments ($L$ = 800 samples, $\Delta f$ = 0.25 Hz), 50 %
  overlap, mean removed per segment, one-sided density
  $P(f) = \frac{2\,\lvert\mathcal F\{(x - \bar x)\,w\}(f)\rvert^2}{f_s\sum w^2}$, averaged over the
  segments without NaN (`n_windows`).
- **Quantiles** (`power_quantiles`), over bins $f \ge 0.05$ Hz,
  $f_q = \min\{f_b : \sum_{b'\le b}P_{b'} \ge q\sum_{b'}P_{b'}\}$.
- **Noise check** (movement bandwidth, D12). During motion the IMU spectrum carries
  sensor-specific content at 10 to 30 Hz (tooth-contact transients, sensor fusion) that a
  rest-noise subtraction does not remove (pilot) and that repeated samples or stamp jitter do not
  explain. An independent sensor removes it. The unsmoothed optical angle (`kinematics` array
  `<phase>__theta_raw_deg`, 40 Hz) is differentiated by `numpy.gradient` (more than 8 s of
  frames), and the IMU ω is low-passed against aliasing (zero-phase 4th-order Butterworth at
  16 Hz, `_antialias`) and interpolated onto the same 40 Hz grid (at least 320 samples). The
  magnitude-squared coherence $C(f) = \lvert P_{oi}\rvert^2/(P_{oo}P_{ii})$ and the PSDs
  $P_{\mathrm{imu}}$, $P_{\mathrm{opt}}$ use scipy `coherence` / `welch` (160-sample Hann
  segments, 50 % overlap). With $K = 2\lfloor N/160\rfloor - 1$ segments, unrelated signals give
  $E[C]\approx 1/K$, so
  $$
  C'(f) = \operatorname{clip}\Bigl(\frac{C(f) - 1/K}{1 - 1/K},\,0,\,1\Bigr).
  $$
  The shared power $P_{\mathrm{coh}} = C'\,P_{\mathrm{imu}}$ over $0 < f < 20$ Hz gives
  `f95_coh_hz` and `f99_coh_hz`. `coh_band_hz` is the top of the contiguous run of bins with
  $C' \ge 0.5$ from the lowest bin up (`COHERENCE_MIN`). A phase is `noise_limited` when that band
  is below 2 Hz (`MIN_COHERENT_BAND_HZ`, the angle then does not carry the motion, as in
  protrusion) or no coherence exists. `f95_opt_hz` (optics alone) serves the largest-cycle and
  single-modality sensitivity. Pilot coherence was 0.8 to 0.99 below 3 Hz, 0.3 to 0.9 at 3 to 6 Hz
  and 0.1 to 0.4 above.
- **Requirement** (`stats/requirements.py:bandwidth_per_participant`, `_cap`, design values
  E31). Over the opening tasks (`open_close`, `chewing`, `free_motion`, `BANDWIDTH_TASKS`) that
  are not noise-limited (`coh_band_hz` ≥ 2.0 Hz), each participant's largest `f95_coh_hz`. The
  design value is the Harrell–Davis P95 across participants with the exact one-sided lower 95 %
  order-statistic bound (an07 §13). Result (run r24a): `\numReqBandwidth` (8.4 Hz), lower bound
  `\numReqBandwidthLower` (5.2 Hz), largest participant `\numReqBandwidthMax` (9.2 Hz). The
  variants `imu_only`, `optics_only`, `min_band_1.5hz` and `min_band_3hz` are in
  `requirements_sensitivity`.
- **Arrays** (per task). `bandwidth__<task>__freq` / `__psd` (Welch PSD of ω up to 50 Hz) and
  `__coh_freq` / `__coh` ($C'$) / `__psd_imu40` ($P_{\mathrm{imu}}$, 40 Hz grid) below 20 Hz.

<a id="7-camera-free-jaw-pose-x5-exploratory-d28-path-2"></a>

## 7. Camera-free jaw pose (exploratory)

What do the cameras contribute once the IMU mountings and the anatomical frame are known? The
study of tracking the jaw without cameras, reported in the ICORR paper, answers with a ladder of
estimators from the optics through IMU rotation with less and less optical input to IMU-only
translation, each scored against the optics. Optics enter only as static calibration (the
hand-eye IMU mountings, the landmark frame ${}^{\mathrm{max}}\mathbf T_{\mathrm{hp}}$ with incisor
and condyles, the optical rest reference pose and, for the optical heading only, the heading
against the optical closed pose), and the translation models train on optical free-motion data.
During the scored tasks only the IMUs are used. All parameters were fixed before any real-data
run and checked only on synthetic data (`biomech.testing.synth_camerafree`,
`software/biomech/tests/test_x5_camerafree_synth.py`). The ICORR paper calls a closed jaw that
the IMUs detect a rest pose, the code calls it closed (`detect_closed`, `closed` array). Its rest
reference pose is $\mathbf T_{\mathrm{ref}}$ of §7.1, not the closed reference pose
$\mathbf T_{\mathrm{closed}}$ of [an02](an02_frames_and_kinematics.md) §4.

| Step (plain name) | Id in the tables | Rotation from | Translation from |
|---|---|---|---|
| optics (reference) | `E0` | optics | optics |
| in-take fit | `E1` | model of §3, fitted on the take's free_motion against the optics | none |
| mountings calibrated once, optical heading | `E2a` | hand-eye $\mathbf A$, $\psi$ from the rest phase against the optical closed pose | none |
| mountings calibrated once, IMU heading | `E2b` | hand-eye $\mathbf A$, $\psi$ from the detected rest poses (no optics) | none |
| resets (from either heading) | `E3a`, `E3b` (`_slerp` offline) | `E2a` / `E2b` reset at every detected rest pose | none |
| condyle hinge | `E4hinge` | primary resets | none (rotation about $\mathbf c_0$) |
| own model, generic model | `E4own`, `E4gen` | primary resets | ridge model from rotation to $\boldsymbol\tau$ (own optics, or other participants) |
| accelerometers | `E5` (`_causal`) | primary resets | double-integrated accelerometers between rest poses |
| accelerometers + own model | `E6` (`_causal`) | primary resets | accelerometers plus own-model pseudo-measurements |
| movement-class model | `E7` | none | not computed (§7.12) |
| error decomposition, task model | `X5b`, `X5c` | §7.13 | §7.13 |

The primary resets step is `primary_e3` = `E3b` (IMU heading, falling back to the optical
heading's $\psi$ when $\psi$ is not identifiable). Hold (causal) is primary, `_slerp` offline.

### 7.1 Grid, reference and inputs (`stage_camerafree.py:run_camerafree`)

- **Grid.** One 200 Hz grid (`grid_hz`) from the first to the last experiment phase, gaps
  included (`phase` = −1). The estimators run over the whole take, scoring is per phase.
- **Rest mask $\mathcal R$.** `rest_mask` = `phase`, the protocol rest phase (code default
  `labels` also requires the optical intent label REST or untracked).
- **Rest reference pose** $\mathbf T_{\mathrm{ref}}$ (`closed_pose`). Chordal mean of the rest
  phase's jaw rotations and mean of its translations (at least 5 frames, else
  $\mathbf T_{\mathrm{closed}}$, angle between them in `cf_summary.closed_vs_tclosed_deg`). Every
  step and the ground truth refer to it, since a reference at the open_close cycle start would
  add a constant offset that is no IMU error.
- **Optics on the grid** (`optical_grid`, per phase).
  $\boldsymbol\rho_{\mathrm{opt}}(t) = \operatorname{Log}(\mathbf R_{\mathrm{opt}}(t)\,\mathbf R_{\mathrm{ref}}^\top)$
  (deg, `se3.rotvec_rel`), the lower incisor $\mathbf p_{\mathrm{opt}}$ and the condyle midpoint
  $\mathbf c_{\mathrm{opt}} = \tfrac12(\mathbf c_L + \mathbf c_R)$, interpolated linearly per
  component and NaN across gaps longer than `max_opt_gap_frames` = 2.5 median frame intervals.
- **Landmarks** (`mp_points`, `landmarks0`). Each mandibular point in the jaw-plate frame is the
  median over all frames of $\mathbf R(t)^\top(\mathbf x(t) - \mathbf t(t))$, then
  $\mathbf p_0 = \mathbf T_{\mathrm{ref}}\,\mathbf p^{\mathrm{mp}}_{\mathrm{inc}}$,
  $\mathbf c_0 = \mathbf T_{\mathrm{ref}}\,\tfrac12(\mathbf c^{\mathrm{mp}}_L + \mathbf c^{\mathrm{mp}}_R)$
  and the scale $s = \lVert\mathbf p_0 - \mathbf c_0\rVert$ (`scale_mm`).
- **Hand-eye mountings** (`mounting`, `mounting_by_pid`). Each take uses the latest hand-eye
  calibration before it, the rule of the validation study (VD14), because the jaw IMU's mount
  changed by about 6° between the last two recording days
  ([change log](../../experiments/dataset_study/change_log.md), entry D37). Takes before the
  last recording day use `imu_mounting_repeat_mean.json` (chordal mean of ten repeated hand-eye
  calibrations before the study), the take of the last day the hand-eye session recorded that
  morning (`mounting_by_pid` in `study.yaml`). `load_handeye`
  reads them through `jtsmm.imu.mounting` (accepted proper rotations only) as
  $\mathbf R_{\mathrm{mount}} = {}^{\mathrm{body}}\mathbf R_{\mathrm{chip}}$, and
  (`camerafree.mounting_prior`)
  $$
  \mathbf A = {}^{\mathrm{max}}\mathbf R_{\mathrm{hp}}\,\mathbf R_{\mathrm{mount,cra}},\qquad \mathbf X = \mathbf R_{\mathrm{mount,mta}}^\top ,
  $$
  with ${}^{\mathrm{max}}\mathbf R_{\mathrm{hp}}$ the rotation of the kinematics `T_max_hp`
  (head plate hp).
- **Lever arms** (accelerometer steps only). `lever` = `param` takes `lever_mm`, estimated from
  the hand-eye session of the last recording day by the IMU lever-arm method (VD15, `imu/lever.py:design`,
  `fit`, an14 §11a) at 6 Hz without bootstrap (`lever` = `session` would fit them in the run,
  `handeye_levers`). In the chip frame,
  $$
  \mathbf f = \mathbf R_{\mathrm{mount}}^\top\,({}^{C}\mathbf R_{b})^\top\bigl(\ddot{\mathbf p}_b + {}^{C}\ddot{\mathbf R}_{b}\,\mathbf r - \mathbf g_C\bigr) + \mathbf b ,
  $$
  with ${}^{C}\mathbf R_{b}$, $\mathbf p_b$ the optical pose of plate body $b$ in the camera frame
  $C$, $\mathbf g_C$ gravity there and $\mathbf b$ an accelerometer bias. OLS over the plate's
  tumbling phase, with $\ddot{\mathbf p}_b$, ${}^{C}\ddot{\mathbf R}_{b}$ from central second
  differences of the 6 Hz zero-phase Butterworth-filtered pose (gap-free runs of at least 1.5 s,
  0.25 s dropped at each end) and the accelerometer filtered alike. Only this fit removes gravity
  with the optical orientation. §5 and §7.10 use each IMU's own orientation
  ([s05](../software/s05_imu_processing.md) §3.1). The IMU sites (`camerafree.jaw_geometry`) are
  $\mathbf s_{\mathrm{cra}} = {}^{\mathrm{max}}\mathbf T_{\mathrm{hp}}\,\mathbf r_{\mathrm{cra}}$ and
  $\mathbf s_{\mathrm{mta},0} = \mathbf T_{\mathrm{ref}}\,\mathbf r_{\mathrm{mta}}$.

### 7.2 Relative formulation (`camerafree.py`, module docstring, `_rel`)

With the model of §3, the jaw rotation since a rest pose with IMU product $\mathbf M_c$ is
$$
\mathbf R(t) = \hat{\mathbf R}(t)\,\hat{\mathbf R}_c^\top = \mathbf A\,\mathbf M(t)\,\mathbf M_c^\top\,\mathbf A^\top ,
$$
so the jaw mounting $\mathbf X$ cancels. An error $\delta$ of $\mathbf A$ only conjugates the
result. The rotation axis tilts, the opening error is at most $\theta(1-\cos\delta)$, and
off-axis components leak about $\theta_{\mathrm{off}}\sin\delta$. An error $\delta$ of $\psi$
cancels while the head keeps the tilt it had at the reference. Head tilt $\varphi$ since then
adds a rotation of about $\delta\sin\varphi$, because $\psi$ turns about the head IMU's world
vertical, which moves with the head. This is why the resets re-fit $\psi$ at every anchor and
why the IMU heading needs head tilt to identify $\psi$.

The IMU rest reference of the mountings-calibrated-once steps (`closed_reference`) is
$\mathbf M_c = \operatorname{cm}\{\mathbf M(t;\psi) : t\in\mathcal R\}$. The opening is
$\theta(t) = [\operatorname{Log}\mathbf R(t)]_y$ (`opening_deg`).

### 7.3 In-take fit

$\mathbf R_{\mathrm{E1}}(t) = \hat{\mathbf R}(t)\,\mathbf R_{\mathrm{ref}}^\top$, with $\hat{\mathbf R}$
the prediction of §3 read back from `imu:calibration` (`_calibration_e1`). It is the upper
reference for IMU-only rotation and the same model as §3.
`cf_summary.e1_vs_c3a_max_deg` is the largest difference of its opening (against
$\mathbf T_{\mathrm{closed}}$) from `imu` `<phase>__theta_quat` on the first phase checked and
should be about 0, and `e1_calibration_rms_deg` = `rms_deg`.

### 7.4 Mountings calibrated once, optical heading (`psi_static`)

$\psi_a$ makes the IMU product at rest match the optical closed pose over the rest samples,
$$
\psi_a = \arg\min_\psi\sum_{t\in\mathcal R}\bigl\lVert\mathbf R_{\mathrm{cra}}^\top\mathbf R_z(\psi)\mathbf R_{\mathrm{mta}} - \mathbf T\bigr\rVert_F^2,\qquad \mathbf T = \mathbf A^\top\mathbf R_{\mathrm{closed}}\mathbf X^\top ,
$$
with $\mathbf R_{\mathrm{closed}}$ the rotation of the kinematics $\mathbf T_{\mathrm{closed}}$ (as the
plan fixed it, not $\mathbf T_{\mathrm{ref}}$). **Closed form** (`_heading_fit`). With
$\mathbf B = \sum_t\mathbf R_{\mathrm{mta}}\mathbf T^\top\mathbf R_{\mathrm{cra}}^\top$,
$\lVert\cdot\rVert_F^2 = \mathrm{const} - 2\operatorname{tr}(\mathbf R_z(\psi)\mathbf B)$ and
$\operatorname{tr}(\mathbf R_z(\psi)\mathbf B) = \cos\psi\,(B_{00}+B_{11}) + \sin\psi\,(B_{01}-B_{10}) + B_{22}$, so
$$
\psi = \operatorname{atan2}\bigl(B_{01}-B_{10},\ B_{00}+B_{11}\bigr).
$$
An error of $\mathbf X$ enters $\psi_a$ through its component about the vertical. Then
$\mathbf M_{c,a} = \operatorname{cm}\{\mathbf M(t;\psi_a)\}_{\mathcal R}$ and
$\mathbf R_{\mathrm{E2a}}(t) = \mathbf A\,\mathbf M(t;\psi_a)\,\mathbf M_{c,a}^\top\mathbf A^\top$
(`relative_rotation`). Stored: `cf_summary.psi_a_deg`.

### 7.5 Mountings calibrated once, IMU heading (`psi_consistency`)

**Idea.** At every rest pose the true $\mathbf M$ is the same. With $\psi$ off by $\delta$ the
rest poses scatter by rotations $\delta$ about each pose's head vertical
$\mathbf v_t = \mathbf R_{\mathrm{cra}}(t)^\top\mathbf e_z$, so $\psi$ minimizes their chordal
scatter. **Cost** (`_consistency_parts`, `_consistency_fit`). $\mathbf R_{\mathrm{cra}}^\top\mathbf R_z(\psi)\mathbf R_{\mathrm{cra}}$
is the rotation by $\psi$ about $\mathbf v_t$ (Rodrigues, $\mathbf K_t = [\mathbf v_t]_\times$), so
with $\mathbf M^0_t = \mathbf R_{\mathrm{cra}}^\top\mathbf R_{\mathrm{mta}}$
$$
\mathbf S(\psi) = \sum_t \mathbf M_t(\psi) = \mathbf S_0 + \sin\psi\,\mathbf S_1 + (1-\cos\psi)\,\mathbf S_2,\quad
\mathbf S_0 = \sum_t\mathbf M^0_t,\ \mathbf S_1 = \sum_t\mathbf K_t\mathbf M^0_t,\ \mathbf S_2 = \sum_t\mathbf K_t^2\mathbf M^0_t ,
$$
$$
J(\psi) = \min_{\bar{\mathbf M}\in SO(3)}\sum_t\lVert\mathbf M_t(\psi) - \bar{\mathbf M}\rVert_F^2 = 6N - 2\,(\sigma_1 + \sigma_2 + d\,\sigma_3)\bigl(\mathbf S(\psi)\bigr),
$$
with $\sigma_i$ the singular values and $d = \operatorname{sign}\det(\mathbf U\mathbf V^\top)$
(`_nuc_so3`). The 1-D search uses a grid with at most 1° spacing and at least 9 points on the
interval, then bounded Brent around the best grid point (`minimize_scalar`, `xatol` = 1e-7).

**Rest poses unknown** (the case in the stage). A wrong $\psi$ turns head tilt into apparent jaw
rotation. So for each $\psi$ on a 10° grid over $[-180°, 180°)$ the detector of §7.6 runs on the
mountings-calibrated-once estimate with that $\psi$ (rest reference $\mathbf M_c(\psi)$) and one
common threshold, the smallest rest-phase P90 over the grid plus 1°. The $\psi$ with the longest
detected rest time is kept. The pose of each detected run is its most closed 0.3 s window
(lowest mean opening, `_core_start`). Two refinements follow. The first fits on these pose
samples (thinned evenly to at most 3000) within $\psi \pm 10°$, re-detects with the plan's own
threshold and takes the poses again. The second fits within $\pm 2°$ and re-detects.

**Identifiability.** The tilt range is the largest angle between two head verticals over the
pose samples, $\max_{s,t}\arccos(\mathbf v_s\cdot\mathbf v_t)$ (verticals thinned to about 600).
$\psi_b$ is used only when this range is at least `PSI_MIN_TILT_RANGE_DEG` =
`\numCfPsiMinTiltDeg` (10°). Otherwise the IMU-heading steps fall back to $\psi_a$
(`flags["psi_b_fallback"]`), which happened for `\numCfPsiFallback` (7) participants against
`\numCfPsiIdent` (6) identifiable ones. The spread is the RMS geodesic angle of the pose samples
about their chordal mean. Stored: `cf_summary.psi_b_deg` (the optimum even when not
identifiable), `psi_b_identifiable`, `psi_b_fallback`, `tilt_range_deg`, `psi_b_spread_deg`.

### 7.6 Rest-pose detection (`detect_closed`, `closed_threshold`, `relative_speed_dps`)

The IMUs detect a rest pose when, for at least 0.3 s, the IMU opening angle stays below the
rest-phase P90 plus 1° and the relative angular speed stays below 5°/s. Parameters
`stages.camerafree.closed` (fixed, `camerafree.CLOSED`): `rest_quantile` = 0.90, `margin_deg` =
1.0, `speed_max_dps` = 5.0, `min_s` = 0.3, `speed_smooth_s` = 0.1.
- **Threshold.** $\theta^\ast = Q_{0.90}\{\theta(t): t\in\mathcal R\} + 1°$ (`numpy.quantile`,
  linear) of the mountings-calibrated-once opening.
- **Relative angular speed.** $\boldsymbol\omega$ of $\mathbf M(t)$ by central differences of its
  quaternion $\mathbf q_{\mathrm{cra}}^{*}\otimes\mathbf q_z(\psi)\otimes\mathbf q_{\mathrm{mta}}$,
  $\boldsymbol\omega_k = \operatorname{Log}_q(\mathbf q_{k-1}^{*}\otimes\mathbf q_{k+1})/(t_{k+1}-t_{k-1})$
  (body frame, `jtsmm.imu.batch.angular_velocity`). It is averaged causally, as a vector, over the
  last $n_\omega = \operatorname{round}(0.1\cdot 200) = 20$ samples, and its norm
  $\lVert\bar{\boldsymbol\omega}\rVert$ is taken in deg/s. White quaternion noise averages out,
  motion does not.
- **Rule.** Rest where $\theta < \theta^\ast$ and $\lVert\bar{\boldsymbol\omega}\rVert < 5$°/s
  for at least $n_{\min} = \lceil 0.3\cdot 200\rceil = 60$ consecutive samples. Each run is
  confirmed causally at its sample $a + n_{\min} - 1$.

**Detection metrics** (`cf_summary.det_sensitivity`, `det_precision`, `closed_runs`,
`_overlap`). The optical rest runs follow the same rule on the optical opening and on the norm
of the causal 0.1 s mean of $d\boldsymbol\rho_{\mathrm{opt}}/dt$ (threshold from the optical rest
P90). Two runs match when $\min(b_1, b_1') + t_{\mathrm{tol}} \ge \max(a_0, a_0')$ with
`detect_tol_s` = 0.3 s. Sensitivity is the share of optical runs in scored tasks matched by a
detected run. Precision is the share of detected runs (primary resets) in scored tasks matched
by an optical run, and the run midpoint decides the task. The detector reached a sensitivity of
`\numCfDetSensitivity` (0.938) [0.667, 1.000] and a precision of `\numCfDetPrecision` (0.125) [0.000, 0.267].

### 7.7 Resets (`anchored_rotation`)

At every detected rest pose the estimate is reset. The heading offset is re-fitted to the rest
reference, and the current rest pose becomes the new reference, like a zero-velocity update.
Each anchor stands alone, so the scatter from closure to closure does not random-walk.

**Causal detection on the anchored estimate.** From each anchor on, the opening is measured
against that anchor, so drift cannot hide a closure. Threshold $\theta^\ast$ and speed signal are
those of the mountings-calibrated-once step (speed with the initial $\psi_0$). When a run of the
§7.6 rule is confirmed at $c = a + n_{\min} - 1$, the window $W = [a, c]$ sets an anchor,
$$
\psi_k = \arg\min_\psi\sum_{t\in W}\lVert\mathbf M(t;\psi) - \mathbf M_{\mathrm{ref}}\rVert_F^2\ \ (\text{closed form of §7.4}),\qquad
\mathbf M_k = \operatorname{cm}\{\mathbf M(t;\psi_k)\}_{t\in W},
$$
with $\mathbf M_{\mathrm{ref}}$ the rest reference of the mountings-calibrated-once step (so
only the rotation about the IMU world's vertical changes and later head tilt does not meet a
stale $\psi$), and $\mathbf R(t) = \mathbf A\,\mathbf M(t;\psi_k)\,\mathbf M_k^\top\mathbf A^\top$.
While the run lasts, the anchor moves to every later $n_{\min}$-window whose mean opening (in the
frame of the run's first anchor) is a new running minimum by more than
$$
m = 2\,\hat\sigma_w/\sqrt{n_{\min}},\qquad \hat\sigma_w = \frac{1.4826\,\operatorname{MAD}(\Delta\theta)}{\sqrt2}\ \text{over } \mathcal R
$$
(`_white_sd`, white noise of the opening from successive differences). The minimum is the
teeth's hard stop, while the run's edges may still be closing (protrusion, laterotrusion). A
re-anchor takes effect from the window's last sample, and the run ends at the first sample not
at rest in the final anchor's frame.
- **`hold`** (primary, causal). Each anchor holds until the next.
- **`slerp`** (offline, `E3*_slerp`). Each run uses its final anchor. Between run $k$ (ending
  at $b_k$) and run $k+1$ (starting at $a_{k+1}$), with $u = (t - t_{b_k-1})/(t_{a_{k+1}} - t_{b_k-1})$,
  $$
  \psi(t) = \psi_k + u\,\operatorname{wrap}(\psi_{k+1}-\psi_k),\qquad
  \mathbf R(t) = \operatorname{Exp}\bigl(-u\,\operatorname{Log}\boldsymbol\Delta_k\bigr)\,\mathbf A\,\mathbf M(t;\psi(t))\,\mathbf M_k^\top\mathbf A^\top,\quad
  \boldsymbol\Delta_k = \mathbf A\,\mathbf M_{k+1}\mathbf M_k^\top\mathbf A^\top .
  $$
- Before the first anchor both equal the mountings-calibrated-once step.

**Anchor table** (`cf_anchors`, one row per rest run and resets step with the run's final
anchor, `cf_summary.n_anchors` for the primary step). Times (`t0_s`, `t_confirm_s`, `t1_s`,
`duration_s`), `psi_deg`, the heading part `heading_deg` $=\operatorname{wrap}(\psi_k - \psi_0)$,
the tilt part `tilt_deg` $=\lVert\operatorname{Log}(\mathbf A\mathbf M_k\mathbf M_{\mathrm{ref}}^\top\mathbf A^\top)\rVert$,
`resid_deg` / `resid_open_deg` (what the previous anchor's estimate had drifted to at this
window, norm and $y$ component), the optical scatter of the window (`opt_rot_deg`,
`opt_open_deg`, `opt_inc_mm`) and `matched` (§7.6).

**Drift signature** (diagnostic, `drift_signature`, thresholds `SIGNATURE` set on synthetic data).
Per anchor the heading and tilt parts and, per IMU, the fusion tilt, the horizontal part of the
mean gravity direction $\operatorname{mean}_W(\mathbf R\,\mathbf f/\lVert\mathbf f\rVert)$ (zero for
a correct fusion). Net change = median of the last 3 anchors minus the first 3. Label by rules in
order: none (net $< 0.3°$), tilt (fusion-tilt change $\ge 0.5\times$ tilt change and $\ge 0.3°$),
slip (largest step $\ge 0.5\times$ net), heading (heading $\ge 2\times$ tilt), else unexplained.
Stored as `cf_summary.drift_*`, with the masks `anchor` and `closed` in the arrays.

### 7.8 Condyle hinge (`incisor_position`)

The incisor follows from the primary resets rotation about the condyle midpoint, without
translation,
$$
\hat{\mathbf p}(t) = \mathbf R(t)\,(\mathbf p_0 - \mathbf c_0) + \mathbf c_0 \ \bigl(+\,\hat{\boldsymbol\tau}(t)\ \text{for the own and generic model}\bigr).
$$

### 7.9 Own and generic model (`TranslationModel`)

Condylar translation is predicted from the IMU rotation by a ridge regression without
intercept.

**Features** (`translation_features`, `FEATURES`), from the rotation vector
$\boldsymbol\rho = (\rho_x,\rho_y,\rho_z)$ (deg, maxillary frame, since the rest reference) and
the opening rate $\dot\theta$ (deg/s),
$$
\mathbf F(t) = \bigl(\rho_x,\ \rho_y,\ \rho_z,\ \rho_x^2,\ \rho_y^2,\ \rho_z^2,\ \tanh(\dot\theta/h)\,\rho_y\bigr)\in\mathbb R^7,\qquad h = \texttt{HYST\_DPS} = 20\ ^\circ/\mathrm s .
$$
The last term is a smooth hysteresis between the opening and the closing branch. A hard sign
would jump at every turning point. $\dot\theta$ (`theta_rate_dps`) is `timebase.gradient` of
$\rho_y$ with a centred moving mean of `odd_window`(0.05 s, 200 Hz) = 11 samples, per finite
segment.

**Model.** $\hat{\boldsymbol\tau} = \mathbf F\,\mathbf C$ with $\mathbf C\in\mathbb R^{7\times3}$ and
no intercept, since $\boldsymbol\tau = 0$ at the rest reference where $\mathbf F = 0$. **Ridge**
with the features scaled to unit RMS, $\mathbf Z = \mathbf F\,\operatorname{diag}(\mathbf s)^{-1}$,
$s_j = \sqrt{\overline{F_j^2}}$,
$$
\mathbf C = \operatorname{diag}(\mathbf s)^{-1}\bigl(\mathbf Z^\top\mathbf Z + \lambda\,n\,\mathbf I\bigr)^{-1}\mathbf Z^\top\mathbf Y ,
$$
with $n$ the number of training samples, solved by `numpy.linalg.solve` (`_solve`). λ comes from
`ridge_log10_lambda` = [−8, 2, 21], 21 log-spaced values from $10^{-8}$ to $10^{2}$, chosen by
blocked cross-validation inside the training data,
$\operatorname{CV}(\lambda) = \sqrt{\frac1n\sum_{\text{folds}}\sum_{i\in\text{test}}\lVert\mathbf F_i\mathbf C_{-\text{fold}} - \mathbf Y_i\rVert^2}$
(3-D RMS). The minimum wins, ties go to the larger λ, and the model is refitted on all data
(`cv_rmse`, `cv_curve`).
- **Own model** (`TranslationModel.fit`). Trained on the participant's optical free_motion on
  the grid (`calibration_phase`), with $\boldsymbol\rho = \boldsymbol\rho_{\mathrm{opt}}$,
  $\dot\theta$ from $\rho_{\mathrm{opt},y}$ and
  $\mathbf Y = \boldsymbol\tau_{\mathrm{opt}} = \mathbf c_{\mathrm{opt}}(t) - \mathbf c_0$. The folds
  are `ridge_folds` = 5 contiguous blocks of the valid samples, because neighbouring samples are
  not independent. The prediction uses the primary resets rotation,
  $\boldsymbol\rho_{\mathrm{E3}} = \operatorname{Log}\mathbf R_{\mathrm{E3}}$, and its $\dot\theta$
  (unfiltered, array `rotvec_deg__E3`). Stored: `cf_summary.e4own_lambda`, `e4own_cv_rmse_mm`.
- **Generic model** (`TranslationModel.fit_generic`, `cohort_camerafree.generic`, leave one
  subject out). Trained on the optical free_motion couplings of every other participant with
  optics (`stage_camerafree.optical_block`, none excluded, `exclude_generic` = []), with
  $\mathbf Y_j = \boldsymbol\tau_{\mathrm{opt},j}/s_j$ (translation per mm of incisor–condyle
  distance). λ comes from leave-one-participant-out cross-validation inside the training set,
  and the prediction is $\hat{\boldsymbol\tau}_i = s_i\,\mathbf F(\boldsymbol\rho_{\mathrm{E3},i})\,\mathbf C$.
  Stored: `cf_generic` (scores), `cf_generic_models` (`n_train`, `lambda`, `cv_rmse_rel`,
  `n_samples`).

### 7.10 Accelerometers (`accel_bridge`)

The difference of the two gravity-compensated accelerations is integrated twice with a Kalman
filter (position, velocity, accelerometer bias) and RTS smoother, using the IMU sites at the
detected rest poses as position measurements.

**State and input.** The state is the relative position
$\mathbf e(t) = \mathbf S_{\mathrm{mta}}(t) - \mathbf S_{\mathrm{cra}}(t)$ of the two IMU sites in
the head IMU's world. Gravity is removed per IMU with its own orientation, the jaw IMU's world is
turned into the head IMU's, and the difference is $\ddot{\mathbf e}$ directly (no rotating-frame
terms, since the lever arms are the sites themselves). It is evaluated at the jaw accelerometer's
sample times, with the head accelerometer and both quaternions interpolated there,
$$
\mathbf u(t) = 10^3\bigl[\mathbf R_z(\psi(t))\bigl(\mathbf R_{\mathrm{mta}}\mathbf f_{\mathrm{mta}} - g\,\mathbf e_z\bigr) - \bigl(\mathbf R_{\mathrm{cra}}\mathbf f_{\mathrm{cra}} - g\,\mathbf e_z\bigr)\bigr]\ \ \mathrm{mm/s^2},
$$
with $\psi(t)$ the heading in use by the primary resets step, unwrapped and interpolated.

**Anchors.** Every sample of the anchor windows (the most closed 0.3 s of each detected run,
`Anchored.anchor_mask`) is a position measurement, dense enough to pin the velocity too,
$$
\mathbf y = \mathbf W(t)\,(\mathbf s_{\mathrm{mta},0} - \mathbf s_{\mathrm{cra}}),\qquad \mathbf W(t) = \mathbf R_{\mathrm{cra}}(t)\,\mathbf A^\top = {}^{W_{\mathrm{cra}}}\mathbf R_{\mathrm{max}} .
$$
Whole runs would be wrong anchors, since their edges may still slide by up to a millimetre.

**Filter** (`jtsmm.imu.position.position_kf`, per axis, the three axes sharing the dynamics).
State $\mathbf x = (p, v, b)$ with a world-frame accelerometer bias $b$. Between events
($\Delta = t_{k}-t_{k-1}$, input $u$ held from the last acceleration sample)
$$
\mathbf x_k = \mathbf F\mathbf x_{k-1} + \mathbf B\,u,\quad
\mathbf F = \begin{pmatrix}1 & \Delta & -\tfrac12\Delta^2\\ 0 & 1 & -\Delta\\ 0 & 0 & 1\end{pmatrix},\quad
\mathbf B = \begin{pmatrix}\tfrac12\Delta^2\\ \Delta\\ 0\end{pmatrix},\quad
\mathbf Q = q_a\begin{pmatrix}\Delta^3/3 & \Delta^2/2 & 0\\ \Delta^2/2 & \Delta & 0\\ 0 & 0 & 0\end{pmatrix} + \begin{pmatrix}0&0&0\\0&0&0\\0&0&q_b\Delta\end{pmatrix}.
$$
The measurement is $y = p + \varepsilon$, $\varepsilon\sim\mathcal N(0, r^2)$, with the standard
Kalman update ($\mathbf H = (1,0,0)$, $\mathbf K = \mathbf P\mathbf H^\top/(\mathbf H\mathbf P\mathbf H^\top + r^2)$).
The filter starts at the first measurement ($p$ = measurement, $v = b = 0$,
$\mathbf P_0 = \operatorname{diag}(r^2, 200^2, 500^2)$). The RTS smoother
$\hat{\mathbf x}^s_k = \hat{\mathbf x}_k + \mathbf C_k(\hat{\mathbf x}^s_{k+1} - \hat{\mathbf x}^-_{k+1})$,
$\mathbf C_k = \mathbf P_k\mathbf F_{k+1}^\top(\mathbf P^-_{k+1})^{+}$ gives `E5` (primary), and the
forward filter gives `E5_causal`. Each acceleration sample is placed at
$t_i - \tfrac12\Delta t_a$, so that it holds over the interval centred on its stamp (midpoint
rule). A zero-order hold would otherwise delay the integration by half a sample.

**Noise from the rest phase** (no tuning, floors in `stages.camerafree.bridge`).
$q_a = \sigma_a^2\,\Delta t_a$ with $\sigma_a = \max(\hat\sigma_w(\mathbf u\ \text{on}\ \mathcal R),$
`sigma_acc_floor_mm_s2` = 1.0) and $\Delta t_a$ the median accelerometer interval.
$r = \max(\hat\sigma_w(\mathbf y\ \text{on}\ \mathcal R),$ `r_pos_floor_mm` = 0.05) and $q_b$ =
`bias_rw`² = 20² (mm/s³)²·s. $\hat\sigma_w$ is the white SD from successive differences,
$1.4826\,\operatorname{MAD}(\Delta x)/\sqrt2$, RMS over axes (`_white_sd`).

**Back to the maxillary frame** (`to_max`). Jaw site $\mathbf q = \mathbf s_{\mathrm{cra}} + \mathbf W^\top\hat{\mathbf e}$,
incisor $\hat{\mathbf p} = \mathbf q + \mathbf R_{\mathrm{E3}}(\mathbf p_0 - \mathbf s_{\mathrm{mta},0})$
and condyle-midpoint translation
$\hat{\boldsymbol\tau} = \mathbf q - \mathbf c_0 - \mathbf R_{\mathrm{E3}}(\mathbf s_{\mathrm{mta},0} - \mathbf c_0)$.

**Why it diverges.** This is the error model of the code. The data show the outcome, an excess
of `\numCfConTransEFiveEFourOwn` (329 mm) over the own model (Hodges–Lehmann, an07), not the split
between the terms.
- $\mathbf u$ is the small difference of two gravity-removed specific forces of magnitude about
  $g$. A tilt error $\delta$ of either game rotation vector leaks $g\sin\delta \approx 171$ mm/s²
  per degree, the same order as the jaw-in-head acceleration of interest. A heading error
  $\delta\psi$ leaves about $\delta\psi\,\lVert\mathbf a_{\mathrm{head}}\rVert$ of the common head
  acceleration.
- Between anchors the double integrator is unobservable. A constant acceleration error
  $\delta a$ gives a position error $\tfrac12\delta a\,T^2$ (1° over $T$ = 3 s gives about 0.8 m),
  and white noise grows as $\sqrt{q_a T^3/3}$. The bias state absorbs only an offset that is
  constant over several anchors. The RTS smoother constrains both ends of a gap but not its
  middle, and the causal filter has only the start.
- The anchor variance $r^2$ is the small rest scatter (tenths of a mm), so the filter trusts the
  anchors and the integration between them fully. The noise floors keep it regular and do not
  limit the drift. Dynamic calibration updates (§1) add steps to the bias.

### 7.11 Accelerometers + own model (`fuse_translation`)

The accelerometers step plus the own-model prediction as further position measurements,
$$
\mathbf y^{\mathrm{ps}}(t) = \mathbf W(t)\bigl(\mathbf R_{\mathrm{E3}}(\mathbf s_{\mathrm{mta},0} - \mathbf c_0) + \mathbf c_0 + \hat{\boldsymbol\tau}_{\mathrm{own}}(t) - \mathbf s_{\mathrm{cra}}\bigr),
$$
thinned to `pseudo_hz` = 5 Hz outside the anchor samples. The model error is correlated over a
movement, so denser samples would overweight it. Each measurement enters the update of §7.10
with its own variance (`position_kf(..., r_meas_mm=)`). The anchors are exactly those of the
accelerometers step (every anchor sample, SD $r$). The pseudo-measurements have the per-axis SD
$$
r_{\mathrm{ps}} = \sigma_{\mathrm{ps}}/\sqrt3,\qquad
\sigma_{\mathrm{ps}} = \sqrt{\tfrac1N\textstyle\sum_k\lVert\hat{\boldsymbol\tau}_k-\boldsymbol\tau_k\rVert^2},
$$
with $\sigma_{\mathrm{ps}}$ the own model's inner cross-validation `cv_rmse`, a 3-D RMS, so
$r_{\mathrm{ps}}^2$ is its mean per-axis variance. Thus $S_k = \mathbf H\mathbf P\mathbf H^\top + r_k^2$
with $r_k = r$ or $r_{\mathrm{ps}}$, and $\mathbf P_0$ uses the anchor SD $r$. The smoother gives
`E6` and the forward filter `E6_causal`. Stored: `pseudo_sigma_3d_mm` ($\sigma_{\mathrm{ps}}$),
`pseudo_sigma_mm` ($r_{\mathrm{ps}}$), `pseudo_hz`, `n_pseudo`. The per-axis SDs correct an
earlier version (erratum on this estimator in the change log), and the accelerometers step is
unchanged by it.

### 7.12 Movement-class model (not computed)

The rule that maps a predicted movement class (from the decoders' leave-one-subject-out
classifiers) to a translation model is not fixed in the plan. `ml_eval` is a plugin stage that
the sensitivity runs without decoding skip, so a dependency would drop the cohort stage from
those runs. `cf_cohort` holds rows with NaN and the reason (`cohort_camerafree.E7_NOTE`).

### 7.13 Error decomposition and task model (oracle analyses, never camera-free results)

**Error decomposition** (`oracle_incisors`, `stage_camerafree.decomposition_rows`,
`cf_decomposition`) attributes the own model's incisor error.
- `X5b_model` (component `translation_model`), optical rotation with the own model,
  $\hat{\mathbf p} = \mathbf R_{\mathrm{opt}}(\mathbf p_0 - \mathbf c_0) + \mathbf c_0 + \hat{\boldsymbol\tau}_{\mathrm{own}}(\boldsymbol\rho_{\mathrm{opt}}, \dot\theta_{\mathrm{opt}})$,
  isolates the translation-model error.
- `X5b_rotation` (component `rotation`), IMU rotation with the optical translation,
  $\hat{\mathbf p} = \mathbf R_{\mathrm{E3}}(\mathbf p_0 - \mathbf c_0) + \mathbf c_0 + \boldsymbol\tau_{\mathrm{opt}}$,
  isolates the rotation-induced error $(\mathbf R_{\mathrm{E3}} - \mathbf R_{\mathrm{opt}})(\mathbf p_0 - \mathbf c_0)$.
- The full own model (component `full`) adds the model's response to the rotation error,
  $\hat{\boldsymbol\tau}(\boldsymbol\rho_{\mathrm{E3}}) - \hat{\boldsymbol\tau}(\boldsymbol\rho_{\mathrm{opt}})$,
  so the three RMSEs do not add.

**Task model** (`fit_task_models`, `predict_by_task`, `task_model_rows`, `cf_task_model`). The
own-model family fitted per movement class on the free_motion samples whose optical intent label
(first optical frame at or after each grid time, `labels_on_grid`) is in the class.
`x5c_task_labels` maps open_close and chewing to OPEN+CLOSE (free-motion labels cannot tell them
apart), protrusion_retrusion to PROTRUSION+RETRUSION and left_right to LEFT+RIGHT. A class with
less than `x5c_min_cal_s` = 2.0 s (400 samples) is not fitted. Each scored task uses its class
model with the true task label on the primary resets rotation, the upper bound of the
movement-class model.

### 7.14 Scoring (`camerafree.score`, `stage_camerafree.score_rows`, `lowpass`)

**Low-pass.** Every estimate goes through the ground truth's pose low-pass on the 200 Hz grid,
`se3.lowpass` (an02 §1, `signals.kinematics.lowpass_hz` = 6 Hz, `lowpass_order` = 2,
zero-phase Butterworth, segments of at least 15 samples). Rotations are filtered as rotation
vectors about the segment's mean rotation,
$\tilde{\mathbf R} = \bar{\mathbf R}\operatorname{Exp}\bigl(\mathrm{LP}[\operatorname{Log}(\bar{\mathbf R}^\top\mathbf R)]\bigr)$,
positions per component. The optics are not filtered again (`fc_hz=None`).

**Metrics** per task mask (at least 20 samples finite in both), with
$\mathbf e(t) = \tfrac{180}{\pi}\operatorname{Log}(\tilde{\mathbf R}_{\mathrm{est}}\mathbf R_{\mathrm{opt}}^\top)$.

| Column | Definition |
|---|---|
| `rmse_open_deg`, `bias_open_deg`, `max_open_deg` | RMS, mean and max abs of $\theta(\tilde{\mathbf R}_{\mathrm{est}}) - \theta(\mathbf R_{\mathrm{opt}})$ |
| `rmse_geo_deg`, `max_geo_deg` | RMS and max of $\lVert\mathbf e\rVert$ (geodesic) |
| `rmse_r{x,y,z}_deg` | RMS of each component of $\mathbf e$ (maxillary frame) |
| `rmse_inc_mm`, `max_inc_mm` | RMS and max of $\lVert\tilde{\mathbf p}_{\mathrm{est}} - \mathbf p_{\mathrm{opt}}\rVert$ |
| `rmse_inc_{x,y,z}_mm`, `bias_inc_{x,y,z}_mm` | per-axis RMS and mean of $\tilde{\mathbf p}_{\mathrm{est}} - \mathbf p_{\mathrm{opt}}$ |

One row per task (every experiment phase except `rest`) plus the pooled `scored` mask. The
scored tasks are all except `exclude_scored` = [rest, free_motion], and `task_group` is
rotational (open_close, chewing) or translational (protrusion_retrusion, left_right). Tables
`cf_rotation` (`E1` to `E3b_slerp`), `cf_translation` (`E4hinge` to `E6_causal`) and
`cf_generic` (`E4gen`).

**Opening-error drift** (`cf_drift`, `cf_drift_slopes`, `cf_drift_cohort`). The signed
$\theta_{\mathrm{est}} - \theta_{\mathrm{opt}}$ of the rotation steps at 1 Hz (`drift_hz`) over the
scored samples, against the time since the reference (midpoint of the rest phase) and since the
last anchor window of the primary resets. Per participant, estimator and clock the OLS slope
$\hat\beta = \arg\min\sum(\varepsilon_k - \alpha - \beta\,t_k/60)^2$ (°/min, at least 10 samples),
and per estimator and clock a descriptive random-intercept mixed model
$\varepsilon_{ik} = \alpha + a_i + \beta t_{ik} + e_{ik}$ (REML, `stats.core.mixed_model`, SE
optimistic because 1 Hz samples are autocorrelated).

**Cycle amplitudes** (`cf_cycles`, `cf_cycles_ba`). Per `ok` kinematics cycle the opening
amplitude $\max(\theta - \theta_{\mathrm{start}})$ and the incisor amplitude
$\max\lVert\mathbf p - \mathbf p_{\mathrm{start}}\rVert$, for estimate and optics, with
repeated-measures Bland–Altman and cluster-bootstrap CIs per estimator, quantity and task group
(at least 3 cycles), and `loa_within_bound` = $\max\lvert\mathrm{LoA}\rvert \le$ 1.2° or 2.0 mm.

**Free motion** (camera-free free motion, exploratory, added 2026-11-09). The `free_motion`
rows (`scored` False) are summarised by `derived:cf_free_motion` (`viz/derived_dataset.py`,
unhashed), as the closest phase to unscripted device use. Leakage-free are `E2a`, `E2b` and the
primary resets for the opening angle and `E4hinge`, `E4gen` and `E5` for the incisor. `E1`,
`E4own` and `E6` are fitted on free motion and therefore optimistic. Per participant the one
RMSE, cohort median with 95 % BCa CI (4000 resamples), no bound, no test (macros
`\numCfFreeOpen…`, `\numCfFreeInc…`, for example `\numCfFreeOpenEThree` (1.04°) [0.84, 1.37]
for the resets). The rest poses are detected over the whole take from the IMUs only, and the
jaw-plate landmarks are a constant median over all phases.

### 7.15 Cohort statistics, bounds and verdicts (`stats/cohort_camerafree.py:run`)

- **Participant value** (`participant_values`, `cf_participant`).
  $v_{ie} = \operatorname{median}_{\text{scored tasks}}\mathrm{RMSE}_{ie,\text{task}}$ for
  `rmse_open_deg`, `rmse_geo_deg`, `rmse_inc_mm`, and `rmse_inc_mm_rot` / `rmse_inc_mm_trans`
  over the rotational / translational tasks. The primary resets also appear as `E3`, and the
  detection metrics and drift slopes are added.
- **Cohort** (`cf_cohort`, `describe_rows`). Median with 95 % BCa CI (`n_boot` = 4000, study
  seed, an07).
- **Bounds** (`BOUNDS`). Opening `\numCfOpenBound` (1.2°), incisor `\numCfIncBound` (2.0 mm), none
  for the geodesic error. The plan's primary outcomes are the opening RMSE of the resets and the
  own model's `rmse_inc_mm_rot`.
- **Verdict** (`verdict`). *within* if CI$_{\mathrm{hi}}$ < bound, else *exceeds* if
  CI$_{\mathrm{lo}}$ > bound, else *compatible* if the median < bound, else *inconclusive*.
- **Paired contrasts** (`contrasts`, `cf_contrasts`, `stats.families.paired_contrast`, an07).
  $d_i = v_{ia} - v_{ib}$, exact two-sided Wilcoxon signed-rank on the non-zero $d_i$,
  Hodges–Lehmann estimate with exact 95 % CI, `n_a_better` = #$\{d_i<0\}$, Holm within the
  family. Rotation (`rmse_open_deg`) E2a−E1, E2b−E2a, E3−E2a. Translation (`rmse_inc_mm`)
  E4own−E4gen, E4gen−E4hinge, E5−E4own, E6−E4own. Drift (do resets at closed poses lower the
  drift slope?) $\lvert\beta_{\mathrm{E3,anchor}}\rvert - \lvert\beta_{\mathrm{E2a,ref}}\rvert$.
- **Oracle** (`cf_oracle_participant`, `cf_oracle_cohort`, `cf_oracle_contrasts`). The same
  values (plus `rmse_inc_mm__<task>`) for `X5b_model`, `X5b_rotation`, `X5c` and `E4own`, without
  verdict. Contrasts X5b_rotation − X5b_model (`_rot`, `_trans`) and X5c − E4own (all, `_rot`,
  `_trans`), Holm within each.
- **Results** (run r24a, the 13 adults). Opening RMSE `\numCfOpenEOne` (0.83°) for the in-take
  fit, `\numCfOpenETwoA` (0.78°) for the optical heading and `\numCfOpenEThreeB` (0.88°) for the
  resets, all within the bound. The own model's incisor RMSE in open-close and chewing is
  `\numCfIncEFourOwnRot` (4.3 mm), above it. The other values are in an07 §15.

### 7.16 Stored outputs and parameters

- **`camerafree`** tables `cf_summary` (one row with configuration, lever arms, $\psi$ values
  and flags, thresholds, counts, detection metrics, drift signature, own-model λ, in-take fit
  checks, closed-pose landmarks, `note`), `cf_rotation`, `cf_translation`, `cf_cycles`,
  `cf_anchors`, `cf_drift`, `cf_decomposition`, `cf_task_model` (only `cf_summary` without a
  `mounting`). Arrays `t_s`, `phase`, `phase_names`, `anchor`, `closed`, `rotvec_deg__opt`,
  `rotvec_deg__E3` (before the low-pass), `incisor_mm__opt`, `open_deg__<estimator>`,
  `incisor_mm__<estimator>`.
- **`camerafree_cohort`** tables `cf_participant`, `cf_cohort`, `cf_contrasts`, `cf_generic`,
  `cf_generic_models`, `cf_drift_slopes`, `cf_drift_cohort`, `cf_cycles_ba` and the three
  `cf_oracle_*`.
- **Parameters** are those of `stages.camerafree` in `study.yaml`, named in the sections above,
  with `max_opt_gap_frames` = 2.5 as code default and the module constants
  `PSI_MIN_TILT_RANGE_DEG` = 10, `HYST_DPS` = 20 and `SIGNATURE`.
- A sensitivity variant with `camerafree` in its `skip_stages` also skips `camerafree_cohort`,
  `imu_dyncal` and `imu_dyncal_cohort` (`sensitivity.py:skipped_stages`).

## See also

- [an02 frames and kinematics](an02_frames_and_kinematics.md), the maxillary frame, θ_y and the
  opening model.
- [an05 timing and onsets](an05_timing_and_onsets.md), where ω, α and the acceleration magnitude
  are used.
- [an07 statistics](an07_statistics.md), the cohort values (§13, §15).
- [an14 system validation](an14_system_validation.md), the IMU methods on the comparison takes.
- [an20 acquisition quality](an20_acquisition_quality.md), the IMU-to-camera lag.
- [s05 IMU processing](../software/s05_imu_processing.md),
  [h04 IMU subsystem](../hardware/h04_imu_subsystem.md),
  [cv02 IMU calibration](../calibration_validation/cv02_imu_calibration.md).

<!-- docs-reviewed: 2026-12-17 -->
