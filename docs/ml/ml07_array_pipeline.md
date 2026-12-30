<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# ml07 — The analysis stages `ml_windows` and `ml_eval`

The `ml` package registers its stages in the `biomech` pipeline (entry point `biomech.stages` →
`ml.biomech_stages`). They are cached, appear in the status matrix and can be started from the
viewer. `ml_windows` and `ml_eval` (this page) are thin adapters over the same core as the `ml`
command line. The third stage, `ml_online`, registers on import of `ml.online.stage` and is
described in [`ml08`](ml08_online.md).

```bash
biomech run --config experiments/dataset_study/study.yaml --stage ml_eval   # + ml_windows if stale
biomech show --config experiments/dataset_study/study.yaml ml_eval summary  # or the viewer's Results page
```

## At a glance

| Stage | Version | Scope | Depends on | Output |
|-------|---------|-------|------------|--------|
| `ml_windows` | 3 | participant | `labels`, `qc` (and the MVC take) | window features, labels, references |
| `ml_eval` | 7 | cohort | `ml_windows` | decoding tables, tests, exploratory variants |
| `ml_online` | 1 | cohort | `ml_windows`, `ml_eval`, `timing`, `labels` | pseudo-online replay ([`ml08`](ml08_online.md)) |

## 1. Data flow

`session.h5` and the stages `labels` and `qc` (with the MVC take) feed `ml_windows` per
participant. `ml_eval` pools its output for the cohort. `ml_online` reads both and also
`timing`, `labels` and the recordings.

**`ml_windows`** takes the measured mains frequency, the artifact masks and the IMU streams from
`biomech`.

- Decoding masks only rail and lead-off samples, dilated, because a wearable decoder sees
  movement artifacts too.
- The normalization reference has the `biomech` definition (`signals.emg.reference`, §2) but is
  computed on the causal chain of the windows (`_causal_reference`), so reference and features
  share the gain. Its segments exclude rail and lead-off samples (`ref_rules`, the analysis
  rules without the envelope rule). Without a reference and with `emg_norm: rest_relative` the
  causal rest RMS is used.
- The `rest` phase is always windowed. `build_windows` does the rest
  ([`ml02`](ml02_emg_preprocessing.md), [`ml03`](ml03_feature_extraction.md)).

**`ml_eval`** pools the stored windows into a `WindowDataset`, each participant with its own
feature names (a mismatch is an error).

- It runs nested `loso_subject` for every configured model and feature set
  ([`ml05`](ml05_evaluation.md) §7).
- The `blocked` runs use, per subject, the hyper-parameters that the nested search chose for the
  fold that held this subject out. A run with default hyper-parameters is kept as a sensitivity
  (`blocked_default`).
- Further parts are the permutation test (LDA, `emg_imu`, circular shifts of each participant's
  labels, fitted like the observed run), Friedman and Holm-corrected Wilcoxon tests against
  `emg_imu`, age and sex descriptives, and the exploratory outputs of
  [`ml05`](ml05_evaluation.md) §6 and §6.1.

The fold models that `ml_online` needs go to the model cache ([`ml05`](ml05_evaluation.md) §7).

Outputs:

| Stage | Tables | Arrays |
|-------|--------|--------|
| `ml_windows` | `meta` (`n_windows`, rejected `masked`, `label`, `gap`, `nonfinite`, `emg_norm`, `n_rest_windows`, `ref_chain`, `ref_mode`), `features` (`block`, `feature`, all four blocks), `refs` (`muscle`, `ref_uv`, `source`, ZC/SSC/WAMP `thr`) | `X_emg`, `X_imu`, `X_seq`, `X_seq_imu`, `y`, `t_end_us`, `phase` (index into the phase list), `norm_{emg,seq}_{center,scale}` |
| `ml_eval` | `loso`, `blocked`, `blocked_default`, `summary`, `tests`, `generalization`, `fusion_diagnostics`, `permutation_importance`, `variants`, `variants_summary` | `confusion__<fset>\|<model>` (summed over folds), `permutation_null`, `pred__<pid>__<fset>__{t_us,y,yhat}` |

- `loso` columns are `pid`, `feature_set`, `model`, `best_params` (the fold's grid choice),
  `balanced_accuracy`, `macro_f1`, `n`, `latency_ms_median`, `detected_frac`, `fa_frac`,
  `fa_per_min`, `free_balanced_accuracy` and `free_macro_f1`.
- `summary` gives per protocol (`loso`, `blocked`, `blocked_default`), feature set, model and
  metric the `n`, mean, SD, median, quartiles, range and the 95 % BCa bootstrap CI of the median
  (`ci_lo`, `ci_hi`). The blocked protocols report balanced accuracy only.
- `tests` holds the Friedman test over the primary model's feature sets and Holm-corrected
  Wilcoxon tests against `emg_imu` (with at least 3 feature sets and 5 participants), the
  permutation test, and the few-shot tests per k ([`ml05`](ml05_evaluation.md) §6.1).
- `generalization` holds the Spearman correlation of age with balanced accuracy and the median
  per sex for the primary model with `emg_imu` (at least 5 participants).
- `pred__<pid>__<fset>__*` holds, per held-out window of the primary model (SVM), the end time
  (`t_us`) and the true (`y`) and predicted (`yhat`) class. The viewer's decision timeline
  (`ml_timeline`) and the video overlay read them.

### Version history

`ml_eval` 7 runs the blocked folds with the hyper-parameters of the nested search (D32) and keeps
the default run as `blocked_default`. Version 6 made the stage faster (one pool, batched SVM
prediction, model cache). Version 5 fits the permutation runs like the observed run and measures
latency per gap-free segment. Version 4 added `variants` and `variants_summary`. Earlier versions
introduced the thresholds on sample differences, the rest-relative features, the causal-chain
reference, the wider SVM grid, uniform LDA priors, the sub-frame blocks, the macro-F1 inner search
and grouped early stopping ([`ml03`](ml03_feature_extraction.md) §4,
[`ml04`](ml04_models_and_training.md) §1).

## 2. Configuration

The stages read `software/biomech/biomech/etc/biomech.yaml`, which the study YAML can override.
They do not read `ml.yaml`. Unknown keys are errors.

```yaml
stages:
  ml_windows:
    window: {window_s: 0.2, stride_s: 0.05, ..., emg_norm: rest_relative}   # any WindowConfig key (ml03 §2)
  ml_eval:
    configs: {lda: [emg, imu, emg_imu, emg_nodig, emg_nodig_imu],
              svm: [emg, imu, emg_imu, emg_nodig, emg_nodig_imu], mlp: [emg, emg_imu]}
    blocked: [[lda, emg], [lda, imu], [lda, emg_imu], [svm, emg], [svm, imu], [svm, emg_imu]]
    primary_model: svm
    inner_folds: 3
    max_train: 12000
    n_perm: 100
    n_jobs: 12                     # 0 = every core (ml05 §7)
    flat_search: false
    diagnostics: {fusion_variance: true,
                  importance: {model: svm, feature_set: emg_imu, n_repeats: 5}}   # null = off
    variants:                      # null = all off, a variant null = off (ml05 §6.1)
      hyper: main
      late_fusion: {w_step: 0.25}
      reduced_emg: {feature_set: emg_imu, features: [log_rms, mnf]}
      muscle_ablation: {feature_set: emg_imu, drop: {...}}
      few_shot: {feature_sets: [imu, emg_imu], mode: per_phase, k: [0, 20, 50, 100],
                 guard_s: 0.35, weight: balanced}
```

The model and feature set of `importance` are added to `configs` if missing. The reference
follows `signals.emg.reference` (default `max_recorded`, the largest envelope over the MVC phase
and every task, D11, or `p95`, `max1s`). Masks and reference rules follow `signals.emg.mask`
(`dilate_s`, `analysis_rules`).

The method definitions are in [`an05`](../analysis/an05_timing_and_onsets.md) §5.

## 3. Equivalence with the command line

`ml labels from-biomech` copies the labels, the MVC take and the `biomech` MVC reference into
sidecars, and `ml dataset --labels-dir` computes the causal p95 reference from the MVC take. With
the default `emg_norm: rest_relative` the features do not depend on the reference, so both entry
points give the same windows, labels and features (checked on s01 to s03). With `emg_norm: mvc`
they agree when `signals.emg.reference` is `p95`. `ml train` on that dataset runs the same folds
and models as `ml_eval` with `train.max_train: 12000`.

## 4. Extending

- **Model.** Register it in `ml/models/registry.py` and list it under `stages.ml_eval.configs`.
- **Feature.** Add it to the registry in `ml/core/features.py` and name it in
  `window.emg_features`.
- **Feature set.** Combine blocks with `+` (`emg+imu`). No code change is needed.

## See also

[`ml05` evaluation](ml05_evaluation.md), [`ml08` pseudo-online replay](ml08_online.md),
[analysis stages](../analysis/README.md), [`an05` §5](../analysis/an05_timing_and_onsets.md).

<!-- docs-reviewed: 2026-12-17 -->
