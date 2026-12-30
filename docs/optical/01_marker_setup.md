<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# opt01 — ArUco tags and marker arrays

The cameras follow the head and the jaw by printed square tags (ArUco tags). This page tells which
tags the system uses, where they sit, and how the pose of a tag becomes the pose of the part that
carries it. Read it before you print or change an array.

An ArUco tag is a black square with a pattern of black and white cells. The pattern is its number, so
the software knows which tag it sees. The four corners of the square can be located very precisely, and
their size is known. That is enough to compute where the tag is.

## At a glance

| Body | Name in the files | Tags | Distance of the tag centres |
|------|------|------|------|
| Head array | `HP` | 1 and 8 | 81.0 mm |
| Jaw array | `MP` | 13 and 17 | 40.0 mm |
| Pointer | `CT` | 20 and 22, each turned by 66.8° in its plane | 84.23 mm |
| Bench array for the trueness test | `eval_array` | 35 and 41 | 59.90 mm (measured) |

All tags come from the dictionary `DICT_4X4_50` and are 30 mm wide. They are printed into the arrays in
black and white filament. The values are set in [`optical.yaml`](../../software/optical/etc/optical.yaml)
under `markers:`.

## 1. Dictionary and tag size

The dictionary `DICT_4X4_50` has 4 × 4 data cells and 50 numbers. With its black border a tag is six
cells wide.

**Size.** The tag size is the edge of the outer black square, and it must match the print. With one
camera it sets the scale. A tag that is 1 % larger than configured then makes every distance 1 % too
short. With two cameras the scale comes from the camera calibration, and a wrong tag size makes the fit
of the array worse. There is one `tag_size_mm` for all tags.

**Resolution.** The tracker works on images of 728 × 544 pixels. At the working distance of about
600 mm a tag is about 30 pixels wide, so one cell has about 5 pixels. The corners are refined to
fractions of a pixel. In lab tests 30 mm tags stayed reliable at this resolution. At a quarter of the
camera resolution they were marginal.

To test other sizes or resolutions, use `optical eval` (live) or `optical eval-quality` (recorded
frames).

### Paper tags instead of printed ones

Paper tags work when you have no two-colour printer.

1. Create the images, one PNG per tag.

   ```bash
   optical markers --out-dir markers_out --ids 1 --ids 8 --ids 13 --ids 17 --ids 20 --ids 22
   ```

2. Place them in a document so that the black square is 30 mm wide, and print it at 100 % scale on
   matte paper.
3. Measure the black square with a calliper. It must be 30 mm wide.
4. Cut the tags out with a white margin and glue them flat into their seats ([`h00`](../hardware/h00_build_guide.md)).

Bent tags, glare and shiny parts next to a tag break the detection.

## 2. Assign IDs to the bodies

The number of a tag decides to which body it belongs.

| Body | Range in `markers.id_ranges` |
|------|------|
| `HP` | 0 to 9 |
| `MP` | 10 to 19 |
| `CT` | 20 to 29 |
| `eval_array` | 35 to 41 |

A tag counts only when it also has an entry in `markers.mounts_T_body_tag`, which states where it sits on
the body. Other tags in the range are ignored. The loader rejects overlapping ranges and mounts outside a
range. `markers.rigid_bodies` is a list for the reader and has no effect.

## 3. Define the rigid-body frames

A frame is an origin with three axes. The pose of one frame in another says how the part is placed and
turned.

| Frame | Definition |
|-------|------------|
| Tag | origin in the centre, $x$ to the right, $y$ up, $z$ out of the tag towards the viewer |
| `HP`, `MP` | origin midway between the two tag centres, axes parallel to the tags, $x$ along the line through the centres |
| `CT` | origin 8.38 mm beside the line through the tag centres, tags turned by ±66.8° |
| Camera | $z$ forward, $x$ right, $y$ down in the image |
| World | camera `cam0` ([`opt02`](02_calibration_and_frames.md)) |

With tag size $s$ the corners lie at $(\pm s/2, \pm s/2, 0)$ in the tag frame. Their order is top left, top
right, bottom right, bottom left.

The pose of a body follows from three known steps, from the world to the camera, to the tag and to the
body.

```math
{}^{\text{world}}T_{\text{body}} =
{}^{\text{world}}T_{\text{cam}}
\; {}^{\text{cam}}T_{\text{tag}}
\; ({}^{\text{body}}T_{\text{tag}})^{-1}
```

Here ${}^{A}T_{B}$ is the pose of frame B in frame A. The first factor comes from the camera
calibration, the second from the image and the third from the configuration (`mounts_T_body_tag`, in mm).
[`opt03`](03_pose_estimation_and_output.md) explains how the tracker solves this for all tags at once.

With a tip calibration the stored pointer pose is that of its tip
([`opt03` §3.1](03_pose_estimation_and_output.md#31-tracking-session-hdf5-layout)).

## 4. How many tags per array?

Two. A single small tag looks almost the same when it is tilted a little towards or away from the camera,
so the computed pose can jump between two solutions
([`opt03` §1.4](03_pose_estimation_and_output.md#14-fuse-multiple-tags-robustness)). A second tag removes
most of this ambiguity. With two cameras it also gives eight corners in space instead of four.

## 5. How to get the tag-to-body transforms

For the arrays of this repository nothing is needed. The values come from the CAD files and agree with
the print files to 0.01 mm and 0.1°
([`h11` §4](../hardware/h11_mechanical_parts.md#4-print-geometry-against-the-configuration)).

For an array of your own, take position and direction of each tag seat from the CAD and enter them in
`markers.mounts_T_body_tag`. A square tag fits its seat in eight ways, and the CAD does not tell which one
you used. With a wrong choice the fit residual rises to about the size of a tag. Then find the right one:

- **Pointer.** Run `jtsmm ct-calibrate`. It tries all eight ways per tag and prints the lines for
  `optical.yaml`.
- **Head and jaw array.** Call `fit_body_mount_corrections` from Python on triangulated tag corners.
  There is no command for it.

## Where it is in the code

| Step | File in `software/optical/optical/` |
|------|------|
| Tag ranges and mounts, checks | `markers/config.py` |
| Tag corners in the tag frame | `tracking/pose.py` |
| Test of the eight mounting ways | `tracking/mount_fit.py` |

## See also

[`opt02` calibration and frames](02_calibration_and_frames.md),
[`opt03` pose estimation](03_pose_estimation_and_output.md),
[`h11` mechanical parts](../hardware/h11_mechanical_parts.md),
[`h01` cameras](../hardware/h01_camera_subsystem.md),
[`hardware/markers/`](../../hardware/markers/).

<!-- docs-reviewed: 2026-12-30 -->
