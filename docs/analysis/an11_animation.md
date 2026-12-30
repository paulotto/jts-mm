<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# an11 — Animated visualizer

The animator renders synchronized videos of one take (the jaw, the tracking and every
modality) or of the whole cohort, from the stored results and the recorded session. Outputs
are MP4 (also WebM or GIF) with a manifest, clip files from which the video can be re-rendered
alone, an interactive Plotly preview for the viewer, a vector filmstrip for LaTeX and PNG
frames for the LaTeX `animate` package. The dataset paper (JNER) ships seven of these videos
as additional files and the systems paper (IEEE Sensors) two (§4.5). Code:
`software/biomech/biomech/anim/`, command `biomech animate`, viewer page *Videos*
([an09](an09_viewer.md)).

```bash
biomech animate --config experiments/dataset_study/study.yaml --pid s01 --layout multimodal \
    --phase chewing --speed 0.5 --fps 30 --size 1080p
# -> data/analysis/icorr2027/videos/multimodal_P<n>_chewing.mp4 (+ .json, .clip.npz, .clip.json; P<n> = pseudonym)
make -C experiments/dataset_study video          # s01, multimodal, chewing, 0.5x, 1080p, plus --filmstrip

# A video of the dataset paper, from the paper's store (<pin> is the snapshot of paper_dataset.yaml)
biomech animate --config experiments/dataset_study/study.yaml --variant reporting_population \
    --snapshot <pin> --pid <pid> --layout v2_intent --theme light
# -> videos/v2_intent_P<n>_open_close_1x_light.mp4 with .json, .vtt, .clip.npz/.clip.json, _filmstrip.png

# Re-render from the clip alone (no --config, no store, no session)
biomech animate --from-clip data/analysis/icorr2027/videos/v2_intent_P<n>_open_close_1x_light.clip.json \
    --theme light --size 720p
```

| Option | Meaning |
|---|---|
| `--layout` | `multimodal` (default), `kinematics`, `tracking`, `emg`, `cohort`, the supplementary-video layouts `v1_hinge`, `v2_intent`, `v3_release` (§4.2), `validation` (systems paper, validation study only, §4.3), `workspace3d`, `emg_spectrogram`, `onset_rules` (§4.4) |
| `--pid` | participant (study id, files carry only the pseudonym), not for the cohort layouts `cohort` and `workspace3d` |
| `--variant`, `--snapshot` | the store to read (a paper set's, e.g. `--variant reporting_population --snapshot <pin>` with the `snapshot:` of `paper_dataset.yaml`), recorded in the manifest |
| `--phase` | phase to play, repeat it for several phases with cuts between them. Default `chewing`, for `v1_hinge`, `v2_intent`, `validation` and `onset_rules` `open_close`, for `v3_release` `open_close` and `chewing` side by side. For `cohort` the task (default `open_close`), `workspace3d` uses every task |
| `--t0`, `--t1` | window in seconds from the start of each selected phase |
| `--speed` | playback speed (default 0.5, `v2_intent` 1 for simulated real time), 0.25 is slow motion, 4 a time-lapse. For `cohort` cycles per second |
| `--fps`, `--size` | frame rate (default 30), `1080p` (default), `720p`, `4k`, `print` (7.16 in at 300 dpi = 2148 × 1208), a width, or `WxH` |
| `--theme` | `dark` (default for videos) or `light` (the papers' videos) |
| `--with-camera` | include the camera previews (off by default, §8) |
| `--window BEFORE AFTER` | scrolling panels, seconds before and after the cursor (default 3 1, `v2_intent` always uses AFTER = 0) |
| `--trail S` | length of the fading path behind moving landmarks (default 1 s) |
| `--captions FILE` | JSON list of `[start_s, end_s, text]` cues in video seconds, replaces a layout's default burned-in captions |
| `--from-clip FILE` | re-render from `<stem>.clip.npz` + `<stem>.clip.json` (either path) without `--config`. `--speed`, `--fps`, `--theme`, `--size`, `--window`, `--trail`, `--captions` override the clip's settings (size default: the original render's). Output `<clip folder>/<stem>.mp4` with the stem of the new settings |
| `--out FILE` | `.mp4`, `.webm` or `.gif`, default `<out_dir>/videos/<stem>.mp4` (§5.5) |
| `--filmstrip` | also write a pgfplots filmstrip of six key frames (`<video>_tex/`, §7) |
| `--animate-tex` | also write PNG frames and an `\animategraphics` snippet (`<video>_animate/`, §7) |
| `-j` | render workers (default 0 = up to 8) |

## 1. Modules

An animation is a static `FigureSpec` background plus dynamic layers sampled on a video
timeline. There is no second plotting system. Backgrounds are rendered with
`viz.render_mpl.build`, with the tokens, units, tick rules and layout engine of the paper
figures ([an08 §4](an08_results_api_and_export.md#4-figure-and-table-export-biomechviz)),
scaled by 1.4 for video.

| Module | Role |
|---|---|
| `anim/timeline.py` | `Timeline(segments, fps, speed)`: video time ↔ master clock, phase cuts, chunks (§2) |
| `anim/source.py` | `Clip` (one participant: kinematics, EMG, IMU, labels, decoder decisions, optical poses and quality, previews, and in `extra` the derived modalities `hinge`, `release`, `online`, `validation`) and `CohortClip`, both read through `DataContext`. A modality that cannot be loaded is left out with a logged warning (`_skip`) and the layout re-flows |
| `anim/layers.py` | the dynamic layers (§3) |
| `anim/layouts.py` | the five core layouts, the frame compositor `Scene`, `Animation` (a picklable recipe) with `make()`, `video_stem`, and the per-layout hooks (`EXTRAS`, `TIMELINES`, `PREVIEWS`, `DEFAULT_PHASES`, `DEFAULT_SPEED`, `BANNERS`, `STILLS`, `STILL_WIDTH`, `COHORT_LAYOUTS`, `COHORT_LOADERS`) |
| `anim/supplementary.py` | `v1_hinge`, `v2_intent`, `v3_release` (§4.2) |
| `anim/validation_video.py` | `validation` (§4.3) |
| `anim/r8_videos.py` | `workspace3d`, `emg_spectrogram`, `onset_rules` (§4.4) |
| `anim/clipfile.py` | `save_clip`, `load_clip_file`, `clip_stem` (§5.4) |
| `anim/render_video.py` | parallel chunked encoding, progress and cancel, clip files, `write_vtt`, `filmstrip_png`, `probe`, `decode`, `verify_sync` (§5) |
| `anim/render_plotly.py` | `preview_figure`: Plotly frames and a slider (§6) |
| `anim/render_latex.py` | `filmstrip` and `animate_frames` (§7) |
| `anim/timecode.py` | the hidden per-frame timecode (`stamp`, `read_timecode`, §5.3) |

The added layouts register into `layouts.LAYOUTS` on import of `biomech.anim`. They are
presentation code (not part of any cache key, [an08 §1](an08_results_api_and_export.md#1-run-api-biomechpipeline)).
Every number on screen comes from the stored results, the configuration the stages ran with
or a named display constant.

## 2. Timeline

- `Timeline` maps video time to the master clock (`t_master_us`). The segments (phases or
  windows) play back to back at `speed` × real time. The video cuts between segments, so the
  gap between two phases is never shown.
- Frame *k* shows the instant at video time *k*/fps.
- `to_master` and `to_video` are exact inverses inside the segments, which are half-open.
- The on-screen clock shows seconds since the start of the current segment.
- `cohort` plays a pseudo-clock: one cycle (0–100 %) lasts 1/`speed` s and is looped (`loops`).
- A layout may bring its own timeline (`layouts.TIMELINES`, e.g. `v3_release` and
  `onset_rules`). The header progress bar follows the frame's segment, so segments may overlap
  in master time.

## 3. Layers

Every layer works in three steps.

1. `prepare(t_us, seg)` computes the state of every frame once, vectorized through
   `biomech.timebase` (linear interpolation, sample-and-hold or nearest sample, slerp for
   rotations). It never interpolates across a gap longer than `GAP_S` = 0.25 s. Scrolling
   lines are broken at such gaps (`layers.break_gaps`), so no line crosses missing data, and
   coloured paths draw samples without a value in a neutral grey (`NAN_RGB`), never as the
   lowest ramp colour (the Plotly preview leaves them out).
2. `series(i)` returns that state as backend-neutral `Series`. The Plotly preview and the
   filmstrip are built from these, so every output shows the same numbers.
3. `mpl_init` and `mpl_update` create animated matplotlib artists once and then only set their
   data. This is the fast path for video.

| Layer | Shows |
|---|---|
| `Trail` | A moving landmark and its trail over exactly [t − τ, t] (interpolated tail, the samples inside, interpolated head), fading with age. The incisor trail is coloured by incisal speed on the sequential ramp, oriented per theme so that faster means more contrast. `Marker` is a trail with τ = 0 |
| `Pose` | The mandible as a ghost outline (condyle, molar, incisor, molar, condyle) with a translucent dental arch and the frame triad at the incisor. While \|ω\| ≥ 20 °/s it also shows the instantaneous helical axis through q = r + ω×v/\|ω\|², the point closest to the condylar midpoint, clipped to the panel box. Here ω is the angular velocity, v the incisor velocity and r the incisor position (stored spatial `omega` and `incisor_vel`, [an02](an02_frames_and_kinematics.md)). In a plane the axis appears as its pierce point through the midsagittal plane, the instantaneous centre of rotation (×) |
| `Scope` | Scrolling time series over the window [t + w₀, t + w₁] (default −3 s … +1 s) against time relative to now, with dots at the current values on the dashed "now" line |
| `Cursor` | A time line on a full-window panel |
| `Ribbon` | Coloured rows (intent label, decoder decisions, tracking quality) scrolling with the window. The decoder row "Decoded" holds the window decisions of `ml_eval` (leave-one-subject-out, primary model, EMG + IMU, arrays `pred__<pid>__emg_imu__t_us` / `__yhat`) coloured by the decided class. They are decisions, not calibrated probabilities. The ribbon legend lists the classes |
| `Image` | The camera preview held at or before t (previews arrive at about 8 Hz), blank when the latest frame is older than 0.6 s |
| `Triads` | Optical bodies in the camera frame with name tags |
| `Bars` | Instantaneous activation per muscle |
| `Text`, `Chip` | Header (pseudonym, phase, clock, speed) and the current intent label as a coloured chip (`Chip(method="hold")`, the latest value at or before t) |
| `Outline` | A moving polyline through K points, e.g. the fixed-hinge ghost of the mandible outline, or (K = 2) a vector such as the hinge residual, with a head marker |
| `Events` | Event markers in the scrolling window at their time relative to now. With a window ending at 0 an event appears only once it has happened |
| `Tally` | Live counters (running counts, last and median value of events up to now) over the played segments in play order |
| `Caption` | Burned-in captions, the cue `(start_s, end_s, text)` playing at the frame's video time, wrapped to two lines |
| `Shifted` | Any layer shown at master time t + offset (the right column of `v3_release`) |
| `Spin` | A 3-D panel turning, the axes redrawn every frame |
| `ScrollImage` | A scrolling image strip |
| `Profile` | Curves over a fixed x at the current instant |
| `SegmentTrace`, `SegmentEvents` | One window per segment, revealed by the cursor, events appear once passed |

Colours follow `viz/style.py`. Muscles and landmarks keep their entity colours, axes use
`axis:x/y/z`, the speed ramp is `SEQUENTIAL`, and the IMU angle is dashed in the sky hue of the
IMU feature set (`anim:imu`) next to the solid optical angle.

| Item | Colour |
|---|---|
| Intent labels | REST grey, OPEN orange (openers), CLOSE blue (closers), PROTRUSION green, RETRUSION vermillion, LEFT purple, RIGHT sky |
| Tracking quality | quiet when fine: 2 cameras faint grey, 1 camera yellow, lost `ink2` (high contrast) |

## 4. Layouts

Regions are separate specs, each fitted to its box on a 12.8 × 7.2 in design canvas. Stacked
regions share their axis columns, so the time axes of a column line up. Units sit in the
panel titles of the EMG and angle panels. Missing modalities drop their panels and the rest
re-flow (without IMU the angle panel shows only the optical angle, without labels or optical
data there is no ribbon, without EMG the angle panel takes the whole right column). A layout
without any data raises `ValueError`. Layout names in the viewer come from `vocab.yaml`
(domain `video_layout`).

### 4.1 Core layouts

| Layout | Regions |
|---|---|
| `multimodal` | 3-D mandible (ghost, trails, triad, helical axis), sagittal plane (rotation centre), scrolling closer and opener EMG (% of max recorded, the largest activity recorded, D11), optical and IMU opening angle, intent-label and tracking-quality ribbons, optional camera views, key strip |
| `kinematics` | 3-D mandible, sagittal, frontal and horizontal planes on one mm-for-mm scale, opening angle with cursor |
| `tracking` | the optical scene in the camera frame (body triads, faint origin paths), tags detected, reprojection RMS, cameras per body (rows named by body, "Head piece", "Mouth piece", "Tool"), optional camera views |
| `emg` | activation raster (% of max recorded, sequential ramp, colour bar) and closer and opener envelopes with a sweeping cursor, instantaneous bars |
| `cohort` | every participant's cycle-normalized incisor paths in the sagittal plane (single cycles faint, participant mean, speed-coloured trail), in the grid that gives the largest mm-for-mm panels |

### 4.2 Supplementary videos 1 to 3

Three layouts in `anim/supplementary.py`, rendered like every other layout. The derived data
are loaded once by `source.EXTRAS` (only for the layout that needs them, `layouts.EXTRAS`) and
travel in the clip files. Each has burned-in captions (default cues per layout, spread
evenly over each segment's video time, replaced by `--captions` or `make(captions=...)`) with
a `.vtt` file of the same cues, a caption band above the key strip, and a PNG filmstrip.
No exoskeleton or closed-loop device exists. Decoder decisions are an offline replay of
recorded data (pseudo-online, [ml08](../ml/ml08_online.md)), never a device's actions.

**`v1_hinge`, "not a hinge"** (default phase `open_close`). It shows the misalignment of a
fixed hinge (C1).
- The hinge (`extra["hinge"]`) is the participant's best-fit fixed hinge from stage
  `kinematics`, table `hinge`, model `hinge_fit`: axis direction `axis_x/y/z` through its
  point at y = 0 (`axis_pierce_x_mm`, `axis_pierce_z_mm`). The ghost mandible starts from the
  closed reference pose `T_closed` (kinematics arrays) and turns about the fixed axis by the
  angle that best maps the five landmarks onto the measured ones at each sample
  (`kinematics.hinge_fit.best_angles`, the fit's own rule). Residual = measured − ghost at
  the incisor. The fit references each opening to its own closed start pose, while the video
  uses one closed pose throughout, so its residual can exceed the table's RMS. The caption
  says so and quotes the table's RMS and maximum.
- Panels are the 3-D mandible (measured pose, condyle and incisor trails, helical axis, no
  frame triad) with the ghost (yellow, dashed), the fixed axis (yellow) and the residual
  arrow (green, from ghost to measured incisor, drawn ×1, 2, 5, … when it would be invisible,
  the gain in key and caption), the sagittal plane with the same overlays and the fixed
  axis's pierce point (◆), the residual magnitude over time, and an inset of opening angle
  against incisal displacement (|incisor − closed incisor|), measured (trail) and fixed-hinge
  prediction (yellow). The jaw views widen to include the fixed axis when it lies within
  80 mm of the jaw box, otherwise the caption gives its pierce point.

**`v2_intent`, "intent cues in simulated real time"** (default phase `open_close`, speed 1).
- A banner "simulated real time, no device" under the header (bold, burned in, with "(played
  at 0.5×)" appended when the speed is not 1), also `banner` in the manifest.
- Past only. Every scrolling panel shows [t − BEFORE, t] (AFTER forced to 0), events appear
  when they happen, and decoder decisions are held from their emission time on
  (`RibbonRow(method="hold")`, never the nearest sample).
- Release (`extra["release"]`). The causal closer-release detector (X3,
  `biomech.timing.release`) recomputed from the session exactly as the timing stage does:
  causally cleaned EMG (`EmgPrep.causal`), rest level of the same chain, group closer
  envelope E in dB re rest (`causal_db`), threshold = lagged baseline − `drop_db`
  (`source.release_threshold`, the baseline of `detect`), decisions `detect(...)` (▼). A test
  checks that `detect` decides exactly where E ≤ the drawn threshold has held for `hold_s`.
  Envelope and threshold are kept at 200 Hz for display.
- Stream decoder (`extra["online"]`). Stage `ml_online` cohort arrays
  `online__<pid>__{t_us, t_end_us, y, yhat, yhat_raw, release_us}` (primary feature set, no
  calibration) and table `decisions` (same feature set, mode `none`, hit / false / other,
  latency). Ribbon rows are the label (labels stage), the stream decision (smoothed) and the
  stream raw decision. The stream's own release decisions are purple ticks (|) in the
  envelope panel.
- Counters (`Tally`, right column). Stream decision now, label now, onsets detected, last and
  median decision latency so far, false activations, other decision changes, release
  decisions (detector and stream), counted up to the current instant.
- Opener activation (emg stage, % of max recorded) and the opening angles (optical, IMU) are
  the offline signals. Only the release chain and the stream decisions are causal.

**`v3_release`, open-close against chewing** (default phases `open_close`, `chewing`).
- Two phases side by side, played in step from each phase's start (`--t0/--t1` cut both).
  The timeline has one segment, the first phase, as long as the shorter phase, and the right
  column's layers are `Shifted` by the offset between the phase starts. The hidden timecode
  carries the left phase's master time, and the header names both phases.
- Per column the closer envelope with the release threshold and decisions (as in
  `v2_intent`), the opening angle, and the running count of release decisions (with the rate
  per minute after 5 s). Both columns share the y scales (limits from both phases) and the
  time window.

### 4.3 Systems-paper video (`validation`)

`anim/validation_video.py`, validation study only
(`biomech animate --config experiments/jtsmm_validation/study.yaml --layout validation --pid
s10`). It shows JTS-MM against Qualisys from the stored `ref_kinematics` / `ref_fusion`
arrays only (loader `source.EXTRAS["validation"]`, cut to the clip, carried in the clip
files).
- Left, the mandible of both systems as the triangle lower incisor to condyles in 3-D and in
  the sagittal and frontal planes. JTS-MM is blue solid after the constant frame alignment
  (frames aligned, VD3), Qualisys dashed, with incisor trails.
- Right, scrolling, the opening rotation of both systems, the incisor disagreement, and the
  rotation disagreement of the JTS-MM optics and of the IMU alone (green, IMU alone, VD10).
  Each is drawn in full on the frames the stored numbers use (evaluated tasks, reference not
  gated, the same n as the tables) and faint elsewhere. Rows mark frames excluded by the
  reference-quality gate or with the calibration tool in view. A key.
- No burned-in captions by default (since 2026-12-04, the paper's supplement explains the
  panels), `--captions` adds the band. It gets a PNG filmstrip.

### 4.4 Workspace, EMG spectrogram and onset rules

Three layouts in `anim/r8_videos.py`. Each has burned-in subtitles (and the `.vtt`) and a
PNG filmstrip at 1280 px per frame (`STILL_WIDTH`), usable as a paper figure when rendered
with `--theme light`.

| Layout | Shows |
|---|---|
| `workspace3d` | All participants (no `--pid`, a cohort layout in `layouts.COHORT_LAYOUTS`). Every incisal position of the five tasks as displacement from rest (`kin_r8.incisor_cloud`, thinned to `WS_POINTS` = 500 per participant, colour and marker per participant), the convex hull of all positions as a cage (`kin_r8.hull_cage`, volume) and the design box of the stored 95th-percentile requirements (`kin_r8.design_box`, backward by `posterior_excursion_mm` when stored, else from rest), turning once in `ROT_S` = 24 s at speed 1 on an equal-mm cube. Right, the participants with their share outside the box and the stored design values |
| `emg_spectrogram` | One participant and task (default chewing). Band-passed EMG of the six channels (one row each, scaled to its 99.5th percentile, min/max-decimated to 1 ms bins), closer and opener envelopes, opening angle. Right, a scrolling short-time spectrum per muscle group (window and overlap of `emg_r8`, channel spectra averaged in the group, masked windows grey) and the group spectra at the current instant |
| `onset_rules` | One participant, open-close, up to `ONSET_CYCLES` = 8 consecutive cycles (the run with most usable cycles), one segment per cycle (the onset search window ± `ONSET_MARGIN_S` = 0.15 s). The digastric with more usable cycles, its band-passed EMG and TKEO against the rest threshold (recomputed as in `emg_r8`), the mechanical onset at 0, the search window shaded, the stored first-onset (▼) and driving-burst (◆) onsets appearing as the cursor passes them. Right, per rule this cycle's lead and usability and the running count and median lead, one subtitle line per cycle |

### 4.5 Videos the papers ship

A paper set lists its videos under `supplementary_videos:` (`{layout, pid?, phase?, speed?,
theme?, label}`, `biomech.papers`), rendered from the paper set's store. `biomech
check-outputs` matches each entry with its render (stem of `biomech animate`, any size) in the
videos folder of the set's store and of the study. Not rendered warns. Rendered from another
snapshot or variant than the set pins, an unknown layout or a participant not in the store
fails. The gallery lists the entries first. `biomech paper-sync --additional` copies them to
the manuscript's `results/additional/<label>.mp4`
([an08 §4](an08_results_api_and_export.md#4-figure-and-table-export-biomechviz)).

| Paper | Label | Layout, settings |
|---|---|---|
| JNER | `videoHinge` | `v1_hinge`, s09, open-close, 0.5×, light |
| JNER | `videoIntent` | `v2_intent`, s09, open-close, 1×, light |
| JNER | `videoRelease` | `v3_release`, s09, open-close and chewing, 0.5×, light |
| JNER | `videoWorkspace` | `workspace3d`, light |
| JNER | `videoOnsetRules` | `onset_rules`, s12, 0.5×, light |
| JNER | `videoEmgSpectrogram` | `emg_spectrogram`, s01, chewing, 0.5×, light |
| JNER | `videoMultimodal` | `multimodal`, s09, chewing, 0.5×, dark |
| IEEE Sensors | `videoValidationPOne`, `videoValidationPTwo` | `validation`, s10 and s14 (participants T1 and T2), open-close, 0.5×, light |

## 5. Rendering

### 5.1 Frames

`Scene.frame(i)` restores each region's cached background, draws only the animated artists
(blitting), pastes the regions into one RGB array and stamps the timecode. A 1080p multimodal
frame takes about 22 ms. The viewer's still frame is one frame rendered by the same `Scene`
at a chosen video time, so it shows exactly what the file will show.

### 5.2 Video

`render_video(anim, out, size=..., n_jobs=..., on_progress=..., cancel=...)`
- splits the timeline into chunks of about 150 frames (`CHUNK_FRAMES`),
- renders the chunks in joblib (loky) workers. Each worker rebuilds its scene from the
  picklable `Animation` and pipes raw RGB into its own `ffmpeg` process, so there is no PNG
  round trip and memory does not grow with the video length,
- encodes every chunk with identical settings (H.264 `yuv420p`, CRF 18, `+faststart`, even
  sizes) and joins the segments with the concat demuxer (`-c copy`),
- writes everything to a temporary folder next to the output and moves the file into place
  only when it is complete. Nothing is written when the render is cancelled,
- writes the manifest `<video>.json` (recipe with layout, fps, speed, theme, window and trail,
  pseudonym, `with_camera`, modalities, segments, sampled `[frame, t_us]` pairs, encoder
  settings, the store read as `snapshot` (the snapshot name or "live") and `variant`, and for
  layouts with captions `banner`, `captions` and the names of the clip files, subtitles and
  filmstrip),
- writes `<stem>.vtt` (WebVTT, the burned-in cues, `render_video.write_vtt`) for every video
  with captions,
- writes the clip files (`clip_files=True`, default, §5.4) and, for the layouts in `STILLS`
  (supplementary videos, `validation`, §4.4 layouts, `stills=` overrides), a PNG filmstrip
  `<stem>_filmstrip.png` of six frames evenly inside the video, rendered by the same `Scene`
  without the timecode, tiled 3 × 2 (`filmstrip_png`, 640 px per frame unless `STILL_WIDTH`
  says otherwise).

The synthetic 18-s multimodal clip (540 frames, 1080p) renders in about 8 s with 8 workers.
Chunked and single-process renders produce identical frames.

### 5.3 Hidden timecode

- Every frame carries its master-clock time in a strip of 56 blocks in the bottom-right
  corner (8 sync bits, 40 bits of µs, an 8-bit checksum).
- The blocks are 4 px up to 1080 rows and 8 px at 4K. Bit 1 differs from the background by 80
  grey levels.
- `read_timecode(frame_rgb)` thresholds the block means between the two sync levels and
  returns `None` on a sync or checksum mismatch.
- The code survives H.264 at CRF 18. `verify_sync(path, anim)` and `biomech check-outputs`
  ([an12](an12_output_check.md)) read it back at sampled frames and compare it with the
  timeline.

### 5.4 Clip files

`render_video` writes `<stem>.clip.npz` and `<stem>.clip.json` next to the video
(`anim/clipfile.py`).
- `.clip.npz` holds every array the renderer reads after loading: the clip's modalities as
  cut for the video (`kin/…`, `maxilla/…`, `emg/…`, `imu/…`, `labels/…`, `posterior/…`,
  `optical/…`) and the derived modalities (`extra/hinge/…`, `extra/release/…`,
  `extra/online/…`, `extra/validation/…`), for `cohort` the paths, means and speeds.
  Compressed, no strings.
- `.clip.json` holds the structure (a tree whose array leaves name their npz key), the
  playback settings (layout, fps, speed, theme, window, trail, loops, captions), the
  pseudonym (`P<n>`) and label, phases, segments, the cut window, the original render size
  and an array index (shape, dtype).
- `load_clip_file(path)` rebuilds the `Animation` from the two files alone, and
  `biomech animate --from-clip` re-renders it with other settings. Re-rendered with the same
  settings it gives identical frames.

### 5.5 File names

`layouts.video_stem` (CLI and viewer) gives `<layout>_P<n>_<phases>` (phases joined by `+`,
`_camera` with camera frames), `cohort_<task>` or the layout name for `workspace3d`. It
appends every setting that changes the frames when it differs from the default: window
(`_t<t0>-<t1>`), speed (`_1x`, default 0.5), frame rate (`_<fps>fps`, default 30), theme
(`_light`), size (`_720p`, default 1080p), scroll window and trail (`_w<before>-<after>_tr<trail>`,
e.g. `_w5-1_tr1`, written when either differs from 3 s / 1 s / 1 s). Two renders with
different settings never overwrite each other.

## 6. Viewer entry points and Plotly preview

The viewer's *Videos* page (`/videos`, alias `/animation`, [an09](an09_viewer.md)) uses two
functions, and `viewer/videos.py` runs the render. The layout menu lists every registered
layout, choosing one sets its default phases and speed (`default_phases`, `default_speed`),
the scroll window and trail are settable, and the video theme is explicit (dark by default,
independent of the page theme). A finished render links the video and the filmstrip. The
clip files are written as from the CLI.

```python
from biomech.anim import make
from biomech.anim.render_plotly import preview_figure
from biomech.anim.render_video import Cancelled, render_video

anim = make(ctx, "s01", "multimodal", "chewing", t0_s=None, t1_s=None, speed=0.5, fps=30,
            theme="dark", with_camera=False)          # ctx: biomech.io.context.DataContext
fig = preview_figure(anim, fps=10, max_frames=150)     # go.Figure: frames, ▶/❚❚, slider

def job(progress, stop):                                # inside viewer/videos.py VideoJob
    try:
        res = render_video(anim, out_dir / "videos" / "x.mp4", size="1080p", n_jobs=None,
                           on_progress=lambda done, total: progress(done / total),
                           cancel=stop.is_set)
    except Cancelled:
        ...                                             # no partial file exists
```

- **`make`.** `make(ctx, pid, layout, phase, t0_s, t1_s, *, speed, fps, theme, with_camera,
  window_s, trail_s, task, loops, captions) -> Animation` loads the data once (`phase=None`,
  `speed=None` take the layout's defaults). `anim.timeline` gives the frame count and
  duration, `anim.manifest()` describes the recipe. For `cohort` pass `pid=None` and
  `task=...`.
- **`preview_figure`.** `preview_figure(anim, *, theme=None, fps=10, max_frames=150,
  width_in=..., height_px=None)` builds the compact single-spec form of the layout
  (`layouts.preview`, main panels from `layouts.PREVIEWS`). Scrolling panels become
  full-window panels with a cursor, one frame per step carries only the changing trace data,
  the frame title shows the pseudonym, phase and clock, and `fig.layout.meta["frame_times_us"]`
  maps frames to the master clock. It takes under 1 s for 150 frames.
- **`render_video`.** `render_video(anim, out, *, size, n_jobs, crf, chunk_frames,
  on_progress, cancel, stamp, frame_hashes, manifest, clip_files, stills) -> VideoResult`
  (also `.clip_files`, `.filmstrip`). `on_progress(done_frames, total_frames)` is called from
  the calling thread. `cancel()` is polled every 0.2 s while workers run and every frame
  in-process. When it returns True the workers stop within a few frames, the temporary files
  are removed and `Cancelled` is raised. `n_jobs=1` renders in the calling thread.

## 7. LaTeX

- **`filmstrip(anim, out_dir, n=6)`** writes `figures/film_<layout>/fig.tex`, the style file
  and `standalone_<id>.tex`. It shows `n` key frames of the layout's film panel (sagittal
  plane for `multimodal`, `kinematics` and `v1_hinge`, optical scene for `tracking`, closer
  envelope for `emg`, `v2_intent` and `v3_release`, a participant's path for `cohort`). Each
  key frame carries its layers' state (trail up to t, mandible outline, rotation centre,
  cursor). Five or more key frames wrap into two rows. Everything is vector graphics via
  `viz.render_pgf` and passes the paper's size test (7.16 in, no overfull boxes or pgfplots
  warnings). With camera previews in the clip a row of the held camera frames is added (PNG).
- **`animate_frames(anim, out_dir, fps=10, size="720p", theme="light")`** writes
  `frames/frame-<k>.png` without the timecode strip and `animate.tex` with
  `\animategraphics[controls,loop,...]{fps}{frames/frame-}{0}{N-1}`, which needs
  `\usepackage{animate}`. `animate_demo(out_dir)` writes a compilable wrapper. The `animate`
  package is not part of every TeX install.

## 8. Privacy

- **Camera frames** show the participant, so camera views are off by default. `--with-camera`
  (`with_camera=True`) is the only way they are loaded. The manifest records `with_camera`,
  and `check-outputs` checks that the flag is present. Clip files never hold camera frames (a
  clip of a `--with-camera` video records `camera_frames: "omitted"` and re-renders without
  camera views).
- **Identifiers.** Only the pseudonym appears on screen ("Participant 3" in the header, "P3"
  in the cohort grid, from `DataContext.pseudonym`). Study ids, age and sex never appear on
  screen, in the file name, the manifest, the clip files (the clip's `pid` is not written,
  and `check-outputs` scans the clip JSON like every manifest), the filmstrip or a caption.
- **Output location.** Videos go to `data/analysis/<study>/videos/`, which is git-ignored. Do
  not render pilot data into tracked folders.

## 9. Tests

`software/biomech/tests/test_anim.py` covers
- the timeline (video and master-clock maps are inverses, including cuts and chunks),
- the timecode (round trip under noise, a flipped bit is rejected),
- layer state equal to the directly interpolated data (trail head = `resample(path, t)`, the
  trail covers exactly [t − τ, t], pose outline and slerped rotations, helical axis of a pure
  hinge, scope window, ribbon values, marker position),
- a short render (2 s at 10 fps, 320 px, ffprobe confirms 20 frames, 2.0 s, h264 `yuv420p`,
  320 × 180, and the timecode matches the timeline at every sampled frame),
- chunked against single-process renders (identical frame hashes and identical decoded
  frames of lossless `crf=0` encodes),
- cancel in-process and in workers (`Cancelled`, no output, no temporary leftovers),
- missing modalities (dropped panels re-flow, the layout still renders),
- the other layouts, the cohort, the Plotly frames, the filmstrip (LuaLaTeX, size test), the
  `animate` frames and the CLI.

`software/biomech/tests/test_r4_anim_clip.py` (on the `synth_study` fixture) checks that a
short render writes the clip files and re-renders from them with identical frame hashes, that
a copy far from the study re-renders with `animate --from-clip --theme light` (no `--config`)
with the same frame count, master-clock timeline and a readable timecode, that no study id is
in the clip JSON, the npz keys or any file name, that camera previews are never stored, that
cohort and supplementary-video clips round-trip, and that the CLI layout choices equal
`LAYOUTS`.

`software/biomech/tests/test_r4_anim_supplementary.py` checks that each supplementary layout
renders with changing captions, a readable timecode and the pseudonym only, that `v2_intent`
carries the banner, plays at 1× and shows only the past (every scrolling layer ends at 0 s,
stream decisions held from emission), that the drawn release threshold reproduces `detect`
exactly, that the hinge ghost keeps every landmark's distance to the fixed axis with residual
= measured − ghost, that `v3_release` plays the second phase in step, that `Tally` counts in
play order, and the custom captions, the PNG filmstrip size, the Plotly previews, a named
missing derived modality and the CLI outputs (video, manifest with banner, clip files,
filmstrip).

## See also

- [an08](an08_results_api_and_export.md): paper sets, `paper-sync` and the CLI.
- [an09](an09_viewer.md): the viewer's *Videos* page.
- [an12](an12_output_check.md): the video checks of `check-outputs`.
- [an14](an14_system_validation.md): the validation study behind the `validation` video.

<!-- docs-reviewed: 2026-12-17 -->
