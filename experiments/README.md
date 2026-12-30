<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# Experiments

This folder says what was analysed for each paper, and holds the checks of the recording system. It contains
configurations, analysis plans and results, but no analysis code. The code is in
[`software/`](../software/README.md).

## Paper studies

| Folder | Paper | Data |
|---|---|---|
| [`dataset_study/`](dataset_study/README.md) | requirements paper (JNER), camera-free paper (ICORR 2027) | 13 adults with jaw motion, sEMG and IMU |
| [`jtsmm_validation/`](jtsmm_validation/README.md) | systems paper (IEEE Sensors Journal) | 2 participants with JTS-MM, Qualisys and Delsys at once |

Each study was planned before any outcome was computed. The plan is frozen, and every later change is a row in
the `change_log.md` of the study. Each paper is made from one frozen snapshot of the processed data, whose
name is in the file `paper_*.yaml`.

### What you can do with the repository alone

| Goal | How |
|---|---|
| Check the published figures and tables | compare them with the data in `supplementary_results/` of each study |
| Try the whole analysis | `biomech synth --out /tmp/jtsmm_synth` writes a synthetic study with known truth and runs every stage |
| Repeat the analysis of the papers | needs the recordings, which are not in the repository ([data availability](../docs/analysis/README.md#data-availability)) |

With the recordings, follow the README of the study. The full way from the data to a paper figure is in
[`docs/analysis/README.md`](../docs/analysis/README.md#11-from-the-data-to-a-paper-figure).

## System checks

Smaller tests of the recording system, each with its own script and README. The papers use the reviewed versions
of these methods in `biomech`. The folders are kept as they were.

| Folder | Question |
|---|---|
| [`pnp_vs_triangulation/`](system_checks/pnp_vs_triangulation/README.md) | How exact are the tag positions with one and with two cameras? |
| [`marker_size_tradeoff/`](system_checks/marker_size_tradeoff/README.md) | How large must a tag be at each distance? |
| [`pivot_calibration_repeatability/`](system_checks/pivot_calibration_repeatability/README.md) | How repeatable is the pointer tip? |
| [`imu_optical_handeye/`](system_checks/imu_optical_handeye/README.md) | How repeatable is the measured mounting of the IMUs? |
| [`trigger_frame_association/`](system_checks/trigger_frame_association/README.md) | Is each camera frame assigned to the right trigger? |
| [`timing_residuals/`](system_checks/timing_residuals/README.md) | How exact are the camera times? |
| [`emg_properties/`](system_checks/emg_properties/README.md) | How strong is the sEMG against the noise? |
| [`motion_trajectories/`](system_checks/motion_trajectories/README.md) | How large and how repeatable are the movements? |
| [`inter_subject_variability/`](system_checks/inter_subject_variability/README.md) | Where in a cycle do people differ? |
| [`imu_only_motion_quality/`](system_checks/imu_only_motion_quality/README.md) | How far do the IMUs get without cameras? |

[`data/`](data/README.md) holds quick checks and figures per participant.

## Running an evaluation script

These rules hold for the scripts in `trigger_frame_association/`, `timing_residuals/` and the four sEMG and motion
folders. You need the recordings and a Python environment with `jtsmm` and `biomech`. On the Pi,
`scripts/install_pi.sh` sets it up.

```bash
python experiments/system_checks/emg_properties/eval_emg_properties.py --subject s03 --out-dir /tmp/emg
```

| Option | Meaning |
|---|---|
| `--data-dir` | folder of the sessions. Without it `$JTSMM_DATA_DIR`, `<repo>/data/pilot_study/jtsmm_data` and `~/jtsmm_data` are searched in this order |
| `--subject` | exact names, separated by commas. `s1` does not match `s10` |
| `--out-dir` | output folder. Without it `<results root>/<study>/results` |

The results root is `$BIOMECH_RESULTS_DIR`, else `~/experiments`. `<study>` is the older folder name with a number,
for example `5_4_1_emg_properties`. Every run writes `derived/provenance.json` with the git commit, the package
versions, the arguments and the takes.

## See also

[Repository overview](../README.md), [methods](../docs/analysis/README.md),
[`software/biomech/`](../software/biomech/README.md).

<!-- docs-reviewed: 2026-12-30 -->
