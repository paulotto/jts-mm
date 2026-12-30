<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-FileCopyrightText: 2026 David Stebich
SPDX-License-Identifier: MIT
-->

# Trigger–frame association statistics

Each camera frame must get the time of the trigger pulse that exposed it. The camera does not tell which pulse that was, so the recorder counts. This check
shows how often the normal way of counting was enough in real recordings, and how often a fallback was needed.

## Method

**Idea.** The time between two frames, divided by the trigger period, tells how many pulses have passed. One period means the next pulse. Two periods mean
that one frame was lost. This is the *cadence*. Only when the time between frames makes no sense does the recorder predict the pulse from the clock fit.
The method is in [`s06`](../../../docs/software/s06_time_synchronization.md).

The recorder stores counters at the end of a take. The shares are computed from them, there is no label per frame.

| Share | Definition |
|---|---|
| Cadence | skipped trigger periods, `cadence_advance / n_written` |
| Missing trigger | pulses whose record is missing, `cadence_missing_trigger / n_written` |
| Predict-then-match | fallback, `max(0, camera_drop_recovered − cadence_advance) / n_written` |
| Slip | jumps of the trigger number, `slip_count / n_written` |
| Hold | waiting for a trigger record, `waiting_for_trigger / attempts` |
| Nominal | the rest, `1 − cadence − predict − slip`, a lower bound |
| Unstamped | frames without a trigger, `drops / (written + drops)` |

Here `attempts` is written + drops + leftover. The table also holds the rejected fits, the fit resets (after 8 rejections in a row), the
written frames without a time (`share_zero_stamp`) and the poses without a time (`optical_nan_frac`).

## How to use

You need the recordings and the options explained in
[Running an evaluation script](../../README.md#running-an-evaluation-script). Run from the repository root.

```bash
python experiments/system_checks/trigger_frame_association/eval_assoc_stats.py --subject s03
```

All motion takes with cameras are used. MVC takes are left out, and nothing is written into a recording.

| Output in `5_3_1_trigger_frame_assoc_stats/results/` | Content |
|---|---|
| `assoc_shares.png` | shares per session |
| `assoc_sessions.csv`, `assoc_summary.json` | all values |

## See also

[`experiments/`](../../README.md), [`timing_residuals`](../timing_residuals/README.md),
[`an20` lost frames in the dataset study](../../../docs/analysis/an20_acquisition_quality.md),
[`an14` test with injected faults](../../../docs/analysis/an14_system_validation.md).

<!-- docs-reviewed: 2026-12-30 -->
