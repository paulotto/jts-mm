<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# s09 — Mains removal in the EMG (method note)

How the software removes mains interference from the surface EMG, how well that works, and what
it cannot do. Read it before you filter a recording yourself or change `host.emg_filter.mains_mode`.
Where this step sits in the whole EMG chain is on [`s04`](s04_emg_signal_processing.md).

Surface EMG is a few microvolts, the mains field around the body is millivolts. Where the two
electrodes of a pair differ in impedance, the common-mode field turns into a differential signal
that the amplifier cannot reject. It lands in the 20–450 Hz EMG band.

## At a glance

| | Offline (`jtsmm.emg.mains`) | Live (`jtsmm.viewer.processing`) |
|---|---|---|
| Method | least-squares fit of sine and cosine per block, subtracted | quadrature tracker per harmonic with frequency lock |
| Harmonics | 9 by default, up to 450 Hz | up to 8 below 450 Hz (50 to 400 Hz on a 50 Hz grid) |
| Line frequency | measured from the data | viewer `host.emg_check.line_hz` (50 Hz), ML and causal timing the measured value. Pulled onto the grid within ±0.5 Hz (`lock_hz`) |
| Causal | no, fits whole 1 s blocks | yes, state carries across blocks |
| Timestamps | `remove_mains(..., t_us=...)` | `CausalEmgFilter.process_timed(t_us, samples)` |
| Used by | the analysis (`biomech.emg.pipeline.clean`), `plot_emg` default, `jtsmm emg check` noise | the viewer (`mains_mode: track`, default), ML, causal timing, `plot_emg --mains track` |

Both fit and subtract the interference rather than notching a band out. The older biquad notch
bank (still `mains_mode: notch`) removes a 5 Hz band around each of 8 harmonics, 40 Hz of the
EMG band. A fit removes only the coherent tone and leaves broadband EMG at the same frequencies.

## 1. What it cannot do

Filtering is **salvage, not a fix**. Two failure modes survive any filter.

- **Interference that is too large.** Removal is proportional. On a pilot recording a
  channel with 3.2 mV of hum on a 61 kΩ contact came down 19 times and still carried
  168 µV, against 5–20 µV of normal resting EMG. The fit also follows the interference only as
  fast as its block length allows (§6).
- **Clipping.** Once the front end has railed, the samples no longer contain the EMG.

Treat a large `mains_share` (§5) as a hardware finding first. `jtsmm emg check` reports the AC
level of the bias amplifier (n/a while CH8 is railed). Tens of mV there mean the coupling needs
fixing ([`op03`](../operations/op03_troubleshooting.md)).

## 2. Offline fit

`remove_mains(x, fs_hz, t_us=...)` splits the signal into abutting 1 s blocks (`block_s`). In
each block it fits sine and cosine at `k × f0` for every harmonic below 450 Hz plus a 2 Hz margin,
together with an offset and a linear trend. Only the sinusoids are subtracted. A remainder shorter
than one block is merged into the block before it. The function returns the cleaned array in the
input shape and the line frequency it used.

Two options are on in the analysis (`signals.emg.robust_mains`, `signals.emg.mains_amp_order` in
`biomech.yaml`).

- `robust=True` repeats the fit with weights `1 / env²`, where `env` is the local RMS of the
  first residual. An ordinary fit explains part of an EMG burst as hum and then subtracts that
  error over the whole block, which puts a residual hum into the quiet samples next to the burst.
- `amp_order="auto"` lets the amplitude of each harmonic vary within a block as a Legendre
  polynomial of order 0 to 3, chosen per block and channel by the Bayesian information
  criterion. Hum that is modulated by movement then leaves less residual.

## 3. Why the frequency has to be measured

The grid is never exactly 50.000 Hz. Two sessions an hour apart measured 50.016 Hz and
49.986 Hz. A fixed 50.000 Hz model degrades as the grid wanders. At a 50.2 Hz excursion a notch
left 8.4 % of the tone, the tracker 0.02 %.

- Offline, `estimate_line_hz` refines the periodogram peak with a parabola through the log power
  of the three top bins, to about 0.002 Hz from 5 s of data. `measure_line_hz` wraps it and
  returns None when the tone is not clearly present. The analysis measures per take and refines
  per phase ([`s04`](s04_emg_signal_processing.md) §3).
- Live, `HarmonicCanceller` reads the rotation of its own I/Q phasor, which is the frequency
  error, and pulls its oscillators onto the grid. The correction is clamped to `lock_hz` so it
  cannot walk onto the EMG band. It re-locks every 0.25 s of data, so the result does not depend
  on how the stream is chunked.

## 4. The dropout trap

**Warning: row index is not time.** A stream with dropped samples is packed contiguously. Every
filter assumes uniform sampling, so a gap compresses time. On an early pilot take, 2.92 % of the
samples were missing, and index-as-time put the line at 50.224 Hz against a true 50.020 Hz. The
gaps were uneven, so the apparent frequency wandered and no single correction fixed it.

Always pass the timestamps.

```python
from jtsmm.emg.mains import remove_mains

cleaned, f0 = remove_mains(uv, fs_hz, t_us=t_master_us)   # t_us, always
```

With `t_us` the fit and the subtraction run at the real sample times. Least squares does not
need uniform sampling, so no interpolation touches the data. Only the frequency estimate, an FFT,
uses a uniform grid (`uniform_grid`). Fitting on an interpolated grid instead added energy on a
pilot MVC (274 µV instead of 147 µV). Without `t_us` the samples are taken as uniform.

The live tracker assumes that consecutive samples are consecutive in time. At every gap the mains
moves on and the oscillator does not. A median 11 ms gap is 198° of 50 Hz, and with 2.2 gaps per
second the tracker never re-converged. On take 1 it removed nothing (rest 402 µV against 403 µV
raw), while the same tracker on a gap-free copy reached 19–65 µV. The viewer hub therefore feeds
the filter through `process_timed`, which splits a block at every gap and advances the oscillator
phase over the missing samples. Two details of the chain follow from this.

- The canceller runs ahead of the 20 Hz high-pass. A second-order high-pass rings at about
  20 Hz for about 50 ms when the tone jumps phase at a gap, and that ringing is not a sinusoid the
  canceller can model (20 µV residual on a 300 µV tone with 3 % dropouts, 7 µV with the canceller
  first).
- A first-order DC block at 1 Hz runs before the canceller. A 25 mV electrode offset times a
  reference whose phase skips at every gap leaked about 600 µV of phantom tone. A first-order
  block cannot ring at a phase jump.

The live chain is DC block → canceller → high-pass → low-pass. The cause of the gaps is fixed
(`drain_records(limit=…)`), so new recordings should have none. Check with
`jtsmm integrity check` rather than assume, and keep passing `t_us`.

## 5. Using it

Plots with the existing tool:

```bash
python -m jtsmm.tools.plot_emg session.h5 --mains offline    # default, the fit at the recorded timestamps
python -m jtsmm.tools.plot_emg session.h5 --mains track      # what the live viewer shows
python -m jtsmm.tools.plot_emg session.h5 --mains notch      # the old biquad bank
python -m jtsmm.tools.plot_emg session.h5 --mains off        # band-pass only
```

In your own analysis:

```python
import h5py, numpy as np
from jtsmm.emg.mains import remove_mains, mains_share

with h5py.File("session.h5") as f:
    uv = np.asarray(f["emg/samples_uv"])[:, :6]
    t_us = np.asarray(f["emg/t_master_us"])
    fs = float(f["emg"].attrs["sample_rate_sps"])

clean, f0 = remove_mains(uv, fs, t_us=t_us, robust=True, amp_order="auto")   # options of the analysis (§2)
print(f"grid {f0:.3f} Hz, share {mains_share(uv[:, 0], fs, f0):.2f} "
      f"-> {mains_share(clean[:, 0], fs, f0):.2f}")
```

`mains_share()` is the fraction of the 20–450 Hz power that sits within ±1.5 Hz of the line
harmonics. Report it before and after removal. Above about 0.5 the channel is interference with
EMG buried in it, below about 0.1 it is clean. A share that stays high after `remove_mains`
means modulated interference that no filter fixes. The viewer needs no change, since `track` is
the default. To go back, set `host.emg_filter.mains_mode` to `notch` or `off`
([`s08`](s08_runtime_configuration.md)).

## 6. Judging the result

A falling RMS is no proof that filtering worked, because destroying the signal lowers the RMS
too. Judge by rest versus activity on the same channel, since both contain the same
interference (`clean[chewing].std() / clean[rest].std()`).

Resting RMS on that pilot take, `rest` phase, grid at 50.018 Hz, 1073 gaps handled via `t_us`:

| Channel | Before | After | Residual mains share | Chewing / rest |
|---|---|---|---|---|
| `masseter_l` | 139 µV | 5 µV | 0.13 | 7.3 |
| `temporalis_l` | 126 µV | 7 µV | 0.06 | 6.5 |
| `masseter_r` | 403 µV | 11 µV | 0.14 | 5.8 |
| `digastric_r` | 434 µV | 26 µV | 0.27 | 6.7 |
| `digastric_l` | 132 µV | 36 µV | 0.27 | 6.9 |
| `temporalis_r` | 3232 µV | 168 µV | 0.16 | 3.3 |

Before removal, chewing was indistinguishable from rest on five of six channels (ratio 0.99 to
1.06). After it, three channels sit in the normal resting band and two more are close.
`temporalis_r` is 19 times better and still not usable. The live chain gives nearly the same
resting RMS (152 µV instead of 168 µV on `temporalis_r`, within 2 µV elsewhere).

**Cost.** Injecting a known 30 µV band-limited signal shows that 1 s blocks remove about 2 % of
the broadband EMG energy (18 sinusoid parameters per 2000 samples, measured at 2000 SPS).

| `block_s` | Tracks modulation up to | EMG energy removed | Rest RMS (median) |
|---|---|---|---|
| 1.0 s (default) | about 0.5 Hz | about 2 % | 29 µV |
| 0.25 s | about 2 Hz | about 8 % | 15 µV |

Shorter blocks follow a swinging bias loop better and cost more EMG. 1 s is the default because
the residual already reaches the resting floor on most channels.

### 6.1 Design history

- **Missing intercept.** An earlier fit had no constant column, and the in-band RMS rose on two
  channels (132 to 288 µV). An Ag/AgCl pair sits at 10–25 mV of DC offset. With dropped samples a
  sinusoid is no longer orthogonal to a constant, and about 2 % of the offset leaked into the
  fitted tone. With offset and trend columns the in-band RMS falls in every block at the same
  EMG cost. When a linear method makes a signal worse, suspect the model before the data.
- **Tried and not shipped.** A Wiener filter on the bias readback (CH8) kept 96 % of the EMG but
  cancelled only 2.7 times. Spatial common-mode removal mixed EMG between channels. A zero-phase
  tracker matched the block fit but added nothing. Overlapping Hann blocks weakened the
  subtraction, because neighbouring blocks fit slightly different phases.

On synthetic data with 2561 µV of hum over 6.55 µV of EMG and 3 % of the samples dropped, the
shipped fit recovers 6.50 µV, also with a 25 mV offset added. Both cases are tests in
`software/jtsmm/tests/test_emg_mains.py`.

## 7. What `jtsmm emg check` does with it

| Reading | Mains removed first? | Why |
|---|---|---|
| impedance (`\|Z\|`) | no | the 31.25 Hz lead-off tone is fitted jointly with the mains harmonics, so hum cannot leak into it |
| line peak (`line_peak_uv`) | no | it is the mains measurement |
| baseline noise (`noise_rms_uv`) | yes | the limit (10 µV, 15 µV for the digastric) asks whether the electrode is quiet enough for 5–20 µV of resting EMG |

`noise_total_uv` reports the raw in-band RMS for context. A channel can fail the noise check, the
line check or both, and they have different fixes (prepare the electrode again, or deal with the
coupling). The `floating_open` rule needs broadband noise and hum together, so a connected
electrode in a humming room no longer trips it.

## 8. Normalization

An MVC reference recorded under the same interference is inflated, and every %MVC from it is too
low. On the pilot session the digastric MVC amplitudes fell by 87 % once the mains was removed.
**Remove the mains from the MVC with the same settings before taking any reference amplitude.**

## 9. Where things live

| Item | Path |
|---|---|
| offline fit, `estimate_line_hz`, `measure_line_hz`, `uniform_grid`, `mains_share` | `software/jtsmm/jtsmm/emg/mains.py` |
| live canceller, `CausalEmgFilter(mains_mode=…)` | `software/jtsmm/jtsmm/viewer/processing.py` |
| analysis chain (`take_line_hz`, `refine_line_hz`, `clean`) | `software/biomech/biomech/emg/pipeline.py` |
| plot tool `--mains` | `software/jtsmm/jtsmm/tools/plot_emg.py` |
| config key | `host.emg_filter.mains_mode` |
| tests | `software/jtsmm/tests/test_emg_mains.py` |

## See also

[`s04` EMG signal processing](s04_emg_signal_processing.md),
[`an03` sEMG processing](../analysis/an03_emg_processing.md) §2.2,
[`s08` runtime configuration](s08_runtime_configuration.md),
[`op03` troubleshooting](../operations/op03_troubleshooting.md),
[`h03` EMG front end](../hardware/h03_emg_frontend.md).

<!-- docs-reviewed: 2026-12-17 -->
