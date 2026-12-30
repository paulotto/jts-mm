<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# Machine learning: intent decoding (`ml`)

These pages describe how jaw movements are recognized from muscle activity (EMG) and motion
sensors (IMU). A recording is cut into short windows, and a classifier assigns each window one of
seven classes: rest or one of six movement directions. The results come from recorded takes.
Nothing here controls a device.

```mermaid
flowchart LR
  h5["recording (session.h5)"]
  lab["labels, automatic or by hand"]
  win["windows and features"]
  mod["models and folds"]
  res["scores and tables"]
  on["replay in small chunks"]

  h5 --> lab --> win
  h5 --> win --> mod --> res
  h5 --> on
  mod --> on --> res
```

## The idea in short

1. **Label.** The cameras measure the jaw motion. From it each moment gets one class, for example
   opening. These labels are what the model has to learn.
2. **Describe.** Muscles become active and the jaw starts to turn when a movement begins. Every 50 ms
   the last 200 ms of EMG and IMU data are summarized in about 90 numbers, the features.
3. **Learn.** A classifier learns which numbers belong to which class.
4. **Test.** The classifier is tested on a person or a time block that it has never seen. Only this
   tells how it would do in use.

The cameras are needed for the labels only. A trained model works with EMG and IMU alone.

## 1. Which page do I need?

| Page | Answers |
|------|---------|
| [`ml01` labels](ml01_ground_truth_labeling.md) | Which classes exist and where do the labels come from? |
| [`ml02` EMG conditioning](ml02_emg_preprocessing.md) | How is the EMG filtered, masked and normalized? |
| [`ml03` windows and features](ml03_feature_extraction.md) | What does the model see? |
| [`ml04` models and training](ml04_models_and_training.md) | Which models are trained, and with which folds? |
| [`ml05` evaluation](ml05_evaluation.md) | How are they scored, and how well do they work? |
| [`ml06` sensor fusion](ml06_sensor_fusion.md) | How are EMG and IMU combined? |
| [`ml07` analysis stages](ml07_array_pipeline.md) | How does the decoding run inside the analysis pipeline? |
| [`ml08` pseudo-online replay](ml08_online.md) | Would the decoder keep up in real time? |

The formulas are in [`an05`](../analysis/an05_timing_and_onsets.md) §5.

## 2. Two ways to run it

Both ways use the same code and give the same windows, labels and features on equal settings.

| Way | Use it for | Configuration |
|-----|------------|---------------|
| Command line `ml` | your own recordings, single experiments | [`ml.yaml`](../../software/ml/README.md#config) |
| Stages of the `biomech` pipeline | the dataset study | `biomech.yaml` and the study file ([`ml07`](ml07_array_pipeline.md) §2) |

Install the packages from the repository first
([`software/ml`](../../software/ml/README.md#install)).

### Your own recordings

1. Paint the labels of each take in the browser. They are saved beside the recording.
2. For several takes, copy `ml.yaml` and set `dataset.emg.normalization: rest`. A single take can
   name its take with maximum contractions (MVC) with `--mvc` instead.
3. Build the windows and features of all takes together.
4. Train and score.

```bash
ml label session_a/session.h5
ml dataset session_a session_b session_c --config my_ml.yaml
ml train --dataset ~/ml_data/processed/<name> --model lda --feature-set emg+imu --protocol loso_subject
ml eval --run ~/ml_data/ml_runs/<run>
```

The protocol `loso_subject` leaves one person out per fold, so it needs recordings of several
people. With one person use `--protocol blocked`. Each take needs a phase named `rest`
([`ml03`](ml03_feature_extraction.md) §4.1).

### The dataset study

```bash
biomech run --config experiments/dataset_study/study.yaml --stage ml_eval
biomech run --config experiments/dataset_study/study.yaml --stage ml_online
```

The recordings and the cohort file are not in the repository
([data availability](../analysis/README.md#data-availability)).

> [!NOTE]
> Label files are derived from participants. Their default folder under `data/analysis/` is
> ignored by git. Keep it that way.

## 3. What is read from a recording

| Group | Used for |
|-------|----------|
| `/emg` | eight channels in µV with time stamps, lead-off status, sample rate and channel names |
| `/imu_mta`, `/imu_cra` | orientation and acceleration (with gravity) of the jaw and the head IMU |
| `/optical` | time base of the labels (40 Hz) |
| `/phases` | start and end of each experiment phase |

Sample rates are read from the file, so every length in the configuration is in seconds or Hz.
The subject comes from the label file, `/meta` or the folder name
([`ml03`](ml03_feature_extraction.md) §1).

## 4. Rules that hold everywhere

- Everything a model sees is causal. No step looks into the future or reads a label.
- Scaling is learned on the training rows of each fold only.
- Data is split by person, take or time block, never by single windows.
- Every choice of a parameter uses one score, the macro-F1.

## 5. What was used in the dataset study

| Part | Status |
|------|--------|
| LDA, SVM and MLP with EMG and IMU, across and within people | used, main results |
| Late fusion, fewer EMG features, one muscle group left out, short calibration | used, exploratory |
| Replay of recorded takes | used, exploratory |
| GRU, other late-fusion methods, folds by session | built and tested on synthetic data only |

Not implemented are decoding on the Raspberry Pi during a recording and any closed loop with an
exoskeleton. Optical data is the source of the labels and therefore never a model input.

## See also

[`software/ml`](../../software/ml/README.md) (code),
[`an05`](../analysis/an05_timing_and_onsets.md) (formulas),
[analysis pages](../analysis/README.md), [`docs/`](../README.md).

<!-- docs-reviewed: 2026-12-30 -->
