<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# an14 — System validation against Qualisys and Delsys

This page explains how JTS-MM, the open-source multimodal jaw tracking system of this project, was
compared with two commercial instruments. Two participants, T1 and T2, wore the JTS-MM arrays while
Qualisys motion capture tracked the same arrays. Delsys sensors gave a second recording of the
muscle activity (sEMG).

Most of the rotation difference comes from marking the landmarks. Most of the rest is a slow wander
of the optical head pose, and fusing the optics with the IMUs reduces it. The sEMG profiles of the
two systems correlate well across sessions.

> [!NOTE]
> Values stand in the order T1 / T2. They come from the frozen snapshot v23 (run r25, release
> 1.1.2), which the Sensors paper and its supplement report.

## Results at a glance

| Question | Result (T1 / T2) | Here | Supplement |
|---|---|---|---|
| **Time base** | SD of the camera interval 2.7 / 2.5 µs<!-- \numFrameIntervalSdPOne \numFrameIntervalSdPTwo -->, standard error of the clock link 0.54 / 0.59 ms<!-- \numClockOffsetSePOne \numClockOffsetSePTwo --> | §3 | S2 |
| **Bench** | mean step error −0.26 to −0.12 mm<!-- \numLadderJtsmmFrontalFar \numLadderJtsmmFrontalNear -->, static precision along the camera axis 0.10 mm<!-- \numBenchPrecTriFarZ --> | §8b | S3 |
| **Marking** | tooth points 8.8 / 7.5 mm<!-- \numMarkPointTeethPOne \numMarkPointTeethPTwo --> RMS, maxillary frame 3.6 / 7.7°<!-- \numMarkFrameMaxPOne \numMarkFrameMaxPTwo --> | §10 | S4 |
| **Motion, own frames** | incisor 3.34 / 4.29 mm<!-- \numOwnIncisorPOne \numOwnIncisorPTwo -->, rotation 5.87 / 4.89°<!-- \numOwnRotationPOne \numOwnRotationPTwo --> RMS | §6 | S5 |
| **Motion, frames aligned** | incisor 1.99 / 3.54 mm<!-- \numAlignedIncisorPOne \numAlignedIncisorPTwo -->, rotation 1.07 / 1.60°<!-- \numAlignedRotationPOne \numAlignedRotationPTwo --> RMS | §6.4 | S5 |
| **Cycle amplitude** | equivalence margin 1.1 / 1.8 mm<!-- \numMarginAmpAlignedPOne \numMarginAmpAlignedPTwo -->, bound of the application 2.0 mm<!-- \numBoundAppMm --> | §7 | S5 |
| **Fusion with IMUs** | median incisor difference falls from 2.02 / 3.55 mm<!-- \numFusionOpticalIncisorPOne \numFusionOpticalIncisorPTwo --> to 0.84 / 2.89 mm<!-- \numFusionKalmanIncisorPOne \numFusionKalmanIncisorPTwo --> | §9 | S6 |
| **sEMG** | median profile correlation, open-close 0.71 / 0.86<!-- \numEmgProfileROpenClosePOne \numEmgProfileROpenClosePTwo -->, chewing 0.88 / 0.85<!-- \numEmgProfileRChewingPOne \numEmgProfileRChewingPTwo --> | §8a | S8 |
| **Fitness for purpose** | peak opening velocity of the dataset chain, as a fraction of Qualisys 0.88 / 0.76<!-- \numPeakRatioOpenPOne \numPeakRatioOpenPTwo --> | §11.2, §11b | S7 |

## 0. Notation and conventions

A pose is the position and orientation of a rigid body, written as a 4×4 matrix.

| Symbol | Meaning |
|---|---|
| $T_{S,b}(t)$, $T_{Q,b}(t)$ | pose of body $b$ in the world frame of JTS-MM ($S$) or Qualisys ($Q$), in mm |
| HP, MP, CT | head array, jaw array on the mouthpiece, and pointer (calibration tool) |
| $R(T)$, $p(T)$ | rotation and translation part of a pose |
| $\mathrm{Log}$, $\angle(R)$ | rotation vector of a rotation matrix, and its length as an angle |
| $X$, $Y_b$ | world and body registration, $T_{Q,b} \approx X\thinspace T_{S,b}\thinspace Y_b$ |
| $F_{\max}$, $F_{\mathrm{mand}}$ | maxillary and mandibular anatomical frames in the head and jaw array |
| $M(t)$ | jaw-in-head motion, the mandibular pose in the maxillary frame |
| $A$, $B$ | constant maxillary and mandibular frame alignment, $M_Q \approx A\thinspace M_S\thinspace B$ |
| $\sigma_{\mathrm{obs}}$, $\sigma_{\mathrm{ref}}$, $\sigma_{\mathrm{JTS}}$ | observed difference, Qualisys uncertainty (σ_Q in the paper), JTS-MM part |

- **Sign.** Motion differences are JTS-MM minus Qualisys. sEMG differences are Delsys minus JTS-MM.
- **RMS.** The RMS of a 3-D difference $e$ is $\sqrt{\overline{\lVert e\rVert^2}}$. The bias-removed RMS
  is $\sqrt{s_x^2+s_y^2+s_z^2}$ with the SD of each axis.
- **Intervals.** All confidence intervals (CI) are 95 %. <!-- num-ok: definition -->
- **Segments.** The movement tasks are open-close, protrusion, laterotrusion, chewing and free
  motion. Each is trimmed by 0.5 s at both ends, and free motion ends 0.5 s before the pointer appears. <!-- num-ok: method parameter -->
- **Codes.** The [glossary](README.md#glossary-of-codes) explains the codes in parentheses. VD marks a
  deviation or added analysis of the validation plan, EV an erratum.

<a id="1-design-in-one-paragraph"></a>

## 1. Design

T1 and T2 each performed the dataset protocol once while both optical systems tracked the head
array, the jaw array and the pointer. The study is separate from the dataset study of an01 to an13.

1. **No wire between the systems.** The clocks are linked afterwards from the pointer motion in two
   sync windows. The pointer is never one of the bodies compared in motion.
2. **Anatomical frames.** Each system builds its own frames from its own measurement of the same
   teeth. The world registration cancels in the jaw-in-head motion, and so do constant offsets between
   tags and markers.
3. **Two questions (VD4).** (I) How accurately does JTS-MM mark a point (§10)? (II) How well does it
   follow the motion once the constant marking difference is removed (§6.4)?
4. **Two forms of every motion result (VD5).** *Own frames* contains marking and tracking. *Frames
   aligned* contains only tracking. Both count equally.
5. **sEMG across sessions.** The JTS-MM dataset take is compared with the Delsys recording of the
   comparison take of the same participant.
6. **No pooling of participants (EV8).** Every result is given per participant. A mean is a
   description only, without an interval or a test. The one exception is the IMU lever arm, a
   physical constant estimated from both hand-eye sessions.

The files, the frozen plan and the log of its deviations are in
[`experiments/jtsmm_validation`](../../experiments/jtsmm_validation/README.md). Code and tables call the
participants s10 and s14, the macro names P1 and P2. The ethics approval is EK 73/2026 of TU Darmstadt.

## 2. Stages

`biomech stages` lists the dependencies of the stages. The section numbers of this page are fixed,
because code and papers cite them.

| Stage | Computes | Main tables | Section |
|---|---|---|---|
| `ref_sync` | clock link and registration | `sync`, `registration`, `heldout`, `clock_variants`, `clock_criteria` | §3 |
| `ref_tip` | pointer tip, landmarks in both systems | `tip_estimates`, `tip_decision`, `landmarks` | §4 |
| `ref_quality` | Qualisys quality gate, label swaps, $\sigma_{\mathrm{ref}}$ | `consistency`, `label_correction`, `marker_geometry`, `sigma_ref`, `availability` | §5 |
| `ref_kinematics` | motion difference, alignment, budget | `segments`, `segments_aligned`, `frame_offsets`, `budget`, `robustness`, `segments_filtered` | §6, §11.4 |
| `ref_agreement` | cycle features and waveforms | `cycles`, `features`, `waveforms`, each also `_aligned`, and `features_fused` | §7, §9.5 |
| `ref_emg`, `ref_emg_side` | sEMG comparison, side check | `profiles`, `timing_compare`, `relevance`, `side_check` | §8a, §11b |
| `ref_trueness` | step ladder | `slots`, `trueness`, `precision`, `scale`, `pnp_trueness` | §8b, §11h |
| `ref_fusion` | fusion of optics and IMUs | `segments`, `paired`, `dropout`, `calibration`, `imu_opening`, `smoothness`, `rest` | §9, §11.1, §11a |
| `ref_landmarks` | point marking | `landmark_errors`, `frame_errors`, `marking_summary`, `hold_attribution` | §10 |
| `ref_sampling` | frame rate and filter bias | `peaks`, `bias`, `peak_ratio_open`, `spectrum_unfiltered` | §11.2 |
| `ref_imu_lever`, `ref_imu_accel` | IMU lever arm, accelerometer | `lever`, `repeatability`, `accel` | §11a |
| `ref_camerafree`, `ref_hinge` | camera-free estimators, hinge models | `cf_val_segments`, `cf_val_noninferiority`, `hinge`, `hinge_diff` | §11b |
| `ref_budget` | error budget per participant | `budget`, `marking_holds`, `marking_causes`, `marking_gap` | §11b |
| `ref_assoc`, `ref_assoc_cohort` | frame association under faults | `lag`, `fault_runs`, `limits`, `summary` | §11e |
| `ref_cal_repeat` | calibration repeatability | `pivot_runs`, `imu_runs`, `summary` | §11f |
| `ref_diagnostics` | stored diagnostics | `frame_timing`, `frame_gaps`, `mounting_*`, `dyncal_*` | §11k |

<a id="3-clock-and-camera-frame-timing-v1-v6-vd19"></a>

## 3. Clock and camera frame timing

Two recordings can only be compared at the same instant. A moving jaw turns a time error into a
position error. At 100 mm/s, an error of 1 ms gives 0.1 mm. The two systems ran on independent <!-- num-ok: definition -->
clocks, so their times are linked afterwards. Both saw the pointer being waved at the start and at the end of the
take, and only one shift and one rate make the two pointer motions coincide.

### 3.1 Camera frame times

A frame shows the scene averaged over its exposure. JTS-MM therefore stamps it at the middle of the
exposure, half of 12 ms after the camera trigger, <!-- num-ok: method parameter -->

```math
t_S = t_{\mathrm{trig,cam0}} + \tfrac12\,t_{\exp}.
```

### 3.2 Time model and sync windows

The Qualisys time follows from the JTS-MM time by an offset $c$ and a drift $\alpha$ (γ in the
paper), the small difference in speed of the two clocks,

```math
t_Q = t_S + c + \alpha\,(t_S - t_{\mathrm{ref}}).
```

$t_{\mathrm{ref}}$ is the mean time of the pointer frames. The start window lies in the first landmark
hold and the end window in the last free motion. Each covers the time in which the pointer is visible,
padded by 0.5 s. <!-- num-ok: method parameter -->

### 3.3 Coarse estimates: visibility edges and angular-speed correlation

The precise fit needs a good start value. Two estimates give it without a registration.

- **Edges.** The times at which the pointer appears and disappears are matched between the systems,
  and a robust line through the pairs gives $c$ and $\alpha$.
- **Angular speed.** How fast the pointer turns does not depend on the coordinate frame. The squared
  angular speeds are shifted against each other until they correlate best, within ±0.3 s of the edge lag. <!-- num-ok: method parameter -->

### 3.4 Joint fine fit with the registration (primary clock)

Two poses can only be compared after one world frame is mapped onto the other, and that mapping is
unknown as well. The fit therefore looks for the clock and the mapping together. It moves the
JTS-MM pointer into the Qualisys world and changes both until the two pointers agree best. Poor
frames get less weight, so single outliers do not steer the result.

The Qualisys poses are interpolated by a spline $\hat T_Q$ that never bridges a gap. The residual of
pointer frame $i$ holds the position and the rotation difference, each divided by its scatter,

```math
r_i =
\begin{bmatrix}
\big(p(X\,T_{S,\mathrm{CT}}(t_i)\,Y_{\mathrm{CT}}) - p(\hat T_{Q,\mathrm{CT}}(t_i'))\big)/\sigma_p \\[2pt]
\mathrm{Log}\big(R(\hat T_{Q,\mathrm{CT}}(t_i'))^\top R(X\,T_{S,\mathrm{CT}}(t_i)\,Y_{\mathrm{CT}})\big)/\sigma_R
\end{bmatrix},
\qquad
t_i' = t_i + c + \alpha\,(t_i - t_{\mathrm{ref}}),
```

and $(c, \alpha, X, Y_{\mathrm{CT}})$ minimise the Huber-weighted sum of squares. Given $X$, the
registration $Y_b$ of the head and jaw arrays is the robust mean of
$(X\thinspace T_{S,b})^{-1}\thinspace \hat T_{Q,b}$ over the sync windows.

The scales start at $\sigma_p$ = 0.3 mm and $\sigma_R$ = 0.15° and are re-estimated from round 2 of at most five. <!-- num-ok: method parameter -->
The Huber constant is 2.5, and residuals beyond $10\thinspace \sigma$ are rejected.

### 3.5 Clock uncertainty

How well do the data fix the clock? For each sync window $w$, one step gives the extra time shift that
would explain the remaining residuals best. With the derivative $j_i$ of a residual with respect to time,

```math
\hat\delta_w = -\frac{\sum_i j_i^\top r_i}{\sum_i j_i^\top j_i},
\qquad j_i = \frac{\partial r_i}{\partial t'} .
```

Neighbouring residuals resemble each other, so many frames hold less information than the same number of
independent ones. The standard error (SE) accounts for this with the Newey–West method, also called HAC
([an07 §17.4](an07_statistics.md)). With two windows at $t_1$ and $t_2$, the SE of the drift is

```math
\mathrm{SE}_\alpha = \frac{\sqrt{\mathrm{SE}_1^2 + \mathrm{SE}_2^2}}{t_2 - t_1}.
```

**Result.** The drift was 13.5 / 12.2<!-- \numClockDriftPOne \numClockDriftPTwo --> ppm with an SE of
4.6 / 4.4<!-- \numClockDriftSePOne \numClockDriftSePTwo --> ppm. The offset had an SE of
0.54 / 0.59 ms<!-- \numClockOffsetSePOne \numClockOffsetSePTwo -->, about 0.05 mm at 100 mm/s. <!-- num-ok: rounded, as in the Sensors paper -->

### 3.6 Sliding-window lag lines (checks of the affine model)

A constant drift is an assumption. To test it, the remaining lag is estimated in 15 s windows over the <!-- num-ok: method parameter -->
whole take. A line through these lags should reproduce the fitted drift and pass near zero.

### 3.7 Clock variants, pre-registered criteria and the choice

The pointer-only fit was compared with a joint fit of all bodies, a two-stage fit, a mixture of both,
another outlier weight and two sliding-window models. Three criteria decide. None of them looks at the agreement
of the jaw motion.

1. The lag in every sync window is at most 1 ms. <!-- num-ok: pre-specified criterion -->
2. The two window lags agree within twice their combined SE.
3. The drift from the sliding windows agrees with the fitted drift within twice the combined SE.

The pointer-only fit is taken if it passes, otherwise the two-stage fit if that passes, otherwise the
pointer-only fit. In T2 every variant fails the third criterion, so the pointer-only fit stays.

**Sensitivity of T2.** An erratum was planned if a sliding-window model changed a main value by
more than 0.3 mm or 0.3°. The largest change was <!-- num-ok: pre-specified criterion -->
0.002 mm<!-- \numClockRescoreMaxMmPTwo --> and 0.007°<!-- \numClockRescoreMaxDegPTwo -->.

### 3.8 Held-out validation of the clock and registration

The clock and the registration are tested on the movement tasks, which the fit never saw. The
residual lag of the jaw array was at most 2.0 / 1.7 ms<!-- \numClockLagResidTasksPOne \numClockLagResidTasksPTwo --> in any task.

| Held-out RMS difference | T1 | T2 |
|---|---|---|
| jaw array, position | 2.44 mm<!-- \numHeldoutMpPosPOne --> | 0.58 mm<!-- \numHeldoutMpPosPTwo --> |
| head array, position | 2.39 mm<!-- \numHeldoutHpPosPOne --> | 0.73 mm<!-- \numHeldoutHpPosPTwo --> |
| head array, rotation | 1.4°<!-- \numRefHeadHeldoutTotalPOne --> | 4.1°<!-- \numRefHeadHeldoutTotalPTwo --> |
| jaw array seen from the head array, position | 4.08 mm<!-- \numHeldoutRelPosPOne --> | 16.67 mm<!-- \numHeldoutRelPosPTwo --> |

**The last row** multiplies the rotation difference of the head array by the distance of about 0.2 m <!-- num-ok: hardware specification -->
between the arrays. It checks the body registration only. The motion result of §6 uses the marked
anatomical frames instead of $Y_b$.

**The Qualisys head cluster of T2 (VD31).** Its three markers lie nearly on one line, with a smallest
triangle height of 6.4 mm<!-- \numRefHeadHeightPTwo --> against 37.5 mm<!-- \numRefHeadHeightPOne --> in T1. Turning such a cluster about
its own line hardly moves the markers, so this rotation is poorly determined. Of the head rotation
difference, 1.3 / 4.0°<!-- \numRefHeadHeldoutLongAxisPOne \numRefHeadHeldoutLongAxisPTwo --> lie about this line. That is
10 to 20 times what random marker noise explains.

**Which system carries it.** The poses alone cannot tell, because the weak axis of the JTS-MM head
array lies within 9°<!-- \numRefHeadAxisAnglePOne --> of the same line. A post hoc check uses the gravity direction of the
head IMU as a third witness for the head tilt (VD45).

In T2 the IMU differs from the JTS-MM head array by 0.4°<!-- \numTiltImuJtsRmsPTwo --> and from the Qualisys head body
by 7.2°<!-- \numTiltImuQualisysRmsPTwo -->. The tilt part of the offset thus lies on Qualisys. The check does not see
a rotation about the vertical.

## 4. CT tip

The pointer turns a touch on a tooth into a point in space, if one knows where its tip lies relative
to its markers. Each system learns this from its own pivot calibration. The pointer is turned about its
resting tip, and the tip is the one point that does not move. The Qualisys tip was verified before use.

**Rule.** The own tip is primary if the pivot recording used the same body definition as the take,
with marker centroids within 1 mm. Otherwise it must be supported by estimates from the landmark holds, or <!-- num-ok: pre-specified criterion -->
the JTS-MM tip is used for both systems.

**Result.** The first condition holds. The centroids lie 0.01 / 0.05 mm<!-- \numTipPivotCentroidPOne \numTipPivotCentroidPTwo --> apart, and
the pivot offset is −0.51, 0.97, 0.37 mm<!-- \numTipPivotDx \numTipPivotDy \numTipPivotDz -->. The estimates from the teeth agree with it to a few
millimetres. The shared tip and the own origin serve as sensitivity (§6.5).

## 5. Reference quality

Qualisys is an instrument with its own errors. This section finds the frames in which its data are
unreliable and estimates how uncertain it is in the others.

### 5.1 Rigid-body consistency and the gate

The markers sit on a rigid plate, so their distances cannot change. When a measured distance does
change, a marker was seen wrongly and the pose of the plate is not to be trusted. A Qualisys frame is
left out when, for the head or jaw array,

- a marker is missing or gap-filled,
- an inter-marker distance deviates by more than 0.5 mm from its median, or <!-- num-ok: method parameter -->
- a marker residual exceeds 1.0 mm. <!-- num-ok: method parameter -->

The gate removes about 2 % of the movement frames in T1 and about a quarter in T2. <!-- num-ok: rounded, as in the Sensors paper -->
In the chewing of T2 it removes 53 %<!-- \numRefGatedChewPTwo -->. Results are stored with and without the gate.

### 5.2 Label correction

QTM, the Qualisys software, can swap two labels of the pointer (EV1). The marker triangle is nearly
isosceles, with sides of 60.1, 74.4, 75.9 mm<!-- \numCtSideOneTwoPOne \numCtSideOneThreePOne \numCtSideTwoThreePOne --> in T1, so both
labellings fit almost equally well. A swap turns the pointer by about half a turn and moves the tip by several
millimetres.

The reader corrects this when it loads a take. Each run of frames gets the labelling that fits the
measured geometry, or the one that continues a decided neighbour without a jump. It relabelled
7083 / 8128<!-- \numCtSwappedPOne \numCtSwappedPTwo --> of 26787 / 26978<!-- \numCtFramesPOne \numCtFramesPTwo --> pointer frames. Another
661 / 113<!-- \numCtUndecidedPOne \numCtUndecidedPTwo --> stayed undecided and are flagged. The head and jaw arrays are not ambiguous.

### 5.3 Viewing direction and marker geometry

The image of a flat marker shifts with the viewing angle, so the distance errors are also stored per
viewing direction. The triangle height of each cluster shows how well its rotation is determined.

### 5.4 Marker noise and the reference uncertainty $\sigma_{\mathrm{ref}}$

How much of a measured difference can Qualisys itself explain? The scatter of the inter-marker
distances shows how noisy a single marker is. The simulation then adds such noise to the markers many times,
computes the poses again, and looks how far the jaw moves although nothing really moved.

A distance $\Delta_{jk}$ (as deviation from its median) contains the noise of two markers, so one marker
has per axis

```math
\hat\sigma_m = \frac{\mathrm{SD}\{\Delta_{jk}(t)\}_{j<k,\,t}}{\sqrt2}.
```

Each random draw $k$ disturbs the poses of the head and jaw array by $\Delta H_k$ and $\Delta J_k$, which
changes the jaw-in-head motion to

```math
M_k = F_{\max}^{-1}\,\Delta H_k^{-1}\,(T_{Q,\mathrm{HP}}^{-1}T_{Q,\mathrm{MP}})\,\Delta J_k\,F_{\mathrm{mand}}.
```

$\sigma_{\mathrm{ref}}$ is the RMS displacement at the incisor, at the condyle points and in rotation
over 200 draws and up to 100 frames per segment.

**When it fails.** The model treats the noise as independent from frame to frame. Above
6 Hz<!-- \numFusionSmoothHz --> the Qualisys head orientation scattered by only
0.53 / 0.31<!-- \numRefNoiseRatioHeadPOne \numRefNoiseRatioHeadPTwo --> of the predicted SD (VD34). The model thus overstates the Qualisys
part, most of all in T2.

## 6. Primary outcome, error budget and frame alignment

### 6.1 Per-frame outcome

The jaw motion that matters is the motion of the lower jaw relative to the head. It follows from the
two array poses and from where the teeth sit in each array. Head movement and the choice of the world
frame drop out. For system $s$ in its own anatomical frames,

```math
M_s = F_{\max,s}^{-1}\,T_{s,\mathrm{HP}}^{-1}\,T_{s,\mathrm{MP}}\,F_{\mathrm{mand},s},
\qquad s \in \{S, Q\}.
```

[an02 §3](an02_frames_and_kinematics.md) defines the anatomical frames. At every JTS-MM frame time, three differences are taken.

- **Incisor:** $e = p(M_S) - p(M_Q)$.
- **Condyle points:** $M_S\thinspace c_S - M_Q\thinspace c_Q$ with the condyle point $c$ of each system.
- **Rotation:** $\angle\big(R(M_S)\thinspace R(M_Q)^\top\big)$.

### 6.2 Per-segment agreement

Each segment gets the bias and SD per axis, the 3-D RMS and the bias-removed RMS of these
differences. The five movement tasks are pooled over their frames. The landmark holds and sync windows are reported but never pooled.

**Result.** In own frames the systems differ by 3.34 / 4.29 mm<!-- \numOwnIncisorPOne \numOwnIncisorPTwo --> at the incisor and
by 5.87 / 4.89°<!-- \numOwnRotationPOne \numOwnRotationPTwo --> in rotation (pooled RMS).

### 6.3 Error budget per segment

The difference between two instruments contains the errors of both. The budget asks how much is left
for JTS-MM after the Qualisys uncertainty of §5.4 is taken out. Independent errors add in their
variances,

```math
\sigma_{\mathrm{obs}}^2 = \sigma_{\mathrm{JTS}}^2 + \sigma_{\mathrm{ref}}^2,
\qquad
\hat\sigma_{\mathrm{JTS}} = \sqrt{\sigma_{\mathrm{obs}}^2 - \sigma_{\mathrm{ref}}^2}.
```

$\sigma_{\mathrm{obs}}$ is the bias-removed RMS of a segment in own frames. The two condyles are pooled
on both sides (EV13).

**How to read it.** A budget is adequate when $\sigma_{\mathrm{obs}}/\sigma_{\mathrm{ref}} \ge 3$, because
Qualisys then holds at most a ninth of the variance. When $\sigma_{\mathrm{ref}}$ reaches
$\sigma_{\mathrm{obs}}$, the JTS-MM part cannot be resolved and stays empty. §11b gives the values.

### 6.4 Frame alignment

Two markings of the same tooth never hit exactly the same point. The marking difference tilts and
shifts the anatomical frame by a constant amount, so it appears in every frame of the take. The alignment
(VD3) removes exactly this constant part and leaves the difference in tracking,

```math
M_Q(t) \approx A\,M_S(t)\,B .
```

$A$ and $B$ are fitted with the residual and weights of §3.4 on all movement tasks except the one that is
evaluated. A task thus never shapes its own alignment. Afterwards both systems carry the landmarks and
the rest pose of Qualisys, and the statistics of §6.2 are repeated.

**Result.** The aligned difference is 1.99 / 3.54 mm<!-- \numAlignedIncisorPOne \numAlignedIncisorPTwo --> at the incisor and
1.07 / 1.60°<!-- \numAlignedRotationPOne \numAlignedRotationPTwo --> in rotation. In T1 it lies almost entirely within the tasks. In T2 an
offset per task of 2.36 mm<!-- \numAlignedIncisorOffsetPTwo --> remains next to a scatter of
2.64 mm<!-- \numAlignedIncisorScatterPTwo -->.

### 6.5 Robustness, decomposition and attribution

- **Robustness.** The pooled outcome is recomputed for every clock variant (§3.7), for the other tips (§4)
  and with an alignment fitted on free motion alone (VD7).
- **Tracking only.** The Qualisys motion is mapped into the JTS-MM body frames and landmarks, which
  separates tracking from marking without the alignment.
- **Attribution.** Rank correlations relate the difference per frame to possible causes, such as the
  tag count and the jaw speed.

## 7. Cycle agreement

Users of the data mostly need one number per movement, such as how far the jaw opened.

### 7.1 Cycles and features

A cycle runs from the minimum before a peak of the Qualisys incisor signal to the minimum after it.
The signal is vertical in open-close and chewing, anterior in protrusion and lateral in laterotrusion.
The same windows are cut from both systems.

| Rule | Value |
|---|---|
| peak prominence | at least 0.3 of the range between the 5th and 95th percentile |
| cycle duration | at least 0.4 s <!-- num-ok: method parameter --> |
| return to the start (EV10) | within 20 % of the amplitude, open-close and chewing only <!-- num-ok: method parameter --> |
| completeness | tracked in both systems, no frame left out by the gate |

| Feature per cycle | Definition, relative to the cycle start |
|---|---|
| amplitude | largest displacement along the task direction |
| incisor excursion | largest 3-D distance of the incisor |
| rotation excursion | largest change of the rotation vector |
| condyle excursion | largest 3-D distance of a condyle point, larger side |
| peak speed | largest displacement between successive frames over the frame interval |

T1 has cycles in all four tasks, T2 only in open-close and protrusion. The peak speed mostly measures
the noise between frames, so it has no bound.

### 7.2 Feature agreement per participant and task

A small mean difference over a few cycles proves little, because it may be small by chance. The
equivalence margin turns the question around. It is the largest mean disagreement that the data do not rule
out. If even this value is smaller than what the application tolerates, the systems are equivalent
for that feature.

For the $n$ cycles of a task with mean difference $\bar d$ (the bias) and SD $s_d$, the margin (VD13) is

```math
m = \lvert\bar d\rvert + t_{0.975,\nu}\,\frac{s_d}{\sqrt{n_{\mathrm{eff}}}},
\qquad
n_{\mathrm{eff}} = n\,\frac{1-\hat\rho_1}{1+\hat\rho_1},
\qquad
\nu = \max(n_{\mathrm{eff}}-1,\,1),
```

with the quantile $t_{0.975,\nu}$ of the $t$ distribution. Successive cycles share slow errors. The
correlation $\hat\rho_1$ between neighbouring cycles, clipped to $[0, 0.99]$, therefore reduces $n$ to the
number $n_{\mathrm{eff}}$ of independent ones (EV6). With few cycles the margin is large even when the bias is small.

| Bound | Value | Origin |
|---|---|---|
| metrological | 0.5 mm<!-- \numBoundMetroMm -->, 0.5°<!-- \numBoundMetroDeg --> | validation plan |
| application | 2.0 mm<!-- \numBoundAppMm -->, 1.2°<!-- \numBoundAppDeg --> | about 5 % of the opening an exoskeleton has to allow <!-- num-ok: rounded, as in the Sensors paper --> |

The tables also hold limits of agreement, Lin's concordance and the intraclass correlation
([an07 §17](an07_statistics.md)).

**Result.** With the frames aligned, the median margin of the amplitude lies inside the application bound in both
participants and that of the incisor excursion only in T1. The margins of the rotation and condyle
excursions exceed it. The table in §9.5 gives the values.

### 7.3 Waveforms

Peak values can agree although the curves between them differ. The incisor coordinates and rotation
components of each cycle are therefore resampled to 101 points and compared as curves, also as
displacement from the cycle start (VD2).

- **SPM** (statistical parametric mapping) runs a $t$-test along the whole curve and corrects for the
  many points. It marks the phases with a systematic difference (paired, $\alpha$ = 0.05, at least 5 cycles).
- **Mean difference.** Its band uses the interval of §7.2 at every point (EV14).
- **CMC** (coefficient of multiple correlation) gives one similarity per pair of curves.

SPM treats successive cycles as independent, so its clusters are too liberal. Read them as the place
of a difference and judge its size by the band.

## 8. EMG and bench metrology

### 8a. EMG comparability

Do the two systems show the same muscle activity over a movement? The comparison looks at the shape
of normalized activation profiles. It cannot show agreement on the same contraction, because the
recordings are 7 days (T1) and 1 day (T2) apart.

| | JTS-MM | Delsys Trigno Avanti |
|---|---|---|
| Electrodes | two pre-gelled Ag/AgCl electrodes per channel | four parallel silver bars |
| Spacing | about 20 to 30 mm <!-- num-ok: hardware specification --> | 10 mm <!-- num-ok: hardware specification --> |
| Sampling | 4 kHz <!-- num-ok: hardware specification --> | 4370 or 2148 Hz, by sensor mode <!-- num-ok: hardware specification --> |
| Band used | 20 to 450 Hz<!-- \numEmgBandLow \numEmgBandHigh --> | the same |

**Time.** The Delsys base station starts the Qualisys recording, so Delsys samples share its time.
It was unclear whether they begin at the file start or at a trigger event 0.74 s later. <!-- num-ok: method parameter -->
Muscles act shortly before the jaw moves. A rule fixed before the comparison therefore takes the start for
which the jaw openers lead the jaw speed by 0 to 250 ms. In both takes this was the file start. <!-- num-ok: method parameter -->

**Processing.** Delsys signals are resampled to the JTS-MM rate with an 8th-order zero-phase low-pass
and a cubic spline. Both systems then run through the unchanged dataset chain
([an03 §2](an03_emg_processing.md)). The size of an sEMG signal depends on electrode and skin, so each
system is normalized to its own largest activity over the reference contractions and tasks. The Delsys
reference contractions were clenching, and opening as far as possible without resistance.

**Profiles.** The normalized envelope of each cycle is resampled to 101 points. A cycle is dropped for a
muscle when more than 10 % of its samples are masked. The mean profiles are compared by three measures. <!-- num-ok: method parameter -->

- **Pearson $r$** compares the shape, free of level and gain.
- **CMC** also reacts to the level. It is undefined when the profiles differ more in level than in
  shape.
- **SPM** tests the cycles of the two systems against each other (Welch, at least 3 per system).

**Muscles counted as active (VD11).** The 95th percentile of the envelope must reach the rest mean plus
3 SD and 5 % of the largest activity. <!-- num-ok: method parameter -->

**Result.** The median $r$ over the six muscles is
0.71 / 0.86<!-- \numEmgProfileROpenClosePOne \numEmgProfileROpenClosePTwo --> in open-close and
0.88 / 0.85<!-- \numEmgProfileRChewingPOne \numEmgProfileRChewingPTwo --> in chewing.

### 8b. Bench ladder: trueness, precision, accuracy

The bench ladder is the only test against a known length. Trueness asks whether the average of many
measurements is right. Precision asks how much single measurements scatter. A system can scatter little and
still be wrong, so both are needed.

An array rests in the slots of a printed ladder with a nominal spacing of 20 mm<!-- \numLadderStep --> while both systems
track it. The ladder stands along the camera axis or across it, near and far. With
the mean position $\bar p_k$ in slot $k$ and its nominal position $s_k$, the error of a step is

```math
\varepsilon_k = \lVert\bar p_{k+1} - \bar p_k\rVert - (s_{k+1} - s_k).
```

- **Trueness** is the mean step error with a $t$-based CI.
- **Precision** is the scatter within a slot. Separate 30 s takes give it per axis after a linear trend is removed. <!-- num-ok: method parameter -->
- **Accuracy** is the RMS distance of all still samples from their nominal position on the fitted
  ladder line. It contains both parts.
- **Scale error** is the slope of the measured over the nominal slot positions minus one.

A JTS-MM slot is a still stretch of at least 3 s with an SD of at most 0.25 mm per axis. <!-- num-ok: method parameter -->
The position is the centroid of the tag corners. Slot means use the central 80 % of the samples. <!-- num-ok: method parameter -->

**Result.** The mean step error of JTS-MM lies between
−0.26 and −0.12 mm<!-- \numLadderJtsmmFrontalFar \numLadderJtsmmFrontalNear -->, so it measures slightly short. Qualisys stays
within −0.05 to 0.06 mm<!-- \numLadderQualisysLateralFar \numLadderQualisysFrontalFar -->. The static precision of JTS-MM along the
camera axis at the far distance is 0.10 mm<!-- \numBenchPrecTriFarZ -->.

## 9. Optical and IMU fusion

Cameras and IMUs fail in opposite ways. The optical orientation does not drift over a take, but it
wanders by fractions of a degree within seconds. An IMU follows fast changes smoothly but slowly loses its
heading. The fusion lets the IMU carry the orientation from frame to frame and lets the optics hold it in place.

The analysis is secondary (VD8). Every setting comes from JTS-MM data, never from Qualisys. Every
task is scored with a calibration from the other tasks, called a fold.

| Estimator | Key | Orientation | Position |
|---|---|---|---|
| Optics alone | `F0` | interpolated between frames (SLERP) | linear |
| IMU alone | `I` | IMU with the calibration below | optical |
| Complementary filter | `F1` | causal, fixed gain | optical |
| **Kalman smoother** | `F2` | error-state Kalman filter, smoothed | optical |
| Kalman smoother + position | `F2P` | as `F2` | fused with the accelerometer |
| Head IMU only | `F2_head` | head as `F2`, jaw optical | optical |

The suffix `_causal` marks a filter that uses only past samples. The suffix `_intake` marks an IMU
mounting fitted in the take instead of the hand-eye mounting (VD51).

### 9.1 Calibration (per leave-one-task-out fold, JTS-MM optical only)

The IMU reports the orientation of its chip in a world frame of its own. Before it can help, three
things must be known. These are how the chip sits on the array, how its world lies relative to the
camera, and by how much its clock lags. The optical orientation of an array then follows from

```math
R_{\mathrm{opt}}(t) = \mathrm{Exp}\big(w\,(t - t_{\mathrm{ref}})\big)\;Z\;R_{\mathrm{imu}}(t + \lambda)\;X_{\mathrm{m}} ,
```

where $\mathrm{Exp}$ turns a rotation vector into a rotation. The mounting $X_{\mathrm{m}}$ is fixed by
the hand-eye calibration before the take. The world alignment $Z$, the slow drift $w$ and the lag
$\lambda$ are fitted robustly on the sync windows and the other movement tasks. The lag is pooled over both IMUs.

A filter also needs to know how far to trust each sensor (VD1).

| Setting | Taken from |
|---|---|
| optical noise | short-term part of the calibration residual, at least the rest value |
| IMU noise | growth of the residual with time, at least the rest value |
| drift prior and random walk | fitted drift and its SE, floor 0.25°/min <!-- num-ok: method parameter --> |
| weight per frame | reprojection error, number of tags and cameras |
| innovation gate | 99.9 % quantile of $\chi^2_3$ <!-- num-ok: method parameter --> |

The settings were re-computed once for run v18, with the mounting fitted in the take. The optical noise
during motion was 2 to 7 times its rest value. Most of the noise that the filter assigns to the IMU is thus
slowly wandering optical error.

### 9.2 Optics alone, complementary filter and Kalman smoother

A Kalman filter repeats two steps. It first predicts the next orientation from the IMU. When an
optical frame arrives, it moves the prediction toward that frame, more when the prediction is uncertain and
less when the frame is noisy. The smoother then runs backward through the take, so each estimate uses
the samples before and after it. That is only possible offline.

**Prediction.** The IMU increment between two optical frames, seen in the array, is
$D_{ab} = X_{\mathrm{m}}^\top R_{\mathrm{imu}}(t_a+\lambda)^\top R_{\mathrm{imu}}(t_b+\lambda)\thinspace X_{\mathrm{m}}$. The state holds
the orientation $R$ and the drift rate $b$. Over the interval $\Delta t$ they and the covariance $P$ of their errors become

```math
R^- = \mathrm{Exp}(b\,\Delta t)\,R\,D_{ab},\qquad
P^- = F P F^\top + Q,\qquad
F = \begin{bmatrix} I & \Delta t\,I\\ 0 & I\end{bmatrix},\qquad
Q = \begin{bmatrix}\big(q_\theta\Delta t + q_b\tfrac{\Delta t^3}{3}\big)I & q_b\tfrac{\Delta t^2}{2}I\\ q_b\tfrac{\Delta t^2}{2}I & q_b\Delta t\,I\end{bmatrix},
```

with the IMU noise $q_\theta$ and the random walk $q_b$ of the drift.

**Correction.** The innovation $y$ is the rotation from the prediction to the optical frame. The gain
$K$ decides how much of it is applied,

```math
y = \mathrm{Log}\big(R_{\mathrm{opt}}\,(R^-)^\top\big),\qquad
K = P^- H^\top \big(H P^- H^\top + s_k\Sigma_{\mathrm{opt}}\big)^{-1},\qquad H = [\,I\ \ 0\,],
```

with the optical noise $\Sigma_{\mathrm{opt}}$ and the weight $s_k$ of the frame. A frame whose innovation is
implausibly large for its uncertainty is not used (the gate above).

**Complementary filter.** It applies a fixed share $1 - e^{-\Delta t/\tau}$ of $y$ at every frame, with
the time constant $\tau$ from the noise settings. It is simpler but cannot react to a poor frame.

### 9.3 Position fusion

The accelerometer can bridge the position between optical frames and across gaps. It also feels
gravity, which is more than ten times larger than typical jaw accelerations. The filter (VD6) removes gravity with
the IMU orientation and turns the acceleration $u$ into the camera frame. Per axis it carries position,
velocity and accelerometer bias,

```math
x_{k+1} = \begin{bmatrix}1 & \Delta t & -\tfrac12\Delta t^2\\ 0 & 1 & -\Delta t\\ 0 & 0 & 1\end{bmatrix} x_k
+ \begin{bmatrix}\tfrac12\Delta t^2\\ \Delta t\\ 0\end{bmatrix} u_k .
```

The optical position is the measurement. Its noise comes from the scatter at rest, and the process noise
from the difference between IMU and optical acceleration on the training frames.

**When it fails.** A tilt error of 1° leaks about 171 mm/s² of gravity into the acceleration. The bias <!-- num-ok: definition -->
state absorbs only the slow part. The offset between IMU and array origin is neglected.

### 9.4 Evaluation

- **Outcome.** The measures of §6 in own frames and with frames aligned. The alignment uses the
  optics alone, so fusion never shapes it.
- **Change per sample.** The error minus that of the optics alone, with a bootstrap CI over
  1 s<!-- \numFusionBlockS --> blocks.
- **Dropouts.** Optical gaps of 0.1 to 2 s are cut into every held-out task and scored inside the gaps. <!-- num-ok: method parameter -->
- **Rest (VD48).** The calibration then uses the sync windows and all movement tasks (§11j).

**Result** (frames aligned, median over the held-out tasks).

| Difference to Qualisys | T1 | T2 |
|---|---|---|
| incisor, optics alone | 2.02 mm<!-- \numFusionOpticalIncisorPOne --> | 3.55 mm<!-- \numFusionOpticalIncisorPTwo --> |
| incisor, Kalman smoother | 0.84 mm<!-- \numFusionKalmanIncisorPOne --> | 2.89 mm<!-- \numFusionKalmanIncisorPTwo --> |
| incisor, causal filter | 0.93 mm<!-- \numFusionCausalIncisorPOne --> | 2.89 mm<!-- \numFusionCausalIncisorPTwo --> |
| incisor, smoother + position | 0.78 mm<!-- \numFusionPositionIncisorPOne --> | 2.93 mm<!-- \numFusionPositionIncisorPTwo --> |
| rotation, optics alone | 1.06°<!-- \numFusionOpticalRotationPOne --> | 1.62°<!-- \numFusionOpticalRotationPTwo --> |
| rotation, Kalman smoother | 0.45°<!-- \numFusionKalmanRotationPOne --> | 1.31°<!-- \numFusionKalmanRotationPTwo --> |
| incisor in 0.5 s<!-- \numDropoutGap --> gaps, optics interpolated | 5.4 mm<!-- \numDropoutOpticalHalfPOne --> | 6.6 mm<!-- \numDropoutOpticalHalfPTwo --> |
| incisor in 0.5 s<!-- \numDropoutGap --> gaps, smoother + position | 1.3 mm<!-- \numDropoutPositionHalfPOne --> | 4.3 mm<!-- \numDropoutPositionHalfPTwo --> |

Fusing the position as well adds little, but it bridges gaps. The gate (VD44) rejected at most
0.9 / 4.5 %<!-- \numGatedTaskHeadMaxPOne \numGatedTaskHeadMaxPTwo --> of the head frames in a
held-out task.

### 9.5 Head IMU only and fused ranges of motion

Both analyses were planned before computing (VD42).

**Head IMU only.** A reference for a model that takes the jaw IMU as input must not contain that IMU.
With the head IMU alone, the incisor difference changes by
−0.88 / −0.36 mm<!-- \numFusionPairedHeadIncisorPOne \numFusionPairedHeadIncisorPTwo --> per sample, against
−0.92 / −0.37 mm<!-- \numFusionPairedIncisorPOne \numFusionPairedIncisorPTwo --> with both. The
incisor gain therefore comes from the head array. The rotation gains less.

**Fused ranges of motion.** The cycle features of §7 are recomputed with the smoothed poses on the same
cycles.

| Margin, optics to fused | T1 | T2 |
|---|---|---|
| amplitude | 1.1 to 0.4 mm<!-- \numMarginAmpAlignedPOne \numMarginAmpFusedPOne --> | 1.8 to 2.3 mm<!-- \numMarginAmpAlignedPTwo \numMarginAmpFusedPTwo --> |
| incisor excursion, optics only | 1.3 mm<!-- \numMarginExcursionAlignedPOne --> | 3.4 mm<!-- \numMarginExcursionAlignedPTwo --> |
| rotation excursion | 2.1 to 0.9°<!-- \numMarginRotationAlignedPOne \numMarginRotationFusedPOne --> | 2.5 to 3.0°<!-- \numMarginRotationAlignedPTwo \numMarginRotationFusedPTwo --> |
| condyle excursion | 3.4 to 0.9 mm<!-- \numMarginCondyleAlignedPOne \numMarginCondyleFusedPOne --> | 3.6 to 4.5 mm<!-- \numMarginCondyleAlignedPTwo \numMarginCondyleFusedPTwo --> |
| pairs of task and feature inside the application bound | 7 to 15<!-- \numEquivAlignedNPOne \numEquivFusedNPOne --> of 16<!-- \numEquivPairsNPOne --> | 3 to 1<!-- \numEquivAlignedNPTwo \numEquivFusedNPTwo --> of 8<!-- \numEquivPairsNPTwo --> |

**Why T2 gets worse.** The fusion shortens the protrusion in both participants. The bias of the
protrusion amplitude goes from 1.57 to −0.49 mm<!-- \numProtAmpBiasAlignedPOne \numProtAmpBiasFusedPOne --> in T1 and from
−1.33 to −3.10 mm<!-- \numProtAmpBiasAlignedPTwo \numProtAmpBiasFusedPTwo --> in T2. In T1 this removes an overestimate, which came from noise
between frames. In T2 the optics already fell short of Qualisys.

After the same 3 Hz<!-- \numRangeLowpassHz --> low-pass on all signals, the optics of T2 still reached only
80 %<!-- \numRangeProtOpticalSharePTwo --> of the Qualisys protrusion. The shortfall thus predates the fusion. With the head
cluster of T2, the data cannot show which system is right.

**Consequence.** Ranges of motion from two systems should be compared only after the same filtering. The
dataset keeps its optical poses.

## 10. Point-marking accuracy

How far apart do the two systems place the same tooth? Both recorded the same pointer holds, so the
difference contains the two tip calibrations and the registration of the bodies. The palpation is not part of
it, because the pointer touched one spot for both.

### 10.1 Registration of the body frames between the systems

A JTS-MM landmark must first be carried into the Qualisys body frame. The $X$ of §3.4 is not exact
enough for this, because the pointer was waved about a point near its tip.

$X$ is therefore refitted from the two pointer tips in the sync windows, which moves it by
16 / 9 mm<!-- \numRegXSyncShiftPOne \numRegXSyncShiftPTwo -->. The body registration $Y_b$ is then the robust mean of
$(X\thinspace T_{S,b})^{-1}\thinspace T_{Q,b}$ over all frames outside the sync windows. No landmark enters.

### 10.2 Point error with CIs

A landmark $p_n$ is the median pointer tip over the part of its hold in which the pointer was still in
both systems (EV2). Its difference along the Qualisys anatomical axes $F$ is

```math
e_n = F^\top\big(Y_b^{-1}\,p^S_n - p^Q_n\big).
```

The CI comes from a bootstrap that redraws short blocks of frames, because neighbouring frames are similar.

**Result.** The RMS over the six tooth points is 8.8 / 7.5 mm<!-- \numMarkPointTeethPOne \numMarkPointTeethPTwo -->. Over the two
condyle points it is 11.5 / 15.6 mm<!-- \numMarkPointCondylePOne \numMarkPointCondylePTwo -->.

### 10.3 Summaries free of the registration

- **Tooth distances.** The distances between the teeth of one body differ by only
  2.9 / 3.6 mm<!-- \numMarkToothDistPOne \numMarkToothDistPTwo --> RMS. Most of the point error is thus a shift common to all teeth.
- **Anatomical frames.** The maxillary frames differ by 3.6 / 7.7°<!-- \numMarkFrameMaxPOne \numMarkFrameMaxPTwo --> and the
  mandibular frames by 6.6 / 10.2°<!-- \numMarkFrameMandPOne \numMarkFrameMandPTwo -->. The alignment of §6.4, which uses only the
  motion, gives maxillary offsets of 4.6 / 8.7°<!-- \numMotionFrameMaxPOne \numMotionFrameMaxPTwo --> (EV4).
- **Effect at rest.** The two markings place the incisor of the same rest pose
  2.0 / 3.5 mm<!-- \numMarkRestOffsetPOne \numMarkRestOffsetPTwo --> apart.

### 10.4 Static precision and $\sigma_{\mathrm{ref}}$

- **Static precision.** The median distance of the tip positions of a hold from their median is
  1.0 / 1.3 mm<!-- \numMarkPrecJtsmmPOne \numMarkPrecJtsmmPTwo --> for JTS-MM and 0.15 / 0.27 mm<!-- \numMarkPrecQualisysPOne \numMarkPrecQualisysPTwo --> for Qualisys.
- **Qualisys uncertainty.** The simulation of §5.4, extended to the pointer and its tip, gives
  0.7 / 2.2 mm<!-- \numMarkSigmaRefTeethPOne \numMarkSigmaRefTeethPTwo --> for the teeth. It cannot explain the difference.

## 11. IMU alone, sampling, EMG relevance and the dataset chain

### 11.1 IMU alone

Could the IMUs replace the cameras for the opening angle (VD10)? Here they get no optical correction
in the scored task, only the calibration of §9.1 from the other tasks. The opening angle is the part of the
jaw rotation about the lateral axis $y$ since the system's own mean rest pose $\bar R_{\mathrm{rest}}$,

```math
\theta = \big[\mathrm{Log}\big(R(M)\,\bar R_{\mathrm{rest}}^\top\big)\big]_y .
```

**Result.** The difference to Qualisys is
0.52 / 1.53°<!-- \numOpenImuQualisysRmsePOne \numOpenImuQualisysRmsePTwo --> RMS for the IMUs and
1.25 / 1.49°<!-- \numOpenOpticalQualisysRmsePOne \numOpenOpticalQualisysRmsePTwo --> for the optics (median over the tasks).

### 11.2 Rate and filter bias

A low-pass and a low frame rate round off short peaks, so fast movements look slower than they are
(VD9). To measure this, the same Qualisys motion is processed twice, once like the dataset and once at
the full rate. The peak opening velocity of each open-close cycle is compared.

| Chain | Rate | Low-pass | Derivative window |
|---|---|---|---|
| dataset chain | JTS-MM frame times | 6 Hz | 0.15 s <!-- num-ok: method parameter --> |
| comparison | 200 Hz | 20 Hz | 0.035 s <!-- num-ok: method parameter --> |

**Result.** The median ratio is 0.88<!-- \numPeakRatioOpenPOne --> in T1, CI [0.87, 1.10]<!-- \numPeakRatioOpenPOneCI -->, and 0.76<!-- \numPeakRatioOpenPTwo -->
in T2, CI [0.74, 0.82]<!-- \numPeakRatioOpenPTwoCI -->.

**Spectrum.** A camera cannot show movement above half its frame rate, the Nyquist frequency of 20 Hz here. <!-- num-ok: method parameter -->
The power of the opening rate above it comes from the unfiltered Qualisys angle minus the noise floor
at rest (EV7). Its share is at most 0.068 / 0.329<!-- \numBandAboveTwentyMaxPOne \numBandAboveTwentyMaxPTwo --> in any task. It still contains marker
noise.

### 11.3 EMG relevance and CMC

§8a gives the rule for active muscles and the case of an undefined CMC.

### 11.4 Agreement after the dataset chain

The agreement of §6 is also computed after the pose processing of the dataset (VD12). It bridges gaps
of at most 0.5 s and applies a zero-phase 6 Hz low-pass, to both systems or to JTS-MM alone. <!-- num-ok: method parameter -->

## 11a. Hand-eye mounting, lever arm, smoothing, accelerometer

### Hand-eye mounting

The mounting is the rotation between the IMU chip and its array. The hand-eye calibration finds it by
turning the array in front of the cameras. Each rotation is seen by both sensors, and only one mounting makes
them agree. Each take uses the last such recording before it (VD14).

A mounting fitted within the take is unreliable, because the head turns little in the training tasks. It was off by
38 / 93°<!-- \numMountIntakeHeadPOne \numMountIntakeHeadPTwo --> for the head IMU and 8.7 / 9.9°<!-- \numMountIntakeJawPOne \numMountIntakeJawPTwo --> for the
jaw IMU. With it, the fused rotation differs from Qualisys by
0.47 / 1.53°<!-- \numFusionIntakeRotationPOne \numFusionIntakeRotationPTwo -->.

> [!TIP]
> Record a new hand-eye calibration whenever an IMU is remounted. Between the two sessions the head
> IMU was remounted and its mounting turned by 176°<!-- \numLeverMountChangeHead -->.

### IMU lever arm

An IMU that sits off the centre of an array feels extra acceleration when the array turns. The farther
out it sits, the more it feels. This makes its position on the array, the lever arm $r$, measurable (VD15). The
accelerometer comparison below needs it. While the array is turned by hand, the accelerometer reads

```math
f = R_{\mathrm{m}}^\top\,R_{wb}^\top\big(\ddot p_b + \ddot R_{wb}\,r - g_w\big) + b_f ,
```

with the mounting rotation $R_{\mathrm{m}}$, the optical pose $(R_{wb}, p_b)$, gravity $g_w$ and a sensor bias
$b_f$. This is linear in $r$, $g_w$ and $b_f$ and is solved by least squares over all frames. Poses and
accelerations are low-passed at 6 Hz, because the second derivative amplifies noise. <!-- num-ok: method parameter -->

**Result.** The estimates of the two sessions differ by 5 mm<!-- \numLeverJawRepeat --> for the jaw IMU and
4 mm<!-- \numLeverHeadRepeat --> for the head IMU.

### Smoothing and jitter

Does the fusion do more than smooth (VD16, VD18)? A simple low-pass of the optics is the control, zero-phase at
6 Hz<!-- \numFusionSmoothHz --> with order four. Jitter is the part of the difference to Qualisys above this frequency.

**Result.** In open-close, the low-pass leaves an incisor difference of
1.57 / 3.31 mm<!-- \numSmoothErrLowpassOpenClosePOne \numSmoothErrLowpassOpenClosePTwo --> and the smoother
0.83 / 2.88 mm<!-- \numSmoothErrKalmanOpenClosePOne \numSmoothErrKalmanOpenClosePTwo -->. Most of the gain thus lies below the cut-off, in
the slow wander that this low-pass cannot remove.

### Accelerometer against Qualisys

The second derivative of the Qualisys position gives an independent acceleration at the site of the
IMU (VD17). The accelerometer should read the same, plus gravity and its bias,

```math
f(t + \lambda) = R\,R_{Q,b}(t)^\top\big(\ddot p(t) - g_Q\big) + b_f,
\qquad \lVert g_Q\rVert = 9806.65\ \mathrm{mm/s^2},
```

with $p(t)$ the IMU site carried by the Qualisys body and $R$ a constant rotation. $R$, $g_Q$, $b_f$ and
the lag are fitted leave-one-task-out.

**Result.** For the jaw IMU, the dynamic acceleration differs by
132 / 172 mm/s²<!-- \numAccelErrJawPOne \numAccelErrJawPTwo --> RMS, against a signal of
718 / 660 mm/s²<!-- \numAccelRefJawPOne \numAccelRefJawPTwo --> (below 6 Hz, median over the tasks). <!-- num-ok: method parameter -->

## 11b. Camera-free estimators, hinge models, error budget, EMG side check

### Camera-free estimators against Qualisys

[an04](an04_imu_processing.md) defines estimators that follow the jaw with the two IMUs and no camera.
Here they run on the comparison takes and are scored against Qualisys (VD20). The analysis is exploratory.

- **Scoring.** All trajectories pass the dataset chain. The error is the opening angle since each
  system's own closed pose, or the incisor position, with frames aligned. Free motion is not scored.
- **Non-inferiority.** The question is whether an estimator is worse than the optics by more than a
  tolerated amount. It is non-inferior when the upper CI bound of the difference in absolute error stays
  below 0.5° or 1.0 mm. <!-- num-ok: pre-specified criterion -->

| RMSE against Qualisys | T1 | T2 |
|---|---|---|
| opening, optics | 1.06°<!-- \numCfOpenRmseOpticalPOne --> | 1.29°<!-- \numCfOpenRmseOpticalPTwo --> |
| opening, heading calibrated once (`E2b`) | 0.68°<!-- \numCfOpenRmseCalibratedPOne --> | 1.50°<!-- \numCfOpenRmseCalibratedPTwo --> |
| opening, reset at each rest pose (`E3b`) | 1.02°<!-- \numCfOpenRmseAnchoredPOne --> | 1.08°<!-- \numCfOpenRmseAnchoredPTwo --> |
| incisor, optics | 1.5 mm<!-- \numCfIncRmseOpticalPOne --> | 3.6 mm<!-- \numCfIncRmseOpticalPTwo --> |
| incisor, translation model per user (`E4own`) | 7.1 mm<!-- \numCfIncRmseOwnPOne --> | 5.5 mm<!-- \numCfIncRmseOwnPTwo --> |

Every rotation estimator is non-inferior to the optics. No translation estimator is.

### The dataset's hinge models on both systems

A simple exoskeleton treats the jaw as a door hinge. The real jaw also slides, so a hinge never fits
perfectly. Fitting the same hinge to both systems separates the two causes of the misfit (VD21). What both
systems show is anatomy, and what only JTS-MM shows is tracking error.

The incisor and both condyle points rotate about one axis from the start to the peak of each opening,

```math
\min_{n,s,\{\vartheta_i\}}\sum_{i,k}\big\lVert \mathrm{Rot}_{n}(\vartheta_i)(a_k - s) + s - b_{ik}\big\rVert^2 ,
```

with the axis direction $n$ through the point $s$, the angles $\vartheta_i$, and the point $k$ at the start
($a_k$) and in frame $i$ ($b_{ik}$). The axis is either free or fixed through the condyle points.

| Incisor residual, open-close | JTS-MM | Qualisys |
|---|---|---|
| free axis, T1 / T2 | 3.02 / 2.68 mm<!-- \numHingeFitJtsmmOpenPOne \numHingeFitJtsmmOpenPTwo --> | 1.82 / 1.19 mm<!-- \numHingeFitQualisysOpenPOne \numHingeFitQualisysOpenPTwo --> |
| axis through the condyle points, T1 / T2 | 8.58 / 5.67 mm<!-- \numHingeTmjJtsmmOpenPOne \numHingeTmjJtsmmOpenPTwo --> | 8.57 / 4.61 mm<!-- \numHingeTmjQualisysOpenPOne \numHingeTmjQualisysOpenPTwo --> |

The tracking error of JTS-MM inflates the residual of a free axis. Chewing has values for T1 only,
because the gate leaves no complete opening in T2. The fit uses unfiltered poses, so it shows the pattern
and not the size of the residual reported for the dataset.

### Error budget per participant

The table applies §6.3 to the incisor in the movement tasks (VD22, median over the tasks).

| Incisor, own frames | T1 | T2 |
|---|---|---|
| observed difference | 2.06 mm<!-- \numBudgetObsIncisorTasksPOne --> | 2.35 mm<!-- \numBudgetObsIncisorTasksPTwo --> |
| Qualisys part | 0.27 mm<!-- \numBudgetRefIncisorTasksPOne --> | 1.28 mm<!-- \numBudgetRefIncisorTasksPTwo --> |
| Qualisys share of the variance | 2 %<!-- \numBudgetShareIncisorTasksPOne --> | 30 %<!-- \numBudgetShareIncisorTasksPTwo --> |
| JTS-MM part | 2.05 mm<!-- \numBudgetJtsIncisorTasksPOne --> | 1.98 mm<!-- \numBudgetJtsIncisorTasksPTwo --> |

The budget is adequate in T1 but not in T2. There the noise model overstates the Qualisys share (§5.4),
so the JTS-MM part of T2 lies between the value given and the observed difference. The budget does not
contain the offset between the tasks of T2.

### EMG side check against Delsys

Were left and right electrodes swapped (VD23)? If the names are right, the left JTS-MM channel should resemble
the left Delsys sensor more than the right one. The check correlates the mean profiles $r$ of each JTS-MM side
(first letter) with each Delsys side (second letter),

```math
\mathrm{SI} = \tfrac12\big[r(R,R) + r(L,L) - r(R,L) - r(L,R)\big] \in [-2, 2].
```

The side index is +2 when the sides are as named, −2 when they are swapped, and near 0 when the data
cannot tell. Only laterotrusion is informative, because the two sides act differently there.

| Side index, movement to the left / right | T1 | T2 |
|---|---|---|
| temporalis | 1.60 / 1.63<!-- \numSideIndexTemporalisLeftPOne \numSideIndexTemporalisRightPOne --> | 0.66 / 0.73<!-- \numSideIndexTemporalisLeftPTwo \numSideIndexTemporalisRightPTwo --> |
| masseter | −0.09 / 0.02<!-- \numSideIndexMasseterLeftPOne \numSideIndexMasseterRightPOne --> | 1.71 / 1.67<!-- \numSideIndexMasseterLeftPTwo \numSideIndexMasseterRightPTwo --> |
| digastric | −0.03 / −0.01<!-- \numSideIndexDigastricLeftPOne \numSideIndexDigastricRightPOne --> | 0.16 / 0.16<!-- \numSideIndexDigastricLeftPTwo \numSideIndexDigastricRightPTwo --> |

No muscle looks swapped. The digastrics act together, so a check of the cable labels settled their
sides (EV12). Channel 3 is the right and channel 4 the left digastric ([an03 §1](an03_emg_processing.md)).

## 11d. Checks of the recording system

The next three sections test the recorder itself. [an20](an20_acquisition_quality.md) holds the same
checks for the dataset takes.

### 11e. Frame-trigger association under injected faults

A camera frame carries no trigger number, so the recorder has to work out which trigger caused it. If a
frame or a trigger event goes missing, the count could slip by one, and every later frame would be off by a
whole period. The test provokes such faults on purpose (VD26). The recorded streams of 4<!-- \numFaultTakes --> takes were
replayed through the recorder's own association code, with 10<!-- \numFaultSeeds --> random seeds per level.

| Fault | Tolerated without a wrong assignment |
|---|---|
| extra single camera drops | up to 50 %<!-- \numFaultDropTol --> |
| lost trigger events | up to 10 %<!-- \numFaultLossTol -->, their frames stay unassigned |
| late trigger events | up to 500 ms<!-- \numFaultDelayTol --> |
| burst of dropped frames | up to 20<!-- \numFaultBurstTol --> frames, fails at 29<!-- \numFaultBurstFail --> |
| jitter on the trigger time | SD up to 2.0 ms<!-- \numFaultTrigJitTol --> |
| jitter on the frame timestamps | SD up to 1 ms<!-- \numFaultSensJitTol --> |

- **At the failing burst,** 86 %<!-- \numFaultBurstWrong --> of the frames go to a wrong trigger on average. The gap can then
  exceed the 30 periods that the period counting bridges.
- **Without the period counting,** 100 %<!-- \numFaultCadenceOffWrong --> of the frames of camera 0 go to a wrong trigger.

Apart from bursts, the limits lie far above the conditions of the recordings. The longest gap of a recording,
about 20 periods, occurs once per take when camera 0 starts, which is close to the limit for bursts. Later gaps
span a few frames. The start-up itself is not tested.

**IMU lag.** The jaw IMU lags the optics by 3.4 / 4.9 ms<!-- \numImuCamLagPOne \numImuCamLagPTwo -->, from the angular speeds. This is
the IMU latency to quote. The lag of the fusion (§9.1) pools both IMUs and differs.

### 11f. Calibration repeatability

How much does a calibration change when it is simply repeated? Ten pivot calibrations of the pointer
and ten hand-eye calibrations of both IMUs were recorded in a row (VD27).

| Calibration | Scatter over the runs | Largest deviation from the mean |
|---|---|---|
| pointer tip, 3-D SD | 0.97 mm<!-- \numTipRepeatSd --> | 1.6 mm<!-- \numTipRepeatMax --> |
| jaw IMU mounting, RMS | 0.9°<!-- \numMountRepeatJaw --> | 1.2°<!-- \numMountRepeatJawMax --> |
| head IMU mounting, RMS | 0.8°<!-- \numMountRepeatHead --> | 1.1°<!-- \numMountRepeatHeadMax --> |

The pivot residual is 1.6 to 2.2 mm<!-- \numTipRepeatRmsMin \numTipRepeatRmsMax --> per run and grows slightly with the tilt of
the pointer.

### 11h. Single camera against stereo, the ladder scale error

One camera judges depth only from the apparent size and shape of a tag. Two cameras see it from two
directions and can triangulate. The ladder takes of §8b were also evaluated with one camera to show what the
second one adds (VD28).

| Measure | One camera | Two cameras |
|---|---|---|
| RMS from the ladder line | 1.4 to 2.8 mm<!-- \numBenchTruenessPnpMin \numBenchTruenessPnpMax --> | 0.35 to 0.79 mm<!-- \numBenchTruenessTriMin \numBenchTruenessTriMax --> |
| precision along the camera axis, far | 1.3 mm<!-- \numBenchPrecPnpFarZ --> | 0.10 mm<!-- \numBenchPrecTriFarZ --> |

The scale error of the two-camera system is −1.5 to −0.7 %<!-- \numBenchScaleTriMin \numBenchScaleTriMax --> relative to Qualisys on
the same ladder. A scale error explains 65 to 99 %<!-- \numBenchScaleShareMin \numBenchScaleShareMax --> of the squared deviation from the
nominal line. This points to the stereo calibration.

## 11i. Arrays, tags, head cluster, hinge floor and wording

These analyses are post hoc and descriptive. They run as scripts on the stored results.

- **Pose noise and lever arms (VD29).** A small tilt of an array moves a distant point a lot. The
  noise between frames, carried to the incisor in this way, is
  0.74 / 0.91 mm<!-- \numSigmaPIncisorRestPOne \numSigmaPIncisorRestPTwo --> at rest. The head array carries
  93 / 94 %<!-- \numCraShareIncisorRestPOne \numCraShareIncisorRestPTwo --> of its variance, because it lies far from the incisor.
- **Viewing angle of the tags (VD30).** The head tags are seen at
  50 / 66°<!-- \numTagIncidenceHpPOne \numTagIncidenceHpPTwo --> and the jaw tags at 18 / 19°<!-- \numTagIncidenceMpPOne \numTagIncidenceMpPTwo -->. These data
  cannot show whether this makes the head array noisier.
- **Hinge residual against noise (VD32).** Noise alone already gives a hinge residual. The 99th percentile
  of simulated Qualisys noise is the floor. The measured Qualisys residual is
  3.7 / 0.5<!-- \numHingeFloorFitRatioPOne \numHingeFloorFitRatioPTwo --> times this floor for the free axis and
  21.2 / 2.1<!-- \numHingeFloorTmjRatioPOne \numHingeFloorTmjRatioPTwo --> times for the axis through the condyle points.
- **Wording (VD33).** Figures and tables name Qualisys and Delsys instead of a "reference" and write
  "difference" where the true value is unknown. "Error" stays for the bench, for fixed terms such as
  RMSE and for code names.

## 11j. Rest against motion and task-matched effect ratios

Most of the difference to Qualisys needs no movement. If tracking errors came from motion, the two
systems would agree while the jaw is still. They do not, which this post hoc analysis shows (VD43).

| Measure | T1 | T2 |
|---|---|---|
| difference in the movement tasks over that at rest, incisor | 1.25<!-- \numMotionRestRatioIncisorPOne --> | 1.46<!-- \numMotionRestRatioIncisorPTwo --> |
| scatter of the JTS-MM incisor at rest, 3-D SD | 1.64 mm<!-- \numRestIncisorJtsPOne --> | 1.83 mm<!-- \numRestIncisorJtsPTwo --> |
| scatter of the Qualisys incisor at rest, 3-D SD | 0.12 mm<!-- \numRestIncisorQualisysPOne --> | 0.72 mm<!-- \numRestIncisorQualisysPTwo --> |
| share of the JTS-MM variance below 6 Hz<!-- \numRestSplitHz --> | 86 %<!-- \numRestIncisorLowSharePOne --> | 84 %<!-- \numRestIncisorLowSharePTwo --> |
| slow anterior wander, optics | 1.42 mm<!-- \numRestSlowJtsPOne --> | 1.44 mm<!-- \numRestSlowJtsPTwo --> |
| slow anterior wander, Kalman smoother | 0.90 mm<!-- \numRestSlowFusedPOne --> | 0.80 mm<!-- \numRestSlowFusedPTwo --> |

**Where the wander comes from (VD47).** The head array carries
91 / 92 %<!-- \numRestHeadSharePOne \numRestHeadSharePTwo --> of the slow anterior wander, mostly as a rotation about the line through its
two tags. A Kalman smoother with extra noise along this line removed the wander in neither take and was not
adopted (VD49).

**Effect ratios.** Is the measurement error small against what the dataset describes? The median range of
motion of the dataset is divided by the equivalence margin of the matching feature. With the median margin over the
tasks, the smallest ratio is 2.8<!-- \numEffectRatioMedianMin -->. With the margin of the matching task alone, two ratios fall
below two, the opening rotation in T1 and the condyle excursion in T2.

## 11k. Other additions and errata

The [change log](../../experiments/jtsmm_validation/change_log.md) defines each entry. The
[README of the study](../../experiments/jtsmm_validation/README.md#from-the-paper-to-the-code) maps it to the code.

Entries without a section of their own cover stored diagnostics (VD24), the tag model (VD35) and the
scaled hinge floor (VD36). Others cover the IMU and sEMG time stamps (VD37, VD38, VD40), the random seeds (VD39,
VD41) and the pivot calibration in both systems at once (VD46).

## 12. Views

The viewer shows these views in the domain "System validation" when it is opened on the validation
study. The set of the paper is in `experiments/jtsmm_validation/paper_systems.yaml`.

| Topic | Views |
|---|---|
| Clock (§3) | `val_sync_overview`, `val_sync_windows`, `val_sync_lag`, `val_sync_ct3d`, `val_sync_residuals`, `val_sync_combined` |
| Pointer tip (§4) | `val_tip`, `val_tip_holds` |
| Qualisys quality (§5) | `val_ref_quality`, `val_ref_angle`, `val_availability`, `val_table_calibration` |
| Motion (§6) | `val_kin_timeseries`, `val_kin_aligned_timeseries`, `val_kin_planes`, `val_kin_orient`, `val_kin_3d`, `val_kin_error_ecdf`, `val_motion_agreement`, `val_table_segments_both`, `val_table_segments_aligned_freemotion` |
| Robustness (§6.5) | `val_robustness`, `val_decomposition` |
| Cycles (§7) | `val_kin_waveforms`, `val_kin_agreement`, `val_table_features_both` |
| sEMG (§8a, §11b) | `val_emg_profiles`, `val_emg_timing`, `val_emg_mvc`, `val_emg_quality`, `val_emg_delta`, `val_emg_side`, `val_table_emg_agreement`, `val_table_emg_side`, `val_table_emg_bench` |
| Bench (§8b) | `val_bench`, `val_trueness`, `val_precision`, `val_table_ladder` |
| Fusion (§9, §11a) | `val_fusion_timeseries`, `val_fusion_segments`, `val_fusion_dropout`, `val_fusion_tau`, `val_fusion_spectrum`, `val_fusion_smoothing` |
| Marking (§10) | `val_marking_accuracy`, `val_marking_frames`, `val_marking_precision`, `val_marking_combined`, `val_digitization`, `val_table_marking`, `val_table_marking_gap` |
| IMUs, sampling (§11, §11a) | `val_imu_alone`, `val_sampling`, `val_table_filtered`, `val_imu_accel`, `val_table_imu_accel`, `val_table_imu_lever` |
| Fitness for purpose (§11b, §11j) | `val_camerafree`, `val_hinge`, `val_table_camerafree`, `val_table_hinge`, `val_table_fitness`, `val_errors_vs_effects` |
| Error budget (§6.3, §11b) | `val_error_budget`, `val_budget`, `val_table_budget` |
| Overview | `val_setup`, `val_table_methods`, `val_table_integrity` |

Further `val_table_*` views show the stored tables directly.

## 13. Limits

- **Two participants.** The values describe these two takes. They are no estimate for a population.
- **No ground truth in the participants.** Each difference contains the errors of both systems and of
  their registration. Only the bench has a known length.
- **Palpation is not tested.** Both systems recorded the same pointer holds.
- **The Qualisys data of T2 are weaker.** Its head markers lie nearly on one line, and the gate leaves
  no complete chewing or laterotrusion cycle.
- **sEMG is compared across sessions.** The profiles are comparable, not paired.
- **Single persons.** Their condyle and rotation excursions exceed the application bound with the optics
  alone.
- **Post hoc analyses** are marked as such. They describe and do not test.

## 14. Where it is in the code

Files without a folder are in `software/biomech/biomech/validation/`.

| Step | File |
|---|---|
| stage definitions | `stages.py`, `stages_ref.py`, `stages_camerafree.py` |
| segments, sync windows, trimming | `selection.py` |
| clock, frame times, clock variants | `sync.py` |
| registration and frame alignment | `registration.py` |
| pointer tip, landmarks, anatomical frames | `tip.py`, `landmarks.py`, `anatomy.py` |
| gate, marker noise, $\sigma_{\mathrm{ref}}$, budget | `quality.py`, `budget.py` |
| label swaps, Qualisys and Delsys readers | `software/biomech/biomech/io/reference.py` |
| motion difference, fusion scoring | `evaluate.py`, `kinematics.py` |
| cycles, margins, waveforms | `agreement.py` |
| sEMG comparison, side check | `emg.py`, `emg_side.py` |
| step ladder, repeatability, association | `trueness.py`, `calrepeat.py`, `assoc_faults.py` |
| fusion calibration and folds | `fusion.py` |
| fusion filters | `software/jtsmm/jtsmm/imu/fusion.py`, `software/jtsmm/jtsmm/imu/position.py` |
| lever arm, accelerometer | `software/biomech/biomech/imu/lever.py`, `accel.py` |
| sampling, hinge models | `sampling.py`, `hinge.py` |
| post hoc audits | `scripts/audit_recompute/` |

The parameters are in `study.yaml` and `reference.yaml` of the study folder. Parameters that are not
listed there use the defaults of the module.

## See also

- [Theory](../05_theory.md), the plain introduction to the methods of the project
- [Validation plan](../../experiments/jtsmm_validation/analysis_plan.md) and
  [change log](../../experiments/jtsmm_validation/change_log.md) of the study
- [an07](an07_statistics.md), the statistics behind the intervals and margins
- [an20](an20_acquisition_quality.md), the acquisition quality of the dataset
- [cv05](../calibration_validation/cv05_reference_validation_protocol.md), the recording protocol of the comparison

<!-- docs-reviewed: 2026-12-30 -->
