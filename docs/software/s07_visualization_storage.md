<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-FileCopyrightText: 2026 David Stebich
SPDX-License-Identifier: CC-BY-4.0
-->

# s07 — Live view and storage

The live viewer in the browser, the session folder on disk, replay and reading a session from
Python. For operators and for anyone who reads recorded sessions. The contents of `session.h5`
are described once, in [`s02` §8](s02_data_pipeline.md), and the network setup of the viewer in
[`op05`](../operations/op05_remote_viewer.md).

## At a glance

| Item | As built |
|------|----------|
| Live viewer | web page served by the Pi on port 8770 (`host.viewer.port`), on by default during `jtsmm record` |
| Standalone viewer | `jtsmm view` (owns the USB link, not while recording) |
| Replay | `jtsmm replay <session.h5>`, sEMG and IMUs with seek and speed |
| Session folder | `~/jtsmm_data/session_[<experiment>_]<UTC time>_<id8>/` |
| Stored data | `session.h5`, configuration copies, integrity report, reproduce script, preview JPEGs. No video |
| Size | about 130 MB for a motion take of about 5 min |
| Python access | `jtsmm.io.Session` |

## 1. Live viewer

### 1.1 Goals

- Show at a glance that every stream delivers data.
- Show electrode contact problems and saturation of the sEMG.
- Show the orientation of both arrays and the camera images with the found tags.
- Never block the recording. The viewer drops data when it falls behind.

### 1.2 Architecture

A FastAPI server with a WebSocket ([`viewer/server.py`](../../software/jtsmm/jtsmm/viewer/server.py))
serves the static page in [`software/jtsmm/viewer_web/`](../../software/jtsmm/viewer_web/). The
browser runs on the operator's laptop, so the Pi needs no desktop and a second person can watch
the same address.

Inside `jtsmm record` the viewer hub ([`viewer/hub.py`](../../software/jtsmm/jtsmm/viewer/hub.py))
is fed in the same process. It coalesces the data into snapshots that go to the browser about 30
times per second as MessagePack, with the sEMG rows as raw float32 blocks. The camera tiles are
MJPEG streams (`/stream/<cam>`). `jtsmm record --no-viewer` turns the viewer off, and
`host.viewer.bind_host` and `host.viewer.port` (0.0.0.0, 8770) set the address. The command prints
the address on start.

`jtsmm view` is a standalone live viewer for setup and electrode checks. It opens the HAT and the
cameras itself, so it cannot run during a take. `jtsmm view --mock` shows synthetic data.

### 1.3 Panels

| Part | Content |
|------|---------|
| Header | live or replay, elapsed time, status chips EMG, MTA, CRA, CAM and TX (USB link), counters, layout buttons |
| sEMG | six muscle channels and the DRL channel. Raw (min and max band), filtered or envelope, 5, 10 or 20 s window, fixed or automatic Y range. Contact indicators per channel. A button opens the electrode impedance panel |
| IMU kinematics | one three.js scene with the head array (CRA) and the jaw array (MTA), driven by the quaternions. Per IMU, plots of the Euler angles and of the enabled motion streams |
| Cameras | one tile per connected camera with the tag outlines of the tracker |
| Note bar | free text with a "mark" button |
| Replay bar | play and pause, seek bar with event marks, speed (replay only) |

Notes typed during `jtsmm record` are stamped with the Pi clock when the server receives them,
mapped to `t_master_us` like a phase edge and written to `/events` (`kind` `note`, browser time in
`viewer_t_s`). The main loop flushes them within 0.25 s and the file reaches the disk within about
a second, so a killed recorder keeps them. At close they are re-mapped with the final clock fit.
The page then says "note saved to session file". `jtsmm view` and `jtsmm replay` have no file to
write, so their notes stay in the server memory and the page says so. Read stored notes with
`Session.notes()`.

### 1.4 Performance

- sEMG: the samples are grouped into about 500 display rows per second per channel (8 samples per
  row at 4000 SPS), each row with its minimum, maximum and mean. The display filter runs on these
  rows. The stored data are not affected.
- Cameras: JPEG previews of 320 × 240 from the `lores` stream, at most 10 per second per camera
  during a take. The tracker's tag outlines are drawn in, and the tags are never detected again
  for the preview.
- IMU: three.js (WebGL) in the browser.
- The hub keeps a bounded buffer of new rows. A slow browser loses the oldest rows, the take
  loses nothing.

## 2. Storage layout on disk

```
~/jtsmm_data/                                 host.paths.data_dir
└── session_[<experiment>_]<YYYYMMDDTHHMMSSZ>_<id8>/
    ├── session.h5                            all streams (s02 §8)
    ├── jtsmm.yaml                            configuration of the take, CLI overrides applied
    ├── jtsmm.operator.yaml                   copy of the configuration file given to the take
    ├── integrity.json, integrity.txt         integrity check after the take
    ├── reproduce.sh, reproduce.json          command line to record again with the same settings
    ├── <experiment>_jts_config.json          JTS configuration with the phase intervals (plan takes)
    ├── preview/<NN>_<phase>/<cam>_<n>.jpg    preview JPEGs of the active phases (plan takes)
    └── preview_index.jsonl                   one line per JPEG: t_master_us, camera, phase, path
```

- The folder name holds the experiment name (`session.experiment.name` or the plan) when there is
  one, the UTC start time and the first 8 characters of a random UUID. `--mvc` appends `_mvc` to
  the experiment name. The analysis expects the experiment name `<sNN>_<m|f>_<age>`, from which
  it reads id, sex and age ([`an01` §1](../analysis/an01_cohort_and_quality.md#1-cohort-manifest)).
- The base folder is `$JTSMM_DATA_DIR` if set (it must be writable), else `host.paths.data_dir`
  (`~/jtsmm_data`). If that is not writable, the recorder warns and uses
  `~/.local/share/jtsmm/data`. The recordings used an NVMe SSD on the M.2 HAT+.
- `reproduce.json` holds the original and the reproduce command line, the working folder and the
  settings of the take. `reproduce.sh` runs `jtsmm record` with the stored `jtsmm.yaml`.
- The preview JPEGs are written only during the active phases of a plan take, at most 10 per
  second per camera. Their index is hashed into `/meta/file_hashes_json`. A 5.5 min take of the
  dataset has 39 MB of previews.
- Camera calibrations and the pointer and IMU calibration takes are stored outside the session
  folders ([`s08`](s08_runtime_configuration.md)). Full camera frames are kept only by the tools
  that ask for them, for example `optical track --persist-frames`.

## 3. Replay

### 3.1 `jtsmm replay`

```
jtsmm replay ~/jtsmm_data/<session_dir>/session.h5 [--speed X] [--start S]
```

Opens the same web page, fed from the file. It shows the sEMG and both IMUs, with pause, seek,
speed (`--speed` 0.01 to 64, the page offers 0.25 to 4) and marks on the seek bar for the
`/events` rows. Cameras and tag poses are not replayed.

### 3.2 Programmatic access

```python
from jtsmm.io import Session

with Session.open("session.h5") as s:
    t_us, uv = s.emg.window(0, 1000)      # EmgStream, samples 0 to 999, read lazily
    q = s.imu_mta.quat                    # ImuKinematicsStream
    trig = s.triggers                     # TriggerStream
    notes = s.notes()                     # /events rows with kind "note"
```

[`io/session_reader.py`](../../software/jtsmm/jtsmm/io/session_reader.py) keeps the time stamps
in memory and reads the sample matrices by slice. It also exposes `meta`, `sync_report`,
`events()` and `mcu_logs()`, applies the per-channel µV scale, and corrects the sEMG channel names
of files written before 2026-11-03. `/optical` is not exposed. Read it with `h5py`, and the corners
with `jtsmm.io.optical_corners.read_optical_corners`.

### 3.3 Compatibility with the original JTS code

The [JTS](https://github.com/paulotto/jaw_tracking_system) package (1.2.0 or newer) reads the
poses of `/optical` through its ArUco data source and ignores the other groups. The tests are
listed in [`s02` §9](s02_data_pipeline.md).

## 4. Data retention and privacy

- A session carries only a participant code, never a name. The code is in the experiment name
  (folder name, `/meta/experiment_name`) and in `/meta/subject_id` when `--subject` is given.
- The list that maps codes to people is a separate password-protected encrypted file held by the
  study lead, as required by the ethics approval EK 73/2026 of TU Darmstadt.
- The preview JPEGs show the lower face with the arrays. Treat them as personal data.

## 5. Quick-start session

A session runs from an SSH login on the Pi, with the viewer open in the browser of the laptop.
The steps are in the [`op01` setup checklist](../operations/op01_setup_checklist.md), and the
viewer connection in [`op05`](../operations/op05_remote_viewer.md).

## 6. Storage budget

| Stream | Rate as recorded | Share of a 5.5 min take (123 MB `session.h5`) |
|--------|------------------|-------------------------------------------------|
| sEMG | 4000 SPS × 8 channels, counts and µV | most of the file, about 18 MB per minute |
| IMUs | 2 × (about 355 Hz quaternion + 250 Hz acceleration) | about 2 MB per minute |
| Cameras and tag poses | 40 Hz, metadata, poses and tag corners | the rest |
| Preview JPEGs | at most 10 Hz per camera in active phases | 39 MB, next to the file |

A 1 TB SSD holds well over 5000 such takes. Copy the sessions to a second disk after each day and
check the copy with `jtsmm integrity check`. Before a take the recorder estimates the size and
refuses to start when the free space is too small ([`s02`](s02_data_pipeline.md) §11).

## 7. Not implemented

- Stored video, video rotation by size, a SHA-256 manifest of all files and a hardware serial in
  `/meta` were designed but not built.
- Face anonymization of camera images.
- A check of `/meta/jts_schema_version` in `Session.open`. The versions are explained in
  [`s02` §8](s02_data_pipeline.md).

## See also

[`s02` data pipeline](s02_data_pipeline.md),
[`op05` remote viewer](../operations/op05_remote_viewer.md),
[`op01` setup checklist](../operations/op01_setup_checklist.md),
[`s08` runtime configuration](s08_runtime_configuration.md).

<!-- docs-reviewed: 2026-12-17 -->
