<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# j33_b7 — Random seeds of the analysis (seed inventory)

Every random seed of the hashed analysis code, which results it feeds, and how a stage gets
it. Since the re-runs r20 / r20a (dataset) and v18 (validation) every seed is declared in the
`seeds:` block of `software/biomech/biomech/etc/biomech.yaml` with the value `study`, and each
key draws its own stream from the study seed 42 (one visible seed, VD41 of the validation
change log, D42 of the dataset change log). Until r19 / r19a / v17 the rows C1 to C5 below
took the study seed itself and the rows F1 to F10 literal values. How far the printed numbers
move with the seed is measured by the seed-robustness audit (seed spread, VD39, and declared
seeds of the dataset change log), `scripts/audit_recompute/seed_robustness.py`. The seeds of
the statistics procedures (participant seed, surrogates, permutation SPM) are in
[an07](an07_statistics.md), Seeds.

**At a glance.** Row ids are those of §2 and §3, cited by `biomech.yaml` and
`software/biomech/tests/test_seed_config.py`.

| Row | Key in `seeds:` | Stage | Seeded quantity | Feeds a paper number | Until r19 / v17 |
|---|---|---|---|---|---|
| C1 | `stereo_thin` | `acquisition` | which corner pairs enter the epipolar statistics | no | study seed (0 before r19) |
| C2 | `landmarks_bootstrap` | `ref_landmarks` | block bootstrap and Monte Carlo σ_ref per landmark | no | study seed (11 before r19) |
| C3 | `mounting_audit` | `ref_diagnostics` | subsample, RANSAC pairs and starts of the mounting audit | no | study seed (0 before r19) |
| C4 | `fusion_paired_ci` | `ref_fusion` | block bootstrap of the paired differences fused − optical | no | study seed (0 before r19) |
| C5 | `camerafree_e1_fit` | `ref_camerafree` | starts of the in-take fit calibration | no | study seed (0 before r19) |
| F1 | `sync_init_xy` | `ref_sync` | RANSAC start of the clock and registration fit | yes | 0 |
| F2 | `tip_hold_bootstrap` | `ref_tip` | hold bootstrap of the tip covariances | yes | 7 |
| F3 | `sigma_ref_mc` | `ref_quality` | Monte Carlo marker-noise draws | yes | 0 |
| F4 | `kinematics_align_init_xy` | `ref_kinematics` | RANSAC start of the frame alignment per fold | yes | 0 |
| F5 | `fusion_align_init_xy` | `ref_fusion` | the same for the fusion folds | yes | 0 |
| F6 | `fusion_calibrate` | `ref_fusion` | subsample and RANSAC pairs of the IMU calibration | yes | 0 |
| F7 | `camerafree_align_init_xy` | `ref_camerafree` | RANSAC start of the camera-free folds | yes | 0 |
| F8 | `imu_calibration_fit` | `imu` (also the camera-free in-take fit) | starts of the IMU calibration | yes | 0 |
| F9 | `label_kappa_windows` | `labels_check` | windows the second labeller sees | yes | 20261029 |
| F10 | `assoc_fault_runs` (ten entries) | `ref_assoc` | injected faults of every replay | yes | runs 0 to 9 |

## 1. Scope and method

Inventory of 2026-11-23, made before the re-run r19 for the integrity check of the paper
numbers (integrity check, phase B, items B7 and B10). The hashed analysis code is
`biomech.pipeline.hashed_files()`: biomech without presentation, the jtsmm packages `config`,
`emg`, `imu`, `io`, `sync` and single files, the ml plugin, and the `optical` package with
`software/optical/etc/optical.yaml` (243 files then). The search covered every random-number
construction (`default_rng`, `RandomState`, `np.random.*`, `seed=`, `random_state=`,
`Rotation.random`, `stats.bootstrap`, sklearn splitters), and an AST scan found every call of
a seed-taking function that does not pass the seed, so that the literal default decides. A
seed was *literal* when the value reaching the generator in a stage run was a constant of the
code and not the study seed (`seed: 42` in each `study.yaml`, `StudyConfig.seed`, reaching a
stage as `ctx.config.seed` or as the participant seed `participant_seed(config.seed, pid)`).

A seed *feeds a paper number* when its output reaches, directly or through later stages or
`derived:` tables, a macro that the JNER (238 macros), ICORR (81) or Sensors (136) manuscript
uses (function `inventory` of `scripts/audit_recompute/paper_macros.py`, the `numbers_*.yaml`
sources).
Declared but unused macros are noted, not counted.

## 2. Seeds without a paper number (C1 to C5)

Changed to the study seed in the batch before r19, since no used paper macro depends on them.

| Row | Where (before) | Outputs that changed at r19 | Paper macros |
|---|---|---|---|
| C1 | `qc/stereo_cal.py` `DEFAULTS["seed"] = 0`, stage `acquisition` (`sc.thin`), 60 000 corner pairs | `acquisition:calibration` `epipolar_median_px`, `epipolar_p95_px`, `reprojection_median_px`, `depth_median_mm`, `n_points`, the same columns in `acquisition_cohort:per_session` | none (`acqEpiOwnMax` / `acqEpiForeignMin` come from the cross test, which already used the study seed) |
| C2 | `validation/landmarks.py` `run_ref_landmarks(seed=11)`, called without a seed | `ref_landmarks:landmark_errors` interval and σ_ref columns, `frame_errors` intervals, `landmark_sigma_ref`, `marking_summary` σ_ref and adequacy, marking rows of `ref_budget` | none used (`markSigmaRefTeeth*` declared, not in the manuscript) |
| C3 | `validation/diagnostics.py` `DEFAULTS["seed"] = 0` (two `FU.calibrate` calls), `imu_stage_estimator` calling `biomech.imu.calibration.fit` without a seed | `ref_diagnostics:mounting_folds`, `mounting_residual`, `mounting_spread`, `mounting_imu_stage` | none (`frameIntervalSd*` come from `frame_timing`, without randomness) |
| C4 | `validation/evaluate.py` `run_ref_fusion`, `_block_ci(d, sy.tS)` (default 0) | `ref_fusion:paired` `ci_lo`, `ci_hi` | none |
| C5 | `validation/stages_camerafree.py` `run_ref_camerafree`, `fit_e1(...)` without a seed | rows of the in-take fit (`E1`) in `cf_val_segments` and the non-inferiority rows | none (the used `cf*RmseOwn/Anchored/Optical` macros are the own model, the resets and the optics alone) |

The library defaults of `thin`, `run_ref_landmarks`, `calibration.fit` and `_block_ci` stay
for tests and direct calls, and no stage reaches them.

## 3. Seeds that feed paper numbers (F1 to F10)

These kept their literal values in the batch before r19 (decision of the study lead) and
became per-key streams of the study seed with one visible seed. Line numbers are those of
2026-11-23.

| Row | Where | Path to the results | Used macros affected |
|---|---|---|---|
| F1 | `validation/sync.py` `REG.init_xy(A_ct, S["CT"][sel])` | `ref_sync:sync`, `registration`, `clock_*`, and through the registration every later `ref_*` stage | Sensors `clockDrift*`, `clockDriftSe*`, `clockOffsetSe*` and through the registration nearly all Sensors validation macros, JNER `own*` / `aligned*` |
| F2 | `validation/evaluate.py` `TP.hold_bootstrap(..., seed=7)` in `run_ref_tip` | `ref_tip:tip_estimates` `se_*` → `tip_decision` → `ref_tip:landmarks` → `ref_quality`, `ref_landmarks`, `ref_kinematics`, `ref_fusion`, `ref_sampling`, `ref_camerafree` | Sensors `mark*`, `own*`, `aligned*`, `motionFrame*`, `dropout*`, `openImuQualisys*`, `cf*` (the draws matter only where a test is near its threshold) |
| F3 | `validation/evaluate.py` `QY.sigma_ref(...)` in `run_ref_quality` | `ref_quality:sigma_ref` → `ref_kinematics:budget` → `ref_budget:budget` `sigma_jts_corrected`, `ref_var_share` | Sensors `budgetJtsIncisorTasksP*`, `budgetShareIncisorTasksP*` |
| F4 | `validation/evaluate.py` `REG.init_xy`, alignment folds of `ref_kinematics` | `ref_kinematics:segments_aligned`, `frame_offsets` → `ref_agreement:features_aligned` (frames aligned, VD3) | Sensors and JNER `alignedIncisorP*`, `alignedRotationP*`, Sensors `motionFrame*`, `margin*Aligned*` |
| F5 | `validation/evaluate.py` `REG.init_xy`, `align_fold` of `ref_fusion` | `ref_fusion:dropout` / `segments` `*_aligned_*` | Sensors `dropoutOpticalHalfP*`, `dropoutPositionHalfP*` |
| F6 | `validation/fusion.py` `DEFAULTS["seed"] = 0` → `jtsmm.imu.fusion.calibrate(seed=)` (subsample above 6000 frames) | `ref_fusion:calibration`, every fused estimator, `imu_opening`, `dropout`, `derived:imu_lag` | Sensors `openImuQualisys*`, `dropout*`, `imuOptLag*`, `imuDrift*` |
| F7 | `validation/stages_camerafree.py` `REG.init_xy`, `align_fold` of `ref_camerafree` | `ref_camerafree:cf_val_segments` | Sensors `cfIncRmseOwnP*`, `cfOpenRmseAnchoredP*`, `cfOpenRmseOpticalP*` |
| F8 | `imu/analysis.py` `calibration.fit(...)` without a seed, dataset stage `imu` | `imu:calibration`, `imu:agreement`, cycles → `stats_imu`, `requirements`, and the in-take fit of `camerafree` → `camerafree_cohort` | JNER `imuPropSlope*`, `imuOpeningCycles`, `reqImuRmse`, `reqImuLoa*`, ICORR `cfOpenEOne`, `cfConRotETwoAEOne*`, the verdict of `cfOpenBound` |
| F9 | `labels/kappa.py` `DEFAULTS["seed"] = 20261029` | `labels_check:kappa` | JNER `labelKappaBoundary`, `labelKappaMax/Median/Min`, `labelKappaNoRest` |
| F10 | `validation/assoc_faults.py` runs `s = 0 … seeds−1` (`seeds: 10`), generator `_seed(fault, level, s)` | `ref_assoc` → `ref_assoc_cohort:limits`, `summary` | Sensors `fault*Tol`, `fault*Fail`, `faultBurstWrong` (`faultSeeds` = 10 is the count) |

The RANSAC starts (F1, F4, F5, F7) and the multi-start or subsampled fits (F6, F8) should
converge to the same optimum, so a new seed moves their numbers at the last digits at most.
F2, F3, F9 and F10 are Monte Carlo or resampling quantities whose printed values can move. The
seed-robustness audit measures both (§7).

## 4. Seeds outside the block

| Where | Why no declared key |
|---|---|
| ml: `seed: int = 42` defaults (`models/registry.py`, `fusion/late.py`, `models/gru.py`, `protocols/evaluate.py`, `protocols/variants.py`), fallbacks `doc.get("seed", 42)`, `kw.get("seed", 42)` | the ml stages pass `ctx.config.seed` (`biomech_stages.py`, `online/stage.py`), and the fallbacks equal the study seed. ML code stays under the ML equality gate |
| `imu/stage_camerafree.py` `LV.fit(..., {"n_boot": 0}, 0)` | no draw with `n_boot = 0` (point estimate only) |
| `qc/acquisition_cohort.py`, `qc/impedance.py`, `stats/*`, `timing/*`, `uncertainty/montecarlo.py`, `validation/agreement.py`, `validation/sampling.py`, `imu/lever.py`, `stats/waveforms.py` | already the study seed or the participant seed derived from it ([an07](an07_statistics.md), Seeds) |
| `testing/synth*.py`, `validation/synthetic.py`, `jtsmm/tools/mock_session.py`, `jtsmm.imu.fusion.simulate` | synthetic test fixtures, fixed seeds by design, no stored result |
| `optical/evaluation/image_quality.py` `np.random.normal` (unseeded) | bench script of the optical package, reached by no stage, not reproducible if used |
| `jtsmm.sync` | no randomness |

Not a seed but noted with it. `validation/trueness.py` loads
`experiments/system_checks/pnp_vs_triangulation/array_pose.py` by path, which is not hashed,
so a change there does not mark `ref_trueness` stale. `optical.config.loader.default_config_path`
prefers `~/optical.yaml` (not hashed) over the hashed `software/optical/etc/optical.yaml`.

## 5. BCa intervals of medians in the papers

Record of 2026-11-23 (integrity check, item B10). Of the 33 interval macros the manuscripts
use (JNER 10, ICORR 23, Sensors 0 with two participants), 14 were 95 % BCa intervals of a
median at n = 13, then from 4000 resamples with the study seed. JNER `reqImuRmse`. ICORR
`cfOpenEOne`, `cfOpenETwoA`, `cfOpenEThreeB`, `cfGeoETwoA`, `cfGeoEThree`,
`cfIncEFourOwnRot`, `cfIncEFourGenRot`, `cfIncEFourHingeRot` (`camerafree_cohort:cf_cohort`),
`cfOracleModel`, `cfOracleRotation`, `cfOracleTask` (`cf_oracle_cohort`), `cfFreeOpenETwoA`,
`cfFreeOpenEThree` (`derived:cf_free_motion`). The other 19 are Hodges–Lehmann shifts with the
exact Walsh-average interval (`cfCon*`, `cfOracleCon*`, `cfOpeningCon*`, `losoHl*`,
`fewShotHlHundred`, `dyncalPpHl`), ICC(3,1) with the F-based interval (`icc*`) and
proportional-bias slopes (`imuPropSlope*`).

The distribution-free order-statistic interval $[X_{(3)}, X_{(11)}]$ (coverage 97.75 % at
n = 13, the nearest conservative level) was computed from the per-participant values of run
r18a. It contained every BCa interval and would have widened all 14 (14 upper and 11 lower
ends), and it would have changed two verdicts against the 1.2° opening bound from *within* to
*compatible*, the in-take fit (`cfOpenEOne`, upper end 0.93 to 1.31) and the resets
(`cfOpenEThreeB`, 1.08 to 1.26). It was not adopted. The authors chose the exact bootstrap
interval of the median instead (D40), which keeps the BCa method of the papers, removes its
resampling noise and reproduced all 14 printed intervals ([an07](an07_statistics.md) §1.2).

## 6. Check of the batch

Record of 2026-11-23. `ref_sync`, `ref_trueness` and `ref_fusion` were run for s10 on the
pinned validation store of that day (v16) with the code before and after the batch. Every
table column and array was identical except the intended `ref_fusion:paired` `ci_lo` /
`ci_hi` (C4, seed 0 to 42). From the new intermediates the stored values recomputed exactly,
among them the clock SEs (clock drift uncertainty, VD19), the 15 `imu_opening` rows, the 50
`dropout` rows of the optics alone and the position fusion, the heading drift of every fold
and `pnp_precision`.

## 7. Declared seeds

Decision of 2026-11-23, extended to one visible seed on 2026-11-24.

- **Declaration.** Every seed of §2 and §3 sits in the `seeds:` block of `biomech.yaml`. A
  value is `study` (the key's own stream, `config.key_seed` =
  `SeedSequence(study_seed, spawn_key=(id of the key,))` with the id the first four bytes of
  the SHA-256 of the key name), an integer (used as is, as the seed audit does), or a list of
  these (one run per entry, a `study` entry is the spawned child of its position).
- **Reading.** A stage reads a seed only through `ctx.config.seed_of(key)` and declares the
  keys it reads (`@stage(seeds=...)`). The resolved values enter that stage's cache key, so a
  changed seed re-runs exactly the stages that read it and their downstream. An undeclared key
  raises `ConfigError`. The library functions on the path take the seed as a required argument
  (`synchronise(init_seed=)`, `run_ref_tip(boot_seed=)`, `run_ref_quality(sigma_seed=)`,
  `run_ref_kinematics(align_seed=)`, `aligned_pooled(seed=)`,
  `run_ref_fusion(seed=, align_seed=)`, `run_ref_camerafree(e1_seed=, align_seed=)`,
  `imu.analysis.analyse(seed=)`), and the parameter dicts of `validation.fusion.prepare`,
  `labels.kappa` and `assoc_faults.run_recording` raise without one. A seed set in a stage
  block (`stereo.seed`, `fusion.seed`, `faults.seeds`, `labels_check.seed`,
  `ref_diagnostics.seed`) is an error that names the `seeds:` key.
- **Tests.** `software/biomech/tests/test_seed_config.py` checks the declared values, that
  every stage declares exactly the keys its code reads, that only stage functions read seeds,
  that the key streams are distinct and fixed, and the cache-key behaviour.
- **Identity check** (2026-11-23, before one visible seed). One participant per study,
  single-threaded BLAS, the stages run with the code before and after the declaration with
  the literal values. Dataset (run r18, s01) `imu`, `acquisition` and `labels_check`
  identical. Validation (v16, s10) all 12 stage units identical, including the 116 arrays of
  `ref_fusion`. The new `ref_assoc_cohort:summary` column `seeds` gives 10, the earlier
  `max + 1`.
- **Seed robustness** (seed spread VD39, declared seeds of the dataset change log, defined
  before any value). Each seed that feeds a paper number is repeated with 20 seeds (42, then
  1 to 19) on the snapshot of a re-run (r19a, v17), one seed at a time with the later stages
  recomputed, reported per printed number as the value, the range over the 20 seeds and
  whether the printed value or interval changes. No printed verdict of JNER, ICORR or Sensors
  depended on the seed, and the one Sensors value with a large spread is printed with one
  decimal. These spreads are the yardstick for the values that moved when one
  visible seed replaced the literals (r20a, v18).

## See also

- [an07](an07_statistics.md): statistics, Seeds and §1.2 (exact interval of a median)
- [Analysis README and glossary of codes](README.md#glossary-of-codes)
- [Dataset-study change log](../../experiments/dataset_study/change_log.md) and
  [validation-study change log](../../experiments/jtsmm_validation/change_log.md)

<!-- docs-reviewed: 2026-12-17 -->
