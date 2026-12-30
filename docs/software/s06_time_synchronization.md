<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-FileCopyrightText: 2026 David Stebich
SPDX-License-Identifier: CC-BY-4.0
-->

# s06 — Time synchronization (software)

All data of a recording share one clock, the microsecond counter of the HAT. This page explains how
the Pi puts camera frames and protocol events on this clock, and how to see whether that worked. The
clock itself, the trigger and the measured timing are in
[`h06`](../hardware/h06_synchronization.md).

## At a glance

| Data | Where the time comes from |
|---|---|
| sEMG, IMUs, trigger pulses | stamped on the HAT, stored as received |
| Camera frames | the trigger pulse that exposed the frame (§4.1) |
| Poses | the time of their camera frames |
| Protocol events and phases | the Pi clock, converted to the HAT clock (§4.3) |

## 1. Clock model

**Question.** The HAT, the Pi and the cameras each have their own clock. What did the HAT clock show
when the Pi or a camera noted a time?

**Idea.** Two quartz clocks differ in two ways. They started at different moments (offset), and one
runs slightly faster than the other (drift). Over a recording both are nearly constant, so a straight
line converts one clock into the other.

```math
t_\mathrm{master} = a \, t_\mathrm{local} + b
```

$t_\mathrm{master}$ is the HAT time, $t_\mathrm{local}$ the Pi clock or the time stamp of a camera,
$a$ the ratio of the rates (close to 1) and $b$ the offset.

**What it is used for.** The line converts the times of events and helps to pair frames with trigger
pulses. The stored time of a camera frame is always the time of its trigger, never a value of the line.

## 2. Order of a take

The trigger starts last, so its first pulse is one that the cameras can see.

1. sEMG and IMUs start and settle for `host.capture.settle_ms` (500 ms).
2. The Pi and the HAT compare clocks 8 times (`host.capture.pps_samples`).
3. The cameras start. Old trigger records are discarded.
4. The trigger starts, and frames are paired as they arrive.
5. After the last record the clocks are compared 8 times again.
6. Phase edges and notes get their final time from the fit over the whole recording.

Keep `host.capture.trigger_after_cameras: true`, which sets this order.

## 3. Where the results go

The sync report is the JSON text `report_json` in the group `/sync` of `session.h5`.
`jtsmm integrity check` evaluates it after a recording.

| Key | Content |
|---|---|
| `pi_to_master` | fit of the Pi clock (§4.3) |
| `cameras` | fit and pairing check of each camera (§4.1, §4.2) |
| `camera_anchor` | how the first frame was paired |
| `capture_order` | start order. Correct is `sensors,cameras,trigger` |
| counters | dropped and recovered frames (§5) |

## 4. Camera frames and the Pi clock

### 4.1 Camera-to-trigger association

**Question.** The camera reports when a frame started, but not which trigger pulse caused it. Which
pulse belongs to which frame?

**Idea.** The pulses come at a fixed period, 25 ms at 40 Hz. If the pulse of one frame is known, the
time to the next frame tells how many pulses have passed. Only the first frame needs a comparison of
clocks.

1. **First frame, by time.** The time stamp of the frame is converted to the HAT clock and the sensor
   delay (pulse width plus 0.5 ms) is subtracted. The nearest pulse within half a period is taken.
2. **All later frames, by counting.** The time since the last frame gives the number of periods. A
   camera that loses three frames therefore also skips three pulses.

Special cases are handled as follows.

| Case | What the Pi does |
|---|---|
| trigger record not arrived yet | the frame waits, up to 120 frames |
| trigger record lost on USB | the frame is dropped and does not take the time of a neighbour |
| no clock comparison available | the first frame takes the oldest trigger in the buffer |
| pairing disagrees with the camera fit | the frame is dropped. After 8 in a row the fit starts again |
| first pairing was wrong by 3 frames or more | corrected once, after 90 frames |

Frames written before such a correction keep their wrong time, and the integrity check reports them.

> [!WARNING]
> A wrong first pairing shifts all later frames and poses by whole trigger periods. The fit of the
> camera (§4.2) cannot show it, because it is learnt from the same pairs. Only the check below and the
> comparison with the IMU (§4.4) can.

**Check with the Pi clock.** For each camera the report compares the paired trigger time with the
converted time stamp of the frame (`assign_residual`). The offset must stay constant.

| Value | Good | Warning | Error |
|---|---|---|---|
| `median_frames`, offset in frames | below 1.5 | from 1.5 | from 3 |
| `drift_us_per_s`, change over time | near 0 | from 50 | from 500 |

The limits are `host.integrity.thresholds.assign_*`. Old firmware without the correction of the
trigger period drifts by about −240 µs/s at 60 Hz ([`h06`](../hardware/h06_synchronization.md) §3.1).

### 4.2 Camera affine fit (diagnostic)

For each camera the Pi also fits the line of §1 over the last 30 frames. A frame far from the line was
probably paired with the wrong pulse. The residual, the typical distance from the line, is stored as
`residual_rms_us`. The fit does not change any stored time.

The integrity check compares the steps of the stored times with the steps of the camera time stamps over
the whole recording. A step that differs by whole periods is a jump in the pairing. The residual gives a
warning from 1 ms and an error from 50 ms.

### 4.3 Pi clock handshake (`pps`)

**Question.** How can two devices compare clocks when a message between them takes an unknown time?

**Idea.** The Pi asks the HAT for its time and measures how long the answer takes. If both ways take
equally long, the HAT read its clock in the middle. The error is at most half of the round trip. The
name `pps` is historic and not related to GPS.

1. The Pi notes its time and sends `pps <id>`.
2. The HAT answers with its own time.
3. The Pi takes the midpoint between sending and receiving. Answers slower than 30 ms are rejected.

The samples of the start and the end give the line of §1. The rate can only be measured over a long
span, so short recordings use the offset alone.

| Time between first and last sample | Fit | `mode` |
|---|---|---|
| below 30 s | offset only, $a = 1$ | `offset_only` |
| 30 s or more | offset and rate | `free_slope` |

- During the recording, events use the offset of the start. At the end they are converted again with
  the final fit.
- Without an answer the Pi estimates the offset from the arrival of the HAT records. The report then
  shows the quality `mcu_arrival` and a warning.
- The Pi uses `CLOCK_MONOTONIC`, because it never jumps. The camera uses `CLOCK_BOOTTIME`, which is the
  same on a Pi that never sleeps. The report stores their difference.

### 4.4 Optical-IMU timing check

**Question.** If all frames are late by the same amount, every check within the camera data looks
perfect. How can the error be found?

**Idea.** The cameras and the IMU see the same motion of an array. Both give a curve of its turning
speed. If the clocks agree, the peaks of the two curves lie on top of each other. Otherwise one curve
has to be shifted, and this shift is the time error. The turning speed does not depend on how the IMU
is mounted, so no calibration is needed.

The check shifts one curve by up to ±1.5 s in steps of 2.5 ms and takes the shift with the highest
correlation, the lag.

| Lag | Result |
|---|---|
| 40 ms or less | pass. Delays inside the IMU and the exposure explain it |
| above 40 ms | warning |
| above 120 ms | error. The poses cannot be used for kinematics |

Without enough motion there are no peaks to compare, and the result is `inconclusive`. The check needs
at least 60 pairs, a median speed of 5 °/s and a correlation of 0.5. The lag measured in the dataset is
in [`an20`](../analysis/an20_acquisition_quality.md) §3.

## 5. Counters in the sync report

| Counter | Meaning |
|---|---|
| `drops` | frames without a usable trigger |
| `waiting_for_trigger` | frames that waited for their trigger record |
| `cam_hold_overflow`, `cam_hold_leftover` | waiting frames dropped by a full queue, or left at the end |
| `slip_count` | pulses skipped because their record was missing |
| `cadence_advance`, `camera_drop_recovered` | pulses skipped because the camera lost frames |
| `cadence_missing_trigger` | frames dropped because their trigger record was lost |
| `validation_fail_count`, `validation_relock_count` | frames rejected by the camera fit, restarts of the fit |
| `anomaly_count` | predictions with no elapsed trigger period |
| `discarded_trigger_backlog` | triggers skipped before the first frame |
| `trigger_stamp`, `trigger_lost_edges` | source of the trigger times, lost edges on the HAT |
| `optical` | counters of the tag tracking |

What to do when the check fails is in [`op03`](../operations/op03_troubleshooting.md).

## 6. Limits

- Automatic exposure works against the trigger. Keep `ae_enable: false` for all cameras.
- Webcams without a trigger input cannot be synchronized. The setting `track: A` for them was not
  built.
- Only the final fits are stored, not their history.

## Where it is in the code

| Step | File |
|---|---|
| pairing, fits, clock comparison | [`sync/clock_align.py`](../../software/jtsmm/jtsmm/sync/clock_align.py) |
| start order, waiting frames | [`capture/supervisor.py`](../../software/jtsmm/jtsmm/capture/supervisor.py) |
| check against the IMU | [`integrity/optical_imu_sync.py`](../../software/jtsmm/jtsmm/integrity/optical_imu_sync.py) |

## See also

[Theory](../05_theory.md),
[`h06` synchronization](../hardware/h06_synchronization.md),
[`s02` data pipeline](s02_data_pipeline.md),
[`op03` troubleshooting](../operations/op03_troubleshooting.md),
[`an20` acquisition quality](../analysis/an20_acquisition_quality.md).

<!-- docs-reviewed: 2026-12-30 -->
