<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# an09 — Analysis viewer

The analysis viewer is a local web page for everything the analysis produces. You can run the
analysis, look at the recorded signals, browse all results and paper figures, and render videos.
It only displays stored results, so its figures are the same as the exported ones.

> [!WARNING]
> The viewer shows participant data and has no login. It listens on your own computer only
> (127.0.0.1). Never open it to a network with `--host`.

## Start

1. **Install** the analysis packages once, as in the
   [quick start of the analysis](README.md#1-quick-start-the-recorded-data-of-the-dataset-study).
   All four packages are needed, or the frozen results are refused as stale.
2. **Create a study to look at.** Skip this step if you have recordings.

   ```bash
   biomech synth --out /tmp/jtsmm_synth
   ```

3. **Start the viewer** with the study file. Use one of these lines.

   ```bash
   biomech view --config /tmp/jtsmm_synth/study.yaml
   biomech view --config experiments/dataset_study/study.yaml
   ```

4. **Open** <http://127.0.0.1:8060> in a browser. The *Overview* page appears with the study and
   the status of every stage.
5. **Stop** the viewer with Ctrl-C in the terminal.

| If | Then |
|---|---|
| the port is in use | choose another one with `--port 8061` |
| results are missing or stale | press **Run** on the Overview page |
| you want to see the frozen results of a paper | start with `--snapshot NAME` |
| you need the log of every request | start with `--verbose` |

## 1. Pages

| Page | Use |
|---|---|
| Overview | see what is up to date, start and cancel runs |
| Signals | recorded signals of one participant, with a 3-D view |
| Results | every result figure and table |
| Paper | the figures and tables of a paper, and their export |
| Videos | preview and render videos |

Pages keep your selection in the address of the browser, so a link opens the same view again.

### Overview

The table shows every stage for every participant as up to date, stale, missing or failed. **Run**
starts the analysis in the background, and **Cancel** stops it after the running step. *Show study
ids (operator)* adds the internal ids next to the pseudonyms, for your own use only.

### Signals

This page shows the signals of one participant on a common time axis.

- **EMG** raw, cleaned, or as an envelope in % of the largest recorded activity
  ([an03](an03_emg_processing.md)).
- **Masks** mark samples that are left out because an electrode was off, the amplifier was at its
  limit or the envelope is implausible. Low-frequency artifacts are flagged but kept.
- **Motion** as opening angle from the cameras and from three IMU methods, position of the lower
  incisor, angular velocity and acceleration.
- **Events** as dotted lines, orange for the start of opening, blue for closing, plus the
  detected release of the closing muscles.
- **Intent label** with the decision of the decoder.

Click on a time to see the camera frames closest to it and the landmarks in the 3-D view. An empty
row states why it is empty, for example because the take has no motion data.

Two more tabs exist. *Atlas* shows prepared plots of the raw data ([an10](an10_data_atlas.md)).
*Both systems* appears for the validation study and draws JTS-MM (solid blue) over Qualisys
(dashed), with their disagreement below ([an14](an14_system_validation.md)).

### Results

Choose a domain, then a view, or search by name. Menus such as participant, task or statistic
appear only when the view supports them.

- Below each figure you find its caption and **Sources**, the stored tables it was drawn from.
- **Export** writes the figure as LaTeX (TikZ), PDF or PNG to `viewer_exports/` in the result
  folder. The LaTeX export keeps your zoom.
- The *Tables* tab shows any stored table, with sorting, filters and a CSV download.

What the views show is listed in
[an13 §4](an13_paper_views_and_dashboards.md#4-result-views-by-domain-results-page).

### Paper

This page shows the items of a paper set in the order of the paper, one section at a time.

- **Gallery** shows all depictions that an item offers side by side.
- **Use this** makes a depiction the one the paper uses. It asks first, then changes the paper set
  file.
- **Export the paper set** writes all figures, tables and numbers of the paper, and **Export every
  view** all registered views ([an08 §4](an08_results_api_and_export.md)).

### Videos

Choose a layout, a participant and the tasks to play. **Preview** plays a simple version at once,
**Still frame** draws one frame exactly as in the video, and **Render video** writes the MP4 file
in the background. Layouts and settings are explained in [an11](an11_animation.md). Camera frames
show the participant's face and stay off unless you tick them.

## 2. Privacy

Participants appear by pseudonym (`P3`) on all pages, in all figures and in exports. The output
check fails when a study id appears in an export ([an12](an12_output_check.md)). Only the operator
switch on the Overview page shows the study ids.

## 3. Display

- The colours follow the light or dark setting of your computer. You can change this in the
  navigation bar.
- Figures keep the proportions of their paper version and adapt to the window. On a narrow window
  the panels are stacked.
- Drag the lower edge of a figure to change its height, or the divider to change the width of the
  columns.
- Move the mouse over a curve to read values with units.

## Where it is in the code

Paths are relative to `software/biomech/biomech/`.

| Topic | File |
|---|---|
| Page routes and themes | `viewer/app.py`, `viewer/assets/` |
| Layout and behaviour of each page | `viewer/pages/` |
| Signals figures | `viewer/data.py`, `viewer/validation_signals.py` |
| Background runs, exports, videos | `viewer/runs.py`, `viewer/jobs.py`, `viewer/videos.py` |
| Drawing of all figures | `viz/render_plotly.py` |

## See also

- [an08](an08_results_api_and_export.md): running the analysis and exporting.
- [an10](an10_data_atlas.md): the plots of the raw data and the participant report.
- [an11](an11_animation.md): the videos.
- [an13](an13_paper_views_and_dashboards.md): what the figures and tables show.

<!-- docs-reviewed: 2026-12-30 -->
