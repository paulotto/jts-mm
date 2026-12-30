<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# an04 — IMU processing, wearable opening and camera-free jaw pose

Two small motion sensors (IMUs), one on the jaw and one on the head, record along with the cameras.
This page explains how the dataset study turns their signals into the opening angle, the incisal
opening and the speed of the jaw. It then shows how well the jaw can be tracked without cameras, and
where this fails.

## At a glance

| Question | Answer (13 adults) | Section |
|---|---|---|
| How well do IMUs measure the opening angle? | error of 0.8°<!-- \numReqImuRmse --> (RMS) after a calibration in the take | §4 |
| How well do they give incisal opening? | within 3.8 mm<!-- \numReqImuLoaGeneric --> of the optics with a generic model | §4a |
| How fast is jaw motion? | bandwidth of 8.4 Hz<!-- \numReqBandwidth --> | §6 |
| Can the angle be tracked without cameras? | yes, 0.88°<!-- \numCfOpenEThreeB --> against a bound of 1.2°<!-- \numCfOpenBound --> | §7 |
| Can the incisor position? | no, 4.3 mm<!-- \numCfIncEFourOwnRot --> against a bound of 2.0 mm<!-- \numCfIncBound --> | §7 |
| Can the accelerometers replace the cameras? | no, the position error grows by a further 329 mm<!-- \numCfConTransEFiveEFourOwn --> | §7.10 |

The frames, the opening angle and the opening model come from
[an02](an02_frames_and_kinematics.md). The statistics are in [an07](an07_statistics.md).

## 0. Notation

${}^{a}\mathbf R_{b}$ is the orientation of frame $b$ in frame $a$ and maps vectors from $b$ to $a$.
Poses ${}^{a}\mathbf T_{b}$ work the same way. The slot names `cra` (head array) and `mta` (jaw array)
stand for the IMU on that array.

| Symbol | Meaning |
|---|---|
| $\mathbf R_{\mathrm{cra}}(t)$, $\mathbf R_{\mathrm{mta}}(t)$ | orientation of the head and jaw IMU, each in its own IMU world |
| $\mathbf f_{\mathrm{cra}}(t)$, $\mathbf f_{\mathrm{mta}}(t)$ | accelerometer signal with gravity, in the frame of the chip |
| $g$, $\mathbf e_z$ | gravity, 9.80665 m/s², and the vertical axis |
| $\psi$, $\mathbf R_z(\psi)$ | heading offset between the two IMU worlds, rotation by it about the vertical |
| $\mathbf A={}^{\mathrm{max}}\mathbf R_{\mathrm{cra}}$ | mounting of the head IMU in the maxillary frame |
| $\mathbf X={}^{\mathrm{mta}}\mathbf R_{\mathrm{mp}}$ | mounting of the jaw IMU on the jaw array |
| $\mathbf R_{\mathrm{opt}}(t)={}^{\mathrm{max}}\mathbf R_{\mathrm{mp}}$ | jaw orientation from the cameras |
| $\mathbf R_{\mathrm{closed}}$, $\mathbf R_{\mathrm{ref}}$ | rotation of the closed reference pose ([an02](an02_frames_and_kinematics.md) §4) and of the rest reference pose (§7.1) |
| $\mathrm{Log}$, $\mathrm{Exp}$ | rotation to rotation vector and back |
| $\theta(\mathbf R)=[\mathrm{Log}\thinspace \mathbf R]_y$ | opening angle, the $y$ component in the maxillary frame |

## 1. What was recorded

Each IMU is a BNO085. It combines its gyroscope and accelerometer on the chip into an orientation. The
gyroscope follows fast turns but drifts slowly. The accelerometer feels gravity and corrects the
tilt. Nothing corrects the turn about the vertical, the heading, because the magnetometer is not used.

| Stream | Requested | Delivered |
|---|---|---|
| orientation (game rotation vector) | 390 Hz | 352 Hz<!-- \numAcqImuQuatDelivered --> median, 350<!-- \numAcqImuQuatDeliveredMin --> to 399 Hz<!-- \numAcqImuQuatDeliveredMax --> over takes and IMUs |
| acceleration with gravity | 250 Hz | 245 Hz<!-- \numAcqImuAccelDelivered --> |

Two facts shape the rest of this page.

- **Two headings.** Each IMU starts with its own arbitrary heading. The two IMU worlds share the
  vertical but differ by the angle $\psi$, which can drift.
- **No gyroscope stream.** Angular velocities are differences of the orientation
  ([h04](../hardware/h04_imu_subsystem.md) §6.3 gives the reason).

### Dynamic calibration

The BNO085 recalibrates itself while it detects stillness, without a message. This was on in every
recording ([cv02](../calibration_validation/cv02_imu_calibration.md) §7). A correction could show up
as a step in the opening error after a still period, so an audit looked for such steps.

- **Method.** A period counts as still when both IMUs turn slower than 2°/s for at least 2 s. The
  audit compares the error of the opening angle before and after still periods.
- **Steps.** No change of the error exceeded the noise threshold of its recording.
- **Jumps between phases.** The error jumped by a median 0.62°<!-- \numDyncalJumpStill --> after
  stillness and by 0.31°<!-- \numDyncalJumpOther --> otherwise (p =
  0.06<!-- \numDyncalJumpP -->), pooled over all transitions. The ICORR paper compares the participants, with
  0.76°<!-- \numDyncalPpStill --> against 0.35°<!-- \numDyncalPpOther --> (p =
  0.18<!-- \numDyncalPpP -->). Both are descriptive.
- **Reading.** The larger jump depends on the assumed mounting, which a step inside the sensor would
  not. It fits a small mounting error that shows when the posture changes after rest.

The fit in the take (§3) and the resets (§7.7) absorb such effects. Steps without resets carry them
together with the normal gyroscope drift.

## 2. Preprocessing

The two IMUs and the cameras sample at different times. All signals are therefore cleaned and moved
to one common time grid of 200 Hz.

1. **Drop bad samples.** Samples with accuracy level 0 (unreliable) are removed.
2. **Sort the time stamps.** Up to 0.63 %<!-- \numAcqImuStampBackQuatMax --> of the orientation
   intervals of a take step backwards, mostly from the sensor's own report timing. The samples are
   sorted, and of repeated stamps the first is kept
   ([h05](../hardware/h05_microcontroller_firmware.md) §12.1).
3. **Interpolate.** Orientations are interpolated along the shortest rotation (Slerp), accelerations
   linearly. Gaps above 0.05 s stay empty.

## 3. One-time in-take calibration

An IMU reports how its own chip turns, not how the jaw turns. Three constant rotations are missing.
These are the mounting of each IMU and the heading offset between them. One short task, recorded by
the cameras as well, is enough to find them. The IMUs then predict the jaw orientation in all other
tasks.

```math
{}^{\mathrm{max}}\hat{\mathbf R}_{\mathrm{mp}}(t) = \mathbf A\,\mathbf M(t)\,\mathbf X,\qquad
\mathbf M(t)=\mathbf R_{\mathrm{cra}}(t)^\top\,\mathbf R_z(\psi)\,\mathbf R_{\mathrm{mta}}(t).
```

Read from right to left, the model goes from the jaw array to the jaw IMU, through the common
vertical world to the head IMU, and into the maxillary frame. $\mathbf M(t)$ uses only the IMUs and
$\psi$.

**Fit.** The free motion of about 15 s is used, evenly thinned to at most 800 frames. The three
rotations (seven numbers) minimize the angle between the predicted and the optical orientation:

```math
\min_{\mathbf A,\,\psi,\,\mathbf X}\ \tfrac12\sum_i\bigl\lVert\mathrm{Log}\bigl(\hat{\mathbf R}_i^\top\mathbf R_{\mathrm{opt},i}\bigr)\bigr\rVert^2 .
```

The cost has several local minima. The solver therefore starts from many points, a hand-eye solution
for $\mathbf X$ (Park and Martin) and six random ones, each with eight headings. The four best starts
are refined with Levenberg–Marquardt, and the lowest cost wins.

**Limits.** $\mathbf A$ and $\psi$ can be told apart only when the head turns. The prediction needs
only their product, so this does not matter here. The heading drifts after the fit, and the opening
angle then drifts by 0.1 to 1.0°/min. <!-- num-ok: record of run r24 -->

## 4. Opening-angle estimators

Three estimates of the opening angle are compared with the optical one. They differ in what they
trust, the integrated turning, gravity, or a mix. All refer to the closed pose.

**`quat`, the calibrated orientation.** It uses the prediction of §3. It is smooth but drifts slowly.

```math
\theta_{\mathrm{quat}}(t) = \theta\bigl(\hat{\mathbf R}(t)\,\mathbf R_{\mathrm{closed}}^\top\bigr).
```

**`tilt`, gravity only.** Both accelerometers see gravity when nothing moves. When the jaw opens, the
gravity direction turns in the jaw IMU but not in the head IMU. The angle between the two directions
about the $y$ axis is the opening. This has no drift and needs no heading. It is wrong as soon as
other accelerations add to gravity.

```math
\theta_{\mathrm{tilt}} = -\angle_y\bigl(\mathbf A\,\hat{\mathbf f}_{\mathrm{cra}}\to\mathbf R_{\mathrm{closed}}\mathbf X^\top\hat{\mathbf f}_{\mathrm{mta}}\bigr),\qquad \hat{\mathbf f}=\mathbf f/\lVert\mathbf f\rVert .
```

It counts only while both IMUs are nearly still, that is when $\lVert\mathbf f\rVert$ is within 5 %
of $g$.

**`comp`, the complementary filter.** It follows the fast changes of `quat` and lets `tilt` pull the
level back slowly. With the grid step $\Delta t$ and the time constant $\tau$ = 1 s,

```math
\theta[k] = \alpha\,\bigl(\theta[k-1] + \Delta\theta_{\mathrm{quat}}[k]\bigr) + (1-\alpha)\,\theta_{\mathrm{tilt}}[k],\qquad \alpha = \frac{\tau}{\tau + \Delta t}.
```

While the IMUs move, only the `quat` step is added.

**Agreement.** For each task the study reports the RMS error (RMSE) and the mean error against the
optics. The calibration task is left out of the cohort results. The median RMSE of `quat` in
open_close is 0.8°<!-- \numReqImuRmse --> with a 95 % CI of [0.5, 1.2]<!-- \numReqImuRmseCI -->. The
time lag between IMU and optics is the shift, within 100 ms, at which their angular velocities
correlate best.

## 4a. IMU opening model and the agreement of the inertial with the optical opening

Clinicians measure opening in millimetres between the incisors, but an IMU measures an angle. Both
are closely linked in each person, because the condyles slide forward in a similar way at every
opening. A small model per person converts one into the other:

```math
\widehat{O}(\theta) = a_1\,\theta + a_2\,\theta^2 .
```

The coefficients come from the optical open_close cycles ([an02](an02_frames_and_kinematics.md) §6).
The model is applied to the peak IMU angle of each cycle in two ways.

| Model | Coefficients from | What it shows |
|---|---|---|
| Generic (`loso`), planned primary | mean of all other participants | use without cameras for a new person |
| Own (`subject`, D26) | the participant's other cycles | use after one session with cameras |

**Agreement** (C3a). The error of each cycle is the difference to the optical opening. The limits of
agreement are the range that holds about 95 % of these errors. The study reports the larger absolute
limit ([an07](an07_statistics.md) §9), here from 126<!-- \numImuOpeningCycles --> open-close cycles.

| Model | Largest limit | Upper 95 % bound |
|---|---|---|
| Generic | 3.8 mm<!-- \numReqImuLoaGeneric --> | 6.3 mm<!-- \numReqImuLoaGenericUpper --> |
| Own | 3.1 mm<!-- \numReqImuLoaOwn --> | 4.3 mm<!-- \numReqImuLoaOwnUpper --> |

**Limits.** The model knows only opening. It cannot see protrusion or sideways motion.

## 5. Signals for timing and decoding

Four signals from the IMUs feed the timing analysis and the decoders
([an05](an05_timing_and_onsets.md)). All offline filters are symmetric in time, so they do not shift
an onset.

| Signal | How it is computed |
|---|---|
| Opening velocity $\omega$ | derivative of $\theta_{\mathrm{quat}}$, centred mean over 5 samples (25 ms) |
| Relative acceleration | size of the difference of both accelerations without gravity |
| Opening acceleration $\alpha$ | second derivative of $\theta_{\mathrm{quat}}$ after a zero-phase low-pass at 15 Hz |
| Decoder inputs | angular velocity and gravity-free acceleration of each IMU, without calibration |

**Removing gravity.** An accelerometer at rest shows $g$ upwards. To see only motion, the signal is
turned into the IMU world with the IMU's own orientation, and gravity is subtracted. The jaw signal is
then turned by $\psi$ into the head IMU's world, and the difference is taken:

```math
\mathbf a = \mathbf R\,\mathbf f - g\,\mathbf e_z,\qquad
a_{\mathrm{rel}}=\lVert\mathbf R_z(\psi)\,\mathbf a_{\mathrm{mta}} - \mathbf a_{\mathrm{cra}}\rVert .
```

**Limits.** A tilt error of 1° leaves about 0.17 m/s² of gravity in the signal. This can look like an
early onset. [s05](../software/s05_imu_processing.md) §3.1 compares the ways to remove gravity.

## 6. Movement bandwidth (exploratory)

How fast must a controller be to follow the jaw? The answer is the highest frequency that jaw motion
really contains (X1). Any movement is a sum of slow and fast oscillations, and the power spectrum
shows how much each frequency contributes. The bandwidth $f_{95}$ is the frequency below which 95 %
of the power lies.

**The problem.** The IMU also shows power at 10 to 30 Hz that is not jaw motion but contact of the
teeth and effects of the on-chip fusion. A true movement must appear in the cameras as well. The
coherence measures at each frequency how well two signals agree, from 0 (unrelated) to 1. The IMU
spectrum is therefore weighted with the coherence $C$ between the IMU and the unsmoothed optical
angular velocity (D12).

```math
P_{\mathrm{coh}}(f) = C'(f)\,P_{\mathrm{imu}}(f),\qquad
C'(f) = \mathrm{clip}\Bigl(\frac{C(f) - 1/K}{1 - 1/K},\,0,\,1\Bigr).
```

$P_{\mathrm{imu}}$ is the power spectrum of $\omega$ and $K$ the number of averaged segments. Even
unrelated signals reach a mean coherence of about $1/K$, and the correction removes this.

| Parameter | Value |
|---|---|
| Common rate | 40 Hz, the camera rate, after an anti-alias low-pass at 16 Hz |
| Segments | 160 samples (4 s), Hann window, 50 % overlap |
| Range | up to 20 Hz |
| Noise-limited task | coherence $C'\ge 0.5$ reaches less than 2 Hz, the task is then left out |

**Result.** Each participant counts with the largest $f_{95}$ of opening, chewing and free motion. The
design value (estimated 95th percentile) is 8.4 Hz<!-- \numReqBandwidth -->, with a lower bound of
5.2 Hz<!-- \numReqBandwidthLower --> and a largest participant of
9.2 Hz<!-- \numReqBandwidthMax -->. The cameras limit the method to 20 Hz. Variants with only one
sensor or other limits are stored as sensitivities ([an07](an07_statistics.md) §13).

<a id="7-camera-free-jaw-pose-x5-exploratory-d28-path-2"></a>

## 7. Camera-free jaw pose (exploratory)

What is lost when the cameras are switched off? Cameras are bulky, and a wearable device would like
to do without them. The study, reported in the ICORR paper, removes the cameras step by step and
compares each step with the full optical tracking. The jaw pose has two parts, and they behave very
differently.

- **Rotation** works. The IMUs measure orientation directly, and only the heading drifts.
- **Translation** fails. The IMUs do not measure position. It must be guessed from the rotation or
  integrated from the acceleration, and both leave an error above the bound.

Cameras still serve for the calibration, that is for the mountings, the landmarks, the rest pose and
the training of the translation models. During the scored tasks only the IMUs are used. All
parameters were fixed before the first run on real data.

| Step | Id in the tables | Rotation | Translation |
|---|---|---|---|
| Optics | `E0` | cameras | cameras |
| In-take fit | `E1` | fit of §3 | none |
| Optical heading | `E2a` | mountings calibrated once, $\psi$ from the cameras at rest | none |
| IMU heading | `E2b` | the same, $\psi$ from the IMUs alone | none |
| Resets | `E3a`, `E3b` | `E2a` or `E2b`, corrected at every rest pose | none |
| Condyle hinge | `E4hinge` | resets | none, rotation about the condyles |
| Own, generic model | `E4own`, `E4gen` | resets | predicted from the rotation |
| Accelerometers | `E5` | resets | integrated twice |
| Accelerometers + own model | `E6` | resets | both combined |

The main rotation step is `E3b`. The suffixes `_slerp` and `_causal` mark an offline and a real-time
variant.

### 7.1 Reference and calibration

**Rest reference pose.** All steps start from $\mathbf T_{\mathrm{ref}}$, the mean optical jaw pose of
the rest phase. A reference from another moment would add a constant offset that is no IMU error.

**Mountings.** The rotation between an IMU and its array comes from a hand-eye calibration
([cv02](../calibration_validation/cv02_imu_calibration.md) §6). Each take uses the latest calibration
before it, because the mounting of the jaw IMU changed by about 6° between the last two recording
days (D37).

**Positions of the IMUs.** The accelerometer steps also need the position of each IMU on its array.
It is estimated from a calibration movement, since a point away from the rotation centre feels extra
acceleration ([an14](an14_system_validation.md) §11a).

### 7.2 Rotation since the last rest pose

Errors that stay constant cancel when only the change since a rest pose is used. With $\mathbf M_c$
the IMU product of §3 at that rest pose, the jaw rotation since then is

```math
\mathbf R(t) = \mathbf A\,\mathbf M(t)\,\mathbf M_c^\top\,\mathbf A^\top .
```

- **Jaw mounting.** $\mathbf X$ cancels completely.
- **Head mounting.** An error of $\mathbf A$ only tilts the rotation axis. An error of a few degrees
  hardly changes the opening angle.
- **Heading.** An error $\delta$ of $\psi$ cancels while the head keeps its tilt. When the head tilts
  by $\varphi$, an error of about $\delta\sin\varphi$ appears.

### 7.3 In-take fit

This step is the calibration of §3, relative to the rest reference pose. It is fitted to the cameras
in the same take. It therefore serves as the reference for what a direct fit to the cameras can reach.

### 7.4 Optical heading

The mountings are known, so only $\psi$ is missing. It is chosen so that the IMU product at rest
matches the product $\mathbf T=\mathbf A^\top\mathbf R_{\mathrm{closed}}\mathbf X^\top$ that the cameras
expect. The solution is closed-form. With
$\mathbf B = \sum_t\mathbf R_{\mathrm{mta}}\mathbf T^\top\mathbf R_{\mathrm{cra}}^\top$ over the rest samples,

```math
\psi = \mathrm{atan2}\bigl(B_{01}-B_{10},\ B_{00}+B_{11}\bigr).
```

### 7.5 IMU heading

Can the heading be found without any camera? The idea is that the jaw returns to the same rest pose
again and again. With the right $\psi$ the IMUs report the same relative orientation each time. With a
wrong $\psi$ these orientations scatter as soon as the head is tilted differently. The method
searches the $\psi$ with the least scatter $J$ around the mean orientation $\bar{\mathbf M}$:

```math
J(\psi) = \min_{\bar{\mathbf M}}\sum_t\lVert\mathbf M_t(\psi) - \bar{\mathbf M}\rVert_F^2 .
```

1. For each $\psi$ on a 10° grid, rest poses are detected (§7.6). The $\psi$ with the longest total
   rest time is the start value.
2. The scatter is minimized within ±10° around it, and the rest poses are detected again.
3. The same is repeated within ±2°.

**Limits.** The method needs head tilt. It is used only when the head verticals of the rest poses
differ by at least 10°<!-- \numCfPsiMinTiltDeg -->. This held for 6<!-- \numCfPsiIdent -->
participants. The other 7<!-- \numCfPsiFallback --> fall back to the optical heading.

### 7.6 Rest-pose detection

The resets need moments at which the jaw pose is known. The best one is the rest pose, with the jaw
closed and still. The IMUs detect it when all three conditions hold.

| Condition | Value |
|---|---|
| Opening angle | below the 90th percentile of the rest phase plus 1° |
| Relative turning speed | below 5°/s, as the mean over the last 0.1 s |
| Duration | at least 0.3 s |

The detector found 0.938<!-- \numCfDetSensitivity --> of the optical rest periods (median
sensitivity). Only 0.125<!-- \numCfDetPrecision --> of its detections matched one (median
precision). Most resets thus happen at moments that the optical data do not count as rest. The
opening error still stays within its bound (§7.15).

### 7.7 Resets

Drift grows with time, so it is removed whenever the true pose is known. At every detected rest pose
the estimate is set back, like a clock that is corrected at each time signal. The errors of different
resets do not add up.

1. A rest pose is confirmed after 0.3 s.
2. The heading $\psi$ is fitted again on this window, with the formula of §7.4 and the rest reference
   as target.
3. The mean orientation of the window becomes the new reference $\mathbf M_c$ of §7.2.
4. While the jaw stays at rest and closes further, the reset moves to the most closed window.

In real time a reset holds until the next one. The offline variant blends smoothly between two resets.
**Limit.** Each reset assumes that the jaw is in the rest pose. A jaw held slightly open or to the
side becomes an error until the next reset.

### 7.8 Condyle hinge

The simplest guess for the position lets the jaw rotate about the midpoint of the condyles, without
any slide. With $\mathbf p_0$ and $\mathbf c_0$ the incisor and the condyle midpoint at rest,

```math
\hat{\mathbf p}(t) = \mathbf R(t)\,(\mathbf p_0 - \mathbf c_0) + \mathbf c_0 .
```

### 7.9 Own and generic model

The condyles slide forward when the jaw opens, so the rotation says something about the translation.
A regression learns this relation from free motion with cameras and then predicts the slide
$\hat{\boldsymbol\tau}(t)$ from the IMU rotation. The slide is added to $\hat{\mathbf p}(t)$ of §7.8.

```math
\hat{\boldsymbol\tau}=\mathbf F\,\mathbf C,\qquad
\mathbf F = \bigl(\rho_x,\ \rho_y,\ \rho_z,\ \rho_x^2,\ \rho_y^2,\ \rho_z^2,\ \tanh(\dot\theta/h)\,\rho_y\bigr).
```

$\boldsymbol\rho$ is the rotation vector since rest in degrees. The last term lets the path differ
between opening and closing, with $h$ = 20°/s. There is no constant term, because the slide is zero
at rest.

**Ridge regression.** The coefficients $\mathbf C$ minimize the squared error plus a penalty
$\lambda$ on large coefficients. The penalty keeps the model stable when the features resemble each
other. $\lambda$ is chosen by cross-validation, from $10^{-8}$ to $10^{2}$. The own model
leaves out blocks of the training data, and the generic model leaves out whole participants.

| Model | Training data | Scaling |
|---|---|---|
| Own | the participant's free motion | none |
| Generic | free motion of all other participants | by the distance from incisor to condyles |

**Limits.** The model knows only movements like those in free motion. Pure protrusion has a large
slide and almost no rotation, so the rotation can hardly predict it.

### 7.10 Accelerometers

Integrating an acceleration twice gives a position, so accelerometers could in principle replace the
cameras. The difference of the two accelerations of §5, kept as a vector, is the acceleration of the
jaw IMU relative to the head IMU. A Kalman filter integrates it. At each rest pose the filter receives
the known position as a measurement.

**Kalman filter.** It keeps an estimate of position $p$, velocity $v$ and accelerometer bias $b$ for
each axis, together with their uncertainty. Between rest poses it predicts with the measured
acceleration $u$ over the step $\Delta$:

```math
\begin{pmatrix}p\\v\\b\end{pmatrix}_k=\begin{pmatrix}1 & \Delta & -\tfrac12\Delta^2\\ 0 & 1 & -\Delta\\ 0 & 0 & 1\end{pmatrix}\begin{pmatrix}p\\v\\b\end{pmatrix}_{k-1}+\begin{pmatrix}\tfrac12\Delta^2\\ \Delta\\ 0\end{pmatrix}u .
```

At a rest pose it corrects all three values, weighted by the uncertainties. A smoother then runs
backwards and uses the later rest poses as well (`E5`). The forward filter alone is the real-time
variant. The noise levels come from the rest phase, with fixed lower limits, and the drift of the bias
has a fixed size (§8). Nothing is tuned to the result.

**Why it fails.** The error exceeds that of the own model by
329 mm<!-- \numCfConTransEFiveEFourOwn --> (median difference). The equations explain why.

- A tilt error of 1° leaves about 171 mm/s² of gravity in the signal, the same order as the jaw
  motion itself.
- A constant error $\delta a$ grows to $\tfrac12\thinspace \delta a\thinspace T^2$ in position. For 1° and $T$ = 3 s
  between two rest poses this is about 0.8 m.
- The bias state can only absorb an error that stays constant over several rest poses.

### 7.11 Accelerometers and own model

The own model is rough but does not drift. Its prediction enters the Kalman filter of §7.10 as an
extra position measurement, five times per second. Its uncertainty is the cross-validation error of
the model. The rest poses keep their own, smaller uncertainty. This removes the drift, but the
accuracy stays that of the model.

### 7.12 Movement-class model (not computed)

A separate translation model for each predicted movement class (`E7`) was planned. Its rule was never
fixed, so the tables hold only empty rows for it.

### 7.13 Error decomposition and task model

Where does the error of the own model come from? Two tests replace one part of it with the cameras.
They are no camera-free results.

| Test | Rotation | Translation | Incisor RMSE |
|---|---|---|---|
| Error of the translation model (`X5b_model`) | cameras | own model | 2.5 mm<!-- \numCfOracleModel --> |
| Error of the rotation (`X5b_rotation`) | IMUs | cameras | 1.9 mm<!-- \numCfOracleRotation --> |

The parts do not add up to the full error, because the model also reacts to the rotation error. A
third test (`X5c`) trains one model per movement class and uses the true task. It shows the best that
the model of §7.12 could reach.

### 7.14 Scoring

The estimates pass the same 6 Hz low-pass as the optical reference, so both have the same bandwidth.
The errors are then computed per task.

| Measure | Definition |
|---|---|
| `rmse_open_deg` | RMSE of the opening angle |
| `rmse_geo_deg` | RMSE of the full rotation, the angle between both orientations |
| `rmse_inc_mm` | RMSE of the 3-D incisor position |

The scored tasks are opening, chewing, protrusion and laterotrusion. Free motion is left out because
some steps were fitted on it. It is reported separately for the steps that never saw it, with an
opening RMSE of 1.04°<!-- \numCfFreeOpenEThree --> for the resets.

Drift is the slope of the opening error against time, in °/min. The amplitude of each cycle is also
compared with a Bland–Altman analysis.

### 7.15 Cohort statistics, bounds and results

Each participant counts with the median RMSE over the scored tasks. The cohort value is the median
with a 95 % bootstrap interval. The bounds were fixed in the plan, 1.2°<!-- \numCfOpenBound --> for
the opening angle and 2.0 mm<!-- \numCfIncBound --> for the incisor.

| Verdict | Condition |
|---|---|
| within | the whole interval lies below the bound |
| exceeds | the whole interval lies above the bound |
| compatible | the median lies below the bound, the interval crosses it |
| inconclusive | the median lies above the bound, the interval crosses it |

| Step | RMSE | Verdict |
|---|---|---|
| In-take fit, opening | 0.83°<!-- \numCfOpenEOne --> | within |
| Optical heading, opening | 0.78°<!-- \numCfOpenETwoA --> | within |
| Resets, opening | 0.88°<!-- \numCfOpenEThreeB --> | within |
| Own model, incisor in opening and chewing | 4.3 mm<!-- \numCfIncEFourOwnRot --> | exceeds |

Selected pairs of steps are compared with Wilcoxon tests and Holm correction. The other values are in
[an07](an07_statistics.md) §15.

## 8. Parameters

| Key | Value | Meaning |
|---|---|---|
| `stages.imu.calibration_phase` | free_motion | task of the in-take calibration (§3) |
| `stages.imu.grid_hz` | 200 | common time grid (§2) |
| `stages.imu.quasi_static_tol` | 0.05 | limit for "nearly still", share of $g$ (§4) |
| `stages.imu.tau_s` | 1.0 | time constant of the complementary filter (§4) |
| `stages.imu.omega_smooth_s` | 0.02 | smoothing of $\omega$, rounded to 5 samples (§5) |
| `stages.qc.imu.gap_s` | 0.05 | longest gap that is interpolated (§2) |
| `stages.timing.c2e.alpha_cutoff_hz` | 15 | low-pass for $\alpha$ (§5) |
| `closed` | 0.90, 1°, 5°/s, 0.3 s, 0.1 s | rest-pose detection (§7.6) |
| `bridge` | 1 mm/s², 0.05 mm, 20 | noise floors and bias drift of the Kalman filter (§7.10) |
| `pseudo_hz` | 5 | rate of the model measurements (§7.11) |
| `ridge_log10_lambda`, `ridge_folds` | −8 to 2 in 21 steps, 5 | ridge regression (§7.9) |

The keys without a prefix belong to `stages.camerafree` in `experiments/dataset_study/study.yaml`. The
others are in `software/biomech/biomech/etc/biomech.yaml`.

## Where it is in the code

All paths are below `software/biomech/biomech/`.

| Step | File |
|---|---|
| Preprocessing, in-take calibration | `imu/preprocess.py`, `imu/calibration.py` |
| Opening angle, timing signals, bandwidth | `imu/analysis.py`, `spectral.py` |
| Agreement in the cohort | `stats/cohort_misc.py` |
| Camera-free methods and stage | `imu/camerafree.py`, `imu/stage_camerafree.py` |
| Camera-free statistics | `stats/cohort_camerafree.py` |
| Positions of the IMUs | `imu/lever.py` |
| Audit of the dynamic calibration | `imu/dyncal.py`, `imu/stage_dyncal.py` |

The Kalman filter is in `software/jtsmm/jtsmm/imu/position.py`.

## See also

- [an02](an02_frames_and_kinematics.md): frames, opening angle and opening model.
- [an05](an05_timing_and_onsets.md): use of the IMU signals for timing.
- [an14](an14_system_validation.md): the IMU methods against a reference system.
- [cv02](../calibration_validation/cv02_imu_calibration.md): calibration of the IMUs.
- [Glossary](README.md#glossary-of-codes) of the codes in parentheses.

<!-- docs-reviewed: 2026-12-30 -->
