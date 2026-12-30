<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-FileCopyrightText: 2026 David Stebich
SPDX-License-Identifier: CC-BY-4.0
-->

# s03 — Camera pipeline

How `jtsmm record` turns the frames of the two triggered cameras into the head, jaw and pointer
poses in `/optical` of `session.h5`. Read it before you change the camera settings, the tag
tracking during a recording or the `/optical` output. Tags, calibration and the pose solvers are
explained in the optical pages [`opt01`](../optical/01_marker_setup.md) to
[`opt03`](../optical/03_pose_estimation_and_output.md). The camera hardware is in
[`h01`](../hardware/h01_camera_subsystem.md).

## At a glance

| Item | As recorded |
|------|-------------|
| Cameras | two InnoMaker IMX296 global-shutter modules, `cam0` and `cam1`, 1456 × 1088, YUV420 |
| Trigger | 40 Hz from the HAT, exposure = trigger low time of 12 ms, auto exposure and white balance off ([`h06`](../hardware/h06_synchronization.md)) |
| Pixels for tracking | `lores` stream, 728 × 544, luminance plane only, turned 180° in software |
| Tags | ArUco `DICT_4X4_50`, 30 mm, two per body: head array `HP` (IDs 1, 8), jaw array `MP` (13, 17), pointer `CT` (20, 22) |
| Pose | two-camera profile: tag corners triangulated from both cameras and a trimmed Kabsch fit per body |
| Calibration | ChArUco board of 7 × 5 squares of 37.51 mm, bundle `data/optical/calibrations/rig_pi5_lab_v1/calibration_bundle_2cams.h5`, world frame = `cam0`, expected baseline 450 mm |
| Time | each pose carries the trigger time of its frame pair ([`s06`](s06_time_synchronization.md) §4.1) |
| Output | `/optical` (poses, quality, corners) and `/cameras/camN` (frame timing) in `session.h5` |
| Images | no video is stored. Only small preview JPEGs (`preview/`, `preview_index.jsonl`) |

The tag settings and the two pose profiles are in
[`software/optical/etc/optical.yaml`](../../software/optical/etc/optical.yaml), loaded from
`session.optical_config`. The optical package names the bodies `HP`, `MP` and `CT` as the
first-generation JTS did. `session.h5` stores them as `pose_cra` (head array, CRA),
`pose_mta` (jaw array, MTA) and `pose_ct`.

## 1. Stage overview

```mermaid
flowchart LR
  cam[picamera2<br/>cam0, cam1]
  meta[frame metadata<br/>SensorTimestamp]
  align[ClockAligner<br/>frame to trigger]
  lores[lores luminance<br/>728 x 544]
  pair[stereo pairing<br/>by SensorTimestamp]
  worker[worker thread<br/>ArUco, triangulation, Kabsch]
  h5[session.h5<br/>/cameras, /optical]

  cam --> meta --> align --> h5
  cam --> lores --> pair --> worker --> h5
  align -. t_master_us .-> pair
```

1. **Capture.** [`capture_cam.py`](../../software/jtsmm/jtsmm/capture/capture_cam.py) runs
   picamera2 with a full-resolution `main` stream for metadata only and a half-resolution
   `lores` stream for the pixels. Six buffers per camera keep the image processor from running
   dry when the loop stalls for a few frames.
2. **Timing.** Each frame's `SensorTimestamp` is paired with a `TRIGGER_EVENT` of the HAT
   ([`s06`](s06_time_synchronization.md) §4.1). `/cameras/camN` stores `frame_idx`,
   `sensor_timestamp_ns`, `t_master_us` and `trigger_id` for every frame.
3. **Stereo pairing.** [`OpticalTrackBridge`](../../software/jtsmm/jtsmm/capture/optical_bridge.py)
   pairs the `lores` images of the two cameras whose `SensorTimestamp` values lie within half a
   frame period. A pair gets the `t_master_us` of the reference camera. Single-camera frames are
   never triangulated.
4. **Tracking.** A worker thread runs `ArucoJawTracker` from the optical package on each pair,
   with the intrinsics scaled to the `lores` size. `session.optical_track_hz` can thin the pairs
   (`null` = every pair at 40 Hz, as recorded). If the worker falls behind, pairs are dropped
   and counted (`queue_dropped` in the sync report).
5. **Writing.** One `/optical` row per tracked pair.

Copying the full-resolution `main` buffer and running ArUco on the capture thread starved the
small picamera2 request queue and lowered the camera and optical rates. That is why metadata
stays on `main`, the pixels come from `lores` and detection runs off the capture thread. Before
you change the `lores` size, check the effect of tag size and resolution with
`optical eval-quality`.

## 2. Marker detection

[`opt01`](../optical/01_marker_setup.md) describes tag choice, IDs, body frames and mounting. In
short:

- `markers.detector` in `optical.yaml` sets ArUco `DICT_4X4_50`, 30 mm tags and sub-pixel
  corner refinement. `markers.id_ranges` assigns IDs to bodies, `markers.mounts_T_body_tag` gives
  each tag's pose on its body.
- `host.cameras.marker_detector` in `jtsmm.yaml` is a leftover key without effect. No code reads
  it. `validate.py` accepts only its old value `apriltag` and points to `optical.yaml`. The tags
  are ArUco, whatever the key says.
- Lighting is diffuse visible light with the exposure fixed by the trigger. No infrared ring
  and no retroreflective markers are used.

## 3. Pose estimation

The tracker resolves a profile from `optical.yaml` by the number of active cameras
([`opt03`](../optical/03_pose_estimation_and_output.md)):

| Profile | Used when | Method |
|---------|-----------|--------|
| `"2"` (recordings) | both cameras active | each tag corner seen by both cameras is triangulated by linear least squares (DLT). A view whose reprojection error exceeds 2 px is dropped. A trimmed Kabsch fit of the known corner geometry gives the body pose. A fit residual above 5 mm rejects the pose |
| `"1"` | one camera | PnP per body and camera with flip resolution, then fusion of the cameras. The worst tag above 8 px reprojection RMS is dropped |

A pose that is not a valid rigid transform is stored as NaN, so `/optical` has a row for every
tracked pair. `/optical/quality/<body>` stores `n_tags`, `n_cameras` and `reprojection_rms`.
For the two-camera profile the latter is the Kabsch residual in mm (attribute `rms_kind`).
`/optical/corners` keeps the detected tag corners in pixels, together with the camera model the
tracker used. The CT pose is reported at the pointer tip when a tip calibration is loaded
(`session.ct_tip_calibration`).

Code: [`software/optical/optical/tracking/`](../../software/optical/optical/tracking/)
(`triangulation.py`, `pose_estimation.py`, `tracker.py`).

## 4. Calibration files

The calibration bundle is one HDF5 file per rig, written by `optical calibrate`
([`cv01`](../calibration_validation/cv01_camera_calibration.md),
[`opt02`](../optical/02_calibration_and_frames.md) §1.3). It holds, per camera, the intrinsics
(`K`, `dist`, `image_size`, `rms_px`) and the extrinsics (`T_world_cam`, `cross_view_rms_px`).
The world frame is `cam0`. The tracker in a recording reads the bundle named by the active
profile, `calibration_bundle_2cams.h5` for two cameras.

The world frame of the cameras is not an anatomical frame. The analysis builds the maxillary
frame from the digitized landmarks and expresses the jaw pose in it, as the first-generation JTS
did.

## 5. Failure modes

| Symptom | Likely cause | What to do |
|---------|--------------|------------|
| NaN poses for a body | tags occluded, blurred or seen by one camera only | keep both tags of each array in view of both cameras. Check `/optical/quality` |
| Many `queue_dropped` pairs | tracking slower than the trigger rate | set `session.optical_track_hz`, or check CPU load |
| Optical rate below the camera rate | full-resolution copies or detection on the capture thread | keep `lores` tracking as in §1 |
| Poses shifted in time by whole frames | wrong frame-to-trigger pairing | see [`s06`](s06_time_synchronization.md) §4.4 and [`op03`](../operations/op03_troubleshooting.md) |
| Motion blur or glare | light or tag placement | diffuse light, larger tags. The exposure is fixed by the pulse width |

## 6. Commands

| Command | Purpose |
|---------|---------|
| `jtsmm record --optical-track --optical-config …` | multimodal session with `/optical` (on by default through `session.optical_track`) |
| `jtsmm integrity check --strict SESSION.h5` | checks sEMG, IMUs and cameras, including optical lock rate, SE(3) validity and drop budgets |
| `python -m jtsmm.tools.eval_optical_session SESSION.h5 --strict` | optical-only report (lock rates, stereo overlap, working volume) with a plot |
| `jtsmm view`, `jtsmm record --viewer` | live web viewer. During a recording it reuses the `lores` images |
| `optical calibrate …` | intrinsics, extrinsics and calibration bundle |
| `optical track …` | standalone tracking session with its own tracking HDF5 (`--record-frames` or `--persist-frames` also saves the frames) |
| `optical replay --frames DIR` | offline tracking of frames saved by `optical track` (`meta.json` and `frames/`). A `jtsmm record` session stores no frames, so its poses come only from the tracking at record time (`--optical-track`) |
| `optical eval …`, `optical eval-quality …` | tag size and image quality studies |
| `optical markers …` | printable ArUco and ChArUco images |

## 7. Use by the first-generation JTS

[JTS](https://github.com/paulotto/jaw_tracking_system) (package `jts`) reads the standalone
tracking HDF5 of `optical track` with [`jts/aruco_camera.py`](https://github.com/paulotto/jaw_tracking_system/blob/v1.2.0/jts/aruco_camera.py) (since JTS 1.2.0). `/optical` in
`session.h5` uses the same body names in the form `pose_mta` (`MP`) and `pose_cra` (`HP`).

## 8. Not implemented

- The C++ HDF5 writer does not support `/optical`. Takes with tag tracking use the Python
  writer.
- No video file. `jtsmm/capture/video_encoder.py` exists but is not called by the recorder.
- No check of extrinsic drift during a session and no bundle adjustment from recorded data.

## See also

[`opt01` marker setup](../optical/01_marker_setup.md),
[`opt02` calibration and frames](../optical/02_calibration_and_frames.md),
[`opt03` pose estimation and output](../optical/03_pose_estimation_and_output.md),
[`cv01` camera calibration](../calibration_validation/cv01_camera_calibration.md),
[`s02` data pipeline](s02_data_pipeline.md),
[`s06` time synchronization](s06_time_synchronization.md).

<!-- docs-reviewed: 2026-12-17 -->
