<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: MIT
-->

# biomech

This package analyses recorded sessions of a whole study. It computes jaw motion, muscle activity, timing,
uncertainty and statistics, and writes the figures, tables and numbers of the papers. The methods are
explained in [`docs/analysis/`](../../docs/analysis/README.md).

## How to use

1. Install all four packages ([`software/`](../README.md#install)).
2. Run the analysis on a simulated study. It needs no recordings and shows that everything works.

   ```bash
   biomech synth --out /tmp/jtsmm_synth
   ```

3. Run it on a study with raw recorder sessions. Those of the papers are not shared
   ([data availability](../../docs/analysis/README.md#data-availability)).

   ```bash
   biomech run --config experiments/dataset_study/study.yaml -j 6
   biomech status --config experiments/dataset_study/study.yaml     # which stages are done
   ```

The analysis is a chain of stages (`biomech stages` lists them). Each stage stores its result, and a second
run computes only what changed.

| Study | Folder |
|---|---|
| dataset study | [`experiments/dataset_study`](../../experiments/dataset_study/README.md) |
| validation against a reference system | [`experiments/jtsmm_validation`](../../experiments/jtsmm_validation/README.md) |

> [!NOTE]
> The published results are tied to a hash of the code of all four packages. When one is missing or changed,
> the stored results are refused as stale.

## Contents

| Module in `biomech/` | Content |
|---|---|
| `config`, `cohort`, `paths`, `io` | settings of a study, participants, reading sessions |
| `pipeline`, `stages`, `results`, `catalog` | stages, stored results, names and units of all columns |
| `sensitivity`, `papers` | variants of the analysis, selection of results per paper |
| `timebase`, `ensembles` | resampling, cutting into trials, averages |
| `emg`, `spectral` | cleaning, artifacts, envelopes, spectra |
| `frames`, `kinematics` | anatomical frames, jaw pose, cycles, clinical measures |
| `imu` | opening angle and jaw pose from the IMUs |
| `timing`, `labels` | onsets, lead of the sEMG, labels of the motion |
| `qc`, `uncertainty`, `stats` | data quality, noise limits, statistics |
| `validation` | comparison with the reference system |
| `viz`, `anim`, `viewer` | figures and tables, videos, browser viewer |
| `check` | checks of the outputs and the documentation |
| `testing` | simulated study with known true values |

Codes such as X5 or D23 are entries of the analysis plan and the change log of a study.

## Adding an analysis

1. Write a function that takes arrays or tables and returns a table.
2. Add it as a stage in `stages.py`, with its parameters in `biomech/etc/biomech.yaml`.
3. Describe its columns in `biomech/etc/catalog.yaml`.
4. Test it on simulated data in `tests/`.
5. Raise the `version` of the stage whenever its results change.

`pytest software/biomech` runs the fast tests, `-m "slow or ml or not slow"` all of them.

## See also

Up: [`software/`](../README.md). Methods: [`docs/analysis/`](../../docs/analysis/README.md).
Studies: [`experiments/`](../../experiments/README.md). Decoding: [`software/ml/`](../ml/README.md).
