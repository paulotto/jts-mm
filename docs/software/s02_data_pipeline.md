<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-FileCopyrightText: 2026 David Stebich
SPDX-License-Identifier: CC-BY-4.0
-->

# s02 — Data pipeline and session file

How the data of a take travel from the HAT and the cameras into `session.h5`, and what that file
contains. Read it before you change the capture code or the writers, and when you write code that
reads a session. §8 is the one description of `session.h5`. The time base is explained in
[`h06` synchronization](../hardware/h06_synchronization.md), the configuration keys in
[`s08`](s08_runtime_configuration.md).

## At a glance

| Step | As built |
|------|----------|
| Process | one `jtsmm record` process ([`capture/session.py`](../../software/jtsmm/jtsmm/capture/session.py), [`SessionSupervisor`](../../software/jtsmm/jtsmm/capture/supervisor.py)) |
| HAT link | binary records on the USB vendor bulk endpoint, read by the native reader `NativeCapture` (C++, libusb). Text commands go over the CDC serial port |
| Cameras | `CameraCapture` with picamera2, metadata of every frame, half-resolution `lores` image for tag tracking and previews |
| Time base | every record carries `t_master_us` of the HAT. Camera frames get the time of their trigger pulse ([`h06`](../hardware/h06_synchronization.md)) |
| Writer | Python `Hdf5Writer` for takes with tag tracking, protocol steps, pointer calibration or the MVC take (all study takes). Native `NativeWriter` (libhdf5) for plain timed takes |
| Output | one session folder per take ([`01_architecture.md` §5.2](../01_architecture.md#52-the-session-folder)). No video is stored |
| Size | a motion take of about 5 min is about 130 MB (a 5.5 min take of the dataset: 123 MB) |

## Implementation status

A real recording needs the native extension (`software/jtsmm/native/build.sh`). There is no
pure-Python reader for hardware. The former Python reader added jitter when it drained the USB
transfers at 2 kHz and was removed. `jtsmm record --mock` and `run_session(mock_only=True)` skip
the HAT and always use the Python writer. They serve tests and camera-only smoke runs.

## 1. Process layout

### 1.1 Threads of `jtsmm record`

```mermaid
flowchart LR
  MCU([RP2350A<br/>USB bulk + CDC]) --> cap[NativeCapture<br/>read + parse threads]
  cams([cam0, cam1<br/>picamera2]) --> cc[CameraCapture]
  cap --> align[ClockAligner]
  cc --> align
  cc --> opt[OpticalTrackBridge<br/>worker thread]
  opt --> writer[Hdf5Writer or NativeWriter]
  align --> writer
  align --> hub[viewer hub]
  cc --> prev[preview JPEG thread]
```

All parts run in one process. The native reader keeps its USB reads and its parser in C++ threads
outside Python's global interpreter lock. The tag tracker, the preview JPEG writer and the
viewer server run in Python threads. The main loop pumps the records, pairs the camera frames
and calls the writer. A separate process per stage was designed but not built (§10).

### 1.2 Components

| Component | Module | Notes |
|-----------|--------|-------|
| Orchestrator | `capture/session.py` | `run_session()` loads the configuration, runs the preflight and `config apply`, then the take |
| HAT reader | `capture/native_backend.py` | `NativeCapture`, §3. `McuCapture` in `capture_mcu.py` is used only by tests |
| Cameras | `capture/capture_cam.py` | `CameraCapture`, §4. A camera without a picamera2 device is skipped and listed in `/meta/skipped_cameras` |
| Tag tracking | `capture/optical_bridge.py` | `OpticalTrackBridge`, ArUco on a worker thread into `/optical` |
| Alignment | `sync/clock_align.py` | `ClockAligner`, in the main loop, §5 |
| Writer | `io/hdf5_writer.py`, `native/src/hdf5_session.cpp` | §6 and §8 |

The entry point is `jtsmm record` ([`cli/record.py`](../../software/jtsmm/jtsmm/cli/record.py)).

## 2. Queues and drops

Every queue between the capture and a slower consumer is bounded. A full queue drops its oldest
entry and counts the drop, so capture never waits for a consumer.

| Queue | Depth | When full | Counted in |
|-------|-------|-----------|------------|
| raw USB chunks, native reader | 65536 chunks | drop oldest | `/sync` `report_json` → `host_capture.queue_drops.raw_chunks` |
| decoded records, native reader | 65536 records | drop oldest | `host_capture.queue_drops.records` |
| camera frames waiting for their trigger | 120 frames | drop oldest | `cam_hold_overflow` |
| tag tracking jobs | 8 frame pairs | drop | `optical.queue_dropped` |
| preview JPEGs to disk | 32 images | drop | `preview_jpeg` |
| viewer snapshots | bounded pending rows | drop oldest | not stored. The viewer never blocks the take |

Camera frames that cannot be paired with a trigger are counted per camera in `/sync/drops/<cam>`
(§8.1). A record lost on the HAT shows up in the firmware counters (`mcu_stats_end`) and, for
sEMG, as a gap in `/emg/seq`.

## 3. HAT reader

The HAT reader is `NativeCapture`
([`native_backend.py`](../../software/jtsmm/jtsmm/capture/native_backend.py), C++ in
[`native/src/`](../../software/jtsmm/native/src/)).

1. It opens the USB vendor bulk IN endpoint with libusb and drains stale records, so the take
   starts at "now". Text commands stay on the CDC serial port.
2. It keeps 48 transfers of 16 KiB in flight. A read thread queues the raw chunks, a parse thread
   decodes them.
3. The parser resynchronizes on `55 AA` and reads `TYPE`, `LEN`, the 8-byte `t_master_us`, up to
   240 bytes of payload and the CRC16-CCITT (polynomial 0x1021, start 0xFFFF). A frame with a
   bad CRC is dropped and counted. The record types are in
   [`h05` §3](../hardware/h05_microcontroller_firmware.md#3-usb-protocol) and
   [`protocol/types.py`](../../software/jtsmm/jtsmm/protocol/types.py).
4. The decoded records go to `ClockAligner` and then to the writer as NumPy rows (§8.1).

Throughput is about 220 kB/s. sEMG alone is about 180 kB/s (45-byte frames at 4000 SPS), the two
IMUs add the rest. The full-speed USB link of the RP2350A has about 1 MB/s.

A dead-link watchdog ends the take when no sEMG record (or, without sEMG, no record at all)
arrives for more than 1 s, or when the device is lost (`end_reason` `watchdog`). The data up to
then are kept.

`McuCapture` in [`capture_mcu.py`](../../software/jtsmm/jtsmm/capture/capture_mcu.py) is a pure
Python reader with the same steps. Only tests use it
([`test_bulk_transport.py`](../../software/jtsmm/tests/test_bulk_transport.py)).

## 4. Cameras

[`capture/capture_cam.py`](../../software/jtsmm/jtsmm/capture/capture_cam.py) opens each camera of
`host.cameras.list` (`cam0`, `cam1`) with picamera2 and applies its controls (fixed exposure and
gain, `ae_enable` and `awb_enable` off).

- For every frame it reads the metadata of the full-resolution `main` stream (1456 × 1088),
  `SensorTimestamp`, exposure and gain. It numbers the frames it receives (`frame_idx`, from 1).
- With tag tracking or the viewer it also opens the `lores` stream (728 × 544, YUV420) and passes
  on its Y plane. Tag tracking and the previews use only `lores`.
- A frame without `SensorTimestamp` is dropped and counted (`camera_missing_sensor_ts`). Its
  `frame_idx` is skipped, so the gap shows where.
- libcamera does not report the trigger id. The pairing with the trigger is done in §5.

`/cameras` and `/optical` are separate groups. `/cameras` has one row per paired frame. `/optical`
has one row per tracked frame pair, with the same `t_master_us` as the frames it came from.

### 4.1 Tag tracking and protocol steps

With tag tracking on (`session.optical_track`, default `true`, or `--optical-track`),
[`OpticalTrackBridge`](../../software/jtsmm/jtsmm/capture/optical_bridge.py) pairs the frames of
both cameras by `SensorTimestamp` and runs `ArucoJawTracker` on a worker thread. The intrinsics
of the calibration bundle are scaled to the `lores` size. The study takes used the
triangulation of both cameras (`/meta/optical_pose_method` `triangulation`). Detection and pose
fit are in [`s03`](s03_camera_pipeline.md) and
[`opt03`](../optical/03_pose_estimation_and_output.md).

- **Protocol steps.** With `session.use_experiment_plan` (default `true`) `jtsmm record` walks the
  phases of `session.experiment` with SPACE. The landmark calibration comes before the first
  motion. Capture runs on between the presses. The edges go to `/events` and `/phases`, and a
  JTS configuration with the phase intervals is written into the session folder
  ([`s07`](s07_visualization_storage.md) §2).
- **MVC take.** `jtsmm record --mvc` is a separate sEMG take (`mvc_opening`, `mvc_closing`) with
  cameras and tag tracking off. The IMU records still arrive.
- **Timed take.** Without a plan the take runs for `duration_s`.
- **Pointer tip.** `session.ct_calibration: true` (or `jtsmm ct-calibrate`) solves the tip of the
  pointer from a pivot before the take. The tip offset is applied to `/optical/pose_ct` and stored
  in `/meta/ct_tip_*`.

## 5. Clock alignment

[`sync/clock_align.py`](../../software/jtsmm/jtsmm/sync/clock_align.py) runs in the main loop.

- sEMG, IMU and trigger records pass through with the `t_master_us` of the HAT. There is no fit.
- The first frame of each camera is anchored on the trigger nearest its `SensorTimestamp`, mapped
  with the Pi clock fit. After that each frame follows the cadence of its own `SensorTimestamp`.
  A paired frame stores the time and `trigger_id` of its trigger.
- Frames whose trigger has not arrived yet wait in the hold queue (§2). They are not drops.
- 8 `pps` handshakes at take start and 8 at take end (`host.capture.pps_samples`) give the Pi
  clock fit. At close the final fit re-maps the phase edges and the notes in `/events` and
  `/phases`.

Details and the checks are in [`s06`](s06_time_synchronization.md) §4.1 and in
[`h06`](../hardware/h06_synchronization.md) §5.

## 6. Writers

Both writers run inside the `jtsmm record` process and write the same layout (§8). The Python
[`Hdf5Writer`](../../software/jtsmm/jtsmm/io/hdf5_writer.py) is used whenever the take has tag
tracking, protocol steps, a pointer calibration or `host.capture.native_prefer: false`. All
study takes therefore used it. The native writer (`hdf5_session.cpp`) is used for plain timed
takes.

1. The file is opened with `libver="latest"` at the start of the take. `/meta` and the empty
   groups are written first.
2. The rows are buffered and appended to chunked, resizable datasets. The main loop calls the
   writer's flush every 0.25 s.
3. The file itself is flushed to disk (`H5Fflush`) at most once per second and at close, so a
   recorder that is killed loses at most about the last second.
4. At close the writer adds `session_duration_s`, the file hashes, the sync report and the drop
   counts.
5. After close the stable IMU mounting is copied into `/calibration` (§8.1).

The native writer writes no `/optical`, `/phases` and `/sync/drops`, and not the late `/meta`
attributes `capture_duration_s` and `session_duration_kind`. Its drop counts are only in
`report_json`.

## 7. Video (not used)

Not used. No video is stored. [`capture/video_encoder.py`](../../software/jtsmm/jtsmm/capture/video_encoder.py)
holds an ffmpeg helper that `jtsmm record` does not call. Camera images are kept only as preview
JPEGs (§8.1) or when a tool is asked for them, for example `optical track --persist-frames`
([`s07`](s07_visualization_storage.md)).

## 8. HDF5 schema

`session.h5` is one HDF5 file per take. Every dataset of a stream is a row per sample with its
own `t_master_us` (uint64, µs of the HAT clock). The file is not changed after the take, except
for the IMU mounting in `/calibration`. The analysis writes its results to its own files.

Two version attributes are in `/meta`. `schema_version` is the integer version of the
configuration schema (1). `jts_schema_version` is `"1.1"` for JTS-MM files, `"1.0"` meant the
first JTS system. New fields are added under new names only, so a reader of an older file keeps
working. The [JTS](https://github.com/paulotto/jaw_tracking_system) package (1.2.0 or newer)
reads the tag poses from `/optical` through its ArUco data source and accepts schema major
version 1. `Session.open` does not check the version.

### 8.1 Top-level layout

Datasets marked † are written only by the Python writer (§6). Optional parts are named in
parentheses.

```
session.h5
├── meta/                     attributes only, see the table below
├── emg/
│   ├── samples               (N, 8) int32     24-bit counts, sign-extended
│   ├── samples_uv            (N, 8) float32   samples × lsb_uv_per_channel
│   ├── t_master_us           (N,)   uint64
│   ├── seq                   (N,)   uint32    acquisition counter of the ADS1299 frames
│   │                                          (firmware that sends it). A gap = lost frames
│   ├── leadoff_status        (N, 2) uint8     [statp_mask, statn_mask], bit i = CH(i+1),
│   │                                          CH1-6 only, bits 6-7 always 0
│   └── attrs: sample_rate_sps (4000), gain (6), lsb_uv (muscle channels, 4.5 V reference),
│              lsb_uv_per_channel (8,) (CH7 and CH8 at a fixed gain of 24), channel_names,
│              leadoff_status_note
├── imu_mta/                  IMU on the jaw array. One set per enabled report
│   ├── quat                  (M, 4) float32   game rotation vector (w, x, y, z), chip frame
│   ├── t_master_us_quat      (M,)   uint64
│   ├── quat_report_id        (M,)   uint8     SH-2 report id (0x08 = game rotation vector)
│   ├── quat_accuracy         (M,)   uint8     BNO085 status 0-3, 255 = not sent
│   ├── accel                 (Ma, 3) float32  m/s², with gravity (int16 Q8 on the wire)
│   ├── t_master_us_accel     (Ma,)  uint64
│   ├── accel_accuracy        (Ma,)  uint8
│   ├── (gyro, mag, linear_accel with their t_master_us_* and *_accuracy, when enabled)
│   └── attrs: fusion_mode, quat_fusion. Each vector dataset: units, device "BNO085", rate_hz
├── imu_cra/                  IMU on the head array, same layout
├── triggers/
│   ├── trigger_id            (P,) uint64
│   ├── t_master_us           (P,) uint64      exposure-start edge of each pulse
│   └── attrs: rate_hz, source "mcu_pio"
├── cameras/
│   └── cam0/, cam1/
│       ├── frame_idx         (K,) uint64      running number of the frames the Pi received
│       ├── sensor_timestamp_ns (K,) uint64    libcamera SensorTimestamp
│       ├── trigger_id        (K,) uint64      paired trigger
│       └── t_master_us       (K,) uint64      time of that trigger
├── optical/ †                (with tag tracking)
│   ├── t_master_us           (T,) uint64      same time as the frames of the pair
│   ├── pose_mta              (T, 4, 4) float32  jaw array in the world frame (cam0), mm
│   ├── pose_cra              (T, 4, 4) float32  head array
│   ├── pose_ct               (T, 4, 4) float32  pointer, at the tip when calibrated
│   ├── quality/              attrs rms_kind ("kabsch_mm" or "reprojection_px"), note
│   │   └── mta/, cra/, ct/   n_tags (T,) uint8, n_cameras (T,) uint8, reprojection_rms (T,) float32
│   └── corners/              one row per (pair, camera, tag), all detected tags
│       ├── optical_row       (C,) uint32      row in /optical
│       ├── t_master_us       (C,) uint64
│       ├── cam               (C,) uint8       index into attr cam_ids
│       ├── tag_id            (C,) uint16
│       ├── corners_px        (C, 4, 2) float32  TL, TR, BR, BL in the lores image
│       └── calibration/<cam>/  K, dist, T_world_cam as used live. attrs image_size, rms_px
├── phases/ †                 (with protocol steps)
│   ├── name, kind            (F,) str
│   ├── t_start_us, t_end_us  (F,) uint64
│   └── attrs: n_phases, phases_json
├── events/                   phase edges, viewer notes, firmware log lines, in write order
│   ├── t_master_us           (E,) uint64
│   ├── kind                  (E,) str         phase_start, phase_end, note, mcu_log
│   ├── text                  (E,) str         phase name, note text or firmware line
│   ├── phase_kind            (E,) str         empty for notes
│   ├── t_host_ns             (E,) uint64      Pi CLOCK_MONOTONIC at arrival (0 for mcu_log)
│   ├── map_quality           (E,) str         pi_fit, mcu_arrival, mcu_clock, ...
│   └── viewer_t_s            (E,) float64     display time of a note in the browser, else NaN
├── sync/
│   ├── attrs: report_json    the sync report as JSON
│   └── drops/<cam> †         (1, 2) uint64 [0, count], only for cameras that lost frames
└── calibration/              (IMU mounting, added after close)
    └── imu_mta/, imu_cra/
        └── mounting_transform (4, 4) float64  rotation body ← chip, zero translation.
                                               Group attrs: accepted, embedded, source, date, ...
```

Notes on the groups.

- **`/emg`.** `leadoff_status` is all zero unless `mcu.emg.leadoff.during_recording` was `true`.
  The DRL electrode (CH8) is left out on purpose because its comparator only means something with
  CH1-6 muted. Use `jtsmm emg check` for the DRL contact ([`h03`](../hardware/h03_emg_frontend.md)
  §6). `channel_names` is `masseter_r`, `temporalis_r`, `digastric_r`, `digastric_l`,
  `masseter_l`, `temporalis_l`, `bias_debug`, `drl`. Files written before 2026-11-03 name CH3 and
  CH4 the other way round. The session reader corrects them. CH2, CH4 and CH6 are stored with
  inverted sign, and no reader flips them ([`an03`](../analysis/an03_emg_processing.md#1-montage)).
- **IMUs.** The recordings requested the game rotation vector at 390 Hz and the accelerometer at
  250 Hz (the delivered rates are in [`an04`](../analysis/an04_imu_processing.md) §1).
  Gyroscope, magnetometer and linear acceleration were off. The quaternion is the orientation
  of the chip. The mounting rotation in `/calibration` turns it
  into the array frame ([`s05`](s05_imu_processing.md)).
- **`/cameras`.** A gap in `frame_idx` marks a frame that was dropped on the Pi.
- **`/optical`.** One row per processed frame pair. A body without a valid pose has a NaN pose in
  that row. A pair dropped before tracking has no row, and with `session.optical_track_hz` set
  only every n-th pair is tracked. Match rows by `t_master_us`, not by index
  ([`opt03`](../optical/03_pose_estimation_and_output.md) §3.2).
  The array names map to the tag groups of `optical.yaml` as jaw array = `MP` = `mta`, head array
  = `HP` = `cra`, pointer = `CT` = `ct`. `jtsmm.io.optical_corners.read_optical_corners` reads
  `corners/` for an offline re-triangulation.
- **`/events`.** Phase edges and notes are stamped on the Pi clock and mapped with the final clock
  fit at close. Firmware log lines carry the HAT time (`map_quality` `mcu_clock`). Sort by
  `t_master_us` when you need time order.
- **`/sync`.** `report_json` holds the Pi clock fit (`pi_to_master`), the camera pairing, the
  drop counters, the tag tracking counters (`optical`), the firmware counters at start and end,
  `end_reason`, the phases and the note and log counts. There is no time series of fits.
- **`/calibration`.** `jtsmm record` copies the accepted mounting of
  `session.imu_mounting_calibration` into the closed file. In an IMU mounting take,
  `jtsmm imu calibrate` writes its own fit there instead. Older files have no `/calibration`.

The attributes of `/meta`.

| Attribute | Written | Content |
|-----------|---------|---------|
| `software_version`, `firmware_version` | always (firmware when it answers) | versions of the recorder and the HAT firmware |
| `schema_version`, `jts_schema_version` | always | see §8 |
| `created_unix_utc`, `recording_date` | always | file open time, seconds and ISO 8601 UTC |
| `config_hash`, `mcu_config_json`, `host_config_json` | always | the configuration of the take |
| `mode`, `emg_enabled` | always | `session.mode` (`acquisition`, `bench`, `calibration`), sEMG on or off |
| `session_duration_s`, `file_hashes_json` | at close | wall time from open to close, SHA-256 of the sidecar files |
| `capture_duration_s`, `session_duration_kind` | at close † | time from the first to the last data |
| `subject_id`, `protocol`, `recording_mode` | when given | `--subject`, `--protocol`, MVC or pointer calibration take |
| `mcu_apply_*`, `mcu_config_dump_json`, `emg_check_json`, `emg_comparators_enabled` | when run | result of `config apply` and of the contact check |
| `experiment_name`, `experiment_plan_json` | with a plan | the protocol steps |
| `optical_*` | with tag tracking | `optical_tracking`, `optical_config`, `optical_pose_method`, `optical_cam_ids`, `optical_rgb_size`, the pairing and the stride |
| `ct_tip_*` | with a pointer tip | tip offset, RMS, source |
| `skipped_cameras` | when a camera failed | cameras without a picamera2 device |
| any key of `--meta KEY=VALUE` | when given | stored as text. The fixed keys above are reserved ([`cli/record.py`](../../software/jtsmm/jtsmm/cli/record.py)) |

### 8.2 Why some redundancy

- sEMG `samples` (raw counts) and `samples_uv` (float32). The counts are the source, the µV
  values save every reader the conversion. Both writers compute `samples_uv` the same way, in
  float32.
- IMU `quat` (fused on the chip) and `accel` (raw). A reader can use the orientation as it is or
  redo the fusion from the raw streams.

### 8.3 Cross-modality time alignment in analysis code

All streams share `t_master_us`, so `numpy.searchsorted` aligns them:

```python
import h5py, numpy as np

with h5py.File("session.h5", "r") as f:
    t_emg = f["/emg/t_master_us"][:]
    t_quat = f["/imu_mta/t_master_us_quat"][:]
    quat = f["/imu_mta/quat"][:]

# For each sEMG sample, the most recent IMU quaternion:
idx = np.clip(np.searchsorted(t_quat, t_emg, side="right") - 1, 0, None)
quat_at_emg = quat[idx]
```

For windowed reads use the session reader `jtsmm.io.Session`
([`s07`](s07_visualization_storage.md) §3.2).

### 8.4 `frame_idx` encoding

`frame_idx` is a plain running number per camera, starting at 1 with the first frame the Pi
received in the take. It is not an index into a video file, because no video is stored.

### 8.5 Optical validity (live + `jtsmm integrity`)

With tag tracking `/meta/optical_tracking` is `"true"`. The rows of `/optical` and the live
gates of the tracker (per tag, per corner view, per body, rigid SE(3), tracker exception) are
described in [`opt03`](../optical/03_pose_estimation_and_output.md) §3.2 and §3.3. Standalone
`optical track` writes a different layout (`bodies/HP|MP|CT` and `quality/HP|MP|CT`,
[`opt03`](../optical/03_pose_estimation_and_output.md) §3.1).

After the take, `jtsmm integrity check` runs the checks of
[`integrity/optical.py`](../../software/jtsmm/jtsmm/integrity/optical.py) when `/optical` has rows
or `optical_tracking` is set (an empty `/optical` is then an error).
`python -m jtsmm.tools.eval_optical_session --strict` uses the same limits. With `--strict` both
treat warnings as failures (`eval_optical_session` exits with 2).

| Check | Error | Warning |
|-------|-------|---------|
| `optical_tracking` set but `/optical/t_master_us` missing or empty | yes | |
| pose shape not `(T, 4, 4)`, `t_master_us` decreasing | yes | duplicate time stamps |
| finite pose not a rigid SE(3) (`atol` 1e-2) | yes | |
| stereo lock of HP and MP at the stereo frame times (at least 20) | both below 5 % | either below 30 % |
| optical rows per stereo frame time | below 20 % | below 50 % |
| lock per phase (at least 10 rows) | `mand_*`: MP or CT below 50 %. `max_*`: HP or CT below 50 %. Motions (`open_close`, `left_right`, `protrusion_retrusion`, `chewing`): HP or MP below 40 % | |
| origin jump between rows | at least 250 mm | at least 100 mm |
| HP to MP distance (both finite) | above 800 mm | outside 20 to 500 mm |
| origin to world origin | | above 2000 mm |
| `/optical/quality` | length not `T` | group or slot missing (old sessions) |
| `report_json` → `optical` | `pair_dropped` at least 50 %, `queue_dropped` at least 25 %, `failed` at least 10 | `pair_dropped` at least 25 %, `queue_dropped` at least 10 %, any `failed` |

The integrity table prints the lock fractions as `opt.HP`, `opt.MP` and `opt.CT`. Symptoms and
fixes are in [`op03`](../operations/op03_troubleshooting.md) §5b.

The timing between `/optical` and the IMUs is checked by
[`integrity/optical_imu_sync.py`](../../software/jtsmm/jtsmm/integrity/optical_imu_sync.py). It
correlates the angular speed of both and warns above 40 ms and fails above 120 ms of lag. None of
the checks above can see a constant offset of the camera pairing, because the camera residual is
computed against a fit seeded from that same pairing ([`s06`](s06_time_synchronization.md) §4.1
and §4.3).

### 8.6 Derived groups

None. The recorder writes no analysis results into `session.h5`. The analysis package
(`software/biomech`) keeps its results in its own files.

## 9. Backwards-compatibility test

The JTS-facing output of the recorder is covered by the tests in `software/jtsmm/tests`. JTS
itself is tested in its own repository (`jaw-tracking-system` 1.2.0 or newer on PyPI).

- `test_fix_I_timegrid.py`: the recorder and the JTS export use the same time grid, and the
  export carries the master time.
- `test_fix_I_mock_session.py`: the JTS sidecar of a mocked session uses the trigger grid.
- `test_fix_F_jts_period.py`, `test_run_jts_analysis.py`, `test_jts_path.py`: the trigger period
  in the export, the JTS configuration lookup and the JTS import (a vendored copy if the checkout
  has one, else the installed package).

## 10. Not implemented

- **One process per stage.** Separate processes for the HAT reader, each camera, the alignment,
  the writer and video encoders, connected by bounded queues. One process with threads (§1)
  proved fast enough.
- **Video.** Lossless FFV1 files per camera with per-frame times in a sidecar, and their rotation
  by size. No video is stored (§7).
- **Clock fit history.** Time series of the fits (`/sync/*_to_master`). Only the final report is
  stored.
- **`/calibration` for cameras and sEMG.** The camera model is stored only in
  `/optical/corners/calibration`.
- **ROS 2 bridge.** No ROS 2 node publishes the streams.
- **Byte-for-byte JTS test.** Running JTS on a mocked JTS-MM session and comparing with a
  reference file of the old system.

## 11. Failure modes

| Symptom | Likely cause | Effect on the take | Recovery |
|---------|--------------|--------------------|----------|
| USB unplugged, HAT lost | cable, power | the watchdog ends the take after 1 s without records (`end_reason` `watchdog`). Data up to then are kept | reconnect, restart `jtsmm record` |
| a camera does not open | libcamera, cable | the take runs without it, `/meta/skipped_cameras`. With tag tracking and no camera the take does not start | check the camera ([`op03`](../operations/op03_troubleshooting.md) §4) |
| frames lost in bursts | camera pipeline | paired again by the cadence tracking. Counts in `report_json` | see [`s06`](s06_time_synchronization.md) §4.1 |
| disk too full | storage | the preflight refuses the take when the free space is below 1.5 times the estimated size (at least 0.5 GB) and warns below 3 times (at least 2 GB) | free space or shorten `--duration` ([`op03`](../operations/op03_troubleshooting.md) §6) |
| Pi power loss | supply | the data since the last disk flush (at most about 1 s) are lost, and the file may be damaged | check with `jtsmm integrity check` |

The writer uses `libver="latest"` without SWMR (single-writer multiple-reader). The live viewer
gets its data inside the process and does not read the file.

## See also

[`01_architecture.md`](../01_architecture.md),
[`h06` synchronization](../hardware/h06_synchronization.md),
[`s03` camera pipeline](s03_camera_pipeline.md),
[`s06` time synchronization](s06_time_synchronization.md),
[`s07` live view and storage](s07_visualization_storage.md),
[`s08` runtime configuration](s08_runtime_configuration.md),
[`opt03` pose output](../optical/03_pose_estimation_and_output.md).

<!-- docs-reviewed: 2026-12-17 -->
