<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-FileCopyrightText: 2026 David Stebich
SPDX-License-Identifier: CC-BY-4.0
-->

# s04 — EMG signal processing

How the recorded surface EMG (sEMG) becomes a cleaned signal, an envelope and onset times. Read
it before you filter `/emg` yourself or change the viewer filter. There are two chains. The
offline chain is zero-phase and gives every result of the papers. The causal chain uses only past
samples and runs in the live viewer, the machine-learning (ML) pipeline and the causal timing
analysis. Details are in [`an03`](../analysis/an03_emg_processing.md) (analysis),
[`an05`](../analysis/an05_timing_and_onsets.md) (onsets) and
[`ml02`](../ml/ml02_emg_preprocessing.md) (ML).

## At a glance

| Step | Offline chain (analysis, papers) | Causal chain (viewer, ML, causal timing) |
|------|----------------------------------|------------------------------------------|
| Input | `/emg/samples_uv` and `/emg/t_master_us`, 4000 SPS | same |
| Line frequency | measured per take, refined per phase | ML training and causal timing use the offline value. The online replay measures it before the stream start ([`ml08`](../ml/ml08_online.md) §2). The viewer starts at `host.emg_check.line_hz` (50 Hz) and locks within ±0.5 Hz |
| Mains removal | least-squares fit of 9 harmonics (up to 450 Hz) in 1 s blocks, subtracted | 1 Hz first-order DC block, then a tracking canceller for 8 harmonics (50 to 400 Hz) |
| Band-pass | 20 to 450 Hz, 4th-order Butterworth, forward and backward | 2nd-order Butterworth high-pass at 20 Hz and low-pass at 450 Hz, single pass |
| Envelope | centred 150 ms moving RMS of the unmasked samples | viewer 5 Hz low-pass of the rectified signal. ML references use a trailing 150 ms RMS |
| Onsets | TKEO (primary), Hodges and Bui, envelope | causal twins of the same detectors |
| Code | `biomech.emg.pipeline.clean`, `biomech.emg.prepare.EmgPrep` | `jtsmm.viewer.processing.CausalEmgFilter` |

## 1. Pipeline overview

```mermaid
flowchart LR
    Raw([samples_uv, t_master_us])
    Line([Line frequency per take and phase])
    Mains([Mains removal, harmonic fit and subtraction])
    BP([Band-pass 20-450 Hz, zero phase])
    Mask([Artifact mask])
    Env([150 ms RMS envelope])
    Norm([% of largest activity recorded])
    Onset([Onset detection])
    Out([Analysis tables])

    Raw --> Line --> Mains --> BP --> Mask --> Env --> Norm --> Out
    Mask --> Onset --> Out
```

`EmgPrep` fixes the order, so every analysis stage sees the same signal. Each protocol phase is
processed on its own. The parameters are `signals.emg.*` in
`software/biomech/biomech/etc/biomech.yaml`. The building blocks are pure functions in
`software/jtsmm/jtsmm/emg/` (`mains.py`, `onset.py`, `outliers.py`), shared by both chains.

## 2. Calibration to microvolts

The ADS1299 delivers 24-bit signed counts. One count (LSB) is

```
LSB_uV = (V_ref / gain) / 2^23 * 1e6
```

With the internal reference of 4.5 V and gain 6 this is about 0.0894 µV. The writer stores
`samples_uv` (float32) next to the counts, with the factors in the `/emg` attribute
`lsb_uv_per_channel` (`jtsmm.config.catalog.channel_lsb_uv`). CH1 to CH6 use the muscle gain.
CH7 (bias debug) and CH8 (DRL readback) always use gain 24, set by fixed firmware register values.

## 3. Line frequency

The grid is never exactly 50.000 Hz. `biomech.emg.pipeline.take_line_hz` measures it on the
loudest channel over the first 60 s of the take. It tries 60 Hz when no 50 Hz tone is found and
falls back to 50 Hz when neither is clearly present. `refine_line_hz` measures each phase and
keeps the take value unless the phase value is clearly measurable and within 0.1 Hz of it.

## 4. Mains removal (50 Hz + harmonics)

Mains pickup is the largest non-EMG signal in a lab, even with the common-mode rejection of the
ADS1299 and the DRL electrode. The code fits the interference and subtracts it instead of
notching a band out.

- **Offline.** `jtsmm.emg.mains.remove_mains` fits sine and cosine at the line frequency and its
  harmonics at the real sample times (`t_us`). An offset and a linear trend are fitted too but
  not subtracted. The analysis calls it with `robust=True`, which down-weights EMG bursts, and
  `amp_order="auto"`, which lets the hum amplitude vary within a block.
- **Causal.** `jtsmm.viewer.processing.HarmonicCanceller` tracks each harmonic with a 0.5 Hz
  quadrature tracker and locks to the real grid frequency. `host.emg_filter.mains_mode` selects
  `track` (default), `notch` (older biquad bank, about 5 Hz per harmonic) or `off`.

Method, measured effect and limits are in [`s09` mains removal](s09_mains_removal.md).

## 5. Band-pass filter (20–450 Hz)

`biomech.emg.pipeline.bandpass` designs `butter(4, [20, 450], btype="band", output="sos")` and
applies it with `sosfiltfilt`. The upper edge is clipped to 0.98 of the Nyquist frequency. Below
20 Hz are electrode offset and movement artifacts, above 450 Hz mostly amplifier noise. Running
forward and backward gives zero phase, so onsets are not shifted. Because this needs the whole
phase, the live viewer uses the causal chain of §10.

## 6. Artifact mask and envelope

Artifacts are masked, never zeroed or replaced (`biomech.emg.artifacts`). The analysis mask holds
samples near the ADC rail, samples with the lead-off bit set and samples whose envelope exceeds 3
times the 95th percentile of the channel's reference contraction, widened by 0.1 s on both sides.
The envelope is the centred 150 ms moving RMS of the unmasked samples (601 samples at 4000 SPS),
undefined where less than half of the window is valid. Rules and values are in
[`an03`](../analysis/an03_emg_processing.md) §2.4 and §2.5.

## 7. Normalization

The MVC take (`jtsmm record --mvc`, protocol in
[`cv03`](../calibration_validation/cv03_emg_setup_mvc.md)) has two phases. A clench in
`mvc_closing` gives the maximal voluntary contraction (MVC) of masseter and temporalis. Opening the
mouth as hard as possible without resistance in `mvc_opening` gives the reference voluntary contraction (RVC) of the
digastric, which is not a true maximum. The papers normalize each channel to the largest
envelope value recorded for it, in these phases or in any task (`signals.emg.reference:
max_recorded`). Take references only from mains-removed EMG, because hum inflates them
([`s09`](s09_mains_removal.md)).

## 8. Onset detection

`jtsmm.emg.onset` has three detectors, each offline and causal:

| Detector | Signal that is thresholded |
|----------|----------------------------|
| `tkeo` (primary) | Teager-Kaiser energy `x[n]² − x[n−1]·x[n+1]`, rectified, 20 ms moving mean |
| `hodges_bui` | rectified signal through a 2nd-order 50 Hz low-pass |
| `envelope` | 50 ms moving RMS |

The threshold is the mean plus 3 SD of the detector signal in a quiet window, in the analysis the
rest phase of the same channel. An onset needs 25 ms above threshold. The causal variant reports
the sample at which the decision is made, so its difference to the offline onset is the delay a
controller would have. See [`an05`](../analysis/an05_timing_and_onsets.md) §1.

## 9. Features

Decoder features (mean absolute value, RMS, waveform length, zero crossings, slope sign changes,
Willison amplitude, band powers, mean frequency) come from `software/ml/ml/core/features.py` on
the causally cleaned signal ([`ml03`](../ml/ml03_feature_extraction.md)). The exploratory spectra
of the analysis are in `biomech/spectral.py` ([`an03`](../analysis/an03_emg_processing.md) §5).
Neither is written into `session.h5`.

## 10. Online vs. offline

`CausalEmgFilter` is pure NumPy, because the recorder venv on the Pi has no SciPy, and keeps its
state across blocks. The canceller runs ahead of the high-pass, because a second-order high-pass
rings near 20 Hz when the mains tone jumps phase at a dropped-sample gap. Feed recorded data
through `process_timed(t_us, samples)` so the canceller advances over gaps
([`s09`](s09_mains_removal.md)). The viewer filters at the native rate and decimates to 500 Hz
for display, with its low-pass at min(450 Hz, 0.9 × 250 Hz) = 225 Hz.

The ML pipeline (`ml.core.signals.causal_emg`) and the causal timing analysis
(`biomech.emg.causal`) use the same class in `track` mode at the measured line frequency. The
timing analysis starts it 2 s before the phase and discards that warm-up.

## 11. Performance acceptance criteria

The acceptance criteria set before the pipeline was built (band power on synthetic data,
envelope with shorted inputs, onset accuracy, feature run time on the Pi 5) have not been checked
as written and are open items in [`IMPROVEMENTS.md`](../../IMPROVEMENTS.md).

## 12. Not implemented

- HDF5 groups `/emg/features` and `/emg/onsets`. Features and onsets live in the analysis and ML tables.
- A Bayesian change-point (two-state hidden Markov) onset detector.
- Hilbert, rectify-and-low-pass or Hann-weighted envelopes in the analysis.
- One `Pipeline(causal=…)` class for both chains, and `jtsmm.io.feature_matrix`.

## 13. References

- De Luca CJ. *"The Use of Surface Electromyography in Biomechanics"*, J Appl Biomech 1997.
- SENIAM project, recommendations for sensor placement and signal processing: <http://www.seniam.org/>.
- de Cheveigné A. *"ZapLine: a simple and effective method to remove power line artifacts"*, NeuroImage 2020.
- Solnik S. et al., *"Teager-Kaiser energy operator signal conditioning improves EMG onset detection"*, Eur J Appl Physiol 2010.
- Hodges PW, Bui BH. *"A comparison of computer-based methods for the determination of onset of muscle contraction using electromyography"*, Electroencephalogr Clin Neurophysiol 1996.
- Castroflorio T. et al., *"Surface EMG of jaw-elevator muscles: effect of electrode location and inter-electrode distance"*, J Oral Rehabil 2005.

## See also

[`s09` mains removal](s09_mains_removal.md),
[`an03` sEMG processing](../analysis/an03_emg_processing.md),
[`an05` timing and onsets](../analysis/an05_timing_and_onsets.md),
[`ml02` EMG conditioning](../ml/ml02_emg_preprocessing.md),
[`ml03` feature extraction](../ml/ml03_feature_extraction.md),
[`h03` EMG front end](../hardware/h03_emg_frontend.md),
[`cv03` EMG setup and MVC](../calibration_validation/cv03_emg_setup_mvc.md).

<!-- docs-reviewed: 2026-12-17 -->
