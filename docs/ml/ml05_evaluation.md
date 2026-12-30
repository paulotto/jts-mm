<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# ml05 — Evaluation

The metrics, the run folders, `ml eval`, the comparison table and the exploratory outputs of the
stage `ml_eval`. Code: `ml/evaluation/` (metrics, evaluate, compare, plots, diagnostics),
`ml/training/artifacts.py`, `ml/protocols/variants.py`.

## At a glance

| Item | As built |
|------|----------|
| Headline metric | balanced accuracy per fold or subject |
| Selection metric | macro-F1 over the classes present in the true labels |
| Timing metrics | detection latency per onset, false activations at rest |
| Exploratory outputs of `ml_eval` | fusion diagnostics, block permutation importance, decoding variants (late fusion, reduced EMG, one muscle group left out, few-shot calibration) |
| Results of the dataset study | §9, with the formulas in [`an05`](../analysis/an05_timing_and_onsets.md) §5 |

## 1. Metrics

| Metric | Role |
|--------|------|
| Balanced accuracy | headline per fold or subject (mean recall per class) |
| Macro-F1 | over the classes present in the true labels. The one scorer for search and early stopping |
| Accuracy, weighted F1 | reported, never used for selection (REST dominates) |
| Cohen's κ, MCC | agreement beyond the class prior |
| Macro AUROC, average precision per class | need `predict_proba` (`train.probability: true`) |
| Precision, recall, F1 and support per class | which motions fail |
| Detection latency | per REST→class onset, the first time the prediction holds the class for 2 windows, searched from 0.5 s before the onset. Median in ms (negative = early) and the detected share. Onset, search range and the 2-window run stay inside one segment (same take and phase, no step between window ends above 2 strides), so a phase edge or dropped windows never create or confirm an onset (`evaluate.latency`) |
| False activations | rest-phase windows predicted as movement, as a share and as events per minute |
| `free_*` | balanced accuracy and macro-F1 on the held-out unit's `free_motion` |

Across folds the page reports the mean and the sample SD (ddof = 1). With a single fold the SD is
undefined (null).

## 2. Confusion matrices

Rows are true classes, columns predicted classes, in id order. Counts and row-normalized panels
go to `confusion_matrix.png`, the counts to `confusion_matrix.csv`. Patterns worth reading are
OPEN↔CLOSE (amplitude, not direction), LEFT↔RIGHT (side channels not separated) and a collapse
into REST.

## 3. Run directory

```
<stamp>_<model>_<feature set>_<protocol>_<hash>/
├── config.effective.yaml   source config file + effective train settings
├── seeds.json, env.json, git_commit.txt
├── dataset_ref.json        dataset path, summary, build config hash
├── metrics.json            pooled metrics, per-fold metrics, mean, std (ddof = 1)
├── classification_report.txt, confusion_matrix.{png,csv}, per_class_f1.png
├── summary.json            model, feature_set, protocol, test units, best params, aggregate
└── per_fold/fold_<k>/
    ├── metrics.json        fold metrics + latency, false activations, free_*, fit info
    ├── predictions.npz     indices, y_true, y_pred, y_proba, t_end_us, groups
    │                       [free_indices, free_pred]
    └── model.joblib        fitted model (all models, the GRU included)
```

`indices` are row indices into the training `dataset.npz`. Predictions are never matched by time
stamp, because pooled takes share the range of the master clock.

## 4. `ml eval`

```bash
ml eval --run RUN                       # pooled metrics from the saved fold predictions
ml eval --run RUN --dataset DS          # reload every fold model, re-score its rows (by index)
ml eval --model-path M --dataset DS --feature-set emg+imu   # one model on every window
ml eval --compare RUNS                  # same as ml train --compare
```

`--run --dataset` checks that the indices exist and that the labels at those rows equal the saved
`y_true`. Otherwise it fails (wrong dataset). Runs without indices are refused with a message to
retrain. `--model-path` also scores the model's own training windows, so it is not a
cross-validated score. The output goes to `<run>/eval/` or `paths.evals_dir/<stamp>_<name>/`,
or to `--out-dir`.

## 5. Comparison

`ml train --compare RUNS` writes `comparison.md` and `.csv` (model, feature set, protocol, fold
mean ± SD of every scalar metric) and `per_class_f1.png` (best run per model). Rank by macro-F1 or
balanced accuracy within one protocol only. Prefer the simpler model when the difference is
within the fold SD. Mark results of a bidirectional GRU as offline only.

## 6. Exploratory diagnostics (stage `ml_eval`)

These outputs help to read the results and are not headline results. They are switched by
`stages.ml_eval.diagnostics` ([`ml07`](ml07_array_pipeline.md) §2) and are cheap.

**`fusion_diagnostics`** (`ml.evaluation.diagnostics`). One row per EMG feature column over all
pooled windows. `var_between` is the variance of the participant means, `var_within` the mean of
the participant variances, `ratio` = between / within and `icc` = between / (between + within),
each `_before` and `_after` the rest-relative normalization ([`ml03`](ml03_feature_extraction.md)
§4.1). "Before" is on the scale that the normalization centres (log for linear amplitude
features), rebuilt from the stored rest statistics. A large ratio means that the feature mostly
encodes who the participant is, which leave-one-subject-out cannot learn away.

**`permutation_importance`** (`evaluate.block_importance`). For one model and feature set
(default `svm`, `emg_imu`) the fitted fold model predicts its test fold again with the columns of
one block permuted jointly across the test rows, `n_repeats` times (default 5), without refit.
One row per participant and block gives `balanced_accuracy`, `ba_permuted` and `ba_drop`.

### 6.1 Decoding variants (`variants`, `variants_summary`)

Exploratory follow-ups to the poor transfer of EMG across people (`ml.protocols.variants`),
switched by `stages.ml_eval.variants` (`null` = all off, a variant set to `null` = off). All are
on by default except `muscle_ablation`, which is off unless a configuration sets it (`OPT_IN`
in the code). The packaged `biomech.yaml` sets it, so the study runs it. All variants use
the SVM, the `loso_subject` folds and training subsample of the main run (structured windows
only), and the `C` and `gamma_mult` that the main search chose for the fold and feature set
(`hyper: main`, column `hyper` = `main_loso:<fset>`). A fold without such a choice, or
`hyper: search`, gets one grouped inner search (`hyper` = `inner_search`).

| Variant | Definition | Evaluated on |
|---------|------------|--------------|
| `late_fusion` (`emg+imu`) | an SVM on `emg` and one on `imu`, each with its own fold parameters and grouped sigmoid calibration. Prediction = argmax of `w·P_emg + (1−w)·P_imu`. `w` (column `w_emg`) ∈ {0, 0.25, 0.5, 0.75, 1} maximizes the macro-F1 of the out-of-fold posteriors over `GroupKFold(inner_folds)` inside the training fold, ties to the smaller `w`. `w = 0` is exactly the IMU-only model | whole held-out fold |
| `reduced_emg` (`emg[log_rms,mnf]+imu`) | `emg_imu` with the EMG block cut to `log_rms` and `mnf` per channel (12 of 66 columns), parameters of `svm\|emg_imu` | whole held-out fold |
| `muscle_ablation` (`emg-<group>+imu`) | `emg_imu` without the EMG columns of one muscle group (`drop`: masseters, temporales, both digastrics, each digastric alone), parameters of `svm\|emg_imu` (X10) | whole held-out fold |
| `few_shot` (`imu`, `emg_imu`, k ∈ {0, 20, 50, 100}) | the SVM refit with k calibration windows per phase of the held-out participant (below) | evaluation set (`test_portion = after_calibration`) |

**Few-shot calibration.** In the guided calibration (`mode: per_phase`) the calibration set is
the first k windows of every phase of the held-out participant (1, 2.5 or 5 s per movement).
`mode: first` takes the first k windows of the recording instead. The evaluation set is the same
for every k. It holds the windows of each phase that end more than `guard_s` = 0.35 s after its
K-th window, K = max(k). The SVM is refit on the training subsample (`n_src` windows, weight 1)
plus the `n_cal` = k × phases calibration windows. Each calibration window is weighted
`w_user` = `n_src / (n_classes_src · n_cal)` (`weight: balanced`, together one average class)
or by a fixed factor. k = 0 is the plain leave-one-subject-out model.

`variants` has one row per variant, feature set, k and participant with the balanced accuracy,
macro-F1, `n_test`, `test_portion`, `params`, `hyper`, `fit_time_s` (single core) and per variant
`w_emg`, `n_emg_features`, `dropped`, `n_cal`, `cal_classes` or `w_user`. `variants_summary`
gives per variant, feature set, k and metric the `n`, `median`, `q1`, `q3`, `iqr` and `mean`, and
three paired rows.

- `ba_gain_vs_k0` = BA(k) − BA(0) of the few-shot variant on the same evaluation set.
- `ba_emg_imu_minus_imu` (feature set `emg_imu-imu`), the EMG benefit at the same k.
- `ba_minus_full` of the muscle ablation against the main `svm|emg_imu` run, with `n_lower`
  participants whose accuracy dropped.

`ml_eval.tests` adds one paired test per k of EMG + IMU against IMU (rows
`fewshot|svm|emg_imu_vs_imu|k=<k>`, median difference, Wilcoxon p, Holm over the k). The few-shot
rows with k = 0 are not comparable to the `loso` table (smaller evaluation set). The other
variants are. The variants add about 20 % to the SVM part of `ml_eval`, most of it for the late
fusion.

## 7. Parallel execution (stage `ml_eval`)

| Setting or part | Behaviour |
|----------------|-----------|
| `n_jobs` (12) | worker processes (loky, one BLAS thread each). `0`, `-1`, `null` or `"auto"` = every core. All fits of the nested searches and their refits share one pool (`ml.protocols.pool`), longest first. Inner splits of different outer folds that train on the same rows with the same grid point are fitted once |
| `flat_search` (`false`) | `true` runs the inner grid fits of all folds as one flat pool, for machines with more cores than folds |
| `blocked` | both blocked runs of every configuration share one pool (`evaluate.blocked_many`) |
| permutation test | parallel over the `n_perm` permutations, in batches so that a cancelled run stops between them. Skipped (no row) when the observed `lda\|emg_imu` mean is missing |
| variants (§6.1) | parallel over (variant, fold) |
| `ml train --n-jobs` | outer folds as above, no flat search ([`ml04`](ml04_models_and_training.md) §5) |

The results do not depend on `n_jobs` or `flat_search`, because the subsample, splits and choice
(first best point in grid order) stay the same. Two more helpers change only the speed. Fitted
fold models go to a cache (`ml.models.cache`, `<out>/model_cache`), from which `ml_online` loads
them. Batched SVM prediction (`ml.models.fast_svm`) returns libsvm's labels and is switched off by
`ML_SVM_FAST_PREDICT=0`. The default of 12 workers with the flat search off comes from a benchmark
on a loaded machine, in which 24 workers and the flat search were slower.

## 8. Synthetic data caveat

The tests use synthetic sessions whose EMG and IMU depend on the class, so the models must learn
them. This checks the plumbing, not the method. On data whose signals do not depend on the labels,
scores near chance are expected, and high scores there point to a leak.

## 9. Results in the dataset study

The values come from the `\num…` macros of the paper export (medians over the participants,
primary model SVM). They are orientation values of the current run and are checked by
`biomech check-docs` where the analysis docs quote them.

| Quantity | EMG + IMU | IMU | EMG |
|----------|-----------|-----|-----|
| Balanced accuracy, leave-one-subject-out | `\numBaLosoEmgImu` (0.61) | `\numBaLosoImu` (0.62) | `\numBaLosoEmg` (0.29) |
| Balanced accuracy, blocked within a person | `\numBaBlockedEmgImu` (0.79) | `\numBaBlockedImu` (0.74) | `\numBaBlockedEmg` (0.53) |

EMG + IMU against IMU across people gives Holm p `\numLosoEmgImuVsImuPHolm` (0.38). EMG does not
transfer between people. With few-shot calibration (§6.1) EMG + IMU rises from
`\numBaFewShotZero` (0.59) at k = 0 over `\numBaFewShotTwenty` / `\numBaFewShotFifty` (0.65 /
0.72) to `\numBaFewShotHundred` (0.73) at k = 100. At k = 100 it beats IMU alone in
`\numNBetterFewShotHundred` (10) of 13 participants, Holm p `\numFewShotHundredPHolm` (0.019).
The k = 0 value lies below the leave-one-subject-out value of the same model because it is scored
on the evaluation set after the calibration windows only, without the easier first windows of
each phase. The tables `tabDecodingRealtime` and `suppAblation` in
[`experiments/dataset_study/supplementary_results/`](../../experiments/dataset_study/supplementary_results/README.md)
hold the published values.

## See also

[`ml04` models and training](ml04_models_and_training.md),
[`ml07` analysis stages](ml07_array_pipeline.md), [`ml08` pseudo-online replay](ml08_online.md),
[`an05` §5](../analysis/an05_timing_and_onsets.md) (formulas and Methods wording).

<!-- docs-reviewed: 2026-12-17 -->
