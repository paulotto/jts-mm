<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# JTS-MM system validation study

The validation of JTS-MM against commercial reference systems, behind the systems paper
(*JTS-MM: A Low-Cost, Open-Source Multimodal Sensor System for Hardware-Synchronized Jaw
Kinematics, sEMG, and Inertial Measurement*, IEEE Sensors Journal, in preparation). The
references are Qualisys (optical motion capture, 200 Hz) for the kinematics and Delsys Trigno
for the surface EMG (sEMG).

This study is separate from [`dataset_study/`](../dataset_study/README.md). It shares the code
(`software/biomech`) but has its own cohort, result store, analysis plan and paper set. No
result of one study enters the store of the other. A paper cites numbers of the other study
only through the `cite:` block of its numbers file, read from a pinned snapshot of that study.

Two comparison participants were recorded with all three systems at once. The paper reports
every result per participant plus the descriptive mean, as two separate reference
measurements without ranking. The paper calls them T1 and T2. The plan, the change log, the
configuration and the number macros of this study call them P1 and P2 (`…POne`, `…PTwo`).
T1 is P1 and T2 is P2.

## Contents

| File | What it is |
|---|---|
| `study.yaml` | `biomech` configuration. Runs only the `validation` stage group (`pipeline.groups`). |
| `cohort.yaml` | Participants and their comparison takes (JTS-MM, Qualisys and Delsys recorded at once). Belongs to the data and is not in the public release. |
| `reference.yaml` | Per participant the Qualisys Track Manager (QTM) export, the Delsys CSVs of the take and the MVC, the JTS-MM dataset and MVC takes of the same person, body correspondences and sync phases. Belongs to the data and is not in the public release. |
| `analysis_plan.md` | Which data each metric uses, the tolerances and the stages, frozen before any agreement result was looked at. |
| `change_log.md` | Every deviation and added analysis (VD) and every erratum (EV) after the freeze. |
| `paper_systems.yaml` | The paper set in the order of the paper, with its pinned snapshot (`snapshot:`). |
| `paper_sensors_ga.yaml` | The comparison data of the graphical abstract (T1, JTS-MM against Qualisys). |
| `numbers_systems.yaml` | The in-text numbers (`\numKey` macros) per participant plus the descriptive mean (`…Mean`). |
| `captions_sensors.yaml` | Written captions of the exported items. |
| `related_work.yaml` | The related-work table of jaw-motion trackers, each row quoted from its source. |
| `typed_allow.yaml` | Numbers the manuscript may type instead of a macro, each with its reason (`biomech check-paper --strict --typed-allow`). |
| `supplementary_results/` | Every result figure and table of the paper and further checks, with their data and number macros, and the checksums of the snapshot. |
| `Makefile` | `all`, `paper`, `gallery`, `verify`, `sync-paper`, `sync-paper-additional`, `check-all`, `status`, `integrity`, `paper-sensors-ga`. |

The code is in `software/biomech/biomech/validation/` and the QTM `.mat` and Delsys CSV readers
in `software/biomech/biomech/io/reference.py`.

## How to use

The comparison takes, `cohort.yaml` and `reference.yaml` are not in the repository
([data availability](../../docs/analysis/README.md#data-availability)). The two YAML files sit
in this folder (`paths.cohort` and `reference` in `study.yaml` are relative to it). The takes are
expected in `data/jtsmm_qualisys_delsys_eval/`. Each take folder has a `qualisys_emg/`
subfolder with the QTM export (`.mat`, `.qtm`, `cal/`) and the Delsys CSVs. The JTS-MM dataset
takes are read from `data/pilot_study/jtsmm_data/` (`dataset_dir` in `reference.yaml`). Results
go to `data/analysis/jtsmm_validation/`. The validation stages have no synthetic stand-in.
With the repository alone, the published numbers can be checked against
[`supplementary_results/`](supplementary_results/README.md).

```bash
make -C experiments/jtsmm_validation all     # every validation stage (cached)
biomech snapshot --config experiments/jtsmm_validation/study.yaml v23   # the pin of paper_systems.yaml
make -C experiments/jtsmm_validation paper   # the paper set from its pinned snapshot, preview.pdf
biomech cohort check --config experiments/jtsmm_validation/study.yaml
biomech show --config experiments/jtsmm_validation/study.yaml ref_sync sync
biomech run --config experiments/jtsmm_validation/study.yaml --stage ref_sync --force
```

`make all` does not write the snapshot that `paper` reads. Its name must equal `snapshot:` of
`paper_systems.yaml` ([`docs/analysis/README.md` §1.1](../../docs/analysis/README.md#11-from-the-data-to-a-paper-figure)).
The cache key covers the JTS-MM `session.h5` files but not the reference exports. After a QTM or
Delsys export is replaced, re-run `ref_sync` with `--force` as in the last line.

## Stages

`biomech stages` lists them with their dependencies.
[`an14_system_validation.md` §2](../../docs/analysis/an14_system_validation.md#2-stages) gives
what each one reads and stores.

| Stage | What it does |
|---|---|
| `ref_sync` | clock offset and drift between JTS-MM and Qualisys, fitted jointly with the registration of the two systems on the pointer sync windows ([an14 §3](../../docs/analysis/an14_system_validation.md#3-clock-and-camera-frame-timing)), coarse methods and sliding-window lags for comparison |
| `ref_tip`, `ref_quality` | pointer tip and landmarks in both systems, quality of the reference |
| `ref_kinematics`, `ref_landmarks`, `ref_agreement` | jaw-in-head agreement, point-marking accuracy, cycle agreement |
| `ref_trueness` | trueness, precision and accuracy on the hand-measured step ladder |
| `ref_fusion` | optical and IMU fusion against optical only |
| `ref_emg`, `ref_emg_side` | EMG comparability with Delsys, digastric side check (VD23) |
| `ref_sampling` | sampling rate and filter chain (VD9) |
| `ref_imu_lever`, `ref_imu_accel` | IMU lever arm (VD15), accelerometer against Qualisys (VD17) |
| `ref_hinge`, `ref_camerafree` | hinge models on Qualisys (VD21), camera-free estimators on the comparison takes (VD20) |
| `ref_budget` | error budget per participant (VD22) |
| `ref_assoc`, `ref_assoc_cohort` | frame-trigger association under injected faults (VD26) |
| `ref_cal_repeat` | calibration repeatability (VD27) |
| `ref_diagnostics` | stored diagnostics (VD24) |

The marker triangle of the pointer is nearly isosceles, so QTM can swap two of its labels and still fit the
body, rotated by about 180°. The reader corrects these label swaps (EV1) when a take is read
(`io.reference.read_qtm_mat`, on by default, Qualisys data only). **For future recordings, use
a pointer marker layout whose side lengths differ by at least 10 mm, or add a fourth marker.**

## From the paper to the code

Each analysis step of the paper, its code and its entries of the plan. Sections (§) are those of
[`analysis_plan.md`](analysis_plan.md). [`change_log.md`](change_log.md) explains the deviations
and added analyses (VD), the errata (EV) and the later entries (J). Files without a folder are in
`software/biomech/biomech/validation/`, where `stages.py`, `stages_ref.py` and
`stages_camerafree.py` define the stages. The audits after the freeze are scripts in
`scripts/audit_recompute/`, each named after its entry.

| Step | Files | Plan |
|---|---|---|
| Clock fit, registration, frame association | `sync.py`, `registration.py`, `evaluate.py`, `assoc_faults.py`, `software/biomech/biomech/qc/acquisition.py` | §2.1, §3, VD19, VD26 |
| Pointer tip, landmarks, anatomical frames | `tip.py`, `landmarks.py`, `anatomy.py`, `scripts/bench/pivot_simultaneous_bench.py` | §2.3, VD4, VD46, EV1, EV2, EV4 |
| Reference quality, kinematic agreement | `quality.py`, `kinematics.py`, `agreement.py`, `selection.py`, `sampling.py` | §2.2, §4, §5, VD2, VD3, VD5, VD7, VD9, VD12, VD13, VD43, VD45, EV6 to EV10, EV14 |
| Error budget, lever arms, pose noise | `budget.py`, `scripts/audit_recompute/vd29_array_noise.py` to `vd35_tag_model.py` | VD22, VD29 to VD31, VD34, VD35, EV13 |
| Bench trueness and precision, repeatability | `trueness.py`, `calrepeat.py` | §2.5, VD27, VD28 |
| IMU and fusion | `fusion.py`, `lever.py`, `accel.py`, `evaluate.py`, `scripts/audit_recompute/vd44_gated_in_tasks.py`, `vd47_rest_wander.py` to `vd50_wide_calibration.py` | VD1, VD6, VD8, VD10, VD14 to VD18, VD42, VD44, VD47 to VD51, EV3 |
| Camera-free estimate | `stages_camerafree.py` | VD20 |
| Hinge test | `hinge.py`, `scripts/audit_recompute/vd32_hinge_floor.py` | VD21, VD32, VD36 |
| sEMG agreement | `emg.py`, `emg_side.py` | §2.4, VD11, VD23, EV5, EV11, EV12 |
| Time stamps, seeds, diagnostics, reporting | `diagnostics.py`, `software/biomech/biomech/viz/derived_systems.py` | VD24, VD25, VD33, VD37 to VD41 |

## See also

Up: [`experiments/`](../README.md). Methods:
[`an14_system_validation.md`](../../docs/analysis/an14_system_validation.md) and the recording
protocol [`cv05`](../../docs/calibration_validation/cv05_reference_validation_protocol.md).
Results of the paper: [`supplementary_results/`](supplementary_results/README.md). The other
paper study: [`dataset_study/`](../dataset_study/README.md).

<!-- docs-reviewed: 2026-12-17 -->
