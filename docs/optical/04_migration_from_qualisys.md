<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# opt04 — Qualisys reference and the JTS data source

What Qualisys was used for, how its rigid bodies and frames map onto the ArUco tracker of
JTS-MM, and how the JTS package reads the ArUco output instead of a Qualisys export. Read it
when you compare the two systems or run JTS on JTS-MM data.

## At a glance

| Item | As built |
|------|----------|
| First-generation JTS | Qualisys motion capture of reflective markers on the head array (`HP`), the jaw array (`MP`) and the pointer (`CT`). The JTS package read the QTM exports ([`jts/qualisys.py`](https://github.com/paulotto/jaw_tracking_system/blob/v1.2.0/jts/qualisys.py)) |
| JTS-MM | ArUco tags on the same three bodies, two triggered Pi cameras ([`opt03`](03_pose_estimation_and_output.md)) |
| Qualisys in this project | reference system of the validation study only (Qualisys Oqus, 200 Hz, two participants, and the bench step ladder). The dataset recordings used no Qualisys |
| Body names | `HP` = `pose_cra`, `MP` = `pose_mta`, `CT` = `pose_ct` in `session.h5` |
| JTS loader | data source `aruco_camera` in [JTS](https://github.com/paulotto/jaw_tracking_system) 1.2.0 or newer, from PyPI as `jaw-tracking-system`. `pip install -e "software/jtsmm[jts]"` installs it |

## 1. What JTS expected from Qualisys (up to version 1.1)

The JTS package (first generation) took the poses of three rigid bodies per frame from a
Qualisys export. Up to version 1.1, `JawMotionAnalysis._create_motion_data_handler()` in
[`jts/core.py`](https://github.com/paulotto/jaw_tracking_system/blob/v1.2.0/jts/core.py)
accepted only `data_source.type == "qualisys"`. With the default
[`config/config.json`](https://github.com/paulotto/jaw_tracking_system/blob/v1.2.0/config/config.json)
of JTS, `HP` is the reference body, `MP` the moving body, and the landmark calibration uses the
pointer `CT`. A replacement for Qualisys must therefore deliver per-frame 6-DoF poses of all
three. Without `CT` the landmark calibration of JTS does not work.

In JTS-MM, Qualisys served as the reference in the validation study of the systems paper
([`cv05`](../calibration_validation/cv05_reference_validation_protocol.md),
[`an14`](../analysis/an14_system_validation.md)):

- Two participants each recorded one comparison take with both systems tracking the same
  arrays. The arrays carried the ArUco tags and reflective markers
  ([`h11` §5.1](../hardware/h11_mechanical_parts.md#51-settled)).
- There was no wiring between the systems. The Qualisys clock was registered to
  `t_master_us` offline from the pointer motion in two sync windows
  ([`an14` §3](../analysis/an14_system_validation.md#3-clock-and-camera-frame-timing-v1-v6-vd19)).
- Both systems also measured the step ladder of the bench trueness test.
- `software/biomech/biomech/io/reference.py` reads the QTM `.mat` exports (rigid bodies as
  4 × 4 poses in mm, NaN where untracked).

## 2. How the frames map

Both systems name the three bodies `HP`, `MP` and `CT` and report poses in millimetres, with
NaN where a body is not tracked. The frames themselves differ:

| Frame | JTS-MM | Qualisys |
|-------|--------|----------|
| World | camera `cam0` ([`opt02`](02_calibration_and_frames.md)) | the lab frame of the Qualisys calibration |
| Body | set by the tag mounts ([`opt01` §3](01_marker_setup.md#3-define-the-rigid-body-frames)) | set by the rigid-body definition of the reflective markers in QTM |
| Pointer tip | pivot calibration, `jtsmm ct-calibrate` | its own pivot calibration |

The poses of one body are therefore related by constant transforms,
$T_{Q,b} \approx X\,T_{S,b}\,Y_b$, with $T_{S,b}$ the JTS-MM pose, $T_{Q,b}$ the Qualisys
pose, $X$ the world registration and $Y_b$ the body registration. The validation does not fit
$X$ and $Y_b$ for the motion comparison. Each system builds its own maxillary and mandibular
frames from its own digitization of the same teeth, and the jaw is compared in those frames.
There $X$ cancels in the jaw-in-head product, and constant offsets between markers and tags
cancel in the body frames ([`an14` §1](../analysis/an14_system_validation.md#1-design-in-one-paragraph)).
$X$ and $Y_b$ are estimated only for the clock fit and for the point-marking accuracy
([`an14` §10.1](../analysis/an14_system_validation.md#101-registration-of-the-body-frames-between-the-systems)).

## 3. The JTS `aruco_camera` data source

Since version 1.2.0, JTS has the data source
[`jts/aruco_camera.py`](https://github.com/paulotto/jaw_tracking_system/blob/v1.2.0/jts/aruco_camera.py),
selected with `"data_source": {"type": "aruco_camera", "filename": ...}`.
`_create_motion_data_handler()` routes it to `ArucoCameraMotionCaptureData`. It reads both
layouts of [`opt03` §3](03_pose_estimation_and_output.md#3-output-contract-what-replaces-qualisys):

- **Standalone file** of `optical track`: `bodies/<body>/position_mm` and `rotation_matrix`,
  or `pose_4x4` if those are missing.
- **Multimodal `session.h5`**: `/optical/pose_cra`, `pose_mta`, `pose_ct` as `HP`, `MP`, `CT`.
  The rows are placed on the trigger grid, and frames without a row become NaN poses, as a
  Qualisys frame without a lock. Frame indices in the JTS config refer to this grid.

Each body becomes a `jts.qualisys.RigidBody`, so the calibration and relative-motion code of
JTS runs unchanged. Tests: [`tests/test_aruco_camera.py`](https://github.com/paulotto/jaw_tracking_system/blob/v1.2.0/tests/test_aruco_camera.py)
of JTS.

## 4. What the camera tracker must output (offline file contract)

The file layouts are in [`opt03` §3.1 and §3.2](03_pose_estimation_and_output.md#31-tracking-session-hdf5-layout).
Next to each file the recorder writes a JTS config, `<experiment>_jts_config.json`
(`build_jts_config` in `optical/tracking/experiment.py`). `optical track` always does this
with an experiment plan, `jtsmm record` when `session.write_jts_config` is true. The config
holds:

- `data_source`: `aruco_camera`, `offline`, the HDF5 path
- the landmark calibration with `MP` and `CT` for the lower jaw, `HP` with `CT` for the upper
  jaw and the frame intervals of the six `mand_point_*` and `max_point_*` holds. The `tmj_*`
  holds stay out of these point lists
- the motion phases as sub-experiments, `HP` as reference and `MP` as moving body
- `coordinate_transform.model_points` for the registration to a dental model

The calibration block has no `mode` or `online_config` keys, because these break the offline
`perform_calibration()` of JTS. To run JTS on a session:

```bash
python -m jtsmm.tools.run_jts_analysis path/to/session.h5
```

## 5. Landmark calibration without Qualisys

The pointer carries the tags 20 and 22 and is tracked like the arrays. Its tip comes from the
pivot calibration (`jtsmm ct-calibrate`, stored in `software/optical/etc/ct_tip_calibration.json`).
JTS computes the landmark frames from the recorded hold intervals. The analysis of the studies
does not use JTS for this. `biomech` digitizes the landmarks itself
([`an02` §2](../analysis/an02_frames_and_kinematics.md#2-the-eight-landmarks-frameslandmarkspy)).

## 6. Not implemented

- An export to a Qualisys-like `.mat` file that JTS could read without the new data source.
  The `aruco_camera` data source replaced this option.

## See also

[`opt03` pose estimation and output](03_pose_estimation_and_output.md),
[`an14` system validation](../analysis/an14_system_validation.md),
[`cv05` reference validation protocol](../calibration_validation/cv05_reference_validation_protocol.md),
[`an02` frames and kinematics](../analysis/an02_frames_and_kinematics.md),
[JTS](https://github.com/paulotto/jaw_tracking_system).

<!-- docs-reviewed: 2026-12-17 -->
