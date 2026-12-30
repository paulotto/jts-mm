<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# an11 — Animated visualizer

The animator turns a recording into a video in which the jaw, the muscle activity and the other
signals move in step. It draws only stored results and the recorded session, so a video shows the
same numbers as the paper figures. This page explains how to render a video, which layouts exist
and what each one shows.

> [!WARNING]
> Camera frames show the participant's face. They are left out unless you pass `--with-camera`.
> Never commit or share a video that contains them (§8).

## Quick start

You need the analysis packages, `ffmpeg` and `ffprobe`
([quick start of the analysis](README.md#1-quick-start-the-recorded-data-of-the-dataset-study)),
a recording and its stored results. Without recordings, `biomech synth` creates a study to try it
on ([an08 §5](an08_results_api_and_export.md#5-synthetic-ground-truth-and-tests-biomechtestingsynthpy)).

```bash
# Try it on synthetic data
biomech synth --out /tmp/jtsmm_synth
biomech animate --config /tmp/jtsmm_synth/study.yaml --pid s02 --phase open_close --size 720p
# -> /tmp/jtsmm_synth/out/videos/multimodal_P<n>_open_close_720p.mp4

# One participant, all signals
biomech animate --config experiments/dataset_study/study.yaml --pid s01 --layout multimodal \
    --phase chewing --speed 0.5 --size 1080p

# A video of the dataset paper (<pin> is the snapshot named in paper_dataset.yaml)
biomech animate --config experiments/dataset_study/study.yaml --variant reporting_population \
    --snapshot <pin> --pid <pid> --layout v2_intent --theme light

# Render again from the saved clip, without the study or the recording
biomech animate --from-clip data/analysis/icorr2027/videos/v2_intent_P<n>_open_close_1x_light.clip.json \
    --size 720p
```

Videos go to the `videos/` folder of the study's results, `data/analysis/<study>/videos/`. The
command prints the file name when it is done. The viewer renders the same videos on its *Videos*
page ([an09](an09_viewer.md)).

| Option | Meaning | Default |
|---|---|---|
| `--layout` | what the video shows (§4) | `multimodal` |
| `--pid` | participant, not for `cohort` and `workspace3d` | |
| `--phase` | task to play, repeat it to play several in a row | set by the layout |
| `--t0`, `--t1` | window in seconds from the start of the task | whole task |
| `--speed` | playback speed, 0.25 is slow motion | 0.5, `v2_intent` 1 |
| `--fps`, `--size` | frame rate, and `720p`, `1080p`, `4k`, `print`, a width or `WxH` | 30, `1080p` |
| `--theme` | `dark` or `light` (as in the papers) | `dark` |
| `--window BEFORE AFTER` | seconds shown before and after the current time | 3 and 1 |
| `--trail` | length of the path behind a moving point, in seconds | 1 |
| `--captions FILE` | own subtitles, a JSON list of `[start_s, end_s, text]` | set by the layout |
| `--snapshot`, `--variant` | the store to read ([an08 §1](an08_results_api_and_export.md#1-run-api-biomechpipeline)) | current store |
| `--from-clip FILE` | render again from a saved clip (§5.4) | |
| `--out FILE` | output as `.mp4`, `.webm` or `.gif` | named from the settings |
| `--filmstrip`, `--animate-tex` | also write files for LaTeX (§7) | off |

## 1. How a video is built

A video is a normal figure of the export with moving parts drawn on top. Background, colours,
units and axes come from the same code as the paper figures
([an08 §4](an08_results_api_and_export.md#4-figure-and-table-export-biomechviz)), with text
enlarged by 1.4.

If a signal is missing, its panel is left out and the others fill the space. Without any data the
command stops with an error.

## 2. Timeline

Every frame belongs to one instant of the master clock, the common time base of all recorded
signals.

- Frame *k* shows the instant at video time *k*/fps. Several tasks play one after the other, and
  the gaps between them are cut out.
- The clock on screen counts seconds from the start of the current task.
- `cohort` has no real time. One movement cycle (0 to 100 %) lasts 1/`speed` seconds and repeats.

## 3. Layers

A layer is one moving part. Its values are interpolated at the time of each frame, but never
across a gap in the data longer than 0.25 s. A line breaks there instead of bridging the gap.

| Layer | Shows |
|---|---|
| Trail | the recent path of a landmark, coloured by speed for the lower incisor |
| Jaw pose | an outline of the lower jaw through incisor, molars and condyles |
| Helical axis | the axis the jaw turns about at this instant, a cross (×) in plane views |
| Scrolling signals | curves around the current time, marked by the dashed "now" line |
| Ribbons | intent label, decoder decision and tracking quality as coloured rows |
| Events and counters | detected onsets and running counts up to now |
| Camera view | the last preview frame, blank when it is older than 0.6 s |

- **Helical axis.** It is drawn only while the jaw turns at 20 °/s or faster, because it is
  undefined at rest. It passes through $q = r + \omega \times v / |\omega|^2$. Here $r$ and $v$
  are position and velocity of the lower incisor, and $\omega$ is the angular velocity
  ([an02](an02_frames_and_kinematics.md)).
- **Decoder row.** It holds the stored decisions of the main model with EMG and IMU, trained on
  the other participants. These are decisions, not probabilities.
- **Preview images** arrive at about 8 Hz.

| Item | Colour |
|---|---|
| Intent labels | REST grey, OPEN orange, CLOSE blue, PROTRUSION green, RETRUSION vermillion, LEFT purple, RIGHT sky blue |
| Tracking quality | two cameras faint grey, one camera yellow, lost in strong contrast |
| Opening angle | optical solid, IMU dashed sky blue |

## 4. Layouts

### 4.1 Core layouts

| Layout | Shows |
|---|---|
| `multimodal` | 3-D jaw, side view, EMG envelopes, opening angle from cameras and IMU, ribbons |
| `kinematics` | 3-D jaw, three plane views at one scale, opening angle |
| `tracking` | tracked bodies in the camera frame, tags found, reprojection error, cameras per body |
| `emg` | activation of all muscles, closer and opener envelopes, current values as bars |
| `cohort` | the incisor path of every participant in the side view, one cycle repeated |

EMG is given in % of the largest activity recorded per muscle.

### 4.2 Supplementary videos 1 to 3

These three layouts explain one result of the dataset paper each. They carry subtitles in the
picture and as a `.vtt` file.

> [!NOTE]
> No exoskeleton exists in these videos. Decoder decisions are a replay of recorded data
> ([ml08](../ml/ml08_online.md)), never the action of a device.

**`v1_hinge`, the jaw is not a hinge.** A yellow ghost jaw turns about the fixed axis that fits
the participant best. The measured jaw moves next to it, and a green arrow shows the difference at
the incisor.

- The ghost starts from the closed pose and turns by the angle that best matches the five
  measured landmarks.
- A very short arrow is enlarged, and the caption states the factor.
- The video uses one closed pose for the whole task, while the stored fit restarts at every
  opening. The error in the video can therefore exceed the value of the table, which the caption
  quotes.

**`v2_intent`, intent cues in simulated real time.** It plays at normal speed and shows only the
past, as a device would see it. A banner states "simulated real time, no device".

- The closer envelope runs against the release threshold. A marker (▼) appears when the detector
  decides that the closing muscles have let go ([an05](an05_timing_and_onsets.md)).
- Ribbons show the label, the smoothed decoder decision and the raw one. Purple ticks mark the
  release decisions of the decoder stream.
- Counters show detected onsets, decision latency and false activations so far.
- The opener activation and the opening angles are offline signals. Only the release detector and
  the decoder decisions use past data alone.

**`v3_release`, open-close against chewing.** Two tasks play side by side from their start, with
the same scales. Each column shows the closer envelope with the release decisions, the opening
angle and the count of decisions.

### 4.3 Systems-paper video (`validation`)

This layout compares JTS-MM with the Qualisys reference. It needs the validation study:

```bash
biomech animate --config experiments/jtsmm_validation/study.yaml --layout validation --pid s10
```

- On the left, the triangle of lower incisor and condyles moves in 3-D and in two plane views.
  JTS-MM is solid blue, Qualisys dashed. The constant offset between both frames is removed.
- On the right run the opening rotation of both systems and their disagreement in position and
  rotation. The rotation error of the IMU alone is green.
- Curves are strong on the frames that the published values use and faint elsewhere. Rows mark
  frames with a poor reference or with the pointer in view.
- It has no subtitles unless you add `--captions`.

### 4.4 Workspace, EMG spectrogram and onset rules

| Layout | Shows |
|---|---|
| `workspace3d` | incisor positions of all participants in five tasks, their convex hull and the design box |
| `emg_spectrogram` | raw EMG of six channels, envelopes, opening angle and a running spectrum per muscle group |
| `onset_rules` | up to eight open-close cycles, and how both onset rules find the start of muscle activity |

- The design box comes from the stored 95th-percentile requirements. The scene turns once in 24 s
  at speed 1. Up to 500 positions per participant are drawn.
- `onset_rules` marks the first onset with ▼ and the driving burst with ◆. The motion onset is at
  time 0, and the search window is shaded.

### 4.5 Videos the papers ship

The dataset paper has seven videos as additional files, the systems paper two. A paper set lists
them under `supplementary_videos`, and they are rendered from the snapshot of the paper.

| Paper | Label | Layout | Task, speed, theme |
|---|---|---|---|
| JNER | `videoHinge` | `v1_hinge`, s09 | open-close, 0.5, light |
| JNER | `videoIntent` | `v2_intent`, s09 | open-close, 1, light |
| JNER | `videoRelease` | `v3_release`, s09 | open-close and chewing, 0.5, light |
| JNER | `videoWorkspace` | `workspace3d` | all tasks, light |
| JNER | `videoOnsetRules` | `onset_rules`, s12 | open-close, 0.5, light |
| JNER | `videoEmgSpectrogram` | `emg_spectrogram`, s01 | chewing, 0.5, light |
| JNER | `videoMultimodal` | `multimodal`, s09 | chewing, 0.5, dark |
| IEEE Sensors | `videoValidationPOne` | `validation`, s10 (T1) | open-close, 0.5, light |
| IEEE Sensors | `videoValidationPTwo` | `validation`, s14 (T2) | open-close, 0.5, light |

`biomech check-outputs` warns when a listed video is missing. It fails when a video was rendered
from another snapshot than the paper uses. `biomech paper-sync --additional` copies the videos
into the manuscript.

## 5. Rendering

### 5.1 Speed

Only the moving parts are drawn for each frame, which takes about 22 ms for `multimodal` at
1080p. Up to eight processes render parts of the video in parallel. The parts are then joined
without encoding again. An 18-second clip takes about 8 s with eight workers.

### 5.2 Output files

| File | Contents |
|---|---|
| `<name>.mp4` | the video (H.264, CRF 18) |
| `<name>.json` | manifest with settings, store, frame times and encoder |
| `<name>.vtt` | subtitles, for layouts that have them |
| `<name>.clip.npz`, `<name>.clip.json` | the clip, to render again (§5.4) |
| `<name>_filmstrip.png` | six frames in one picture, for the layouts of §4.2 to §4.4 |

Files appear only when the render is complete. A cancelled render leaves nothing behind.

### 5.3 Hidden timecode

Every frame carries its time on the master clock as a strip of 56 small blocks in the bottom-right
corner. The strip holds 8 sync bits, 40 bits for the time in µs and an 8-bit checksum. It survives
the video compression. `biomech check-outputs` reads it back and compares it with the timeline
([an12](an12_output_check.md)).

### 5.4 Clip files

The two clip files hold all data and settings of a video. `biomech animate --from-clip` renders
it again, also with another size, speed, theme or subtitles. With unchanged settings the frames
are identical. This works without the study, the results or the recording.

### 5.5 File names

A name has the form `<layout>_P<n>_<task>`, for example `multimodal_P3_chewing.mp4`. Every setting
that differs from the default is added, such as `_1x`, `_light` or `_720p`. Two renders with
different settings therefore never overwrite each other.

## 6. Interactive preview

The viewer shows a video as an interactive Plotly figure before you render it. You can use the
same functions in Python:

```python
from biomech.anim import make
from biomech.anim.render_plotly import preview_figure
from biomech.anim.render_video import render_video

anim = make(ctx, "s01", "multimodal", "chewing", speed=0.5, fps=30, theme="dark")
fig = preview_figure(anim, fps=10, max_frames=150)     # Plotly figure with slider
render_video(anim, "x.mp4", size="1080p")
```

`ctx` is a `DataContext` (`biomech.io.context`). The preview shows the main panels only, with a
cursor on the full time window. A still frame in the viewer is one frame of the real video.
`render_video` also takes `on_progress` and `cancel` functions for a user interface.

## 7. LaTeX

- `--filmstrip` writes six key frames of the main panel as one vector figure in
  `<video>_tex/`. It follows the size rules of the paper figures.
- `--animate-tex` writes PNG frames and a snippet with `\animategraphics` in `<video>_animate/`.
  It needs the LaTeX package `animate` and a PDF reader that can play it.

## 8. Privacy

- **Camera frames** are loaded only with `--with-camera`. The manifest records it. Clip files
  never contain camera frames.
- **Names.** Only the pseudonym (`P3`) appears on screen, in file names and in the files next to
  the video. Study id, age and sex appear nowhere.
- **Location.** The `videos/` folder is ignored by git. Do not render participant data into
  tracked folders.

## Where it is in the code

Paths are relative to `software/biomech/biomech/anim/`. The tests are `test_anim.py` and
`test_r4_anim_*.py` in `software/biomech/tests/`.

| Topic | File |
|---|---|
| Timeline, timecode | `timeline.py`, `timecode.py` |
| Loading the data | `source.py` |
| Moving parts | `layers.py` |
| Core layouts, file names | `layouts.py` |
| Supplementary videos 1 to 3 | `supplementary.py` |
| Systems-paper video | `validation_video.py` |
| Workspace, spectrogram, onset rules | `r8_videos.py` |
| Video files, clip files | `render_video.py`, `clipfile.py` |
| Preview, LaTeX | `render_plotly.py`, `render_latex.py` |

## See also

- [an08](an08_results_api_and_export.md): paper sets, export and command line.
- [an09](an09_viewer.md): the *Videos* page of the viewer.
- [an12](an12_output_check.md): the video checks.
- [an14](an14_system_validation.md): the study behind the `validation` video.

<!-- docs-reviewed: 2026-12-30 -->
