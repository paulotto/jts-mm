<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# an09 — Analysis viewer

The analysis viewer is a local web app (Dash and Plotly) to run the pipeline, browse the
recorded signals, every result view and the paper figures, and render videos. It computes
nothing of its own and draws from the result store, so its figures equal the exported ones.
Code in `software/biomech/biomech/viewer/`.

Install the four packages as in
[the analysis README §1](README.md#1-quick-start-the-recorded-data-of-the-dataset-study). With
one of them missing, the code hash differs and the pinned snapshots are refused as stale.

```bash
biomech view --config experiments/dataset_study/study.yaml        # http://127.0.0.1:8060
biomech view --config ... --verbose                            # keep the per-request log
```

**The Signals page shows subject data.** The viewer is a single-user tool bound to 127.0.0.1 by
default, so never expose it on a network. Participants appear by pseudonym everywhere (`P3`,
`viewer/data.py::pid_label`). Only the Overview's operator toggle adds the study ids
(`unit_label`). Figures, titles and exports carry the pseudonym alone, which the privacy check
in `check/outputs.py` enforces. The per-request access log is silenced unless `--verbose` is
given (`viewer/app.py::quiet_logging`).

## At a glance

| Page (route, alias) | Use |
|---|---|
| Overview (`/`) | study status, start and cancel runs |
| Signals (`/signals`, `/explorer`) | recorded signals of one participant and phase, 3-D landmark paths, camera frames, the data atlas |
| Results (`/results`, `/analysis`) | every result view and stored table, exports |
| Paper (`/paper`) | the paper sets in storyboard order, depiction gallery, paper export |
| Videos (`/videos`, `/animation`) | preview, still frames and MP4 renders |

## 1. Pages

**Overview.** Study info (configuration and its hash, frozen-plan tag, cohort size, result
folder, paths relative to the repository) and the stage × participant status against the
current configuration (up to date, stale, missing or failed). *Show study ids (operator)* adds
the session ids, also in the run log, for local use only. **Run** starts
`biomech.pipeline.run` in the background (stages, participants, force, workers) and **Cancel**
stops after the current unit. Progress and a log tail come from the run events, and the page
polls only while a run is in progress.

**Signals.** The *Signals* tab shows one row per quantity, each with its own unit.

- EMG raw, cleaned or as envelope in % of the largest activity recorded (min/max-decimated,
  [an03](an03_emg_processing.md)).
- Masks (envelope mode), one line per channel, marks coloured and shaped by rule. Lead-off,
  rail and envelope are *masked*, the low-frequency rule is *flagged (kept)* (low-frequency
  artifact flag, D14), and "dilation margin" marks samples masked only by the ±`dilate_s`
  widening. *Show unmasked envelope (faint)* adds the envelope without the mask (envelope mode
  only, the option says so otherwise).
- Opening angle (optical and three IMU estimators), incisal xyz relative to the phase median,
  ω (°/s), relative |a| (m/s²) and the intent label.
- Overlays (`data.OVERLAYS`): mechanical opening (orange) and closing (blue) onsets
  (`timing.onsets`) and the causal closer-release decisions (`timing.release`) as dotted lines
  across all rows. The decoder's window-level output (leave-one-subject-out, primary model, EMG
  + IMU and IMU alone, `ml_eval` arrays `pred__<pid>__<feature set>__*`) appears as markers in
  the label row.

Spike lines follow the cursor and hover shows value and unit. The phase selector takes several phases and "all motions". The time series, camera frames and
single-phase atlas views use the first selected phase, which the note beside the selector names.
Clicking a time shows the nearest stored camera preview frames and marks the landmarks at that
time in the 3-D view (the cursor trace is patched in, the 3-D figure is not rebuilt).
Participant, phases and signal mode are kept in the URL (`/signals?p=P3&phase=chewing&mode=clean`),
so a link reopens the same state.

The 3-D view (its own callback, orthographic presets `data.CAMERAS` *oblique, sagittal,
frontal, horizontal*) shows the paths of lower incisor, molars and skin-palpated condyle points
and the static upper landmarks, several phases in task colours. A table lists all eight
landmarks. The *Atlas* tab shows every registered `data` view ([an10](an10_data_atlas.md)).

The *Both systems* tab (validation study only, its default tab, `viewer/validation_signals.py`)
draws the stored `ref_kinematics` and `ref_fusion` arrays of one task. It shows lower-incisor
x, y, z and the opening rotation of JTS-MM (blue, solid) and Qualisys (dashed), in their own
frames or aligned (leave-one-task-out alignment), and the incisor and rotation disagreement of
the JTS-MM optics and of the IMU alone (green). These are drawn in full on the frames the stored
numbers use (evaluated tasks, reference not gated, the tables' n) and faint elsewhere, with
bands where the calibration tool is in view. Built figures are cached per input.

**Results.** *Views* lists every result view of the study's group (paper items and dashboards
including one complete table view per stored table, about 340 in the dataset study and 240 in
the systems study, the `data` views are in the Atlas only), grouped by domain (Paper,
Kinematics, EMG time and frequency domain, IMU, Timing and intent cues, Uncertainty,
Variability and sensitivity, Quality control, Intent decoding, System validation, Result
tables), with a domain filter and a searchable list. Controls appear only when the view
understands them (perspective, statistic, participant, phase, alignment, and the view's own
pickers such as SPM test, QC column or decoder configuration). The selection is kept in the URL
(`/results?view=emg_psd&p=P3&phase=chewing`, a legacy `pid=` link still resolves), written
without a page reload (`dcc.Location(refresh="callback-nav")`). Figures are cached per view,
parameters and latest run (48 entries, `CACHE_SIZE`). The zoom survives theme and window changes
(`uirevision`) and is reset when the parameters change. Build errors show as a card with
details. Under each figure are the caption and a **Sources** drawer (stored tables, store read
as snapshot or live, the paper items using the view, marked "· paper" in the list). A view with depictions offers a *Depiction* picker (an08 §4).
**Export → LaTeX** writes TikZ with the current zoom (`apply_zoom`) to
`<out_dir>/viewer_exports`, **PDF** and **PNG** a matplotlib render to its `previews/`. The
*Tables* tab shows any stored table (stage, table, participants) with sorting, filtering, CSV
download and a strip plot of one numeric column by participant, task or muscle.

**Paper** (`pages/paper.py`). The study's paper set (`paper_*.yaml`, a selector when there are
several) for one target, in storyboard order under its section headers. Filters are target,
section (one at a time by default, so only that section is built) and part (core, supporting,
supplement). Each card holds the view title with its parameters in reader words, a part badge,
the LaTeX name (`\figcaption{label}`), the figure or table with caption and sources.
**Gallery** mode shows every depiction an item offers side by side. **Use this** (after a
confirmation) writes `form: …` into the paper set (`papers.set_item_param`, one line, comments
kept, label pinned, re-read and verified). **Export the paper set** runs
`biomech export --paper … --target …` (manifest, captions, numbers, optionally `preview.pdf` and
the size check), **Export every view** runs `biomech export --all` (an08 §4). Both run in the
background, one at a time, with progress and cancel.

**Videos.** Layout by reader name (multimodal, kinematics, tracking, EMG, cohort, supplementary
videos 1–3, the systems-paper video `validation`), participant, phases (played in order),
optional t0/t1, speed (0.5), fps (30), scrolling window before and after the cursor (3 s, 1 s),
landmark trail (1 s), size (720p), camera frames and the video's own theme (dark by default, as
`biomech animate`). **Preview** plays Plotly frames in the browser. **Still frame** renders one
frame exactly as in the file. **Render video** writes the MP4 in the background (progress,
**Cancel** leaves no partial file) to `<out_dir>/videos/`, named as by `biomech animate`, and
links it and its filmstrip under `/video-files/`. Camera frames show the participant and are
off unless ticked ([an11](an11_animation.md)).

## 2. Implementation

| File | Role |
|---|---|
| `app.py` | page routes (`PAGES`) and the aliases (`ALIASES`) |
| `context.py` | shared state |
| `runs.py` | run thread and events |
| `jobs.py` | background export jobs of the Paper page (`Job`, one at a time, progress, cancel, a second start is refused) |
| `videos.py` | video render thread (`VideoJob`, one render at a time) |
| `validation_signals.py` | *Both systems* tab |
| `data.py` | Signals figures (one legend per row), frames and 3-D, all through `DataContext` (cached EMG preparations closed on eviction, MVC phases from the MVC take) |
| `pages/*.py` | layout and callbacks per page (`control`, `explorer`, `analysis`, `paper`, `animation`) |
| `components.py` | `graph_box`, a resizable `.graph-box` around `dcc.Graph(responsive=True)`, and `env_store` |
| `assets/style.css` | light and dark tokens, equal to `viz/style.py` THEMES (checked by a test) |
| `assets/resize.js` | resizes graphs, reports the window width, drives the column divider |

- **Empty rows say why.** A Signals row with nothing to show names the reason: an MVC take
  (EMG only), a stage the study does not run (the validation study has no `imu`, `kinematics`
  or `labels`, its signals are under Results), missing results of one participant, a flat EMG
  recording (the JTS-MM EMG of the comparison takes is constant zero, only the Delsys electrodes
  were applied) or EMG masked in every sample.
- **Page environment** (`components.env_store`). One pattern-matching callback copies the
  shell's theme and window width into a store on each page, and page callbacks take only
  inputs of their own page. A page callback with a shell input fired while another page was
  shown and made Dash report the page's components as nonexistent. `test_r7_viewer.py` checks
  that no callback mixes them.
- **Theme and resizing.** The theme follows `prefers-color-scheme` unless overridden in the
  navigation bar, and figures are re-rendered with the matching template. `assets/resize.js`
  watches every graph container (also graphs added later) and calls `Plotly.Plots.resize`
  (debounced) when a box, the window or the divider changes. It writes the window width into the
  `viewport` store on changes of at least 24 px, so figures are laid out again.

## 3. Sizing and rendering

Figures are laid out at the card width (`render_plotly.container_width_in`, the window width
capped by the 1500 px page) and at the paper's aspect ratio. `to_plotly(fit=True)` scales the row height so the layout has
the height-to-width ratio of its IEEE-width paper layout, clamped to 240–1100 px (`fit_height`),
and records it in `layout.meta["aspect"]` for the box. Equal-aspect (mm for mm) and 3-D panels
such as `data_orthographic` and `data_jaw3d` are therefore not flattened on a wide screen.
Multi-column figures stack into one column when the card is narrower than 6.5 in (window below
about 690 px). The Signals figure fills a 980 px box (min 420 px), the 3-D view a square box,
and both can be dragged taller or shorter. The column divider can be dragged too.

`viz/render_plotly.py` renders every figure. Hover templates carry axis titles and units.
Heatmaps show row, column and value with unit and a colourbar (sequential, or diverging and
zero-centred), with light ink on dark cells. Reference lines and spans use axis-domain units, so
they stay full length after zooming. Bands are drawn per finite stretch and never bridge gaps.
The dark theme uses the dark colourway, and panels with legend policy "none" never feed Plotly's
default legend. `apply_zoom` maps `relayoutData` back onto the figure spec.

## See also

- [an08](an08_results_api_and_export.md) results API and export
- [an10](an10_data_atlas.md) data atlas and participant report
- [an11](an11_animation.md) animation and videos
- [an03](an03_emg_processing.md) EMG processing behind the signal rows

<!-- docs-reviewed: 2026-12-17 -->
