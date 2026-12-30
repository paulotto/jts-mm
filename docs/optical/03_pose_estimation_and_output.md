<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# opt03 — Pose estimation and output files

How the tracker turns tag corners into the poses of the head array (`HP`), the jaw array (`MP`)
and the pointer (`CT`), which checks it applies live, and what it writes. Read it before you
change the tracker in `software/optical/optical/tracking/` or read its output.

## At a glance

| Item | As built |
|------|----------|
| Method | two cameras: triangulation of the tag corners and a rigid fit (Approach B, used in the recordings). One camera: PnP (Approach A). Chosen by the camera profile, `tracker.pose_method` |
| Image | `lores` Y plane, 728 × 544 pixels, intrinsics scaled to it |
| Rate | every trigger pair, 40 Hz (`session.optical_track_hz: null` in `jtsmm.yaml`) |
| Live gates | corner view above 2 px dropped, rigid fit above 5.0 mm rejected (B). Tag above 8.0 px dropped (A). Non-rigid result stored as NaN |
| Multimodal output | `/optical` in `session.h5` of `jtsmm record --optical-track` (§3.2) |
| Standalone output | `data/optical/tracking/<experiment>.h5` and `<experiment>_jts_config.json` of `optical track` (§3.1) |
| Pose convention | ${}^{\text{world}}T_{\text{body}}$, 4 × 4, millimetres, world = camera `cam0` |
| Pointer | stored as its tip pose when a tip calibration is configured |

## 1. Single-camera PnP (Approach A)

Used by the one-camera profile (`pose_method: pnp`), in `optical/tracking/pose_estimation.py`.

### 1.1 Inputs per camera per frame

- the grey image (`lores` Y plane)
- `K`, `dist` from the calibration bundle, scaled to the image size
- tag IDs and corners from `cv2.aruco.ArucoDetector` with sub-pixel refinement
  (`optical/tracking/aruco.py`)
- tag size and the tag-to-body mounts of [`opt01`](01_marker_setup.md)

### 1.2 One PnP per body

The corners of all visible tags of a body are put into the body frame through their mounts,
and one PnP solves ${}^{\text{cam}}T_{\text{body}}$ from them. Planar tag sets (every
configured body) use `SOLVEPNP_IPPE`, others `SOLVEPNP_SQPNP`. Each solution is refined with
Levenberg–Marquardt.

### 1.3 Per-tag gate

After the joint solve the tag with the largest RMS reprojection error is dropped if it exceeds
`tracker.pnp.max_reprojection_rms_px` (8.0 px), and the body is solved again. A lone tag above
the limit gives no pose.

### 1.4 Fuse multiple tags (robustness)

One solve over all tags of a body replaces a PnP per tag. A single 30 mm tag at 600 mm has two
IPPE solutions with nearly the same error, the planar flip. Per tag this gave 20 to 60°
rotation outliers. In a synthetic test at 20° tilt and 0.5 px noise the 95th percentile of the
rotation error was about 30° per tag and below 5° for the body solve over two tags
(`software/optical/tests/test_fix_J1_pnp.py`).

When a view still has two plausible solutions (RMS within 1 px, rotations more than 5° apart),
the tracker first takes the one that agrees with an unambiguous view of the same body in another
camera. Next come agreement among the cameras (within 20°) and the previous pose (up to
`tracker.pnp.prior_max_frames`, 15 frames, after the last unambiguous solve). Without either it
takes the lowest RMS. The cameras are then fused, rotation by quaternion averaging and translation by the
component-wise median (`fuse_transforms` in `optical/tracking/pose.py`). With
`tracker.use_reprojection_weights: true` the views are weighted by 1/RMS.

### 1.5 Convert camera frame pose to world frame

$$
{}^{\text{world}}T_{\text{body}} =
{}^{\text{world}}T_{\text{cam}} \; {}^{\text{cam}}T_{\text{body}}
$$

with ${}^{\text{world}}T_{\text{cam}}$ from the bundle. A one-camera rig has no extrinsics,
so the tracker sets ${}^{\text{world}}T_{\text{cam}}$ to the identity and the world is that
camera.

## 2. Multi-view triangulation and rigid fit (Approach B)

Used by the two-camera profile (`pose_method: triangulation`) and in all recordings, in
`optical/tracking/triangulation.py`. It is closer to Qualisys, which fits rigid bodies to
triangulated markers.

1. **Corners.** Every tag corner seen by at least `tracker.triangulation.min_views` (2)
   cameras is undistorted and triangulated (DLT with SVD) in the world frame, with the
   projection matrices $P_i = K_i [R_i | t_i]$ from the bundle.
2. **Corner gate.** A view whose reprojection error exceeds
   `tracker.triangulation.max_corner_reprojection_px` (2.0 px) is dropped and the corner
   triangulated again. A corner left with fewer than two views is discarded.
3. **Rigid fit.** The model points are the tag corners in the body frame (tag size and
   mounts). The Kabsch fit
   $$
   \min_{R,t} \sum_j \| (R \mathbf{X}_j + t) - \mathbf{x}_j \|^2
   $$
   of model points $\mathbf{X}_j$ to triangulated points $\mathbf{x}_j$ needs at least three
   matched corners. Up to two rounds drop points above max(3 × median residual, 1 mm) while at
   least four remain.
4. **Body gate.** A fit with an RMS residual above `tracker.triangulation.max_residual_mm`
   (5.0 mm) gives no pose.

The quality keeps pixels and millimetres apart. `reprojection_rms_px` is the reprojection RMS
of the corners used, `fit_rms_mm` the Kabsch residual, `n_cameras` the number of cameras that
saw a tag of the body.

## 3. Output contract (what replaces Qualisys)

Per frame the tracker gives a time stamp (`t_master_us`), ${}^{\text{world}}T_{\text{body}}$
for `HP`, `MP` and `CT` (NaN where a body has no valid pose) and the quality per body. These
are the three rigid bodies that the first-generation system took from Qualisys
([`opt04`](04_migration_from_qualisys.md)). The tracker writes them in two layouts.

### 3.1 Tracking session HDF5 layout

`optical track` writes `data/optical/tracking/<experiment>.h5` (schema 1.0,
`optical/tracking/io.py`). With `--persist-frames` the same file is a `session.h5` in the
recording folder.

```
<experiment>.h5
├── meta/
│   ├── attr: schema_version              "1.0"
│   ├── attr: created_utc                 ISO string
│   ├── attr: rig_id                      from the calibration bundle
│   ├── attr: experiment_name             from the experiment plan
│   ├── attr: frame_rate_hz               from the time stamps
│   ├── attr: n_frames                    int
│   ├── attr: method                      "pnp" | "triangulation"
│   ├── attr: notes                       string
│   ├── attr: units_position              "mm"
│   └── attr: bodies                      ["HP", "MP", "CT"]
├── timestamps/
│   ├── frame_idx                         (N,) int64     0 … N−1
│   ├── t_master_us                       (N,) float64   trigger time (NaN without the HAT)
│   └── t_cam_ns/<cam_id>                 (N,) float64   camera SensorTimestamp
├── bodies/
│   ├── HP/
│   │   ├── pose_4x4                      (N, 4, 4) float64   T_world←HP (NaN if untracked)
│   │   ├── position_mm                   (N, 3) float64
│   │   ├── rotation_matrix               (N, 3, 3) float64
│   │   └── tracking_valid                (N,) bool
│   ├── MP/   … same layout …
│   └── CT/   … same layout …
├── quality/
│   ├── HP/
│   │   ├── tags_used                     (N,) int32
│   │   ├── reprojection_rms_px           (N,) float64
│   │   ├── fit_rms_mm                    (N,) float64   NaN for PnP
│   │   └── n_cameras                     (N,) int32
│   ├── MP/   …
│   └── CT/   …
└── markers_3d/                           triangulation only, attr layout "flat_v1"
    ├── frame_row                         (M,) int32     row in timestamps/
    ├── marker_id                         (M,) int16
    ├── corner_index                      (M,) int8
    ├── position_mm                       (M, 3) float64
    ├── n_views                           (M,) int8
    └── reprojection_rms_px               (M,) float32
```

- The writer appends rows during the take, so an aborted take keeps what was captured.
- `meta/` can carry further attributes of the live capture (`sync_report`, `pair_*` counters,
  `ct_tip_*`, `trigger_rate_hz`, dicts as JSON strings).
- Older files stored `markers_3d/frame_<row>/point_<j>/` groups (about 1.4 GB per 20 min).
  `optical.tracking.io.read_markers_3d` reads both forms.
- With `tracker.ct_tip_calibration` set (default `software/optical/etc/ct_tip_calibration.json`)
  `bodies/CT` is the pointer tip pose. `null` keeps the body origin of [`opt01` §3](01_marker_setup.md#3-define-the-rigid-body-frames).

### 3.2 Multimodal `session.h5` `/optical/` (jtsmm record)

`jtsmm record --optical-track` writes the same three bodies on the master clock into `/optical`
of `session.h5`, under the JTS-MM names (`OpticalTrackBridge` in
`software/jtsmm/jtsmm/capture/optical_bridge.py`). `pose_mta` is `MP`, `pose_cra` is `HP` and
`pose_ct` is `CT`, the tip with a tip calibration. The group `quality/` holds `n_tags`,
`n_cameras` and `reprojection_rms` per body, `corners/` the detected tags with the camera model
used. `/meta` carries `optical_tracking = "true"`, `optical_pose_method` and `ct_tip_*`. The
full layout of the group is in [`s02` §8.1](../software/s02_data_pipeline.md#81-top-level-layout).

There is one row per processed frame pair. A body without a valid pose is a NaN pose in that
row. A pair that was dropped before tracking has no row, and with `session.optical_track_hz`
set only every n-th pair is tracked, so the row index is not the frame index. The time stamp
is. With triangulation the `reprojection_rms` column holds the Kabsch residual in mm, as
`rms_kind` says. `/optical/corners` keeps all detected tags with the camera model used, so the
poses can be recomputed offline. The field list and the integrity budgets are in
[`s02` §8.5](../software/s02_data_pipeline.md#85-optical-validity-live--jtsmm-integrity).

### 3.3 Live rejection (same tracker for standalone and multimodal)

Per frame in `ArucoJawTracker.process_frame` (`optical/tracking/tracker.py`):

1. The gates of §1.3 (PnP) or §2 (triangulation) drop tags, corners or bodies.
2. A pose is kept only if it is valid and a rigid SE(3) transform (`is_rigid_se3` checks for a
   rotation in SO(3) and the last row `[0, 0, 0, 1]`). Otherwise the body gets a NaN pose.
3. The quality (`n_tags`, `n_cameras`, RMS) is stored even when the pose is NaN.

If the tracker raises an exception, `OpticalTrackBridge` still stores a row with NaN poses and
empty quality, so the optical stream does not stall.

### 3.4 Post-session checks

```bash
jtsmm integrity check --strict SESSION.h5
python -m jtsmm.tools.eval_optical_session SESSION.h5 --no-show --strict
```

`jtsmm integrity check` checks all streams, `/optical` included. With `--strict` warnings
count as failures (exit 1). `eval_optical_session --strict` applies the optical checks alone,
plots the result and exits with 2 on errors or warnings. The phase checks (`MP` and `CT` seen
in the `mand_*` holds, `HP` and `CT` in the `max_*` holds, `HP` and `MP` in the motion tasks)
run here, not during the take.

## 4. Coordinate systems and transforms

Which frames the pipeline uses and where each transform is defined or stored.

### 4.1 Frames in the pipeline

| Frame | Meaning | Definition |
|-------|---------|------------|
| Tag | plane of one ArUco tag, $z$ out of the tag | OpenCV corner order, [`opt01` §3](01_marker_setup.md#3-define-the-rigid-body-frames) |
| Body (`HP`, `MP`, `CT`) | frame of the head array, jaw array or pointer | set by `markers.mounts_T_body_tag` |
| Camera | OpenCV camera frame, $z$ forward, $y$ down | per `cam0`, `cam1` |
| World | shared frame of a session | camera `cam0` (one or two cameras) |
| Anatomical | maxillary and mandibular frames from the digitized landmarks | built in the analysis, not by the tracker |

${}^{A}T_{B}$ is the pose of frame B in frame A and maps a point from B to A,
$p_A = {}^{A}T_{B}\,p_B$ (code names such as `T_world_cam`, `T_cam_body`, notation as in
[`an02`](../analysis/an02_frames_and_kinematics.md)).

### 4.2 Transform chain (optical tracker, per frame)

| Transform | How it is obtained | Stored in |
|-----------|-------------------|-----------|
| ${}^{\text{body}}T_{\text{tag}}$ | CAD of the array | `optical.yaml`, `markers.mounts_T_body_tag` |
| ${}^{\text{world}}T_{\text{cam}}$ | extrinsic calibration | bundle `cameras/<id>/extrinsics/T_world_cam`, copy in `/optical/corners/calibration` |
| pointer tip in the `CT` frame | pivot calibration, `jtsmm ct-calibrate` | `software/optical/etc/ct_tip_calibration.json` (`tip_body_mm`) |
| ${}^{\text{world}}T_{\text{body}}$ | §1 or §2, one fused pose per body | `bodies/<body>/pose_4x4` or `/optical/pose_*` |

No per-tag pose ${}^{\text{cam}}T_{\text{tag}}$ is formed, because both methods work on
the corners of all tags of a body. Only the fused pose per body is stored. The generated JTS
config holds the frame intervals of the phases and the `model_points` for JTS.

### 4.3 Transforms used downstream (not in the tracking files)

The studies are analysed with `biomech`
([`an02` §1](../analysis/an02_frames_and_kinematics.md#1-pose-chain-kinematicspose_chainpybuild-kinematicsse3py)).
It reads `/optical`, digitizes the landmarks from the pointer tip and computes the jaw in the
maxillary frame,
${}^{\text{Max}}T_{\text{MP}}(t) = {}^{\text{Max}}T_{\text{HP}}\,{}^{\text{world}}T_{\text{HP}}(t)^{-1}\,{}^{\text{world}}T_{\text{MP}}(t)$.
The world frame cancels in this product.

The JTS package ([`opt04`](04_migration_from_qualisys.md)) reads either output layout and
applies its own chain. `compute_relative_transform` gives ${}^{\text{HP}}T_{\text{MP}}(t)$,
`perform_calibration` the landmark frames from the pointer intervals of the generated JTS
config, and `register_to_model_coordinates` the registration to a dental model from
`coordinate_transform.model_points`.

## 5. Implementation in `software/optical/optical/tracking/` (code) and `data/optical/` (artifacts)

- `aruco.py`: tag detection (IDs and corners)
- `pose.py`: SE(3) helpers, tag corner model, pose fusion
- `pose_estimation.py`: Approach A
- `triangulation.py`: Approach B
- `tracker.py`: `ArucoJawTracker`, the per-frame pipeline
- `io.py`: standalone HDF5 write and read
- `experiment.py`: experiment plan, landmark phases, JTS config builder
- `run.py`: live capture of `optical track`
- `mount_fit.py`, `pivot.py`: tag mounting check and pointer tip offset

### 5.1 Live capture workflow (`run.py`)

`optical track` is the standalone tool for bench experiments. Recordings with sEMG and IMUs use
`jtsmm record --optical-track`, which runs the same tracker and phases
([`s02`](../software/s02_data_pipeline.md), [`s03`](../software/s03_camera_pipeline.md)).

1. The motion phases come from `experiment:` in `optical.yaml`, from `--experiment-plan`, or
   are typed in.
2. Eight landmark phases come before the first motion phase, `mand_point_1` to `3`,
   `max_point_1` to `3`, `tmj_left` and `tmj_right`. In each jaw point 1 is the central incisor,
   point 2 the participant's left second molar and point 3 the right one. The `tmj_*` phases
   are the skin-palpated condyles. The prompt shows what to touch (`LANDMARK_HINTS` in
   `experiment.py`). `experiment.no_landmark_calibration: true` skips them. The shipped
   `optical.yaml` is set up this way for a bench experiment.
3. SPACE starts and stops each phase. Frames are written only inside a phase, so `frame_idx`
   runs on without gaps across the recorded intervals.
4. The tracker uses the `lores` Y stream with scaled intrinsics, arms the HAT trigger, and
   stamps each frame pair with the `t_master_us` of its `TRIGGER_EVENT`.
5. The tool writes `<experiment>.h5` and `<experiment>_jts_config.json` to
   `data/optical/tracking/` (or `--output`). With `--persist-frames` they go to a recording
   folder under `paths.recordings_dir` together with the frames and copies of the bundle and of
   `optical.yaml`.

The sEMG MVC is a separate take (`jtsmm record --mvc`). `optical track` records no sEMG.

### 5.2 Remaining gaps / related entry points

- The landmark holds are not checked for visibility during the take. The post-session checks
  of §3.4 flag them.
- `optical replay` re-runs the tracker on saved frames. `optical eval` and
  `optical eval-quality` measure tag size against image resolution ([`opt01` §1](01_marker_setup.md#1-dictionary-and-tag-size)).
- `jtsmm record --use-experiment-plan` walks the motion and landmark phases and writes a JTS
  config next to `session.h5` (`session.write_jts_config`). MVC takes have no `/optical` rows.

## See also

[`opt01` tags and arrays](01_marker_setup.md),
[`opt02` calibration and frames](02_calibration_and_frames.md),
[`opt04` Qualisys and JTS](04_migration_from_qualisys.md),
[`s02` data pipeline](../software/s02_data_pipeline.md),
[`an02` frames and kinematics](../analysis/an02_frames_and_kinematics.md),
[`op03` troubleshooting](../operations/op03_troubleshooting.md).

<!-- docs-reviewed: 2026-12-17 -->
