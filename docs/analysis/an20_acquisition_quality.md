<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# an20 — Acquisition quality of the data set

This page shows how well the recorder worked during the dataset study (acquisition quality, X11).
It covers lost camera frames, the agreement of the clocks and the stereo calibration. It also shows
how much a calibration error would change the jaw trajectories.

## At a glance

| Question | Answer |
|---|---|
| How many camera frames were lost? | 3.0 %<!-- \numAcqDropRate -->, mostly single frames, and no trigger was mixed up |
| How exact is the camera clock? | 4.6 µs<!-- \numAcqResidRms --> RMS |
| How late are the IMUs? | 3.9 ms<!-- \numAcqImuLag --> (median), but 12.7<!-- \numAcqImuLagOutlierMin --> to 13.4 ms<!-- \numAcqImuLagOutlierMax --> in 3<!-- \numAcqImuLagOutliers --> takes |
| Did each take use its own calibration? | yes in the 5<!-- \numAcqCalStored --> takes that stored it, likely in the others |
| Does a calibration error matter? | the range of motion changes by at most 0.13 mm<!-- \numCalSensRom --> (P95) |

The 14 takes were recorded on 6<!-- \numAcqDays --> days within 13<!-- \numAcqSpanDays --> days, with
the same firmware (`1.0.0-prod`), configuration and protocol. The outputs name day 1 to 6 and
withhold the dates. The values for frame drops and the camera clock are those of the 13 adults in
the papers.

## 1. Frame drops and the frame-trigger association

**Question.** Did the cameras miss frames, and does every remaining frame carry the time of the
right trigger?

**Idea.** One trigger pulse starts one frame in both cameras. The pulse is time-stamped on the
master clock, so a frame gets its time from its trigger. If a frame is lost and nobody notices,
every later frame gets the time of the pulse before its own. The recorder therefore checks how far
the time stamp of the frames, set by the Pi, advanced between two frames. An advance of two periods
means that one frame is missing. This check is called the cadence step.

**Measure.** Each frame stores the number of its trigger. When this number rises by $k$ from one
frame to the next, $k-1$ frames were lost. The drop rate is

```math
\text{drop rate} = \frac{\text{lost frames}}{\text{triggers in regular operation}} .
```

Gaps that end within 1 s of the first trigger belong to the start-up of the cameras and are counted
separately.

| Result | Value |
|---|---|
| Drop rate, all cameras | 3.0 %<!-- \numAcqDropRate --> |
| Drop rate per camera stream | 1.7 %<!-- \numAcqDropRateMin --> to 5.5 %<!-- \numAcqDropRateMax --> |
| Losses of a single frame | 83 %<!-- \numAcqBurstSingle --> of the events |
| Longest run of lost frames | 4<!-- \numAcqBurstMax --> |

**What it means.** The cadence step resolved every loss in all 28 camera streams of the 14 takes.
The recorder never needed its other ways to assign a frame (slip, prediction, re-lock, lost
trigger). A lost frame leaves a gap in the data, but it does not shift the time of its neighbours.
[h06](../hardware/h06_synchronization.md) explains the synchronization itself.

## 2. Camera time base

**Question.** How exactly do the camera time stamps follow the master clock?

**Idea.** The camera and the microcontroller have separate clocks, which run at slightly different
speeds. Over a short time their relation is a straight line. The distance of a frame from this line
shows how precise its time stamp is.

**Formula.** The recorder fits the trigger time $t$ on the master clock to the camera time stamp
$s$ over the last 30 frames, including the current frame $i$. The residual of the frame is

```math
r_i = t_i - (a_i\, s_i + b_i),
```

with slope $a_i$ and offset $b_i$ from least squares. The analysis repeats this fit offline.

| Result | Value |
|---|---|
| Residual, all frames | 4.6 µs<!-- \numAcqResidRms --> RMS |
| Residual per camera stream | 2.4<!-- \numAcqResidRmsMin --> to 9.3 µs<!-- \numAcqResidRmsMax --> RMS |
| Frames above 50 µs | 0.03 %<!-- \numAcqResidSpikeShare --> |
| Largest residual within the tasks | 66 µs<!-- \numAcqResidTasksMax --> |
| Largest residual overall | 267 µs<!-- \numAcqResidMax -->, a step of the Pi clock rate outside the tasks |

**What it means.** A frame paired with the wrong trigger would be off by a whole period, which is
25 ms. The residuals are far below that. The fit cannot see a constant shift of a whole take by one
period, because the offset absorbs it. The IMU lag in §3 excludes such a shift.

## 3. IMU-to-camera lag (per take, feeds the latency chain of an05 §2)

**Question.** How much later than the cameras does the IMU show the same movement?

**Idea.** Both sensors sit on the jaw array and see the same rotation. Their rotation speeds are two
curves of the same shape, and one of them is shifted in time. The analysis slides one curve over the
other and takes the shift at which they match best. The rotation speed is the same in every
coordinate frame, so the mounting of the IMU does not matter.

**Formula.** With the rotation speeds $\omega_\text{cam}$ and $\omega_\text{imu}$ of the jaw array,
the lag is

```math
\hat\tau = \arg\max_{\lvert\tau\rvert\le 100\ \text{ms}}\ \mathrm{corr}\big(\omega_\text{cam}(t),\ \omega_\text{imu}(t+\tau)\big),
```

where corr is the Pearson correlation. A positive lag means that the IMU is later.

1. Compute the angular velocity from consecutive camera poses and from consecutive IMU
   orientations. A camera frame counts at the centre of its exposure, 6 ms after the trigger.
2. Mask rotations faster than 1000 °/s, because the IMU stream has isolated jumps.
3. Interpolate each component to 1 kHz and smooth it (Savitzky–Golay, 175 ms, order 2). Then take
   the magnitude. Smoothing the magnitude instead would keep the camera noise and weaken the match.
4. Correlate over the movement tasks and refine the peak with a parabola.

On synthetic rotations with a known delay of 7.3 ms the method is correct within 0.6 ms.

| Result (13 takes with jaw IMU) | Value |
|---|---|
| Median lag | 3.9 ms<!-- \numAcqImuLag --> |
| Quartiles | 3.5<!-- \numAcqImuLagQOne --> to 5.1 ms<!-- \numAcqImuLagQThree --> |
| Regular takes | 2.9<!-- \numAcqImuLagRegularMin --> to 5.1 ms<!-- \numAcqImuLagRegularMax --> |
| The 3<!-- \numAcqImuLagOutliers --> late takes | 12.7<!-- \numAcqImuLagOutlierMin --> to 13.4 ms<!-- \numAcqImuLagOutlierMax -->, 9.1 ms<!-- \numAcqImuLagExcess --> above the others |
| Largest spread over the tasks of a take | 6.6 ms<!-- \numAcqImuLagTaskRange --> |
| Lowest peak correlation | 0.86<!-- \numAcqImuLagRMin --> |

**What it means.** The IMU stamps are a few milliseconds late in most takes. The cause of the three
late takes is not known. They come from the same day, but a fourth take of that day is regular, and
firmware, IMU configuration and report rate are the same.

**Effect on the results.** The primary lead of muscle activity over motion (C2) does not correct
this lag (E34). The sensitivity run `imu_latency` moves the IMU stamps of each participant earlier
by the measured lag.

| Opening lead ([an05](an05_timing_and_onsets.md)) | Primary | Lag corrected |
|---|---|---|
| First-onset rule | 108 ms<!-- \numLeadOpenFirst --> | 134 ms<!-- \numLeadOpenFirstImuLat --> |
| Driving-burst rule | 49 ms<!-- \numLeadOpenDrive --> | 20 ms<!-- \numLeadOpenDriveImuLat --> |

> [!NOTE]
> Measured from the trigger edge instead of the exposure centre, every lag is 6 ms larger. The
> erratum on the IMU to optical lag (E23) uses that reference.

## 4. Stereo calibration in use (s10 on) and the cross test

**Question.** Was each take tracked with the calibration that fits the cameras of that moment? The
camera rig was recalibrated between sessions, so a mix-up would be possible.

**Idea.** A calibration states where the second camera is relative to the first. A tag corner seen
by the first camera must then lie on a certain line in the image of the second camera, the epipolar
line. If the calibration is wrong, the corners miss their lines by many pixels.

**Formula.** The test uses the symmetric epipolar distance in pixels,

```math
e = \tfrac12\,(d_0 + d_1),
```

where $d_0$ and $d_1$ are the distances of the corner from its epipolar line in the two images. The
cross test computes the median of $e$ for every stored take with every stored calibration.

From day 5 on (s10 to s14) the recorder stored the camera model and every detected tag corner.

| Result | Value |
|---|---|
| Takes with a stored calibration | 5<!-- \numAcqCalStored --> |
| Different calibrations | 4<!-- \numAcqCalDistinct --> (A to D), one shared by 2<!-- \numAcqCalSharedN --> takes (s11, s12) |
| Median error, own calibration | at most 0.56 px<!-- \numAcqEpiOwnMax --> |
| Median error, any other calibration | at least 6.5 px<!-- \numAcqEpiForeignMin --> |

**What it means.** Each stored take fits its own calibration and no other, and the recalibration was
necessary. The test needs no known object in the scene. It cannot see an error of scale, because
the epipolar line does not depend on the distance between the cameras.

**Takes without a stored calibration.** For days 1 to 4 (s01 to s09) only a coarse, indirect check is
possible (J21). It uses the residual of the rigid fit, which is how well the measured corners match
the known shape of the head array.

| Residual of the head array | Value |
|---|---|
| Stored takes, own calibration | at most 1.06 mm<!-- \numCalFitOwnMaxCra --> |
| Stored takes, another calibration | at least 1.53 mm<!-- \numCalFitForeignMinCra --> |
| Takes of days 1 to 4 | 0.37<!-- \numCalFitEarlyMinCra --> to 0.93 mm<!-- \numCalFitEarlyMaxCra --> |

In 8<!-- \numCalFitConsistentN --> of 8<!-- \numAcqCalEarlyN --> takes the residual lies in the range
of a matching calibration. The jaw array does not separate the two cases. The corners of these takes
cannot be triangulated again, which is a known limit of the data.

## 5. Sensitivity of the trajectories to the extrinsic calibration (side note)

**Question.** The calibration is never perfect. How much does its error change the jaw motion?

**Idea.** The analysis moves the second camera by a small random amount, as large as the expected
calibration error, and computes the jaw motion again. The change against the original motion shows
the sensitivity. This is repeated 50 times per take (Monte Carlo).

**Formula.** The final camera pose is the mean of $n = 41$ snapshots of the calibration board. The
error of a mean is the scatter of its parts divided by $\sqrt n$, so per axis

```math
\sigma = \frac{\text{RMS deviation of the snapshots}}{\sqrt3\,\sqrt n} .
```

The factor $\sqrt3$ spreads the total deviation over the three axes. The RMS deviation is 0.53° and
8.5 mm. The snapshots belong to one session and are not independent, so this $\sigma$ is optimistic.
Leaving out $\sqrt n$ gives the scatter of one snapshot, a cautious upper bound.

| Change (5<!-- \numCalSensN --> takes) | Expected error | Scatter of one snapshot |
|---|---|---|
| Jaw trajectory, median RMS | 0.33 mm<!-- \numCalSensTraj --> (P95 0.89 mm<!-- \numCalSensTrajPNinetyFive -->) | not shown |
| Jaw rotation | 0.04°<!-- \numCalSensRot --> | not shown |
| Range of motion, P95 | at most 0.13 mm<!-- \numCalSensRom --> | at most 0.9 mm<!-- \numCalSensSnapRom --> |
| Range of motion in open-close, P95 | 0.17 mm<!-- \numCalSensRomOpen --> | not shown |

**What it means.** Most of the trajectory change is a constant offset, which cancels in a range of
motion. The calibration is therefore not a relevant error source for the ranges of motion and the
requirements. The lens parameters stay fixed in this test.

## Where it is in the code

| Step | File in `software/biomech/biomech/` |
|---|---|
| Frame drops, camera clock, IMU lag | `qc/acquisition.py` |
| Epipolar error, cross test, sensitivity | `qc/stereo_cal.py` |
| Values over all participants | `qc/acquisition_cohort.py` |

The stages are `acquisition` and `acquisition_cohort`, and `biomech describe` explains their columns.
The values per take are in the
[supplementary results](../../experiments/dataset_study/supplementary_results/README.md) of the
dataset study (`suppTabAcquisition`).

## See also

- [h06](../hardware/h06_synchronization.md) synchronization of the recorder
- [an05](an05_timing_and_onsets.md) onsets and latency chain
- [an01](an01_cohort_and_quality.md) participants and data quality
- [an14](an14_system_validation.md) injected faults and repeated calibrations in the validation study

<!-- docs-reviewed: 2026-12-30 -->
