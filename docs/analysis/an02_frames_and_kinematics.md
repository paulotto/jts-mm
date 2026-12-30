<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# an02 — Frames, landmarks and jaw kinematics

The dataset study tracks two marker arrays, one on the head and one on the lower jaw. This page
shows how their poses become jaw motion in an anatomical frame, and how that motion becomes
cycles, clinical metrics, rotation axes, hinge models and device requirements. Read it to
understand or reproduce a kinematic number of the study.

## At a glance

| Question | Answer (13 adults) | Section |
|---|---|---|
| In which frame is jaw motion given? | skull-fixed, origin at the upper incisor, $x$ anterior, $y$ left, $z$ up | §3 |
| How are the poses smoothed? | zero-phase Butterworth low-pass at 6 Hz | §1 |
| Are the palpated condyle points plausible? | in 10<!-- \numCondylesPlausible --> of 13<!-- \numCondylesPlausibleN --> participants | §2 |
| How far is opening from the best fixed hinge? | 1.9<!-- \numReqHingeFit --> mm at the incisor, 95 % CI [1.5, 2.2]<!-- \numReqHingeFitCI --> | §6 |
| And from a hinge through the condyle points? | 5.4<!-- \numReqHingeTmj --> mm, 95 % CI [3.8, 9.2]<!-- \numReqHingeTmjCI --> | §6 |
| Is the misalignment above measurement noise? | in 11<!-- \numHingeAboveInvivo --> of 13<!-- \numHingeTested --> participants | §6b |
| Which design values follow? | 41<!-- \numReqOpening --> mm incisal opening, 23<!-- \numReqTranslation --> mm passive translation | §7a |

Positions are in mm and angles in degrees. Frames come at the optical trigger rate $f_s$ of 40 Hz.
Confidence intervals (CI) are bias-corrected and accelerated bootstrap intervals
([an07](an07_statistics.md) §1).

<a id="0-notation-and-rigid-body-primitives-kinematicsse3py-kinematicsderivativespy"></a>

## 0. Notation and rigid-body primitives

A tracked body has a position and an orientation, together its pose. The same tooth has different
coordinates seen from the camera, from the head or from the jaw. Poses translate between these views,
and all analysis pages write them the same way. ${}^{A}T_{B}$ is the pose of frame $B$ in frame $A$.
It maps point coordinates from $B$ to $A$ and chains from left to right:

```math
\mathbf p_A={}^{A}T_{B}\odot\mathbf p_B={}^{A}R_{B}\,\mathbf p_B+{}^{A}\mathbf t_{B},\qquad {}^{A}T_{C}={}^{A}T_{B}\,{}^{B}T_{C}.
```

In the analysis code this pose is called `T_a_b`, elsewhere in the project `T_a_from_b`.

| Symbol | Meaning |
|---|---|
| $W$ | camera (world) frame of the optical tracker |
| HP | head array, rigid with the skull (`/optical/pose_cra`) |
| MP | jaw array, rigid with the mandible (`/optical/pose_mta`) |
| CT | tip of the calibration tool, the pointer (`/optical/pose_ct`) |
| Max | maxillary frame of the participant (§3) |
| $T(t)$, $R(t)$, $\mathbf t(t)$ | smoothed pose ${}^{\mathrm{Max}}T_{\mathrm{MP}}(t)$, its rotation and translation |
| $I$, $M_L$, $M_R$ | lower incisor, lower left and right second molar |
| $C_L$, $C_R$, $C_{\mathrm{mid}}$ | left and right palpated condyle point, their midpoint |
| $I^u$, $M^u_L$, $M^u_R$ | the same teeth of the upper jaw |
| $\mathbf x_P(t)=T(t)\odot\mathbf p_P$ | mandibular point $P$ tracked in the maxillary frame |

**Rotation vectors.** Any rotation is a turn by one angle about one axis. The rotation vector holds
both, because it points along the axis and its length is the angle.
$\mathrm{Exp}(\phi\hat{\mathbf n})$ is the rotation by $\phi$ about the unit axis
$\hat{\mathbf n}$. $\mathrm{Log}$ is its inverse with $\phi\in[0,\pi]$. The rotation since
a reference pose is taken in the axes of the parent frame, so its components are anatomical:

```math
\mathbf r(t)=\mathrm{Log}\!\left(R(t)\,R_{\mathrm{ref}}^\top\right).
```

**Angular velocity.** It is the central difference of the rotation in the same axes:

```math
\boldsymbol\omega_k=\frac{\mathrm{Log}\!\left(R_{k+1}R_{k-1}^\top\right)}{t_{k+1}-t_{k-1}} .
```

Untracked frames and time gaps above 2.5 sample intervals split the signal, and each piece is
handled on its own.

<a id="1-pose-chain-kinematicspose_chainpybuild-kinematicsse3py"></a>

## 1. Pose chain

How does the jaw move relative to the skull while the participant also moves the head? The cameras
see both arrays in room coordinates. Undoing the head pose in every frame leaves only the motion of
the jaw, and a constant transform then turns it into anatomical axes:

```math
{}^{\mathrm{Max}}T_{\mathrm{MP}}(t)={}^{\mathrm{Max}}T_{\mathrm{HP}}\;\big({}^{W}T_{\mathrm{HP}}(t)\big)^{-1}\;{}^{W}T_{\mathrm{MP}}(t).
```

${}^{\mathrm{Max}}T_{\mathrm{HP}}$ is constant and comes from the upper teeth (§3). The chain has
three steps.

1. **Relative pose.** The jaw array is expressed in the head array. Frames in which either array is
   untracked stay empty.
2. **Gap bridging.** Gaps of up to 0.5 s (20 frames) between two valid poses are filled, linearly
   for the translation and with Slerp for the rotation. Longer gaps and gaps at the ends stay empty.
3. **Smoothing.** A second-order Butterworth low-pass at 6 Hz runs forward and backward. This gives
   zero phase, −6 dB at 6 Hz and −3 dB at 4.94 Hz.

The filter runs on each continuous segment. Segments shorter than 15 frames stay unfiltered.
Rotations are filtered as rotation vectors about the mean rotation $\bar R$ of the segment (chordal
mean, Markley et al. 2007), $\mathrm{Log}(\bar R^\top R(t))$, and mapped back.

**Limits.** Voluntary jaw motion is slow, so the low-pass removes mostly noise. It also weakens very
fast movements, so peak speeds and accelerations are lower bounds. The head array sits on a strap,
and any slip of the strap appears as jaw motion. Bridged frames count as tracked in
all later steps, and no stored flag marks them.

**Filters and timing.** Every offline filter that feeds a timing result is zero-phase or symmetric.
Moving means and medians use an odd number of samples, $2\lfloor T f_s/2\rfloor+1$ for a window of
duration $T$. An even window would shift its output by half a sample. Only the real-time detectors
and decoders are causal ([an05](an05_timing_and_onsets.md), [ML pages](../ml/README.md)).

<a id="2-the-eight-landmarks-frameslandmarkspy"></a>

## 2. The eight landmarks

The arrays sit at arbitrary places on the head and the teeth, so their poses say nothing about teeth
or joints yet. Touching a tooth once with a tracked pointer fixes its position relative to its
array. Because the array and the bone move together, the tooth can then be computed in every frame.

Eight points are touched before the first motion phase, one hold of 2 to 5 s each. Left and right are
the participant's.

| Phase | Landmark | Frame | Used for |
|---|---|---|---|
| `mand_point_1` | lower central incisor, incisal edge at the midline | MP | incisal motion, hinge fits |
| `mand_point_2`, `_3` | lower left, right second molar | MP | hinge fits, lower jaw width |
| `max_point_1` | upper central incisor, incisal edge at the midline | HP | origin of the maxillary frame |
| `max_point_2`, `_3` | upper left, right second molar | HP | axes of the maxillary frame |
| `tmj_left`, `tmj_right` | left, right condyle, palpated on the skin | MP and HP | condylar motion, hinge through the condyles, checks |

The condyle points are stored in both frames. In the jaw frame they move with the mandible. In the
head frame they are a fixed reference for the checks below.

### Pointer tip

The cameras see the markers of the pointer, not its tip. When the tip rests in a fixed hole and the
pointer is tilted around it, only one point of the pointer stays still, and that point is the tip.
The tip offset $\mathbf d$ in the pointer frame and the fixed point $\mathbf c$ therefore satisfy

```math
R_i\,\mathbf d+\mathbf t_i=\mathbf c
```

for every pointer pose $[R_i,\mathbf t_i]$. At least three poses are needed, and least squares solves
for both unknowns. Poses with an error above 4 mm are dropped, and a fit with an RMS error above 5 mm
is not trusted. The fit is weak when the pointer was tilted too little.
[an14](an14_system_validation.md) §4 compares the tip with the Qualisys reference.

### From a hold to a landmark

A landmark is the median tip position in the frame of its array, over the central 60 % of the hold:

```math
\mathbf q_k=R_{\mathrm{body},k}^\top\left(\mathbf t_{\mathrm{tip},k}-\mathbf t_{\mathrm{body},k}\right),\qquad
\mathbf p=\mathrm{median}_k\mathbf q_k,\qquad
\mathrm{MAD}_{3D}=\mathrm{median}_k\lVert\mathbf q_k-\mathbf p\rVert .
```

At least five frames with both bodies tracked are needed. The deviation $\mathrm{MAD}_{3D}$ is
stored as the digitization noise.

### Check of the tooth labels

The recording order defines which point is which tooth. The geometry confirms it. The incisor must
be the most central point and the farthest from the condyles. Each molar must lie closer to the
condyle of its own side.

The two molars are swapped only when their sides are clearly reversed. Any other disagreement keeps
the recording order and is flagged. In the dataset the geometry agreed for every participant and no
label was changed.

### Check of the condyle points

The condyles lie under the skin, so palpation can miss the joint. The points of a participant are
plausible when they pass three checks. The first failure is stored as the reason.

| Check | Condition | Reason stored |
|---|---|---|
| Distance | each condyle point at least 70 mm from the lower incisor | `too_close` |
| Level | both points at least 5 mm above the upper incisor | `below_incisal_level` |
| Depth | on average at least 40 mm behind the upper incisor | `too_shallow` |

The depth limit is the anatomical depth of 75 mm, less 15 mm for a marking in front of the joint and
20 mm for scatter. Three participants fail, s02 (`too_shallow`), s03 (`too_close`) and s11
(`below_incisal_level`).

Participants with implausible points stay in the analysis. Condyle outcomes are secondary and are
reported for all participants and for the plausible subset (§7). The main hinge result is taken at
the incisor, where the palpation error does not enter.

<a id="3-maxillary-frame-framesmaxillarypymaxillary_frame-check"></a>

## 3. Maxillary frame

Words such as "opening" and "protrusion" need axes that are tied to the anatomy. The upper teeth are
rigid with the skull and easy to touch, so three of them define the frame. Its $xy$ plane is the upper
occlusal plane.

| Axis | Definition |
|---|---|
| Origin | upper incisor $I^u$ |
| $\hat{\mathbf y}$, left | unit vector from $M^u_R$ to $M^u_L$ |
| $\hat{\mathbf x}$, anterior | from the molar midpoint to $I^u$, made orthogonal to $\hat{\mathbf y}$ and normalized |
| $\hat{\mathbf z}$, up | $\hat{\mathbf x}\times\hat{\mathbf y}$ |

```math
{}^{\mathrm{HP}}T_{\mathrm{Max}}=\begin{bmatrix}\hat{\mathbf x}&\hat{\mathbf y}&\hat{\mathbf z}&I^u\\0&0&0&1\end{bmatrix},\qquad {}^{\mathrm{Max}}T_{\mathrm{HP}}=({}^{\mathrm{HP}}T_{\mathrm{Max}})^{-1}.
```

**Checks.** The left condyle point must lie left of the right one, and both must lie behind and above
the incisor. Swapped molar labels flip $\hat{\mathbf y}$ and $\hat{\mathbf z}$, which the last check
detects. Only s11 fails a check, the one for height.

**Opening angle.** Opening is mainly a rotation about the axis from right to left. The opening angle
is therefore the $y$ component of the rotation vector since a reference pose (§0), and the total
rotation is its length:

```math
\theta_y(t)=\frac{180}{\pi}\,r_y(t),\qquad \theta_{\mathrm{tot}}(t)=\frac{180}{\pi}\,\lVert\mathbf r(t)\rVert .
```

Positive $\theta_y$ means opening. It is not an Euler angle, but the two agree for a purely sagittal
rotation. A misplaced tooth point tilts the frame and mixes opening with the other directions.

<a id="4-cycles-and-clinical-metrics-kinematicscyclespy-clinicalpy"></a>

## 4. Cycles and clinical metrics

Clinical measures such as the opening are defined per movement, so a recording must first be cut into
single movements. A cycle runs from rest over the largest excursion back to rest. It is found as a
peak in the motion of the lower incisor $\mathbf x_I(t)$.

| Task | Excursion signal |
|---|---|
| open_close, chewing | downward, $-x_{I,z}$ |
| protrusion_retrusion | forward, $x_{I,x}$ |
| left_right | sideways, $x_{I,y}$ for the left and $-x_{I,y}$ for the right side, detected separately |

### Detection

1. **Range.** The range $\rho$ is the span between the 5th and 95th percentile of the signal in the
   phase. Missing samples are interpolated for the detection only.
2. **Peaks.** A peak needs a prominence of at least $0.3\thinspace \rho$ and a distance of at least 0.4 s to
   the next one.
3. **Bounds.** Start and end are the minima between neighbouring peaks, or the edge of the phase.
4. **Small movements.** Candidates with an amplitude below $0.15\thinspace \rho$ are dropped without a flag.
5. **Flags.** Cycles with one of these problems are kept in the table but not used.

| Flag | Condition |
|---|---|
| `untracked` | more than 10 % of the samples are missing |
| `short` | shorter than 0.4 s |
| `edge` | the start or end is the first or last sample of the phase |
| `no_return` | start and end differ by more than 20 % of the amplitude (open_close and chewing only) |

Only cycles without a flag (`ok`) enter the results.

> [!NOTE]
> The scripts of the system checks cut cycles from peak to peak instead. Never pool the two kinds.

### Reference pose

Opening and chewing are measured from the start of each cycle. Protrusion and laterotrusion start
from the opposite excursion, so they use one closed reference pose $T_{\mathrm{closed}}$ per
participant. It is a recorded pose, the open_close cycle start with the median incisor height.

The paper on camera-free tracking uses another reference, the mean pose of the rest phase
([an04](an04_imu_processing.md) §7.1).

### Metrics per cycle

$\Delta(t)$ is the displacement of the incisor from the reference pose, and $\mathbf C(t)$ that of a
condyle point. $s$, $p$ and $e$ are the start, peak and end of the cycle.

| Column | Definition |
|---|---|
| `opening_mm` | $-\Delta_z(p)$ |
| `incisal_disp_mm` | $\lVert\Delta(p)\rVert$ |
| `protrusion_mm`, `lateral_mm` | $\Delta_x(p)$, $\Delta_y(p)$, negative to the right |
| `deviation_mm` | largest $\lvert\Delta_y\rvert$ during opening, $[s,p]$ |
| `retrusion_mm` | $-\min\Delta_x$ over the cycle (protrusion_retrusion only) |
| `theta_y_deg`, `theta_total_deg` | $\theta_y(p)$, $\theta_{\mathrm{tot}}(p)$ |
| `condyle_left_disp_mm`, `condyle_right_disp_mm` | $\lVert\mathbf C(p)\rVert$, straight line and not path length |
| `condyle_left_ant_mm`, `condyle_right_ant_mm` | $C_x(p)$, the forward part |
| `peak_open_vel_dps`, `peak_close_vel_dps` | largest $\dot\theta_y$ in $[s,p]$, largest $-\dot\theta_y$ in $[p,e]$ |
| `peak_incisal_speed_mm_s` | largest speed of the incisor |
| `duration_s`, `rise_s` | time from start to end, from start to peak |
| `t_on_us`, `t_off_us` | movement onset and offset |

**Derivatives.** Differences of neighbouring samples amplify noise. A Savitzky–Golay filter instead
fits a cubic polynomial to a short window around each sample and takes the derivative of the
polynomial. The window is 0.15 s (7 samples at 40 Hz), and each piece without gaps is handled on its
own.

**Onset and offset.** The onset is the last sample before the opening speed peak with an incisal
speed below 5 % of that peak. The offset is the first such sample after the closing speed peak.

### What the protocol cannot measure

- **Maximal opening.** The participants opened at their own pace. The largest opening seen in any
  task (`max_observed_opening_mm`) is only a lower bound of the maximal incisal opening.
- **Overbite and overjet.** The incisor points lie on the outer tooth surfaces, so these distances
  are not available.

### Stability at rest

At rest the jaw hardly moves, so the fast fluctuation of its pose is measurement noise
([an06](an06_uncertainty_and_validation.md) §3a). The hinge test (§6b) reuses this fluctuation as
its noise model. With the mean pose $[\bar R,\bar{\mathbf t}]$ of the valid rest frames the rest
residuals are

```math
\boldsymbol\epsilon^{\mathrm{rot}}_k=\mathrm{Log}(\delta R_k),\qquad
\boldsymbol\epsilon^{\mathrm{tr}}_k=\mathbf t_k-\delta R_k\,\bar{\mathbf t},\qquad \delta R_k=R_k\bar R^\top ,
```

minus their running median over 41 frames (1 s). This removes slow movement such as swallowing and
keeps the fast fluctuation.

## 5. Helical axes

About which line does the jaw turn at each moment of an opening? Any change between two poses can be
written as a rotation about one line plus a slide along it, like a screw. This line is the finite
helical axis. A fixed hinge would give the same axis for every pair of poses, so a wandering axis
shows that the joint also translates.

For poses $T_1$ and $T_2$ the displacement $T_2T_1^{-1}=[R_D,\mathbf d]$ has the axis direction
$\hat{\mathbf n}$, the angle $\phi$, the slide $\tau$ along the axis and the axis point
$\mathbf s$ closest to the origin (Spoor and Veldpaus 1980):

```math
\phi\hat{\mathbf n}=\mathrm{Log}\thinspace R_D,\qquad \tau=\hat{\mathbf n}\cdot\mathbf d,\qquad
\mathbf s=\tfrac12\left(\mathbf d-\tau\hat{\mathbf n}\right)+\tfrac12\cot\tfrac{\phi}{2}\;\hat{\mathbf n}\times\mathbf d .
```

- **Pairs.** Each opening is cut into steps of at least 5°, because the position error of the axis
  grows as the angle shrinks.
- **Piercing point.** The axis is located by its intersection with the midsagittal plane $y=0$. It
  is computed only for $\lvert n_y\rvert \gt 0.5$.
- **Results.** Each opening gives the range of the piercing point and its mean distance to the
  condyle midpoint. The participant value is the median over the openings.

## 6. Hinge models

Many jaw devices turn about one fixed hinge, but the real jaw rotates and slides forward. How large is
the error of the simple hinge? The models replace each measured opening by a rotation about one fixed
axis. The distance between the predicted and the measured points is the misalignment that such a
device would impose on the jaw.

**Data.** The openings (start to peak) of all `ok` open_close cycles are used, with at most 30
evenly spaced frames per opening. Five points are followed, the incisor, both molars and both
condyle points. $\mathbf A_{fk}$ is point $k$ at the start of the opening and $\mathbf B_{fk}$ the
same point at frame $f$.

| Model | Fitted | Name in JNER |
|---|---|---|
| `hinge_fit` | one axis for all openings, one angle per frame | compromise axis |
| `hinge_tmj` | angles only, axis through the mean start positions of the condyle points | hinge at the joint |
| `hinge_teeth` | as `hinge_fit`, but fitted to the three teeth only | teeth-only hinge (D25) |
| `rot_trans` | one axis and one translation direction, one angle and one translation per frame | rotation plus translation |

**Fit of the axis.** The axis direction $\hat{\mathbf n}$ and the axis point $\mathbf s$ minimize the
squared 3-D error of all points and frames with equal weights:

```math
\min_{\hat{\mathbf n},\,\mathbf s}\;\sum_{f}\sum_{k}\big\lVert R(\theta_f)(\mathbf A_{fk}-\mathbf s)+\mathbf s-\mathbf B_{fk}\big\rVert^2+\big(10^{-3}\,\mathbf s\cdot\hat{\mathbf n}\big)^2 .
```

The small last term picks the axis point closest to the origin. The best angle of each frame follows
in closed form. With $\mathbf a^\perp_{fk}$ and $\mathbf b^\perp_{fk}$ the points relative to
$\mathbf s$, projected onto the plane normal to the axis,

```math
\theta_f=\mathrm{atan2}\Big(\sum_k\hat{\mathbf n}\cdot(\mathbf a^\perp_{fk}\times\mathbf b^\perp_{fk}),\;\sum_k\mathbf a^\perp_{fk}\cdot\mathbf b^\perp_{fk}\Big).
```

The solver is a trust-region method that starts from the axis through the condyle points.

**Rotation plus translation.** This model adds $\tau_f\hat{\mathbf u}$ to the prediction, with one
fitted direction $\hat{\mathbf u}$. It starts from the fitted hinge and a direction 30° below
anterior.

**Result.** The misalignment is the root mean square (RMS) of the residual over all frames, at the
incisor for the main outcome:

```math
\mathrm{RMS}=\sqrt{\tfrac{1}{F}\sum_f\lVert\hat{\mathbf B}_{f}-\mathbf B_{f}\rVert^2}.
```

It is 1.9<!-- \numReqHingeFit --> mm for the best-fit axis and 5.4<!-- \numReqHingeTmj --> mm for
the axis through the condyle points. The compromise axis does better because it is
free to move to where it best absorbs the forward slide of the condyles.

> [!NOTE]
> The hinge residual measures how much the axis migrates, not translation as such. A translation in
> proportion to the angle looks like a rotation about a shifted axis. The translation range of
> `rot_trans` is therefore not identifiable in real openings (D10), and only its residual is reported.

The translation that a device must allow comes from the condyle points instead (§7a).

**Coupling curves.** Rotation and translation of the jaw go together, and the coupling curves show
how. They give incisal opening and condyle displacement as functions of the opening angle, from 0° to
40° in steps of 1°. The cohort band shows the median and quartiles of the participant medians.

**Opening model.** The motion sensors (IMUs) measure an angle, but clinicians read opening in
millimetres. Each participant gets a quadratic model that converts one into the other, fitted by least
squares to all opening frames:

```math
\text{opening}\approx a_1\theta_y+a_2\theta_y^2 .
```

The same fit with one opening left out at a time allows a prediction out of sample (D26). It is used
in [an04](an04_imu_processing.md) §4a.

## 6a. Jaw geometry per participant

The landmarks also describe the shape of the jaw (D21). Values marked "closed" use the closed
reference pose of §4. $\hat{\mathbf n}$ is the axis of `hinge_fit`.

| Column | Definition |
|---|---|
| `bonwill_side_mm` | mean distance from the incisor to the two condyle points, the side of the Bonwill triangle |
| `bonwill_ratio` | that side divided by the distance between the condyle points |
| `balkwill_deg` | angle between the plane of incisor and condyles and the lower occlusal plane |
| `lower_arch_depth_mm`, `upper_arch_depth_mm` | distance of the incisor from the line through the two molars |
| `condyle_height_mm` | height of the condyle midpoint above the lower occlusal plane, closed |
| `hinge_radius_mm` | distance of the incisor from the fitted axis, closed |
| `hinge_axis_dx_mm`, `hinge_axis_dz_mm` | piercing point of the axis minus the condyle midpoint, forward and up, closed |
| `hinge_axis_offset_mm` | length of that offset |
| `hinge_axis_angle_deg` | angle between $\hat{\mathbf n}$ and the line through the condyle points |

Bonwill's ideal is an equilateral triangle with sides of about 102 mm. Reported Balkwill angles are
18 to 26°. The skin points lie outside the joints, so the ratio here is below 1.

**How to read the axis offset.** The fitted axis reproduces rotation and condylar translation with a
single rotation. It therefore lies below and behind the condyles and is not the anatomical axis. The
offset is a property of the opening, not a palpation error.

## 6b. Hinge residual against measurement noise

Is the misalignment real, or only measurement noise? Even a perfect hinge gives a residual when its
poses are noisy. Many perfect hinges are therefore simulated with realistic noise. The observed
misalignment counts as real when it is larger than almost all simulated ones.

1. Each opening is replaced by an ideal rotation about the fitted axis with the measured angles.
2. Noise is added, either from the bench (0.182 mm and 0.126°) or from the participant's own rest
   residuals (§4).
3. The poses are filtered and fitted as in §1 and §6, 1000 times.

The hinge counts as above noise when its incisor RMS exceeds the 99th percentile of the simulated
values. With the participants' own noise this holds in 11<!-- \numHingeAboveInvivo --> of
13<!-- \numHingeTested --> adults. The hinge at the joint has its own test, added post hoc (D33). The
full method is in [an06](an06_uncertainty_and_validation.md) §3 and the statistics are in
[an07](an07_statistics.md) §14.

## 7. Participant values and cohort tables

Each participant gives one value per metric, taken from the `ok` cycles.

| Statistic over the cycles | Metrics |
|---|---|
| median | opening, opening angle, deviation, condyle displacement, peak velocities, chewing amplitude and angle |
| maximum | protrusion, retrusion, laterotrusion per side, largest opening, closing and chewing velocity |
| derived | chewing frequency (1 / median duration), opening SD/mean, laterotrusion symmetry $100\thinspace (L-R)/(L+R)$ in % |

**Dynamic limits** are a post hoc description from whole phases, not only from cycles (X7).

- The largest opening and closing velocity come from free motion.
- The largest angular acceleration comes from opening, chewing and free motion.
- The posterior excursion is the 99th percentile of how far the incisor moves behind its median rest
  position, over all five motion tasks.

**Coupling summary** (X9, post hoc). The forward translation of the condyle midpoint per degree of
opening is the Theil–Sen slope of the participant's median curve between 5° and 15°. The RMS
difference to the median curve of the other participants shows how much a generic coupling misses.

**Sensitivity to the condyle points.** Every condyle metric is repeated for the plausible subset, and
for depth limits of 30 and 50 mm (D29).

**Cohort tables.** Reference values, reliability, group comparisons and the comparison with literature
norms follow [an07](an07_statistics.md) §5, §8 and §12.

## 7a. Kinematic inputs of the device requirements

How far and how fast must a jaw exoskeleton move to suit almost everyone? Each requirement starts from
one value per participant. The design value is the estimated 95th percentile across participants, so
that a device fits about 95 % of users. It comes with a lower 95 % bound and the largest participant
([an07](an07_statistics.md) §13).

| Requirement | Value per participant |
|---|---|
| `opening_mm` | largest opening in any task (§4) |
| `protrusion_mm` | largest protrusion |
| `laterotrusion_mm` | largest laterotrusion of the larger side |
| `opening_angle_deg` | median $\theta_y$ at peak opening |
| `translation_mm` | median condyle displacement from closed to peak opening, larger side |
| `peak_vel_dps` | fastest opening in open_close |
| `close_vel_dps` | fastest closing in open_close |
| `free_peak_open_vel_dps` | fastest opening in free motion |
| `peak_acc_dps2` | largest angular acceleration (§7) |
| `posterior_excursion_mm` | posterior excursion (§7) |
| `bandwidth_hz` | movement bandwidth from the IMUs ([an04](an04_imu_processing.md) §6) |
| `misalign_hinge_fit_mm` | incisor RMS of the best-fit hinge, cohort median with CI |
| `misalign_hinge_tmj_mm` | incisor RMS of the hinge at the joint, cohort median with CI |

The rows for closing, free motion, acceleration and posterior excursion were added post hoc.
The opening is a lower bound because no maximal opening was recorded. The speed and acceleration rows
are lower bounds because 40 Hz sampling and the 6 Hz low-pass weaken fast movements.

## 8. Parameters

The values are in `software/biomech/biomech/etc/biomech.yaml`. The dataset study uses them unchanged
and tests low-pass limits of 8, 10 and 12 Hz as variants.

| Key | Value | Meaning |
|---|---|---|
| `signals.kinematics.max_gap_s` | 0.5 | longest bridged gap (§1) |
| `signals.kinematics.lowpass_hz`, `lowpass_order` | 6.0, 2 | pose low-pass (§1) |
| `signals.kinematics.hold_trim` | 0.2 | share cut from each end of a landmark hold (§2) |
| `signals.kinematics.min_condyle_incisor_mm` | 70.0 | condyle check, distance (§2) |
| `signals.kinematics.min_condyle_superior_mm` | 5.0 | condyle check, level (§2) |
| `signals.kinematics.min_condyle_posterior_mm` | 40.0 | condyle check, depth (§2) |
| `stages.kinematics.cycles.min_period_s` | 0.4 | peak distance and shortest cycle (§4) |
| `stages.kinematics.cycles.prominence_frac` | 0.3 | peak prominence, half of it is the amplitude floor |
| `stages.kinematics.cycles.min_amplitude` | 0.0 | extra absolute amplitude floor, 0 = off |
| `stages.kinematics.cycles.max_nan_frac` | 0.1 | limit of the flag `untracked` |
| `stages.kinematics.cycles.return_frac` | 0.2 | limit of the flag `no_return` |
| `stages.kinematics.fha.step_deg` | 5.0 | angle between two poses of a helical axis (§5) |
| `stages.kinematics.hinge.max_frames_per_cycle` | 30 | frames per opening in the hinge fits (§6) |
| `stages.kinematics.coupling.max_deg`, `step_deg` | 40.0, 1.0 | grid of the coupling curves (§6) |
| `stages.stats_kinematics.older_pids` | [s02, s06, s08] | participants of the influence check (§7) |
| `stages.uncertainty.n_sims` | 1000 | simulated hinges (§6b) |

## Where it is in the code

All paths are below `software/biomech/biomech/`.

| Step | File |
|---|---|
| Pose chain, filters, derivatives | `kinematics/pose_chain.py`, `se3.py`, `derivatives.py` |
| Landmarks and maxillary frame | `frames/landmarks.py`, `frames/maxillary.py` |
| Cycles and metrics | `kinematics/cycles.py`, `kinematics/clinical.py` |
| Helical axes, hinge models, coupling | `kinematics/helical.py`, `hinge_fit.py`, `coupling.py` |
| Jaw geometry, opening model | `kinematics/geometry.py`, `kinematics/analysis.py` |
| Noise test | `uncertainty/montecarlo.py` |
| Cohort tables, requirements | `stats/cohort_kinematics.py`, `stats/requirements.py` |

The pointer calibration is in `software/jtsmm/jtsmm/capture/ct_pivot.py`.

## See also

- [an04](an04_imu_processing.md): the opening angle from the IMUs.
- [an06](an06_uncertainty_and_validation.md): noise tests and uncertainty.
- [an14](an14_system_validation.md): validation of the optical tracking.
- [Change log](../../experiments/dataset_study/change_log.md) of the dataset study.
- [Glossary](README.md#glossary-of-codes) of the codes in parentheses.

<!-- docs-reviewed: 2026-12-30 -->
