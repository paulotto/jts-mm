<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# J33 B7 / B10: literal seeds in the hashed analysis code, and BCa medians at small n

Prepared 2026-11-23 for the next planned re-run (r19 / r19a / v17), J33 B7 and B10.
Nothing was re-run or frozen. The pinned snapshots r18 / r18a / v16 (code hash
`a3dd8d526c3e7f5a`) are unchanged; with this batch the working tree computes code hash
`d46f1b6bd8806f99` (dataset group `896fad3e1aa7135b`, validation group `8378d788c11092c5`;
as of 2026-11-23, any further edit of a hashed file changes them), so every pinned snapshot is "not current with the code" until r19 / r19a / v17 are frozen
(B7 item 3, `biomech.config.check_snapshot_code`).

## 1. Scope and method

Hashed analysis code = `biomech.pipeline.hashed_files()` after B7 item 1 (biomech without
presentation, jtsmm `config`, `emg`, `imu`, `io`, **`sync`** and the single files, the ml
plugin, and now the **`optical`** package with `software/optical/etc/optical.yaml`), 243 files.
Searched for every RNG construction (`default_rng`, `RandomState`, `np.random.*`, `seed=`,
`random_state=`, `Rotation.random`, `stats.bootstrap`, sklearn splitters) and, with an AST
scan, for every call of a seed-taking function that does not pass the seed (so the literal
default decides). A seed counts as *literal* when the value that reaches the generator in a
stage run is a constant in the code, not the study seed (`seed: 42` in each `study.yaml`,
`StudyConfig.seed`, reaching stages as `ctx.config.seed` or the per-participant
`ctx.seed = participant_seed(config.seed, pid)`).

"Feeds a paper macro" = the seeded output reaches, directly or through downstream stages
or `derived:` tables, a macro that the JNER (238), ICORR (81) or Sensors (136) manuscript
uses (`scripts/audit_recompute/paper_macros.inventory`, the `numbers_*.yaml` sources).
Declared but unused macros are noted, not counted.

## 2. Changed to the study seed (no used paper macro depends on them)

| # | Where (before) | Seeded quantity | Outputs that change at r19 | Paper macros |
|---|---|---|---|---|
| C1 | `qc/stereo_cal.py` `DEFAULTS["seed"] = 0`, used by `stages.py` `acquisition` (`sc.thin`) | which 60 000 corner pairs enter the in-use epipolar statistics | `acquisition:calibration` `epipolar_median_px`, `epipolar_p95_px`, `reprojection_median_px`, `depth_median_mm`, `n_points`; the same columns in `acquisition_cohort:per_session` | none (`acqEpiOwnMax` / `acqEpiForeignMin` come from the cross test, which already used the study seed; `derived:cal_check` reads only `stored` / `day_index`) |
| C2 | `validation/landmarks.py` `run_ref_landmarks(seed=11)`, called without a seed from `validation/stages.py` `ref_landmarks` | block bootstrap of the hold locals and Y; Monte-Carlo σ_ref per landmark | `ref_landmarks:landmark_errors` `e_*_lo/hi_mm`, `e_lo/hi_mm`, `sigma_ref_mm`, `ratio`; `frame_errors` `angle_lo/hi_deg`, `origin_lo/hi_mm`; `landmark_sigma_ref`; `marking_summary` `sigma_ref_teeth_mm`, `sigma_ref_condyle_mm`, `adequacy_teeth`; `ref_budget` marking rows (`part = marking`), `marking_gap` (`sigma_ref_teeth_mm`) | none used (`markSigmaRefTeeth*` declared, not in the manuscript; the used `mark*` macros are point estimates; the used `budget*` macros are `part = motion`) |
| C3 | `validation/diagnostics.py` `DEFAULTS["seed"] = 0` (two `FU.calibrate` calls) and `imu_stage_estimator` calling `biomech.imu.calibration.fit` without a seed (0) | calibrate's frame subsample and RANSAC pairs; the multi-start initial mountings | `ref_diagnostics:mounting_folds`, `mounting_residual`, `mounting_spread`, `mounting_imu_stage` | none (the used `frameIntervalSd*` come from `frame_timing`, which has no RNG) |
| C4 | `validation/evaluate.py` `run_ref_fusion`: `_block_ci(d, sy.tS)` (default 0) | block bootstrap of the paired differences fused − optical | `ref_fusion:paired` `ci_lo`, `ci_hi` | none |
| C5 | `validation/stages_camerafree.py` `run_ref_camerafree`: `fit_e1(...)` without a seed (0) | multi-start initial mountings of the E1 calibration | `ref_camerafree` rows of estimator `E1` (`cf_val_segments`, the non-inferiority rows) | none (the used `cf*RmseOwn/Anchored/Optical` macros are E4own, E3b, F0) |

How they take the study seed now: C1 `stereo.seed: null` = the study seed (`ctx.config.seed`;
a value in the study file still overrides); C2 `seed=int(ctx.config.seed)` from the stage;
C3 `seed: null`, the stage sets `p["seed"] = ctx.config.seed`, a direct call without it raises
(`diagnostics._seed`); C4 `run_ref_fusion(..., seed=)` is a required keyword, the stage passes
`ctx.config.seed`; C5 `fit_e1(..., seed=seed)` with the stage's study seed. The library
defaults of `thin`, `run_ref_landmarks`, `calibration.fit` and `_block_ci` stay (tests and
direct calls); no stage reaches them any more.

## 3. Flagged, not changed: a used paper macro depends on them (lead's decision)

| # | Where | Seeded quantity | Stage / table / column path | Used macros affected |
|---|---|---|---|---|
| F1 | `validation/sync.py:1289` `REG.init_xy(A_ct, S["CT"][sel])` (default 0) | RANSAC frame pairs of the closed-form X/Y_CT start of the clock fine fit | `ref_sync:sync`, `registration`, `clock_*` and through the registration every later `ref_*` stage | Sensors `clockDrift*`, `clockDriftSe*`, `clockOffsetSe*` and, through X/Y, essentially all Sensors validation macros; JNER `own*` / `aligned*` |
| F2 | `validation/evaluate.py:183` `TP.hold_bootstrap(..., seed=7)` in `run_ref_tip` | hold bootstrap of the tip-estimate covariances | `ref_tip:tip_estimates` `se_*` → `verify_own` / `decide` → `tip_decision` → `ref_tip:landmarks` → `ref_quality`, `ref_landmarks`, `ref_kinematics`, `ref_fusion`, `ref_sampling`, `ref_camerafree` | Sensors `mark*`, `own*`, `aligned*`, `motionFrame*`, `dropout*`, `openImuQualisys*`, `cf*` (the covariances enter the verification and the decision; the draws matter only where a test is near its threshold) |
| F3 | `validation/evaluate.py:453` `QY.sigma_ref(...)` (default 0) in `run_ref_quality` | Monte-Carlo marker noise draws | `ref_quality:sigma_ref` → `ref_kinematics:budget` → `ref_budget:budget` `sigma_jts_corrected`, `ref_var_share` | Sensors `budgetJtsIncisorTasksP*`, `budgetShareIncisorTasksP*` |
| F4 | `validation/evaluate.py:621, 728, 775` `REG.init_xy` (default 0), frame alignment folds of `ref_kinematics` | RANSAC start of the VD3 alignment per leave-one-task-out fold | `ref_kinematics:segments_aligned`, `frame_offsets`, arrays → `ref_agreement:features_aligned` | Sensors and JNER `alignedIncisorP*`, `alignedRotationP*`; Sensors `motionFrame*`, `margin*Aligned*` |
| F5 | `validation/evaluate.py:1061` `REG.init_xy` (default 0), `align_fold` of `ref_fusion` | same, for the fusion folds | `ref_fusion:dropout` / `segments` `*_aligned_*` | Sensors `dropoutOpticalHalfP*`, `dropoutPositionHalfP*` |
| F6 | `validation/fusion.py:75` `DEFAULTS["seed"] = 0` → `jtsmm.imu.fusion.calibrate(seed=)` | calibrate's frame subsample (> 6000 frames) and RANSAC pairs of the X start | `ref_fusion:calibration` (lag, drift), every fused estimator, `imu_opening`, `dropout`; `derived:imu_lag` | Sensors `openImuQualisys*`, `dropout*`, `imuOptLag*`, `imuDrift*` |
| F7 | `validation/stages_camerafree.py:269` `REG.init_xy` (default 0), `align_fold` of `ref_camerafree` | same, for the camera-free folds | `ref_camerafree:cf_val_segments` | Sensors `cfIncRmseOwnP*`, `cfOpenRmseAnchoredP*`, `cfOpenRmseOpticalP*` |
| F8 | `imu/analysis.py:182` `calibration.fit(...)` without a seed (0), dataset `imu` stage | multi-start initial mountings (Park–Martin pairs, random starts) | `imu:calibration`, `imu:agreement`, cycles → `stats_imu`, `requirements`; `camerafree` E1 (`_calibration_e1`) → `camerafree_cohort` | JNER `imuPropSlope*`, `imuOpeningCycles`, `reqImuRmse`, `reqImuLoa*`; ICORR `cfOpenEOne`, `cfConRotETwoAEOne*`, `cfOpenBound` verdict |
| F9 | `labels/kappa.py:58` `DEFAULTS["seed"] = 20261029` | which windows the second labeller sees | `labels_check:kappa` | JNER `labelKappaBoundary`, `labelKappaMax/Median/Min`, `labelKappaNoRest` |
| F10 | `validation/assoc_faults.py:181` runs `s = 0 … seeds−1` (`seeds: 10`), generator `_seed(fault, level, s)` | the injected faults of every replay | `ref_assoc` runs → `ref_assoc_cohort:limits`, `summary` | Sensors `fault*Tol`, `fault*Fail`, `faultBurstWrong` (`faultSeeds` = 10 is the count) |

Recommendation for the lead: these are the outputs whose numbers would move at r19 if their
seeds took the study seed. F1, F4, F5, F7 (RANSAC starts) and F6 / F8 (multi-start or
subsampled fits) should converge to the same optimum, so the change is expected at the last
digits only; F2, F3, F9 and F10 are Monte-Carlo / resampling quantities whose printed values
can move. Either change them in the r19 batch and accept the moves (each re-checked by
`recompute_used`), or keep them as fixed, documented constants (the output check and the integrity procedure) and record them
as `const:` parameters (B5).

## 4. Not changed, not literal in effect

| Where | Why |
|---|---|
| ml: `seed: int = 42` defaults (`models/registry.py`, `fusion/late.py`, `models/gru.py`, `protocols/evaluate.py`, `protocols/variants.py`), `config/loader.py` / `schema.py` fallback `doc.get("seed", 42)`, `kw.get("seed", 42)` in `_run_fold` | the ml stages pass `ctx.config.seed` (`biomech_stages.py:270`, `online/stage.py:255`); the fallbacks equal the study seed (42), so no number depends on the literal. The dataset config seed is not used by the stage path. ML code stays under the ML equality gate. |
| `imu/stage_camerafree.py:149` `LV.fit(..., {"n_boot": 0}, 0)` | inert: with `n_boot = 0` no draw is made (point estimate only) |
| `qc/acquisition_cohort.py` (`thin(..., seed)`, `sensitivity(..., seed + k)`), `qc/impedance.py`, `stats/*`, `timing/*`, `uncertainty/montecarlo.py`, `validation/agreement.py`, `validation/sampling.py`, `imu/lever.py`, `stats/waveforms.py` (`np.random.seed(seed)`) | already the study seed or the participant seed derived from it |
| `testing/synth*.py`, `validation/synthetic.py`, `jtsmm/tools/mock_session.py`, `jtsmm.imu.fusion.simulate` | synthetic fixtures: fixed seeds by design (reproducible test data), no stored result |
| `optical/evaluation/image_quality.py:128` `np.random.normal` (unseeded, global) | bench evaluation script of the optical package (marker-size / image-quality study), not reached by any stage; note: not reproducible if ever used |
| `jtsmm.sync` | no RNG |

Related, not a seed: `validation/trueness.py` loads
`experiments/system_checks/pnp_vs_triangulation/array_pose.py` by path, which is not hashed (a change
there does not mark `ref_trueness` stale); and `optical.config.loader.default_config_path`
prefers `~/optical.yaml` (not hashed; absent on this machine) over the hashed
`software/optical/etc/optical.yaml`.

## 5. B10: BCa intervals of medians at n ≤ 13 in the three papers

Counted every macro whose `\num…CI` variant a manuscript uses (33 keys): JNER 10, ICORR 23,
Sensors 0 (n = 2 participants, no cohort intervals). Of these, **14 are 95 % BCa intervals of
a median** (`stats.core.describe(stat="median")`, 4000 resamples, study seed), all at n = 13:

- JNER 1: `reqImuRmse` (requirements, median IMU opening RMSE).
- ICORR 13: `cfOpenEOne`, `cfOpenETwoA`, `cfOpenEThreeB`, `cfGeoETwoA`, `cfGeoEThree`,
  `cfIncEFourOwnRot`, `cfIncEFourGenRot`, `cfIncEFourHingeRot` (`camerafree_cohort:cf_cohort`),
  `cfOracleModel`, `cfOracleRotation`, `cfOracleTask` (`cf_oracle_cohort`),
  `cfFreeOpenETwoA`, `cfFreeOpenEThree` (`derived:cf_free_motion`).

The other 19 CI macros are not BCa medians: Hodges–Lehmann shifts with the exact Walsh-average
order-statistic interval (`cfCon*`, `cfOracleCon*`, `cfOpeningCon*`, `losoHl*`,
`fewShotHlHundred`, `dyncalPpHl`; already distribution-free), ICC(3,1) with the F-based
interval (`icc*`), and the proportional-bias regression slopes (`imuPropSlope*`).

Estimate with the distribution-free order-statistic interval (n = 13: `[X(3), X(11)]`,
coverage 97.75 %; no exact 95 % level exists at n = 13, the nearest conservative one), from
the per-participant values of r18a (the stored BCa bounds reproduce exactly from the same
values with the study seed):

| Paper | Macro | Median | BCa (printed) | Order statistic |
|---|---|---|---|---|
| JNER | reqImuRmse | 0.8 | [0.5, 1.2] | [0.5, 1.4] |
| ICORR | cfFreeOpenEThree | 1.04 | [0.84, 1.37] | [0.81, 1.43] |
| ICORR | cfFreeOpenETwoA | 1.08 | [0.81, 1.13] | [0.67, 1.24] |
| ICORR | cfGeoEThree | 2.0 | [1.4, 2.6] | [1.0, 2.7] |
| ICORR | cfGeoETwoA | 4.1 | [2.9, 5.8] | [2.7, 6.1] |
| ICORR | cfIncEFourGenRot | 5.3 | [4.1, 6.2] | [3.9, 6.4] |
| ICORR | cfIncEFourHingeRot | 5.8 | [4.5, 6.7] | [4.3, 7.6] |
| ICORR | cfIncEFourOwnRot | 4.3 | [3.4, 6.5] | [2.9, 6.8] |
| ICORR | cfOpenEOne | 0.83 | [0.57, 0.93] | [0.52, 1.31] |
| ICORR | cfOpenEThreeB | 0.88 | [0.77, 1.08] | [0.70, 1.26] |
| ICORR | cfOpenETwoA | 0.78 | [0.74, 0.87] | [0.71, 0.90] |
| ICORR | cfOracleModel | 2.5 | [1.9, 2.8] | [1.9, 2.9] |
| ICORR | cfOracleRotation | 1.9 | [1.5, 2.3] | [1.3, 2.5] |
| ICORR | cfOracleTask | 4.3 | [3.6, 5.9] | [3.6, 6.3] |

Result: **all 14 printed intervals would change** (14 upper bounds, 11 lower bounds; every
order-statistic interval contains the BCa one, i.e. it is wider, as expected at n = 13 with
97.75 % coverage). Two pre-registered verdicts against the 1.2° opening bound
(`stats/cohort_camerafree.verdict`) would change from *within* (upper bound below 1.2°) to
*compatible* (median below, upper bound above): **E1** (`cfOpenEOne`, 0.93 → 1.31) and **E3b**
(`cfOpenEThreeB`, 1.08 → 1.26). E2a stays within (0.90). The incisor verdicts (2 mm) do not
change (lower bounds stay above 2 mm; oracle rows stay compatible / inconclusive).

Recommendation (as proposed): keep the BCa interval for the submitted papers and report the
seed spread with it (J32.2: the BCa end of a tied median can move with the resampling seed,
e.g. `cfDetPrecision`); switch to the order-statistic interval only for new papers or at a
revision, where the two verdict changes above must then be reported. The estimate was
computed ad hoc (no script kept) from `camerafree_cohort:cf_participant`,
`cf_oracle_participant`, `camerafree:cf_rotation` / `cf_translation`,
`camerafree_cohort:cf_generic` and `imu:agreement` (`open_close`, `rmse_quat_deg`) of r18a.

## 6. Check of the batch (audit intermediates, 2026-11-23)

`ref_sync`, `ref_trueness` and `ref_fusion` were run for s10 on the v16 upstream with the
HEAD code (a244336a) and with this batch: every existing table column and array is identical,
except the intended `ref_fusion:paired` `ci_lo` / `ci_hi` (C4, seed 0 → 42). From the new
intermediates alone the stored values recompute exactly: the VD19 clock SEs
(`drift_from_windows` on `ref_sync:clock_windows`, role `chosen`), all 15 `imu_opening` rows
(n, RMSE, bias, SD), all 50 F0 / F2P `dropout` rows (`incisor_aligned_rms_mm` and n),
`drift_heading_deg_min` of every fold and body (`calibration_detail`), and `pnp_precision`
(`sd_z_mm` far = 1.269702, as v16) from `pnp_precision__NN__*`. The heading-residual slope
agrees with the stored drift within 0.03 deg/min in 8 of 10 folds (free motion 0.08 and
0.39 deg/min: the stored value is the joint robust fit).

## 7. Declared seeds (decision 2026-11-23)

Every seed of §2 and §3 now sits in the `seeds:` block of `software/biomech/biomech/etc/biomech.yaml`
with the value it had: F1-F10 as integers (`sync_init_xy: 0`, `tip_hold_bootstrap: 7`,
`sigma_ref_mc: 0`, `kinematics_align_init_xy: 0`, `fusion_align_init_xy: 0`,
`fusion_calibrate: 0`, `camerafree_align_init_xy: 0`, `assoc_fault_runs: [0, ..., 9]`,
`imu_calibration_fit: 0`, `label_kappa_windows: 20261029`) and C1-C5 as `study`
(`stereo_thin`, `landmarks_bootstrap`, `mounting_audit`, `fusion_paired_ci`,
`camerafree_e1_fit`). A stage reads a seed only with `ctx.config.seed_of(key)` and declares the
keys it reads (`@stage(seeds=...)`); the resolved values enter that stage's cache key, so a
changed seed re-runs exactly the stages that read it and their downstream. A key that is not
declared raises `ConfigError`; the library functions on the path take the seed as a required
argument (`synchronise(init_seed=)`, `run_ref_tip(boot_seed=)`, `run_ref_quality(sigma_seed=)`,
`run_ref_kinematics(align_seed=)`, `aligned_pooled(seed=)`, `run_ref_fusion(seed=, align_seed=)`,
`run_ref_camerafree(e1_seed=, align_seed=)`, `imu.analysis.analyse(seed=)`, and the parameter
dicts of `validation.fusion.prepare`, `labels.kappa` and `assoc_faults.run_recording` raise
without one). Setting a seed in a stage block (`stereo.seed`, `fusion.seed`, `faults.seeds`,
`labels_check.seed`, `ref_diagnostics.seed`) is an error that names the `seeds:` key.
`tests/test_seed_config.py` checks the values, that every stage declares exactly the keys its
code reads, that only stage functions read seeds, and the cache-key behaviour.

**Identity check** (2026-11-23, one participant per study, single-threaded BLAS, the pinned
upstream read with `BIOMECH_ALLOW_STALE_SNAPSHOT=1` and the live `seeds:` block injected into
the snapshot configuration): each stage was run with the working tree before this change
(frozen copy) and after it, and every table (exact `assert_frame_equal`) and array compared.
Dataset (r18, s01): `imu`, `acquisition`, `labels_check` identical. Validation (v16, s10):
`ref_sync`, `ref_tip`, `ref_quality`, `ref_kinematics`, `ref_landmarks`, `ref_camerafree`,
`ref_diagnostics`, `ref_fusion` (all 116 arrays), `ref_assoc` identical (12 stage units, 0 differences); the new `ref_assoc_cohort:summary` `seeds` (distinct run seeds of the fault replays) gives 10 as the old `max + 1`.

**Seed robustness** (VD39 / D41, definitions in both change logs before any value):
`scripts/audit_recompute/seed_robustness.py`, run after r19 / r19a / v17.
Smoke test on r18a (stale code, live seeds injected): `label_kappa_windows`, gate + seeds 42
and 1, 3.5 min wall; the gate reproduced `labels_check`, 0 resolution errors, and the printed
`labelKappaMedian` / `labelKappaMin` / `labelKappaMax` change with the seed (0.72 → 0.73,
0.62 → 0.64, 0.85 → 0.84 / 0.87). Output of the smoke test:
`data/analysis/icorr2027/sensitivity/reporting_population/audit/seed_robustness_r18a_smoke.*`
(not a result of record; deleted 2026-11-23).
