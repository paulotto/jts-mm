<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-FileCopyrightText: 2026 David Stebich
SPDX-License-Identifier: CC-BY-4.0
-->

# s02 — Data pipeline and session file

This page follows the data of a recording from the HAT and the cameras into the file `session.h5`.
It is also the reference for the content of that file. To read recordings, go to
[§8](#8-hdf5-schema). To change the recorder, start with §1.

## At a glance

| Step | What happens |
|---|---|
| HAT to Pi | sEMG, IMU and trigger records arrive over USB, each with a HAT time stamp |
| Cameras | each frame gets the time of the trigger pulse that exposed it |
| Tag tracking | a separate thread turns frame pairs into poses |
| Writing | all streams go into one `session.h5`. No video is stored |
| Time base | `t_master_us`, microseconds of the HAT clock, in every stream |
| Size | about 130 MB for a motion recording of 5 min |

## 1. Process layout

All parts run as threads of one `jtsmm record` process.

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

The USB reader is compiled C++ code, so Python does not slow it down. A real recording needs it
([build](../../software/jtsmm/README.md#native-capture-backend)). `jtsmm record --mock` runs
without the HAT for tests and camera checks.

## 2. Queues and drops

Capture never waits for a slower part. Each queue has a fixed length, drops data when it is full
and counts the drops.

| Queue | Length | Counter in the sync report |
|---|---|---|
| raw USB chunks | 65536 chunks | `host_capture.queue_drops.raw_chunks` |
| decoded records | 65536 records | `host_capture.queue_drops.records` |
| camera frames that wait for their trigger | 120 frames | `cam_hold_overflow` |
| tag tracking | 8 frame pairs | `optical.queue_dropped` |
| preview images | 32 images | `preview_jpeg` |

The sync report is the JSON text `report_json` in `/sync`. Records lost on the HAT appear in its
firmware counters (`mcu_stats_end`). Lost sEMG frames also leave a gap in `/emg/seq`.

## 3. HAT reader

The reader takes a binary record stream from the USB bulk endpoint. Text commands use the separate
serial port.

1. It discards old records, so the recording starts at "now".
2. It keeps 48 transfers of 16 KiB open, and a second thread decodes the records.
3. It finds the start bytes `55 AA`, checks the CRC16 of each record and drops and counts bad ones.
   The record format is in [`h05` §3](../hardware/h05_microcontroller_firmware.md#3-usb-protocol).

The stream needs about 220 kB/s, of which sEMG takes about 180 kB/s. The link carries about 1 MB/s.

If no sEMG record arrives for more than 1 s, a watchdog ends the recording and keeps the data up to
then. Without sEMG it watches all records.

## 4. Cameras

Each camera delivers two images per frame. The full image (1456 × 1088) is used only for its time
stamp, exposure and gain. A half-size image (728 × 544) goes to tag tracking and the previews.

- A frame without a time stamp is dropped and counted (`camera_missing_sensor_ts`).
- A camera that does not open is skipped and listed in `/meta/skipped_cameras`.
- Tag tracking is on by default and is explained in [`s03`](s03_camera_pipeline.md).

### 4.1 Kinds of recordings

| Kind | How to start it | What it does |
|---|---|---|
| Protocol | default | SPACE steps through the phases, capture runs on in between |
| Maximum contraction | `--mvc` | sEMG and IMU only, no cameras |
| Timed | `--no-use-experiment-plan` | runs for `duration_s` |
| Pointer tip | `jtsmm ct-calibrate` | solves the tip offset of the pointer |

## 5. Clock alignment

Signals can only be compared when they share one clock. sEMG, IMU and trigger records already carry
the HAT time. Camera frames are paired with their trigger and take over its time and `trigger_id`.
Phase edges and notes are noted on the Pi clock, so the Pi compares both clocks eight times at the
start and at the end. The theory is in [`s06`](s06_time_synchronization.md).

## 6. Writers

Two writers produce the same layout. All study recordings used the Python writer.

| Writer | Used for | Does not write |
|---|---|---|
| Python | tag tracking, protocol, pointer calibration, `--mvc`, or `native_prefer: false` | – |
| C++ | plain timed recordings | the parts marked † in §8.1 |

Data are flushed to the disk at most once per second. A recorder that is killed therefore loses
about the last second.

## 7. Video (not used)

No video is stored. The recorder keeps only small preview JPEGs in the session folder. `optical
track --persist-frames` saves full frames when a test needs them.

## 8. HDF5 schema

`session.h5` holds one recording. Each stream has one row per sample and its own `t_master_us`
(uint64, µs of the HAT clock). Only the IMU mounting in `/calibration` is added after the
recording. The analysis writes its results to its own files.

### 8.1 Top-level layout

Parts marked † are written only by the Python writer. Parts in parentheses are optional.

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

What a reader has to know about each group:

| Group | Notes |
|---|---|
| `/emg` | names of the channels are `masseter_r`, `temporalis_r`, `digastric_r`, `digastric_l`, `masseter_l`, `temporalis_l`, `bias_debug`, `drl` |
| `/emg/samples` | CH2, CH4 and CH6 are stored with inverted sign, and no reader flips them ([`an03`](../analysis/an03_emg_processing.md#1-montage)) |
| `/emg/leadoff_status` | all zero unless `mcu.emg.leadoff.during_recording` is `true` |
| `/imu_*` | the quaternion is the orientation of the chip. `/calibration` turns it into the array frame ([`s05`](s05_imu_processing.md)) |
| `/cameras` | a gap in `frame_idx` marks a frame dropped on the Pi |
| `/optical` | one row per tracked frame pair. A body without a valid pose has a NaN pose |
| `/events` | sorted by writing, not by time. Sort by `t_master_us` |
| `/sync` | the sync report holds the clock relation, the camera pairing, all drop counters and `end_reason` |

> [!NOTE]
> Files from before 2026-11-03 name CH3 and CH4 the other way round. The session reader
> `jtsmm.io.Session` corrects this. A direct HDF5 read does not.

Match `/optical` with other streams by `t_master_us`, never by row number. The lead-off bits
leave out the DRL electrode. Check it with `jtsmm emg check` ([`h03`](../hardware/h03_emg_frontend.md) §6).

The recordings requested the game rotation vector at 390 Hz and the accelerometer at 250 Hz. The
delivered rates are in [`an04`](../analysis/an04_imu_processing.md) §1.

Attributes of `/meta`:

| Attribute | Written | Content |
|---|---|---|
| `software_version`, `firmware_version` | always, firmware when it answers | versions |
| `schema_version` | always | version of the configuration schema, 1 |
| `jts_schema_version` | always | `"1.1"`, or `"1.0"` for the first JTS system |
| `created_unix_utc`, `recording_date` | always | start time, seconds and ISO 8601 UTC |
| `config_hash`, `mcu_config_json`, `host_config_json` | always | configuration of the recording |
| `mode`, `emg_enabled` | always | `acquisition`, `bench` or `calibration`, sEMG on or off |
| `session_duration_s`, `file_hashes_json` | at close | wall time, SHA-256 of the files next to it |
| `capture_duration_s`, `session_duration_kind` | at close † | time from the first to the last data |
| `subject_id`, `protocol`, `recording_mode` | when given | id, protocol name, special recordings |
| `mcu_apply_*`, `mcu_config_dump_json` | when run | answer of the HAT to its configuration |
| `emg_check_json`, `emg_comparators_enabled` | when run | electrode contact check |
| `experiment_name`, `experiment_plan_json` | with a protocol | the protocol steps |
| `optical_*` | with tag tracking | configuration, method, cameras, image size, pairing |
| `ct_tip_*` | with a pointer tip | tip offset, RMS, source |
| `skipped_cameras` | when a camera fails | cameras that did not open |
| any key of `--meta KEY=VALUE` | when given | text. The keys above are reserved |

New content gets new names, so old readers keep working.

### 8.2 Why some redundancy

Raw and derived values are stored side by side, so a reader can start with either.

- **sEMG.** `samples` holds the raw counts, `samples_uv` the same data in microvolts.
- **IMU.** `quat` is the orientation computed on the chip, `accel` is the raw acceleration.

### 8.3 Cross-modality time alignment in analysis code

All streams share one clock, so `numpy.searchsorted` aligns them.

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

For reads of a time window use `jtsmm.io.Session` ([`s07`](s07_visualization_storage.md) §3.2).

### 8.4 `frame_idx` encoding

`frame_idx` counts the frames of one camera that the Pi received, starting at 1. It is not an index
into a video.

### 8.5 Optical validity (live + `jtsmm integrity`)

`jtsmm integrity check` tests the poses after a recording. With `--strict` a warning also counts as
a failure. The live checks of the tracker are in
[`opt03`](../optical/03_pose_estimation_and_output.md) §3.3, fixes in
[`op03`](../operations/op03_troubleshooting.md) §5b. The head array is `HP`, the jaw array `MP` and
the pointer `CT`.

| Check | Error | Warning |
|---|---|---|
| tracking on, but no poses | yes | |
| pose shape wrong, or time runs backwards | yes | duplicate time stamps |
| finite pose is not a rigid transform (tolerance 1e-2) | yes | |
| share of stereo frames with a pose, HP and MP | both below 5 % | either below 30 % |
| optical rows per stereo frame | below 20 % | below 50 % |
| jump of a body between rows | at least 250 mm | at least 100 mm |
| distance between HP and MP | above 800 mm | outside 20 to 500 mm |
| distance to the world origin | | above 2000 mm |
| `/optical/quality` | wrong length | missing (old files) |
| frame pairs dropped | at least 50 % | at least 25 % |
| pairs dropped by a full queue | at least 25 % | at least 10 % |
| failed trackings | at least 10 | any |

Each protocol phase with at least 10 rows also needs enough poses, otherwise it is an error.

| Phase | Bodies | Minimum |
|---|---|---|
| landmarks of the jaw (`mand_*`) | MP and CT | 50 % each |
| landmarks of the head (`max_*`) | HP and CT | 50 % each |
| motions | HP and MP | 40 % each |

The same command correlates the angular speed of the poses and the IMUs. A lag above 40 ms gives a
warning, above 120 ms an error. The checks above cannot see camera frames with a constant
time offset, this one can ([`s06`](s06_time_synchronization.md) §4.4).

## 9. Failure modes

| Symptom | Effect on the recording | What to do |
|---|---|---|
| HAT unplugged or without power | ends after 1 s, data are kept | reconnect, start again |
| a camera does not open | runs without it. Tag tracking needs at least one camera | [`op03`](../operations/op03_troubleshooting.md) §4 |
| frames lost in bursts | paired again automatically, counted | [`s06`](s06_time_synchronization.md) §4.1 |
| disk too full | does not start | free space or shorten `--duration` |
| Pi loses power | about 1 s is lost, the file may be damaged | `jtsmm integrity check` |

The disk needs free space of 1.5 times the expected size and at least 0.5 GB. Below 3 times the
expected size or 2 GB the recorder warns.

## Where it is in the code

| Step | File in `software/jtsmm/` |
|---|---|
| course of a recording | [`capture/session.py`](../../software/jtsmm/jtsmm/capture/session.py) |
| HAT reader | [`capture/native_backend.py`](../../software/jtsmm/jtsmm/capture/native_backend.py), [`native/src/`](../../software/jtsmm/native/src/) |
| cameras | [`capture/capture_cam.py`](../../software/jtsmm/jtsmm/capture/capture_cam.py) |
| tag tracking | [`capture/optical_bridge.py`](../../software/jtsmm/jtsmm/capture/optical_bridge.py) |
| clock alignment | [`sync/clock_align.py`](../../software/jtsmm/jtsmm/sync/clock_align.py) |
| Python writer | [`io/hdf5_writer.py`](../../software/jtsmm/jtsmm/io/hdf5_writer.py) |
| checks | [`integrity/`](../../software/jtsmm/jtsmm/integrity/) |

## See also

[`01` architecture](../01_architecture.md),
[`h06` synchronization](../hardware/h06_synchronization.md),
[`s03` camera pipeline](s03_camera_pipeline.md),
[`s07` live view and storage](s07_visualization_storage.md),
[`s08` runtime configuration](s08_runtime_configuration.md).

<!-- docs-reviewed: 2026-12-30 -->
