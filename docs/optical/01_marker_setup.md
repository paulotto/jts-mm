<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# opt01 — ArUco tags and marker arrays

Which ArUco tags the system uses, where they sit on the head array, the jaw array and the
pointer, and how a detected tag becomes the pose of its array. Read it before you print or
redesign an array or change the `markers:` section of
[`optical.yaml`](../../software/optical/etc/optical.yaml).

## At a glance

| Item | As built (both studies) | Key in `optical.yaml` |
|------|-------------------------|-----------------------|
| Dictionary | ArUco `DICT_4X4_50` | `markers.detector.dictionary` |
| Tag size | 30 mm, the outer black square | `markers.detector.tag_size_mm` |
| Corner refinement | sub-pixel, half window 3 px | `markers.detector.corner_refinement`, `corner_refine_win_px` |
| Head array (`HP`) | IDs 1 and 8, centres 81.0 mm apart | `markers.mounts_T_body_tag` |
| Jaw array (`MP`) | IDs 13 and 17, centres 40.0 mm apart | same |
| Pointer (`CT`) | IDs 20 and 22, centres 84.23 mm apart, each turned 66.8° in its plane | same |
| Trueness array (`eval_array`, bench only) | IDs 35 and 41, centres 59.90 mm apart (measured) | same |
| Making the tags | printed into the arrays in black and white filament as part of the 3-D print | none |

The names `HP`, `MP` and `CT` come from the first-generation JTS and are the head array, the
jaw array and the pointer of the [naming table](../README.md#naming-and-the-hardware-stack).
The print geometry of the arrays is checked against these values in
[`h11` §4](../hardware/h11_mechanical_parts.md#4-print-geometry-against-the-configuration).

## 1. Dictionary and tag size

`DICT_4X4_50` has 4 × 4 data cells and 50 IDs. With its black border a tag is six cells wide.
On the half-resolution `lores` stream (728 × 544 pixels) that the tracker sees, a 30 mm tag
spans about 30 pixels at the working distance of about 600 mm (§4), so one cell is about
5 pixels. The sub-pixel corner search keeps its
half window below one cell. The design notes started from 25 mm tags. The arrays were drawn
for 30 mm.

The tag size is the edge of the outer black square. It sets the metric scale of the pose
from one camera (PnP) and the model points of the triangulation fit, so it must match the
print. `optical calibrate` copies dictionary and size into the calibration bundle
(`fiducials/`, [`opt02` §1.3](02_calibration_and_frames.md#13-versioned-bundle-file)).

Paper tags work as well. Print them with `optical markers --ids 13 --ids 17` (all IDs of the
configured ranges without `--ids`) at exactly 30 mm on matte stock, and glue them flat into the
tag seats ([`h00`](../hardware/h00_build_guide.md)). Glare, reflective parts next to a tag and
bent tags break the detection. The code has one `tag_size_mm` for all tags.

To weigh tag size against image resolution, `optical eval` measures live and
`optical eval-quality` degrades recorded frames step by step (`eval:` and `eval_quality:` in
`optical.yaml`). Lab measurements with 30 mm tags remained reliable down to about VGA or half
resolution. Quarter resolution is marginal.

## 2. Assign IDs to the bodies

A detected ID belongs to the body whose range in `markers.id_ranges` contains it, `HP` 0 to 9,
`MP` 10 to 19, `CT` 20 to 29 and `eval_array` 35 to 41. A tag counts only if it also has a
mount in `markers.mounts_T_body_tag`. Other IDs in a range
are ignored, and so is a second detection of the same ID in one image. The loader rejects
overlapping ranges and a mount outside every range (`validate_marker_config` in
`optical/markers/config.py`). `markers.rigid_bodies` lists the IDs for the reader. The code
does not read it.

## 3. Define the rigid-body frames

- **Tag frame.** Corners at $(-\frac{s}{2}, +\frac{s}{2}, 0)$, $(+\frac{s}{2}, +\frac{s}{2}, 0)$,
  $(+\frac{s}{2}, -\frac{s}{2}, 0)$, $(-\frac{s}{2}, -\frac{s}{2}, 0)$ for the OpenCV corner
  order 0 to 3 (top left, top right, bottom right, bottom left). $s$ is the tag size. $x$
  points right, $y$ up, $z$ out of the tag towards the viewer (`tag_object_points` in
  `optical/tracking/pose.py`).
- **Body frame** (`HP`, `MP`, `CT`). Set by the mounts. On the head and jaw arrays both tags
  lie in the plane $z = 0$ with unrotated axes, and the origin is the midpoint between the two
  tag centres, $x$ along the line through them. The pointer's two tags are turned by ±66.8°
  and the origin lies 8.38 mm off the line through their centres. With a tip calibration the
  stored pointer pose is the tip ([`opt03` §3.1](03_pose_estimation_and_output.md#31-tracking-session-hdf5-layout)).
- **Camera frame.** OpenCV convention, $z$ forward, $x$ right, $y$ down in the image.
- **World frame.** Camera `cam0` ([`opt02`](02_calibration_and_frames.md)).

The pose of a body follows from

$$
{}^{\text{world}}T_{\text{body}} =
{}^{\text{world}}T_{\text{cam}}
\; {}^{\text{cam}}T_{\text{tag}}
\; {}^{\text{tag}}T_{\text{body}},
\qquad {}^{\text{tag}}T_{\text{body}} = ({}^{\text{body}}T_{\text{tag}})^{-1},
$$

with ${}^{\text{body}}T_{\text{tag}}$ from `mounts_T_body_tag` (mm). How the tracker
evaluates it is in [`opt03`](03_pose_estimation_and_output.md).

## 4. How many tags per array?

Two per body. A single 30 mm tag at about 600 mm has two PnP solutions with nearly the same
error, the planar flip ([`opt03` §1.4](03_pose_estimation_and_output.md#14-fuse-multiple-tags-robustness)).
Two tags in one solve remove most of that ambiguity, and with two cameras they give eight
triangulated corners for the rigid fit. The design notes recommended three tags per array.

## 5. How to get the tag-to-body transforms

The mounts come from the CAD of the arrays. [`h11` §4](../hardware/h11_mechanical_parts.md#4-print-geometry-against-the-configuration)
compares them with the STLs. They agree to 0.01 mm and 0.1°.

A square tag fits its seat in eight ways (four turns about its normal, normal in or out). CAD
fixes the seat, not which of the eight the tag ended up in. A wrong choice keeps the tag size
right but raises the rigid-fit residual to about one tag edge. The library function
`fit_body_mount_corrections` in `optical.tracking.mount_fit` tries all eight per tag on the
triangulated corners of one body and returns the corrected transforms. Their `yaml_snippet()`
is ready to paste into `optical.yaml`. It has no command of its own. `jtsmm ct-calibrate` runs
it for the pointer and prints the result. For the head and jaw arrays it has to be called from
Python on triangulated corners (`triangulate_tag_corners` in `optical.tracking.triangulation`).

## See also

[`opt02` calibration and frames](02_calibration_and_frames.md),
[`opt03` pose estimation and output](03_pose_estimation_and_output.md),
[`h11` mechanical parts](../hardware/h11_mechanical_parts.md),
[`h01` cameras](../hardware/h01_camera_subsystem.md),
[`hardware/markers/`](../../hardware/markers/).

<!-- docs-reviewed: 2026-12-17 -->
