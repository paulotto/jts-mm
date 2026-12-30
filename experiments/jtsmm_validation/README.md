<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# JTS-MM system validation study

How exact is JTS-MM? Two participants were recorded with JTS-MM and with two commercial systems at the same time.
Qualisys is the reference for the motion, Delsys Trigno for the sEMG. This folder holds the plan, the settings and
the results behind the systems paper (IEEE Sensors Journal, in preparation).

- Every result is given per participant, with the mean as a description only. Two people do not allow a statistical
  test over people.
- The paper calls them T1 and T2. The files of this study call them P1 and P2.
- The study has its own participants, plan and results. It shares only the code with the
  [dataset study](../dataset_study/README.md).

## Where to look

| You want | Open |
|---|---|
| the plan before any result was looked at | [`analysis_plan.md`](analysis_plan.md) |
| every later change (VD) and correction (EV) | [`change_log.md`](change_log.md) |
| all figures, tables and numbers of the paper | [`supplementary_results/`](supplementary_results/README.md) |
| methods and results explained | [`an14`](../../docs/analysis/an14_system_validation.md) |
| how such a comparison is recorded | [`cv05`](../../docs/calibration_validation/cv05_reference_validation_protocol.md) |

## How to use

**Without the recordings** you can check the published numbers against `supplementary_results/`. There is no synthetic
example for these stages.

**With the recordings** ([data availability](../../docs/analysis/README.md#data-availability)):

1. Install the packages as in the
   [quick start](../../docs/analysis/README.md#1-quick-start-the-recorded-data-of-the-dataset-study).
2. Put `cohort.yaml` and `reference.yaml` into this folder.
3. Put the takes into `data/jtsmm_qualisys_delsys_eval/`. Each has a subfolder `qualisys_emg/` with the export of Qualisys
   (`.mat`, `.qtm`, `cal/`) and the Delsys CSV files. The dataset takes of the same people stay in
   `data/pilot_study/jtsmm_data/`.
4. Check the participants, then run all stages.

   ```bash
   biomech cohort check --config experiments/jtsmm_validation/study.yaml
   make -C experiments/jtsmm_validation all
   ```

5. Freeze the results and build the figures of the paper. The name must equal `snapshot:` in `paper_systems.yaml`.

   ```bash
   biomech snapshot --config experiments/jtsmm_validation/study.yaml v23
   make -C experiments/jtsmm_validation paper
   ```

Results go to `data/analysis/jtsmm_validation/`. Any table is printed by, for example,
`biomech show --config experiments/jtsmm_validation/study.yaml ref_sync sync`.

> [!NOTE]
> A replaced Qualisys or Delsys file is not noticed. Run the first stage again by hand:
> `biomech run --config experiments/jtsmm_validation/study.yaml --stage ref_sync --force`.

> [!TIP]
> For new recordings, place the reflective markers of the pointer so that all distances between them differ by at least
> 10 mm, or add a fourth one. With the nearly symmetric triangle used here, Qualisys sometimes swapped two markers and
> turned the pointer by about 180°. The reader corrects this.

## Files

| File | Content |
|---|---|
| `study.yaml` | settings, runs only the validation stages |
| `cohort.yaml`, `reference.yaml` | participants, takes and files of the reference systems, not in the public release |
| `analysis_plan.md` | data, tolerances and stages |
| `change_log.md` | changes and corrections after the freeze |
| `paper_systems.yaml` | figures and tables of the paper, with the snapshot they read |
| `paper_sensors_ga.yaml` | data of the graphical abstract |
| `numbers_systems.yaml`, `captions_sensors.yaml` | numbers in the text, captions |
| `related_work.yaml` | table of other jaw trackers, each row with its source |
| `typed_allow.yaml` | numbers that the paper may type by hand, with the reason |
| `supplementary_results/` | figures, tables, numbers and checksums |

## Stages

| Stage | Question |
|---|---|
| `ref_sync` | How do the clocks of JTS-MM and Qualisys relate? |
| `ref_tip`, `ref_quality` | Where is the pointer tip, and how good is the reference itself? |
| `ref_kinematics`, `ref_landmarks`, `ref_agreement` | How well do the jaw motion, the marked points and the cycles agree? |
| `ref_trueness` | How true are known steps on the bench? |
| `ref_fusion` | Does adding the IMU help? |
| `ref_emg`, `ref_emg_side` | How comparable is the sEMG with Delsys? |
| `ref_sampling` | What do sampling rate and filters change? |
| `ref_imu_lever`, `ref_imu_accel` | How good are the accelerations of the IMU? |
| `ref_hinge`, `ref_camerafree` | Do the hinge test and the camera-free estimate hold on Qualisys data? |
| `ref_budget` | Which error sources matter most? |
| `ref_assoc`, `ref_assoc_cohort` | Are frames assigned to the right trigger under faults? |
| `ref_cal_repeat` | How repeatable are the calibrations? |
| `ref_diagnostics` | stored diagnostics |

## From the paper to the code

Each step of the paper with its code and its entries in the plan. The sections (§) are those of
[`analysis_plan.md`](analysis_plan.md). The codes VD, EV and J are entries of [`change_log.md`](change_log.md). Files without a folder are
in `software/biomech/biomech/validation/`. Scripts named `vd…` are in `scripts/audit_recompute/`.

| Step | Files | Plan |
|---|---|---|
| Clock, registration, frame association | `sync.py`, `registration.py`, `evaluate.py`, `assoc_faults.py`, `software/biomech/biomech/qc/acquisition.py` | §2.1, §3, VD19, VD26 |
| Pointer tip, landmarks, jaw frames | `tip.py`, `landmarks.py`, `anatomy.py`, `scripts/bench/pivot_simultaneous_bench.py` | §2.3, VD4, VD46, EV1, EV2, EV4 |
| Reference quality, agreement of the motion | `quality.py`, `kinematics.py`, `agreement.py`, `selection.py`, `sampling.py` | §2.2, §4, §5, VD2, VD3, VD5, VD7, VD9, VD12, VD13, VD43, VD45, EV6 to EV10, EV14 |
| Error budget, lever arms, pose noise | `budget.py`, `vd29_array_noise.py` to `vd35_tag_model.py` | VD22, VD29 to VD31, VD34, VD35, EV13 |
| Bench trueness, repeatability | `trueness.py`, `calrepeat.py` | §2.5, VD27, VD28 |
| IMU and fusion | `fusion.py`, `lever.py`, `accel.py`, `evaluate.py`, `vd44_gated_in_tasks.py`, `vd47_rest_wander.py` to `vd50_wide_calibration.py` | VD1, VD6, VD8, VD10, VD14 to VD18, VD42, VD44, VD47 to VD51, EV3 |
| Camera-free estimate | `stages_camerafree.py` | VD20 |
| Hinge test | `hinge.py`, `vd32_hinge_floor.py` | VD21, VD32, VD36 |
| sEMG agreement | `emg.py`, `emg_side.py` | §2.4, VD11, VD23, EV5, EV11, EV12 |
| Time stamps, seeds, diagnostics | `diagnostics.py`, `software/biomech/biomech/viz/derived_systems.py` | VD24, VD25, VD33, VD37 to VD41 |

The stages are defined in `stages.py`, `stages_ref.py` and `stages_camerafree.py`. The readers of the Qualisys and
Delsys files are in `software/biomech/biomech/io/reference.py`.

## See also

[`experiments/`](../README.md), [`an14` system validation](../../docs/analysis/an14_system_validation.md),
[`cv05` recording protocol](../../docs/calibration_validation/cv05_reference_validation_protocol.md),
[dataset study](../dataset_study/README.md).

<!-- docs-reviewed: 2026-12-30 -->
