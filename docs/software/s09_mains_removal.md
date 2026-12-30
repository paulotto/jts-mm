<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# s09 — Mains removal in the EMG (method note)

Power lines disturb the surface EMG (sEMG) with a hum of 50 Hz. This page explains where the hum comes
from, how the software removes it, how well that works and when it cannot work. Read it before you filter
a recording yourself.

## At a glance

| | Offline (all paper results) | Live (viewer, decoders) |
|---|---|---|
| Method | fit of sine waves in 1 s blocks | tracker for each harmonic |
| Harmonics | 9, up to 450 Hz | up to 8, below 450 Hz |
| Line frequency | measured in the data | locks to the grid within ±0.5 Hz |
| Needs future samples | yes, a whole block | no |

## The idea

**Where the hum comes from.** The body acts as an antenna for the mains field and carries millivolts of
hum. The sEMG is a few microvolts. The amplifier takes the difference of two electrodes, so hum that is
equal at both cancels. When the electrodes have different contact resistance, a part of the hum
remains. It has 50 Hz and multiples of it (harmonics), in the middle of the sEMG band of 20 to 450 Hz.

**Why not a filter.** A notch filter cuts out a narrow band around 50 Hz and every harmonic. With a width
of 5 Hz and 8 harmonics this removes 40 Hz of the sEMG as well.

**What we do.** Hum is a steady sine wave, while sEMG looks like noise. The software finds the sine waves
that fit the signal best and subtracts only them. The sEMG at the same frequencies stays.

## 1. What it cannot do

Filtering repairs a recording only in part. Good electrode contact comes first.

- **Too much hum.** The method reduces hum by a factor, not to zero. In a pilot recording 3.2 mV of hum
  at a contact of 61 kΩ became 19 times smaller. The remaining 168 µV were still far above the 5 to
  20 µV of a resting muscle.
- **Changing hum.** When the hum changes faster than the fit can follow, a part remains (§6).
- **Saturation.** When the amplifier was at its limit, the sEMG is lost.

> [!TIP]
> A high share of hum (§5) is a hardware problem first. Run `jtsmm emg check` and see
> [`op03`](../operations/op03_troubleshooting.md).

## 2. Offline fit

The signal is cut into blocks of 1 s. In each block the hum is modelled as

```math
h(t) = \sum_{k=1}^{K} \bigl( a_k \cos 2\pi k f_0 t + b_k \sin 2\pi k f_0 t \bigr)
```

$f_0$ is the measured line frequency, $k$ the harmonic, and $a_k$, $b_k$ set its strength and phase. The
fit chooses them so that the squared difference to the signal is smallest (least squares). It also fits
an offset and a linear trend, because a constant electrode voltage would otherwise leak into the sines.
Only $h(t)$ is subtracted.

The analysis uses two refinements.

| Option | Problem it solves | How |
|---|---|---|
| `robust=True` | a strong contraction pulls the fit away from the hum | loud samples get a lower weight |
| `amp_order="auto"` | the hum becomes stronger or weaker within a block | the strength may vary as a polynomial of order 0 to 3 |

The weight is one over the squared local RMS of a first fit. The order is chosen per block and channel
by the Bayesian information criterion, which accepts a higher order only when it clearly helps.

## 3. Why the frequency has to be measured

A sine wave with a slightly wrong frequency runs out of step with the hum, and the subtraction fails. The
grid is never at exactly 50 Hz. Two recordings one hour apart had 50.016 Hz and 49.986 Hz.

- **Offline**, the frequency is the peak of the spectrum, refined between its points to about 0.002 Hz
  from 5 s of data. The analysis measures it per recording and refines it per phase.
- **Live**, the tracker compares its own sine with the hum. When the phase between them turns, the
  frequency is wrong and is corrected, by at most ±0.5 Hz. At a grid of 50.2 Hz it left 0.02 % of the
  hum, a fixed notch filter 8.4 %.

## 4. The dropout trap

> [!WARNING]
> The row number is not time. When samples are missing, the rows after the gap move closer together.
> Always pass the time stamps, otherwise the hum seems to have the wrong frequency.

In an early pilot recording 2.92 % of the samples were missing. Counted by rows, the hum appeared at
50.224 Hz instead of 50.020 Hz, and the removal failed.

```python
from jtsmm.emg.mains import remove_mains

cleaned, f0 = remove_mains(uv, fs_hz, t_us=t_master_us)   # t_us, always
```

With `t_us` the sine waves are computed at the real sample times. Do not fill the gaps by interpolation,
which adds errors. The live filter needs the times too. Use `CausalEmgFilter.process_timed(t_us, samples)`,
which moves the tracker on over each gap.

The live chain has a fixed order, DC block at 1 Hz, tracker, high-pass at 20 Hz, low-pass. The high-pass
comes after the tracker, because it rings after a gap and the tracker cannot follow that.

New recordings should have no gaps. `jtsmm integrity check` shows them.

## 5. Using it

Plot a recording and compare the methods:

```bash
python -m jtsmm.tools.plot_emg session.h5 --mains offline    # default, as in the analysis
python -m jtsmm.tools.plot_emg session.h5 --mains track      # as in the live viewer
python -m jtsmm.tools.plot_emg session.h5 --mains notch      # old notch filters
python -m jtsmm.tools.plot_emg session.h5 --mains off        # band-pass only
```

Clean a recording in Python:

```python
import h5py, numpy as np
from jtsmm.emg.mains import remove_mains, mains_share

with h5py.File("session.h5") as f:
    uv = np.asarray(f["emg/samples_uv"])[:, :6]
    t_us = np.asarray(f["emg/t_master_us"])
    fs = float(f["emg"].attrs["sample_rate_sps"])

clean, f0 = remove_mains(uv, fs, t_us=t_us, robust=True, amp_order="auto")   # options of the analysis
print(f"grid {f0:.3f} Hz, share {mains_share(uv[:, 0], fs, f0):.2f} "
      f"-> {mains_share(clean[:, 0], fs, f0):.2f}")
```

The **mains share** is the part of the signal power between 20 and 450 Hz that lies within ±1.5 Hz of a
harmonic. Report it before and after the removal.

| Mains share | Meaning |
|---|---|
| below about 0.1 | clean |
| above about 0.5 | mostly hum |
| still high after the removal | the hum changes too fast, no filter helps |

The viewer uses the tracker by default. `host.emg_filter.mains_mode` selects `track`, `notch` or `off`.

## 6. Judging the result

A smaller signal is no proof of success, because a filter that destroys the sEMG also makes it smaller.
Compare activity with rest on the same channel. Both contain the same hum, so their ratio rises only when
the hum goes and the sEMG stays.

This pilot recording shows the effect. Before the removal, five of six channels had the same level in
chewing and rest (ratio 0.99 to 1.06).

| Channel | Rest before | Rest after | Mains share after | Chewing / rest after |
|---|---|---|---|---|
| `masseter_l` | 139 µV | 5 µV | 0.13 | 7.3 |
| `temporalis_l` | 126 µV | 7 µV | 0.06 | 6.5 |
| `masseter_r` | 403 µV | 11 µV | 0.14 | 5.8 |
| `digastric_r` | 434 µV | 26 µV | 0.27 | 6.7 |
| `digastric_l` | 132 µV | 36 µV | 0.27 | 6.9 |
| `temporalis_r` | 3232 µV | 168 µV | 0.16 | 3.3 |

`temporalis_r` is much better but still not usable. The live tracker gives nearly the same values.

**Block length.** Short blocks follow changing hum better but take away more sEMG, because the fit has
fewer samples per parameter.

| Block | Follows changes up to | sEMG energy removed | Rest RMS (median) |
|---|---|---|---|
| 1 s (default) | about 0.5 Hz | about 2 % | 29 µV |
| 0.25 s | about 2 Hz | about 8 % | 15 µV |

## 7. What `jtsmm emg check` does with it

| Reading | Hum removed first? | Why |
|---|---|---|
| Impedance | no | the hum is fitted together with the 31.25 Hz test tone |
| Line peak | no | it measures the hum itself |
| Noise, limit 10 µV, digastric 15 µV | yes | it asks whether the electrode is quiet enough for a resting muscle |

A channel can fail the noise check or the line check. The first needs a new preparation of the skin, the
second less coupling of the mains field ([`op03`](../operations/op03_troubleshooting.md) §2).

## 8. Normalization

Remove the hum from the reference contraction with the same settings before you compute its amplitude.
Hum makes the reference too large, and all percentages become too small. In a pilot recording the
reference of the digastric fell by 87 % once the hum was gone.

## Where it is in the code

| Part | File |
|---|---|
| offline fit, line frequency, mains share | [`emg/mains.py`](../../software/jtsmm/jtsmm/emg/mains.py) |
| live tracker | [`viewer/processing.py`](../../software/jtsmm/jtsmm/viewer/processing.py) |
| use in the analysis | [`biomech/emg/pipeline.py`](../../software/biomech/biomech/emg/pipeline.py) |
| tests with known hum | [`tests/test_emg_mains.py`](../../software/jtsmm/tests/test_emg_mains.py) |

## See also

[Theory](../05_theory.md),
[`s04` EMG signal processing](s04_emg_signal_processing.md),
[`an03` sEMG processing](../analysis/an03_emg_processing.md),
[`op03` troubleshooting](../operations/op03_troubleshooting.md),
[`h03` EMG front end](../hardware/h03_emg_frontend.md).

<!-- docs-reviewed: 2026-12-30 -->
