<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-FileCopyrightText: 2026 David Stebich
SPDX-License-Identifier: CC-BY-4.0
-->

# opt02 — Camera calibration bundle and coordinate frames

A camera only measures pixels. To turn pixels into millimetres, the software must know how each camera
maps the world to its image and how the two cameras stand to each other. This page explains both, and
the file that stores them. To run a calibration, follow
[`cv01`](../calibration_validation/cv01_camera_calibration.md).

## At a glance

| Item | Value |
|------|----------|
| Cameras | two IMX296 modules, `cam0` and `cam1`, about 450 mm apart |
| Calibrated image | 1456 × 1088 pixels |
| Tracked image | 728 × 544 pixels, the calibration is scaled to it |
| Board | ChArUco, 7 × 5 squares of 37.51 mm |
| World frame | camera `cam0` |
| Result | `data/optical/calibrations/rig_pi5_lab_v1/calibration_bundle_2cams.h5` |

## 1. What the calibration contains

### 1.1 Per-camera intrinsics

The intrinsics describe one camera alone. They answer at which pixel a point in front of the camera
appears. For a point $(X, Y, Z)$ in the camera frame

```math
u = f_x \frac{X}{Z} + c_x, \qquad v = f_y \frac{Y}{Z} + c_y
```

with the focal lengths $f_x, f_y$ and the image centre $c_x, c_y$, all in pixels. The four numbers form
the camera matrix `K`. A real lens also bends straight lines, most at the image border. Five distortion
coefficients (`k1 k2 p1 p2 k3`) describe this and are used to correct every detected corner.

The calibration finds these values from many views of a board with known squares. Its quality is the
reprojection error, the distance in pixels between the corners found and the corners predicted. The
values stay valid until the lens is turned or refocused.

### 1.2 Cross-camera extrinsics

The extrinsics say where each camera stands and looks. Both cameras see the board at the same moment.
The board pose in each camera then gives the pose of `cam1` relative to `cam0`,

```math
{}^{\text{cam0}}T_{\text{cam1}} = {}^{\text{cam0}}T_{\text{board}}\;{}^{\text{board}}T_{\text{cam1}}.
```

Many snapshots are combined, and outliers are rejected. The result is wrong as soon as a camera moves,
even slightly. The triangulated corners then no longer fit and the poses get worse.

The bundle stores one pose ${}^{\text{world}}T_{\text{cam}}$ per camera. For `cam0` it is the identity,
because `cam0` is the world frame. A rig with one camera needs no extrinsics.

### 1.3 Versioned bundle file

`optical calibrate` picks the profile from the number of connected cameras. Each profile has its own
bundle, `calibration_bundle.h5` for one camera and `calibration_bundle_2cams.h5` for two. The tracker
loads it at start.

```
calibration_bundle_2cams.h5                   schema 1.0
├── meta/                                     attributes
│   ├── schema_version, created_utc, rig_id, notes
│   └── extrinsics_gates_passed, extrinsics_gate_problems
├── cameras/
│   ├── cam0/
│   │   ├── intrinsics/
│   │   │   ├── K                             (3,3) float64  camera matrix, px
│   │   │   ├── dist                          (5,)  float64  distortion
│   │   │   ├── image_size                    (2,)  int32    width, height
│   │   │   └── rms_px                        reprojection error
│   │   └── extrinsics/
│   │       ├── T_world_cam                   (4,4) float64  camera pose, mm
│   │       ├── cross_view_rms_px             quality of the camera-to-camera pose
│   │       ├── rms_px                        mean board error, not a quality measure
│   │       └── quality/                      values per snapshot
│   └── cam1/                                 same layout
└── fiducials/                                attributes: detector, dictionary, tag_size_mm,
                                              marker_config_path
```

Dictionary and tag size are copied from `optical.yaml`. The positions of the tags on the arrays stay in
`optical.yaml` ([`opt01`](01_marker_setup.md)). Each `session.h5` with tag tracking also stores the
camera model that was used, in `/optical/corners/calibration`.

## 2. How the calibration is made

You need the printed board, both cameras in their final place and the trigger running.

1. Intrinsics, at least 25 views per camera: `optical calibrate --mode intrinsics`.
2. Extrinsics, at least 40 snapshots with both cameras: `optical calibrate --mode extrinsics`. The bundle
   is written when both quality limits hold.

| Quality limit (`calibration.capture`) | Value |
|---|---|
| Cross-view error | at most 4.0 px |
| Snapshots that agree | at least 60 % |

The cross-view error predicts the board corners in `cam1` from the pose seen by `cam0`. It is the
distance to the corners found there. Every step, the checks and what to do when one fails are in
[`cv01`](../calibration_validation/cv01_camera_calibration.md#3-intrinsic-calibration).

## 3. Frame acquisition and time stamps

Both cameras expose on the same trigger pulse of the HAT, 40 times per second. This matters because the
jaw moves between two images. If the cameras saw it at different moments, the triangulated corners would
be wrong.

Each frame gets the time of its trigger pulse on the master clock, `t_master_us`
([`h06`](../hardware/h06_synchronization.md)). The camera's own time stamp is kept next to it.

| Recording | Time fields per frame |
|-----------|-----------------------|
| `jtsmm record` | `/cameras/camN` with frame index, camera time, `t_master_us` and trigger number. Rows of `/optical` carry the `t_master_us` of their frame pair |
| `optical track` | group `timestamps/` ([`opt03` §3.1](03_pose_estimation_and_output.md#31-tracking-session-hdf5-layout)) |

`optical track --backend v4l2` does not use the HAT. Its `t_master_us` is NaN.

## 4. Where marker detection runs

Detection runs on the Pi during the take, on every frame pair. Only tag corners, poses, their quality
and small preview images are stored, no video.

## Where it is in the code

| Step | File in `software/optical/optical/calibration/` |
|------|------|
| `optical calibrate`, capture and caches | `multicam.py` |
| Fusion of the snapshots, quality limits | `extrinsics.py` |
| Read and write the bundle | `io.py` |

## See also

[`cv01` camera calibration](../calibration_validation/cv01_camera_calibration.md),
[`opt01` tags and arrays](01_marker_setup.md),
[`opt03` pose estimation](03_pose_estimation_and_output.md),
[`h01` cameras](../hardware/h01_camera_subsystem.md),
[`h06` synchronization](../hardware/h06_synchronization.md).

<!-- docs-reviewed: 2026-12-30 -->
