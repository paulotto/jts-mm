<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-FileCopyrightText: 2026 David Stebich
SPDX-License-Identifier: CC-BY-4.0
-->

# cv03 — EMG setup and MVC calibration

This document specifies the per-subject EMG setup procedure: skin preparation, electrode placement, signal-quality checks, and the Maximum Voluntary Contraction (MVC) protocol used to normalize EMG amplitudes across subjects and sessions.

## 1. Why MVC normalization

Surface EMG amplitudes vary by 5–10× between subjects even for the same muscle and effort. Within a subject, they also drift between sessions (electrode placement, hydration, skin impedance, etc.). Normalizing each channel's signal to a reference percentage of MVC makes signals comparable across subjects and sessions, and is the SENIAM-recommended practice for surface EMG.

## 2. Skin preparation (operator-facing)

Skin preparation for the 13 electrode sites, as run in the recordings, is in
[`op02` §2](../operations/op02_subject_preparation.md#2-skin-preparation-procedure). The
contact of every electrode is then checked with `jtsmm emg check` (§5).

## 3. Electrode placement (per muscle)

The placement per muscle and of the DRL / bias electrode (forehead, as recorded) is in
[`op02` §3](../operations/op02_subject_preparation.md#3-electrode-placement-with-landmarks).
Which channel records which muscle is in [an03 §1](../analysis/an03_emg_processing.md#1-montage),
the one montage table of the project. The digastric is the hardest placement, because
cross-talk from the platysma and the mylohyoid is common there.

## 4. Cable management

The cables of the recordings, how they were led and fixed, and the service loop at the
electrodes are in [`op02` §6](../operations/op02_subject_preparation.md#6-cable-management).

## 5. Signal-quality checks before recording

The operator runs `jtsmm emg check` before starting the recording. It runs lead-off + |Z|, a DRL isolation capture (CH1–CH6 muted), then baseline noise and line frequency:

### 5.1 Lead-off detection

Enables the ADS1299's internal lead-off detection for 5 seconds and reports per-channel pass/fail. A channel fails on a rail-stuck input, a floating input, or |Z| above 50 kΩ. A lead-off comparator trip is reported as a WARN only (not yet bench-verified on this board), and comparator bits are ignored unless the MCU reports its comparators powered (older firmware left them off).

### 5.2 Baseline noise

With the subject relaxed, records 5 s of EMG with lead-off disabled and reports per-channel RMS noise in the 20–450 Hz band. Acceptable: <10 µV RMS per channel for masseter / temporalis; <15 µV RMS for digastric (often noisier due to submandibular skin movement). The limit follows the muscle named in the montage (`jtsmm.emg.check.noise_limit_uv`, `catalog.FULL_CHANNEL_NAMES`): CH3/CH4 (digastric right/left) 15 µV, the other four channels 10 µV. Before 2026-11-09 the code keyed the 15 µV limit to CH5–6, from an earlier montage; the stored checks of the dataset recordings carry that older verdict.

### 5.3 Line-frequency check

Computes the 50 Hz amplitude in the spectrum. Acceptable: <50 µV peak at 50 Hz. If higher, suspect grounding issues, nearby switching electronics, or a missing DRL connection.

If any check fails, the operator re-preps the offending channel and re-runs `jtsmm emg check`.

For a quantitative skin impedance estimate (kΩ per channel, from the ADS1299 lead-off tone at `f_SPS/64`), run `jtsmm emg impedance`. The |Z| panel of the live viewer needs the AC lead-off tone (`leadoff.ac_tone: true`), a bench setting that must stay off for recordings.

## 6. MVC protocol

One MVC take per participant, `jtsmm record --mvc`, before the motion take and with the same
electrodes. As run in the 2026 dataset:

1. **`mvc_opening` (anterior digastric).** The participant opens the mouth as hard as possible
   for about 10 s, without any resistance. Without resistance the digastric does not reach its
   maximum, so its reference is submaximal.
2. **`mvc_closing` (masseter and temporalis).** The participant clenches maximally with the teeth
   in contact, without cotton rolls, for about 10 s. Masseter and temporalis activate together,
   so their references come from the same phase.

The operator presses SPACE at the start and the end of each phase. The prompt names the next
phase. The DRL / bias electrode stays on the forehead (§3). After the take, `jtsmm emg check`
runs the lead-off check again (§7). How the references enter the
normalization, and why each channel is normalized to the largest activity recorded, is in
[`an03` §2.6 and §2.7](../analysis/an03_emg_processing.md#26-reference-contractions-mvc-take).

### 6.1 Bilateral masseter / temporalis (bite)

Clench as in step 2 above. The instructions given to the participants were not recorded
verbatim.

### 6.2 Bilateral anterior digastric (forced opening)

Open the mouth as hard as possible, without resistance, as in step 1 above.

### 6.3 Storage

On **`jtsmm record --mvc`**, two SPACE intervals are stored on `/events` and `/phases` with `kind: mvc` (`mvc_opening`, `mvc_closing`). Cameras and ArUco stay off so the take is EMG-only (MCU IMU/triggers still stream). This is independent of `session.experiment`. Offline, slice `/emg` to those `t_master_us` bounds. The analysis takes the largest masked envelope value of each channel there ([`an03` §2.6](../analysis/an03_emg_processing.md#26-reference-contractions-mvc-take)). A dedicated `/calibration/mvc/` group is not written by the recorder.

```
/phases  name=mvc_opening|mvc_closing  kind=mvc  t_start_us .. t_end_us
/emg/samples_uv   (full session; use phase bounds)
```

**Original plan (not run).** Three 3-s trials per muscle group with 60 s rest, a dental cotton
roll between the molars for the bite, a gauze-wrapped tongue depressor for the chin resistance,
the DRL / bias electrode on the mastoid, and the MVC as the 95th percentile of the peak envelope
across trials.

## 7. Validation acceptance criteria

The MVC calibration is accepted when:

- [ ] All 6 channels' MVC values are above the noise floor (clearly identifiable peaks vs. baseline).
- [ ] Lead-off detection passes on all 6 channels before the MVC take (the check of
      `jtsmm record`) and after it (`jtsmm emg check`).

## 8. Operator notes

- The MVC protocol is performed **before** the main motion-battery acquisitions, with the same electrodes in place; the electrodes are not removed and re-applied between MVC and recording.
- If the electrode falls off mid-session, the operator stops the recording and re-preps; MVC may need to be re-done if a masseter, temporalis, or digastric electrode is replaced (the MVC scale is electrode-position-dependent).
- The analysis normalizes each channel to the largest activity recorded, in the reference contraction or in any task, after the artifact mask has removed brief motion artifacts. The 95th percentile of the reference phase is kept only as an alternative ([`an03` §2.7](../analysis/an03_emg_processing.md#27-normalization-reference-the-largest-activity-recorded)).

## 9. References

- SENIAM project recommendations for surface EMG of the masseter and temporalis: <http://www.seniam.org/>.
- Castroflorio T., Bracco P., Farina D. — *"Surface electromyography in the assessment of jaw elevator muscles"*, J Oral Rehabil 35(8) 2008.
- Burnett D. R. — *"Electromyography of the digastric muscle during reflexive and voluntary movements"*, J Dent Res 56(8) 1977.
- Halaki M., Gi K. — *"Normalization of EMG signals: to normalize or not to normalize and what to normalize to?"*, in *Computational Intelligence in Electromyography Analysis*, IntechOpen 2012.

## See also

[`op02` participant preparation](../operations/op02_subject_preparation.md), [`h03` sEMG front end](../hardware/h03_emg_frontend.md), [`an03` sEMG processing](../analysis/an03_emg_processing.md).

<!-- docs-reviewed: 2026-12-17 -->
