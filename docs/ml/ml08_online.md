<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# ml08 — Pseudo-online evaluation

Would the decoder work during a recording, and would it be fast enough? No exoskeleton exists yet, so
the stage `ml_online` replays recorded takes in small pieces, as if the data arrived live. The decoder
may use only what has arrived so far. This is an exploratory analysis (X4 in the analysis plan).

```mermaid
flowchart LR
  take["recorded take"] --> chunk["20 ms chunks"] --> chain["causal chain"]
  chain --> dec["decoder"] --> smooth["smoothing"] --> score["compare with the labels"]
  chain --> rel["release detector"] --> score
```

**Main result.** The replay reaches the same accuracy as the offline decoder. A chunk of 20 ms needs
less than 20 ms of computing time on a desktop computer.

```bash
biomech run --config experiments/dataset_study/study.yaml --stage ml_online
```

## 1. What this shows, and what not

It shows the decisions that a live decoder would have made at each moment, and the computing time. It
does not show the following points.

- **No closed loop.** Nobody wore an actuated device. The latencies are those of the decision, not of
  an assistance.
- **No transport delay.** Samples arrive at their time stamp. Delays of USB and sensor are not
  simulated.
- **No waiting for calibration.** Refitting the model counts as instantaneous. Its time is reported.
- **No embedded hardware.** The times come from the analysis computer, not from a Raspberry Pi.

## 2. The causal chain

The offline analysis may look at the whole take. A live decoder cannot. The replay therefore gets the
EMG in chunks of 20 ms (80 samples), each with the IMU samples up to that moment, and never sees the
rest of the file.

1. **Start.** The stream starts 2 s before the rest phase. The mains frequency is measured before that
   point, on up to 60 s.
2. **Filter.** One causal filter runs through the whole take.
3. **Mask.** Overloaded and lead-off samples are masked, together with the next 0.1 s.
4. **Calibrate.** At the end of the rest phase the rest statistics and thresholds of the features are
   set ([`ml03`](ml03_feature_extraction.md) §4.1). Before that no window can be decoded.
5. **Window.** A window is ready when its EMG has arrived and both IMUs have delivered up to its end.
   It waits at most 0.1 s for the IMUs.
6. **Decode and score.** Labels are attached afterwards.

### Differences from the offline chain

| Step | Replay | Offline |
|------|--------|---------|
| Mains frequency | measured before the stream | measured on the first 60 s of the phases |
| EMG filter | one filter from the start | restarted 2 s before each phase |
| Masks | widened forward only | widened on both sides |
| Reference | RMS of the rest phase | MVC and task data, no effect on rest-relative features |

The features therefore differ slightly at the start of a phase and where samples are masked. The table
`feature_deviation` gives the size of the difference. With the offline settings
(`filter_mode: phase_warmup`, `line_hz: offline`) both chains agree to below 1e-9 in the tests, so they
are the same computation.

The windows of the rest phase can only be decoded when it is over. They count for the false
activations at rest only.

## 3. Decoder

For each person the replay uses the SVM of `ml_eval` that never saw this person. Accuracy differs from
the offline value only through the feature differences above. The model may then be refitted with the
first windows of the person.

| Mode | Calibration | Scored windows |
|------|------|------|
| `none` | none | all guided phases |
| `first` | the first 100 labelled windows after the rest phase (5 s) | from 0.35 s after them |
| `per_phase` | the first 20 labelled windows of each phase (1 s), refit after every phase | of each phase from 0.35 s after them |

Calibration windows are weighted as in the few-shot variant ([`ml05`](ml05_evaluation.md) §6.1). That
variant uses all phases at once. A stream cannot, so `per_phase` grows from phase to phase.

**Smoothing.** Single wrong windows would switch a device on and off. The decision is therefore a vote
over the last 3 windows.

- A movement starts when at least 2 of the 3 windows show it and it has more votes than the current
  class.
- It continues while at least 1 of them does. Otherwise the state is `REST`.
- The state returns to `REST` at every phase start.

## 4. Release detector

The closing muscles hold the jaw up. Before the mouth opens they let go, so a drop of their activity
announces the opening. The detector looks for this drop without any training (X3,
[`an05`](../analysis/an05_timing_and_onsets.md) §3.2).

1. Take the RMS of each closer over the last 50 ms, in dB relative to its rest level, and average the
   closers. Call it $E(t)$.
2. Take the baseline $B(t)$, the median of $E$ between 0.6 and 0.3 s ago.
3. Report a release when $E(t) \le B(t) - 3\thinspace \mathrm{dB}$ holds for 30 ms.
4. Wait at least 0.3 s before the next one.

A release is compared with the mechanical onset of each opening. The chance level comes from randomly
shifted releases, because a detector that fires often also hits by accident. The detector fails when
the closers are already relaxed, because then nothing can drop.

## 5. Metrics

**Latency.** For each onset from rest to a movement, the detection is the first time the smoothed
decision enters the right class, from 0.5 s before the onset to the end of the movement. The latency is
the time of this decision minus the onset. A state left over from the previous movement does not count.

Main columns of the table `summary`, one row per person, feature set and mode:

| Column | Meaning |
|--------|------------|
| `ba_raw`, `ba` | balanced accuracy before and after smoothing |
| `ba_free` | the same in `free_motion`, which is never trained on |
| `ba_k0_same_rows` | without calibration, on the same windows |
| `latency_ms_median`, `detected_frac` | median latency and share of detected onsets |
| `frac_le_150ms`, `frac_anticipatory` | detections within 150 ms, and before the onset |
| `fa_per_min_rest`, `fa_per_min_free` | false starts per minute in the rest phase and in free motion |
| `x3_*` | release detector in the open and close task |
| `chunk_ms_median`, `chunk_ms_p99`, `chunk_ms_max` | computing time per chunk |
| `realtime_factor` | computing time divided by recorded time. Below 1 keeps up |
| `emit_delay_ms_median` | waiting time between window end and decision |
| `*_offline` | the same person in `ml_eval` |

A false start in free motion is a start at a window labelled rest without a labelled onset in the next
0.5 s. `latency_win_ms_median` repeats the latency with the rule of `ml_eval` and is the one to compare
with `latency_ms_median_offline`.

| Other table | Content |
|---|---|
| `decisions` | every decision to start a movement, with time, class, hit or false |
| `release` | release detector per task |
| `feature_deviation` | difference of the features from the offline ones, in offline SDs |

The viewer shows the results on its page Results.

## 6. Parameters

Section `stages.ml_online` of `software/biomech/biomech/etc/biomech.yaml`. Unknown keys are errors.

| Key | Default | Meaning |
|-----|---------|---------|
| `chunk_s` | 0.02 | length of a chunk |
| `model` | `svm` | model from `ml_eval` |
| `feature_sets` | `[emg_imu, imu]` | decoded feature sets |
| `primary_feature_set` | `emg_imu` | the one that decodes inside the timed loop |
| `line_hz` | `preroll` | or `offline` (§2) |
| `filter_mode` | `continuous` | `phase_warmup` is for the test only |
| `imu_max_wait_s` | 0.1 | longest wait for the IMUs |
| `smoothing` | `{n: 3, enter: 2, hold: 1}` | §3, with hold ≤ enter ≤ n |
| `calibration` | `modes`, `first_k: 100`, `per_phase_k: 20`, `guard_s: 0.35`, `weight: balanced` | §3 |
| `latency` | `{pre_s: 0.5, budget_ms: 150}` | §5 |
| `fa_guard_s` | 0.5 | §5 |
| `pids` | `[]` | only these people (empty = all) |
| `n_jobs` | 0 | processes for the model fits (0 = every core) |
| `replay_overlap` | `true` | replay on one core while others fit models. Same decisions |

Windows, masks and release parameters come from `stages.ml_windows`, `signals.emg.mask` and
`stages.timing`. To shorten a run, limit `pids` or `calibration.modes`.

## 7. Not implemented

- Decoding on the Raspberry Pi during a recording, on other embedded hardware or in a closed loop.
- Decoding inside the live viewer. The viewer can replay a take, but the decoder is not connected to
  it.

## 8. Results in the dataset study

Medians over the participants for the SVM without calibration, from the current run.

| Quantity | EMG + IMU | IMU |
|----------|-----------|-----|
| Balanced accuracy, replay | 0.61<!-- \numXFourBaEmgImu --> | 0.62<!-- \numXFourBaImu --> |
| Balanced accuracy, offline | 0.61<!-- \numXFourBaOfflineEmgImu --> | 0.62<!-- \numXFourBaOfflineImu --> |
| Decision latency | 145 ms<!-- \numXFourLatencyEmgImu --> | 135 ms<!-- \numXFourLatencyImu --> |
| False activations at rest | 0.0 per min<!-- \numXFourFalseRestEmgImu --> | 0.0 per min<!-- \numXFourFalseRestImu --> |

99 % of the chunks need less than 4.5 ms<!-- \numXFourChunkPNinetyNine -->, and the real-time factor
is 0.081<!-- \numXFourRealtimeFactor -->. These times are from one run on 8 cores without a graphics
card, with other jobs running, and vary from run to run. Report them as below the 20 ms budget on a
desktop processor.

Values per person are in `online`, `release` and `suppCompute` of the
[supplementary results](../../experiments/dataset_study/supplementary_results/README.md).

## Where it is in the code

| Step | File in `software/ml/ml/online/` |
|------|------|
| Chunks, filter, windows (§2) | `stream.py` |
| Models, calibration, smoothing (§3) | `decoder.py` |
| Release detector (§4) | `release.py` |
| Metrics (§5) | `metrics.py` |
| Stage | `stage.py` |

## See also

[`ml05` evaluation](ml05_evaluation.md), [`ml07` analysis stages](ml07_array_pipeline.md),
[`an05`](../analysis/an05_timing_and_onsets.md) (§3.2 release detector, §5 formulas),
[`s04` EMG signal processing](../software/s04_emg_signal_processing.md).

<!-- docs-reviewed: 2026-12-30 -->
