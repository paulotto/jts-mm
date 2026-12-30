<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-FileCopyrightText: 2026 David Stebich
SPDX-License-Identifier: MIT
-->

# Timing residuals

How exact is the time of each camera frame? The camera has its own clock, and the HAT has the master clock. This check measures how well a straight line
between both clocks fits. Small residuals mean that the frame times are steady.

## Method

**Idea.** Two clocks that run evenly differ by a constant offset and a constant speed ratio. A line describes this. What remains is the jitter of the camera
times. The line is fitted again and again over the last 30 frames ([`s06`](../../../docs/software/s06_time_synchronization.md)).

```math
r_f = T_{\mathrm{trigger}} - (a \cdot t_{\mathrm{sensor}} + b)
\qquad
\sigma_c(t) = \mathrm{RMS}(r)\ \text{in the window}
```

Here $T_{\mathrm{trigger}}$ is the master time of the trigger, $t_{\mathrm{sensor}}$ the camera time in µs, $a$ the speed ratio and $b$ the offset.
Residuals start when the fit holds 8 frames.

Two results are given. **Full take** contains the start of the cameras, where a few spikes of milliseconds can dominate. **Named phases** contains only the
experiment phases and shows the normal state.

## How to use

You need the recordings and the options explained in
[Running an evaluation script](../../README.md#running-an-evaluation-script). Run from the repository root.

```bash
python experiments/system_checks/timing_residuals/eval_timing_residuals.py --example <session folder name>
```

`--example` picks the session of the example plots. MVC takes are left out.

| Output in `5_3_2_timing_residuals/results/` | Content |
|---|---|
| `residual_summary.json` | both results and one block per session |
| `residual_hist.png`, `sigma_c_example.png` | full take |
| `residual_hist_phases.png`, `sigma_c_example_phases.png` | named phases |
| `derived/residuals_<session>_<cam>.npz` | values per frame |

## See also

[`experiments/`](../../README.md), [`trigger_frame_association`](../trigger_frame_association/README.md),
[`h06` synchronization](../../../docs/hardware/h06_synchronization.md),
[`an20` acquisition quality](../../../docs/analysis/an20_acquisition_quality.md).

<!-- docs-reviewed: 2026-12-30 -->
