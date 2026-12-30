<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-FileCopyrightText: 2026 David Stebich
SPDX-License-Identifier: CC-BY-4.0
-->

# s07 — Live view and storage

This page shows how to watch a recording live, where its files are, how to replay it and how to read
it in Python. The content of the data file itself is described in
[`s02` §8](s02_data_pipeline.md#8-hdf5-schema).

## At a glance

| Task | How |
|---|---|
| Watch a recording | open the address that `jtsmm record` prints, port 8770 |
| Check electrodes and cameras without recording | `jtsmm view` |
| Look at a recording again | `jtsmm replay <session.h5>` |
| Find the files | `~/jtsmm_data/session_…/` |
| Read the data in Python | `jtsmm.io.Session` |
| Disk space | about 130 MB for 5 min, plus preview images |

## 1. Live viewer

The Pi serves a web page, and the browser of the laptop shows it. The Pi therefore needs no screen.

### 1.1 Opening it

1. Connect the laptop to the same Wi-Fi as the Pi ([`op05`](../operations/op05_remote_viewer.md)).
2. Start `jtsmm record`. It prints the address of the viewer.
3. Open the address in a browser. The status fields turn on as the data arrive.

`jtsmm view` does the same without recording. It uses the HAT itself, so it cannot run next to a
recording. `jtsmm view --mock` shows artificial data. `--no-viewer` records without the viewer.

### 1.2 What it shows

| Part | Content |
|---|---|
| Header | time, status of sEMG, both IMUs, cameras and USB link |
| sEMG | six muscles and the DRL channel, raw, filtered or as envelope, with the electrode contact |
| IMU | the head and jaw array as moving 3D bodies, and their angles |
| Cameras | small images with the outlines of the detected tags |
| Note bar | free text that is stored with its time |
| Replay bar | pause, seek and speed, only in a replay |

### 1.3 Notes

A note typed during `jtsmm record` is written to `/events` within about a second, with the time on the
HAT clock. The page confirms it with "note saved to session file". In `jtsmm view` and `jtsmm replay`
there is no file, so notes are lost when the program ends.

### 1.4 Performance

The viewer shows reduced data and never slows the recording. When the browser is too slow, only the
view loses data.

- sEMG is drawn with about 500 rows per second, each with the minimum, maximum and mean of 8 samples.
- Camera images are 320 × 240, at most 10 per second.
- The stored data are complete and unfiltered.

## 2. Storage layout on disk

Each recording has its own folder.

```
~/jtsmm_data/
└── session_[<experiment>_]<YYYYMMDDTHHMMSSZ>_<id8>/
    ├── session.h5                            all data streams
    ├── jtsmm.yaml                            settings used, with command line options applied
    ├── jtsmm.operator.yaml                   settings file as given
    ├── integrity.json, integrity.txt         result of the check after the recording
    ├── reproduce.sh, reproduce.json          command to record again with the same settings
    ├── <experiment>_jts_config.json          phase intervals for JTS (protocol recordings)
    ├── preview/<NN>_<phase>/<cam>_<n>.jpg    small camera images (protocol recordings)
    └── preview_index.jsonl                   time, camera and phase of each image
```

- **Folder name.** It holds the experiment name, the start time in UTC and 8 random characters.
  `--mvc` adds `_mvc` to the experiment name.
- **Experiment name.** The analysis expects `<sNN>_<m|f>_<age>` and reads id, sex and age from it
  ([`an01` §1](../analysis/an01_cohort_and_quality.md#1-cohort-manifest)).
- **Base folder.** It is `$JTSMM_DATA_DIR`, else `host.paths.data_dir`. If that cannot be written, the
  recorder warns and uses `~/.local/share/jtsmm/data`.
- **Camera images.** No video is stored. Previews are taken only during the phases of a protocol.

## 3. Replay

### 3.1 `jtsmm replay`

```bash
jtsmm replay ~/jtsmm_data/<session_dir>/session.h5 [--speed X] [--start S]
```

The same web page shows the stored sEMG and IMU data. Marks on the seek bar show events and notes.
`--speed` accepts 0.01 to 64. Camera images and poses are not replayed.

### 3.2 Programmatic access

```python
from jtsmm.io import Session

with Session.open("session.h5") as s:
    t_us, uv = s.emg.window(0, 1000)      # samples 0 to 999, in microvolts
    q = s.imu_mta.quat                    # orientation of the jaw IMU
    trig = s.triggers                     # camera trigger pulses
    notes = s.notes()                     # notes of the operator
```

The reader loads only the samples you ask for. It also gives `meta`, `sync_report`, `events()` and
`mcu_logs()`. It corrects the channel names of files from before 2026-11-03. The poses are not part
of it. Read `/optical` with `h5py`.

### 3.3 Compatibility with the original JTS code

The [JTS](https://github.com/paulotto/jaw_tracking_system) package from version 1.2.0 reads the poses of
`/optical` with its ArUco data source and ignores the other groups.

## 4. Data retention and privacy

> [!WARNING]
> The preview images show the lower face. Treat them as personal data.

- Sessions carry only a participant code, never a name. The code is in the folder name and in `/meta`.
- The list of codes and names is a separate encrypted file with a password, held by the study lead. The
  ethics approval EK 73/2026 of TU Darmstadt requires this.

## 5. Storage budget

| Data | Size of a 5.5 min recording |
|---|---|
| sEMG | about 18 MB per minute, most of the file |
| both IMUs | about 2 MB per minute |
| `session.h5` in total | 123 MB |
| preview images | 39 MB |

A 1 TB SSD holds more than 5000 such recordings. The recorder does not start when the disk is too full
([`s02`](s02_data_pipeline.md) §9).

After each day, copy the sessions to a second disk and check the copy with `jtsmm integrity check`.

## Where it is in the code

| Part | File in `software/jtsmm/` |
|---|---|
| web server and data feed | [`viewer/server.py`](../../software/jtsmm/jtsmm/viewer/server.py), [`viewer/hub.py`](../../software/jtsmm/jtsmm/viewer/hub.py) |
| web page | [`viewer_web/`](../../software/jtsmm/viewer_web/) |
| reader | [`io/session_reader.py`](../../software/jtsmm/jtsmm/io/session_reader.py) |

## See also

[`s02` data pipeline](s02_data_pipeline.md),
[`op05` remote viewer](../operations/op05_remote_viewer.md),
[`op01` setup checklist](../operations/op01_setup_checklist.md),
[`s08` runtime configuration](s08_runtime_configuration.md).

<!-- docs-reviewed: 2026-12-30 -->
