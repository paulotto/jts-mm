<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# Dataset study (JNER and ICORR papers)

The configuration, analysis plan and paper sets of the dataset study, which feeds two papers.
The analysis of record keeps all 14 analysed participants. Both papers report the 13 adults of
the reporting population (store variant `reporting_population`).

- **Requirements paper (JNER)**, *Journal of NeuroEngineering and Rehabilitation*, submitted.
  Jaw exoskeleton requirements from synchronized jaw kinematics, inertial sensing and muscle
  activity. Paper set `paper_dataset.yaml`.
- **Camera-free paper (ICORR 2027)**, *IEEE ICORR 2027*, submitted. How far two IMUs can
  replace the cameras in jaw tracking. Paper set `paper_camerafree.yaml`. Its video (3 min, one
  example participant and the cohort) is attached to release 1.1.0 as
  [`icorr2027_camerafree_video.mp4`](https://github.com/paulotto/jts-mm/releases/download/v1.1.0/icorr2027_camerafree_video.mp4).

The study identifier `icorr2027` (store `data/analysis/icorr2027/`) is historical. The folder
was `experiments/icorr2027` up to release 1.0.2 ([`docs/MOVED.md`](../../docs/MOVED.md)). All
logic lives in `software/biomech` and `software/ml`. This folder only holds configuration.

## Contents

| File | What it is |
|---|---|
| `analysis_plan.md` | Outcomes, data handling, processing and statistics, frozen (v1.0) before any outcome was computed. |
| `change_log.md` | Every amendment, erratum, deviation and added analysis after the freeze, with id, date, reason and whether results had been seen. |
| `cohort.yaml` | Participants, takes and exclusions. Belongs to the data and is not in the public release. |
| `study.yaml` | `biomech` configuration with paths, stage parameters and sensitivity variants. |
| `paper_dataset.yaml`, `paper_camerafree.yaml` | The paper sets. Every figure and table of each paper, with the store and the pinned snapshot it reads (`snapshot:`, and `record_snapshot:` for the analysis of record). |
| `paper_sensors_ga.yaml` | The data strip of the graphical abstract of the systems paper (IEEE Sensors Journal), one dataset take. |
| `numbers_dataset.yaml` | The in-text numbers of both papers (`\numKey` macros). |
| `captions_jner.yaml`, `captions_icorr_cf.yaml` | Written captions of the exported items. |
| `typed_allow_jner.yaml`, `typed_allow_icorr.yaml` | Numbers a manuscript may type instead of a macro, each with its reason (`biomech check-paper --strict --typed-allow`). |
| `imu_mounting_repeat_mean.json` | IMU mounting rotations of the earlier takes for the IMU mounting by take date (D37), the mean of ten repeated hand-eye calibrations. Read through `study.yaml`, written by `scripts/audit_recompute/j39_repeat_mean_mounting.py`. |
| `supplement/` | The data-completeness table of Additional file 1 of the requirements paper, as CSV. |
| `supplementary_results/` | Every supplementary figure and table of the requirements paper with its data, and the checksums of the snapshot. |
| `Makefile` | The targets below. |

## How to use

Set up the venv once as in [`docs/analysis/README.md` §1](../../docs/analysis/README.md#1-quick-start-the-recorded-data-of-the-dataset-study).
The code hash of the analysis covers `biomech`, the signal code of `jtsmm`, the `ml` package
and `software/optical/etc/optical.yaml`. With one of the four packages missing, the pinned
snapshots are refused as stale.

The raw recorder sessions and `cohort.yaml` are not in the repository
([data availability](../../docs/analysis/README.md#data-availability)). `cohort.yaml` sits in
this folder (`paths.cohort` in `study.yaml` is relative to it). The sessions are expected in `data/pilot_study/jtsmm_data/` (`--data-dir` or `$JTSMM_DATA_DIR` override it), and
results go to `data/analysis/icorr2027/`. Two stages also read files of
the validation recordings in `data/jtsmm_qualisys_delsys_eval/` (`study.yaml`): the calibration
bundle of `acquisition_cohort` and the hand-eye session that gives the IMU mounting of s14 in
`camerafree`. Without the data, `biomech synth --out /tmp/jtsmm_synth` writes a synthetic study
with a known truth and runs every stage on it, and the supplementary figures and tables can be
checked against their data in [`supplementary_results/`](supplementary_results/README.md).

```bash
make -C experiments/dataset_study check             # validate the cohort manifest
make -C experiments/dataset_study qc                # data quality (independent of the outcomes)
make -C experiments/dataset_study all               # every stage, cached (about 40 min cold, mostly ML)
make -C experiments/dataset_study status            # stage x participant status
make -C experiments/dataset_study paper-journal     # requirements paper: figures, tables, preview.pdf
make -C experiments/dataset_study paper-camerafree  # camera-free paper
make -C experiments/dataset_study export-all        # every view, perspective and participant
make -C experiments/dataset_study view              # viewer on http://127.0.0.1:8060
make -C experiments/dataset_study check-all         # biomech check-outputs: numbers, figures, videos
make -C experiments/dataset_study video             # synchronized video (PID=, LAYOUT=, PHASE=, SPEED=)
biomech show --config experiments/dataset_study/study.yaml qc emg   # any stored table
```

The targets use `biomech` from the activated venv, else `software/jtsmm/.venv/bin/biomech`
(`make BIOMECH=/path/to/biomech` overrides both). `make all` runs the analysis of record. The
paper targets read the `reporting_population` store, a sensitivity variant, at the snapshot
pinned in the paper set. `make all` writes neither, so run the sensitivity variant and freeze
its snapshot before `paper-journal` or `paper-camerafree`, in the order of
[`docs/analysis/README.md` §1.1](../../docs/analysis/README.md#11-from-the-data-to-a-paper-figure).

A unit is re-run only when its cache key changes. The key covers the stage version and code,
its parameters and the shared `signals` block, the input sessions and the upstream keys
([an08](../../docs/analysis/an08_results_api_and_export.md)). Each run writes git SHA, config
hash and package versions to `data/analysis/icorr2027/runs/<id>/manifest.json`.

## Stages

`biomech stages` lists every stage with its dependencies, and
[`docs/analysis/README.md` §2](../../docs/analysis/README.md#2-the-pipeline) points to the method
page of each.

| Stage | What it produces |
|---|---|
| `qc`, `qc_cohort` | data quality per take, EMG usability flags, electrode impedance |
| `acquisition`, `acquisition_cohort` | frame drops, camera time base, IMU-to-camera lag, stereo calibration in use ([an20](../../docs/analysis/an20_acquisition_quality.md)) |
| `kinematics` | cycles, clinical metrics, noise floor, finite helical axes, hinge models |
| `emg`, `emg_relevance` | activation, rest activity, indices, cycle profiles, activity per task and muscle |
| `imu` | IMU calibration, opening-angle estimators, onset signals |
| `timing` | onsets, lead of muscle activity over motion and its chance null, order of muscle and motion events |
| `uncertainty` | Monte Carlo noise floor of the hinge residual |
| `labels`, `labels_check` | intent labels from the kinematics, and their Cohen's κ against a second rule |
| `ml_windows`, `ml_eval`, `ml_online` | decoding features, leave-one-subject-out decoding of movement intent (C3b), simulated real-time replay |
| `camerafree`, `camerafree_cohort` | camera-free jaw pose with rotation steps, translation models, drift and error decomposition |
| `imu_dyncal`, `imu_dyncal_cohort` | audit of the IMU dynamic calibration around still periods |
| `stats_kinematics`, `stats_emg`, `stats_timing`, `stats_imu` | reference values and the cohort tests of the misalignment of a fixed hinge (C1), lead of muscle activity over motion (C2), inertial against optical opening (C3a) |
| `requirements` | derived exoskeleton requirements with statistic, bound and evidence level |
| `variability`, `validation` | variability and robustness of the data (S2), status of the reference validation |

The claims and secondary aims are defined in `analysis_plan.md`, and the
[glossary](../../docs/analysis/README.md#glossary-of-codes) gives each code its plain name.

## See also

Up: [`experiments/`](../README.md). Methods: [`docs/analysis/`](../../docs/analysis/README.md).
Results of the requirements paper: [`supplementary_results/`](supplementary_results/README.md).
The other paper study: [`jtsmm_validation/`](../jtsmm_validation/README.md).

<!-- docs-reviewed: 2026-12-17 -->
