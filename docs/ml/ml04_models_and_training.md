<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# ml04 — Models, protocols and training

The model registry, the evaluation protocols and what `ml train` does. The stage `ml_eval` runs
the same functions ([`ml07`](ml07_array_pipeline.md)). Code: `ml/models/registry.py`,
`ml/models/gru.py`, `ml/protocols/`, `ml/training/run.py`.

The dataset study uses LDA, SVM (primary model) and MLP in `ml_eval`. The GRU and the late fusion
with mean or stacking are implemented and tested on synthetic data but are not in its
configuration.

## 1. Model registry

`ml/models/registry.py` is the only place that names models.

| Name | Model | Default inner grid |
|------|-------|--------------------|
| `lda` | shrinkage LDA (`lsqr`, `shrinkage="auto"`) with uniform priors over the training classes (`priors: uniform`, or `empirical` = class frequencies) | none |
| `svm` | RBF SVC, `class_weight="balanced"` | `C ∈ {0.01, 0.1, 1, 10}` × `gamma_mult ∈ {0.25, 1, 4}` (same in `ml.yaml`) |
| `mlp` | scikit-learn MLP (64, 32) | `alpha ∈ {1e-4, 1e-2}` (`ml.yaml` adds `learning_rate_init ∈ {1e-3}`) |
| `gru` | PyTorch GRU on `(n, S, d)` sub-frame sequences | none (`ml.yaml`: `hidden_size ∈ {32, 64}`) |
| `late_mean:<m>`, `late_weighted:<m>`, `late_stack:<m>` | late fusion of one `<m>` per block ([`ml06`](ml06_sensor_fusion.md) §4) | none |

Every model has `fit(X, y, groups)`, `predict` and `predict_proba` on the 7-class axis. The first
step is a scaler per block, fit on the training rows, and `groups` drive every internal split.

- **SVM probabilities** (`train.probability`). Sigmoid calibration on grouped out-of-fold
  decision values. With fewer than two groups a softmax of the decision function is used
  (`proba_method`).
- **SVM gamma.** `gamma_ = gamma_mult / (n_features · Var(X_scaled))` on the fold's training
  rows after the block scaler, so `gamma_mult = 1` is scikit-learn's `"scale"`.
- **LDA priors.** Windows are mostly REST, and empirical priors shift every decision towards REST.
  Uniform priors are the LDA counterpart of the SVM's balanced class weights.
- **MLP and GRU early stopping.** Validation rows are whole groups, scored by macro-F1, and the
  best weights are restored. scikit-learn's `early_stopping` (random window split) is not used.
- **GRU.** AdamW, class-weighted cross-entropy, gradient clipping, mean-pooled (or last) hidden
  state, unidirectional by default (a bidirectional GRU reads the future). Without PyTorch the
  registry lists it as unavailable.

An earlier SVM grid (`C ∈ {1, 10}`, no gamma search) chose its lowest value in 59 of 60
leave-one-subject-out folds, and LDA used empirical priors. Both were corrected on 2026-10-16.

`ml train` takes parameters and grids from `train.models.<name>.{params, grid}` in `ml.yaml`, else
the registry grid. `ml_eval` always uses the registry grids and default parameters.

## 2. Inner search

`GroupKFold` (`inner_folds`, default 3) runs over the inner groups of the training rows. Every
grid point is scored with the one scorer, macro-F1 over the classes present in the true labels.
The first best point in grid order wins and is refit on all training rows. `--no-search` uses the
defaults. `max_train` subsamples the training windows per fold for speed (`default_rng(seed)`,
sorted, `evaluate.subsample`). `ml_eval`, its variants and `ml_online` share this subsample.

## 3. Protocols

| Protocol | Outer folds | Inner groups | Claim |
|----------|-------------|--------------|-------|
| `loso_subject` | one per subject | subjects | across people (headline) |
| `loso_session` | one per take | sessions | across sessions. With several subjects their other takes stay in training (warning) |
| `blocked` | per subject, `k` (5) contiguous time blocks cut inside every phase. Block b of all phases is tested together | blocks | within a person |

- Training uses the structured phases. The `free_motion` windows of the held-out unit are scored
  separately (`free_*` metrics).
- `blocked` drops training windows closer than `guard_s` (0.35 s) to a test window of the same
  take, because overlapping windows share samples. Blocks are cut inside each phase because each
  class is confined to its task.
- Every unit is tested exactly once by its outer fold. There is no hidden hold-out.
- `loso` alone is rejected as ambiguous, and `groupkfold` with a pointer to `blocked`.
  `leave_one_subject_out`, `losubo` and `leave_one_session_out` are aliases.

## 4. Leakage rules

- Scaling, search, calibration and early stopping see only the fold's training rows, split by
  groups.
- Feature thresholds and normalization references are label-free and fixed per take
  ([`ml02`](ml02_emg_preprocessing.md) §6). There is no standardization at build time.
- Predictions are stored with their dataset row indices.

## 5. `ml train`

```bash
ml train --dataset DIR_OR_NPZ [--model NAME] [--feature-set SET] [--protocol P]
         [--search/--no-search] [--max-train N] [--n-jobs N] [--runs-dir DIR] [--config FILE]
ml train --compare RUNS_DIR
```

Defaults come from `train:` in `ml.yaml` (`lda`, `emg`, `loso_subject`). `--n-jobs` (default 1,
0 = every core) runs the outer folds in parallel, one BLAS thread each, without changing the
results. The run folder is
`<runs_dir>/<UTC stamp>_<model>_<feature set>_<protocol>_<config hash>/`
([`ml05`](ml05_evaluation.md) §3). The console shows the fold mean ± SD (ddof = 1).

## 6. Reproducibility

One `seed` drives NumPy, Python, scikit-learn and PyTorch. Each run writes the effective config
and its source file, `seeds.json`, the dataset reference (path, summary, build config hash), the
package versions and the git commit with a dirty flag.

## See also

[`ml05` evaluation](ml05_evaluation.md), [`ml06` fusion](ml06_sensor_fusion.md),
[`ml07` analysis stages](ml07_array_pipeline.md),
[`an05` §5](../analysis/an05_timing_and_onsets.md) (SVM, protocols and metrics as formulas).

<!-- docs-reviewed: 2026-12-17 -->
