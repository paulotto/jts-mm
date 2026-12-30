<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

<div align="center">

# JTS-MM: open-source multimodal jaw tracking system

**Jaw motion, muscle activity and inertial signals on one hardware clock**

[![DOI](https://img.shields.io/badge/DOI-10.5281%2Fzenodo.24275718-blue)](https://doi.org/10.5281/zenodo.24275718)
[![Tests](https://github.com/paulotto/jts-mm/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/paulotto/jts-mm/actions/workflows/tests.yml)
![Licences](https://img.shields.io/badge/licences-MIT%20%7C%20CERN--OHL--P--2.0%20%7C%20CC%20BY%204.0-blue)

[Build it](docs/hardware/h00_build_guide.md) ·
[Install](#installation-and-data) ·
[Documentation](docs/README.md) ·
[Papers](#papers) ·
[Cite](#how-to-cite)

</div>

JTS-MM measures how the jaw moves and what its muscles do at the same moment. It is built from
low-cost parts for [less than 1000 euros](hardware/README.md) in total. This repository holds the
hardware design, the firmware, the recording software and the analysis code of the papers.

<div align="center">

<p>
<img src="docs/media/fit.webp" alt="Animation of the worn system on a head model: the teeth attachment and the jaw array go onto the lower teeth, the head array onto the forehead, the pointer marks eight landmarks, the view pulls back to the recorder and the two cameras, then the jaw opens and closes as measured in P8 while the sEMG and opening-angle signals of that take run beside it" width="960">
</p>

*How JTS-MM is worn and what it records, ending with one open-close take of participant P8 as
measured ([full-resolution video](docs/media/fit.mp4)).*

</div>

## What it records

| Signal | How it is measured |
|---|---|
| **Jaw motion** in six degrees of freedom | two global-shutter cameras at 40 Hz track marker arrays on the lower teeth and the forehead |
| **Muscle activity** (surface electromyography, sEMG) | six channels at 4000 samples per second over the temporalis, masseter and digastric muscles |
| **Orientation and acceleration** | two inertial measurement units (IMUs), one on each array, with about 350 orientations per second |
| **Common time** | the microcontroller on the board triggers the cameras and stamps every sample |

## Where to start

| I want to | Start here |
|---|---|
| understand the theory | [the theory in plain words](docs/05_theory.md) |
| build the instrument | [build guide](docs/hardware/h00_build_guide.md), from the parts to the first recording |
| install the recorder | [Recorder and firmware](#recorder-and-firmware) |
| record a session | [setup checklist](docs/operations/op01_setup_checklist.md) and [safety rules](docs/operations/op04_emg_study_safety_sop.md) |
| analyse data | [Analysis](#analysis), then the [`biomech` package](software/biomech/README.md) |
| reproduce a paper | the study folders under [Papers](#papers) |
| get the recordings | [Data availability](#data-availability) |
| decode jaw-motion intent | [`ml` package](software/ml/README.md) |
| look something up | [documentation](docs/README.md), also as one [PDF](docs/pdf/jtsmm_docs.pdf) |
| find a path named in a paper | [moved paths](docs/MOVED.md) |
| see what is planned | [planned improvements](IMPROVEMENTS.md) |

## The instrument

The heart of the system is a custom board (HAT) that sits on a Raspberry Pi 5. Its RP2350
microcontroller holds the master clock. It triggers both cameras, reads the sEMG converter and
the two IMUs, and gives every record a time stamp. The Raspberry Pi receives the records over
USB, assigns each camera frame to its trigger, and writes one file per recording.

<div align="center">

<picture>
<source media="(prefers-color-scheme: dark)" srcset="docs/media/architecture_dark.png">
<img src="docs/media/architecture.png" alt="Block diagram and time base of JTS-MM with the cameras, the arrays with IMUs and the sEMG front end on the HAT, the RP2350 master clock and the Raspberry Pi 5">
</picture>

</div>

<div align="center">

<picture>
<source media="(prefers-color-scheme: dark)" srcset="docs/media/timebase_dark.webp">
<img src="docs/media/timebase.webp" alt="Animated time base. A cursor runs along master time. At each falling edge of the trigger line a camera exposure starts and the frame gets its number n at edge plus half the exposure. sEMG samples tick at a fixed rate, IMU reports arrive at irregular times, and every event leaves a stamp on the one master time axis">
</picture>

*The time base in motion (schematic, not to scale). Every trigger, sEMG sample and IMU report
gets its time stamp when it happens ([video](docs/media/timebase.mp4)).*

</div>

<div align="center">

<p>
<img src="docs/media/rig.webp" alt="The recorder on the lab table with two cameras on wooden mounts, the HAT on the Raspberry Pi, the head and jaw arrays with their IMUs and the pointer" width="58%">
<img src="docs/media/worn.webp" alt="A participant wearing the head array on the forehead and the jaw array on the lower teeth, with the sEMG electrodes over the temporalis, the masseter and the digastric and their cables; eyes blurred" width="38%">
</p>

*The recorder with its cameras, arrays and pointer (left), and the system as worn (right).*

</div>

<div align="center">

<p>
<img src="docs/media/hat_top.png" alt="Top side of the HAT (KiCad 3-D render, seen from above)" width="49%">
<img src="docs/media/hat_bottom.png" alt="Bottom side of the HAT (KiCad 3-D render, seen from below) with the RP2350 microcontroller, its flash and the power regulators" width="49%">
</p>

*Top and bottom of the board.*

</div>

More on the [hardware](hardware/README.md), the [firmware](firmware/jtsmm/README.md) and the
[software packages](software/README.md).

## The analysis

<div align="center">

<picture>
<source media="(prefers-color-scheme: dark)" srcset="docs/media/hero_dark.gif">
<img src="docs/media/hero.gif" alt="One chewing take of participant P8 with the lower incisor path, opening angle from the cameras and from the IMUs, and sEMG envelopes on one time axis">
</picture>

*One chewing take of participant P8 in real time ([full-resolution video](docs/media/hero.mp4)).*

</div>

The package [`biomech`](software/biomech/README.md) turns the recordings into results. It also
generates every figure, table and number of the papers from a frozen snapshot of the processed
data. The analysis plan of each study was frozen before any outcome was computed, and a change
log lists every later change with its reason
([dataset study](experiments/dataset_study/change_log.md),
[validation study](experiments/jtsmm_validation/change_log.md)).

<div align="center">

<picture>
<source media="(prefers-color-scheme: dark)" srcset="docs/media/results_dark.png">
<img src="docs/media/results.png" alt="Three results. Left, the deviation of the camera frame intervals from their median for T1 and T2, peaked at zero within a few microseconds. Middle, the cumulative share of frames over the incisor and the rotation difference to the Qualisys reference with the frames aligned, for T1 and T2, with the application bounds of 2 mm and 1.2 degrees. Right, the sagittal envelope of the incisor path of 13 adults with the P95 box and the parts outside it">
</picture>

*Left, how evenly the camera frames are timed. Middle, how closely JTS-MM agrees with a
Qualisys reference system in two participants, with the frames of both systems aligned. Right,
the path of the lower incisors of 13 adults in side view, with the 95th-percentile (P95) design
box.*

</div>

## Papers

| Paper | Status | Study folder |
|---|---|---|
| **The system.** JTS-MM: A Low-Cost, Open-Source Multimodal Sensor System for Hardware-Synchronized Jaw Kinematics, sEMG, and Inertial Measurement. *IEEE Sensors Journal* | in preparation | [`jtsmm_validation`](experiments/jtsmm_validation/README.md) |
| **The dataset study.** Requirements for Jaw Exoskeletons from Synchronized Jaw Kinematics, Inertial Sensing, and Muscle Activity in Asymptomatic Adults. *Journal of NeuroEngineering and Rehabilitation (JNER)* | submitted, [preprint](https://doi.org/10.21203/rs.3.rs-11775000/v1) | [`dataset_study`](experiments/dataset_study/README.md) |
| **Camera-free tracking.** How Far Can Two Inertial Sensors Replace Cameras in Jaw Tracking for Rehabilitation Exoskeletons? *IEEE ICORR 2027* | submitted, [video](https://github.com/paulotto/jts-mm/releases/download/v1.1.0/icorr2027_camerafree_video.mp4) | [`dataset_study`](experiments/dataset_study/README.md) |

JTS-MM builds on our earlier camera-only system
([IEEE SENSORS 2025](https://doi.org/10.1109/SENSORS59705.2025.11330651),
[code](https://github.com/paulotto/jaw_tracking_system)).

## Installation and data

### Recorder and firmware

You need a Raspberry Pi 5 with Raspberry Pi OS Lite (64-bit) and the assembled hardware. The
[build guide](docs/hardware/h00_build_guide.md) covers both.

**1. Install the recorder** on the Pi, logged in over SSH as a normal user (not root).

```bash
sudo apt update && sudo apt install -y git
git clone https://github.com/paulotto/jts-mm.git && cd jts-mm
export JTSMM_WIFI_SSID='<network>' JTSMM_WIFI_PSK='<password>'   # Wi-Fi profile of the Pi
./scripts/install_pi.sh
```

> [!WARNING]
> With a participant connected, run the system on battery only, and let the laptop reach the Pi
> over Wi-Fi only, with no cable between them. Read the
> [safety rules](docs/operations/op04_emg_study_safety_sop.md) before the first session.

For bench work without electrodes, `--skip-wifi` leaves the Wi-Fi setup out.

**2. Build and flash the firmware**, once per board, with a Raspberry Pi Debug Probe. Mind the
[pin order of the probe cable](firmware/jtsmm/README.md#flash).

```bash
sudo apt install -y cmake build-essential gcc-arm-none-eabi \
    libnewlib-arm-none-eabi libstdc++-arm-none-eabi-newlib
git clone --branch 2.2.0 https://github.com/raspberrypi/pico-sdk.git ~/pico/pico-sdk
git -C ~/pico/pico-sdk submodule update --init
export PICO_SDK_PATH=~/pico/pico-sdk
cmake -S firmware/jtsmm -B firmware/jtsmm/build -DPICO_PLATFORM=rp2350
cmake --build firmware/jtsmm/build -j"$(nproc)"
./scripts/install_openocd.sh   # once, the flashing tool
./scripts/flash_swd.sh         # with the board on the powered Pi
```

**3. Reboot and load your configuration.** The installer wrote it to `~/jtsmm.yaml`.

```bash
echo 'export JTSMM_CONFIG=~/jtsmm.yaml' >> ~/.bashrc && source ~/.bashrc   # once
```

**4. Make a test recording** with the cameras and IMUs connected.

```bash
source ~/jtsmm/venv/bin/activate
echo 1 | sudo tee /sys/module/imx296/parameters/trigger_mode   # again after every boot
jtsmm info      # firmware version of the board
jtsmm doctor    # checks before every session
jtsmm record --duration 10 --no-optical-track --no-use-experiment-plan --no-emg-check
```

The recording is saved in `~/jtsmm_data`. Its three `--no-…` options skip what is not set up yet,
which is the camera calibration, the study protocol and the electrodes. Every step is explained
in the [software setup](docs/software/s01_pi5_software_stack.md#9-install-procedure).

### Analysis

You need Python 3.10 or newer. Run the commands from the repository root.

```bash
python -m venv software/jtsmm/.venv && . software/jtsmm/.venv/bin/activate
pip install -e "software/jtsmm[analysis,dev]" \
    -e "software/biomech[all,dev]" -e "software/ml[dev]" -e "software/optical[dev]"
biomech synth --out /tmp/jtsmm_synth        # simulated study, runs every stage
```

> [!TIP]
> The last command needs no recordings. It simulates a study with known true values and runs the
> whole dataset analysis on it.

To get the package versions behind the published results (Python 3.12 on Ubuntu 24.04), add
`-c software/constraints_results.txt` to the `pip` command. The tests run per package.

```bash
for p in biomech optical jtsmm; do (cd software/$p && python -m pytest -q) || break; done
(cd software/ml && python -m pytest -q -m ml)   # slow
```

### Data availability

The recordings are not in this repository. The authors send them on request as a dataset package
with its own documentation and a small Python reader. It contains

- the pseudonymized recordings of the 13 adults of the dataset study,
- the optical reference of their jaw motion, and
- the recordings of the validation study.

It contains no camera images, no demographics of single persons and no recording dates. The
analysis pipeline itself starts from the raw recorder files, which are not shared
([details](docs/analysis/README.md#data-availability)).

## Versions and provenance

The papers name the snapshot of the data, the code hash and the commit behind their results.

| | This release |
|---|---|
| Version | 1.1.2 (2026-12-30) |
| Snapshots | dataset `r25a`, analysis of record `r25`, validation `v23` |
| Hash of the analysis code | `c3f48cd492fe27e4` |
| Commits of the paper exports | `d00c7900, d3f7fe28` |
| Commit this release was built from | `52c3a7fe` |

The commits belong to our working repository, which is not public.
[`PROVENANCE.json`](PROVENANCE.json) lists the values per paper. The submitted versions of the
JNER and ICORR papers name earlier exports. To check the hash of your copy, run

```bash
python -c "from biomech import pipeline; print(pipeline.code_hash())"
```

The Python packages keep version 1.1.1, because their analysis code has not changed since then.

## How to cite

| You use | Please cite |
|---|---|
| the system or the code | the *IEEE Sensors Journal* article once it is published, and this release |
| the results on jaw movement and muscle activity | the JNER article ([preprint](https://doi.org/10.21203/rs.3.rs-11775000/v1)) |
| the camera-free jaw tracking | the ICORR 2027 paper |

The full titles are under [Papers](#papers).

> [!NOTE]
> **DOI of version 1.1.2:** [10.5281/zenodo.25791842](https://doi.org/10.5281/zenodo.25791842)

If you used an older version, cite the DOI of that version. All of them are listed
[on Zenodo](https://doi.org/10.5281/zenodo.24275718) and in [`CITATION.cff`](CITATION.cff).
GitHub's "Cite this repository" button gives the reference in APA and BibTeX format.

## Licences

| Licence | Applies to |
|---|---|
| MIT | software, firmware, scripts, tests and configuration |
| CERN-OHL-P-2.0 | hardware design files (KiCad, FreeCAD, STL, print and production files) |
| CC-BY-4.0 | documentation, figures, renders and result tables |
| MIT | cJSON parser used by the firmware (third party). © 2009-2017 Dave Gamble and cJSON contributors |
| BSD-3-Clause | WS2812 PIO program from the Raspberry Pi Pico examples (third party). © 2020 Raspberry Pi (Trading) Ltd. |
| MIT | three.js for the live viewer (third party). © 2010-2023 Three.js Authors |
| MIT | uPlot for the live viewer (third party). © 2016-2024 Leon Sorokin |
| MIT | OrbitControls of three.js for the 3D viewer of the parts (third party). © 2010-2023 Three.js Authors |

Every file states its licence, either in its header or in [`REUSE.toml`](REUSE.toml).
[`docs/LICENSING.md`](docs/LICENSING.md) lists the licence of every path and what this repository
leaves out. The texts are in [`LICENSES/`](LICENSES/).

A few recorder tools can use our earlier package JTS (`pip install -e "software/jtsmm[jts]"`). It
is not part of this repository, and its licence (CC BY-NC-SA 4.0) allows non-commercial use only.

## Acknowledgement

Partially funded by the Deutsche Forschungsgemeinschaft (DFG, German Research Foundation),
project number 450821862 (Research Training Group 2761 LokoAssist).
