<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# ml05 — Evaluation

This page explains how decoders are scored, what a run folder contains and how to compare runs. It
also defines the exploratory analyses of the dataset study and closes with the main results.

**Main result.** The motion sensors carry most of the information. EMG alone does not transfer to a
new person. A few seconds of calibration with the new person help, and then EMG adds to the motion
sensors.

## 1. Metrics

Most windows are rest. A decoder that always says rest would get most windows right and still be
useless. The headline value therefore counts every class equally. For $K$ classes it is

```math
\mathrm{BA} = \frac{1}{K} \sum_{c=1}^{K} \frac{\text{correct windows of class } c}{\text{windows of class } c}
```

A perfect decoder reaches 1. Guessing among seven classes gives about 0.14. The value says nothing
about the time of a decision, which is why the latency is reported too.

| Metric | Meaning |
|--------|------|
| Balanced accuracy | mean share of correct windows per class. **The headline value** |
| Macro-F1 | mean F1 over the classes present in the true labels. The only score used to choose parameters |
| Accuracy, weighted F1 | reported only, because rest dominates them |
| Cohen's κ, MCC | agreement beyond chance |
| AUROC, average precision | ranking quality, needs class probabilities |
| Detection latency | time from a movement onset to its detection in ms, negative when early |
| False activations | share of the rest windows decoded as movement, and changes from rest to a movement per minute |
| `free_*` | balanced accuracy and macro-F1 in the `free_motion` phase |

Values over folds are given as mean and SD.

**Detection latency.** An onset is a change of the label from rest to a movement. The onset counts
as detected when the prediction holds the right class for two windows in a row, and the time of the
first of them counts. The search starts 0.5 s before the onset and ends with the movement. It never
crosses a phase edge or a gap. The median and the detected share are reported.

## 2. Confusion matrices

The confusion matrix shows which classes are taken for which others. Rows are the true classes, columns the predicted ones. Three patterns are worth looking for.

- `OPEN` mixed with `CLOSE` means that the amplitude is seen but not the direction.
- `LEFT` mixed with `RIGHT` means that the sides are not told apart.
- Everything predicted as `REST` means that the model has collapsed.

## 3. Run folder

`ml train` writes one folder per run.

```
<time stamp>_<model>_<feature set>_<protocol>_<hash>/
├── summary.json                  model, protocol, best parameters, mean and SD
├── metrics.json                  all metrics, pooled and per fold
├── classification_report.txt, per_class_f1.png
├── confusion_matrix.png, confusion_matrix.csv
├── config.effective.yaml, dataset_ref.json, seeds.json, env.json, git_commit.txt
└── per_fold/fold_<k>/
    ├── metrics.json              fold scores with latency and false activations
    ├── predictions.npz           row indices, true and predicted class, probabilities, times
    └── model.joblib              fitted model
```

The indices in `predictions.npz` point to the rows of `dataset.npz`. Always match predictions by
index, because the time stamps of different takes overlap.

## 4. `ml eval`

| Command | What it does |
|---------|--------------|
| `ml eval --run RUN` | metrics from the saved predictions |
| `ml eval --run RUN --dataset DS` | loads every fold model and scores its test rows again |
| `ml eval --model-path M --dataset DS --feature-set emg+imu` | one model on all windows |
| `ml eval --compare RUNS` | table of several runs, same as `ml train --compare` |

The second form fails when the labels do not match the dataset of the run. The third form also
scores the windows the model was trained on, so its score is **not** cross-validated. Results go to
`<run>/eval/`, to `~/ml_data/ml_evals/` for a single model, or to `--out-dir`.

## 5. Comparing runs

The comparison writes `comparison.md`, `comparison.csv` and a plot of the F1 per class.

- Compare runs of the same protocol only.
- Prefer the simpler model when the difference is within the SD of the folds.
- A bidirectional GRU sees the future. Mark its results as offline only.

## 6. Exploratory analyses in the stage `ml_eval`

These analyses help to read the results. They are not headline results. The settings are in
[`ml07`](ml07_array_pipeline.md) §2.

- **Does a feature describe the person or the movement?** The table `fusion_diagnostics` compares
  the variance between people with the variance within people, per EMG feature, before and after the
  rest-relative normalization. A large ratio means that the feature mostly tells who the person is.
- **Which sensor does the model use?** The table `permutation_importance` shuffles all columns of
  one sensor in the test rows, 5 times, and gives the loss of balanced accuracy.

### 6.1 Decoding variants

All variants use the SVM with the folds, training rows and parameters of the main
leave-one-subject-out run, so differences are paired per person.

| Variant | Question | Definition |
|---------|----------|------------|
| `late_fusion` | Is it better to join decisions than features? | one SVM per sensor, joined with a weight chosen inside the training fold |
| `reduced_emg` | Are two EMG features enough? | only `log_rms` and `mnf` per muscle (12 of 66 columns), with IMU |
| `muscle_ablation` | Which muscles matter? | the columns of one muscle group left out, with IMU |
| `few_shot` | How much does calibration help? | refit with k windows per phase of the new person |

**Late fusion.** The probabilities are joined as $w\thinspace P_{emg} + (1-w)\thinspace P_{imu}$. The weight is one of
0, 0.25, 0.5, 0.75 and 1 and maximizes the macro-F1 on held-out groups of the training rows. On a tie the
smaller weight wins.

**Few-shot calibration.** The defaults follow a guided routine in which the new person performs
every movement once.

1. The first k windows of every phase are the calibration set, with k = 0, 20, 50 and 100. This is 0,
   1, 2.5 and 5 s per movement.
2. The SVM is refitted on the training rows plus these windows. Together the calibration windows
   weigh as much as one average class ($n_{src} / (n_{classes} \cdot n_{cal})$ per window).
3. The score uses the windows of each phase that end more than 0.35 s after its 100th window. This
   test set is the same for every k.

The test set is smaller than in the main run, so the values for k = 0 cannot be compared with it.
The other variants can.

**Output.** `variants` has one row per variant, feature set, k and person. `variants_summary` gives
the median and spread and three paired differences.

| Row in `variants_summary` | Difference |
|---------------------------|------------|
| `ba_gain_vs_k0` | calibrated minus not calibrated |
| `ba_emg_imu_minus_imu` | EMG + IMU minus IMU at the same k |
| `ba_minus_full` | without one muscle group minus all muscles |

The table `tests` adds a paired Wilcoxon test of EMG + IMU against IMU per k, corrected with Holm.

## 7. Speed

The results do not depend on the number of processes. These settings only change the run time.

| Setting | Effect |
|----------------|-----------|
| `n_jobs` (12) | worker processes of `ml_eval`. 0 uses every core, which was slower in a benchmark |
| `flat_search` (`false`) | one shared pool for the inner fits, for machines with more cores than folds |
| `ML_SVM_FAST_PREDICT=0` | switches off the faster SVM prediction, which returns the same classes |
| `ml train --n-jobs` | parallel outer folds on the command line |

Fitted models are stored in `<out>/model_cache`, from which `ml_online` loads them.

## 8. Synthetic data

The tests use synthetic recordings whose signals depend on the class. High scores there show that
the code works, not that the method does. On data without such a link expect chance level. A high
score then points to a leak.

## 9. Results in the dataset study

Medians over the participants for the SVM, from the current run.

| Balanced accuracy | EMG + IMU | IMU | EMG |
|----------|-----------|-----|-----|
| New person (leave-one-subject-out) | 0.61<!-- \numBaLosoEmgImu --> | 0.62<!-- \numBaLosoImu --> | 0.29<!-- \numBaLosoEmg --> |
| Within a person (time blocks) | 0.79<!-- \numBaBlockedEmgImu --> | 0.74<!-- \numBaBlockedImu --> | 0.53<!-- \numBaBlockedEmg --> |

For a new person EMG adds nothing measurable to the IMU (Holm p
0.38<!-- \numLosoEmgImuVsImuPHolm -->).

| Calibration per movement | 0 s | 1 s | 2.5 s | 5 s |
|---|---|---|---|---|
| EMG + IMU, balanced accuracy | 0.59<!-- \numBaFewShotZero --> | 0.65<!-- \numBaFewShotTwenty --> | 0.72<!-- \numBaFewShotFifty --> | 0.73<!-- \numBaFewShotHundred --> |

With 5 s per movement EMG + IMU beats IMU alone in 10<!-- \numNBetterFewShotHundred --> of 13
participants (Holm p 0.019<!-- \numFewShotHundredPHolm -->).

The published values are in `tabDecodingRealtime` and `suppAblation` of the
[supplementary results](../../experiments/dataset_study/supplementary_results/README.md).

## Where it is in the code

| Step | File |
|------|------|
| Metrics, `ml eval`, comparison, plots | `ml/evaluation/` |
| Latency and false activations | `ml/protocols/evaluate.py` |
| Variants | `ml/protocols/variants.py` |
| Run folder | `ml/training/artifacts.py` |

## See also

[`ml04` models and training](ml04_models_and_training.md),
[`ml07` analysis stages](ml07_array_pipeline.md), [`ml08` pseudo-online replay](ml08_online.md),
[`an05`](../analysis/an05_timing_and_onsets.md) (§5, formulas).

<!-- docs-reviewed: 2026-12-30 -->
