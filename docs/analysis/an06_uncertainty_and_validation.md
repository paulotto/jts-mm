<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# an06 — Uncertainty and validation

A hinge fitted to noisy jaw poses always leaves a residual, even if the jaw moved like a perfect
hinge. This page shows how the dataset study separates real non-hinge motion from tracking noise.
It simulates a perfect hinge with each participant's own noise and asks whether the measured
residual is larger. It also lists the other uncertainty checks and what the study with the
Qualisys reference adds.

## At a glance

Each row is one null, a simulated perfect hinge with one kind of noise. The ratio is the cohort
median of the observed residual divided by the 99th percentile of the null. A ratio above 1 means
more than noise. The prefix `bench` stands for the precision of the optics, `invivo` for the participant's own
fluctuation at rest.

| Null | Participants above the null | Median ratio | Cohort p |
|---|---|---|---|
| **`invivo`, primary** | 11 of 13<!-- \numHingeAboveInvivo \numHingeTested --> | 1.18<!-- \numHingeRatio --> | 0.009<!-- \numHingeInvivoP --> |
| `bench`, white noise | 13 of 13<!-- \numHingeAboveBench \numHingeTested --> | | |
| `invivo_slow`, slow noise kept | 6 of 13<!-- \numHingeSlowAbove \numHingeSlowTested --> | | 0.55<!-- \numHingeSlowP --> |
| `invivo_motion`, noise scaled up | 2 of 13<!-- \numHingeMotionAbove \numHingeMotionTested --> | | 0.99<!-- \numHingeMotionP --> |
| `invivo_teeth`, hinge fitted to teeth only | 11 of 13<!-- \numHingeTeethAbove \numHingeTeethTested --> | | 0.0085<!-- \numHingeTeethP --> |
| `bench_tmj`, hinge through the condyles | 13 of 13<!-- \numTmjBenchAbove \numTmjBenchTested --> | 40.89<!-- \numTmjBenchRatio --> | 0.0001<!-- \numTmjBenchP --> |
| `invivo_tmj`, hinge through the condyles | 12 of 13<!-- \numTmjInvivoAbove \numTmjInvivoTested --> | 3.91<!-- \numTmjInvivoRatio --> | 0.0002<!-- \numTmjInvivoP --> |

The hinge models themselves are described in [an02](an02_frames_and_kinematics.md) §6, the tests
in [an07](an07_statistics.md) §14.

<a id="1-reference-validation-g-stage-validation"></a>

## 1. Validation against a reference system

No participant of the dataset study was recorded with a reference system, so the stage
`validation` reports `no_reference_data`. The comparison with Qualisys and Delsys is a separate
study with two participants, T1 and T2 ([an14](an14_system_validation.md)). The dataset paper
cites it for the accuracy of JTS-MM and never pools its results. The dataset study relies on the
checks of §2.

## 2. Checks inside the dataset study

These checks always run and need no reference system.

| Check | What it gives | Details |
|---|---|---|
| Noise floor of the hinge residual | whether the residual exceeds simulated noise | §3 |
| Landmark perturbation and cycle bootstrap | interval of the observed residual | §3, last part |
| Stability at rest | pose fluctuation of each participant at rest | §3a |
| IMU against optics | opening-angle error per estimator, lead per onset source | [an04](an04_imu_processing.md), [an05](an05_timing_and_onsets.md) |
| Choice of the onset method | spread of the opening lead over 36 variants | [an07](an07_statistics.md) §11 |
| Hinge models on Qualisys | tracking error in the hinge residual, two participants | §4 |

The opening lead depends strongly on the onset method. Its spread over the 36 variants is 3.64
times the standard deviation between participants (run r24a).

**Rule for claims.** The misalignment of a fixed hinge (C1) and the lead of muscle activity over
motion (C2) are claimed only where they exceed their noise floor. For the lead, chance nulls play
this role ([an05](an05_timing_and_onsets.md) §3.0 and §3.3).

## 3. Noise floor of the hinge residual

Does the jaw really deviate from a hinge, or is the residual only tracking noise? The idea is to
simulate what noise alone can do. A computer jaw turns as a perfect hinge through the participant's own
opening angles, gets that participant's own noise and passes through the same filter and hinge fit
as the data. After 1000 repetitions the residuals show the range that noise can explain.

A measured residual above this range is evidence of motion that no hinge produces. A residual inside the
range does not prove a hinge. It only means that the noise is too large to tell.

**Input.** The valid open-close cycles, with at least 5 valid frames per opening. At most 30
frames per opening enter a fit, spread evenly.

**Observed residual.** The root mean square distance at the incisor between the measured position
$\mathbf p_f$ and the position $\hat{\mathbf p}_f$ that the hinge model predicts, over all $F$
frames:

```math
r_{\text{obs}} = \sqrt{\frac{1}{F}\sum_{f=1}^{F}\big\lVert \hat{\mathbf p}_f - \mathbf p_f\big\rVert^2}
```

### How one null draw is made

1. **Ideal motion.** Each opening is rebuilt as a rotation about the fitted axis
   $(\hat{\mathbf n}, \mathbf s)$ by the measured opening angle $\theta_t$, from the measured start
   pose $T_0$.
2. **Padding.** The angle is mirrored for 1 s before and after the opening, so that no opening
   starts at a filter edge.
3. **Noise.** Every frame gets a small rotation and translation (table below).
4. **Filter.** The padded motion is low-passed once, like the data. Then the opening is cut out.
5. **Refit.** The hinge is fitted again, and its incisor residual is one draw $r^\ast_b$. Each null
   has 1000 draws.

The ideal pose of step 1 and the noisy pose of step 3 are

```math
T^{\text{ideal}}_t = \begin{bmatrix} R(\theta_t) & \mathbf s - R(\theta_t)\mathbf s \\ 0 & 1 \end{bmatrix} T_0,\qquad
R(\theta) = \mathrm{Exp}(\theta\,\hat{\mathbf n}),
```

```math
R'_t = \mathrm{Exp}(\boldsymbol\epsilon^{\mathrm{rot}}_t)\,R_t,\qquad
\mathbf t'_t = \mathrm{Exp}(\boldsymbol\epsilon^{\mathrm{rot}}_t)\,\mathbf t_t + \boldsymbol\epsilon^{\mathrm{tr}}_t .
```

$\mathrm{Exp}$ turns a rotation vector into a rotation matrix. The vectors
$\boldsymbol\epsilon$ are the rotation and translation noise of the frame.

### The seven nulls

| Null | Noise | Hinge fit | Status |
|---|---|---|---|
| `invivo` | rest residuals in 1-s blocks | best fit | primary. Rest noise as planned, 1-s blocks added after results were seen (E28) |
| `bench` | white, 0.182 mm and 0.126° in 3-D | best fit | pre-specified |
| `invivo_slow` | rest residuals in 3-s blocks, down to about 0.3 Hz | best fit | sensitivity (D24) |
| `invivo_motion` | rest residuals × 1.78<!-- \numHingeMotionScale --> | best fit | sensitivity (D24) |
| `invivo_teeth` | same draws as `invivo` | best fit to the teeth only | sensitivity (D25) |
| `bench_tmj` | as `bench` | axis through the condyle points | post hoc (D33) |
| `invivo_tmj` | as `invivo` | axis through the condyle points | post hoc (D33) |

**Bench noise.** The two values are the 3-D precision of the optical predecessor system, taken from
jaw movements of four participants against Qualisys (IEEE SENSORS 2025). They are not a bench test
of JTS-MM. Each axis gets the value divided by $\sqrt3$.

**Rest residuals.** They come from the unfiltered poses $(R_k, \mathbf t_k)$ of the rest phase, relative to the
mean pose $(\bar R, \bar{\mathbf t})$:

```math
\delta R_k = R_k\bar R^{\top},\qquad
\mathbf e_k = \big[\mathrm{rotvec}(\delta R_k),\ \ \mathbf t_k - \delta R_k\,\bar{\mathbf t}\big] .
```

A centred running median of 1 s is subtracted, which removes swallowing and posture drift. Runs
of tracked frames shorter than the median window are dropped. The simulation then draws whole
blocks at random, so the noise keeps its measured size and its correlation from frame to frame.
White noise would make the null too narrow.

**Motion scale.** The factor is the largest of four ratios of tracking error in motion to tracking
error at rest from the study with Qualisys (1.25 to 1.78<!-- \numMotionRestRatioIncisorPOne \numMotionRestRatioRotationPTwo -->).

> [!NOTE]
> The slow and the motion null are stricter than measurement noise alone. The rest fluctuation is
> mostly real motion of the resting jaw. Its 99th percentile in the residual is
> 0.4–2.8 mm<!-- \numHingeInvivoNoiseMin \numHingeInvivoNoiseMax --> across participants, against
> 0.13 mm<!-- \numHingeBenchNoise --> for the bench noise.

### Best-fit axis or axis through the condyles

The two hinge models answer different questions.

- **Best-fit axis.** Is there any fixed axis that explains the motion? This axis may lie far from
  the joint and then reproduces most of the forward motion of the condyles.
- **Axis through the condyle points.** Is the jaw a hinge at its joint? This is the hinge at the
  joint, which leads the claim in the dataset paper.

For the second question the axis is fixed by the left and right condyle points
$\mathbf c_L$, $\mathbf c_R$ at the closed pose, averaged over the frames of the fit. Only the angles
are fitted.

```math
\hat{\mathbf n}_{\text{TMJ}} = \frac{\mathbf c_L - \mathbf c_R}{\lVert\mathbf c_L - \mathbf c_R\rVert},\qquad
\mathbf s_{\text{TMJ}} = \tfrac12(\mathbf c_L + \mathbf c_R)
```

### Decision

A participant is above the noise when the observed residual exceeds the 99th percentile
$\hat q_{0.99}$ of the $N$ draws. The ratio and the Monte Carlo p value grade this decision:

```math
r_{\text{obs}} > \hat q_{0.99},\qquad
\text{ratio} = \frac{r_{\text{obs}}}{\hat q_{0.99}},\qquad
p_{\text{MC}} = \frac{1 + \#\{b : r^*_b \ge r_{\text{obs}}\}}{1 + N}
```

With 1000 draws the smallest possible p is 1/1001. The cohort result is the count of participants
above the noise. A signed-rank test of $\log(r_{\text{obs}}/\hat q_{0.99})$ is reported next to it
([an07](an07_statistics.md) §14).

### Results beyond the first table

| Result (13 adults unless stated) | Value |
|---|---|
| Median ratio, primary null, 95 % interval | [1.09, 1.46]<!-- \numHingeRatioCI --> |
| Median ratio, hinge at the joint, 95 % interval | [2.29, 10.18]<!-- \numTmjInvivoRatioCI --> |
| Hinge at the joint, plausible condyle points only | 10 of 10<!-- \numTmjInvivoPlausibleAbove \numTmjInvivoPlausibleTested -->, ratio 3.37<!-- \numTmjInvivoPlausibleRatio -->, p 0.0010<!-- \numTmjInvivoPlausibleP --> |
| Primary null, all 14 analysed participants | 12 of 14<!-- \numHingeAboveInvivoAll \numHingeTestedAll -->, ratio 1.20<!-- \numHingeRatioAll --> |
| Hinge at the joint, all 14 analysed participants | 13 of 14<!-- \numTmjInvivoAboveAll \numTmjInvivoTestedAll -->, ratio 3.91<!-- \numTmjInvivoRatioAll -->, p 0.0001<!-- \numTmjInvivoPAll --> |

The method was checked on synthetic data. A perfect hinge with resampled noise gives nearly
uniform p values.

### Interval of the observed residual

The interval is reported but not used in the decision. It is a coarse 95 % percentile interval
from 100 draws. Each draw does three things.

1. It shifts every hinge point by normal noise. The standard deviation per axis is 2 mm for teeth
   and 5 mm for the condyles, or the digitization scatter of the landmark if that is larger.
2. It resamples the openings with replacement.
3. It refits the hinge models. The teeth-only hinge gets no interval.

### Special cases and random numbers

- **Too few frames.** With fewer than 10 valid frames in total there is no simulation.
- **No usable rest data.** The participant counts as untested for the in-vivo nulls. Only
  `invivo_slow` has a fallback, white noise, for rest data without a tracked run of 3 s.
- **Seeds.** Each participant gets its own seed, derived from the study seed. Each null adds a fixed offset,
  so a new null never changes another one.

### Parameters

| Key in `stages.uncertainty` | Value | Meaning |
|---|---|---|
| `n_sims` | 1000 | draws per null |
| `slow_noise`, `teeth_null`, `tmj_null` | true | switches of the extra nulls |
| `motion_noise_scale` | 1.78 | factor of `invivo_motion`, empty switches it off |
| `n_boot` | 100 | draws of the interval |
| `tooth_sd_mm`, `tmj_sd_mm` | 2.0, 5.0 | landmark noise in mm |

Fixed in the code are the padding (1 s), the smallest number of frames (10), the median windows
(1 s and 3 s) and the two bench values.

## 3a. In-vivo noise floor

How still is the jaw when a person rests, as seen by the system? The answer mixes tracking noise and small
real movements. The rest phase gives these measures of stability, once for the filtered (`_smooth`)
and once for the unfiltered (`_raw`) poses. The table `kinematics.anatomy` stores them.

| Column | Meaning |
|---|---|
| `rest_incisor_rms_mm_*`, `rest_theta_sd_deg_*` | scatter of the incisor and the opening angle over the whole rest phase |
| `floor_incisor_rms_mm_*`, `floor_theta_sd_deg_*` | the same in the quietest 1-s window |
| `floor_rot_sd_deg_*`, `floor_trans_sd_mm_*` | SD of the rest residuals of §3, per axis |

The quietest window is a lower bound and biased low, because it is a minimum over many windows. No
null uses it.

## 4. Qualisys check of the hinge models

The dataset alone cannot separate real non-hinge motion from its own tracking error. The study
with Qualisys can, because both systems recorded the same openings. The Qualisys residual shows
mostly the real motion of the jaw, and the difference between the systems shows what tracking error adds.

Values for open-close, JTS-MM / Qualisys:

| Quantity | T1 | T2 | Mean difference |
|---|---|---|---|
| Best-fit hinge residual (mm) | 3.02 / 1.82<!-- \numHingeFitJtsmmOpenPOne \numHingeFitQualisysOpenPOne --> | 2.68 / 1.19<!-- \numHingeFitJtsmmOpenPTwo \numHingeFitQualisysOpenPTwo --> | 1.34<!-- \numHingeFitDiffOpenMean --> |
| Residual of the hinge through the condyles (mm) | 8.58 / 8.57<!-- \numHingeTmjJtsmmOpenPOne \numHingeTmjQualisysOpenPOne --> | 5.67 / 4.61<!-- \numHingeTmjJtsmmOpenPTwo \numHingeTmjQualisysOpenPTwo --> | 0.54<!-- \numHingeTmjDiffOpenMean --> |
| Qualisys best-fit axis to the condyle midpoint (mm) | 47<!-- \numHingeAxisQualisysOpenPOne --> | 12<!-- \numHingeAxisQualisysOpenPTwo --> | |

The fit uses three points per frame, the incisor and both condyle points, where the dataset uses
five. Chewing has usable openings for T1 only. Two participants allow a description, not a test
([an07](an07_statistics.md) §17.5). The method is in [an14](an14_system_validation.md) §11b.

## 5. Error budget and reference uncertainty

How much of a difference between two systems belongs to JTS-MM? The reference system has an
uncertainty of its own, so the observed difference is not all error of JTS-MM. Independent errors add
as squares, and the reference part can be subtracted. The study with Qualisys splits the standard deviation $\sigma_{\text{obs}}$ of the
difference into the reference part $\sigma_{\text{ref}}$ and the JTS-MM part
$\sigma_{\text{JTS}}$.

```math
\sigma_{\text{obs}}^2 = \sigma_{\text{JTS}}^2 + \sigma_{\text{ref}}^2,\qquad
\hat\sigma_{\text{JTS}} = \sqrt{\sigma_{\text{obs}}^2 - \sigma_{\text{ref}}^2}
```

- **Resolved.** The JTS-MM part is given only where $\sigma_{\text{ref}} \lt \sigma_{\text{obs}}$.
  Otherwise it stays empty, not zero.
- **Adequate reference.** The reference counts as precise enough when
  $\sigma_{\text{obs}}/\sigma_{\text{ref}} \ge 3$.

Values and details are in [an14](an14_system_validation.md) §5 and §6.

## Where it is in the code

| Step | File in `software/biomech/biomech/` |
|---|---|
| Nulls, decision, interval | `uncertainty/montecarlo.py` |
| Rest residuals, in-vivo noise floor | `kinematics/clinical.py` |
| Hinge models | `kinematics/hinge_fit.py`, `kinematics/coupling.py` |
| Cohort tables `hinge_noise_summary`, `hinge_noise_tests` | `stats/cohort_kinematics.py` |
| Hinge check and error budget with Qualisys | `validation/hinge.py`, `validation/budget.py` |
| Calibration test of the null | `software/biomech/tests/test_r10_c1_null.py` |

The stage `uncertainty` writes one row per participant to the table `uncertainty.hinge_noise`.

## See also

- [an02](an02_frames_and_kinematics.md), hinge models and kinematics
- [an07](an07_statistics.md), every statistical procedure
- [an14](an14_system_validation.md), the study with Qualisys and Delsys
- [Analysis plan](../../experiments/dataset_study/analysis_plan.md)
- [Glossary of codes](README.md#glossary)

<!-- docs-reviewed: 2026-12-30 -->
