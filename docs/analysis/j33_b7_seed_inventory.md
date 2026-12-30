<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# j33_b7 — Random seeds of the analysis (seed inventory)

Some methods of the analysis draw random numbers. This page lists each of them, the results it
influences and whether a number in a paper depends on it. Read it when you want to reproduce the
published numbers or check that none of them is a product of chance.

**What a seed is.** A computer creates random numbers from a start value, the seed. The same seed
gives the same numbers, so a result can be repeated exactly. A result is trustworthy when another
seed gives nearly the same value.

**Why the analysis needs random numbers**

| Method | Idea | Effect of another seed |
|---|---|---|
| Bootstrap | draw the data again many times to see how much a result varies | moves the interval slightly |
| Monte Carlo | add simulated noise many times to see its effect | moves the estimate slightly |
| Random start of a fit | start the search for the best fit at several points | none, if all starts find the same fit |
| Subsample | use part of a large data set | moves the last digits |

**How it works here.** One number, the study seed 42 in `study.yaml`, decides everything. Each
method below has a key in the `seeds:` block of `software/biomech/biomech/etc/biomech.yaml`, and
each key gets its own independent stream of random numbers from the study seed. The seeds of the
general statistics are described in [an07](an07_statistics.md).

**At a glance**

| Row | Key | Stage | What is random | Paper number |
|---|---|---|---|---|
| C1 | `stereo_thin` | `acquisition` | corner pairs used for the stereo check | no |
| C2 | `landmarks_bootstrap` | `ref_landmarks` | bootstrap and noise draws per landmark | no |
| C3 | `mounting_audit` | `ref_diagnostics` | subsample and starts of the mounting check | no |
| C4 | `fusion_paired_ci` | `ref_fusion` | bootstrap of the difference fused − optical | no |
| C5 | `camerafree_e1_fit` | `ref_camerafree` | starts of the in-take fit | no |
| F1 | `sync_init_xy` | `ref_sync` | start of the clock and registration fit | yes |
| F2 | `tip_hold_bootstrap` | `ref_tip` | bootstrap of the pointer-tip uncertainty | yes |
| F3 | `sigma_ref_mc` | `ref_quality` | simulated marker noise | yes |
| F4 | `kinematics_align_init_xy` | `ref_kinematics` | start of the frame alignment per fold | yes |
| F5 | `fusion_align_init_xy` | `ref_fusion` | the same for the fusion folds | yes |
| F6 | `fusion_calibrate` | `ref_fusion` | subsample and starts of the IMU calibration | yes |
| F7 | `camerafree_align_init_xy` | `ref_camerafree` | start of the alignment of the camera-free folds | yes |
| F8 | `imu_calibration_fit` | `imu`, `camerafree` | starts of the IMU calibration | yes |
| F9 | `label_kappa_windows` | `labels_check` | windows shown to the second labeller | yes |
| F10 | `assoc_fault_runs` (ten entries) | `ref_assoc` | faults injected into each replay | yes |

Stages that begin with `ref_` belong to the validation study, the others to the dataset study.

## 1. Scope and method

The inventory was made on 2026-11-23. It covers all code that can change a result, in the packages
biomech, jtsmm, ml and optical. A search found every place that creates random numbers. An
automatic scan found every call that forgot to pass a seed.

A seed counts as feeding a paper number when its result reaches a number printed in the JNER,
ICORR or Sensors manuscript, directly or through later stages.

Before the inventory, some methods used a fixed number written in the code instead of the study
seed. §2 and §3 state that earlier value, because older snapshots were computed with it.

## 2. Seeds without a paper number (C1 to C5)

These methods took the study seed itself from run r19 on (v17 for the validation study), and
their own stream since run r20 / v18.

| Row | Where in the code | Results that depend on it | Before r19 |
|---|---|---|---|
| C1 | `qc/stereo_cal.py` | epipolar, reprojection and depth statistics in `acquisition:calibration` | 0 |
| C2 | `validation/landmarks.py` | intervals and reference uncertainty of the landmark errors | 11 |
| C3 | `validation/diagnostics.py` | the `mounting_*` tables of `ref_diagnostics` | 0 |
| C4 | `validation/evaluate.py` | interval columns of `ref_fusion:paired` | 0 |
| C5 | `validation/stages_camerafree.py` | rows of the in-take fit (E1) in `cf_val_segments` | 0 |

## 3. Seeds that feed paper numbers (F1 to F10)

These methods used fixed values until r19a / v17, and their own stream of the study seed since
r20 / v18. The last column gives the macro names of the paper numbers without the leading
`num`. A star stands for several names.

| Row | Where in the code | Until r19a / v17 | Paper numbers that depend on it |
|---|---|---|---|
| F1 | `validation/sync.py` | 0 | Sensors `clockDrift*`, `clockDriftSe*`, `clockOffsetSe*`, nearly all validation numbers. JNER `own*`, `aligned*` |
| F2 | `validation/evaluate.py`, `run_ref_tip` | 7 | Sensors `mark*`, `own*`, `aligned*`, `motionFrame*`, `dropout*`, `openImuQualisys*`, `cf*` |
| F3 | `validation/evaluate.py`, `run_ref_quality` | 0 | Sensors `budgetJtsIncisorTasksP*`, `budgetShareIncisorTasksP*` |
| F4 | `validation/evaluate.py`, folds of `ref_kinematics` | 0 | Sensors and JNER `alignedIncisorP*`, `alignedRotationP*`. Sensors `motionFrame*`, `margin*Aligned*` |
| F5 | `validation/evaluate.py`, folds of `ref_fusion` | 0 | Sensors `dropoutOpticalHalfP*`, `dropoutPositionHalfP*` |
| F6 | `validation/fusion.py` | 0 | Sensors `openImuQualisys*`, `dropout*`, `imuOptLag*`, `imuDrift*` |
| F7 | `validation/stages_camerafree.py` | 0 | Sensors `cfIncRmseOwnP*`, `cfOpenRmseAnchoredP*`, `cfOpenRmseOpticalP*` |
| F8 | `imu/analysis.py` | 0 | JNER `imuPropSlope*`, `imuOpeningCycles`, `reqImuRmse`, `reqImuLoa*`. ICORR `cfOpenEOne`, `cfConRotETwoAEOne*`, `cfOpenBound` |
| F9 | `labels/kappa.py` | 20261029 | JNER `labelKappaBoundary`, `labelKappaMax`, `labelKappaMedian`, `labelKappaMin`, `labelKappaNoRest` |
| F10 | `validation/assoc_faults.py` | runs 0 to 9 | Sensors `fault*Tol`, `fault*Fail`, `faultBurstWrong` |

- **F1, F4, F5, F6, F7 and F8** are starts or subsamples of a fit. All starts should lead to the
  same best fit, so a new seed moves the last digits at most.
- **F2, F3, F9 and F10** are simulations or random samples. Their values can move with the seed.
- F2 reaches later results only where a test about the pointer tip is close to its threshold.
- The ten replays of F10 are ten separate streams.

§7 states how much the numbers really move.

## 4. Seeds outside the block

| Where | Why it needs no key |
|---|---|
| Decoding (`software/ml`) | receives the study seed from its stages |
| General statistics, timing, impedance, sampling checks | already use the study seed or the participant seed made from it |
| Camera-free lever-arm fit (`imu/stage_camerafree.py`) | makes no random draw |
| Synthetic test data | fixed seeds on purpose, no published result |
| Bench script `optical/evaluation/image_quality.py` | used by no stage. It has no seed, so it is not reproducible |
| Synchronization (`jtsmm.sync`) | uses no random numbers |

> [!NOTE]
> A file `~/optical.yaml` in your home folder replaces the optical settings of the repository, and
> the check for stale results does not notice it. Remove it before you reproduce results.

## 5. BCa intervals of medians in the papers

Record of 2026-11-23. The check of the seeds raised a second question. The confidence interval of
a median came from 4000 random resamples (BCa bootstrap), so its ends moved slightly with the
seed. Fourteen intervals in the papers were of this kind, one in JNER (`reqImuRmse`) and 13 in
ICORR.

Two replacements without random numbers were compared, with 13 participants each.

| Method | Idea | Result |
|---|---|---|
| Order statistics | take the 3rd and the 11th of the sorted values as the ends | coverage 97.75 %, wider in all 14 cases |
| Exact bootstrap | compute the limit of infinitely many resamples | reproduced all 14 printed intervals |

The order-statistic interval would have changed two camera-free verdicts against the 1.2° bound of
the opening angle from *within* to *compatible*. The upper end of the in-take fit would have moved
from 0.93° to 1.31°, that of the resets from 1.08° to 1.26°.

The authors chose the exact bootstrap interval (D40). It keeps the method of the papers and
removes the random part. The formula is in [an07 §1.2](an07_statistics.md).

## 6. Check of the batch

Record of 2026-11-23. The code before and after the change of C1 to C5 was run on the same
recording (s10, stages `ref_sync`, `ref_trueness` and `ref_fusion`). All tables and arrays were
identical, except the interval of C4 that was meant to change.

## 7. Declared seeds

**Rules for the code**

- A stage gets a seed only with `ctx.config.seed_of(key)` and names the keys it reads. An unknown
  key is an error, never a silent default.
- The seed is part of the fingerprint of a result. A changed seed therefore makes exactly the
  stages stale that use it, and everything after them.
- A key accepts three kinds of values.

| Value in `seeds:` | Meaning |
|---|---|
| `study` | the key's own stream from the study seed (default) |
| an integer | this number as the seed |
| a list | one run per entry |

The stream of a key is `SeedSequence(study_seed, spawn_key=(id,))` of NumPy. The `id` is the
number formed by the first four bytes (little-endian) of the SHA-256 hash of the key name.

**How much the numbers move.** Every seed that feeds a paper number was repeated with 20 values
(42 and 1 to 19), one seed at a time, on the snapshots `r19a` and `v17`. The later stages were
computed again each time. No verdict in JNER, ICORR or Sensors depended on the seed. One Sensors
value varied more than the others and is therefore printed with one decimal.

To repeat this check, use `scripts/audit_recompute/seed_robustness.py`. The rules above are tested
by `software/biomech/tests/test_seed_config.py`.

## See also

- [an07](an07_statistics.md): bootstrap, Monte Carlo and the exact interval of a median.
- [an08 §1](an08_results_api_and_export.md#1-run-api-biomechpipeline): when a result is stale.
- [Dataset-study change log](../../experiments/dataset_study/change_log.md), entry D42.
- [Validation-study change log](../../experiments/jtsmm_validation/change_log.md), entries VD39 and
  VD41.

<!-- docs-reviewed: 2026-12-30 -->
