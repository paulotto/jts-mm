<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# Software

The Python packages of JTS-MM. One runs on the Raspberry Pi and records, the others track the tags,
analyse the recordings and compute the numbers of the papers.

## Contents

| Package | What it does | Runs on | Licence |
|---|---|---|---|
| [`jtsmm/`](jtsmm/README.md) | recorder with live viewer, settings and data checks | Raspberry Pi 5, checks and replay also on a PC | MIT |
| [`optical/`](optical/README.md) | camera calibration, poses of the head, jaw and pointer tags | Raspberry Pi 5 and PC | MIT |
| [`biomech/`](biomech/README.md) | analysis of the studies, statistics, figures, tables, videos | PC | MIT |
| [`ml/`](ml/README.md) | prediction of the intended jaw motion from sEMG and IMU | PC | MIT |

The firmware of the HAT is in [`firmware/jtsmm/`](../firmware/jtsmm/README.md), the format of the settings
file in [`schema/`](../schema/README.md).

**Optional.** The first-generation [JTS](https://github.com/paulotto/jaw_tracking_system) is a separate
package. Only the JTS tools of `jtsmm` and the JTS output of `ml` need it. Install it with
`pip install -e "software/jtsmm[jts]"`. Its licence is CC BY-NC-SA 4.0 (non-commercial use only).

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

Every record carries the time of the HAT clock, so the analysis can put all signals on one time axis.

## Install

**On the recorder.** Follow the [software setup of the Pi](../docs/software/s01_pi5_software_stack.md#9-install-procedure).

**On a PC**, for the analysis. You need Python 3.10 or newer. Run from the repository root.

1. Create an environment and start it.

   ```bash
   python -m venv software/jtsmm/.venv && . software/jtsmm/.venv/bin/activate
   ```

2. Install all packages.

   ```bash
   pip install -e "software/jtsmm[analysis,dev]" \
       -e "software/biomech[all,dev]" -e "software/ml[dev]" -e "software/optical[dev]"
   ```

   For the exact package versions behind the published results (Python 3.12, Ubuntu 24.04) add
   `-c software/constraints_results.txt`.
3. Check the installation. Each command prints its help or its list of stages.

   ```bash
   jtsmm --help && optical --help && biomech stages && ml --help
   ```

4. Try the analysis without recordings. `biomech synth --out /tmp/jtsmm_synth` simulates a study and runs
   every stage on it.

## Versions

- All four packages carry the version of the release since 1.1.0.
- Each `session.h5` stores the version of the recorder. The recordings of both studies were written by
  0.1.0, the package version up to release 1.0.2.
- The firmware has its own version ([firmware README](../firmware/jtsmm/README.md#versions)).

## See also

Up: [repository overview](../README.md). Methods:
[`docs/software/`](../docs/README.md#software), [`docs/optical/`](../docs/README.md#optical-tracking),
[`docs/analysis/`](../docs/analysis/README.md), [`docs/ml/`](../docs/ml/README.md).
