<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-FileCopyrightText: 2026 David Stebich
SPDX-License-Identifier: MIT
-->

# Inter-subject variability (SPM)

Where in an opening and closing cycle do people differ from each other? A single number such as the largest opening cannot tell. This check
compares the whole curves with statistical parametric mapping (SPM).

## Method

**Idea of SPM.** Every cycle is stretched to the same length, 0 to 100 %. A test value is computed at each of the 101 points. Neighbouring
points move together, so testing each one separately would find too many differences. SPM uses the smoothness of the curves to set one limit
$F^\ast$ for the whole curve. Where the test value exceeds it, the curves differ (α = 0.05).

**Cycles.** A cycle runs from one maximum of the opening to the next. Peaks are at least 0.4 s apart and stand out by at least
$0.25\thinspace \sigma$, with $\sigma$ the SD of the opening. The EMG in %MVC ([`emg_properties`](../emg_properties/README.md)) is cut
at the same times. EMG cycles with masked edges are counted in `emg_incomplete_waves` and left out.

| Evaluation | Unit | What it tells |
|---|---|---|
| Cycles as repetitions (`spm_fields.png`) | every cycle | where people differ. With few people it overstates the significance |
| Person as the unit (`spm_subject_unit.png`) | one mean cycle per person | spread within and between people, without a test |
| EMG (`spm_emg_*.png`) | as above | the same for the muscle activity |

Files with `ampnorm` scale each cycle to 0 to 1, so only the shape is compared. Grey bars mark the parts of the cycle above the limit.

## How to use

You need the recordings and the options explained in
[Running an evaluation script](../../README.md#running-an-evaluation-script). Run from the repository root.

1. Run [`motion_trajectories`](../motion_trajectories/README.md). It writes the cycles that this check reads.
2. Run the test. It needs the package `spm1d` (extra `stats` of `biomech`).

   ```bash
   python experiments/system_checks/inter_subject_variability/eval_spm.py --subject s01,s02,s03
   ```

Other options are `--cycles-dir`, `--alpha` and `--no-plot`. Figures and `spm_summary.json` are in
`5_4_3_inter_subject_variability/results/`. A test that could not be computed has `ok: false` and a `reason` there.

## See also

[`experiments/`](../../README.md), [`motion_trajectories`](../motion_trajectories/README.md),
[`an07` statistics](../../../docs/analysis/an07_statistics.md).

<!-- docs-reviewed: 2026-12-30 -->
