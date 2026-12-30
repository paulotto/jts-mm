<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-FileCopyrightText: 2026 David Stebich
SPDX-License-Identifier: CC-BY-4.0
-->
<!-- docs-reviewed: 2026-12-30 -->

# 05 — The theory in plain words

This page explains the ideas behind JTS-MM, from the camera image to the finished result. You need
school mathematics and some interest in measurement. Each section ends with a link to the page
with the full method.

## At a glance

| Question | Idea | Section |
|---|---|---|
| When did it happen? | one clock stamps every signal | [1](#1-one-clock-for-everything) |
| Where are the jaw and the head? | two cameras see tags of known size | [2](#2-from-camera-images-to-a-pose) |
| How does the jaw move in the skull? | subtract the head motion, use axes from the teeth | [3](#3-from-poses-to-jaw-motion) |
| Is the jaw a hinge? | fit the best hinge and look at what is left | [4](#4-is-the-jaw-a-hinge) |
| What do the motion sensors add? | fast rotation, without a camera | [5](#5-motion-sensors) |
| What do the muscles do? | tiny voltages on the skin | [6](#6-muscle-signals) |
| Does the muscle act before the jaw moves? | compare two onsets, and test the method itself | [7](#7-which-comes-first-muscle-or-motion) |
| Can we trust the result? | compare with a reference and with chance | [8](#8-how-far-a-result-can-be-trusted) |
| Can a computer read the intent? | learn from some people, test on others | [9](#9-reading-the-intended-movement) |

## 1. One clock for everything

The electrical signal of a muscle and the movement it causes are only some tens of milliseconds
apart. To study their order, the time stamps of the muscle signal and of the cameras must agree
much better than that. Two devices with their own
clocks do not agree. Their clocks start at different times and run at slightly different speeds.

JTS-MM therefore has one master clock, in the microcontroller on the board. The microcontroller tells
both cameras when to expose, and it writes down the time of every muscle sample and every motion
sensor report. All these times are called `t_master_us`.

The Raspberry Pi has a clock of its own, which stamps events such as the start of a task. The two
clocks exchange short messages at the start and the end of a recording. From them follows a straight
line that converts one time into the other,

```math
t_\text{master} = a\,t_\text{Pi} + b .
```

Here $b$ is the difference between the two starting points and $a$ is the ratio of the two speeds,
which is very close to 1.

Read more in [synchronization](hardware/h06_synchronization.md) and
[matching the clocks](software/s06_time_synchronization.md).

![Time base of a recording: the camera trigger, the muscle samples and the motion sensor reports on one time axis](media/timebase.webp)

*Every trigger, muscle sample and sensor report gets its time when it happens (schematic).*

## 2. From camera images to a pose

A **pose** says where a rigid body is and how it is turned. It has six numbers, three for the position
and three for the rotation. We write it as ${}^{A}T_{B}$, the pose of body $B$ seen from $A$.
Poses can be chained, so ${}^{A}T_{C} = {}^{A}T_{B}\thinspace {}^{B}T_{C}$.

The jaw and the head each carry a small plate with printed square tags. The tracker finds the pose
of a plate in three steps.

1. **Find the corners.** The software finds the four corners of each tag in both images. The pattern
   inside the tag tells which tag it is.
2. **Triangulate.** A corner in one image only gives a direction. The point lies somewhere on a line
   that starts at the camera. The second camera gives a second line, and the point is where the two
   lines meet.
3. **Fit the plate.** We know where the corners sit on the plate. The tracker looks for the rotation
   $R$ and the shift $t$ that bring the known corners $\mathbf X_j$ closest to the measured ones
   $\mathbf x_j$,

```math
\min_{R,\,t}\ \sum_j \lVert R\,\mathbf X_j + t - \mathbf x_j \rVert^2 .
```

Using many corners at once averages out part of the error of each one. The distance from the cameras
is always the least certain direction, because the two lines cross at a small angle. A small error in
the image then moves the crossing point a long way along the lines.

The cameras must be calibrated first. Calibration finds how each lens bends the light and where the
second camera stands relative to the first. An error in it affects every pose.

Read more in [tags to poses](optical/03_pose_estimation_and_output.md) and
[calibrating the cameras](calibration_validation/cv01_camera_calibration.md).

## 3. From poses to jaw motion

The cameras see the jaw move when it opens, but also when the person nods. Only the motion of
the lower jaw relative to the skull is of interest. The plate on the forehead moves with the skull,
so its motion can be taken out,

```math
{}^{\text{head}}T_{\text{jaw}} = \left({}^{\text{camera}}T_{\text{head}}\right)^{-1}\ {}^{\text{camera}}T_{\text{jaw}} .
```

A plate can sit at any angle on a face, so its own axes mean nothing to a clinician. For this
reason the examiner touches three upper teeth with a pointer, the front incisor and one molar on each
side. They define axes that are the same for everyone.

| Axis | Direction |
|---|---|
| $x$ | forward |
| $y$ | to the left |
| $z$ | up |

Further landmarks are touched on the lower teeth and over both jaw joints. Because the lower jaw is
rigid, the path of each of these points follows from the pose of the jaw plate.

The **opening angle** is the part of the rotation about the $y$ axis since the closed position. The
**incisal opening** in millimetres is how far the lower front teeth have moved down since the closed
position. Clinicians measure a similar value, the gap between the front teeth.

In the comparison with a reference system, much of the difference came from marking the landmarks and
not from the cameras. A landmark that is marked a few
millimetres off tilts the axes in every recording of that session. The plate on the forehead can also
move a little with the skin.

Read more in [frames and jaw kinematics](analysis/an02_frames_and_kinematics.md).

## 4. Is the jaw a hinge?

A door turns about one fixed line. A jaw exoskeleton with a simple hinge assumes that the jaw does the
same. In reality the joint heads of the jaw also slide forward while the mouth opens. A fixed hinge
then pushes or pulls on the teeth and the joints.

To measure this, the analysis looks for the one fixed axis that explains all openings of a person
best. The distance between the true path and the path of this best hinge is the **hinge residual**.
It is the misalignment that even a perfectly placed hinge would cause.

A residual above zero proves nothing yet, because measurement noise also leaves one. The analysis
therefore simulates a perfect hinge, adds the measured noise of the system and fits it again, many times.
Only a residual larger than almost all of the simulated ones counts as real motion of the joint.

Read more in [hinge models](analysis/an02_frames_and_kinematics.md) and
[noise and uncertainty](analysis/an06_uncertainty_and_validation.md).

## 5. Motion sensors

Each plate also carries an inertial measurement unit (IMU). It contains two sensors that
complement each other.

| Sensor | Measures | Strength | Weakness |
|---|---|---|---|
| gyroscope | how fast it turns | smooth and fast | small errors add up, so the angle drifts |
| accelerometer | acceleration and gravity | knows where down is at rest | disturbed by every movement |

The chip combines both. Gravity corrects the tilt, but nothing corrects the direction in the horizontal
plane, the **heading**. A compass could, but magnetic fields indoors are unreliable, so it is not
used. The IMU on the jaw and the IMU on the head therefore each have their own unknown heading, and the
analysis has to find the difference between them.

As with the cameras, the head motion is taken out by comparing the jaw sensor with the head sensor. The
sensors also sit at an unknown angle on their plates. A short part of the recording in which cameras
and sensors see the same movement is enough to find this angle.

An IMU measures rotation well, but not position. To get a position from acceleration, one has to add it
up twice, and even a tiny error grows quickly. This is why the opening angle can be tracked without
cameras far better than the position of the teeth.

The two methods can also be combined. A **Kalman filter** predicts the next pose from the motion
sensors and corrects it with the cameras. It trusts each source according to its noise.

Read more in [IMU processing](analysis/an04_imu_processing.md) and
[calibrating the IMUs](calibration_validation/cv02_imu_calibration.md).

## 6. Muscle signals

An active muscle produces small voltages. Electrodes on the skin above it pick them up, which is called
surface electromyography (sEMG). The signal lies between about 10 µV and 1.5 mV, and most of its energy
lies between 20 and 450 Hz.

**The problem of the mains.** The wiring of a building couples a 50 Hz voltage into the body that can be
far larger than the muscle signal. Three measures help.

- Each muscle has two electrodes, and the amplifier only takes their difference. What is equal at both
  electrodes cancels.
- A further electrode on the forehead feeds the disturbance back with the opposite sign. It is called
  the bias or "driven right leg" electrode.
- What remains is removed in software. The analysis fits a sine wave at the mains frequency and its
  multiples and subtracts it.

**From signal to activity.** The cleaned signal swings around zero. Its strength over time is the
**envelope**, the root mean square in a short moving window,

```math
E(t) = \sqrt{\text{mean of } x^2 \text{ in the window around } t}\,.
```

A longer window gives a smoother curve but blurs the moment at which the muscle starts.

**Comparing people.** The voltage depends on the skin, the fat below it and the exact place of the
electrodes. Raw values of two people cannot be compared. Each person therefore does
a reference contraction first, clenching as hard as possible for the closing muscles and opening
as hard as possible for the opening muscles. The envelope is given as a percentage of the
largest activity recorded for that muscle, in this contraction or in any task.

Neighbouring muscles also reach the electrodes. This is called crosstalk, and no filter can fully
remove it.

Read more in [the sEMG front end](hardware/h03_emg_frontend.md),
[removing mains interference](software/s09_mains_removal.md) and
[sEMG processing](analysis/an03_emg_processing.md).

## 7. Which comes first, muscle or motion?

The electrical signal of a muscle comes before its force. If it also came reliably before the
movement, an exoskeleton could use this head start. To measure it, the analysis determines two moments, the start of
the muscle activity and the start of the movement. The difference is the **lead**.

The start of activity is the moment at which the signal rises clearly above its level at rest. The
usual limit is the mean at rest plus three standard deviations.

This has a trap. The search runs in a window that lies mostly before the movement. If the muscle is active now and then
for any reason, the search finds something in this window by chance, and the result looks like a lead.

The analysis checks this by shifting the muscle signal in time, so that it no longer belongs to the movement,
and repeating the search. In the dataset study the shifted signal gave leads that were even larger than
the real ones, so the search window alone can produce such values. The result also depended on the rule
that picks the start of the activity. The plan contained the first rule. The second was added after
the first results had been seen, and only one of the two gave a clear lead. The study therefore reports both
and counts the lead as not confirmed.

Read more in [timing and onsets](analysis/an05_timing_and_onsets.md).

## 8. How far a result can be trusted

**Against a reference.** JTS-MM was compared with an established motion capture system. The mean
difference is the **bias**. The **limits of agreement** say how far single measurements differ,

```math
\text{bias} \pm 1.96 \times \text{standard deviation of the differences}.
```

About 95 % of the differences lie between them if the differences are normally distributed. A high
correlation alone does not show agreement, because a system that always reads twice the true value also
correlates perfectly.

**With few participants.** A result from 13 people would come out a little different with 13 others. The
**confidence interval** shows by how much. It is found by drawing participants again and again from the
sample and repeating the calculation, which is called the bootstrap.

**Against chance.** A p-value says how often a result at least this large would appear if there were no
effect. It does not say how large or how important the effect is. Testing many questions makes a false
alarm more likely, so the limit gets stricter with their number.

**Against wishful thinking.** The main questions and rules were written down before the results were
known. Analyses that were added later are marked as such.

Read more in [statistics](analysis/an07_statistics.md) and
[validation of the system](analysis/an14_system_validation.md).

## 9. Reading the intended movement

Decoding means that a program names the movement, for example opening or closing, from the signals
alone. The recording is cut into short overlapping windows. Each window is described by a few numbers, such as
the strength of each muscle, and a classifier learns which numbers belong to which movement.

A program that has already seen a person does better on that person. To know how it would work on somebody
new, it learns from all participants but one and is tested on the one left out. This is repeated for
everybody.

Rest is the most frequent class. A program that always says "rest" would often be right and still be
useless. The results are therefore given as **balanced accuracy**, the mean of the hit rates of all
classes.

Read more in [machine learning](ml/README.md).

## See also

- [Overview](00_overview.md) of the system and [architecture](01_architecture.md) of the hardware and
  software
- [Analysis guide](analysis/README.md) with the results and the glossary
- [Build guide](hardware/h00_build_guide.md) to build the device
