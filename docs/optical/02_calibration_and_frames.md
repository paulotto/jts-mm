<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-FileCopyrightText: 2026 David Stebich
SPDX-License-Identifier: CC-BY-4.0
-->

# opt02 — Camera calibration bundle and coordinate frames

What the camera calibration produces, how the world frame is defined, and how camera frames get
their time stamps. Read it before you change `optical calibrate`, the tracker's camera model or
the camera count. The calibration procedure and its acceptance checks are in
[`cv01`](../calibration_validation/cv01_camera_calibration.md).

## At a glance

| Item | As built |
|------|----------|
| Cameras | two InnoMaker IMX296 (`cam0`, `cam1`), calibrated at 1456 × 1088 pixels, about 450 mm apart (`expected_baseline_mm`) |
| Board | ChArUco, 7 × 5 squares of 37.51 mm, `DICT_4X4_50` (`calibration.board`) |
| World frame | camera `cam0` (`T_world_cam0` = identity) |
| Bundle | one HDF5 file per camera profile: `data/optical/calibrations/rig_pi5_lab_v1/calibration_bundle_2cams.h5` for two cameras, `calibration_bundle.h5` for one |
| Tracking image | the `lores` stream, 728 × 544 pixels. The tracker scales the intrinsics to it |
| Frame time | each frame carries the `t_master_us` of its hardware trigger ([`h06`](../hardware/h06_synchronization.md)) |
| Code | `software/optical/optical/calibration/` (`multicam.py`, `extrinsics.py`, `io.py`) |

## 1. Calibration artifacts you need

`optical calibrate` picks the camera profile from the number of connected cameras (`profiles:`
in [`optical.yaml`](../../software/optical/etc/optical.yaml), keys `"1"` and `"2"`). Each
profile names its own bundle, and the caches next to the bundle carry its name, so the profiles
never mix.

### 1.1 Per-camera intrinsics

For each camera the camera matrix `K`, the five distortion coefficients `dist`
(`k1 k2 p1 p2 k3`), the image size and the RMS reprojection error of the solve.

### 1.2 Cross-camera extrinsics

One transform ${}^{\text{world}}T_{\text{cam}_i}$ per camera, with the world at `cam0`.
A single-camera rig needs no extrinsics, and `--mode bundle` writes the identity for it.

Design reasoning. A world pose per camera, instead of one stereo pair `R_01`, `T_01`, lets the
tracker triangulate with any subset of cameras and keeps the format open for a third camera
without chained transforms. The profiles in `optical.yaml` cover one and two cameras.

### 1.3 Versioned bundle file

The tracker loads one HDF5 bundle at start (`optical/calibration/io.py`, schema 1.0, written
atomically):

```
calibration_bundle_2cams.h5
├── meta/
│   ├── attr: schema_version              "1.0"
│   ├── attr: created_utc                 ISO string
│   ├── attr: rig_id                      e.g. rig_2cams_pi5_lab_v1
│   ├── attr: notes                       string
│   ├── attr: extrinsics_gates_passed     bool (when written by --mode bundle from a cache)
│   └── attr: extrinsics_gate_problems    string
├── cameras/
│   ├── cam0/
│   │   ├── intrinsics/
│   │   │   ├── K                         (3,3) float64
│   │   │   ├── dist                      (5,)  float64
│   │   │   ├── image_size                (2,)  int32    [w,h]
│   │   │   └── rms_px                    scalar float64
│   │   └── extrinsics/
│   │       ├── T_world_cam               (4,4) float64  world = cam0
│   │       ├── cross_view_rms_px         scalar float64 extrinsics quality (NaN for 1 camera)
│   │       ├── rms_px                    scalar float64 mean board PnP residual (not a quality metric)
│   │       └── quality/                  per-snapshot cross-view px, inlier and paired masks, Δrot, Δt
│   └── cam1/ ...
└── fiducials/
    ├── attr: detector                    "aruco"
    ├── attr: dictionary                  "DICT_4X4_50"
    ├── attr: tag_size_mm                 30.0
    └── attr: marker_config_path          the optical.yaml in effect
```

The fiducial attributes are copied from `markers.detector` of the configuration file. The
tag-to-body mounts stay in `optical.yaml` ([`opt01`](01_marker_setup.md)). A recorded
`session.h5` also stores the camera model the live tracker used, in `/optical/corners/calibration`
([`cv01` §8](../calibration_validation/cv01_camera_calibration.md#8-calibration-files)).

## 2. Calibration procedure

Step by step in [`cv01` §3 and §4](../calibration_validation/cv01_camera_calibration.md#3-intrinsic-calibration).
In short:

### 2.1 Intrinsics

`optical calibrate --mode intrinsics`, at least 25 views per camera
(`capture.min_images_intrinsics`), solved with `cv2.calibrateCameraExtended`. The result goes
to `<bundle_stem>.intrinsics_cache.npz`. Exposure is set by the trigger pulse and the lens has
manual focus, so nothing is locked during the capture.

### 2.2 Extrinsics

`optical calibrate --mode extrinsics`, at least 40 paired snapshots
(`capture.min_snapshots_extrinsics`). Frames of one snapshot come from the same trigger
(checked by `SensorTimestamp`). Per snapshot each camera solves the board pose by PnP, and
${}^{\text{world}}T_{\text{cam}_i} = {}^{\text{cam0}}T_{\text{board}}\,{}^{\text{board}}T_{\text{cam}_i}$.
The snapshots are fused robustly (`calibration/extrinsics.py`, no bundle adjustment). The
bundle is written only when the gates in `calibration.capture` pass (cross-view error at most
4.0 px, at least 60 % inlier snapshots). Otherwise `--mode bundle` writes the cached result on
request and records the gate result in `meta/`. Each snapshot logs the `cam0` to `cam1`
distance against `expected_baseline_mm`.

## 3. Frame acquisition and time stamps

Both cameras run in external-trigger mode on the HAT's trigger at 40 Hz. Each frame gets the
`t_master_us` of its trigger pulse, and the camera's own `SensorTimestamp` is kept next to it
([`h06` §1.1](../hardware/h06_synchronization.md#11-implementation-status),
[`s06`](../software/s06_time_synchronization.md)). Where they are stored:

| Recording | Per-frame time fields |
|-----------|-----------------------|
| `jtsmm record` | `/cameras/camN`: `frame_idx`, `sensor_timestamp_ns`, `t_master_us`, `trigger_id`. `/optical` rows carry the `t_master_us` of their frame pair |
| `optical track` | `timestamps/frame_idx`, `timestamps/t_master_us`, `timestamps/t_cam_ns/<cam_id>` ([`opt03` §3.1](03_pose_estimation_and_output.md#31-tracking-session-hdf5-layout)) |

With `optical track --backend v4l2` the HAT is not used and `t_master_us` stays NaN.

## 4. Where marker detection runs

On the Pi, during the take. `jtsmm record --optical-track` hands each frame pair to a worker
thread that detects the tags on the `lores` Y plane and estimates the poses. Only the tag
corners, the poses and their quality are stored, plus preview JPEGs. No video is stored.

## 5. Code

- `optical/calibration/multicam.py`: the three modes of `optical calibrate` (`intrinsics`,
  `extrinsics`, `bundle`), the paired capture and the caches.
- `optical/calibration/extrinsics.py`: robust fusion, cross-view error, gates.
- `optical/calibration/io.py`: bundle read and write, used by the tracker.

## See also

[`cv01` camera calibration](../calibration_validation/cv01_camera_calibration.md),
[`opt01` tags and arrays](01_marker_setup.md),
[`opt03` pose estimation and output](03_pose_estimation_and_output.md),
[`h01` cameras](../hardware/h01_camera_subsystem.md),
[`h06` synchronization](../hardware/h06_synchronization.md).

<!-- docs-reviewed: 2026-12-17 -->
