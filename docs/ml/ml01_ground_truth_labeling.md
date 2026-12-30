<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# ml01 — Ground-truth labels

Where the class labels come from, how they are tied to the master clock, and the label sidecar
that every later step reads. Code: `ml/io/labels.py` (sidecar), `ml/io/biomech_labels.py`
(exporter), `ml/labeling/` (Dash app).

## Classes

The axes are those of the maxillary frame (x anterior, y left, z up), in which the labels stage
reads the incisal velocity ([`an02`](../analysis/an02_frames_and_kinematics.md)).

| Id | Class | Direction |
|----|-------|-----------|
| 0 | `REST` | no significant motion |
| 1 | `OPEN` | −z |
| 2 | `CLOSE` | +z |
| 3 | `PROTRUSION` | +x |
| 4 | `RETRUSION` | −x |
| 5 | `LEFT` | +y |
| 6 | `RIGHT` | −y |

Sidecars store 255 for unlabelled time. Inside the window pipeline it is −1 (ignore). Unlabelled
time is never REST.

## 1. Two label sources, one format

| Source | Command | Use |
|--------|---------|-----|
| `biomech` labels stage, from the incisal velocity in the maxillary frame with task-specific axes and hysteresis ([`an05`](../analysis/an05_timing_and_onsets.md) §4) | `ml labels from-biomech` | the dataset study, all participants |
| labels painted by hand on the mandibular landmark trajectory | `ml label` | spot checks of the automatic labels, new protocols |

Both write the same sidecar (§4). The `source` attribute records where a label came from.

## 2. `ml labels from-biomech`

```bash
ml labels from-biomech --store data/analysis/icorr2027 \
    --cohort experiments/dataset_study/cohort.yaml [--out DIR] [--data-dir DIR] [--pid s01 ...]
```

- The cohort manifest lists the participants and their takes. It is not in the public
  repository ([data availability](../analysis/README.md#data-availability)).
- One sidecar per included participant, for the primary motion take. Secondary takes are never
  pooled. Default output `<store>/ml_labels/<session folder>_labels.h5`, ignored by git.
- The labels stage stores per phase `<phase>__t_us` and `<phase>__label` (REST = 0 to RIGHT = 6,
  −1 = untracked). The exporter writes −1 as 255.
- `optical_frame` is the nearest frame on `/optical/t_master_us`. An offset above half a frame is
  an error, and the largest offset is stored. Phases whose label times overlap or are unsorted are
  an error.
- `subject_id` is the participant id, `session_id` the id of the take. `session_path`,
  `mvc_session` and `mvc_ref_uv` let `ml dataset` find the take and its MVC take. `mvc_ref_uv` is
  the zero-phase `biomech` reference (`emg` stage, table `refs`, column `p95_uv`), used only when
  there is no MVC take ([`ml02`](ml02_emg_preprocessing.md) §5).
- Participants without an `ok` labels result in the store, or without their `session.h5`, are
  skipped and reported.
- Session folders are found through `--data-dir`, then `$JTSMM_DATA_DIR`, then `paths.data_dir`
  of the `study.yaml` next to the manifest.

## 3. `ml label` (manual)

```bash
ml label SESSION.h5 [--jts-output jaw_motion.h5] [--jts-config cfg.json] [--labels OUT] \
    [--host 0.0.0.0] [--port 8050] [--local-only] [--velocity/--no-velocity] \
    [--invert-axis x|y|z] [--config FILE]
```

Defaults come from `label:` in `ml.yaml`. `--local-only` binds to 127.0.0.1. The sidecar
defaults to `<session_stem>_labels.h5`.

- The operator labels the mandibular landmark trajectory of the JTS output
  (`T_model_origin_mand_landmark_t`, embedded under `/jts/` or in a `jaw_motion.h5`). Without JTS
  output the app shows the translation of the mandible tag array relative to the cranium array
  from `/optical`. A separate `jaw_motion.h5` is read through the JTS package, an optional
  install (`pip install -e "software/jtsmm[jts]"`, JTS is licensed CC BY-NC-SA 4.0). The group
  embedded in the session needs no JTS.
- One experiment phase at a time, the operator selects a span (box, lasso or slider) and paints
  a class. **Unpainted frames are unlabelled (255) and ignored.** REST exists
  only where it was painted. The IGNORE button and Reset phase return a span to unlabelled.
- The trajectory must cover every optical frame, or exactly the config's
  `analysis.experiment.frame_interval` (inclusive). Any other length is an error. Earlier versions
  truncated it and shifted labels in time.

Operator rules. Label the motion, not the hold (a mouth held open is REST). Leave ambiguous
transitions unpainted. Label complete repetitions.

## 4. Sidecar format (schema 1.1)

```
/labels/
├── t_master_us    (F,) uint64   optical frame times of the labelled span
├── optical_frame  (F,) int64    absolute optical frame index
├── y              (F,) uint8    0..6, 255 = unlabelled
├── bout_id        (F,) int32    id of each run of equal values, from 1 (REST and 255 included)
└── attrs: class_names, unlabelled_value (255), source, labeler, trajectory_source,
           jts_output, jts_config, jts_group, session_id, subject_id, created_utc,
           schema_version, n_labeled, n_unlabelled, n_rest, class_counts
           [+ from-biomech: session_path, mvc_session, mvc_ref_uv, mvc_ref_source,
              biomech_store, labels_key, labels_run_id, phases, max_frame_offset_us]
```

Labels are stored on the optical grid with explicit `t_master_us`, so one file serves EMG, IMU
and fusion. Schema 1.0 files (no 255, unpainted frames were REST) are still read. Negative
`bout_id` values of older writers are recomputed on read. The window groups come from the window
labels anyway ([`ml03`](ml03_feature_extraction.md) §6).

## 5. Validation on load

`read_labels` rejects unknown schemas, times that do not increase, arrays of unequal length and
values outside 0 to 6 and 255. `ml dataset` also rejects a sidecar whose `session_id` names
another take, and a take without a subject id ([`ml03`](ml03_feature_extraction.md) §1).

## See also

[README](README.md) (data contract),
[`ml03` windows and features](ml03_feature_extraction.md),
[`an05` labels](../analysis/an05_timing_and_onsets.md) (§4, label validity §4.1),
[`an02` frames](../analysis/an02_frames_and_kinematics.md).

<!-- docs-reviewed: 2026-12-17 -->
