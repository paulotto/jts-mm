<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-FileCopyrightText: 2026 David Stebich
SPDX-License-Identifier: CC-BY-4.0
-->

# s04 — EMG signal processing

This page shows how the recorded surface EMG (sEMG) becomes a clean signal, an envelope and onset
times. It gives an overview of the two processing chains and their parameters. The methods of the
papers are in [`an03`](../analysis/an03_emg_processing.md) (signal) and
[`an05`](../analysis/an05_timing_and_onsets.md) (onsets).

## What the signal is

A contracting muscle fibre produces a small electric pulse. An electrode on the skin adds up the
pulses of many fibres. The result looks like noise whose strength grows with the contraction. It is
disturbed by mains hum, by motion of the skin and cables, and by the noise of the amplifier.
Processing reduces these disturbances and then answers two questions, how strongly and from when on
a muscle is active.

## 1. Two processing chains

The offline chain gives every result of the papers. It looks at the whole phase and does not shift
the signal in time. The causal chain uses only past samples, as a controller would. It runs in the
live viewer, in the machine-learning (ML) pipeline and in the causal timing analysis.

| Step | Offline chain | Causal chain |
|---|---|---|
| Mains hum | fit of 9 harmonics in 1 s blocks, subtracted | DC block (1 Hz), then tracking of 8 harmonics |
| Band-pass | 20 to 450 Hz, 4th order, forward and backward | 20 to 450 Hz, 2nd-order high-pass and low-pass, forward only |
| Envelope | centred 150 ms RMS | viewer 5 Hz low-pass, ML trailing 150 ms RMS |
| Onsets | three detectors | causal versions of the same detectors |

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

The diagram shows the offline chain. Each protocol phase is processed on its own. The parameters are
under `signals.emg` in [`biomech.yaml`](../../software/biomech/biomech/etc/biomech.yaml).

## 2. Calibration to microvolts

The converter delivers 24-bit signed counts. One count is

```math
\mathrm{LSB} = \frac{V_\mathrm{ref}}{G \cdot 2^{23}}
```

with the reference voltage $V_\mathrm{ref} = 4.5$ V and the gain $G$. At gain 6 this is about 0.0894
µV. The recorder stores the converted signal as `samples_uv` and the factors as
`lsb_uv_per_channel`. The muscle channels CH1 to CH6 use the configured gain. CH7 (bias debug) and
CH8 (DRL readback) always use gain 24.

## 3. Line frequency

The hum can only be fitted well when its frequency is known. The grid is never at exactly 50 Hz, so
the code measures it. The offline chain measures it on the loudest channel over the first 60 s of
the recording. It then refines the value per phase, by at most 0.1 Hz. It tries 60 Hz when there is
no 50 Hz tone.

## 4. Mains removal (50 Hz + harmonics)

Power lines induce a hum of 50 Hz and its multiples (harmonics), often the largest disturbance in a
lab. A narrow filter at 50 Hz would remove the hum but also the sEMG at that frequency. Hum is a
steady sine, sEMG is not. The code therefore fits sine waves to the signal and subtracts them.
Method, effect and limits are in [`s09`](s09_mains_removal.md). For the live view,
`host.emg_filter.mains_mode` selects the method.

## 5. Band-pass filter (20–450 Hz)

Surface EMG has most of its energy between 20 and 450 Hz. Below are electrode offset and movement
artifacts, above mostly amplifier noise. The band-pass keeps only this range.

Every filter that uses only past samples delays the signal. The offline filter runs once forward and
once backward over the recording, and the two delays cancel. This is called zero phase and keeps the
onsets in place. A live system cannot do this, because it would need the future.

## 6. Artifact mask and envelope

The cleaned signal swings around zero, so its mean says nothing about strength. The envelope is the
moving RMS, the root of the mean square over a window $W$ of $N$ samples (150 ms):

```math
\mathrm{RMS}(n) = \sqrt{\frac{1}{N} \sum_{k \in W(n)} x_k^2}
```

A longer window gives a smoother but slower curve. The offline window is centred on each sample, the
causal one ends there.

Artifacts are masked, never replaced. The mask covers samples near the limit of the converter,
samples with a lead-off bit, and bursts far above the reference contraction. The envelope uses only
unmasked samples and is undefined where less than half of the window is valid. Limits and values are
in [`an03`](../analysis/an03_emg_processing.md) §2.4 and §2.5.

## 7. Normalization

Microvolts cannot be compared between people, because skin, fat and electrode position change them.
The signal is therefore divided by a reference of the same channel. The papers express each channel
in percent of the largest envelope value recorded for it, in the reference contractions or in any
task.

| Phase of the `--mvc` recording | Muscles | Reference |
|---|---|---|
| `mvc_closing`, clench | masseter, temporalis | maximal voluntary contraction (MVC) |
| `mvc_opening`, hard opening without resistance | digastric | reference contraction (RVC), not a true maximum |

Compute references only after the mains removal, because hum makes them too large. The protocol is
in [`cv03`](../calibration_validation/cv03_emg_setup_mvc.md).

## 8. Onset detection

The onset is the moment when activity rises clearly above rest. The detector first turns the signal
into a smooth curve, then compares it with a threshold. A short spike must not count, so the curve
has to stay above for 25 ms. The threshold is the mean plus 3 SD of a quiet window, in the analysis
the rest phase of the same channel.

| Detector | Signal compared with the threshold |
|---|---|
| `tkeo` (primary) | Teager-Kaiser energy $x_n^2 - x_{n-1}x_{n+1}$, rectified, 20 ms mean |
| `hodges_bui` | rectified signal after a 50 Hz low-pass |
| `envelope` | 50 ms moving RMS |

The Teager-Kaiser energy grows with the amplitude and with the frequency of the signal. A
contraction raises both, so its start stands out more clearly than in the amplitude alone. All
detectors fail when the rest window is not quiet, because the threshold is then too high.

The causal version reports the time of the decision. Its difference to the offline onset is the
delay a controller would see ([`an05`](../analysis/an05_timing_and_onsets.md) §1).

## 9. Using the causal filter

- Feed recorded data through `process_timed(t_us, samples)`, so the filter also advances over gaps.
- Mains removal runs before the high-pass, because the high-pass rings after a gap.
- The viewer shows 500 samples per second. Its low-pass is therefore at 225 Hz.
- The causal timing analysis starts the filter 2 s before a phase and discards this warm-up.

Features for the decoders are described in [`ml03`](../ml/ml03_feature_extraction.md). The recorder
writes no features, envelopes or onsets into `session.h5`.

## Where it is in the code

| Step | File |
|---|---|
| offline chain | [`biomech/emg/`](../../software/biomech/biomech/emg/) (`pipeline.py`, `prepare.py`, `artifacts.py`) |
| mains fit, onset detectors | [`jtsmm/emg/`](../../software/jtsmm/jtsmm/emg/) (`mains.py`, `onset.py`) |
| causal chain | [`jtsmm/viewer/processing.py`](../../software/jtsmm/jtsmm/viewer/processing.py) |

## References

- De Luca CJ. "The use of surface electromyography in biomechanics", J Appl Biomech 1997.
- SENIAM project, sensor placement and signal processing, <http://www.seniam.org/>.
- de Cheveigné A. "ZapLine: a simple and effective method to remove power line artifacts",
  NeuroImage 2020.
- Solnik S. et al. "Teager-Kaiser energy operator signal conditioning improves EMG onset detection",
  Eur J Appl Physiol 2010.
- Hodges PW, Bui BH. "A comparison of computer-based methods for the determination of onset of muscle
  contraction using electromyography", Electroencephalogr Clin Neurophysiol 1996.
- Castroflorio T. et al. "Surface EMG of jaw-elevator muscles: effect of electrode location and
  inter-electrode distance", J Oral Rehabil 2005.

## See also

[Theory](../05_theory.md),
[`s09` mains removal](s09_mains_removal.md),
[`an03` sEMG processing](../analysis/an03_emg_processing.md),
[`an05` timing and onsets](../analysis/an05_timing_and_onsets.md),
[`h03` EMG front end](../hardware/h03_emg_frontend.md).

<!-- docs-reviewed: 2026-12-30 -->
