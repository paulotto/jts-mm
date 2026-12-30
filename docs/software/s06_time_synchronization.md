<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-FileCopyrightText: 2026 David Stebich
SPDX-License-Identifier: CC-BY-4.0
-->

# s06 — Time synchronization (software)

How the Pi puts camera frames, protocol events and phases on the master clock `t_master_us`
during `jtsmm record`, and how a recording shows whether that worked. Read it before you change
the camera pairing, the clock handshake or the sync checks. The time base itself, the trigger
and the measured timing are in [`h06` synchronization](../hardware/h06_synchronization.md). This
page covers the host side only.

## At a glance

| Stream | Time on the master clock comes from | Host work |
|--------|-------------------------------------|-----------|
| sEMG, both IMUs, `TRIGGER_EVENT` | firmware stamp at the sensor edge | none, stored as received |
| Camera frames (`/cameras/camN`) | the `TRIGGER_EVENT` the frame is paired with (§4.1) | pairing, checked against the Pi clock fit |
| Protocol events and phases (`/events`, `/phases`) | Pi `CLOCK_MONOTONIC`, mapped by the Pi clock fit (§4.3) | live map, re-mapped with the final fit at close |
| Optical poses (`/optical`) | the time of the camera pair they were computed from | none |

Code: [`sync/clock_align.py`](../../software/jtsmm/jtsmm/sync/clock_align.py) (class
`ClockAligner`), [`capture/supervisor.py`](../../software/jtsmm/jtsmm/capture/supervisor.py)
(start order, `pps` passes, hold queue) and
[`capture/capture_cam.py`](../../software/jtsmm/jtsmm/capture/capture_cam.py) (picamera2). The
aligner runs inside the recording process, not as a separate process.

## 1. Clock model

For a foreign clock `k` the Pi fits

```text
t_master_us = a_k · t_local + b_k
```

with `a_k` close to 1 (drift) and `b_k` the offset. `t_local` is the Pi `CLOCK_MONOTONIC` or the
camera `SensorTimestamp`, both in nanoseconds. sEMG and IMU records do not use this model,
because the firmware already stamped them. A camera row stores the time of its trigger, not a
fitted value.

## 2. Order of a take

1. sEMG and IMU streams start, and the USB link drains for `host.capture.settle_ms` (500 ms
   in the template).
2. Start pass of the clock handshake: `host.capture.pps_samples` `pps` round trips (8 in the
   template, 0 switches it off), §4.3.
3. The cameras start streaming. The aligner drops the trigger backlog
   (`reset_trigger_backlog()`).
4. `trig_start`, only now (`host.capture.trigger_after_cameras: true`). The first pulse is
   then the first one a camera can see.
5. Recording. Frames are paired as they arrive (§4.1).
6. End pass of the handshake after the last record is pumped.
7. At close, phase and event stamps are re-mapped with the final fit (`remap_phase_stamps`,
   summary in `phase_stamp_remap` of the sync report).

`report_json` records the order that ran as `capture_order` (`sensors,cameras,trigger` for the
order above, `sensors+trigger,cameras` for the old trigger-first order).

## 3. Where the results go

Every stream in `session.h5` is on `t_master_us`. The fit results and counters are stored in
`/sync`, attribute `report_json` ([`h06`](../hardware/h06_synchronization.md) §7 and
[`s02`](s02_data_pipeline.md) §8). Its main keys are `pi_to_master` (§4.3), `cameras` (§4.2),
`camera_anchor` (§4.1), `capture_order`, `pps`, `pi_clock` and the counters of §5.
`jtsmm integrity check` grades them after every take.

## 4. Camera frames and the Pi clock

### 4.1 Camera-to-trigger association

libcamera reports a `SensorTimestamp` for each frame (start of frame, `CLOCK_BOOTTIME`) but not
the trigger id of the HAT. The real picamera2 path therefore sets `trigger_id = None`. Only the
mock cameras set `trigger_id = frame_idx`, and the aligner then uses that exact id.

For `trigger_id = None`, `ClockAligner.ingest_cam` keeps a cursor per camera:

1. **First frame, by time.** With at least two `pps` samples the aligner maps the frame's
   `SensorTimestamp` onto the master clock, subtracts the expected sensor latency (pulse width
   plus 0.5 ms) and takes the buffered trigger nearest to it, within half a period
   (`host.capture.camera_pps_anchor`, default true). If that trigger has fired but its
   `TRIGGER_EVENT` has not arrived yet, the frame waits. `camera_anchor.<cam>.method` is
   `pps_time`.
2. **First frame, fallback.** Without a usable fit the first frame takes the oldest buffered
   trigger (`method: oldest_buffered`). A long buffer (6 or more events over more than 4
   periods) counts as pipeline fill. Then the frame takes the trigger nearest its arrival on the
   Pi. All cameras share this origin.
3. **Later frames, cadence tracking.** The cursor advances by the number of trigger periods
   between this frame's `SensorTimestamp` and that of the last paired frame
   (`host.capture.camera_delta_tracking`, default true). A camera that drops frames in a burst
   thus skips the same number of ids (`cadence_advance`, `camera_drop_recovered`). Steps above 30
   periods are not believed and fall through to step 5.
4. **Lost `TRIGGER_EVENT`.** If the id that cadence tracking predicts was lost on USB, the frame
   is dropped instead of taking a neighbour's time (`cadence_missing_trigger`). If the id has
   not arrived yet, the frame is held in a queue of up to 120 frames and retried
   (`waiting_for_trigger`, `cam_hold_overflow`, `cam_hold_leftover`).
5. **Fallbacks.** Without cadence the aligner predicts the id from the camera fit of §4.2 (jump
   at most 8, `predict_max_jump`). If the expected id is missing but a later one is buffered, the
   cursor slips forward (`slip_count`).
6. **Validation.** Each chosen trigger time is checked against the camera fit (tolerance 4 ms
   or 6 times the fit RMS). A mismatch drops the frame (`validation_fail_count`). Eight
   mismatches in a row mean the fit is stale, for example after a libcamera restart. The fit is
   then reset and the pairing kept (`validation_relock_count`).
7. **Anchor refinement.** After 90 paired frames the aligner checks once the median offset
   against the Pi clock (below). If it is 3 frames or more and the spread is at most 2 frames,
   it shifts the cursor once (`camera_anchor.<cam>.refined_by_frames`). Frames already written
   keep their labels, and the integrity check reports them.

The written row always carries a concrete `trigger_id`.

> **Warning.** A wrong first-frame anchor shifts every later camera row, and every pose, by a
> whole number of trigger periods. The per-camera fit of §4.2 is learnt from the same pairs, so
> its residual stays at a few µs. Only the Pi clock check below and the optical-IMU check
> (§4.4) can see the shift. The defences are the start order of §2, the backlog reset, the
> time-based first anchor and the refinement.

**Check with the Pi clock.** For each camera the aligner stores the assigned trigger time minus
the Pi-mapped `SensorTimestamp` in `cameras.<cam>.assign_residual`. `median_frames` is a small
constant (the sensor latency) when the pairing is right and moves by N when it is N pulses off.
`drift_us_per_s` is near 0 when the trigger stamps follow the pulses. A firmware without the
trigger period compensation of [`h06`](../hardware/h06_synchronization.md) §3.1 shows about
−240 µs/s at 60 Hz. `jtsmm integrity check` warns above 1.5 frames or 50 µs/s and fails at
3 frames or 500 µs/s (`host.integrity.thresholds.assign_*`, [`s08`](s08_runtime_configuration.md)).

### 4.2 Camera affine fit (diagnostic)

`ingest_cam` also fits `t_master ≈ a · SensorTimestamp + b` per camera over the last 30 paired
frames. It feeds the prediction and validation of §4.1, and its residual is stored as
`cameras.<cam>.residual_rms_us`. The stored camera time is always the trigger time, never the
fitted value.

The integrity check does its own test over the whole take. Between two frames the stored
`t_master_us` must advance as the `SensorTimestamp` does. A step that differs by whole periods
is reported as a label jump. The residual of this comparison warns from 1 ms and fails from
50 ms (`sync_residual_*_us`).

### 4.3 Pi clock handshake (`pps`)

`pps` here is a clock handshake over USB, not a GPS pulse per second.

1. The Pi reads `CLOCK_MONOTONIC`, sends `pps <id>` on the CDC port and waits for the reply.
2. The firmware answers with a `PPS_REPLY` record on the bulk endpoint, stamped with
   `t_master_us` when it parsed the command.
3. The Pi takes the midpoint of its send and receive times. Round trips above 30 ms are
   rejected.

`ClockAligner.ingest_pps` keeps every sample of the start and end pass and fits
`t_master ≈ a · t_pi + b`. Below 30 s of span it fits an offset only (`a = 1`,
`mode: offset_only`), because a slope over the 0.2 s of one pass is noise. Above 30 s the
slope is free (`mode: free_slope`). The result is `pi_to_master` in `report_json`, with `a`,
`b`, `residual_rms_us`, `n_samples`, `mode` and `span_s`.

- **Live stamps** during the take (SPACE presses, phase edges) use the start offset. At close
  they are re-mapped with the final fit, because every edge keeps its Pi time `t_host_ns`.
- **No reply.** `ClockAligner.map_pi_ns` then falls back to an offset from the arrival times of
  MCU records (quality `mcu_arrival`, never `pi_fit`), and the time-based camera anchor is not
  used. A firmware without `pps` gives `accepted = 0` and a warning, not a failed take.
- **Camera clock.** `SensorTimestamp` runs on `CLOCK_BOOTTIME`, which equals `CLOCK_MONOTONIC`
  on a Pi that does not suspend. The recorder stores
  `pi_clock.boottime_minus_monotonic_ns` so that this can be checked.
- **Why `CLOCK_MONOTONIC`.** It is never stepped, and it is the clock of `SensorTimestamp`, so
  the camera check of §4.1 maps through the same fit. A slew of the system clock by time
  synchronization during a take is absorbed by the free slope like crystal drift. It only shows
  in `residual_rms_us` if the slew rate changes during the take. `CLOCK_REALTIME` is not used
  in the data path.

### 4.4 Optical-IMU timing check

A constant pairing error is invisible to every single-stream metric, so
[`integrity/optical_imu_sync.py`](../../software/jtsmm/jtsmm/integrity/optical_imu_sync.py)
compares two modalities. It computes the angular speed |ω| from `/optical/pose_*` and from
`/imu_*/quat` of the same array and finds the lag that best aligns them (search ±1.5 s,
2.5 ms steps). Speed does not depend on the IMU mounting rotation or on the offset between the
camera frame and the IMU's reference frame, so the check needs no calibration. It needs enough
motion: at least 60 pairs, median optical speed of 5 °/s or more and a correlation of at least
0.5. Otherwise the result is `inconclusive`.

| Lag | Result |
|-----|--------|
| above 120 ms | error. Frames were paired with the wrong `TRIGGER_EVENT`, the poses are unusable for kinematics |
| above 40 ms | warning |
| 40 ms or less | pass. IMU fusion latency and the exposure midpoint fall in this range |

The result is stored per array in the integrity summary under `optical_imu_sync` as
`{lag_ms, correlation, n}`. The measured lag between IMU and camera in the dataset is in
[`an20`](../analysis/an20_acquisition_quality.md) §3.

## 5. Counters in the sync report

| Key in `report_json` | Meaning |
|----------------------|---------|
| `drops` | frames without a usable trigger (not counting held frames) |
| `waiting_for_trigger` | frames held because their `TRIGGER_EVENT` had not arrived yet |
| `cam_hold_overflow`, `cam_hold_leftover` | held frames dropped when the queue was full, and frames still held at the end |
| `slip_count` | ids skipped because the expected one was missing |
| `cadence_advance`, `camera_drop_recovered` | ids skipped because the camera dropped frames |
| `cadence_missing_trigger` | frames dropped because their `TRIGGER_EVENT` was lost |
| `validation_fail_count`, `validation_relock_count` | frames rejected by the camera fit, and fit resets |
| `anomaly_count` | predictions with no elapsed trigger period |
| `discarded_trigger_backlog` | triggers skipped as pipeline fill at the first frame |
| `trigger_stamp`, `trigger_lost_edges` | firmware stamp source per trigger and lost edges ([`h06`](../hardware/h06_synchronization.md) §3.1) |
| `optical` | counters of the tag tracking (`paired`, `enqueued`, `queue_dropped`, …) |

## 6. Other cases

| Case | Handling |
|------|----------|
| Auto exposure on | fights the trigger exposure. Keep `host.cameras.list[].ae_enable: false` ([`s08`](s08_runtime_configuration.md)), `validate.py` warns |
| MCU disconnect | streams stop. No stamps are invented |
| Master clock wrap | 64-bit microseconds, no wrap in practice |

Dropped frames, late or lost `TRIGGER_EVENT`s and libcamera restarts are handled as in §4.1.

## 7. Not implemented

- Sync LED for webcams. Webcams timed by flashes of the sync LED instead of the HAT trigger
  (Track A, `host.cameras.track: A` in [`s08`](s08_runtime_configuration.md#hostcameras)) were
  not built. There is no LED detection on the Pi and no fit of webcam clocks to LED flashes
  ([`h06`](../hardware/h06_synchronization.md) §4).
- A robust online estimator (windowed weighted least squares with a Huber loss). The camera fit
  is a plain sliding least squares, which is enough for its diagnostic use.
- Fit history under `/sync` and an offline re-stamp of a whole session. Only the final
  `report_json` is stored.

## See also

[`h06` synchronization](../hardware/h06_synchronization.md),
[`s02` data pipeline](s02_data_pipeline.md),
[`s08` runtime configuration](s08_runtime_configuration.md),
[`op03` troubleshooting](../operations/op03_troubleshooting.md),
[`an20` acquisition quality](../analysis/an20_acquisition_quality.md).

<!-- docs-reviewed: 2026-12-17 -->
