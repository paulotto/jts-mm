<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-FileCopyrightText: 2026 David Stebich
SPDX-License-Identifier: CC-BY-4.0
-->

# s03 — Camera pipeline

Two triggered cameras track the head, the jaw and the pointer by printed tags. This page explains
how a recording turns their images into poses in `session.h5`, and what to do when poses are
missing. Tags, calibration and the pose method in detail are in the optical pages
([`opt01`](../optical/01_marker_setup.md) to [`opt03`](../optical/03_pose_estimation_and_output.md)).

## At a glance

| Item | As recorded |
|---|---|
| Cameras | two IMX296 global-shutter modules, 1456 × 1088 |
| Trigger | 40 Hz from the HAT, 12 ms exposure, automatic exposure and white balance off |
| Images for tracking | half size, 728 × 544, brightness only |
| Tags | ArUco `DICT_4X4_50`, 30 mm, two per body |
| World frame | camera `cam0`, expected distance to `cam1` 450 mm |
| Output | `/optical` (poses) and `/cameras` (frame times) in `session.h5` |
| Stored images | small preview JPEGs only |

## 1. From image to pose

Tracking runs next to the recording, so a slow detection never delays the capture.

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

1. **Capture.** Each camera delivers a full image, used only for its time stamp, and a half-size
   image for the tracking.
2. **Time.** Each frame is paired with the trigger pulse that exposed it
   ([`s06`](s06_time_synchronization.md) §4.1).
3. **Pairs.** Images of both cameras form a pair when their time stamps differ by less than half a
   frame period. A single image is never triangulated.
4. **Tracking.** A separate thread finds the tags and computes the poses. When it falls behind, it
   drops pairs and counts them in `queue_dropped`.
5. **Writing.** Each tracked pair gives one row in `/optical`.

Tracking uses the half-size image because full images lowered the camera rate. Test a new size with
`optical eval-quality` before you record with it.

## 2. Tags and bodies

Three bodies carry two tags each. The settings are in
[`optical.yaml`](../../software/optical/etc/optical.yaml), which `session.optical_config` selects.

| Body | Name in `optical.yaml` | Tag IDs | Name in `session.h5` |
|---|---|---|---|
| head array | `HP` | 1, 8 | `pose_cra` |
| jaw array | `MP` | 13, 17 | `pose_mta` |
| pointer | `CT` | 20, 22 | `pose_ct` |

> [!NOTE]
> The key `host.cameras.marker_detector` in `jtsmm.yaml` has no effect. It accepts only the old
> value `apriltag`, but the tags are ArUco.

## 3. Pose estimation

**Question.** Where is an array in space, and how is it turned, when all we have are the corners of
its tags in two images?

**Idea with two cameras.** Each image tells only the direction to a corner, not its distance. Two
cameras at known places give two directions, and the corner lies where they meet (triangulation).
This yields eight points in space for the two tags of an array. The shape of the array is known, so
the pose is the rotation and shift that puts the known shape onto the measured points. The
least-squares solution is the Kabsch method:

```math
\min_{R,\,t} \sum_i \bigl\lVert p_i - (R\,m_i + t) \bigr\rVert^2
```

$m_i$ is corner $i$ on the array, $p_i$ the measured point, $R$ the rotation and $t$ the position of
the array. The remaining distance is the fit residual. A large residual means that a corner was wrong.

**With one camera.** The distance follows from the apparent size and distortion of the tag, because its
true size is known (perspective-n-point, PnP). Small errors of a corner then change the distance and
the tilt much more, so this is only the fallback.

The number of active cameras selects the method. All study recordings used both.

| Cameras | Method | What is rejected |
|---|---|---|
| two | triangulation, then a rigid fit per body | corner views above 2 px error, poses above 5 mm residual |
| one | PnP per body | the worst tag above 8 px error |

The full derivation is in [`opt03`](../optical/03_pose_estimation_and_output.md).

- An invalid pose is stored as NaN, so every tracked pair keeps its row.
- `/optical/quality` holds the number of tags and cameras and the fit residual. With two cameras
  the residual is in mm.
- `/optical/corners` holds the tag corners in pixels and the camera model, so poses can be computed
  again later.
- The pointer pose is given at its tip when a tip calibration is loaded
  (`session.ct_tip_calibration`).

## 4. Calibration files

Tracking needs one calibration file per camera setup. `optical calibrate` writes it from images of
a ChArUco board with 7 × 5 squares of 37.51 mm
([`cv01`](../calibration_validation/cv01_camera_calibration.md)). It holds the lens model and the
position of each camera.

The recordings used
`data/optical/calibrations/rig_pi5_lab_v1/calibration_bundle_2cams.h5`. The world frame of the
cameras is not anatomical. The analysis builds the maxillary frame from the digitized landmarks
([`an02`](../analysis/an02_frames_and_kinematics.md)).

## 5. Failure modes

| Symptom | Likely cause | What to do |
|---|---|---|
| NaN poses of a body | tags hidden, blurred or seen by one camera | keep both tags in view of both cameras |
| many pairs in `queue_dropped` | tracking slower than the trigger | set `session.optical_track_hz`, check the CPU load |
| poses late or early by whole frames | wrong frame-to-trigger pairing | [`s06`](s06_time_synchronization.md) §4.4, [`op03`](../operations/op03_troubleshooting.md) |
| blur or glare | light or tag placement | diffuse light, larger tags |

The exposure is set by the pulse width of the trigger. The light is diffuse visible light, without
infrared lamps.

## 6. Commands

| Command | Purpose |
|---|---|
| `jtsmm record` | recording with tracking, on by default |
| `jtsmm integrity check --strict SESSION.h5` | checks of all streams, with the share of valid poses |
| `python -m jtsmm.tools.eval_optical_session SESSION.h5 --strict` | report on the poses with a plot |
| `jtsmm view` | live view in the browser |
| `optical calibrate` | camera calibration |
| `optical track` | tracking alone, with its own output file. The HAT gives the trigger, only `--backend v4l2` runs without it |
| `optical replay --frames DIR` | tracking of images saved by `optical track` |
| `optical eval`, `optical eval-quality` | studies of tag size and image quality |
| `optical markers` | printable tags and boards |

A `jtsmm record` session stores no images, so its tags cannot be detected again later.

## Where it is in the code

| Step | File |
|---|---|
| capture | [`capture_cam.py`](../../software/jtsmm/jtsmm/capture/capture_cam.py) |
| pairs and tracking thread | [`optical_bridge.py`](../../software/jtsmm/jtsmm/capture/optical_bridge.py) |
| tag detection and pose | [`software/optical/optical/tracking/`](../../software/optical/optical/tracking/) |

## See also

[Theory](../05_theory.md),
[`opt01` marker setup](../optical/01_marker_setup.md),
[`opt02` calibration and frames](../optical/02_calibration_and_frames.md),
[`opt03` pose estimation and output](../optical/03_pose_estimation_and_output.md),
[`s06` time synchronization](s06_time_synchronization.md).

<!-- docs-reviewed: 2026-12-30 -->
