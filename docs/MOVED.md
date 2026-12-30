<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# Moved paths

Version 1.1.0 gave several folders descriptive names. The papers and their additional files
that cite version 1.0.2 or earlier name the old paths. Those versions stay unchanged in their
Zenodo archives. On GitHub, look up an old path in the table below and replace its start with
the new path. The rest of the path is the same.

A path that ends with `/` is a folder and stands for everything below it.

## Old path and new path

| Old path (1.0.2 and earlier) | New path (1.1.0 and later) |
|---|---|
| `experiments/icorr2027/` | `experiments/dataset_study/` |
| `experiments/5_1_1_pnp_vs_triangulation/` | `experiments/system_checks/pnp_vs_triangulation/` |
| `experiments/5_1_2_marker_size_tradeoff/` | `experiments/system_checks/marker_size_tradeoff/` |
| `experiments/5_2_1_pivot_calibration_repeatability/` | `experiments/system_checks/pivot_calibration_repeatability/` |
| `experiments/5_2_2_imu_optical_handeye/` | `experiments/system_checks/imu_optical_handeye/` |
| `experiments/5_3_1_trigger_frame_assoc_stats/` | `experiments/system_checks/trigger_frame_association/` |
| `experiments/5_3_2_timing_residuals/` | `experiments/system_checks/timing_residuals/` |
| `experiments/5_4_1_emg_properties/` | `experiments/system_checks/emg_properties/` |
| `experiments/5_4_2_motion_trajectory_analysis/` | `experiments/system_checks/motion_trajectories/` |
| `experiments/5_4_3_inter_subject_variability/` | `experiments/system_checks/inter_subject_variability/` |
| `experiments/5_4_4_imu_only_motion_quality/` | `experiments/system_checks/imu_only_motion_quality/` |
| `aruco_markers/` | `hardware/markers/` |
| `tests/test_docs_links.py` | `docs/tests/test_docs_links.py` |

The study identifier `icorr2027` stays in the configuration and in the names of the result
stores. It names the dataset study of the JNER and ICORR papers.

## Paths in another repository

Version 1.1.0 no longer carries a copy of JTS, the analysis package of the first-generation
system. JTS-MM installs the released package instead (the `jts` extra of
`software/jtsmm`). The parts of the first-generation system that the parts table lists are
copied to `hardware/mechanical/legacy/`.

| Old path (1.0.2 and earlier) | Where it is now |
|---|---|
| `software/jaw_tracking/` | the package JTS at [github.com/paulotto/jaw_tracking_system](https://github.com/paulotto/jaw_tracking_system), on PyPI as `jaw-tracking-system` (version 1.2.0 or newer) |
| `LICENSES/CC-BY-NC-SA-4.0.txt` | the licence of JTS, which only the JTS copy used, at [github.com/paulotto/jaw_tracking_system/blob/v1.2.0/LICENSE](https://github.com/paulotto/jaw_tracking_system/blob/v1.2.0/LICENSE) |

## Removed paths

No path of version 1.0.2 was removed without a new place.

Version 1.1.1 removes seven files of version 1.1.0. The supplementary results follow the
supplement of the systems paper, and the supplement of 11 Dec 2026 no longer holds these items.

| Old path (1.1.0) | Why it was removed |
|---|---|
| `experiments/jtsmm_validation/supplementary_results/valCamerafree.pdf` | the systems paper no longer contains the camera-free item; the camera-free results of the data-set study stay in `experiments/dataset_study/supplementary_results/tabCameraFree.pdf` |
| `experiments/jtsmm_validation/supplementary_results/valCamerafree.csv` | the values of `valCamerafree.pdf` |
| `experiments/jtsmm_validation/supplementary_results/valFrameIntervals.pdf` | the systems paper no longer contains the frame-interval figure |
| `experiments/jtsmm_validation/supplementary_results/valFrameIntervals.csv` | the values of `valFrameIntervals.pdf` |
| `experiments/jtsmm_validation/supplementary_results/valHinge.pdf` | the systems paper no longer contains the hinge comparison |
| `experiments/jtsmm_validation/supplementary_results/valHinge.csv` | the values of `valHinge.pdf` |
| `experiments/jtsmm_validation/supplementary_results/valMotionAgreement.csv.zip` | replaced by `valMotionAgreement.csv` in the same folder (the figure of 11 Dec 2026 fits in a CSV of 85 lines, so it needs no archive) |

Two files that the main branch carried between versions 1.0.2 and 1.1.0, and that no tagged
version holds, are no longer part of the repository.

| Old path | Why it was removed |
|---|---|
| `experiments/jtsmm_validation/supplementary_results/valFusionSmoothingOpenCloseTotal.pdf` | the figure repeated panel (c) of `valFusionSmoothingOpenClose.pdf` in the same folder |
| `experiments/jtsmm_validation/supplementary_results/valFusionSmoothingOpenCloseTotal.csv` | its values are the rows of panel (c) in `valFusionSmoothingOpenClose.csv` in the same folder |

The revision of the documentation after version 1.1.1 removes two working notes of version
1.1.1.

| Old path (1.1.1) | Why it was removed |
|---|---|
| `docs/analysis/an14_r6_rename_list.md` | the list of every phrase changed in the wording pass of the systems study (change log VD33). The rule it applied is in [`an14`](analysis/an14_system_validation.md) under VD33 |
| `docs/analysis/j33_b10_exact_bca.md` | the audit note of the switch to the exact bootstrap interval of a median (change log D40). The method is in [`an07`](analysis/an07_statistics.md) §1.2, and `scripts/audit_recompute/j33_b10_exact_bca.py` repeats the comparison |
