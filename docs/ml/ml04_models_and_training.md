<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# ml04 — Models, protocols and training

This page lists the classifiers, explains how the data is split into training and test, and shows
what `ml train` does. The analysis stage `ml_eval` runs the same functions. In the dataset study
the SVM is the primary model, next to LDA and MLP.

## 1. Models

| Name | Model | Values tried in the inner search |
|------|-------|--------------------|
| `lda` | linear discriminant analysis with shrinkage and equal class priors | none |
| `svm` | support vector machine, RBF kernel, balanced class weights | `C` 0.01, 0.1, 1, 10 and `gamma_mult` 0.25, 1, 4 |
| `mlp` | neural network with 64 and 32 hidden units | `alpha` 1e-4, 1e-2 |
| `gru` | recurrent network on the sub-frames (PyTorch) | `hidden_size` 32, 64 (`ml.yaml` only) |
| `late_mean:<m>`, `late_weighted:<m>`, `late_stack:<m>` | one model `<m>` per sensor block, joined afterwards ([`ml06`](ml06_sensor_fusion.md) §4) | none |

How they work, in short:

- **LDA** describes each class by its mean and one common spread, and separates the classes by
  straight boundaries. It is fast and robust. It fails when the boundary is curved.
- **SVM** looks for the boundary with the widest margin between the classes. The RBF kernel lets the
  boundary bend. `C` sets how strongly errors count, `gamma` how much the boundary may bend.
- **MLP** is a small neural network that learns its own combinations of features.
- **GRU** reads the ten parts of a window in order and can use the course over time.

Every model first scales the features with statistics of the training rows.

- **SVM kernel width.** It is `gamma = gamma_mult / (n_features · Var(X))` on the scaled
  training rows. A value of `gamma_mult = 1` equals the setting `"scale"` of scikit-learn.
- **Class priors.** Most windows are rest. Equal priors and balanced weights keep the models from
  preferring it.
- **SVM probabilities.** They come from a sigmoid calibration on held-out groups of the training
  rows.
- **Early stopping.** MLP and GRU stop on the macro-F1 of whole held-out groups and restore the
  best weights.
- **GRU.** It reads forward only by default. A bidirectional GRU would look into the future.

Parameters and search values can be changed under `train.models` in `ml.yaml`. The stage `ml_eval`
always uses the built-in values of the table.

## 2. Inner search

Parameters such as `C` must be chosen, but not on the test data, because the score would then be too
good. The search therefore splits the training data again. This is called nested cross-validation.

1. The training rows are split into 3 folds by group (`inner_folds`).
2. Every combination is scored with the macro-F1 over the classes present in the true labels.
3. The best combination is fitted again on all training rows. On a tie the first one wins.

`--no-search` uses the default parameters. `--max-train` limits the training windows per fold with a
fixed random subsample, to save time.

## 3. Protocols

Windows of one person resemble each other. A random split would put near copies of the test windows
into the training. The data is therefore split by whole units, and the unit decides which question
the score answers.

| Protocol | Test data of one fold | Question |
|----------|-------------|-------|
| `loso_subject` | one person (leave-one-subject-out) | Does it work for a new person? Main result |
| `loso_session` | one take | Does it work for a new take? |
| `blocked` | one of 5 time blocks per phase, one person at a time | Does it work within a person? |

- Inner folds use the same unit as the outer ones (persons, takes or blocks).
- Training uses the guided phases. The `free_motion` phase of the held-out unit is scored
  separately.
- `blocked` cuts the blocks inside each phase, because every movement has its own phase. Training
  windows closer than 0.35 s to a test window are dropped, because overlapping windows share
  samples.
- With several people, `loso_session` keeps other takes of the same person in training and warns
  about it.

## 4. Leakage rules

Scaling, search, calibration and early stopping see only the training rows of the fold, split by
groups. Thresholds and references of the features use no labels and are fixed per take
([`ml02`](ml02_emg_preprocessing.md) §6).

## 5. `ml train`

```bash
ml train --dataset DIR_OR_NPZ [--model NAME] [--feature-set SET] [--protocol P]
         [--search/--no-search] [--max-train N] [--n-jobs N] [--runs-dir DIR] [--config FILE]
ml train --compare RUNS_DIR
```

The defaults are `lda`, `emg` and `loso_subject`. `--n-jobs` runs the outer folds in parallel
(0 = every core) without changing the results. The console shows the mean and SD over the folds.
The run folder is described in [`ml05`](ml05_evaluation.md) §3.

## 6. Reproducibility

One `seed` drives all random choices. Each run stores its full configuration, the seeds, the
dataset with its settings hash, the package versions and the git commit.

## Where it is in the code

| Step | File |
|------|------|
| Models and search values | `ml/models/registry.py`, `ml/models/gru.py` |
| Folds, search, scoring | `ml/protocols/folds.py`, `ml/protocols/evaluate.py` |
| Run folder | `ml/training/run.py`, `ml/training/artifacts.py` |

## See also

[`ml05` evaluation](ml05_evaluation.md), [`ml06` fusion](ml06_sensor_fusion.md),
[`ml07` analysis stages](ml07_array_pipeline.md),
[`an05`](../analysis/an05_timing_and_onsets.md) (§5, formulas).

<!-- docs-reviewed: 2026-12-30 -->
