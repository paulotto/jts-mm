<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: MIT
-->

# jtsmm-ml

This package predicts from muscle activity (sEMG) and IMU data which jaw motion a person makes or is about
to make. It labels recordings, cuts them into short windows, trains models and tests them. The method is
explained in [`docs/ml/`](../../docs/ml/README.md), the formulas in
[`an05` §5](../../docs/analysis/an05_timing_and_onsets.md).

## Install

Run from the repository root in a Python environment.

```bash
pip install -e software/jtsmm -e './software/biomech[pipeline]' -e './software/ml[label,torch,dev]' \
    -e "software/optical[dev]"
```

| Extra | Adds |
|---|---|
| `label` | program for labelling by hand |
| `torch` | the neural network with memory (GRU) |
| `dev` | test tools |

**Check.** `ml --help` lists the commands.

## How to use

The usual order is labels, windows, training, evaluation.

```bash
ml label path/to/session.h5                          # 1. label the motion by hand in the browser
ml dataset path/to/session_dir                       # 2. cut labelled recordings into windows
ml train --dataset DS --model svm --feature-set emg+imu --protocol loso_subject   # 3. train and test
ml eval --run RUN                                    # 4. evaluate a run
ml train --compare RUNS                              # compare several runs
```

The studies take their labels from the measured jaw motion instead of labelling by hand.

```bash
ml labels from-biomech --store data/analysis/icorr2027 \
    --cohort experiments/dataset_study/cohort.yaml
ml dataset --labels-dir data/analysis/icorr2027/ml_labels
```

| Option | Values |
|---|---|
| `--model` | `lda`, `svm`, `mlp`, `gru`, or `late_stack:lda` (one model per sensor, then combined) |
| `--protocol` | `loso_subject` (test on a new person), `loso_session` (new session), `blocked` (same session) |
| `--label-at` | label of a window from its `end` or its `majority` |

The recordings of the studies are not in the repository
([data availability](../../docs/analysis/README.md#data-availability)). `biomech synth --out /tmp/jtsmm_synth`
simulates a study and runs the decoding on it. The published results are in
[`supplementary_results/`](../../experiments/dataset_study/supplementary_results/README.md).

> [!NOTE]
> The published results are tied to a hash of the code of `jtsmm`, `optical`, `biomech` and `ml`. When one is
> missing, they are refused as stale.

## Config

The settings are in [`etc/ml.yaml`](etc/ml.yaml). Another file is used only with `--config`. Unknown keys are
errors, and every command prints the file it used.

| Folder | Default | Environment variable |
|---|---|---|
| windows, runs, evaluations | `~/ml_data` | `ML_DATA_DIR` |
| recordings | `~/jtsmm_data` | `JTSMM_DATA_DIR` |

## Layout

| Folder in `ml/` | Content |
|---|---|
| `core/` | signals, windows, features, dataset |
| `models/`, `fusion/` | models, combination of sEMG and IMU |
| `protocols/`, `evaluation/` | splits into training and test, scores, comparison |
| `labeling/`, `datasets/`, `io/` | labels, windows from recordings, files |
| `online/` | replay as in live use |
| `training/`, `cli/`, `config/` | runs, commands, settings |
| `biomech_stages.py` | the same code as stages of `biomech` |

## Tests

They use simulated sessions only.

```bash
cd software/ml && python -m pytest -q -m ml
```

## See also

Up: [`software/`](../README.md). Methods: [`docs/ml/`](../../docs/ml/README.md).
Pipeline: [`software/biomech/`](../biomech/README.md).
