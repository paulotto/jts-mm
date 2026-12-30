<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-FileCopyrightText: 2026 David Stebich
SPDX-License-Identifier: MIT
-->

# EMG signal properties

How strong is the muscle signal against the noise, and how hard do the muscles work compared with their maximum?
This check answers both for the six muscles in every motion take.

## Method

The signal is cleaned as in the dataset study ([`an03`](../../../docs/analysis/an03_emg_processing.md#2-offline-chain)).
The mains hum is removed, a band-pass of 20 to 450 Hz is applied, and the RMS over 150 ms gives the envelope.
Samples with artifacts are left out.

| Value | Definition |
|---|---|
| Signal-to-noise ratio (SNR) | SD of the signal during movement divided by its SD at rest |
| MVC | 95th percentile of the envelope during a maximum voluntary contraction, from the first MVC take. Opening effort for the digastrics, closing effort for masseter and temporalis |
| %MVC | envelope divided by the MVC, as median and 95th percentile |
| Mains share | share of the mains hum before and after its removal |

**%MVC can exceed 100 %.** Some people press harder during a task than in the MVC take. The MVC stays the reference, and the
row is marked with `mvc_below_recording_max` and the largest value (`recording_max_uv`).

`pct_mvc_*_physmask` gives the same values when only overload, lead-off and slow movement artifacts are left out. SNR always
uses these three rules, because the fourth rule (above 3 × MVC) depends on the MVC.

## How to use

You need the recordings and the options explained in
[Running an evaluation script](../../README.md#running-an-evaluation-script). Run from the repository root.

```bash
python experiments/system_checks/emg_properties/eval_emg_properties.py --subject s01,s03
```

| Output in `5_4_1_emg_properties/results/` | Content |
|---|---|
| `pct_mvc.png` | main figure, MVC above, %MVC of closing and opening muscles below |
| `snr_heatmap.png`, `mvc_uv_bars.png` | SNR and MVC per muscle |
| `pct_mvc_by_muscle.png`, `pct_mvc_by_group.png`, `pct_mvc_box_pooled.png` | other views of %MVC |
| `emg_properties.csv`, `emg_summary.json` | all values |
| `derived/mvc_scales.json` | measured MVC values, `null` when missing |

Files of an earlier EMG system cannot be compared, because they hold no raw EMG. The option `--legacy` only notes this in
`emg_summary.json`.

## See also

[`experiments/`](../../README.md), [`an03` EMG processing](../../../docs/analysis/an03_emg_processing.md),
[`cv03` MVC protocol](../../../docs/calibration_validation/cv03_emg_setup_mvc.md).

<!-- docs-reviewed: 2026-12-30 -->
