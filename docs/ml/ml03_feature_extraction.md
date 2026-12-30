<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# ml03 — Windows, labels and features

How a take becomes the rows of a `WindowDataset` (`ml/core/windows.py`, `ml/core/features.py`,
`ml/core/dataset.py`). `ml dataset` and the stage `ml_windows` both call `build_windows`.

## 1. Inputs

`ml dataset` reads the take (`ml/io/session.py`) and its sidecar. It keeps the experiment phases
with labelled samples and always the `rest` phase, which gives no training windows but sets the
ZC/SSC/WAMP thresholds and the rest statistics (§4.1). Label value 255 becomes −1. A take
without `/phases` is one segment over the labelled span (`full_session`). `ml_windows` selects
the same phases.

The subject id is, in this order, the sidecar's `subject_id`, `/meta/subject_id`, the participant
id from the folder name (`session_<pid>_<sex>_<age>_...`) or `/meta/experiment_name`. Without
one the build fails, because leave-one-subject-out needs it.

```bash
ml dataset [SESSIONS...] [--labels FILE | --labels-dir DIR] [--data-dir DIR] [--mvc FILE]
           [--label-at end|majority] [--skip-errors] [--config FILE] [--output DIR]
```

Without `SESSIONS`, `--labels-dir` pools every sidecar in the folder (`<session folder>_labels.h5`).
With neither, the `session_*/` folders under `--data-dir` (default `paths.session_data_dir`) are
used. The output defaults to `paths.processed_dir/<session_id or pool_...>`.

## 2. Windows

| Setting (`dataset.window`) | Default | Meaning |
|---|---|---|
| `window_s` / `stride_s` | 0.2 / 0.05 | trailing window `(t − W, t]`, 75 % overlap |
| `warmup_s` | 2.0 | causal filter warm-up before each phase |
| `gap_factor` | 1.1 | a window whose first and last sample are more than 1.1 W apart (recording gap) is dropped |
| `max_masked` | 0.2 | a window with more than 20 % masked samples on any channel is dropped |
| `label_at` | `end` | `end` or `majority` (§3) |
| `purity_min` | 0.6 | `majority` only |
| `label_max_age_s` | 0.1 | `end` only. A label sample older than this is no label |
| `thr_sigma` | 1.0 | ZC/SSC/WAMP threshold = 1 SD of the rest-phase sample differences (§4) |
| `emg_norm` | `rest_relative` | EMG features relative to the rest phase (§4.1), or `mvc` (% of the reference only) |
| `imu_hz` | 200 | IMU resampling grid |
| `seq_subframes` | 10 | GRU sub-frames per window |

Windows are generated per phase, so none crosses a phase edge. They are placed by sample count and
admitted by duration (`gap_factor`). A window's time is the `t_master_us` of its last sample
(`t_end_us`).

## 3. Window labels

- `end` (default). The last label sample at or before the window end, the question an online
  decoder answers at that instant.
- `majority`. The label in force for the longest time inside the window (labels hold until the
  next label sample). Dropped below `purity_min` or when any part is unlabelled.
- `purity`, the share of the window whose label equals the assigned one, is stored per row as a
  diagnostic.

Rejection counters per take are `masked`, `label` (−1, unlabelled or too old), `gap` and
`nonfinite`.

## 4. Feature registry

Configurations name keys of `ml.core.features.REGISTRY`, and an unknown key is an error. Every
function works on `(..., L)` blocks, so the same code computes windows and GRU sub-frames. The
computation is vectorized (one `sliding_window_view`, one FFT per window).

| Key | Definition |
|-----|------------|
| `mav`, `log_mav` | mean \|x\| (% reference), its log |
| `rms`, `log_rms` | root mean square, its log |
| `wl`, `log_wl` | mean \|Δx\| (waveform length per sample), its log |
| `dasdv` | RMS of Δx |
| `log_ssi` | log Σx² |
| `zc` | rate of sign changes `x[k]·x[k+1] < 0` with \|Δx\| ≥ thr (Hudgins) |
| `ssc` | rate of slope-sign changes `Δx[k]·Δx[k+1] < 0` with either \|Δx\| ≥ thr |
| `wamp` | rate of \|Δx\| ≥ thr (Willison amplitude) |
| `band_<lo>_<hi>` | share of the 20 to 450 Hz power in [lo, hi) Hz (Hann window, one FFT) |
| `mnf`, `mdf` | mean and median frequency in 20 to 450 Hz (in Hz/100) |
| `log_ttp` | log total power in 20 to 450 Hz |

The default EMG features are `log_mav, log_rms, log_wl, zc, ssc, wamp, band_20_50, band_50_100,
band_100_200, band_200_450, mnf` (11 × 6 = 66 columns, named `<muscle>|<feature>`). The default
sub-frame features are `log_mav, log_rms, log_wl, zc`.

The three count features threshold sample differences. The threshold per channel is `thr_sigma`
× the SD of `np.diff` of the filtered rest phase (`features.rest_thresholds`, the first phase
when a take has no rest phase), masked samples ignored. Until 2026-10-16 it was the amplitude
SD, about 2.5 times larger at 4 kHz, so the count features hardly fired at rest.

The 25 IMU columns are the mean and SD of 12 signals plus the mean angular speed of the mandible
([`ml06`](ml06_sensor_fusion.md) §2).

### 4.1 Rest-relative normalization (`emg_norm: rest_relative`)

Every EMG feature is expressed relative to the take's own unlabelled `rest` phase (D13 in the
analysis plan). The statistics use every valid rest-phase window, whatever its label. Labels are
never read.

| Kind (`features.feature_kind`) | Features | Transform |
|---|---|---|
| amplitude, already log | `log_mav`, `log_rms`, `log_wl`, `log_ssi`, `log_ttp` | `f − median_rest(f)` |
| amplitude, linear | `mav`, `rms`, `wl`, `dasdv` | `log(f) − median_rest(log f)` |
| count or spectral | `zc`, `ssc`, `wamp`, `mnf`, `mdf`, `band_*` | `(f − mean_rest f) / SD_rest f` (SD floored at 1e-3) |

Amplitude features become invariant to a gain per participant (electrode impedance, skin,
reference), count and spectral features to the participant's rest noise. The `seq` block gets the
same transform with rest sub-frame statistics. Centres and scales are stored per take
(`metadata.json`, in the stage the arrays `norm_<block>_{center,scale}`). Without a rest phase
`rest_relative` is an error. `emg_norm: mvc` keeps % of the reference for comparison. IMU
features are not changed.

## 5. Blocks and feature sets

| Block | Shape | Content |
|-------|-------|---------|
| `emg` | (n, 66) | EMG window features |
| `imu` | (n, 25) | IMU window features |
| `seq` | (n, 10, 24) | EMG sub-frame features (GRU) |
| `seq_imu` | (n, 10, 12) | IMU sub-frame means (GRU early fusion) |

A feature set joins blocks with `+` (`emg+imu`, `seq+seq_imu`). `emg_nodig` is the EMG block
without the digastrics. The analysis stages use the aliases `emg_imu`, `emg_nodig_imu` and
`seq_emg_imu`.

## 6. Dataset file

`ml dataset` writes `<out>/dataset.npz` and `metadata.json`.

| Array | Content |
|-------|---------|
| `X_emg`, `X_imu`, `X_seq`, `X_seq_imu` | blocks (float32) |
| `y` | class 0 to 6 |
| `pid`, `session_id`, `phase` | subject, take and phase name per row |
| `t_end_us` | window end on the master clock |
| `groups` | id of each run of consecutive windows with the same label and phase, unique across takes |
| `purity` | §3 |

`metadata.json` holds feature names, class counts, subjects, sessions, rejection counters, the
reference with source and chain, thresholds, `emg_norm` and rest statistics, the mains frequency,
window settings, config hash, source paths and git commit. Datasets of the former builder
(`X_feat`) are refused.

## See also

[`ml02` EMG conditioning](ml02_emg_preprocessing.md),
[`ml04` models and training](ml04_models_and_training.md),
[`ml06` IMU and fusion](ml06_sensor_fusion.md),
[`an05` §5](../analysis/an05_timing_and_onsets.md) (formulas of the features).

<!-- docs-reviewed: 2026-12-17 -->
