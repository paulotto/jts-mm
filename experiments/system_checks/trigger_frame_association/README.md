<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-FileCopyrightText: 2026 David Stebich
SPDX-License-Identifier: MIT
-->

# Trigger–frame association statistics

How robustly camera frames are assigned to their trigger pulses in real sessions. The
association is by cadence. The cursor advances by as many trigger periods as have passed in the
camera's own SensorTimestamps. Predict-then-match is only the fallback when that interval is not
a plausible drop burst
([s06 §4.1](../../../docs/software/s06_time_synchronization.md#41-camera-to-trigger-association)).
The validation study replays the association with injected faults (VD26,
[an14 §11e](../../../docs/analysis/an14_system_validation.md#11e-frame-trigger-association-under-injected-faults)).

## Data

Every motion take with cameras and a sync report in the data directory
(`biomech.io.inventory.scan`). MVC takes are left out. The script does not write into
`session.h5`. The live counters of `ClockAligner.sync_report` exist only as the end snapshot in
`session.h5:/sync.attrs.report_json`
([s06 §5](../../../docs/software/s06_time_synchronization.md#5-counters-in-the-sync-report)).
There are no per-frame labels, so every share below is derived from counters.

## Shares

| Mode | Definition |
|---|---|
| cadence | `cadence_advance / n_written` (trigger periods the camera skipped) |
| missing trigger | `cadence_missing_trigger / n_written` (predicted id whose `TRIGGER_EVENT` is missing) |
| predict-then-match | `max(0, camera_drop_recovered − cadence_advance) / n_written`. Cadence adds to the same counter, so the rest is the fit fallback. |
| slip | `slip_count / n_written` (id jumps, as in the aligner) |
| hold | `waiting_for_trigger / attempts`, with `attempts = written + drops + leftover` (poll events, no frame label) |
| nominal | `clip(1 − cadence − predict − slip, 0, 1)` on written frames (a lower bound) |
| reject, fit reset | `validation_fail_count`, `validation_relock_count` (`validation_relock_after = 8`) |
| unstamped | `drops / (written + drops)`. Written frames without a master time (zero in an integer column, NaN or ≤ 0 in a float column) are a separate share (`share_zero_stamp`), and `optical_nan_frac` is the share of `/optical` rows without a master time. |

## How to use

Shared conventions (data paths, `--subject`, `--out-dir`, provenance) are in
[Running an evaluation script](../../README.md#running-an-evaluation-script). The path is
relative to the repository root.

```bash
python experiments/system_checks/trigger_frame_association/eval_assoc_stats.py --subject s03 --no-plot
```

Outputs in `5_3_1_trigger_frame_assoc_stats/results/` below the results root
(`$BIOMECH_RESULTS_DIR`, else `~/experiments`): `assoc_sessions.csv`, `assoc_summary.json`,
`assoc_shares.png`, and `derived/assoc_sessions.json` and `derived/provenance.json`.

## See also

Up: [`experiments/`](../../README.md). Frame drops per take in the dataset study:
[an20 §1](../../../docs/analysis/an20_acquisition_quality.md#1-frame-drops-and-the-frame-trigger-association).
Camera time base: [`timing_residuals`](../timing_residuals/README.md).

<!-- docs-reviewed: 2026-12-17 -->
