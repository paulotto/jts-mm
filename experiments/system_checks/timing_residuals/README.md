<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-FileCopyrightText: 2026 David Stebich
SPDX-License-Identifier: MIT
-->

# Timing residuals

How accurate the reconstructed camera time base is. The camera affine fit is described in
[s06 §4.2](../../../docs/software/s06_time_synchronization.md#42-camera-affine-fit-diagnostic),
and the dataset study stores the same quantity per take
([an20 §2](../../../docs/analysis/an20_acquisition_quality.md#2-camera-time-base)).

## Residual

For every frame with an accepted trigger association, the script recomputes the rolling affine
fit of `jtsmm.sync.clock_align.ClockAligner` (window of 30 frames). The residual and its
running RMS are

$$
r_f = T_{\mathrm{trigger}} - (a \cdot t_{\mathrm{sensor},\mu s} + b)
\qquad
\sigma_c(t) = \mathrm{RMS}(r)\ \text{in the running window}
$$

Only rows with a positive `t_master_us` and sensor stamp count, and residuals start once the fit holds 8 frames. The source is
`/cameras/<id>/{sensor_timestamp_ns,t_master_us}` of every motion take with cameras (MVC takes
are left out). Two pools are reported.

- **Full take.** Every associated frame, including the camera start, where a few
  millisecond spikes can dominate the RMS.
- **Named phases.** Only samples whose master time lies in a named phase (calibration points,
  rest, `open_close`, …). The start-up drops out.

## How to use

Shared conventions (data paths, `--subject`, `--out-dir`, provenance) are in
[Running an evaluation script](../../README.md#running-an-evaluation-script). The path is
relative to the repository root.

```bash
python experiments/system_checks/timing_residuals/eval_timing_residuals.py --example <session folder name>
```

`--example` picks the session of the example plots. Outputs in
`5_3_2_timing_residuals/results/` below the results root (`$BIOMECH_RESULTS_DIR`, else
`~/experiments`):

- `residual_summary.json` with `pool`, `pool_phases` and one block per session
- `residual_hist.png` and `sigma_c_example.png` (full take), `residual_hist_phases.png` and
  `sigma_c_example_phases.png` (named phases)
- `derived/residuals_<session>_<cam>.npz` with `t_master_us`, `residual_us`, `sigma_c_us` and
  `in_phase`

## See also

Up: [`experiments/`](../../README.md). Time base:
[`h06_synchronization.md`](../../../docs/hardware/h06_synchronization.md). Frame association:
[`trigger_frame_association`](../trigger_frame_association/README.md).

<!-- docs-reviewed: 2026-12-17 -->
