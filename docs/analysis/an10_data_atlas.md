<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# an10 — Data atlas and participant report

The data atlas is a set of 22 plots that show the recorded data itself, not statistics about it. Use
it to get to know a recording, to spot problems and to explain a result. The participant report puts
all plots of one person into one PDF.

## 1. How to see the plots

You need stored results. The [quick start](README.md#1-quick-start-the-recorded-data-of-the-dataset-study)
shows how to make them, also from synthetic data.

- **In the browser.** Run `biomech view --config experiments/dataset_study/study.yaml`, open the page
  *Signals* and then the tab *Atlas* ([an09](an09_viewer.md)).
- **As files.** The following command writes every atlas plot of one participant as LaTeX, PNG and
  PDF.

  ```bash
  biomech export --config experiments/dataset_study/study.yaml --all --kind data --pid s03
  ```

- **As a report.** This needs LuaLaTeX. The result is
  `data/analysis/icorr2027/reports/s03/report_s03.pdf`.

  ```bash
  biomech report --config experiments/dataset_study/study.yaml --pid s03 --compile
  ```

> [!WARNING]
> The participant report shows camera frames with the face of the participant. It stays in the
> git-ignored folder `data/analysis/` and within the study team.

A plot that cannot be built is listed at the end of the report under "Views that could not be
built". The report also holds the key tables on motion, landmarks, EMG, IMU agreement and onsets.

## 2. Reading a plot

**Coordinates.** Positions are given in the frame of the upper jaw. The axis x points forward, y to
the left and z up, and the origin is the upper incisor ([an02](an02_frames_and_kinematics.md)). The
condyle points were found by touch through the skin and are therefore less certain.

**Colours.** Light to dark means small to large, or early to late. Tasks have fixed colours, and left
and right have their own. Reference lines are the only dashed lines, except for cycles that failed a
check, which are dashed grey.

**Names.** Participants appear only as P1, P2 and so on, never with age, sex or study id.

**Gaps.** When a signal is missing, the panel stays empty and says why. Numbers that were not part of
the frozen analysis plan are marked *exploratory* in the caption.

**Sign of raw EMG.** The raw traces of CH2, CH4 and CH6 are shown inverted, because these channels
are crossed at the connector ([an03](an03_emg_processing.md)).

## 3. From single cycles to the group

**Question.** What does a typical movement look like, and how much does it vary?

**Idea.** A task repeats the same movement many times, but no two repetitions last equally long.
Each repetition (cycle) is stretched to 101 points from 0 to 100 % of the cycle. Then the cycles can
be compared point by point and averaged. A person with many cycles must not count more than a person
with few. The cycles are therefore averaged within each person first, and the group is summarized
over these personal curves.

| Perspective | What it shows |
|---|---|
| `trials` | every cycle, coloured by order |
| `trials+summary` | the cycles in grey with the person's average and spread |
| `participant` | one average curve per person |
| `cohort` | the average over the persons and its spread |

| Statistic | Centre | Band |
|---|---|---|
| `mean_sd` | mean | ± standard deviation |
| `median_iqr` | median | 25th to 75th percentile |
| `mean_ci` | mean | 95 % interval from 1000 bootstrap samples |

The bootstrap draws the cycles (or persons) again at random many times and looks at how much the mean
changes ([an07](an07_statistics.md)). The caption states the perspective and the number n.

**Limits.** Only cycles that passed all checks enter an average. A group value needs data from at
least half of the persons, and from at least two. Otherwise the curve has a gap, so that it never
shows one person as the group.

> [!NOTE]
> Motion curves run from the onset to the end of the movement, where the speed crosses 5 % of its
> peak. EMG curves run from the start to the end of the whole cycle. The EMG plots take their
> opening angle from the EMG cycles, so angle and activation always match.

## 4. The plots

**Movement cycles.** These plots offer several perspectives.

| Name | What it shows |
|---|---|
| `data_orthographic` | path of the incisor from the side, front and above, with its envelope |
| `data_jaw3d` | paths of incisor, molars and condyle points in 3-D |
| `data_speed_path` | incisor path coloured by speed |
| `data_condylar_paths` | paths of the left and right condyle point |
| `data_cohort_atlas` | side view of every participant on the same axes |
| `data_activation_path` | incisor path coloured by muscle activation |
| `data_kinematic_stack` | angle, displacement, speed and acceleration, one below the other |
| `data_cycle_profiles` | opening angle, velocity and acceleration over the cycle |
| `data_phase_portrait` | angle against velocity, one loop per cycle |
| `data_demand_map` | how often each pair of speed and acceleration occurs, with P95 limits |
| `data_emg_cycle` | opening angle with the activation of the three muscle pairs |

The first two plots can show several tasks at once, each in its colour. The averages then use the
first task. `data_cycle_profiles` also draws the minimum-jerk curve, the smoothest possible movement
of the same size and duration.

**One recording over time.**

| Name | What it shows |
|---|---|
| `data_kin_timeseries` | position and rotation of the jaw over the whole take |
| `data_orient_pairs` | rotation about one axis against another |
| `data_imu_accel` | acceleration from the IMUs against the cameras |
| `data_imu_estimators` | opening angle from the IMUs against the cameras |
| `data_imu_quality` | sample intervals and coverage of the IMUs |
| `data_emg_chain` | one EMG channel after each cleaning step, over 2 s |
| `data_emg_spectra` | frequency content before and after mains removal |
| `data_activation_raster` | activation of all muscles over all tasks as a heatmap |
| `data_timeline` | all data streams and tasks on one time axis |
| `data_tracking_scene` | head array, jaw array and pointer in front of the camera |
| `data_landmarks` | scatter of the pointer tip while it touches each landmark |

`data_imu_accel` compares the acceleration of the jaw relative to the head, both below 6 Hz. A part
of the difference is expected, because the IMU does not sit in the origin of the tag array and the
offset is not known here.

**Without the recordings.** `data_imu_accel` and `data_landmarks` need the raw session. All other
plots work from stored results alone, for example from a snapshot.

## Where it is in the code

| Step | File in `software/biomech/biomech/` |
|---|---|
| Atlas plots | `viz/views/data.py` |
| Cycles, averages and perspectives | `ensembles.py` |
| Participant report | `report.py` |

The tests are in `software/biomech/tests/test_views_data.py`.

## See also

- [an09](an09_viewer.md) analysis viewer
- [an02](an02_frames_and_kinematics.md) frames and jaw motion
- [an03](an03_emg_processing.md) sEMG processing
- [an08](an08_results_api_and_export.md) export and command list

<!-- docs-reviewed: 2026-12-30 -->
