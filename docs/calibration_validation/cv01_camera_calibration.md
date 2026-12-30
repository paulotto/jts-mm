<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-FileCopyrightText: 2026 David Stebich
SPDX-License-Identifier: CC-BY-4.0
-->

# cv01 — Camera calibration

This page shows how to calibrate the two cameras with a printed ChArUco board, a chessboard with
a marker in each white square. The calibration gives the lens parameters of each camera
(intrinsics) and the position of the cameras to each other (extrinsics). The tracker needs both
to turn marker images into positions in millimetres.

## At a glance

| Step | Command | Result |
|------|---------|--------|
| 1. Print and measure the board | `optical markers --charuco` | square size in `optical.yaml` |
| 2. Intrinsics, per camera | `optical calibrate --mode intrinsics` | reprojection error below 0.5 px |
| 3. Extrinsics, both cameras | `optical calibrate --mode extrinsics` | calibration bundle, written when the gates pass |

## 1. The idea

A camera turns a point in space into a pixel. How it does this depends on its focal length, its image
centre and the distortion of its lens. The first step shows the camera a board with known distances
from many sides and searches the lens values that explain all images best.

Two cameras can measure depth, like two eyes, but only when their distance and their angle to each
other are known. In the second step both cameras look at the same board at the same time. Each one
gives the position of the board from its own view, and the difference between the two views is the
position of one camera seen from the other.

For a board point $X$ the camera model is

```math
p = \pi\left(K, d, \; R X + t\right)
```

with the pixel $p$, the camera matrix $K$ (focal lengths and image centre), the five distortion
values $d$ (Brown–Conrady model), and the rotation $R$ and position $t$ of the board. The function
$\pi$ projects, distorts and scales.

The reprojection error is the distance between the predicted and
the detected corners in pixels. A small error alone does not prove a good calibration. If the board was
seen only in the image centre or only from the front, the lens values stay uncertain, so the coverage
of the views matters.

## 2. What you need and the board

- The recorder set up as in [`h00`](../hardware/h00_build_guide.md), with both cameras in their final
  position, focused, and connected to the HAT by the trigger cables.
- A printer, a rigid flat plate and a calliper.
- A laptop on the network of the Pi, with an SSH connection to it.
- No other `jtsmm` or `optical` program running, because it would hold the cameras or the HAT.

After each boot, set the cameras to external trigger. The calibration starts the trigger pulses by
itself.

```bash
echo 1 | sudo tee /sys/module/imx296/parameters/trigger_mode
source ~/jtsmm/venv/bin/activate
```

**Make the board once.** Each corner has its own number, so a partly covered board still works. The
same board serves both steps.

1. Generate the image. Choose sizes that fit your paper.

   ```bash
   optical markers --charuco --out board.png --square-mm 38 --marker-mm 28
   ```

2. Print it at 100 % scale, without fitting it to the page.
3. Glue it onto the rigid plate without waves.
4. Measure a printed square and a marker with the calliper.
5. Enter both sizes in `profiles.<n>.calibration.board` of
   [`optical.yaml`](../../software/optical/etc/optical.yaml), with `<n>` the number of cameras. They
   override the shared `calibration.board` block. They set the scale of every measured position.

| Field | Value in the recordings |
|-------|-------------------------|
| `squares_x`, `squares_y` | 7 × 5 squares, 6 × 4 inner corners |
| `square_length_mm` | 37.51 (measured) |
| `marker_length_mm` | 27.7 (measured) |
| `dictionary` | `DICT_4X4_50` |
| `min_corners` | 6, views with fewer corners are ignored |

## 3. Intrinsic calibration

The program calibrates one camera after the other. Take at least 25 views with each.

1. Open an SSH tunnel on the laptop. The firewall of the Pi blocks the port of the live picture, and
   the tunnel leaves the firewall as it is.

   ```bash
   ssh -L 5000:127.0.0.1:5000 pi@jtsmm.local
   ```

2. Start the calibration on the Pi.

   ```bash
   optical calibrate --mode intrinsics
   ```

3. Open `http://localhost:5000/` in the browser of the laptop. The status bar shows
   `Board detected` when the board is found.
4. Hold the board still and press SPACE in the terminal of the Pi. It prints `captured 1`, `captured 2`
   and so on.
5. Repeat for at least 25 views. Cover all four image corners and the centre, tilt the board by up to
   ±30°, and vary the distance around the working distance.
6. Press Q to solve. The program then continues with the next camera. ESC aborts.
7. Compare the printed values with the table. The program does not refuse a poor solution.

| Check | Limit |
|-------|-------|
| Overall reprojection error (`intrinsics rms`) | below 0.5 px |
| Uncertainty of `fx` and `fy` (value after ±) | below 0.5 % of the value |
| Views used | at least 20 |
| Focal length against the previous calibration of the same camera and lens | within 2 % |

It worked when the terminal ends with `Wrote ...intrinsics_cache.npz`. If a value is outside its limit,
repeat the step with sharper images and more views at the image corners.

| Problem | Fix |
|---------|-----|
| No picture, or no frames | check the trigger mode of §2 and [`op03`](../operations/op03_troubleshooting.md#4-camera-issues) |
| `No board` in the status bar | more light, no glare, whole board in the picture, `dictionary` and squares as printed |
| `Need at least 25 captures` | take more views |

Views whose corners lie on one line are rejected. Views with an error above max(1 px, 3 × median) are
dropped, followed by one new solve, as long as at least half of the views and at least five remain.

## 4. Extrinsic calibration

Do this after the intrinsics, with the cameras in their final position. Take at least 40 snapshots
(`capture.min_snapshots_extrinsics`) that both cameras see.

1. Keep the tunnel open and start the second step.

   ```bash
   optical calibrate --mode extrinsics
   ```

2. Hold the board flat and still where both cameras see all of it.
3. Press SPACE. The terminal prints the number of paired snapshots and the camera distance
   (`baseline`), which should stay near the distance you measure with a tape.
4. Move the board through the working volume, tilt it, and repeat.
5. Press Q when at least 40 paired snapshots are taken.

It worked when the terminal prints `Wrote calibration bundle`. If it prints
`Extrinsics acceptance gates FAILED`, no bundle was written. Repeat the step with the board sharp and
fully visible in both cameras (§6).

| Message | Fix |
|---------|-----|
| `view dropped` | the image was blurred or the board partly covered, hold it still |
| `camera frames not from the same trigger` | check the trigger cables and the trigger mode |
| `Missing intrinsics cache` | run §3 first |

After a new intrinsic calibration, the extrinsics must be repeated. A rig with one camera skips this
step and runs `optical calibrate --mode bundle`.

## 5. How the extrinsics are computed

Every snapshot gives one estimate of the camera position. Single estimates scatter, so the program
removes the outliers and averages the rest.

1. The board pose is computed in each camera (`cv2.solvePnP`). Views with an error above 1.5 px
   (`capture.max_pnp_rms_px`) are dropped.
2. Each snapshot seen by both cameras gives the pose of camera `cam_i` in the frame of `cam0`.

   $\displaystyle T_{0 \leftarrow i} = T_{0 \leftarrow \mathrm{board}}\thickspace T_{\mathrm{board} \leftarrow i}$

   $T_{a \leftarrow b}$ is the 4 × 4 matrix that turns coordinates of frame $b$ into frame $a$. The index 0
   stands for `cam0` and $i$ for `cam_i`.
3. The rotation medoid, which is the rotation closest to all others, and the median position serve as
   reference. Snapshots that deviate by more than max(floor, 3 × median deviation) are rejected.
4. The remaining snapshots are averaged (chordal mean of the rotations, mean of the positions). There
   is no bundle adjustment.

## 6. Quality gates

The quality measure asks whether one camera can predict what the other one sees. The board pose from
`cam0` predicts the corners in the other camera, and the cross-view error is the distance to the
corners found there (RMS in px). It tests the relation between the cameras, which the error of a single
camera cannot do. The bundle is written only when both gates pass.

| Gate (`calibration.capture`) | Limit |
|------------------------------|-------|
| `max_cross_view_rms_px` | overall cross-view error at most 4.0 px |
| `min_inlier_fraction` | at least 60 % of the paired snapshots, and at least 3, agree |

A failed result stays in a cache for review. `optical calibrate --mode bundle` writes this result
anyway and stores in `meta/extrinsics_gates_passed` whether it passes the current gates. Use it only
after you know why a gate failed.

## 7. When to calibrate again

Calibrate before each session. The recorder does not check whether the stored calibration still fits the
cameras. The recordings recalibrated before each session but one.

| Event | Action |
|-------|--------|
| Camera or holder moved or bumped | repeat the extrinsics |
| Lens loosened or refocused | lock the lens with thread-lock, repeat both steps |
| Cold cameras | warm them up for 5 minutes before the calibration |
| Room temperature changed by more than 5 °C | repeat both steps |

Mount the cameras without strain on their housing, since strain shifts the distortion.

## 8. Calibration files

Each camera profile has one bundle, at the path `calibration_bundle` of the profile in
`optical.yaml`. Both files are in `data/optical/calibrations/rig_pi5_lab_v1/`.

| File | Content |
|------|---------|
| `calibration_bundle_2cams.h5` | two cameras |
| `calibration_bundle.h5` | one camera |
| `<bundle>.intrinsics_cache.npz` | camera matrix, distortion, image size and error of step 2 |

The world frame of all positions is the frame of camera `cam0`. The anatomical frames are built later
from the digitized landmarks of each take ([`an02`](../analysis/an02_frames_and_kinematics.md)).

The layout of the bundle is in [`opt02`](../optical/02_calibration_and_frames.md). Each
`session.h5` with tag tracking also stores the camera model it used, in
`/optical/corners/calibration`, so the tags can be triangulated again without the bundle.

## See also

- [`opt02` calibration and frames](../optical/02_calibration_and_frames.md)
- [`h01` cameras](../hardware/h01_camera_subsystem.md)
- [`op01` setup checklist](../operations/op01_setup_checklist.md)
- Zhang Z., *A flexible new technique for camera calibration*, IEEE TPAMI 22(11), 2000
- [OpenCV ChArUco tutorial](https://docs.opencv.org/4.x/da/d13/tutorial_aruco_calibration.html)

<!-- docs-reviewed: 2026-12-30 -->
