<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# cv05 — Reference validation protocol (Qualisys, Delsys, step ladder)

This is the protocol for comparing JTS-MM with laboratory reference instruments. It says what to
prepare, how to run a session, and what to record so that every result can be computed later without
going back to the lab. The instruments are not wired to JTS-MM. Their clocks are matched afterwards
from shared movements.

## At a glance

| Reference | What it checks | Quality (ISO 5725) |
|-----------|----------------|--------------------|
| 3D-printed step ladder with measured hole spacings | position error of JTS-MM and of Qualisys, static | trueness, precision |
| Qualisys Oqus camera system | optical and IMU motion, link between frames and triggers | agreement |
| Delsys Trigno wireless sEMG next to the JTS-MM electrodes | envelope, RMS, median frequency, onsets | agreement |

> [!WARNING]
> The participant is connected to the JTS-MM HAT, which runs on battery only, and to the wireless
> Delsys sensors. Make no signal or ground connection between JTS-MM and the Qualisys or Delsys
> equipment. JTS-MM is neither galvanically isolated nor certified
> ([`h07`](../hardware/h07_power_grounding_safety.md)). The ethics approval must cover the reference
> instruments.

**As run in October 2026.** The differences are fixed in the
[analysis plan](../../experiments/jtsmm_validation/analysis_plan.md).

- Two participants (s10, s14) had one comparison take each, with all three systems recording.
- The clocks were matched from the on/off bursts and the pointer motion in `mand_point_1` and from
  the last `free_motion`, not from the impacts of §3.
- The sEMG comparison is across sessions. Only the Delsys sensors were on the skin, and the JTS-MM
  signal comes from the dataset take of the same participant.
- Trueness comes from static 10 s takes on the step ladder, precision from 30 s takes.

**Rule for the session.** If something can only be found out in the lab, such as a distance, a photo,
a program setting or which file belongs to which take, write it into the session folder at once.

## 1. Items to settle before the first session

Settle these in the pilot (§9) and write them into `manifest.yaml` (§10).

| Item | Why it matters |
|------|----------------|
| Trigger rate, 30 or 40 Hz | exposure, motion blur, comparison rate |
| Marker family | detector of the session |
| Tag positions on both arrays, the ladder array and the wand | every pose |
| Number of landmark phases, 6 or 8 | registration |
| Hardware link between Qualisys and Delsys | case A or B (§3.5, §3.6) |
| Qualisys model, cameras, software version, meaning of its time stamp | bias below 1 ms |
| Delsys model, gyroscope in the sync sensor | signals for the clock match |
| sEMG cables, unshielded or shielded | noise results |

## 2. Equipment list

**JTS-MM.** Raspberry Pi 5 with HAT, two cameras on tripods on external trigger (configured distance
450 mm), both arrays with IMUs, electrode kit ([`cv03`](cv03_emg_setup_mvc.md)).

**Qualisys.** Oqus cameras, computer with the software QTM, calibration frame and wand,
retroreflective spheres (4 to 6.4 mm). Case A also needs the Delsys trigger module or the Delsys
integration of QTM.

**Delsys.** Base station with software, at least 4 to 6 sEMG sensors, and one extra sensor with an
accelerometer and, if possible, a gyroscope. This is the sync sensor.

| Fixture | Requirement |
|---------|-------------|
| Step ladder | printed. Its array plugs into each hole in the same orientation and has tags and at least 4 spheres |
| Gauge pins (h6) and calliper, or a CMM | to measure the hole spacings (§5.1) |
| Co-registration object | rigid plate with at least 2 tags and 4 spheres at known positions |
| Sync wand | rigid hand-held body with tags, at least 4 spheres and the sync sensor |
| Dual pointer | JTS-MM pointer with at least 4 spheres, seen by both systems |
| Impact pad | hard and flat, for example an aluminium plate |
| Clamp or stand | holds the jaw array still |
| Small items | thermometer (PLA grows by about 70 µm per metre and kelvin), camera, measuring tape, ruler |

Without a participant, use the jaw array as wand, because it carries an IMU. Tape the sync sensor to it.

## 3. Synchronization without a common clock

Two instruments that start by hand never share the same time. Their clocks also run at slightly
different speeds. If both record the same irregular movement, the two curves fit on top of each other at
exactly one time shift. The shift at the start and at the end of a take gives the offset and the speed
difference of the clocks.

### 3.1 Model

The JTS-MM master clock $t_M$ is the reference. Each other instrument $X$ (Qualisys $Q$, Delsys $D$)
has its own clock with an offset $\theta_X$ and a drift $\varepsilon_X$ per take.

```math
t_X = (1 + \varepsilon_X)\, t_M + \theta_X
```

Drift matters. A drift of 50 ppm adds 30 ms over 10 minutes, which is 3 mm at a jaw speed of
100 mm/s. Every take therefore starts and ends with a synchronization sequence (§3.3).

| Target of the clock match | Limit |
|---------------------------|-------|
| Motion | at most 1 ms (0.1 mm at 100 mm/s, 0.1° at 100°/s) |
| sEMG | at most 2 ms |

The uncertainty of the match is reported as part of the comparison and not as a property of the
instrument.

### 3.2 Why covering the markers is not enough

Uncovering the markers with a sheet of paper gives only a coarse time. Each system sees the markers
at its next frame, and JTS-MM needs the whole tag while Qualisys needs three of four spheres. The
[Monte Carlo simulation](cv05_sync_montecarlo.py) gives a bias of about 26 ms and a scatter of 8 ms
per event, or 2 to 3 mm at 100 mm/s. The start of a movement is a better coarse time, because the
target stays visible.

### 3.3 Synchronization sequences

Do one sequence at the start and one at the end of every take, where both camera systems see it. The
rest phases mark the movement, and the irregular timing makes the match unique.

**Without participant (S-wand, about 20 s)**

1. Rest for 2 s.
2. Strike the impact pad three times at about 0.2 to 0.5 m/s. Hold still for 1 s after each impact.
   Keep the tags facing the cameras.
3. Turn the wand for 10 s about all three axes without a rhythm, up to ±30°, at 0.3 to 3 Hz and at
   most about 100°/s. Faster motion blurs the tags.
4. Rest for 2 s.

**With participant (S-jaw, about 12 s)**

1. Rest for 2 s with the teeth together and the head still.
2. Move the jaw for about 5 s, fast and in random order (open, close, left, right, forward). Do not
   chew rhythmically, because a periodic movement fits at several times.
3. Rest for 2 s with the teeth together.
4. Clench as hard as possible for 1 s, then relax.

| Instrument | Impacts | Rotation | Clench |
|------------|---------|----------|--------|
| JTS-MM cameras, Qualisys | kink in the wand height | angle and angular speed | |
| JTS-MM IMU, Delsys sync sensor | spike in the acceleration | angular speed (gyroscope) | |
| JTS-MM and Delsys sEMG | | | envelope burst |

### 3.4 Estimators (offline)

**Idea.** The two camera systems use different coordinate frames, so their positions cannot be compared
yet. The angle by which a body has turned since the rest phase is the same number in every frame. This
angle is computed from both recordings, and one curve is shifted in time until both agree. Because the
whole curve is fitted and not a single event, the shift is found much finer than one camera frame.

**Formula.** For the same rigid body the two systems measure $R_Q(t) = A\thinspace R_J(t)\thinspace B$ with unknown
constant rotations $A$ (between the frames) and $B$ (between spheres and tags). The angle from a
reference time $t_0$ does not depend on them, and neither does the angular speed
$\lVert\omega\rVert$.

```math
\varphi(t) = \mathrm{angle}\!\left(R(t)\, R(t_0)^{\top}\right)
```

The same holds for the rotation of the jaw relative to the head,
$R_{\mathrm{rel}} = R_{\mathrm{CRA}}^{\top} R_{\mathrm{MTA}}$ (CRA is the head array, MTA the jaw array).

**Computation per take**, implemented and tested in
[`cv05_sync_estimation.py`](cv05_sync_estimation.py):

1. **Signal.** Compute $\varphi(t)$ from $R_{\mathrm{rel}}$ (S-jaw) or the wand (S-wand). The reference
   is the mean rotation of the rest phase before the movement.
2. **Windows.** Find rest, movement and rest in each recording from the smoothed angular speed
   (threshold about 8°/s, smoothing 0.3 s).
3. **Coarse lag.** Cross-correlate the angular speeds on a 1 kHz grid within ±1 to 2 s of the wall
   clock. The peak ratio compares the best peak with the second best. Near 1 the match is ambiguous, so
   check the wall clock or repeat the take.
4. **Fine lag.** Minimize the squared difference between both angles.

   $\displaystyle \hat\tau = \arg\min_\tau \sum_k \left[\varphi_J(t_k) - \bar\varphi_Q(t_k + \tau)\right]^2, \qquad t_k = t_{\mathrm{trig},k} + \tfrac{1}{2}\tau_{\mathrm{exp}}$

   The time $t_k$ is the middle of the exposure $\tau_{\mathrm{exp}}$. The Qualisys angle is averaged
   over the same exposure so that both signals carry the same blur.

   $\displaystyle \bar\varphi_Q(t) = \frac{1}{\tau_{\mathrm{exp}}} \int_{t-\tau_{\mathrm{exp}}/2}^{t+\tau_{\mathrm{exp}}/2} \varphi_Q(u)\thinspace du$

   The search grid is 20 µs with a parabolic refinement.
5. **Clock model.** The lags $\hat\tau_s$ and $\hat\tau_e$ at the times $t_s$ and $t_e$ of the two
   sequences give drift and offset. More than two sequences are fitted with a weighted line.

   $\displaystyle \hat\varepsilon = \frac{\hat\tau_e - \hat\tau_s}{t_e - t_s}, \qquad \hat\theta = \hat\tau_s - \hat\varepsilon\thinspace t_s$

6. **Plausibility.** The drift should stay below about 100 ppm. A lag change close to one camera
   frame (25 or 33 ms) is a frame matched to the wrong trigger and not drift.
7. **sEMG.** Cross-correlate the envelopes of the clench (moving RMS, 50 ms) of adjacent sensors.
   This lag includes the filter and radio delay of the Delsys sensor, as onset comparisons need.
8. **Uncertainty.** Estimate lags in a few 10 s windows inside the take and compare them with the
   clock model. The spread of these differences is the reported uncertainty. The standard error of
   the fit itself was too small by a factor of about 2 in simulation.

**When it fails.** A slow or rhythmic movement gives a flat or repeated minimum. Lost tags remove the
movement from the curve.

**Rule against circular results.** Fit only $\theta$ and $\varepsilon$ per take, and only on the
synchronization sequences. The windows inside the take are checks and are never fed back. A constant
timing error of JTS-MM would be hidden in the offset, so the next check is needed.

**Check of the frame link.** The jaw array carries tags and an IMU. The lag of the JTS-MM cameras
minus the lag of the JTS-MM IMU, both against Qualisys, must be constant and must not contain a whole
camera frame. Compare the start and the end of the take as well.

**Cross-check with impacts.** Fit $h(t) = v\thinspace \max(t_i - t, 0) + h_0$ to the wand height around each
impact time $t_i$, with the falling speed $v$ and the rest height $h_0$. For JTS-MM the model is averaged
over the exposure. In the IMUs the impact is the start of the acceleration spike.

| Expected precision | Value |
|--------------------|-------|
| Fine lag, simulation | 15 to 25 µs. In practice below 1 ms, limited by outliers, blur and time stamps |
| One impact, simulation | 0.46 ms for JTS-MM, 0.07 ms for Qualisys |
| Self-test, 300 s take with 40 ppm drift | drift within 0.4 ppm, time error at most 0.14 ms, sEMG lag within about 1 ms |

### 3.5 Case A, Qualisys and Delsys linked by hardware

QTM records the Trigno sensors in the same file, or the Trigno trigger module gives start and stop.
Both instruments are mains-side, so the link does not touch the participant. Only JTS-MM and Qualisys
then need a match, and Delsys inherits it. The sEMG lag and the sync sensor check the whole chain.

### 3.6 Case B, no link between Qualisys and Delsys

Estimate three lags in each sequence and combine them by weighted least squares. Two lags would be
enough, so the third one shows how well they agree.

| Pair | Signals | Expected spread |
|------|---------|-----------------|
| JTS-MM to Qualisys, $\delta_{JQ}$ | wand angle, impacts | at most 0.5 ms |
| JTS-MM to Delsys, $\delta_{JD}$ | clenches, IMU against sync sensor | 1 to 2 ms |
| Qualisys to Delsys, $\delta_{QD}$ | angular speed, impacts | at most 1 ms |

The closure residual $\delta_{JQ} + \delta_{QD} - \delta_{JD}$ would be zero for perfect lags. It is
the reported uncertainty. Case B is sufficient. Case A is more convenient and adds a check.

### 3.7 Meaning of the time stamps

JTS-MM stamps the start of the exposure, which lasts the pulse width plus 14.26 µs. Find out whether
QTM stamps the start or the middle of its exposure, and which delay the Delsys software applies per
sensor. The offset $\theta_X$ absorbs such constants, but write them down so that the offsets can be
explained.

## 4. Marker preparation

Do this once per rig and check it before each session.

1. **Spheres.** Put at least 4 spheres in an asymmetric layout on each body without covering the tags.
   Define the body in QTM from a static recording and export the definition.
2. **Tag positions.** Take the tag positions on each body from the CAD, check them by measurement and
   enter them in `optical.yaml`.
3. **Offsets between spheres and tags.** Store the CAD values. The final offsets are computed later
   from static poses in at least 3 orientations per body (block B1), recorded before the arrays are on
   the participant.
4. **Dual pointer.** Calibrate the tip once from one pivot recording seen by both systems. Note both
   tip offsets and residuals.
5. **Infrared flashes.** Use matte tag prints and point the Oqus cameras away from the Pi cameras. The
   tag detection rate must be the same with the flashes on and off.

## 5. Step ladder

### 5.1 Measure the hole spacings

The nominal spacing is not the true one, because prints deviate by about 0.1 to 0.2 mm. Measure once
before the first session, after any drop, and at least once a year.

| Method | How |
|--------|-----|
| CMM (best) | centre of each hole at a defined depth, all spacings $d^\ast_{ij}$ with uncertainty |
| Gauge pins (good) | $d^\ast_{ij} = L_{\mathrm{over}} - d_{\mathrm{pin}}$, at least 3 times per pair, at the depth of the array |

$L_{\mathrm{over}}$ is the outer distance over two pins of diameter $d_{\mathrm{pin}}$ in holes $i$ and
$j$. Record the instrument and its uncertainty, the temperature, the table of spacings (CSV), a photo
with hole numbers, the pin axis point in the array frame, and whether the key reproduces the
orientation.

### 5.2 Recording procedure (block B2)

1. Fix the ladder to a rigid base.
2. Choose at least 3 placements: along the camera x axis, along y, along depth, diagonal, centre and
   edge of the volume. Both systems must see the array in every hole.
3. Photograph and label the placement.
4. Insert the array in hole 1 and hold it still for at least 3 s with hands off. Continue to the last
   hole.
5. Repeat the whole row 3 times with new insertions.
6. Press SPACE for each insertion. A missed press can be recovered from the pose speed. Note the order
   of the holes.

### 5.3 Result

The camera frame is not aligned with the ladder, but the distance between two holes is the same in every
frame. The error is therefore computed from distances. With the mean position $\bar p_i$ of the pin
axis point in hole $i$, the error of each pair of holes is

```math
e_{ij} = \lVert \bar p_i - \bar p_j \rVert - d^*_{ij}
```

Report the mean (trueness), SD, RMS and maximum, the slope of measured against true distance, the
dependence on position, the repeatability after new insertions, and the rotation between holes
(nominally zero). A slope other than 1 is a scale error, for example from a wrong board size in the
camera calibration. Compute the same for Qualisys, which gives the uncertainty of the reference.

## 6. Session plan (blocks)

Each block is at least one `jtsmm record` take that all instruments record at the same time, with a
synchronization sequence at both ends. Keep takes at 5 minutes or less, so that a linear drift is a
safe model. Note the start time of each take on each computer (NTP on both if possible).

| Block | Participant | Content | Duration |
|-------|-------------|---------|----------|
| B0 | no | calibrations, then 5 × S-wand with jaw array and sync sensor | 10 to 15 min |
| B1 | no | static bodies and pointer pivot | 4 min |
| B2 | no | step ladder, at least 3 placements × all holes × 3 insertions | 20 to 30 min |
| B3 | no | clamped jaw array, still for 120 s at the working distance | 3 to 6 min |
| B4 | yes, electrodes on | 3 short maximal clenches, 1 s on, 2 s off | 1 min |
| B5 | yes | landmarks, MVC take, movements | 30 to 40 min |
| B5s | yes | opening and closing and chewing with short exposure (100 Hz, 2 ms) | 5 min |
| B6 | yes, then no | B4 again, remove the sensors, B1 and one wand take again | 3 min |

| Block | Purpose and details |
|-------|---------------------|
| B0 | [Camera calibration](cv01_camera_calibration.md), QTM wand calibration, [IMU mounting](cv02_imu_calibration.md) if an IMU was remounted. Gives the check of the frame link |
| B1 | Co-registration object 10 s, each body and the pointer 10 s in at least 3 orientations, pivot 20 s. Gives the offsets (§8.2) |
| B3 | Static precision. Add 2 more distances or angles if time allows |
| B4 | Links both sEMG systems with the participant in place |
| B5s | Share of motion blur in the error |
| B6 | Shows whether timing and registration stayed stable |

**Block B5 in order**

1. Landmarks with the dual pointer, 6 or 8 phases. Both systems record the same placement.
2. MVC take (`mvc_opening`, then `mvc_closing`), recorded by Delsys too.
3. Opening and closing, laterotrusion left and right, protrusion and retrusion, cyclic chewing, each
   3 × 30 s.
4. Opening at 3 speeds.
5. Gum chewing for 30 s.

The MVC take comes before the movements. Every take starts and ends with S-jaw.

## 7. Settings and commands per instrument

### 7.1 JTS-MM

```bash
# once per session
jtsmm doctor
jtsmm emg check

# blocks without participant
jtsmm record --optical-track --optical-config software/optical/etc/optical.yaml \
  --protocol cv05_B2 --meta block=B2 --meta placement=x_axis --meta qtm_file=<name> \
  --meta delsys_file=<name> --meta operator=<id>

# blocks with participant
jtsmm record --mvc --subject <hash> --protocol cv05_B5_mvc --meta block=B5 ...
jtsmm record --optical-track --optical-config ... --use-experiment-plan \
  --subject <hash> --protocol cv05_B5 --meta block=B5 ...

# after every take
jtsmm integrity check --strict <session_dir>
```

- Add the wand as an extra body in `optical.yaml`, or use the body of the ladder array.
- Mark each synchronization sequence with SPACE, or find it later from rest and movement.
- Keep `trigger_after_cameras: true`, the period compensation and gain 6 as shipped.
- Keep the raw camera images at least for B0 to B3, so that tags can be detected again. Record these
  with `optical track --persist-frames`, which records the cameras alone.
- `jtsmm record` keeps only small previews.
- After B0, do not change exposure, gain, focus or camera position. If something moves, repeat B0 and
  B1 and note it.
- Note the cable type with `--meta cabling=<bringup|shielded>`.

### 7.2 Qualisys (QTM)

- Record free-running at a fixed rate, for example 200 Hz, with a short marker exposure.
- Save the raw `.qtm`, the calibration (`.qca` and report), the body definitions and the project
  settings.
- Export per take the bodies as TSV with frame number, time, position, rotation matrix and residual,
  and the markers as TSV or C3D. In case A also export the Delsys data.
- Switch gap filling and smoothing off in the export, or export raw and filled data separately.
- Note the software version, rate, exposure, meaning of the time stamp, camera serial numbers and
  positions, and the residual of the calibration.

### 7.3 Delsys

- Put one sensor per muscle directly next to the JTS-MM electrodes, along the fibres. Measure and
  photograph the offset (mm and direction).
- Skip the digastric if both sensors do not fit, and write it down.
- Fix the sync sensor rigidly to the wand, with its IMU at the highest rate.
- Record at the native sEMG rate (about 2 kHz) and note the filter setting.
- Save the native file and a CSV with a time column per channel. Note the serial numbers, the muscle
  per channel, the software version and the documented delay per sensor type.

## 8. Offline evaluation

### 8.1 Time registration

1. Check the JTS-MM frame link with `jtsmm integrity check`. The median offset must stay below 1.5
   frames and the slope below 50 µs/s.
2. Run the computation of §3.4 for both sequences of each take and each instrument.
3. In case A apply the hardware link, and use the clench lag as check. In case B solve the three lags
   and report the closure residual.
4. Run the check of the frame link with the wand takes of B0 and B6.
5. Evaluate Qualisys at the middle of each JTS-MM exposure with
   $t_Q = (1 + \hat\varepsilon)\thinspace t_M + \hat\theta$, after averaging over the exposure. Rotations are
   interpolated on the sphere (SLERP).
6. Report static and moving phases separately, with the clock uncertainty next to each result in
   motion.
7. Store windows, lags, errors, peak ratios, clock model and residuals per take in `sync/`.

### 8.2 Spatial registration

Both systems see the same arrays, but one follows the tags and the other the spheres. Before their poses
can be compared, the constant offset between tags and spheres must be known. Errors in this
registration must not look like tracking errors, so both systems share one set of anatomical frames.

**Main quantity.** The pose of the jaw array relative to the head array depends on neither camera
frame. With $T_J$ from JTS-MM and $T_Q$ from Qualisys, the two differ only by the offsets of the spheres
on the head array ($B_C$) and on the jaw array ($B_M$).

```math
T_Q = B_C^{-1}\, T_J\, B_M
```

1. Solve $B_C$ and $B_M$ from the static poses of block B1 and report the residuals.
2. Digitize the six dental landmarks once with the dual pointer. Derive one set of anatomical frames and
   apply it to both systems through the offsets. The placement error of the operator then cancels.
3. Check that the landmarks of both systems agree within about 0.1 to 0.3 mm.
4. For the ladder and absolute plots, align the camera frames with the co-registration object (Kabsch
   method). Check with the ladder holes and with B6, and report all residuals.

Do not build separate frames per system. An error of 0.1 mm over 35 mm turns the frame by 0.16°, which
looks like a tracking error of 0.14 mm at 50 mm.

### 8.3 Metrics

| Domain | Measures |
|--------|----------|
| Motion | RMSE, bias and 95th percentile per axis and norm, rotation angle error, Bland–Altman 95 % limits, ICC with its form, least-products regression with confidence intervals |
| Motion, dependence | error against incisal speed, B5 against B5s |
| Clinical | maximum opening, laterotrusion, protrusion, chewing envelope, per participant or mixed model |
| IMU | rotation angle error against Qualisys, heading drift rate, lag of the angular speed |
| sEMG | envelope correlation and concordance, Bland–Altman and RMS in % MVC, median and mean frequency, onset difference, coherence 20 to 450 Hz, resting noise |
| Combined | time from sEMG onset to motion onset, with JTS-MM alone and with both references |

Both sEMG signals pass the same filters after resampling
([mains removal](../software/s09_mains_removal.md)). The import of the reference recordings and the
metrics are stages of the analysis pipeline. What each measure means is explained in
[`an14`](../analysis/an14_system_validation.md).

## 9. Pilot session without participant

Do this first. One volunteer is needed for a take with S-jaw.

- [ ] Wand and dual pointer are defined in both systems. Tags stay detected during the rotation.
- [ ] Pointer pivot recorded in both systems, residuals noted.
- [ ] Impacts are clean kinks in both camera systems and spikes in both IMUs.
- [ ] Clock match on 3 pilot takes, one of them with S-jaw. Peak ratio clearly above 1, drift of tens of
      ppm, spread inside the take at most 1 ms, closure residual (case B) at most 1 ms.
- [ ] Check of the frame link is constant over the takes, without steps of a whole frame.
- [ ] Case A only: hardware link agrees with the sync sensor.
- [ ] Meaning of the QTM and Delsys time stamps and sensor delays known (§3.7).
- [ ] Tag detection rate is the same with the Oqus flashes on and off.
- [ ] One ladder placement analysed to the end, with sensible errors for both systems.
- [ ] Items of §1 filled in, `jtsmm.yaml` and `optical.yaml` frozen and their hashes noted.

## 10. Session folder and manifest

```text
validation/
└── 2026-MM-DD_<subject-hash or BENCH>/
    ├── manifest.yaml            # template below
    ├── notes.md                 # timeline: block, start/stop wall time, anything unusual
    ├── jtsmm/                   # one session dir per take (session.h5, frames/, integrity report)
    ├── qtm/                     # *.qtm, *.qca, calibration report, body definitions, exports
    ├── delsys/                  # native files + CSV exports
    ├── calib/                   # camera bundle, imu_mounting.json, optical.yaml, jtsmm.yaml
    ├── metrology/               # ladder spacings (CSV), instrument, uncertainty, temperature, photo
    ├── photos/                  # setup, camera positions, electrode sites with ruler, placements
    └── sync/                    # lags, clock model, closure residual per take
```

```yaml
# manifest.yaml (template)
session: 2026-MM-DD_S01
operator: <id>
subject: {id_hash: <hash>, age: , sex: , max_opening_mm: , upper_intermolar_mm: , lower_intermolar_mm: }
jtsmm:
  git_commit: <hash>
  firmware: <version>
  config_hash: {jtsmm_yaml: , optical_yaml: }
  trigger: {rate_hz: , width_us: 12000, short_profile: {rate_hz: 100, width_us: 2000}}
  marker_detector: <apriltag|aruco>  # dictionary/family
  cabling: <bringup|shielded>
  camera_baseline_mm_measured:
qualisys:
  model: Oqus <x>
  cameras:
  qtm_version:
  calibration_residual_mm:
  frame_rate_hz:
  marker_exposure_us:
  timestamp_convention: <frame start|exposure centre|unknown>
  marker_size_mm:
delsys:
  system: <Trigno/Avanti/...>
  software: <EMGworks/Trigno Discover x.y>
  emg_rate_hz:
  imu_rate_hz:
  sync_sensor: {serial: , gyro: <yes|no>}
  per_sensor_delay_ms:
  delay_source: <vendor doc|measured|unknown>
  sites: {masseter_L: {sensor: , offset_mm: , direction: }}   # one entry per site
sync:
  case: <A_hardware_QD|B_offline_only>
  qd_link: <qtm_integration|trigger_module_start_stop|none>
  wand: {body: , tags: , spheres: , delsys_sync_sensor: }
  wall_clock: {pi_ntp: <yes|no>, qtm_pc_ntp: , delsys_pc_ntp: }
  s_brackets_per_take: 2
ladder:
  id:
  holes:
  dstar_csv: metrology/ladder_dstar.csv
  instrument:
  uncertainty_um:
  temperature_C:
  pin_axis_point_in_array_frame_mm: [x, y, z]
  placements: [x_axis, y_axis, z_axis, diagonal]
blocks:            # take name per instrument, so files can be joined without guessing
  - {block: B2, placement: x_axis, jtsmm: <dir>, qtm: <file>, delsys: <file>, note: }
deviations: []     # anything that differs from this protocol
```

## 11. Acceptance checklist (per session)

- [ ] Pilot done for this hardware (§9), manifest complete.
- [ ] B0: camera calibration passed its gates, QTM residual noted.
- [ ] Every take passes `jtsmm integrity check --strict`.
- [ ] QTM exports contain frame number, time and residuals. The raw `.qtm` is saved.
- [ ] Every take has a synchronization sequence at both ends, visible in all running instruments.
- [ ] Start and end lags are consistent. Closure residual (case B) at most 1 ms for motion and 2 ms for
      sEMG.
- [ ] Clenches of B4 and B6 are visible in both sEMG systems, head motion in both camera systems.
- [ ] Ladder: at least 3 placements × all holes × 3 insertions, each still for at least 3 s, tracked by
      both systems.
- [ ] Electrode offsets measured and photographed. MVC recorded on both systems before the movements.
- [ ] Session folder backed up with checksums.

## See also

- [`an14` system validation](../analysis/an14_system_validation.md), the results
- [Validation analysis plan](../../experiments/jtsmm_validation/analysis_plan.md)
- [`h06` synchronization](../hardware/h06_synchronization.md)

<!-- docs-reviewed: 2026-12-30 -->
