<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# ml08 — Pseudo-online evaluation

How well would the intent decoder and the causal closer-release detector work in real time? No
exoskeleton exists, so the stage `ml_online` replays recorded takes chunk by chunk through a
strictly causal chain and evaluates intent detection only. It is an exploratory analysis (X4 in
the analysis plan).

```bash
biomech run --config experiments/dataset_study/study.yaml --stage ml_online
```

## At a glance

| Item | As built |
|------|----------|
| What runs | the cohort stage `ml_online` (version 1, depends on `ml_windows`, `ml_eval`, `timing`, `labels`). Code in `ml/online/` (`stream`, `decoder`, `release`, `metrics`, `stage`), tests in `software/ml/tests/test_online.py` |
| Input | each participant's `session.h5`, replayed in 20 ms chunks |
| Decoder | the fold SVM of `ml_eval`, optionally refit with calibration windows of the held-out participant |
| Outputs | tables `summary`, `decisions`, `release`, `feature_deviation`, arrays and views on the viewer's Results page (`online_accuracy`, `online_timeline`, `online_compute`, `online_release`, `online_feature_deviation`) |
| Status | built and evaluated on the dataset study as a replay (results §8). Nothing runs on the Pi or a device (§7) |

## 1. What is shown, and what is not

Shown are the decisions that an online decoder would have made with the information it had at
each moment, and the compute time per chunk on the analysis computer.

Not shown:

- **Closed loop.** Nobody wore an actuated device. There is no feedback, actuation delay or user
  adaptation. The latencies are those of the decision, not of an assistance.
- **Transport.** Samples arrive at their master-clock stamp. USB delays and the BNO085 report
  jitter are not simulated, and the IMU streams are sanitized as offline.
- **Refit time.** Calibration refits count as instantaneous. Their fit time is reported
  (`cal_fit_s`).
- **Embedded hardware.** Compute times are from the analysis computer (one thread). They give the
  order of magnitude, not the time on a Raspberry Pi.

## 2. The causal chain (`ml.online.stream`)

The take is cut into chunks of `chunk_s` of EMG (20 ms, 80 samples at 4 kHz), each with the IMU
samples stamped at or before its last EMG sample. The processor (`OnlineProcessor`) only receives
chunks and never holds the stored arrays.

| Step | Online | Offline (`ml_windows`) |
|------|--------|------------------------|
| Stream | starts `warmup_s` (2 s) before the rest phase and runs to the end of the last windowed phase | per phase, from `warmup_s` before it |
| Mains frequency | measured on up to 60 s before the stream start (`line_hz: preroll`, nominal if less than 1 s) | measured on the first 60 s of the take's phases (`offline`) |
| EMG filter | one stateful `CausalEmgFilter` (tracking mains canceller, 20 to 450 Hz) from the stream start (`filter_mode: continuous`) | a fresh filter per phase, 2 s warm-up discarded |
| Canceller re-lock | at recording gaps only, so the output does not depend on the chunk size | same |
| Masks | rail (`\|x\| >= 0.99` full scale, non-finite) and lead-off, pointwise, grown causally by `dilate_s` (a masked sample masks the next 0.1 s, never earlier ones) | grown on both sides |
| Masked raw samples | held at the last valid value before filtering, NaN after | same |
| Calibration | at the end of the rest phase, with the rest RMS (the % reference), ZC/SSC/WAMP thresholds, rest-relative statistics from the rest windows, and the closer rest level of the release detector. The stage checks that the rest phase ends before every task starts (`rest_precedes_tasks`) | same statistics from the rest phase. The reference comes from the MVC and task data, which the rest-relative features do not depend on |
| Windows | trailing, on the offline grid. A window is emitted once its EMG has arrived and every IMU stream has a sample at or after its last IMU grid point, waiting at most `imu_max_wait_s` (then `imu_late`) | all at once |
| Features | `emg_window_features`, `imu_signals` (phase-anchored 200 Hz grid), `imu_window_features`, `apply_rest_relative`, the offline functions on the same samples | same |
| Labels | attached afterwards for scoring (end-of-window rule). Never an input, except for the calibration windows | same |

The rest windows are produced, and decoded, when the rest phase ends, because their
normalization does not exist before. They are marked `retro` and serve only the false activations
at rest, which are therefore in-sample, as offline. Task windows without a calibration yet are
emitted as undecodable (`n_uncalibrated_task`).

`filter_mode: phase_warmup` adds a filter per phase from `warmup_s` before it. It knows the phase
schedule 2 s ahead and is not causal. With it and the offline mains frequency the stream windows
equal `build_windows` to below 1e-9 (test), which shows that both are the same computation.

With `continuous` the features differ from the offline ones in a transient at phase starts. The
offline filter restarts 2 s before every phase, and its mains tracker has not fully converged by
then. The difference is largest in the spectral and count features. The rest phase starts
identically, and the IMU features agree. `line_hz: preroll` adds a small lasting difference, and
the masks differ where rail or lead-off events occur. The table `feature_deviation` gives the
difference per block in offline SDs.

## 3. Decoder (`ml.online.decoder`)

Per held-out participant the model is the fold model of `ml_eval`, trained on the other
participants' `ml_windows` windows with the fold's `best_params` (`hyper` = `main_loso`), the
same training subsample (`stages.ml_eval.max_train`) and seed. Without a choice a grouped inner
search runs (`hyper` = `inner_search`). Setting `max_train` under `ml_online` is a config error.
`ba_raw` of mode `none` therefore differs from `balanced_accuracy_offline` only through the
feature differences of §2.

The primary feature set's model decodes inside the replay loop, so its cost is in the chunk time.
All modes are then decoded from the stored stream windows with the model in force at each window,
with the same decisions (`inloop_equal_batch`).

| Mode | Calibration windows (stream features, optical labels) | Model in force | Scored windows |
|------|------|------|------|
| `none` | none | fold model | all structured phases (every phase except `free_motion`, the rest phase included) |
| `first` | the first `first_k` (100 = 5 s) decodable labelled windows after the rest block | fold model, refit with them from `guard_s` after the last one | after that |
| `per_phase` | progressive guided calibration, the first `per_phase_k` (20 = 1 s) decodable labelled windows of every structured phase (a phase with fewer is skipped) | refit after each phase's k-th window with the calibration windows of that and all earlier phases | each phase from `guard_s` after its k-th window |

Refits add the calibration windows to the fold's training subsample with the few-shot weights
(`weight: balanced`, [`ml05`](ml05_evaluation.md) §6.1). The few-shot variant of `ml_eval` uses
all phases at once, which a stream cannot, hence the progressive form. A mode without enough
calibration windows has `applicable = false` and no scores.

Smoothing (`smoothing: {n: 3, enter: 2, hold: 1}`) takes the majority over the last 3 decodable
windows with hysteresis. A movement class is entered with at least 2 of them and more than the
current class, and held with at least 1, else REST. Undecodable windows hold the state, which
resets to REST at every phase start. Onset events are the entries into a movement class.

## 4. Release detector (`ml.online.release`)

The causal closer-release detector (X3, [`an05`](../analysis/an05_timing_and_onsets.md) §3.2,
`biomech.timing.release`, frozen parameters of `timing.release`) is fed block by block
(`StreamRelease`) from the causal chain of the stream. It takes the trailing RMS per closer
(50 ms) in dB re its rest level and the mean over the closers. The baseline is the trailing median
of the envelope, decimated to 10 ms, over [t − 0.6, t − 0.3] s. A release is called when the
envelope stays at least 3 dB below the baseline for 30 ms, with 0.3 s refractory time.

NaN envelope values (all closers masked) are handled as offline. Fed from its first sample, the
stream detector equals `detect(causal_db(...))` on the same samples, also with masked stretches
(test). The offline detector runs on a causal chain too, so two differences remain. The stream
detector runs on one filter from the stream start (mains frequency from the pre-roll), the offline
one per task from a 2 s warm-up, so the stream baseline at a task start is not padded. And the
stream rest level is the median of the trailing 50 ms RMS of the stream's rest phase, the offline
one that of the centred 50 ms envelope of the cleaned rest.

Releases are scored against the mechanical opening onsets of `timing.onsets`. The chance level
uses the participant seed and the same rules as offline (circular shift of the decision train in
the rhythmic tasks, random pseudo-onsets otherwise).

## 5. Metrics (`ml.online.metrics`, table `summary` per participant, feature set and mode)

| Column | Definition |
|--------|------------|
| `ba_raw`, `ba` | balanced accuracy of the raw and the smoothed window decisions over the scored windows (decodable, labelled) |
| `ba_free_raw`, `ba_free` | the same on `free_motion`, which is never trained on |
| `ba_k0_same_rows` | mode `none` on the same rows (paired calibration gain) |
| `latency_ms_median` (`_q1`, `_q3`), `detected_frac` | decision latency per REST→class onset of the label track and the share of onsets detected (rule below the table) |
| `frac_le_150ms`, `frac_anticipatory` | detected onsets with latency ≤ `latency.budget_ms` (150 ms, literature budget) and ≤ 0 |
| `latency_win_ms_median` | the latency rule of `ml_eval` (`evaluate.latency`, raw decisions, 2 consecutive windows, window-end times) on the stream. Compare `latency_ms_median_offline` |
| `fa_per_min_free` (`fa_free_n`, `fa_free_minutes`) | smoothed onsets in `free_motion` at a REST-labelled window without a labelled onset in the next `fa_guard_s` (0.5 s), per minute of REST-labelled free motion |
| `fa_per_min_rest` (`_raw`) | `evaluate.false_activations` on the smoothed (raw) decisions in the scored part of the rest phase (NaN for `first`). Compare `fa_per_min_offline` |
| `x3_*` | release detector on the first timing task (`open_close`), with detected share, chance level, median anticipation, false releases per minute, and the offline values. All tasks are in the `release` table |
| `chunk_ms_median`, `chunk_ms_p99`, `chunk_ms_max`, `realtime_factor` | processing time per chunk (one BLAS thread) of the whole chain, in-loop decoding and release detector included, without the calibration chunk (`calibration_ms`). Real-time factor = compute time / stream time |
| `emit_delay_ms_median`, `_max` | decision time − window end (chunk quantization and the IMU wait) |
| info | mains frequency, stream span and calibration facts of the replay (listed below the table) |
| bookkeeping | `n_chunks`, `replay_wall_s`, `n_windows`, `n_decodable`, `n_imu_late`, `n_uncalibrated_task`, `applicable`, `hyper`, `params`, `fit0_s` (fold-model fit), `n_cal` (calibration windows of the last refit), `n_models` (1 + refits), `cal_fit_s`, `n_eval`, `n_onsets`, `inloop_equal_batch` (mode `none`, primary feature set) |
| offline | `balanced_accuracy_offline`, `latency_ms_median_offline`, `fa_per_min_offline`, `free_balanced_accuracy_offline` from the participant's `loso` row of `ml_eval` (same model and feature set) |

**Latency rule.** For each REST→class onset of the label track at `t_on`, the detection is the
first window ending in `[max(t_on − 0.5 s, t_rest), t_off]` at which the smoothed decision enters
that class. The latency is its decision time minus `t_on`, negative when early. The decision time
is that of the emitting chunk, for EMG-only feature sets the chunk in which the EMG part was
complete. A state held over from the previous movement is no detection.

**Info columns.** `line_hz`, `line_source` (`preroll`, `nominal` or `offline`),
`line_hz_preroll`, `line_hz_offline`, `stream_start_us`, `stream_s`, `ref_source`
(`rest_rms`), `rest_precedes_tasks`, `calibration_error`, `mvc_precedes_motion` (from the take
stamps, the MVC take is not used), `calibrated_after_rest_ms` and `c2_lead_ms`. The last is the
opening lead of EMG over motion (C2, rule `timing.onset_rule`) for the latency budget.

Other tables:

- `decisions` lists every onset event per feature set and mode with the decision time `t_us`, the
  window end, class, phase, true label, `kind` (hit, false or other), `scored` (inside the mode's
  scored portion or in free motion) and the latency of hits.
- `release` holds the release detector per task.
- `feature_deviation` holds |Δ| between stream and stored `ml_windows` features per block, in
  offline SDs (§2).

Arrays per participant for the viewer are `online__{pid}__t_us` (decision times), `__t_end_us`,
`__y`, `__yhat` (smoothed, primary feature set, mode `none`), `__yhat_raw`, `__phase` (index
into the phase list) and `__release_us` (release decisions of the stream).

## 6. Parameters (`stages.ml_online`, `software/biomech/biomech/etc/biomech.yaml`)

| Key | Default | Meaning |
|-----|---------|---------|
| `chunk_s` | 0.02 | EMG time per chunk |
| `model` | `svm` | model of the fold models |
| `feature_sets`, `primary_feature_set` | `[emg_imu, imu]`, `emg_imu` | the primary set decodes in the loop and feeds the viewer arrays |
| `line_hz` | `preroll` | `preroll` or `offline` (§2) |
| `filter_mode` | `continuous` | `phase_warmup` for the equivalence test only |
| `imu_max_wait_s` | 0.1 | longest wait of a window for its IMU samples |
| `smoothing` | `{n: 3, enter: 2, hold: 1}` | must satisfy 1 ≤ `hold` ≤ `enter` ≤ `n` |
| `calibration` | `{modes: [none, first, per_phase], first_k: 100, per_phase_k: 20, guard_s: 0.35, weight: balanced}` | §3 |
| `latency` | `{pre_s: 0.5, budget_ms: 150}` | §5 |
| `fa_guard_s` | 0.5 | §5 |
| `pids` | `[]` | subset of participants (empty = all) |
| `n_jobs` | 0 | workers for the model fits (0 = every core, `evaluate.resolve_jobs`) |
| `replay_overlap` | `true` | replays run in their own process on one reserved core while the other cores fit calibration models. `false` runs them one after another. The decisions are the same. The environment variable `ML_ONLINE_REPLAY_OVERLAP=0` or `1` overrides it |

Unknown keys are errors. The windows follow `stages.ml_windows.window`, the masks
`signals.emg.mask`, the nominal mains frequency `signals.emg.nominal_line_hz`, the inner folds and
subsample `stages.ml_eval`, and the release parameters, tasks and onset rule `stages.timing`.

Each replay runs on one thread, so the stage does not inflate its own chunk times. Per participant
and feature set there is one fold model (loaded from the model cache when `ml_eval` fitted it)
plus 1 (`first`) and up to 5 (`per_phase`) refits. Restrict `pids` or `calibration.modes` to
shorten a run.

## 7. Not implemented

- Decoding on the Pi during a recording, on any embedded target, or in a closed loop with a device.
- Replay into the live viewer. `jtsmm.viewer.sources.ReplaySource` and `Hub` can replay a take on
  the wall clock, and `OnlineProcessor` could subscribe to the hub's blocks, but this is not
  wired. The stage replays as fast as possible, which gives the same decisions because the chain
  depends on sample order and time stamps, not on wall time.
- Simulated transport delays and refit times (§1).

## 8. Results in the dataset study

The values come from the `\num…` macros of the paper export, as medians over the participants,
model SVM, mode `none`. They are orientation values of the current run.

| Quantity | EMG + IMU | IMU |
|----------|-----------|-----|
| Balanced accuracy, stream (`ba_raw`) | `\numXFourBaEmgImu` (0.61) | `\numXFourBaImu` (0.62) |
| Balanced accuracy, offline decoder (`ml_eval`) | `\numXFourBaOfflineEmgImu` (0.61) | `\numXFourBaOfflineImu` (0.62) |
| Decision latency (`latency_ms_median`, smoothed) | `\numXFourLatencyEmgImu` (145 ms) | `\numXFourLatencyImu` (135 ms) |
| False activations at rest (`fa_per_min_rest`) | `\numXFourFalseRestEmgImu` (0.0 per min) | `\numXFourFalseRestImu` (0.0 per min) |

The stream decoder reproduces the offline accuracy. The compute time per 20 ms chunk has a P99
of `\numXFourChunkPNinetyNine` (4.5 ms), and the real-time factor is `\numXFourRealtimeFactor`
(0.081). These are wall-clock times of one run on the analysis computer (8 cores, CPU only, other
jobs of the same run in parallel). They vary with the load between runs with identical decisions.
Report them as below the 20 ms chunk budget on a desktop CPU, not as a property of the decoder.

The per-participant values, the release detector per task and the compute times are in `online`,
`release` and `suppCompute` of
[`experiments/dataset_study/supplementary_results/`](../../experiments/dataset_study/supplementary_results/README.md).
No exoskeleton and no closed loop are involved.

## See also

[`ml05` evaluation](ml05_evaluation.md) (few-shot variant), [`ml07` analysis stages](ml07_array_pipeline.md),
[`an05` §3.2 and §5](../analysis/an05_timing_and_onsets.md) (release detector, replay formulas),
[`s04` EMG signal processing](../software/s04_emg_signal_processing.md).

<!-- docs-reviewed: 2026-12-17 -->
