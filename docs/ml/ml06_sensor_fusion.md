<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# ml06 — IMU path and sensor fusion

How EMG and IMU are decoded together, with the IMU signals and features and the early and late
fusion of the two. Code: `ml/core/signals.py`, `ml/core/features.py`, `ml/fusion/early.py`,
`ml/fusion/late.py`. The dataset study uses early fusion with LDA, SVM and MLP, and an SVM late
fusion as an exploratory variant ([`ml05`](ml05_evaluation.md) §6.1).

## 1. Question

Does adding the mandible and cranium IMUs improve decoding over EMG alone, and does early or late
fusion do it better? Windows, labels, folds, scorer and metrics stay the same, so the comparisons
are paired.

## 2. IMU signals and features

The input is `quat` (game rotation vector) and `accel` (raw, with gravity) of `/imu_mta` and
`/imu_cra`, each with its own time vector. There is no gyroscope stream. Samples with accuracy 0
are dropped, and each stream is sorted with repeated stamps removed, in `ml dataset` as in the
`biomech` loader.

| Signal (12) | Definition |
|-------------|------------|
| `w_mta_*`, `w_cra_*` | angular velocity in the chip frame of each IMU, without the mounting rotation (deg/s), from the backward difference q[k−1]⁻¹ q[k] on a 200 Hz grid (SLERP resampling) |
| `a_mta_*`, `a_cra_*` | gravity-free acceleration in the same chip frame, accel − Rᵀ g with R from the same quaternion |

Per window there are 25 features, the mean and SD of the 12 signals plus the mean angular speed
of the mandible. The GRU sub-frames hold the mean of each signal (`seq_imu`). No calibration
against the optical setup is needed. The IMU measures the kinematics from which the labels are
derived, so an IMU advantage is expected, and any fusion gain must be read against the EMG-only
and IMU-only rows.

## 3. Early fusion

A feature set with several blocks (`emg+imu`, `seq+seq_imu`) is concatenated. `BlockScaler`
standardizes every column on the training rows and weights block b by `sqrt(D / (B · d_b))`
(D columns, B blocks, d_b columns of block b). Each block then carries the same total variance.
Otherwise the 66 EMG columns would dominate the 25 IMU columns in an RBF distance by their number
alone. A single block is plainly standardized.

## 4. Late fusion

One base model per block, with the posteriors combined (`late_<method>:<model>`, for example
`late_stack:lda`).

| Method | Combiner |
|--------|----------|
| `mean` | mean of the block posteriors |
| `weighted` | convex weights chosen by macro-F1 on grouped out-of-fold posteriors, on a simplex grid with step `step` (default 0.1). Ties go to the first grid point, which puts most weight on the last block. `block_params` gives each block model its own hyper-parameters (used by the `late_fusion` variant, [`ml05`](ml05_evaluation.md) §6.1) |
| `stack` | multinomial logistic regression on grouped out-of-fold posteriors |

The out-of-fold posteriors use `GroupKFold` over the inner groups of the fold (at most 3 splits,
at least 2 groups for `weighted` and `stack`), so the meta level never sees in-fold predictions.
Every base model is built with `probability=True` ([`ml04`](ml04_models_and_training.md) §1).
Every block is required at prediction.

## 5. Comparison table

| Configuration | Feature set and model |
|---------------|-----------------------|
| EMG only | `emg` |
| IMU only | `imu` |
| Early fusion | `emg+imu` (also `emg_nodig+imu`, in the stages `emg_imu`, `emg_nodig_imu`) |
| Early fusion, sequences | `seq+seq_imu` with `gru` |
| Late fusion | `emg+imu` with `late_mean:`, `late_weighted:`, `late_stack:` |

Report differences against EMG only under the same protocol and seed. The `fusion_diagnostics`
table of `ml_eval` shows how much each EMG feature encodes the participant
([`ml05`](ml05_evaluation.md) §6).

## 6. Not implemented

- A fallback to one modality when the other drops out. Late fusion could do it in principle, but
  the code requires every block.
- Intermediate fusion with a shared encoder.
- Correcting IMU drift against the optical pose before feature extraction
  ([`s05`](../software/s05_imu_processing.md) §5 describes the correction for the IMU path).
- Optical data as a model input. It stays out on purpose, because it is the label source.

## See also

[`ml03` features](ml03_feature_extraction.md), [`ml04` models](ml04_models_and_training.md),
[`ml05` evaluation](ml05_evaluation.md),
[`s05` IMU processing](../software/s05_imu_processing.md),
[`an05` §5](../analysis/an05_timing_and_onsets.md) (IMU features and scaling as formulas).

<!-- docs-reviewed: 2026-12-17 -->
