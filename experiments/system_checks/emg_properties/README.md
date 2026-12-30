<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-FileCopyrightText: 2026 David Stebich
SPDX-License-Identifier: MIT
-->

# EMG signal properties

Signal-to-noise ratio (SNR) and MVC-normalized amplitude of the six muscles in every motion
take.

## Method

Signals come from `biomech.emg.prepare.EmgPrep`, the chain of the dataset study
([an03 §2](../../../docs/analysis/an03_emg_processing.md#2-offline-chain)). It removes the mains
at the frequency measured per take ([s09](../../../docs/software/s09_mains_removal.md)), applies a
zero-phase band-pass of 20 to 450 Hz and forms a 150 ms RMS envelope. Artifact samples (rail,
lead-off, envelope above 3 × MVC, low-frequency movement) are masked (set to NaN), never set to
zero, and count in no statistic. Phases come from `/phases`. Every motion take uses the first
MVC take of the same participant
([an01 §2](../../../docs/analysis/an01_cohort_and_quality.md#2-inclusion-and-repeated-takes)).

| Metric | Definition |
|---|---|
| SNR | `std(activation) / std(rest)` of the cleaned signal, without the samples of the physical rules (rail, lead-off, low frequency). The envelope rule is left out because it depends on the MVC. |
| `mains_share_raw`, `mains_share_clean` | mains share before and after removal, per phase |
| MVC | 95th percentile of the masked envelope. Digastric from `mvc_opening`, masseter and temporalis from `mvc_closing`. |
| %MVC | masked envelope / MVC in the motion phases (`pct_mvc_p50`, `pct_mvc_p95`). `pct_mvc_*_physmask` is the sensitivity value with the physical rules only. |
| Flags | `mvc_below_recording_max` with `recording_max_uv`, `mask_frac`, `mask_frac_<rule>` |

When the MVC is below the channel maximum in the motion take, it stays the denominator, so %MVC
can exceed 100 %. The row is flagged with `mvc_below_recording_max = True` and
`recording_max_uv`, and the maximum is never substituted. `mvc_scales.json` holds only measured
MVC values (`null` when missing).

Files of the earlier commercial EMG system hold only ML features and EMG windows, no raw EMG,
and are not part of the repository. The comparison with that system is not implemented. `--legacy <file>` only notes in `emg_summary.json` why the file was skipped.

## How to use

Shared conventions (data paths, `--subject`, `--out-dir`, provenance) are in
[Running an evaluation script](../../README.md#running-an-evaluation-script). The path is
relative to the repository root.

```bash
python experiments/system_checks/emg_properties/eval_emg_properties.py --subject s01,s03
```

Outputs in `5_4_1_emg_properties/results/` below the results root (`$BIOMECH_RESULTS_DIR`,
else `~/experiments`):

- `emg_properties.csv`, `emg_summary.json`, and `derived/emg_properties.json`,
  `derived/mvc_scales.json`
- `pct_mvc.png` (main figure, MVC in µV at the top, %MVC of closers and openers at the bottom),
  `pct_mvc_by_muscle.png`, `pct_mvc_by_group.png`, `mvc_uv_bars.png`, `snr_heatmap.png`
- `pct_mvc_box_pooled.png` (one box over all channels, closers and openers mixed, appendix only)

## See also

Up: [`experiments/`](../../README.md). EMG chain:
[`an03_emg_processing.md`](../../../docs/analysis/an03_emg_processing.md). Montage and MVC
protocol: [`cv03`](../../../docs/calibration_validation/cv03_emg_setup_mvc.md).

<!-- docs-reviewed: 2026-12-17 -->
