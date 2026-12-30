<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# Experiments

Study configurations, analysis plans and paper sets, and the checks of the recording system.
The analysis code lives in the packages ([`software/`](../software/README.md)). A study folder
only says what to run on which sessions and which results each paper shows.

## Paper studies

| Folder | Papers | What it holds | Reproduce |
|---|---|---|---|
| [`dataset_study/`](dataset_study/README.md) | requirements paper (JNER) and camera-free paper (ICORR 2027) | 13 adults with synchronized kinematics, sEMG and IMU data. Frozen plan, change log, paper sets `paper_dataset.yaml` and `paper_camerafree.yaml`, in-text numbers, [`supplementary_results/`](dataset_study/supplementary_results/README.md) | `make -C experiments/dataset_study all`, then `paper-journal` (JNER) or `paper-camerafree` (ICORR) |
| [`jtsmm_validation/`](jtsmm_validation/README.md) | systems paper (IEEE Sensors Journal) | two comparison participants recorded with JTS-MM, Qualisys and Delsys at once. Frozen plan, change log, paper set `paper_systems.yaml`, in-text numbers | `make -C experiments/jtsmm_validation all`, then `paper` |

Each paper is exported from a frozen snapshot of the processed data. The paper set names it
(`snapshot:` in `paper_*.yaml`), and the paper and the exported files carry the snapshot name
and the hash of the analysis code. The analysis plans are published as frozen before any
outcome was computed, and every later change is a row of the study's `change_log.md`.

The commands of the column "Reproduce" need the raw recorder sessions and the `cohort.yaml` of
the study, which are not part of the repository
([data availability](../docs/analysis/README.md#data-availability)). Without them,
`biomech synth --out /tmp/jtsmm_synth` writes a synthetic study with a known truth and runs
every stage of the dataset study on it. With the repository alone, the supplementary figures
and tables of each paper can be checked against their data in the `supplementary_results/`
folder of its study. The folder of the systems study also lists every number macro of its paper
(`numbers.csv`). Between `all` and the paper target, the paper sets need their pinned snapshot
([`docs/analysis/README.md` §1.1](../docs/analysis/README.md#11-from-the-data-to-a-paper-figure)).

## System checks

Earlier evaluations of the recording system, each with its own script and README. What the
papers use of them was ported into `biomech` after a review of each method (change-log entry J14
of the dataset study, and VD26 to VD28 of the validation study). The folders are kept as they
were.

| Folder | What it measures |
|---|---|
| [`pnp_vs_triangulation/`](system_checks/pnp_vs_triangulation/README.md) | precision and trueness of a two-marker array on a ladder, single-camera PnP against triangulation |
| [`marker_size_tradeoff/`](system_checks/marker_size_tradeoff/README.md) | detection rate and pose stability over marker sizes and working distances |
| [`pivot_calibration_repeatability/`](system_checks/pivot_calibration_repeatability/README.md) | repeatability of the pivot calibration of the pointer tip |
| [`imu_optical_handeye/`](system_checks/imu_optical_handeye/README.md) | repeatability of the IMU mounting rotation from the hand-eye calibration |
| [`trigger_frame_association/`](system_checks/trigger_frame_association/README.md) | how robustly camera frames are assigned to their trigger pulses |
| [`timing_residuals/`](system_checks/timing_residuals/README.md) | residuals of the reconstructed camera time base |
| [`emg_properties/`](system_checks/emg_properties/README.md) | signal-to-noise ratio and normalized amplitude of the six muscles |
| [`motion_trajectories/`](system_checks/motion_trajectories/README.md) | movement amplitude and repetition consistency |
| [`inter_subject_variability/`](system_checks/inter_subject_variability/README.md) | differences between participants along time-normalized cycles (SPM) |
| [`imu_only_motion_quality/`](system_checks/imu_only_motion_quality/README.md) | what the IMUs alone give for orientation and position |

[`data/`](data/README.md) holds per-participant plausibility checks and pilot figures.

## Running an evaluation script

The `eval_*.py` scripts of the timing, sEMG and motion folders (`trigger_frame_association` to
`imu_only_motion_quality`) share these conventions. They run from any working directory with
the Python of the venv that has `jtsmm` and `biomech` installed (on the Pi,
`scripts/install_pi.sh` sets it up).

```bash
python experiments/system_checks/emg_properties/eval_emg_properties.py --subject s03 --out-dir /tmp/emg
```

- **Sessions** are searched in `--data-dir`, `$JTSMM_DATA_DIR`,
  `<repo>/data/pilot_study/jtsmm_data` and `~/jtsmm_data`, in this order
  (`biomech.paths.resolve_data_dir`).
- **Output** goes to `--out-dir`, else `$BIOMECH_RESULTS_DIR/<study>/results`, else
  `~/experiments/<study>/results`. `<study>` is the earlier folder name (for example
  `5_4_1_emg_properties`), so results and recordings outside the repository stay where they
  were before the folders moved to `system_checks/`.
- **`--subject`** matches participants exactly (`s03`, several separated by commas), so `s1`
  does not match `s10`.
- **Provenance.** `derived/provenance.json` holds the git commit (with a dirty flag), the
  package versions, the arguments and the takes.

## See also

Up: [repository overview](../README.md). Methods: [`docs/analysis/`](../docs/analysis/README.md).
Code: [`software/biomech/`](../software/biomech/README.md).
