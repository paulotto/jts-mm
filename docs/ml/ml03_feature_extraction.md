<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# ml03 — Windows, labels and features

A model does not see raw signals. It sees short windows, each described by a row of numbers (the
features) and one label. This page defines the windows, their labels, every feature and the
dataset file that `ml dataset` writes.

## At a glance

| Item | Default |
|------|---------|
| Window | the last 200 ms, a new one every 50 ms |
| Label | the class at the end of the window |
| EMG features | 11 per muscle, 66 in total, relative to the person's own rest |
| IMU features | 25 |
| Output | `dataset.npz` and `metadata.json` |

## 1. Inputs

`ml dataset` reads recordings and their label sidecars.

```bash
ml dataset [SESSIONS...] [--labels FILE | --labels-dir DIR] [--data-dir DIR] [--mvc FILE]
           [--label-at end|majority] [--skip-errors] [--config FILE] [--output DIR]
```

| Given | Used takes |
|-------|------------|
| `SESSIONS` | these takes, sidecar beside each or in `--labels-dir` |
| only `--labels-dir` | every sidecar in the folder |
| neither | every labelled `session_*/` folder under `--data-dir` |

`--labels` and `--mvc` work with a single take only. The output folder defaults to
`~/ml_data/processed/<session id or pool_...>`.

Windows are cut from every experiment phase with labels and from the `rest` phase. A recording
without phases counts as one long phase. It has no `rest` phase and therefore needs
`emg_norm: mvc`.

Each take needs a subject id, because people must not be mixed between training and test. It is
taken from the sidecar, then `/meta`, then the folder name
`session_<pid>_<sex>_<age>_...`, then the experiment name.

## 2. Windows

A single EMG sample says almost nothing, because the signal swings around zero all the time. A short
window shows how strong and how fast it swings. Longer windows give steadier features but a later
decision. 200 ms is a common compromise.

A window covers the time up to its last sample and never crosses the edge of a phase. Its time
stamp is that of its last EMG sample.

| Setting (`dataset.window`) | Default | Meaning |
|---|---|---|
| `window_s`, `stride_s` | 0.2, 0.05 | length and step, 75 % overlap |
| `warmup_s` | 2.0 | filter warm-up before each phase |
| `gap_factor` | 1.1 | drop a window that spans more than 1.1 times its length (recording gap) |
| `max_masked` | 0.2 | drop a window with more than 20 % masked samples on any channel |
| `label_at` | `end` | label rule (§3) |
| `purity_min` | 0.6 | smallest label share, `majority` only |
| `label_max_age_s` | 0.1 | oldest valid label sample, `end` only |
| `thr_sigma` | 1.0 | threshold of the count features (§4) |
| `emg_norm` | `rest_relative` | normalization of the features (§4.1), or `mvc` |
| `imu_hz` | 200 | common time grid of the IMU signals |
| `seq_subframes` | 10 | sub-frames per window for the GRU |

## 3. Window labels

| Rule | Label of the window |
|------|---------------------|
| `end` (default) | the last label at or before the window end, which is the question an online decoder answers |
| `majority` | the class that holds longest in the window, dropped below `purity_min` or with unlabelled parts |

Each row also stores its purity, the share of the window that carries the assigned label. The
number of rejected windows is stored per reason (masked, no label, gap, not finite).

## 4. EMG features

The features answer three simple questions about each muscle.

- **How strong is it?** Amplitude features (`mav`, `rms`, `wl`) grow with the muscle activity. The log
  makes their spread similar at low and high activity.
- **How busy is it?** Count features (`zc`, `ssc`, `wamp`) count direction changes. A threshold keeps
  them from counting noise.
- **How fast is it?** Spectral features (`band_*`, `mnf`) tell at which frequencies the power lies.

The eleven default features are marked with a star. $x$ is the signal in the window, $\Delta x$ the
difference of neighbouring samples.

| Key | Definition |
|-----|------------|
| `mav`, `log_mav` \* | mean of \|x\|, its log |
| `rms`, `log_rms` \* | root mean square, its log |
| `wl`, `log_wl` \* | mean of \|Δx\| (waveform length per sample), its log |
| `dasdv` | RMS of Δx |
| `log_ssi` | log of the sum of x² |
| `zc` \* | rate of zero crossings with \|Δx\| ≥ threshold |
| `ssc` \* | rate of slope sign changes with one \|Δx\| ≥ threshold |
| `wamp` \* | rate of \|Δx\| ≥ threshold (Willison amplitude) |
| `band_<lo>_<hi>` \* | share of the 20 to 450 Hz power in the band, for 20 to 50, 50 to 100, 100 to 200 and 200 to 450 Hz |
| `mnf` \*, `mdf` | mean and median frequency in 20 to 450 Hz, in units of 100 Hz |
| `log_ttp` | log of the total power in 20 to 450 Hz |

Columns are named `<muscle>|<feature>`. The spectrum uses a Hann window. The threshold of `zc`,
`ssc` and `wamp` is one SD of $\Delta x$ in the `rest` phase, per channel. Without a `rest` phase the
first phase sets it.

The 25 IMU features are described in [`ml06`](ml06_sensor_fusion.md) §2.

### 4.1 Rest-relative normalization

EMG amplitude differs between people because of skin, electrodes and the reference. By default each
feature is therefore expressed relative to the `rest` phase of the same take. The labels are not
needed for this.

| Kind | Features | Transform |
|---|---|---|
| Amplitude, log | `log_*` | $f - \mathrm{median}_{rest}(f)$ |
| Amplitude, linear | `mav`, `rms`, `wl`, `dasdv` | $\log f - \mathrm{median}_{rest}(\log f)$ |
| Count and spectrum | `zc`, `ssc`, `wamp`, `mnf`, `mdf`, `band_*` | $(f - m) / s$ with the mean $m$ and the SD $s$ at rest, $s$ at least 0.001 |

Amplitude features then no longer depend on a constant gain. A take without a `rest` phase is an
error in this mode. `emg_norm: mvc` keeps the features in percent of the reference. IMU features
are not changed.

## 5. Blocks and feature sets

Features are stored in blocks. A feature set joins blocks with `+`, for example `emg+imu`.

| Block | Shape | Content |
|-------|-------|---------|
| `emg` | (n, 66) | EMG features |
| `imu` | (n, 25) | IMU features |
| `seq` | (n, 10, 24) | `log_mav`, `log_rms`, `log_wl` and `zc` per sub-frame, for the GRU |
| `seq_imu` | (n, 10, 12) | IMU means per sub-frame, for the GRU |

`emg_nodig` is the EMG block without the digastrics. The analysis stages write `emg_imu`,
`emg_nodig_imu` and `seq_emg_imu` for the joined sets.

## 6. Dataset file

| Array in `dataset.npz` | Content |
|-------|---------|
| `X_emg`, `X_imu`, `X_seq`, `X_seq_imu` | feature blocks (float32) |
| `y` | class 0 to 6 |
| `pid`, `session_id`, `phase` | subject, take and phase of each row |
| `t_end_us` | end of the window on the master clock |
| `groups` | number of the run of windows with the same label and phase |
| `purity` | label purity (§3) |

`metadata.json` records everything needed to repeat the build. It holds the feature names, the
settings with their hash, the reference and rest statistics, the mains frequency, the rejected
windows and the source files.

## Where it is in the code

| Step | File |
|------|------|
| Windows and window labels | `ml/core/windows.py` |
| Features and rest statistics | `ml/core/features.py` |
| Assembly, shared with the stage `ml_windows` | `ml/core/dataset.py` |
| Command and sidecars | `ml/datasets/` |

A new feature is one entry in the registry of `ml/core/features.py`.

## See also

[`ml02` EMG conditioning](ml02_emg_preprocessing.md),
[`ml04` models and training](ml04_models_and_training.md),
[`ml06` IMU and fusion](ml06_sensor_fusion.md),
[`an05`](../analysis/an05_timing_and_onsets.md) (§5, formulas).

<!-- docs-reviewed: 2026-12-30 -->
