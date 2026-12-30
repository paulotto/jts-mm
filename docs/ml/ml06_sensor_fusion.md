<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# ml06 — IMU path and sensor fusion

Muscle activity and motion can be used together in two ways. Early fusion joins the features and
trains one model. Late fusion trains one model per sensor and joins their decisions. This page
describes both, and the IMU features they need. The dataset study uses early fusion, with late fusion
as an exploratory variant ([`ml05`](ml05_evaluation.md) §6.1).

## 1. Question

Does EMG add something to the two motion sensors, and which way of joining works better? Windows,
labels, folds and scores are the same for all combinations, so the comparisons are paired.

> [!NOTE]
> The labels come from the measured jaw motion, and the IMUs measure motion too. An advantage of the
> IMU over the EMG is therefore expected. Read every fusion result next to the EMG-only and IMU-only
> results.

## 2. IMU signals and features

The input is the orientation (game rotation vector) and the acceleration with gravity of the jaw
and the head IMU.

| Signals | Definition |
|-------------|------------|
| Angular velocity, 3 axes per IMU | from the change of orientation between two samples, $q_{k-1}^{-1} q_k$, in deg/s |
| Acceleration without gravity, 3 axes per IMU | $a - R^{T} g$ with $R$ from the same orientation |

The accelerometer measures motion and gravity together. The orientation tells where down is, so
gravity can be subtracted. An error in the orientation leaves a part of gravity in the result.

Both are given in the chip frame of each IMU, on a common 200 Hz grid. Samples that the sensor marks
as unreliable (accuracy 0) are dropped.

Each window gives 25 features. These are the mean and SD of the 12 signals and the mean angular speed
of the jaw. The GRU gets the mean of each signal per sub-frame. No calibration against the cameras is
needed.

## 3. Early fusion

One model sees all features at once and can learn combinations, for example an active digastric
together with a jaw that starts to turn.

The feature blocks are placed side by side, for example `emg+imu`. Every column is standardized on
the training rows. Block $b$ is then weighted by

```math
\sqrt{D / (B \cdot d_b)}
```

with $D$ columns in total, $B$ blocks and $d_b$ columns in block $b$. Each sensor then has the same
total variance. Without the weight the 66 EMG columns would dominate the 25 IMU columns by their
number alone.

## 4. Late fusion

Each sensor first makes its own guess, and the guesses are then weighed. This is easier to
inspect, but the model cannot learn combinations of single features.

One model per sensor is trained, and their class probabilities are combined. The name is
`late_<method>:<model>`, for example `late_stack:lda`.

| Method | How the probabilities are combined |
|--------|----------|
| `mean` | plain mean |
| `weighted` | weights on a grid (step 0.1) that maximize the macro-F1. On a tie the last block gets the most weight |
| `stack` | logistic regression on the probabilities |

Weights and regression are fitted on predictions for held-out groups of the training rows (at most 3
splits, at least 2 groups). All sensors must be present at prediction time.

## 5. Combinations

| Configuration | Feature set and model |
|---------------|-----------------------|
| EMG only, IMU only | `emg`, `imu` |
| Early fusion | `emg+imu`, or `emg_nodig+imu` without the digastrics |
| Early fusion of sequences | `seq+seq_imu` with `gru` |
| Late fusion | `emg+imu` with `late_mean:`, `late_weighted:` or `late_stack:` |

## 6. Not implemented

- Decoding with one sensor when the other drops out.
- A shared encoder for both sensors.
- Correction of the IMU drift with the optical pose before the features are computed
  ([`s05`](../software/s05_imu_processing.md) §5).

## Where it is in the code

| Step | File |
|------|------|
| IMU signals and features | `ml/core/signals.py`, `ml/core/features.py` |
| Early fusion (`BlockScaler`) | `ml/fusion/early.py` |
| Late fusion | `ml/fusion/late.py` |

## See also

[`ml03` features](ml03_feature_extraction.md), [`ml04` models](ml04_models_and_training.md),
[`ml05` evaluation](ml05_evaluation.md),
[`s05` IMU processing](../software/s05_imu_processing.md),
[`an05`](../analysis/an05_timing_and_onsets.md) (§5, formulas).

<!-- docs-reviewed: 2026-12-30 -->
