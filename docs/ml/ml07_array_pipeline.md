<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# ml07 — The analysis stages `ml_windows` and `ml_eval`

The dataset study does not use the `ml` command line. Its decoding runs as stages of the `biomech`
pipeline, which stores every result and repeats only what has changed. This page shows how to run the
stages, what they compute and how to configure them. The methods are explained in
[`ml02`](ml02_emg_preprocessing.md) to [`ml06`](ml06_sensor_fusion.md).

```mermaid
flowchart LR
  lab["labels and quality check"] --> win["ml_windows, per person"]
  rec["recording and MVC take"] --> win
  win --> ev["ml_eval, all people"]
  win --> on["ml_online (ml08)"]
  ev --> on
```

| Stage | Runs per | Result |
|-------|-------|--------|
| `ml_windows` | person | windows, features, labels, references |
| `ml_eval` | study | decoding scores, tests, exploratory variants |
| `ml_online` | study | pseudo-online replay ([`ml08`](ml08_online.md)) |

## 1. Run and view

You need the installed packages ([`software/ml`](../../software/ml/README.md#install)) and the
recordings of a study. Without recordings, `biomech synth --out /tmp/jtsmm_synth` writes a synthetic
study and runs every stage on it.

1. Run the decoding. Stages it depends on run first when they are out of date.

   ```bash
   biomech run --config experiments/dataset_study/study.yaml --stage ml_eval
   ```

2. Show the summary table in the terminal, or open the page Results in the viewer
   ([`an09`](../analysis/an09_viewer.md)).

   ```bash
   biomech show --config experiments/dataset_study/study.yaml ml_eval summary
   ```

## 2. Configuration

The stages read `software/biomech/biomech/etc/biomech.yaml`. The study file can override every
value. They do not read `ml.yaml`, and unknown keys are errors.

```yaml
stages:
  ml_windows:
    window: {window_s: 0.2, stride_s: 0.05, emg_norm: rest_relative}   # any key of ml03 §2
  ml_eval:
    configs: {lda: [emg, imu, emg_imu, emg_nodig, emg_nodig_imu],
              svm: [emg, imu, emg_imu, emg_nodig, emg_nodig_imu], mlp: [emg, emg_imu]}
    blocked: [[lda, emg], [lda, imu], [lda, emg_imu], [svm, emg], [svm, imu], [svm, emg_imu]]
    primary_model: svm
    inner_folds: 3
    max_train: 12000               # training windows per fold
    n_perm: 100                    # permutations of the chance test
    n_jobs: 12                     # 0 = every core
    diagnostics: {fusion_variance: true,
                  importance: {model: svm, feature_set: emg_imu, n_repeats: 5}}
    variants:                      # ml05 §6.1, null = off
      hyper: main
      late_fusion: {w_step: 0.25}
      reduced_emg: {feature_set: emg_imu, features: [log_rms, mnf]}
      muscle_ablation: {feature_set: emg_imu, drop: {...}}
      few_shot: {feature_sets: [imu, emg_imu], mode: per_phase, k: [0, 20, 50, 100],
                 guard_s: 0.35, weight: balanced}
```

`hyper: main` reuses the SVM parameters that the main run chose for each fold. `hyper: search` runs a
new inner search. The EMG masks and the reference follow `signals.emg.mask` and
`signals.emg.reference`.

## 3. What `ml_windows` computes

The stage takes the mains frequency, the masks and the IMU streams from the analysis pipeline and
builds the windows of [`ml03`](ml03_feature_extraction.md).

- Only overloaded and lead-off samples are masked. Movement artifacts stay in, because a wearable
  decoder would see them too.
- The EMG reference follows the definition of the analysis. The default is the largest envelope over
  the MVC phases and all tasks. It is computed on the causal chain, so it has the same gain as the
  features.

## 4. What `ml_eval` computes

1. It pools the windows of all people and scores every model and feature set with
   leave-one-subject-out folds.
2. It scores the `blocked` folds within each person. The parameters come from the
   leave-one-subject-out fold that did not contain this person. A second run with default parameters
   checks how much this matters.
3. It tests whether the decoder is better than chance.
4. It compares the feature sets with each other.
5. It runs the exploratory analyses of [`ml05`](ml05_evaluation.md) §6.

**Better than chance?** The labels of each person are shifted in time by a random amount, and the
model is trained and scored again, 100 times. The shift keeps the rhythm of the labels but breaks the
link to the signals. The real score should lie above these scores. The test uses LDA with EMG and IMU.

**Which feature set is better?** A Friedman test asks whether the feature sets of the primary model
differ at all. Paired Wilcoxon tests then compare each one with EMG + IMU. Holm correction accounts
for the number of tests. These tests need at least 5 people and 3 feature sets.

## 5. Output tables

| Table of `ml_eval` | Content |
|-------|---------|
| `summary` | mean, SD, median, quartiles and 95 % bootstrap interval of the median, per protocol, feature set and model |
| `loso` | one row per person with scores, latency, false activations and chosen parameters |
| `blocked`, `blocked_default` | scores within a person, with chosen and with default parameters |
| `tests` | permutation, Friedman and Wilcoxon tests |
| `generalization` | correlation of age with accuracy, and medians per sex |
| `fusion_diagnostics`, `permutation_importance` | [`ml05`](ml05_evaluation.md) §6 |
| `variants`, `variants_summary` | [`ml05`](ml05_evaluation.md) §6.1 |

The stage also stores the confusion matrices, the scores of the permutation test and the predicted
class of every window, which the viewer shows as a timeline. `ml_windows` stores the tables `meta`
(window counts), `features` (column names) and `refs` (reference per muscle) next to the feature
arrays.

## 6. Same result as the command line

Both ways call the same functions. With the default `emg_norm: rest_relative` they give the same
windows, labels and features, which was checked on three participants. To repeat the stage by hand,
export the labels, build the dataset and train with `--max-train 12000`.

With `emg_norm: mvc` both agree only when `signals.emg.reference` is `p95`.

## 7. Extending

- **Model.** Register it in `ml/models/registry.py` and list it under `configs`.
- **Feature.** Add it to the registry in `ml/core/features.py` and name it in
  `window.emg_features`.
- **Feature set.** Join blocks with `+`. No code change is needed.

## Where it is in the code

| Step | File |
|------|------|
| Both stages | `ml/biomech_stages.py` |
| Folds, search, scores, permutation test | `ml/protocols/evaluate.py` |
| Variants | `ml/protocols/variants.py` |

## See also

[`ml05` evaluation](ml05_evaluation.md), [`ml08` pseudo-online replay](ml08_online.md),
[analysis stages](../analysis/README.md),
[`an05`](../analysis/an05_timing_and_onsets.md) (§5, formulas).

<!-- docs-reviewed: 2026-12-30 -->
