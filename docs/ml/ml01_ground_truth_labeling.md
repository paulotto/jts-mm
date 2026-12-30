<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# ml01 — Ground-truth labels

A classifier needs to know what the jaw did at each moment. These labels come from the optical
jaw motion, either computed automatically or painted by hand. Both ways write the same small file,
the label sidecar, which all later steps read.

## Classes

There are seven classes. The directions are those of the incisal point in the maxillary frame
(x forward, y left, z up, [`an02`](../analysis/an02_frames_and_kinematics.md)).

| Id | Class | Direction |
|----|-------|-----------|
| 0 | `REST` | no significant motion |
| 1 | `OPEN` | −z |
| 2 | `CLOSE` | +z |
| 3 | `PROTRUSION` | +x |
| 4 | `RETRUSION` | −x |
| 5 | `LEFT` | +y |
| 6 | `RIGHT` | −y |
| 255 | unlabelled | ignored in training and scoring |

> [!NOTE]
> Unlabelled time is not rest. `REST` exists only where a label says so. Inside the window code
> the unlabelled value is −1.

## 1. Two sources of labels

| Source | Command | Use |
|--------|---------|-----|
| Automatic, from the velocity of the incisal point ([`an05`](../analysis/an05_timing_and_onsets.md) §4) | `ml labels from-biomech` | dataset study, all participants |
| Painted by hand on the jaw trajectory | `ml label` | spot checks, new protocols, your own recordings |

## 2. Automatic labels (`ml labels from-biomech`)

This command turns the labels of the analysis pipeline into sidecars, one per included
participant for the primary motion take.

```bash
ml labels from-biomech --store data/analysis/icorr2027 \
    --cohort experiments/dataset_study/cohort.yaml [--out DIR] [--data-dir DIR] [--pid s01 ...]
```

- The cohort file lists participants and takes. It is not in the public repository
  ([data availability](../analysis/README.md#data-availability)).
- Sidecars go to `<store>/ml_labels/<session folder>_labels.h5`. Git ignores this folder.
- Recordings are searched in `--data-dir`, then `$JTSMM_DATA_DIR`, then `paths.data_dir` of the
  study file next to the cohort file.
- Participants without valid labels or without their recording are skipped and reported.
- Each label is matched to the nearest optical frame. More than half a frame of offset is an
  error, and so are unsorted or overlapping phases.

The sidecar also names the take with the reference contractions (MVC), which `ml dataset` needs
for the normalization ([`ml02`](ml02_emg_preprocessing.md) §5).

## 3. Labels by hand (`ml label`)

The command opens a browser app that shows the jaw trajectory of one experiment phase at a time.

```bash
ml label SESSION.h5 [--jts-output jaw_motion.h5] [--labels OUT] [--port 8050] [--local-only]
```

1. Select a span with the box, the lasso or the slider.
2. Paint a class. **IGNORE** or **Reset phase** makes a span unlabelled again.
3. Repeat for every phase. The sidecar is `<session_stem>_labels.h5` beside the recording.

Rules for the operator:

- Label the motion, not the hold. A mouth held open is `REST`.
- Leave unclear transitions unpainted.
- Label complete repetitions.

By default the app is reachable from the network. `--local-only` limits it to this computer. The
other defaults are under `label:` in `ml.yaml`.

**Which trajectory is shown.** The app shows the mandibular landmark from the JTS output, embedded
in the recording or in a separate `jaw_motion.h5`. Without it, the app shows the jaw array relative
to the head array. The trajectory must cover every optical frame or exactly the frame interval of
the JTS configuration.

Reading a separate `jaw_motion.h5` needs the optional JTS package
(`pip install -e "software/jtsmm[jts]"`, licensed CC BY-NC-SA 4.0).

## 4. Sidecar format (schema 1.1)

Labels are stored on the optical frames with their master-clock time, so one file serves EMG and
IMU.

| Dataset in `/labels/` | Type | Content |
|-----------------------|------|---------|
| `t_master_us` | uint64 | time of each optical frame |
| `optical_frame` | int64 | index of the frame in the recording |
| `y` | uint8 | class 0 to 6, or 255 |
| `bout_id` | int32 | number of the run of equal labels, from 1 |

The attributes hold the class names, the source of the labels, the session and subject id, counts
per class and the schema version. The automatic export adds the paths of the take and its MVC take
and the MVC reference values.

A file is rejected when its schema is unknown, its times do not increase, its arrays differ in
length or a value is outside the table above. `ml dataset` also rejects a sidecar that belongs to
another take or has no subject id. Files of schema 1.0 are still read. They have no 255, and
unpainted frames count as `REST` there.

## Where it is in the code

| Step | File |
|------|------|
| Sidecar | `ml/io/labels.py` |
| Export of the automatic labels | `ml/io/biomech_labels.py` |
| Browser app | `ml/labeling/` |

## See also

[`ml03` windows and features](ml03_feature_extraction.md),
[`an05` labels](../analysis/an05_timing_and_onsets.md) (§4),
[`an02` frames](../analysis/an02_frames_and_kinematics.md), [ML overview](README.md).

<!-- docs-reviewed: 2026-12-30 -->
