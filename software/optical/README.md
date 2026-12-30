<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: MIT
-->

# optical: ArUco camera tracking

This package finds the printed tags in the images of two cameras and computes where the head array (`HP`),
the jaw array (`MP`) and the pointer (`CT`) are. It also makes the tags and calibrates the cameras. It
replaces the commercial motion capture of the first-generation system.

## Install

- **On the Raspberry Pi** the recorder installer includes it
  ([setup](../../docs/software/s01_pi5_software_stack.md#9-install-procedure)).
- **On a PC**, `pip install -e software/optical`. Without cameras and HAT you can use `markers`, `replay`,
  `calibrate --mode bundle` and `eval-quality --frames-dir`.

## How to use

Run from the repository root. The first use follows this order.

1. **Print the tags** and mount them ([marker setup](../../docs/optical/01_marker_setup.md)).

   ```bash
   optical markers --out-dir data/optical/markers_out
   ```

2. **Calibrate the cameras** with the printed board
   ([steps and limits](../../docs/calibration_validation/cv01_camera_calibration.md)).

   ```bash
   optical calibrate --mode intrinsics     # lens of each camera
   optical calibrate --mode extrinsics     # position of the cameras to each other
   ```

   The result is `calibration_bundle_2cams.h5`. Repeat it when a camera or lens moved.
3. **Test the tracking** without sEMG and IMU.

   ```bash
   optical track
   ```

4. **Record a session.** `jtsmm record` tracks the tags with the same code
   ([recorder](../jtsmm/README.md)).

| Command | Purpose |
|---|---|
| `optical track --persist-frames` | track and keep the images |
| `optical replay --frames DIR` | track stored images again |
| `optical eval`, `optical eval-quality` | choose tag size and image size before you change the recorder |
| `optical calibrate --mode bundle` | write the calibration file again without new images |

## Settings

[`etc/optical.yaml`](etc/optical.yaml) sets the tags, the calibration, the tracker and the protocol of
`optical track`. The number of active cameras selects the method, with two cameras triangulation, with one
the pose from a single image.

- The commands start the camera trigger of the HAT and stop it at the end. `track` uses the rate of
  `jtsmm.yaml`, `calibrate` a fixed 30 Hz.
- The cameras stay on the external trigger afterwards.
- `--backend v4l2` tracks without the HAT and without its time stamps.
- `data/optical/` holds the results. Git ignores it.

## Contents

| Folder in `optical/` | Content | Guide |
|---|---|---|
| `markers/` | tags, IDs, printing | [opt01](../../docs/optical/01_marker_setup.md) |
| `calibration/` | camera calibration | [opt02](../../docs/optical/02_calibration_and_frames.md) |
| `tracking/` | detection, triangulation, poses, output | [opt03](../../docs/optical/03_pose_estimation_and_output.md) |

The first-generation [JTS](https://github.com/paulotto/jaw_tracking_system) can read the poses
([opt04](../../docs/optical/04_migration_from_qualisys.md)). It is optional.

## See also

Up: [`software/`](../README.md). Pipeline of a recording:
[`s03`](../../docs/software/s03_camera_pipeline.md). Recorder: [`software/jtsmm/`](../jtsmm/README.md).
