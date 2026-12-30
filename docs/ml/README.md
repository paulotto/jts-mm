<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# Machine learning: intent decoding (`ml`)

How discrete jaw-motion classes are decoded from JTS-MM recordings, from the labels to the
pseudo-online replay. The code is [`software/ml/`](../../software/ml/README.md).

## At a glance

One core (`ml/core`) serves the `ml` command line (`ml label`, `ml labels from-biomech`,
`ml dataset`, `ml train`, `ml eval`) and the analysis stages `ml_windows`, `ml_eval` and
`ml_online` of the `biomech` pipeline. On equal settings both give identical windows, labels and
features (checked on participants s01 to s03). The tests run every command on synthetic data.

| Part | Status |
|------|--------|
| Labels from the `biomech` labels stage, label sidecars | built, used in the dataset study |
| Manual labelling app (`ml label`) | built |
| Offline decoding in `ml_eval`: LDA, SVM, MLP, EMG and IMU early fusion, leave-one-subject-out, blocked within-subject folds, permutation test | built and evaluated in the dataset study |
| Exploratory variants in `ml_eval`: SVM late fusion, reduced EMG, one muscle group left out, few-shot calibration | built and evaluated (exploratory) |
| Pseudo-online replay of recorded takes (`ml_online`) | built and evaluated (exploratory). A replay, not a real-time system |
| GRU, late fusion with mean or stacking, `loso_session`, `ml train` and `ml eval` runs | built and tested on synthetic data, not in the configuration of the dataset study |

## 1. Document index

| File | Topic |
|------|-------|
| [`ml01_ground_truth_labeling.md`](ml01_ground_truth_labeling.md) | Classes, label sources, sidecar format |
| [`ml02_emg_preprocessing.md`](ml02_emg_preprocessing.md) | Channels, causal EMG chain, masks, normalization, leakage rules |
| [`ml03_feature_extraction.md`](ml03_feature_extraction.md) | Windows, window labels, rejection, feature registry, GRU sub-frames, dataset file |
| [`ml04_models_and_training.md`](ml04_models_and_training.md) | Model registry, protocols, inner search, reproducibility |
| [`ml05_evaluation.md`](ml05_evaluation.md) | Metrics, run directories, `ml eval`, exploratory diagnostics and variants |
| [`ml06_sensor_fusion.md`](ml06_sensor_fusion.md) | IMU signals and features, early and late fusion |
| [`ml07_array_pipeline.md`](ml07_array_pipeline.md) | The stages `ml_windows` and `ml_eval`: data flow, outputs, configuration |
| [`ml08_online.md`](ml08_online.md) | Pseudo-online replay (stage `ml_online`), causal chain, calibration modes, metrics, results |

The formulas, with Methods wording, are in [`an05`](../analysis/an05_timing_and_onsets.md) §4
and §5.

## 2. Architecture

```mermaid
flowchart LR
  h5["session.h5"]
  dash["ml label (Dash)"]
  bio["biomech labels stage"]
  side["label sidecar (255 = unlabelled)"]
  cli["ml dataset"]
  stage["biomech ml_windows"]
  core["ml.core: signals, windows, features, dataset"]
  ds["WindowDataset"]
  prot["ml.protocols + ml.models registry"]
  out["ml train / ml eval runs, ml_eval tables"]
  online["biomech ml_online (chunked causal replay)"]

  h5 --> dash --> side
  bio -->|ml labels from-biomech| side
  h5 --> cli
  side --> cli --> core
  h5 --> stage --> core
  core --> ds --> prot --> out
  h5 --> online
  out -->|fold hyper-parameters| online
```

The package layout, one line per module, is in the
[`software/ml` README](../../software/ml/README.md#layout).

## 3. Classes

Seven classes, `REST` (0) and six motion directions of the incisal point in the maxillary frame,
`OPEN` (1) to `RIGHT` (6). The table and the unlabelled value are in
[`ml01`](ml01_ground_truth_labeling.md#classes).

## 4. Data contract (recorded `session.h5`)

| Group | Used | Notes |
|-------|------|-------|
| `/emg` | `samples_uv` (N, 8), `t_master_us`, `leadoff_status`, attributes `sample_rate_sps`, `channel_names`, `lsb_uv_per_channel` | 4000 Hz in the dataset study. Channels are selected by name. Files written before 2026-11-03 swap the two digastric names, and the reader corrects that ([`ml02`](ml02_emg_preprocessing.md) §2) |
| `/imu_mta`, `/imu_cra` | `quat` with `t_master_us_quat`, `accel` with `t_master_us_accel`, the `*_accuracy` arrays | mandible and cranium IMU. `accel` includes gravity. No gyroscope stream. Requested 390 and 250 Hz, the delivered rates of the dataset study in [`an04`](../analysis/an04_imu_processing.md) §1, the streams in [`s05`](../software/s05_imu_processing.md) |
| `/optical` | `t_master_us` | time base of the labels (40 Hz trigger grid) |
| `/phases` | `name`, `kind`, `t_start_us`, `t_end_us` | windows are cut per experiment phase |
| `/meta` | `experiment_name`, `recording_date`, ... | the dataset files have no `session_id` or `subject_id`. The subject comes from the folder name (`session_<pid>_<sex>_<age>_...`) or the sidecar |

Rates are always read from the file. Every length in the configuration is in seconds or Hz.

## 5. Quick start

```bash
# Labels from the biomech labels stage (the cohort file is not in the repository)
ml labels from-biomech --store data/analysis/icorr2027 \
    --cohort experiments/dataset_study/cohort.yaml      # -> data/analysis/icorr2027/ml_labels/
# ... or painted by hand in the browser
ml label path/to/session_dir/session.h5

# Windows and features (every sidecar of a folder, or one take)
ml dataset --labels-dir data/analysis/icorr2027/ml_labels

# Protocol runs and evaluation
ml train --dataset ~/ml_data/processed/<name> --model lda --feature-set emg+imu --protocol loso_subject
ml eval --run ~/ml_data/ml_runs/<run>
ml train --compare ~/ml_data/ml_runs/

# The analysis stages: offline decoding, pseudo-online replay
biomech run --config experiments/dataset_study/study.yaml --stage ml_eval
biomech run --config experiments/dataset_study/study.yaml --stage ml_online
```

With your own recordings the `ml` command line needs neither a cohort file nor a `biomech`
store. Paint the labels of each take with `ml label`, then run `ml dataset` on the session
folders (the sidecar `<stem>_labels.h5` beside each, and for a single take `--mvc` names its
MVC take) or on a folder of sidecars, and train as above. The packages are installed from the repository, not from
PyPI ([`software/ml`](../../software/ml/README.md#install)).

Label sidecars are data derived from participants. Their default folder under `data/analysis/`
is ignored by git.

## 6. Configuration

The `ml` command line reads the packaged `software/ml/etc/ml.yaml`, another file only with
`--config` ([`software/ml` README](../../software/ml/README.md#config)). Unknown keys fail, and keys
whose meaning changed (`causal`, `windowing`, `splits`, `normalization: robust`, `loso`) fail
with a hint. The analysis stages do
not read `ml.yaml`. They are configured in `software/biomech/biomech/etc/biomech.yaml` under
`stages.ml_windows`, `stages.ml_eval` ([`ml07`](ml07_array_pipeline.md) §2) and
`stages.ml_online` ([`ml08`](ml08_online.md) §6), and the study YAML can override them.

## 7. Conventions

Everything a model sees is causal and label-free, and learned scaling is fit per fold on the
training rows only ([`ml02` §6](ml02_emg_preprocessing.md#6-leakage-rules)). Internal splits are
grouped by the unit of the protocol, never by window, and every choice uses one scorer, macro-F1
([`ml04`](ml04_models_and_training.md)).

## Not implemented

- Decoding on the Pi during a recording, and any closed loop with an exoskeleton. The online
  results come from replayed recordings ([`ml08`](ml08_online.md) §1).
- Fusion with optical data. Optical data is the label source and stays out of the inputs.

## See also

Up: [`docs/`](../README.md). Code: [`software/ml/`](../../software/ml/README.md),
[`software/`](../../software/README.md). Studies: [`experiments/`](../../experiments/README.md).
Analysis: [`an05`](../analysis/an05_timing_and_onsets.md),
[analysis glossary](../analysis/README.md#glossary).

<!-- docs-reviewed: 2026-12-17 -->
