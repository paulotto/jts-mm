<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# Software

The Python packages of JTS-MM, from the recorder on the Raspberry Pi to the analysis that
produces the paper numbers.

## Contents

| Package | What it does | Entry point | Runs on | Licence |
|---|---|---|---|---|
| [`jtsmm/`](jtsmm/README.md) | recorder: reads the HAT over USB, runs the cameras, writes one `session.h5` per take, live viewer, configuration and integrity checks | `jtsmm` | Raspberry Pi 5 (replay and checks also on a PC) | MIT |
| [`optical/`](optical/README.md) | ArUco camera calibration, pose estimation of the head and jaw arrays and the pointer | `optical` | Raspberry Pi 5 (live), PC (offline) | MIT |
| [JTS](https://github.com/paulotto/jaw_tracking_system) (external, optional) | the first-generation JTS pipeline: landmark calibration and jaw kinematics. Used only by the JTS tools in `jtsmm/tools/` and the JTS output of `ml` (`ml/io/jts_output.py`). `biomech`, `optical` and the rest of `ml` do not need it. Not part of this repository, installed from PyPI as `jaw-tracking-system>=1.2.0` with `pip install -e "software/jtsmm[jts]"` | `jts-analysis` | PC | CC BY-NC-SA 4.0 (non-commercial use only) |
| [`biomech/`](biomech/README.md) | study analysis: cached pipeline of stages, statistics, figures, tables, in-text numbers, viewer and videos | `biomech` | PC | MIT |
| [`ml/`](ml/README.md) | jaw-motion intent decoding: labels, causal sEMG and IMU windows, models, evaluation protocols | `ml` (and stages of `biomech`) | PC | MIT |

The firmware of the HAT is in [`firmware/jtsmm/`](../firmware/jtsmm/README.md), and the shared
configuration schema of recorder and firmware is in [`schema/`](../schema/README.md).

## Data flow

```mermaid
flowchart LR
  FW["firmware/jtsmm<br/>RP2350 on the HAT<br/>master clock, stamped records"] -->|USB| REC["jtsmm record<br/>Raspberry Pi 5"]
  CAM["2 cameras<br/>triggered by the HAT"] --> OPT["optical<br/>ArUco poses"]
  OPT --> REC
  REC --> H5[("session.h5<br/>sEMG, IMU, poses, events<br/>on t_master_us")]
  H5 --> BM["biomech run<br/>stages, cache"]
  BM --> ST[("result store<br/>frozen snapshots")]
  ST --> ML["ml stages<br/>intent decoding"]
  ML --> ST
  ST --> EX["biomech export<br/>figures, tables, numbers"]
  EX --> P["paper manuscripts"]
```

Every record of every stream carries the master time `t_master_us` of the HAT, so all later
steps align the streams by that clock. The study folders in
[`experiments/`](../experiments/README.md) say which sessions each paper uses and which
snapshot it reads.

## How to use

```bash
# development install of every package (repository root, one venv)
python -m venv software/jtsmm/.venv && . software/jtsmm/.venv/bin/activate
pip install -e "software/jtsmm[analysis,dev]" \
    -e "software/biomech[all,dev]" -e "software/ml[dev]" -e "software/optical[dev]"
jtsmm --help && optical --help && biomech stages && ml --help
```

On the Raspberry Pi, [`scripts/install_pi.sh`](../scripts/install_pi.sh) installs the recorder
and the optical package with the camera stack, and by default the analysis stack too (biomech and
JTS, `--no-analysis` skips it). The C++ capture backend of the recorder is built
as described in [`jtsmm/README.md`](jtsmm/README.md#native-capture-backend).

## Versions

- **Packages.** From release 1.1.0 on, the four packages carry the version of the release. A
  session file stores the recorder's version in `/meta` `software_version`. The recordings of
  both studies were written by 0.1.0, the package version up to release 1.0.2.
- **Analysis environment.** The packages need Python 3.10 or newer. The pinned results were
  computed with Python 3.12 on Ubuntu 24.04 and the package versions of
  [`constraints_results.txt`](constraints_results.txt). To install the same versions, add
  `-c software/constraints_results.txt` to the `pip install` command above.
- **Recorder.** The recorder uses the Python of Raspberry Pi OS (64-bit) and takes numpy, picamera2
  and libcamera from the operating system ([`docs/software/s01_pi5_software_stack.md`](../docs/software/s01_pi5_software_stack.md)).
- **Firmware.** Version 1.2.0, built with pico-sdk 2.2.0 and `arm-none-eabi-gcc` 13.2.1
  ([`firmware/jtsmm/README.md`](../firmware/jtsmm/README.md#build)).

## See also

Up: [repository overview](../README.md). Design notes:
[`docs/software/`](../docs/README.md#software), [`docs/optical/`](../docs/README.md#optical-tracking-optical),
[`docs/analysis/`](../docs/analysis/README.md), [`docs/ml/`](../docs/ml/README.md).
