<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# Dataset study (JNER and ICORR papers)

The configuration, analysis plan and paper sets of the study of 13 adults behind two papers.

- **Requirements paper (JNER)** (*Journal of NeuroEngineering and Rehabilitation*, submitted). Jaw
  exoskeleton requirements from synchronized jaw kinematics, inertial sensing and muscle
  activity. Paper set `paper_dataset.yaml`.
- **Camera-free paper (ICORR 2027)** (*IEEE ICORR 2027*, submitted). How far two IMUs can replace the
  cameras in jaw tracking, analysis X5 of the plan. Paper set `paper_camerafree.yaml`. The
  accompanying video (3 min, one example participant and the cohort) is attached to release
  1.1.0: [`icorr2027_camerafree_video.mp4`](https://github.com/paulotto/jts-mm/releases/download/v1.1.0/icorr2027_camerafree_video.mp4).

The study identifier `icorr2027` (store `data/analysis/icorr2027`) is historical. The folder
was `experiments/icorr2027` up to release 1.0.2 ([`docs/MOVED.md`](../../docs/MOVED.md)).

- **Plan:** `analysis_plan.md` was frozen before any outcome was computed (v1.0). Every later
  change has an id, a date, a reason, and a note on whether results had been seen.
  `change_log.md` lists all of them in one table per kind.
- **Cohort:** the analysis of record keeps every recorded participant. The papers report the
  13 participants of the reporting population: the paper sets read the `reporting_population` variant
  store.
- **Snapshots:** the papers are exported from frozen snapshots of the processed data, pinned
  in the paper sets (`snapshot:` for the papers, `record_snapshot:` for the analysis of
  record), each with a verified bundle. `supplementary_results/README.md` names them with their
  checksums.

| File | Role |
|---|---|
| `analysis_plan.md` | Pre-specified outcomes, data handling, processing, and statistics, as frozen. |
| `change_log.md` | Concise log of every amendment, erratum, deviation, and added analysis. |
| `cohort.yaml` | Participants, takes, and exclusions. Belongs to the data and is not in the public release. |
| `study.yaml` | `biomech` configuration (paths, stage parameters, sensitivity variants). |
| `paper_dataset.yaml`, `paper_camerafree.yaml` | The paper sets: every figure and table of the requirements paper (JNER) and of the camera-free paper (ICORR 2027), with the store and snapshot they read. |
| `paper_sensors_ga.yaml` | The data strip of the graphical abstract of the systems paper (IEEE Sensors Journal): one dataset take, with its pinned snapshot. |
| `numbers_dataset.yaml` | The in-text numbers of both papers (`\numKey` macros). |
| `captions_jner.yaml`, `captions_icorr_cf.yaml` | Written captions of the exported items. |
| `typed_allow_jner.yaml`, `typed_allow_icorr.yaml` | The numbers each manuscript may type in its prose instead of a macro, each with its reason (`biomech check-paper --strict --typed-allow`). |
| `imu_mounting_repeat_mean.json` | IMU mounting rotations of the camera-free analysis for the earlier takes (dated rule, change-log entry D37): the mean of ten repeated hand-eye calibrations, read through `study.yaml`. Written by `scripts/audit_recompute/j39_repeat_mean_mounting.py`. |
| `supplement/` | The data-completeness table of Additional file 1 of the requirements paper (JNER). |
| `supplementary_results/` | Supplementary figures and tables of the requirements paper (JNER) with their data. |
| `Makefile` | `check`, `qc`, `all`, `status`, `view`, `paper-journal`, `paper-camerafree`, `verify`, `export-all`, `check-all`, `video`. |

All logic lives in `software/biomech` and `software/ml`. This folder only holds
configuration. Definitions are in [`docs/analysis/`](../../docs/analysis/README.md).

## Setup

```bash
# repo root, the Makefile finds biomech in this venv without activating it
python -m venv software/jtsmm/.venv
software/jtsmm/.venv/bin/pip install -e "software/jtsmm[analysis,jts,dev]" \
    -e "software/biomech[all,dev]" -e "software/ml[dev]" -e "software/optical[dev]"
```

The code hash of the analysis (`biomech.pipeline.code_hash()`) covers all four packages. Without
one of them the pinned snapshots are refused as stale.

The recordings and `cohort.yaml` are not in the repository. They come with the data, which are
available from the authors on request (see the [top README](../../README.md)). Without them,
`biomech synth --out /tmp/jtsmm_synth` writes a synthetic study with a known truth and runs
every stage on it. With the repository alone, the published numbers can be checked against
[`supplementary_results/`](supplementary_results/README.md).

The sessions are expected in `data/pilot_study/jtsmm_data/` (unpack the data archive there).
`--data-dir` or `$JTSMM_DATA_DIR` override that location. Results go to
`data/analysis/icorr2027/`. Neither directory is part of the repository (the recordings are
available on request, see the [main README](../../README.md)).

## Run

```bash
make -C experiments/dataset_study check     # validate the cohort manifest
make -C experiments/dataset_study qc        # data quality (outcome-independent)
make -C experiments/dataset_study status    # stage x participant status
biomech show --config experiments/dataset_study/study.yaml qc emg     # any result table
```

Stages are cached per participant. A cache key covers the stage version, its parameters (and
the shared `signals` block), the analysis code, the input files and all upstream keys, so a
re-run recomputes only what changed. Each run records git SHA, config hash and package versions
in `data/analysis/icorr2027/runs/<id>/manifest.json`.

## Stages

All stages are implemented. `biomech stages` lists them with their dependencies, and
[`docs/analysis/README.md`](../../docs/analysis/README.md) §2 points to each stage's method doc.
Codes such as X5, D23 or J14 are entry ids of `analysis_plan.md` and `change_log.md`.

| Stage | Scope | Main outputs |
|---|---|---|
| `qc`, `qc_cohort` | participant, cohort | QC tables, EMG usability, overview |
| `kinematics` | participant | cycles, clinical summary, anatomy/noise floor, finite helical axes (FHA), hinge models, coupling, signals |
| `emg` | participant | references (maximum / reference voluntary contraction, MVC / RVC, largest activity recorded, D11), activation, indices, profiles, co-activation |
| `imu` | participant | calibration, angle agreement, opening via IMU, onset signals |
| `timing` | participant | onsets, EMG lead and its chance null (D23 / D34), causal anticipation, the post hoc family C2-E (X6) |
| `uncertainty` | participant | Monte Carlo noise-only residuals, CI of the observed residual |
| `labels` | participant | intent labels from kinematics |
| `labels_check` | cohort | label validity: Cohen's κ against a second, independent rule (macros `labelKappa…`) |
| `ml_windows`, `ml_eval` | participant, cohort | decoding features, leave-one-subject-out (LOSO) / blocked / permutation (`ml` package) |
| `ml_online` | cohort | pseudo-online (simulated real-time) replay of decoding and the release detector (X4) |
| `emg_relevance` | participant | EMG activity relevance per task and muscle (D19) |
| `camerafree`, `camerafree_cohort` | participant, cohort | camera-free rotation ladder E1–E3 and translation models, anchors, drift (X5), X5b oracle decomposition, X5c task-conditioned model, cohort statistics and contrasts |
| `requirements` | cohort | derived exoskeleton requirements with statistic, lower bound, maximum and evidence level |
| `stats_kinematics`, `stats_emg`, `stats_timing`, `stats_imu` | cohort | reference values and reliability, C1 summaries and nulls, activation (linear mixed model) and statistical parametric mapping (SPM), C2 and C2-E cohort tests, IMU agreement (Bland–Altman) |
| `variability`, `validation` | cohort | specification curve, cycles needed, protocol heterogeneity (S2), reference-validation status (G) |

Key to the codes in this table (defined in `analysis_plan.md`): C1 and C2 are the primary
claims "jaw motion is not a hinge" and "muscle activity precedes motion", C2-E is the post hoc
family of event-order tests added to C2 (entry X6), S2 is the secondary aim on variability and
data-collection requirements, and G is the validation against the reference systems
([an06 §1](../../docs/analysis/an06_uncertainty_and_validation.md#1-reference-validation-g-stage-validation)).
E1 to E3 are rungs of the camera-free rotation ladder: E1 is fitted against the optics within
the take, E2 uses the hand-eye IMU mountings, and E3 adds resets at IMU-detected closed poses
([an04 §7](../../docs/analysis/an04_imu_processing.md#7-camera-free-jaw-pose-x5-exploratory-d28-path-2)).

## Outputs for the paper

```bash
make -C experiments/dataset_study all       # run everything (cached, about 40 min cold, ML is most of it)
make -C experiments/dataset_study paper-journal     # requirements paper (JNER): TikZ/pgfplots figures, booktabs tables, preview.pdf
make -C experiments/dataset_study paper-camerafree  # camera-free paper (ICORR 2027)
make -C experiments/dataset_study export-all  # every view, perspective and participant (TikZ + PNG/PDF)
make -C experiments/dataset_study view      # viewer (control center, Results, ...) on http://127.0.0.1:8060
make -C experiments/dataset_study check-all # biomech check-outputs: every analysis, figure and video
make -C experiments/dataset_study video     # synchronized video (PID=, LAYOUT=, PHASE=, SPEED=)
```

The targets use `biomech` from the activated venv, or else `software/jtsmm/.venv/bin/biomech`.
`make BIOMECH=/path/to/biomech ...` overrides both.

**Store of the paper outputs.**
- `make paper` reads the store the paper set names: the `reporting_population` variant at the pinned
  snapshot.
- The paper store is a frozen snapshot (`biomech snapshot --config experiments/dataset_study/study.yaml
  --variant reporting_population <name>`), pinned in the set. `--snapshot live` reads the live store.
- `make all` runs the primary analysis (every recorded participant).
- The `reporting_population` store is a sensitivity variant (`biomech sensitivity`).

## See also

Up: [`experiments/`](../README.md). Methods: [`docs/analysis/`](../../docs/analysis/README.md).
Results of the papers: [`supplementary_results/`](supplementary_results/README.md). The other
paper study: [`jtsmm_validation/`](../jtsmm_validation/README.md).
