<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# an10 — Data atlas and participant report

The data atlas shows the recorded data itself, next to the analysis plots, in 22 views. Each
view is a `FigureSpec` builder in `software/biomech/biomech/viz/views/data.py`, registered with
kind `data`, and the same spec renders in the viewer's *Atlas* tab (Plotly), as quick-look PNG
or PDF (matplotlib) and as TikZ/pgfplots for LaTeX. The participant report collects every data
view and the key tables of one participant in one LaTeX document.

```bash
biomech report --config experiments/dataset_study/study.yaml --pid s03 --compile
# -> data/analysis/icorr2027/reports/s03/report_s03.tex (+ .pdf, figures/, tables/)
```

## 1. Conventions

- **Frame.** Coordinates are in the maxillary frame, x anterior, y left, z up, origin at the
  upper incisor. The frame is occlusal-plane-like, not Frankfort. Condyle points are
  skin-palpated, and their outcomes are secondary (an02 §2).
- **Pseudonyms.** Participants appear only as P1…Pn (`DataContext.pseudonym`). Figures never
  show pid strings, age or sex.
- **Perspectives.** Views with trials take `perspective`, `align` and `stat`.
  - `trials` draws every cycle, coloured by order on the sequential ramp (early = light), with
    flagged cycles dashed grey.
  - `trials+summary` draws the cycles in grey plus the participant's centre and spread.
  - `participant` draws one centre per participant, the selected one highlighted.
  - `cohort` draws participant centres in grey plus the cohort centre and spread.

  Every summary comes from `ensembles.aggregate` over `ok` cycles, and cohort statistics are
  taken over participant centres. The caption states the perspective and n.
  - **Participant centre.** The mean over the participant's cycles, the median for
    `median_iqr`.
  - **Statistics.** `mean_sd` is mean ± SD (ddof 1), `median_iqr` the median with the 25th–75th
    percentiles, `mean_ci` the mean with a percentile bootstrap 95 % CI (1000 resamples over
    cycles for a participant, over participant centres for the cohort).
  - **Cohort coverage.** A cohort value at a grid point and channel needs finite centres from
    at least max(2, ⌈0.5·P⌉) participants, with P the participants in that ensemble. Otherwise
    it is NaN, so a plot never shows one person's curve as the cohort.
  - **Within-participant SD** is √(mean over participants of the within-participant
    variance), returned with the cohort value.
- **Cycles.** There are two cuts, both resampled to 101 points.
  - Kinematic ensembles (`ensembles.kinematic`, align `cycle`, `path` or `time`) cut from
    movement onset to offset (`t_on_us` to `t_off_us`), where the incisal speed crosses 5 % of
    its peak, searched outward from the opening and closing speed peaks. Without them the cycle
    start to end is used. `data.custom_ensemble` applies the same rule to any per-participant
    signal, so several signals of one cycle stay aligned (for example a path coloured by
    activation).
  - EMG profiles (`emg_profiles`, and with them the SPM tests, ANOVA, CMC and variance ratio
    of [an07](an07_statistics.md)) and the `angle` alignment cut from cycle start to end
    (`t_start_us` to `t_end_us`).
  - The EMG timing figure of the dataset paper (`fig_emg_timing`, panel a) and
    `data_emg_cycle` take the opening angle from `ensembles.profile_ensembles`, the angle stored
    with the EMG profiles. Angle and activation panels therefore show the same cycles with the
    same cut.
- **Colour.** One sequential ramp for magnitudes (speed, activation, density, trial order), the
  fixed categorical order for tasks, side hues for left and right, an accent over grey for
  summaries. Reference lines are the only dashed lines.
- **Exploratory numbers.** Numbers outside the frozen analysis plan are marked *exploratory* in
  the caption (demand percentiles, condylar inclinations, median frequencies, the optical-IMU
  residual).
- **Missing data.** A missing modality, array or session gives an annotated empty panel, never
  an exception. A store from before the derivative arrays, for example, shows "not in the store
  (re-run kinematics)".
- **EMG sign.** Raw EMG traces of CH2, CH4 and CH6 appear with inverted sign, because these
  channels are crossed at the HAT connector ([an03](an03_emg_processing.md) §1). Envelopes and
  spectra do not depend on it.

## 2. Reproducible without the session

Every data view except two draws only from the result store, so it renders from a frozen
snapshot without the recorded sessions (`biomech view --snapshot NAME`). The chain and spectra
views (`data_emg_chain`, `data_emg_spectra`) read the products the `emg` stage stores
(`mains__*`, `chain__*`, [an03](an03_emg_processing.md) §5). The IMU-quality, timeline and
tracking-scene views read the `qc` stream products (`imu_intervals`, `imu_coverage`,
`timeline_*`, `scene__*`, an01 §3). A request outside what is stored (a chain window other than
the stored 2 s, or an older store) falls back to the session if it is available.
`data_imu_accel` and `data_landmarks` read raw samples and are registered `needs_session=True`.
Without the session they show a card saying so, and `check-outputs` lists them. On a snapshot
with the session directory unreachable every other view builds and the two session views show
the card.

## 3. Views

| id | Form | Perspectives |
|---|---|---|
| `data_orthographic` | sagittal (Posselt-type convex-hull envelope), frontal and horizontal (gothic-arch-type) projections of the incisal point, one shared mm scale | trials (raw, all tasks), trials+summary (mean path + 1-SD ellipses at 10 % steps), participant, cohort |
| `data_jaw3d` | 3-D paths of incisor (by task), molars and condyle points, maxillary landmarks, ghost mandible at closure and maximal opening | as above |
| `data_speed_path` | sagittal and frontal incisal path coloured by tangential speed (mm/s) | trials (raw), participant, cohort (mean path coloured by mean speed) |
| `data_condylar_paths` | axiography-style condyle-point displacement, opening and protrusion (sagittal, with inclination), laterotrusion (horizontal, side shift), left and right hues | trials, trials+summary, cohort |
| `data_cohort_atlas` | small multiples of every participant's sagittal envelope on identical axes, plus an overlay with the median envelope (median hull radius per direction) | compare |
| `data_activation_path` | sagittal path coloured by digastric (openers) and masseter (closers) activation (% of max recorded), the stroke in which a group acts drawn on top | trials (raw), trials+summary, participant, cohort |
| `data_kin_timeseries` | incisal point and mandibular rotation over the whole take, every recorded segment coloured and labelled (phase lane on top) | trials (time) |
| `data_orient_pairs` | rotation components against each other (opening vs lateral and vs tilt), one colour per segment | trials |
| `data_kinematic_stack` | θ, θ̇, θ̈ and incisal displacement, speed and \|a\| as shared-x rows, opening segments shaded | trials (time), all perspectives on the cycle grid |
| `data_cycle_profiles` | cycle-normalized θ, peak-normalized θ̇ with the minimum-jerk reference, θ̈ | all (default cohort, median and IQR) |
| `data_phase_portrait` | θ vs θ̇ and opening vs opening velocity, one loop per cycle | all |
| `data_demand_map` | per task the 2-D density of velocity vs acceleration (angular, and incisal speed vs tangential acceleration), with the 95 %-of-frames iso-line and the p95 limits | trials (participant), cohort (equal participant weight, p95 = median of the participants' p95) |
| `data_imu_accel` | relative linear acceleration of the mandible, IMU (gravity-free, mandible minus head) vs optical prediction, residual, raw \|a\| − 1 g | time |
| `data_emg_chain` | raw, mains removed, band-passed and envelope (% of max recorded) of one channel over 2 s, masked samples shaded | time |
| `data_emg_spectra` | Welch PSD per channel, raw vs mains removed, mains harmonics, median frequency | time |
| `data_activation_raster` | muscles × time heatmap of the activation (% of max recorded, mean per bin) over every task, masked bins grey | time |
| `data_emg_cycle` | opening angle and left and right envelopes of digastric, masseter and temporalis over the stored EMG cycle profiles | all |
| `data_imu_estimators` | IMU opening angle (quaternion, tilt, complementary) vs optical, the difference, dθ/dt | time |
| `data_imu_quality` | sample-interval distribution (1st–99th percentile, median, longest, % long intervals) and coverage per phase | time |
| `data_timeline` | swimlanes on the master clock, protocol phases, EMG, IMU streams, optical lock per body with the reprojection RMS, camera previews, triggers | time |
| `data_tracking_scene` | camera-frame poses of the head and jaw arrays and the CT pointer tip with triads, reference camera at the origin (no second camera, as the session holds no stereo calibration) | time |
| `data_landmarks` | CT-tip cloud per hold along its principal axes, median and MAD (as in the kinematics stage), optional camera frame per hold (`filmstrip=True`) | time |

**Several tasks in one view.** `data_orthographic` and `data_jaw3d` are registered with
`multi_phase=True`. Their phase can be one task, a list of tasks or `"all"` (every task
present), each drawn in its task colour (`TASK_ROLE`) with a legend entry. The cycle-ensemble
perspectives (trials+summary, participant, cohort) still use one task, the first of the list.
`registry.normalize_phase` drops duplicates, puts the tasks in task order, turns a list of every
task into `"all"` and a one-element list into the plain name. The exported id therefore does not
depend on the order of selection (`data_jaw3d--phase-all`,
`data_jaw3d--phase-open_close+chewing`). The `+` stays literal in the phase token, other
parameters spell it `plus`. A view without `multi_phase` given a list uses its first phase. The
viewer's *Atlas* tab passes the phase selector's choice (several phases, "all motions") to these
two views.

## 4. Design choices

- **Orthographic set.** Planes and 3-D view are two views (`data_orthographic` 1 × 3,
  `data_jaw3d`), not one 2 × 2 figure. With one shared mm scale a 2 × 2 grid leaves the narrow
  frontal and horizontal cells mostly empty and the 3-D panel too small.
- **Optical vs IMU acceleration.** The IMU calibration holds only rotations (no sensor lever
  arm), so the specific force at the sensor cannot be predicted. The view compares the IMU's
  gravity-free *relative* linear acceleration (mandible minus head sensor) with the second
  derivative of the mandibular-array origin, both low-passed at 6 Hz. The residual includes the
  unknown lever-arm terms. No gyroscope was recorded, so the rate row is dθ/dt of the quaternion
  estimate.
- **Sample intervals** are shown as a percentile strip per stream, because stable clocks give
  one-bin histograms.
- **Filmstrip.** The camera frames of the landmark holds show the participant's face. They are
  opt-in (`filmstrip=True`) and enabled only in the participant report.

## 5. Participant report

`biomech report --pid sXX [--out DIR] [--compile]` (`biomech/report.py`) writes to
`<out_dir>/reports/<pid>/`

- every data view (TikZ) in sections (kinematics in space, kinematics in time, EMG, IMU,
  tracking and synchronization). Views not assigned in `report.SECTIONS`, such as
  `data_kin_timeseries` and `data_orient_pairs`, go to "Other views".
- the key tables (clinical kinematics per task, landmark MAD, EMG references and quality, IMU
  agreement, EMG onset lead per detector),
- `report_<pid>.tex`.

`--compile` (default off) compiles it with LuaLaTeX. A view that fails is listed under "Views
that could not be built" instead of stopping the report. **The report is identifiable subject
data**, because the landmark view carries the camera frames of the holds. It stays under the
git-ignored `data/analysis/` and within the study team.

## 6. Tests

`software/biomech/tests/test_views_data.py` runs on the synthetic study (`synth_study`
fixture) and checks that

- every view × perspective renders in matplotlib and Plotly with no text overlaps, a clean
  layout and no pid strings,
- a pgf sample compiles with LuaLaTeX within 3.5 and 7.16 in,
- the plane projections equal the 3-D coordinates,
- the envelope contains every path point and spans the true opening,
- the speed colours equal ‖v‖,
- the minimum-jerk overlay integrates to the amplitude,
- the demand-map p95 equals `np.percentile` and the cohort p95 the median of the participants'
  p95,
- the cohort perspective equals `ensembles.aggregate`,
- the landmark MAD equals the kinematics stage,
- a missing modality (kinematics, EMG, IMU, derivative arrays, session files) gives annotated
  panels.

## See also

- [an09](an09_viewer.md) analysis viewer, whose *Atlas* tab shows these views
- [an02](an02_frames_and_kinematics.md) frames and kinematics,
  [an03](an03_emg_processing.md) EMG processing, [an07](an07_statistics.md) statistics
- [an08](an08_results_api_and_export.md) results API and export

<!-- docs-reviewed: 2026-12-17 -->
