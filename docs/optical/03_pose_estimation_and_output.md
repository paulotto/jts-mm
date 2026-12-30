<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# opt03 — Pose estimation and output files

The tracker finds the printed tags in the camera images and computes where the head array, the jaw array
and the pointer are, 40 times per second. This page explains the two methods it can use, how it rejects
bad poses, and the files it writes.

```mermaid
flowchart LR
  img["frame pair"] --> det["find tags and corners"] --> tri["two cameras: triangulate, then fit"]
  det --> pnp["one camera: PnP"]
  tri --> gate["reject bad poses"]
  pnp --> gate --> out["pose per body, or NaN"]
```

## At a glance

| Item | Value |
|------|----------|
| Method in the recordings | two cameras, triangulation and rigid fit (§2) |
| Method with one camera | PnP (§1) |
| Image and rate | 728 × 544 pixels, every trigger pulse at 40 Hz |
| Result | ${}^{\text{world}}T_{\text{body}}$, 4 × 4, millimetres. The world frame is camera `cam0` |
| Bodies | head array `HP`, jaw array `MP`, pointer `CT` (its tip, when calibrated) |
| No valid pose | stored as NaN, never as an old value |

The camera profile chooses the method (`tracker.pose_method` in
[`optical.yaml`](../../software/optical/etc/optical.yaml)).

## 1. Single-camera PnP (Approach A)

**Idea.** A square of known size looks smaller when it is far away and distorted when it is tilted. One
image of enough known points is therefore enough to compute distance and direction. This problem is
called Perspective-n-Point (PnP). Distance along the viewing direction is its weak side, because moving
a small tag a little away changes the image only slightly.

### 1.1 Inputs per camera per frame

- the grey image
- the camera matrix and distortion from the calibration ([`opt02`](02_calibration_and_frames.md) §1.1)
- numbers and corners of the detected tags, refined to fractions of a pixel
- the tag size and the position of each tag on its body ([`opt01`](01_marker_setup.md))

### 1.2 One PnP per body

All visible tags of a body are solved together. With the corners $\mathbf{X}_j$ in the body frame and
their pixels $\mathbf{u}_j$, the tracker looks for the pose with the smallest reprojection error

```math
\min_{{}^{\text{cam}}T_{\text{body}}} \sum_j \left\| \pi\!\left({}^{\text{cam}}T_{\text{body}}\,\mathbf{X}_j\right) - \mathbf{u}_j \right\|^2
```

where $\pi$ projects a point into the image. OpenCV gives the start value (`SOLVEPNP_IPPE` for flat
arrays, `SOLVEPNP_SQPNP` for others), and Levenberg–Marquardt refines it.

### 1.3 Per-tag gate

A tag whose reprojection error exceeds 8.0 px (`tracker.pnp.max_reprojection_rms_px`) is dropped, the
worst first, and the body is solved again. A single tag above the limit gives no pose.

### 1.4 Fuse multiple tags (robustness)

**The planar flip.** A small flat tag looks nearly the same when it is tilted towards the camera or away
from it by the same angle. PnP then has two solutions with almost the same error. Picking the wrong one
turns the pose by 20 to 60°. Two tags in one solve remove most of this ambiguity. In a synthetic test
the 95th percentile of the rotation error fell from about 30° with one tag to below 5° with two.

When two solutions remain (errors within 1 px, rotations more than 5° apart), the tracker chooses in this
order.

1. The solution that agrees with a clear view in another camera.
2. The one on which the cameras agree within 20°.
3. The one closest to the previous pose, for at most 15 frames after the last clear one.
4. The one with the lowest error.

With several cameras the poses are then combined, the rotation as a mean and the position as a median.

### 1.5 Convert camera frame pose to world frame

```math
{}^{\text{world}}T_{\text{body}} =
{}^{\text{world}}T_{\text{cam}} \; {}^{\text{cam}}T_{\text{body}}
```

The first factor comes from the calibration. With one camera it is the identity, so the world frame is
that camera.

## 2. Multi-view triangulation and rigid fit (Approach B)

**Idea.** Each camera sees a tag corner along one line of sight. Two cameras give two lines, and the corner
lies where they meet, as with our two eyes. This gives the corners as points in space. The known shape of
the array is then laid over these points, which gives its pose. All recordings use this method.

1. **Triangulate.** Lens distortion is removed from the pixels. A camera with intrinsics $K_i$ and pose
   $[R_i \mid t_i]$ (world to camera) projects a point by $P_i = K_i [R_i \mid t_i]$. Each view of a corner
   $\mathbf{X} = (X, Y, Z, 1)^T$ at pixel $(u_i, v_i)$ gives two linear equations,

   $\displaystyle (u_i\thinspace \mathbf p_{i3} - \mathbf p_{i1})\thinspace \mathbf{X} = 0, \qquad (v_i\thinspace \mathbf p_{i3} - \mathbf p_{i2})\thinspace \mathbf{X} = 0$

   with $\mathbf p_{ik}$ the $k$-th row of $P_i$. Two views give four equations for three unknowns. They
   are solved by least squares (direct linear transform with a singular value decomposition).
2. **Check the corners.** The point is projected back into each image. A view that misses by more than
   2.0 px is dropped. A corner with fewer than two views left is discarded.
3. **Fit the array.** The Kabsch method finds the rotation $R$ and position $t$ that bring the corners
   $\mathbf{X}_j$ of the known array as close as possible to the measured points $\mathbf{x}_j$,

   $\displaystyle \min_{R,t} \sum_j \left\Vert (R\thinspace \mathbf{X}_j + t) - \mathbf{x}_j \right\Vert^2 .$

   It needs at least three corners. Points farther off than three times the median error (at least 1 mm)
   are removed in up to two rounds, as long as four remain.
4. **Check the fit.** A mean error above 5.0 mm gives no pose.

**What the numbers mean.** The reprojection error (pixels) tells whether the cameras agree on a corner. The
fit error (mm) tells whether the points have the shape of the array. Both are stored.

**When it fails.** A body needs its tags in view of both cameras. A hidden tag, glare or motion blur leads
to NaN. A camera moved after the calibration raises the reprojection error of all bodies at once. A wrong
tag mount raises the fit error of one body ([`opt01`](01_marker_setup.md) §5).

| Limit in `tracker.triangulation` | Default |
|---|---|
| `min_views` | 2 cameras per corner |
| `max_corner_reprojection_px` | 2.0 px |
| `max_residual_mm` | 5.0 mm |

## 3. Output contract (what replaces Qualisys)

Per frame the tracker gives the trigger time `t_master_us`, the pose of `HP`, `MP` and `CT` and the quality
of each. These are the three bodies that the first-generation system took from Qualisys
([`opt04`](04_migration_from_qualisys.md)). There are two file layouts with the same content.

| Tool | File | Bodies are called |
|---|---|---|
| `jtsmm record --optical-track` (with EMG and IMU) | group `/optical` in `session.h5` (§3.2) | `pose_cra`, `pose_mta`, `pose_ct` |
| `optical track` (bench, cameras only) | `data/optical/tracking/<experiment>.h5` (§3.1) | `HP`, `MP`, `CT` |

### 3.1 Tracking session HDF5 layout

Schema 1.0 of `optical track`. N is the number of frames, M the number of triangulated corners.

```
<experiment>.h5
├── meta/                             attributes
│   ├── schema_version, created_utc, rig_id, experiment_name, notes
│   ├── frame_rate_hz, n_frames
│   ├── method                        "pnp" | "triangulation"
│   ├── units_position                "mm"
│   └── bodies                        ["HP", "MP", "CT"]
├── timestamps/
│   ├── frame_idx                     (N,) int64     0 … N−1
│   ├── t_master_us                   (N,) float64   trigger time (NaN without the HAT)
│   └── t_cam_ns/<cam_id>             (N,) float64   time stamp of the camera
├── bodies/<HP|MP|CT>/
│   ├── pose_4x4                      (N, 4, 4) float64   pose in the world, NaN if untracked
│   ├── position_mm                   (N, 3) float64
│   ├── rotation_matrix               (N, 3, 3) float64
│   └── tracking_valid                (N,) bool
├── quality/<HP|MP|CT>/
│   ├── tags_used                     (N,) int32
│   ├── reprojection_rms_px           (N,) float64
│   ├── fit_rms_mm                    (N,) float64   NaN for PnP
│   └── n_cameras                     (N,) int32
└── markers_3d/                       triangulation only, attribute layout "flat_v1"
    ├── frame_row                     (M,) int32     row in timestamps/
    ├── marker_id                     (M,) int16
    ├── corner_index                  (M,) int8
    ├── position_mm                   (M, 3) float64
    ├── n_views                       (M,) int8
    └── reprojection_rms_px           (M,) float32
```

- Rows are written during the take, so an aborted take keeps what was recorded.
- `meta/` can hold more attributes, for example the trigger rate, a sync report and the pointer tip.
- Older files store `markers_3d` as one group per frame. `optical.tracking.io.read_markers_3d` reads both.
- `bodies/CT` is the pointer tip when `tracker.ct_tip_calibration` names a file. With `null` it is the body
  frame of [`opt01` §3](01_marker_setup.md#3-define-the-rigid-body-frames).

### 3.2 Multimodal `session.h5` `/optical/` (jtsmm record)

The full layout is in [`s02` §8.1](../software/s02_data_pipeline.md#81-top-level-layout). Know this before
you read the group.

- **Names.** `pose_cra` is the head array, `pose_mta` the jaw array, `pose_ct` the pointer (its tip, when
  calibrated).
- **Match rows by `t_master_us`, not by index.** A frame pair that was dropped before tracking has no row.
  With `session.optical_track_hz` only a part of the pairs is tracked.
- **A body without a valid pose has a NaN pose** in its row. Its quality is still stored.
- **Units of the quality.** With triangulation the column `reprojection_rms` holds the fit error in mm. The
  attribute `rms_kind` says which one it is.
- **Raw corners.** `/optical/corners` keeps all detected tags and the camera model, so the poses can be
  computed again later.

### 3.3 Live rejection (same tracker for standalone and multimodal)

1. The limits of §1.3 or §2 drop tags, corners or bodies.
2. A pose is kept only when it is a proper rigid transform. Otherwise it becomes NaN.
3. If the tracker itself fails on a frame, a row with NaN poses is stored and the recording goes on.

### 3.4 Post-session checks

Run these after a recording. The first checks all streams, the second only the poses, with plots.

```bash
jtsmm integrity check --strict SESSION.h5
python -m jtsmm.tools.eval_optical_session SESSION.h5 --no-show --strict
```

With `--strict` warnings count as failures. The second tool also checks that the right bodies were seen in
each phase, for example the pointer and the jaw array while a lower tooth is touched. This is not checked
during the take. The limits are in
[`s02` §8.5](../software/s02_data_pipeline.md#85-optical-validity-live--jtsmm-integrity), and
[`op03`](../operations/op03_troubleshooting.md) helps when a check fails.

## 4. Coordinate systems and transforms

${}^{A}T_{B}$ is the pose of frame B in frame A. It also maps a point from B to A,
$p_A = {}^{A}T_{B}\thinspace p_B$.

### 4.1 Frames in the pipeline

| Frame | Meaning |
|-------|---------|
| Tag | one ArUco tag, $z$ out of the tag ([`opt01` §3](01_marker_setup.md#3-define-the-rigid-body-frames)) |
| Body (`HP`, `MP`, `CT`) | head array, jaw array or pointer |
| Camera | $z$ forward, $x$ right, $y$ down |
| World | camera `cam0` |
| Anatomical | upper and lower jaw frames from the touched landmarks, built in the analysis |

### 4.2 Transform chain (optical tracker, per frame)

| Transform | Comes from | Stored in |
|-----------|-------------------|-----------|
| ${}^{\text{body}}T_{\text{tag}}$ | CAD of the array | `optical.yaml`, `markers.mounts_T_body_tag` |
| ${}^{\text{world}}T_{\text{cam}}$ | extrinsic calibration | calibration bundle, copy in `/optical/corners/calibration` |
| Tip in the pointer frame | `jtsmm ct-calibrate` | `software/optical/etc/ct_tip_calibration.json` |
| ${}^{\text{world}}T_{\text{body}}$ | §1 or §2 | `pose_4x4` or `/optical/pose_*` |

### 4.3 From the poses to the jaw motion

The head may move during a recording, so the pose of the jaw array alone is not the jaw motion. What counts
is the jaw relative to the head. The analysis computes it in the frame of the upper jaw (Max),

```math
{}^{\text{Max}}T_{\text{MP}}(t) = {}^{\text{Max}}T_{\text{HP}}\;{}^{\text{world}}T_{\text{HP}}(t)^{-1}\;{}^{\text{world}}T_{\text{MP}}(t).
```

The world frame cancels in this product, so it does not matter where the cameras stand. The details are in
[`an02`](../analysis/an02_frames_and_kinematics.md) §1. The JTS package can also read both file layouts
([`opt04`](04_migration_from_qualisys.md)).

## 5. Implementation in `software/optical/optical/tracking/` (code) and `data/optical/` (artifacts)

| Step | File |
|------|------|
| Tag detection | `aruco.py` |
| PnP, triangulation | `pose_estimation.py`, `triangulation.py` |
| Work per frame, rejection | `tracker.py` |
| Transforms and fusion of poses | `pose.py` |
| Files of `optical track` | `io.py` |
| Phases and JTS configuration | `experiment.py` |
| Pointer tip, tag mounts | `pivot.py`, `mount_fit.py` |
| Group `/optical` in `session.h5` | `software/jtsmm/jtsmm/capture/optical_bridge.py` |

### 5.1 Bench recording with `optical track`

Use this tool for experiments with cameras only. For recordings with EMG and IMUs use
`jtsmm record --optical-track`, which runs the same tracker
([`s02`](../software/s02_data_pipeline.md)).

You need a valid camera calibration ([`cv01`](../calibration_validation/cv01_camera_calibration.md)) and the
connected HAT, which triggers the cameras.

1. Set the phases under `experiment:` in `optical.yaml`, or pass `--experiment-plan`.
2. Set `experiment.no_landmark_calibration`. With `false`, eight landmark phases come first, three teeth of
   the lower jaw, three of the upper jaw and both jaw joints. The shipped file has `true`, for a bench
   experiment.
3. Start `optical track`. A live preview opens.
4. Press SPACE to start a phase and again to stop it. The prompt says which landmark to touch. Only frames
   inside a phase are stored.
5. Find the results in `data/optical/tracking/` (or `--output`), as `<experiment>.h5` and
   `<experiment>_jts_config.json`.

With `--persist-frames` the images are stored too, in a recording folder with copies of the calibration and
the configuration. `optical replay` runs the tracker again on such images.

## See also

[`opt01` tags and arrays](01_marker_setup.md),
[`opt02` calibration and frames](02_calibration_and_frames.md),
[`s02` data pipeline](../software/s02_data_pipeline.md),
[`an02` frames and kinematics](../analysis/an02_frames_and_kinematics.md),
[`op03` troubleshooting](../operations/op03_troubleshooting.md).

<!-- docs-reviewed: 2026-12-30 -->
