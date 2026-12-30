<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# opt04 — Qualisys reference and the JTS data source

The first-generation jaw tracking system (JTS) used a commercial motion capture system from Qualisys.
JTS-MM replaces it with two small cameras and printed tags. This page shows how the two systems
correspond, what the JTS software package needs, and how to run it on JTS-MM recordings.

## At a glance

| | First-generation JTS | JTS-MM |
|------|----------|----------|
| Cameras | Qualisys motion capture | two triggered Raspberry Pi cameras |
| Markers | reflective spheres | ArUco tags |
| Bodies | head array `HP`, jaw array `MP`, pointer `CT` | the same three |
| Names in `session.h5` | none | `pose_cra`, `pose_mta`, `pose_ct` |
| Analysis | JTS package | `biomech`, JTS optional |

You do not need Qualisys to use JTS-MM. The dataset recordings did not use it.

## 1. What JTS expected from Qualisys (up to version 1.1)

JTS needs the pose of three bodies in every frame. The head array is the reference, the jaw array is the
moving body, and the pointer marks the landmarks on the teeth. Without the pointer the landmark calibration
does not work. Up to version 1.1, JTS could read these poses from Qualisys exports only.

In JTS-MM, Qualisys served as the reference of the validation study. Two participants were recorded with
both systems at the same time, and a bench test measured known steps with both. The design is in
[`cv05`](../calibration_validation/cv05_reference_validation_protocol.md), the results are in
[`an14`](../analysis/an14_system_validation.md).

## 2. How the frames map

Both systems report poses in millimetres and NaN where a body is not tracked. The frames themselves differ.

| Frame | JTS-MM | Qualisys |
|-------|--------|----------|
| World | camera `cam0` | lab frame of the Qualisys calibration |
| Body | set by the position of the tags | set by the definition of the reflective markers |
| Pointer tip | `jtsmm ct-calibrate` | its own pivot calibration |

The poses of one body $b$ therefore differ by two constant transforms,

```math
T_{Q,b} \approx X\,T_{S,b}\,Y_b
```

with $T_{S,b}$ the JTS-MM pose, $T_{Q,b}$ the Qualisys pose, $X$ between the world frames and $Y_b$ between the
body frames. Raw poses of the two systems must never be compared directly.

The validation avoids $X$ and $Y_b$. Each system builds its own frames of the upper and lower jaw from the
same teeth, and the jaw motion is compared in these frames. There the constant transforms cancel.

## 3. The JTS `aruco_camera` data source

JTS 1.2.0 and newer reads JTS-MM recordings directly, with the data source
[`aruco_camera`](https://github.com/paulotto/jaw_tracking_system/blob/v1.2.0/jts/aruco_camera.py). The rest
of JTS runs unchanged.

- It reads both files of [`opt03` §3](03_pose_estimation_and_output.md#3-output-contract-what-replaces-qualisys),
  the `session.h5` and the file of `optical track`.
- The rows of a `session.h5` are placed on the time grid of the trigger. A frame without a row becomes NaN.
  Frame numbers in the JTS configuration refer to this grid.

## 4. What the camera tracker must output (offline file contract)

JTS needs two files, the poses and a configuration. The layout of the poses is in
[`opt03` §3.1 and §3.2](03_pose_estimation_and_output.md#31-tracking-session-hdf5-layout).

The configuration `<experiment>_jts_config.json` is written next to it. `optical track` always writes it when
it runs an experiment plan. `jtsmm record` writes it when `session.write_jts_config` is true.

| Part of the configuration | Content |
|---|---|
| `data_source` | type `aruco_camera`, path of the pose file |
| Landmark calibration | frame intervals of the six tooth landmarks, `MP` with `CT` for the lower jaw, `HP` with `CT` for the upper jaw. The jaw joint landmarks are not included |
| Sub-experiments | one per motion phase, `HP` as reference and `MP` as moving body |
| `coordinate_transform.model_points` | points of a dental model for the registration |

A configuration written by hand must not contain the keys `mode` or `online_config` in the calibration block.
They break the offline calibration of JTS.

### Run JTS on a recording

1. Install the optional package from the repository root. JTS is licensed CC BY-NC-SA 4.0.

   ```bash
   pip install -e "software/jtsmm[jts]"
   ```

2. Run the analysis.

   ```bash
   python -m jtsmm.tools.run_jts_analysis path/to/session.h5
   ```

## 5. Landmark calibration without Qualisys

The operator touches teeth with the pointer, and the tracker records its tip. The tip position in the
pointer frame comes from `jtsmm ct-calibrate`, in which the pointer is turned about its fixed tip. The studies
use their own landmark code instead of JTS
([`an02`](../analysis/an02_frames_and_kinematics.md) §2).

## See also

[`opt03` pose estimation and output](03_pose_estimation_and_output.md),
[`an14` system validation](../analysis/an14_system_validation.md),
[`cv05` reference validation protocol](../calibration_validation/cv05_reference_validation_protocol.md),
[JTS](https://github.com/paulotto/jaw_tracking_system).

<!-- docs-reviewed: 2026-12-30 -->
