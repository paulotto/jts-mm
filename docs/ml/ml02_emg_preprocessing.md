<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# ml02 — EMG conditioning

The signal chain applied to `/emg` before windowing. The `ml` command line and the stage
`ml_windows` run the same code (`ml/core/signals.py`, called from `ml/core/dataset.py`). The
chain is causal only, with no zero-phase option. It is the chain of the JTS-MM live viewer
(`jtsmm.viewer.processing`), so offline features are what an online decoder computes, and the
pseudo-online replay runs it chunk by chunk ([`ml08`](ml08_online.md)).

## 1. Chain

```mermaid
flowchart LR
  raw["samples_uv (N, 8) at 4000 Hz"]
  sel["6 muscles by name"]
  mask["masks: rail, lead-off (opt. flat-line), dilated 0.1 s"]
  fill["hold last valid sample"]
  filt["CausalEmgFilter: DC block, tracking mains canceller, 20-450 Hz"]
  ref["% of reference (MVC / rest / none)"]
  nan["masked samples -> NaN"]
  rr["features relative to the rest phase (ml03 §4.1)"]
  raw --> sel --> mask --> fill --> filt --> ref --> nan --> rr
```

Per experiment phase the chain starts `warmup_s` (2 s) before the phase and discards the warm-up
output, so every phase starts with a settled filter.

## 2. Channels

Channels are selected by name from `channel_names`. A missing muscle is an error. The recorded
order (as cabled, `jtsmm.config.catalog.FULL_CHANNEL_NAMES`) is:

| Index | `channel_names` | Use |
|-------|-----------------|-----|
| 0 | `masseter_r` | input |
| 1 | `temporalis_r` | input |
| 2 | `digastric_r` | input |
| 3 | `digastric_l` | input |
| 4 | `masseter_l` | input |
| 5 | `temporalis_l` | input |
| 6 | `bias_debug` | dropped |
| 7 | `drl` | dropped |

Files recorded before 2026-11-03 store the names of index 2 and 3 the other way round, against the
cables. The reader exchanges exactly that list on load
(`jtsmm.io.session_reader.montage_corrected`, [`an03`](../analysis/an03_emg_processing.md) §1).

The feature blocks follow the configured order, not the file order. `dataset.emg.channels`
(§7, default `ml.config.classes.MUSCLE_CHANNEL_NAMES`) is `masseter_r, temporalis_r,
digastric_l, digastric_r, masseter_l, temporalis_l`. The sample rate is read from
`sample_rate_sps`.

## 3. Masks

| Rule | Definition |
|------|------------|
| rail | non-finite, or `\|raw\| ≥ rail_frac` (0.99) × ADC full scale (`lsb_uv_per_channel` × (2²³ − 1)) |
| lead-off | `leadoff_status` `[statp, statn]`. Bit *i* is CH(*i*+1) of the recorded channel index, looked up per column, not per position |
| flat line | optional (`flatline_window_s` > 0), zero variance over the window |

Masks grow by `dilate_s` (0.1 s) on both sides, as in `biomech`. Masked raw samples are held at
the last valid value before filtering, which is causal. After filtering they are set to NaN, and
the feature functions treat them as zero inside a window. Movement artifacts are not masked,
because a wearable decoder sees them too.

## 4. Filter

`jtsmm.viewer.processing.CausalEmgFilter(mains_mode="track")` is fed through `process_timed`.
Dropped samples split the stream, so the canceller stays on the time grid. The stages are a DC
block, a tracking canceller over the mains harmonics in the band (up to 8, below Nyquist), and
second-order Butterworth sections for a 20 Hz high-pass and a 450 Hz low-pass (clamped to
0.9 × Nyquist).

The mains frequency is measured once per take on the loudest channel, over the first 60 s from
the first phase start (`ml.core.signals.line_hz`). The search starts at the nominal `line_hz`
(50 Hz) and then tries the other grid frequency, so a 60 Hz recording is not cleaned at 50 Hz.
With neither tone, or less than 1 s of data, the nominal value is used. This is the `biomech` rule
(`take_line_hz`), and `ml_windows` takes the frequency that `biomech` measured.

## 5. Normalization (`dataset.emg.normalization`)

| Mode | Reference per channel |
|------|-----------------------|
| `mvc` (default) | p95 of the trailing RMS envelope (0.15 s) of the MVC take, in `mvc_opening` for the digastrics and `mvc_closing` for the closers, computed on the causal chain of §1 (`meta.ref_chain = causal`). The MVC take comes from `--mvc`, then `dataset.emg.mvc_session`, then the sidecar's `mvc_session`. Only without an MVC take is the sidecar's `mvc_ref_uv` used (`ref_chain = zero-phase (biomech)`, gain may differ). Without either the build fails |
| `rest` | RMS of the filtered, unlabelled `rest` phase |
| `none` | features in µV |

The reference must come from the same chain as the windows, because the zero-phase `biomech`
chain has another gain. `ml_windows` computes the reference of the `biomech` definition
(`signals.emg.reference`) on the causal chain ([`ml07`](ml07_array_pipeline.md) §1). With the
default `window.emg_norm: rest_relative` ([`ml03`](ml03_feature_extraction.md) §4.1) the features
do not depend on a gain per participant, so the reference matters only for `emg_norm: mvc`.

## 6. Leakage rules

1. No step reads labels. References, thresholds and the rest statistics come from the MVC take
   or the unlabelled rest phase, selected by phase whatever its labels.
2. No step reads the future. The filter is causal, the fill holds the last value, and windows
   trail.
3. Learned statistics (feature scaling) are fit per fold on the training rows only
   ([`ml04`](ml04_models_and_training.md) §4). Windows overlap by 75 %, so within-subject folds
   cut time blocks with a guard band ([`ml04`](ml04_models_and_training.md) §3).

## 7. Configuration

```yaml
dataset:
  emg:
    channels: [masseter_r, temporalis_r, digastric_l, digastric_r, masseter_l, temporalis_l]
    line_hz: 50.0
    normalization: mvc          # mvc | rest | none
    mvc_session: null
    mvc_percentile: 95.0
    envelope_s: 0.15
    quality: {use_leadoff: true, rail_frac: 0.99, dilate_s: 0.1, flatline_window_s: 0.0}
  window: {warmup_s: 2.0, emg_band_hz: [20.0, 450.0], emg_norm: rest_relative, ...}   # ml03
```

## See also

[`ml03` windows and features](ml03_feature_extraction.md),
[`ml07` analysis stages](ml07_array_pipeline.md),
[`s04` EMG signal processing](../software/s04_emg_signal_processing.md),
[`an03` EMG processing](../analysis/an03_emg_processing.md).

<!-- docs-reviewed: 2026-12-17 -->
