<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# ml02 — EMG conditioning

Before the EMG is cut into windows it is cleaned and scaled. Bad samples are masked, mains hum and
drift are removed, and the amplitude is related to a reference. The whole chain is causal, so the
features are what a decoder would compute during a recording.

```mermaid
flowchart LR
  raw["raw EMG, 4000 Hz"] --> sel["6 muscles by name"] --> mask["mask bad samples"]
  mask --> filt["causal filter, 20 to 450 Hz"] --> ref["scale to reference"] --> out["windows (ml03)"]
```

## 1. The chain

The steps run per experiment phase.

1. Pick the six muscles by their channel name (§2).
2. Mark bad samples and hold the last valid value in their place (§3).
3. Filter causally (§4). The filter starts 2 s before the phase, and this warm-up is discarded.
4. Divide by the reference of the channel (§5).
5. Set the marked samples to NaN. The features treat them as zero.

The filter is the one of the live viewer. The pseudo-online replay runs the same chain chunk by
chunk ([`ml08`](ml08_online.md)).

## 2. Channels

Channels are selected by name, never by position, and a missing muscle is an error.

| Index in the file | Name | Use |
|-------|------|-----|
| 0, 1 | `masseter_r`, `temporalis_r` | input |
| 2, 3 | `digastric_r`, `digastric_l` | input |
| 4, 5 | `masseter_l`, `temporalis_l` | input |
| 6, 7 | `bias_debug`, `drl` | dropped |

Files recorded before 2026-11-03 name the two digastric channels the wrong way round. The reader
corrects this on load ([`an03`](../analysis/an03_emg_processing.md) §1).

## 3. Masks

A loose electrode or an overloaded input gives values that have nothing to do with the muscle. Such
samples are marked and take no part in the features.

A sample is masked when one of these rules applies.

| Rule | Definition |
|------|------------|
| Rail | not finite, or at least 99 % of the full scale of the converter |
| Lead-off | the converter reports a detached electrode for this channel |
| Flat line (optional, off) | no variance within `flatline_window_s` |

Each mask is widened by 0.1 s on both sides. Movement artifacts are **not** masked, because a
wearable decoder would see them too.

## 4. Filter

Surface EMG lies mostly between 20 and 450 Hz. Slower parts come from movement of the electrodes and
cables, and the power grid adds hum at 50 or 60 Hz and its multiples. The filter removes both. It is
causal, which means that its output uses past samples only. The price is a small delay.

- High-pass and low-pass are second-order Butterworth sections. The low-pass corner is at most
  0.9 × the Nyquist frequency.
- The mains canceller follows the hum and its harmonics (up to 8). Recording gaps split the
  stream, so it stays aligned with the time base.
- The mains frequency is measured once per take on the loudest channel, over the first 60 s. The
  search starts at 50 Hz and then tries 60 Hz. Without a clear tone the nominal value is used.

## 5. Normalization

The size of an EMG signal in µV depends on the skin, the electrode position and the muscle. It says
little until it is compared with a reference of the same person and channel, for example a maximum
voluntary contraction (MVC).

`dataset.emg.normalization` selects the reference by which each channel is divided.

| Mode | Reference per channel |
|------|-----------------------|
| `mvc` (default) | 95th percentile of the RMS envelope (0.15 s) during maximum contractions |
| `rest` | RMS of the `rest` phase |
| `none` | none, features stay in µV |

For `mvc` the digastrics use the phase `mvc_opening`, the closing muscles `mvc_closing`. The MVC
take is taken from `--mvc`, then from the configuration, then from the label sidecar. Without an MVC
take the stored reference of the sidecar is used, and without that the build fails.

The reference is computed with the same causal chain as the windows, so both have the same gain.
The stored reference of the sidecar comes from the zero-phase analysis chain, whose gain can
differ slightly.

> [!TIP]
> By default the features are expressed relative to rest
> ([`ml03`](ml03_feature_extraction.md) §4.1). They then do not depend on this reference. It
> matters only with `window.emg_norm: mvc`.

## 6. Leakage rules

Leakage means that information from the test data, or from the future, reaches the training. The
scores then look better than the decoder is. These rules prevent it.

1. No step reads labels. References and thresholds come from the MVC take or the `rest` phase,
   whatever its labels are.
2. No step reads the future.
3. Learned scaling is fitted on the training rows of each fold only.
4. Windows overlap by 75 %. Folds within a person therefore cut time blocks and leave a gap
   between training and test ([`ml04`](ml04_models_and_training.md) §3).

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
  window: {warmup_s: 2.0, emg_band_hz: [20.0, 450.0], emg_norm: rest_relative}
```

The feature columns follow the order of `channels`, not the order in the file.

## Where it is in the code

| Step | File |
|------|------|
| Masks, filter call, references | `ml/core/signals.py` |
| Chain per phase | `ml/core/dataset.py` |
| Causal filter | `jtsmm/viewer/processing.py` (`CausalEmgFilter`) |

## See also

[`ml03` windows and features](ml03_feature_extraction.md),
[`s04` EMG signal processing](../software/s04_emg_signal_processing.md),
[`an03` EMG processing](../analysis/an03_emg_processing.md).

<!-- docs-reviewed: 2026-12-30 -->
