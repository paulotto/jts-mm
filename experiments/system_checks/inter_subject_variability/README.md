<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-FileCopyrightText: 2026 David Stebich
SPDX-License-Identifier: MIT
-->

# Inter-subject variability (SPM)

Where along the time-normalized cycle participants differ, tested with statistical parametric
mapping (SPM) instead of one box plot per sample. The waveform tests of the dataset study are in
[an07 §10](../../../docs/analysis/an07_statistics.md#10-waveforms-spm1d-04-statswaveformspy-statscohort_emgpyspm_tests).

## Input

- **Kinematics.** The `cycles_*.json` of [`motion_trajectories`](../motion_trajectories/README.md)
  (`--cycles-dir`, default `<results root>/5_4_2_motion_trajectory_analysis/results/derived`).
- **Cycles.** Within a named phase (`open_close`, …), on the opening
  $\|p-p_\mathrm{rest}\|$ (`biomech.kinematics.peak_cycles`). Peaks come from
  `scipy.signal.find_peaks` with a minimum distance of 0.4 s and a prominence of
  $0.25\,\sigma$. One cycle runs from one maximum to the next and is resampled linearly to 101
  samples (0 to 100 %).
- **EMG.** %MVC from `biomech.emg.prepare.EmgPrep` (masked 150 ms RMS envelope over the 95th
  percentile MVC of the first MVC take), the chain of
  [`emg_properties`](../emg_properties/README.md), cut to the same cycle windows. An EMG cycle
  with masked edges is not finite after warping and cannot enter the SPM. It is counted in
  `emg_incomplete_waves`, not dropped silently.

## Three evaluations

1. **Cycles as repetitions** (`spm_fields.png`). `spm1d.stats.anova1` over participants,
   α = 0.05, every cycle an independent repetition. With few participants this overstates the
   significance. The amplitude-normalized variant (`spm_fields_ampnorm.png`) scales each cycle
   to $(y-\min)/(\max-\min)$, so that the shape is tested apart from the range of motion.
2. **Participant as the unit** (`spm_subject_unit.png`, `_ampnorm`). One mean cycle per
   participant. Left the mean ± SD of the cycles within each participant, right the
   between-participant SD of the means (no F test with one value per group).
3. **EMG %MVC** over the same cycle windows. Cycles as repetitions like the kinematics, with
   grey bars (`spm_emg_bars_closers.png`, `spm_emg_bars_openers.png`), F fields
   (`spm_emg_fields_*`) and amplitude-normalized variants (`*_ampnorm.png`). The participant as
   the unit is in `spm_emg_mvc.png` and `spm_emg_mvc_between_sd.png`.

The grey bars mark the intervals where SPM{F} exceeds the critical $F^*$ (α = 0.05, cycles as
repetitions). The kinematics have them in `spm_bars.png` and `spm_bars_ampnorm.png`. The one-row
layouts are `spm_bars_ampnorm_row.png` and `spm_emg_bars_closers_ampnorm_row.png`.

## How to use

Shared conventions (data paths, `--subject`, `--out-dir`, provenance) are in
[Running an evaluation script](../../README.md#running-an-evaluation-script). Run
`motion_trajectories` first. `spm1d` comes with `biomech[stats]`. The path is relative to the
repository root.

```bash
python experiments/system_checks/inter_subject_variability/eval_spm.py --subject s01,s02,s03
```

Options: `--cycles-dir`, `--alpha` (default 0.05), `--no-plot`. When `spm1d` fails (for
example zero variance at a node), the block says so (`ok: false` and `reason`).
`spm_summary.json` in `5_4_3_inter_subject_variability/results/` below the results root
(`$BIOMECH_RESULTS_DIR`, else `~/experiments`) holds every block
(`cycle_reps_*`, `subject_unit_*`, `emg_mvc_*`, `emg_cycle_*`, `emg_incomplete_waves`).

## See also

Up: [`experiments/`](../../README.md). Input:
[`motion_trajectories`](../motion_trajectories/README.md). Statistics:
[`an07_statistics.md`](../../../docs/analysis/an07_statistics.md).

<!-- docs-reviewed: 2026-12-17 -->
