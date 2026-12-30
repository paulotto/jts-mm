<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# Dataset study (JNER and ICORR papers)

This study recorded jaw motion, muscle activity and IMU data of asymptomatic people. This folder holds
its plan, its settings and the results of its two papers. The analysis code is in
[`software/biomech`](../../software/biomech/README.md) and [`software/ml`](../../software/ml/README.md).

| Paper | Question | Status |
|---|---|---|
| **Requirements paper** (JNER) | What must a jaw exoskeleton be able to do? | submitted |
| **Camera-free paper** (ICORR 2027) | How far can two IMUs replace the cameras? | submitted, [video](https://github.com/paulotto/jts-mm/releases/download/v1.1.0/icorr2027_camerafree_video.mp4) |

The analysis covers 14 participants. Both papers report the 13 adults among them (`reporting_population` in the
commands). The name `icorr2027` in paths is historical and stands for this study.

## Where to look

| You want | Open |
|---|---|
| the plan before any outcome was computed | [`analysis_plan.md`](analysis_plan.md) |
| every later change with date and reason | [`change_log.md`](change_log.md) |
| figures, tables and data of the requirements paper | [`supplementary_results/`](supplementary_results/README.md) |
| the methods | [`docs/analysis/`](../../docs/analysis/README.md) |
| the settings of the analysis | `study.yaml` |

## How to use

**Without the recordings** you can check the published values against `supplementary_results/`, or run every stage on
a synthetic study with `biomech synth --out /tmp/jtsmm_synth`. The
[quick start](../../docs/analysis/README.md#1-quick-start-the-recorded-data-of-the-dataset-study) shows how to
install the packages. Install all four, because the frozen results are refused otherwise.

**With the recordings** ([data availability](../../docs/analysis/README.md#data-availability)):

1. Put `cohort.yaml` into this folder and the sessions into `data/pilot_study/jtsmm_data/`. Another folder works with
   `--data-dir` or `$JTSMM_DATA_DIR`.
2. Check the list of participants and the data quality.

   ```bash
   make -C experiments/dataset_study check
   make -C experiments/dataset_study qc
   ```

3. Run the analysis. The first run takes about 40 minutes. Later runs repeat only what has changed.

   ```bash
   make -C experiments/dataset_study all
   ```

4. Look at the results in the browser at http://127.0.0.1:8060.

   ```bash
   make -C experiments/dataset_study view
   ```

Results go to `data/analysis/icorr2027/`. Two stages also read calibration files of the validation recordings in
`data/jtsmm_qualisys_delsys_eval/`.

| Command after `make -C experiments/dataset_study` | Result |
|---|---|
| `status` | which stages are done, per participant |
| `paper-journal`, `paper-camerafree` | figures, tables and a preview PDF of each paper |
| `export-all` | every plot, for every participant |
| `video` | synchronized video, with `PID=`, `LAYOUT=`, `PHASE=` and `SPEED=` |
| `check-all` | checks all numbers, figures and videos |

> [!NOTE]
> The two paper commands read a frozen snapshot of the 13 adults, which `all` does not create. The commands to make it are
> in [`docs/analysis/README.md`](../../docs/analysis/README.md#11-from-the-data-to-a-paper-figure).

The commands use `biomech` of the active environment, else `software/jtsmm/.venv/bin/biomech`. Any stored table is
printed by `biomech show --config experiments/dataset_study/study.yaml <stage> <table>`.

## Files

| File | Content |
|---|---|
| `analysis_plan.md` | plan with outcomes, data handling and statistics |
| `change_log.md` | changes after the freeze, and whether results had been seen |
| `cohort.yaml` | participants, takes and exclusions, not in the public release |
| `study.yaml` | paths, settings of the stages, sensitivity variants |
| `paper_dataset.yaml`, `paper_camerafree.yaml` | figures and tables of each paper, with the snapshot they read |
| `paper_sensors_ga.yaml` | data for the graphical abstract of the systems paper |
| `numbers_dataset.yaml` | numbers in the text of both papers |
| `captions_jner.yaml`, `captions_icorr_cf.yaml` | captions |
| `typed_allow_jner.yaml`, `typed_allow_icorr.yaml` | numbers that a paper may type by hand, with the reason |
| `imu_mounting_repeat_mean.json` | measured mounting of the IMUs for the earlier takes, mean of ten calibrations |
| `supplement/` | data completeness table of the requirements paper |
| `supplementary_results/` | supplementary figures and tables with data and checksums |

## Stages

A stage is one step of the analysis. `biomech stages` lists all of them, and
[`docs/analysis/README.md`](../../docs/analysis/README.md#2-the-pipeline) links the method of each.

| Stage | Result |
|---|---|
| `qc`, `qc_cohort` | data quality, usable channels, electrode impedance |
| `acquisition`, `acquisition_cohort` | lost frames, camera times, delay between IMU and cameras |
| `kinematics` | cycles, clinical values, hinge models |
| `emg`, `emg_relevance` | muscle activity per task |
| `imu` | IMU calibration and opening angle |
| `timing` | onsets, and how far the muscles lead the motion |
| `uncertainty` | noise floor of the hinge test |
| `labels`, `labels_check` | movement classes, and their agreement with a second rule |
| `ml_windows`, `ml_eval`, `ml_online` | decoding of the movement intent ([`docs/ml`](../../docs/ml/README.md)) |
| `camerafree`, `camerafree_cohort` | jaw pose from the IMUs alone |
| `imu_dyncal`, `imu_dyncal_cohort` | effect of the calibration that runs inside the IMU |
| `stats_kinematics`, `stats_emg`, `stats_timing`, `stats_imu` | reference values and tests over all participants |
| `requirements` | requirements for an exoskeleton |
| `variability`, `validation` | variability of the data, state of the reference validation |

## See also

[`experiments/`](../README.md), [`docs/analysis/`](../../docs/analysis/README.md),
[glossary of the codes](../../docs/analysis/README.md#glossary-of-codes),
[validation study](../jtsmm_validation/README.md).

<!-- docs-reviewed: 2026-12-30 -->
