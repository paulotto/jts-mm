<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# JTS-MM: open-source multimodal jaw tracking system

[![DOI](https://img.shields.io/badge/DOI-10.5281%2Fzenodo.24275718-blue)](https://doi.org/10.5281/zenodo.24275718)
[![Tests](https://github.com/paulotto/jts-mm/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/paulotto/jts-mm/actions/workflows/tests.yml)
![Licences](https://img.shields.io/badge/licences-MIT%20%7C%20CERN--OHL--P--2.0%20%7C%20CC%20BY%204.0-blue)

JTS-MM records jaw motion, masticatory muscle activity and inertial signals on one hardware
clock. Two low-cost global-shutter cameras track fiducial markers on the lower teeth and the
head in six degrees of freedom. A custom Raspberry Pi 5 HAT samples six channels of surface
electromyography (sEMG) and two inertial measurement units (IMUs), and its microcontroller
triggers the cameras and stamps every sample. This repository holds the instrument (hardware,
firmware, recording software) and the analysis code of the studies that use it.

<p align="center">
<img src="docs/media/fit.webp" alt="Animation of the worn system on a head model: the teeth attachment and the jaw array go onto the lower teeth, the head array onto the forehead, the pointer marks eight landmarks, the view pulls back to the recorder and the two cameras, then the jaw opens and closes as measured in P8 while the sEMG and opening-angle signals of that take run beside it" width="960">
</p>

*How JTS-MM is worn and what it records. The arrays sit on the lower teeth and the forehead,
sEMG electrodes over three muscle pairs, and the recorder with its two cameras stands in front.
One open-close take of participant P8 of the dataset study then runs as measured
([`fit.mp4`](docs/media/fit.mp4) in full resolution, details in [`hardware/`](hardware/README.md)).*

## Where to start

| I want to | Start here |
|---|---|
| Build the instrument | the [build guide](docs/hardware/h00_build_guide.md), step by step from the parts to the first recording; [`hardware/`](hardware/README.md) (HAT, cameras, IMUs, cables, printed parts, BOM), [`firmware/jtsmm/`](firmware/jtsmm/README.md) |
| Install the recorder software and flash the firmware | [Recorder and firmware](#recorder-and-firmware) below, the short form of the [build guide](docs/hardware/h00_build_guide.md#3-raspberry-pi-stack-and-power) §3 to §4 |
| Record sessions | the [`op01` setup checklist](docs/operations/op01_setup_checklist.md) with the [safety rules](docs/operations/op04_emg_study_safety_sop.md) and the [remote viewer](docs/operations/op05_remote_viewer.md), [`software/jtsmm/`](software/jtsmm/README.md) (recorder), [`software/optical/`](software/optical/README.md) |
| Reuse the data or the code | [Data availability](#data-availability), then the reuse row of the [docs index](docs/README.md#where-to-start) (file format, frames, metadata, results API) |
| Analyse the dataset study | [`experiments/dataset_study/`](experiments/dataset_study/README.md), [`software/biomech/`](software/biomech/README.md) |
| Reproduce the systems paper | [`experiments/jtsmm_validation/`](experiments/jtsmm_validation/README.md) |
| Decode jaw-motion intent | [`software/ml/`](software/ml/README.md) |
| Read the full documentation | [`docs/`](docs/README.md) (also as one [PDF](docs/pdf/jtsmm_docs.pdf)) |
| Follow a path named in a paper | [`docs/MOVED.md`](docs/MOVED.md) (folders renamed in release 1.1.0) |
| See what is planned next | [`IMPROVEMENTS.md`](IMPROVEMENTS.md) (next board revision, printed parts, firmware) |
| Cite | [How to cite](#how-to-cite) |

## The instrument

<picture>
<source media="(prefers-color-scheme: dark)" srcset="docs/media/architecture_dark.png">
<img src="docs/media/architecture.png" alt="Block diagram and time base of JTS-MM with the cameras, the arrays with IMUs and the sEMG front end on the HAT, the RP2350 master clock and the Raspberry Pi 5">
</picture>

The RP2350 microcontroller on the HAT owns the master clock. It triggers both cameras, reads
the ADS1299 sEMG front end and the two BNO085 IMUs, and stamps every record before it goes to
the Raspberry Pi over USB. The Pi assigns each camera frame to its trigger and writes one
session file.

<picture>
<source media="(prefers-color-scheme: dark)" srcset="docs/media/timebase_dark.webp">
<img src="docs/media/timebase.webp" alt="Animated time base. A cursor runs along master time. At each falling edge of the trigger line a camera exposure starts and the frame gets its number n at edge plus half the exposure. sEMG samples tick at a fixed rate, IMU reports arrive at irregular times, and every event leaves a stamp on the one master time axis">
</picture>

*The time base in motion (schematic, not to scale). Every trigger edge, sEMG sample and IMU
report gets its master time stamp when it happens. Video:
[`timebase.mp4`](docs/media/timebase.mp4).*

The parts and how to build them are in [`hardware/`](hardware/README.md), the
firmware in [`firmware/jtsmm/`](firmware/jtsmm/README.md) and the recorder and analysis
packages in [`software/`](software/README.md).

<p>
<img src="docs/media/rig.webp" alt="The recorder on the lab table with two cameras on wooden mounts, the HAT on the Raspberry Pi, the head and jaw arrays with their IMUs and the pointer" width="58%">
<img src="docs/media/worn.webp" alt="A participant wearing the head array on the forehead and the jaw array on the lower teeth, with the sEMG electrodes over the temporalis, the masseter and the digastric and their cables; eyes blurred" width="38%">
</p>
<p>
<img src="docs/media/hat_top.png" alt="Top side of the HAT (KiCad 3-D render, seen from above)" width="49%">
<img src="docs/media/hat_bottom.png" alt="Bottom side of the HAT (KiCad 3-D render, seen from below) with the RP2350 microcontroller, its flash and the power regulators" width="49%">
</p>
<p>
<img src="docs/media/assembly/photo_emg_system.webp" alt="The sEMG cables of the recordings plugged into the HAT on the Raspberry Pi: three grey shielded cables with labelled electrode snaps, the white DRL lead and the blue shield wire" width="45%">
<img src="docs/media/assembly/photo_emg_sockets.webp" alt="Close-up of the analog end of the HAT with the Dupont sockets of the sEMG cables on the two sEMG headers next to the ADS1299 and the DRL socket above them" width="52%">
</p>

*The HAT as built, with the hand-made sEMG cables of the recordings
([build guide](docs/hardware/h00_build_guide.md#9-semg-cables)).*

## The analysis

<picture>
<source media="(prefers-color-scheme: dark)" srcset="docs/media/hero_dark.gif">
<img src="docs/media/hero.gif" alt="One chewing take of participant P8 with the lower incisor path, opening angle from the cameras and from the IMUs, and sEMG envelopes on one time axis">
</picture>

*One chewing take (P8) in real time. Incisor path, opening angle from cameras and IMUs, and
three sEMG envelopes share one clock ([`hero.mp4`](docs/media/hero.mp4) in full resolution).*

The package `biomech` turns recorded sessions into results through a cached pipeline of
stages, and `ml` decodes jaw-motion intent on top of it. Every figure, table and in-text
number of the papers is declared in the paper set of its study and generated by
`biomech export` from a frozen snapshot of the processed data. Each analysis plan is published
as frozen before any outcome was computed, and its `change_log.md` lists every later change
with its reason.

<picture>
<source media="(prefers-color-scheme: dark)" srcset="docs/media/results_dark.png">
<img src="docs/media/results.png" alt="Three results. Left, the deviation of the camera frame intervals from their median for T1 and T2, peaked at zero within a few microseconds. Middle, the cumulative share of frames over the incisor and the rotation difference to the Qualisys reference with the frames aligned, for T1 and T2, with the application bounds of 2 mm and 1.2 degrees. Right, the sagittal envelope of the incisor path of 13 adults with the P95 box and the parts outside it">
</picture>

*From left to right, frame-interval timing and agreement with the Qualisys reference with the
frames of both systems aligned (systems paper, comparison participants T1 and T2), and the
sagittal envelope of the incisor path of 13 adults with the 95th-percentile (P95) design box
(dataset paper). Drawn from the data files of the paper figures by
[`scripts/media/results_strip.py`](scripts/media/results_strip.py).*

## Papers

| Paper | Status | Analysis |
|---|---|---|
| JTS-MM: A Low-Cost, Open-Source Multimodal Sensor System for Hardware-Synchronized Jaw Kinematics, sEMG, and Inertial Measurement. *IEEE Sensors Journal* | in preparation | [`experiments/jtsmm_validation/`](experiments/jtsmm_validation/README.md) |
| Requirements for Jaw Exoskeletons from Synchronized Jaw Kinematics, Inertial Sensing, and Muscle Activity in Asymptomatic Adults. *Journal of NeuroEngineering and Rehabilitation* | submitted, [preprint](https://doi.org/10.21203/rs.3.rs-11775000/v1) | [`experiments/dataset_study/`](experiments/dataset_study/README.md) |
| How Far Can Two Inertial Sensors Replace Cameras in Jaw Tracking for Rehabilitation Exoskeletons? *IEEE ICORR 2027* | submitted, [video](https://github.com/paulotto/jts-mm/releases/download/v1.1.0/icorr2027_camerafree_video.mp4) | [`experiments/dataset_study/`](experiments/dataset_study/README.md) (camera-free analysis) |

JTS-MM extends the optical system of P.-O. Müller, S. Suppelt, M. Kupnik, O. von Stryk, "An
Optical Measurement System for Open-Source Tracking of Jaw Motions", 2025 IEEE SENSORS,
doi: [10.1109/SENSORS59705.2025.11330651](https://doi.org/10.1109/SENSORS59705.2025.11330651),
whose code is the package JTS
([paulotto/jaw_tracking_system](https://github.com/paulotto/jaw_tracking_system), on PyPI as
`jaw-tracking-system`). The analysis does not need it. The JTS tools of the recorder package
use it (version 1.2.0 or newer), installed with `pip install -e "software/jtsmm[jts]"`. JTS is
licensed under CC BY-NC-SA 4.0, which allows non-commercial use only.

## Installation and data

### Recorder and firmware

The recorder runs on a Raspberry Pi 5 with Raspberry Pi OS 64-bit Lite (the recordings used
Debian 13 "Trixie"). The [build guide](docs/hardware/h00_build_guide.md) puts these steps in
order with the hardware, and [`s01`](docs/software/s01_pi5_software_stack.md#9-install-procedure)
explains each of them.

```bash
# on the Pi, logged in over SSH as the operator (not root)
sudo apt update && sudo apt install -y git
git clone https://github.com/paulotto/jts-mm.git && cd jts-mm
export JTSMM_WIFI_SSID='<network>' JTSMM_WIFI_PSK='<password>'   # Wi-Fi profile of the Pi
./scripts/install_pi.sh
```

During a participant session the laptop reaches the Pi over Wi-Fi only, with no cable between
them ([`op04`](docs/operations/op04_emg_study_safety_sop.md) E1). `--skip-wifi` sets up an
Ethernet-only rig for installing and bench work without electrodes
([`op05`](docs/operations/op05_remote_viewer.md)).

The installer creates the environment `~/jtsmm/venv`, installs the recorder and the analysis
packages, builds the native capture backend, installs the udev rules and writes a copy of the
configuration to `~/jtsmm.yaml`. In this checkout the recorder loads that copy only through
`$JTSMM_CONFIG`, which the commands below set for every login. Without it the recorder loads
the template `software/jtsmm/etc/jtsmm.yaml`
([`s08`](docs/software/s08_runtime_configuration.md#which-file-is-loaded)).
The native capture backend is the compiled C++ part of the
recorder. It reads the USB stream of the HAT and writes the session file, and a recording
does not start without it ([`software/jtsmm/`](software/jtsmm/README.md#native-capture-backend)).

The firmware of the HAT is built and flashed once per board, on the Pi or on any Linux
computer, with a Raspberry Pi Debug Probe on the HAT's SWD socket `J_SWD1` (mind the pin order,
[`firmware/jtsmm/`](firmware/jtsmm/README.md#flash)).

```bash
sudo apt install -y cmake build-essential gcc-arm-none-eabi libnewlib-arm-none-eabi libstdc++-arm-none-eabi-newlib
git clone --branch 2.2.0 https://github.com/raspberrypi/pico-sdk.git ~/pico/pico-sdk
git -C ~/pico/pico-sdk submodule update --init
export PICO_SDK_PATH=~/pico/pico-sdk
cmake -S firmware/jtsmm -B firmware/jtsmm/build -DPICO_PLATFORM=rp2350
cmake --build firmware/jtsmm/build -j"$(nproc)"
./scripts/install_openocd.sh   # once, the OpenOCD build that knows the RP2350
./scripts/flash_swd.sh         # HAT on the powered Pi
```

Then reboot the Pi. Once the cameras and the IMUs are connected
([build guide](docs/hardware/h00_build_guide.md#6-cameras) §6 to §8), check the whole chain.

```bash
source ~/jtsmm/venv/bin/activate
echo 'export JTSMM_CONFIG=~/jtsmm.yaml' >> ~/.bashrc && source ~/.bashrc
                              # once: every login loads the installer's copy
echo 1 | sudo tee /sys/module/imx296/parameters/trigger_mode
                              # external camera trigger, after every boot
jtsmm info                    # firmware version of the HAT
jtsmm doctor                  # pre-flight checks before every session
jtsmm record --duration 10 --no-optical-track --no-use-experiment-plan --no-emg-check
                              # a 10-s test recording into ~/jtsmm_data,
                              # before the camera calibration exists
```

The camera trigger mode is lost at every reboot. Without it `jtsmm doctor` reports an error and
`jtsmm record` stops. The test recording skips the sEMG contact check, which stops a recording
without electrodes on the skin.

### Analysis

Python 3.10 or newer. The pinned results were computed with Python 3.12 on Ubuntu 24.04, with
the package versions of [`software/constraints_results.txt`](software/constraints_results.txt)
(add `-c software/constraints_results.txt` to the install command to get the same versions).
The recorder uses the Python of Raspberry Pi OS. Without the recordings
([data availability](#data-availability)) every stage of the dataset study runs on a synthetic
study with a known truth.

```bash
# from the repository root; the Makefiles look for the environment at this path
python -m venv software/jtsmm/.venv && . software/jtsmm/.venv/bin/activate
pip install -e "software/jtsmm[analysis,dev]" \
    -e "software/biomech[all,dev]" -e "software/ml[dev]" -e "software/optical[dev]"
# fast tests, each package from its own folder (its own test settings apply there)
for p in biomech optical jtsmm; do (cd software/$p && python -m pytest -q) || break; done
(cd software/ml && python -m pytest -q -m ml)   # the ML tests are slow and run only with -m ml
biomech synth --out /tmp/jtsmm_synth        # synthetic sessions, cohort and study, every stage run
```

The firmware has its own host tests ([`firmware/jtsmm/`](firmware/jtsmm/README.md#tests)).

### Data availability

The recordings are not in this repository. On request the authors send the JTS-MM dataset
package with the pseudonymized takes of the 13 adults (`P01` to `P13`), the optical reference
and the recordings of the validation study, with its own documentation and a small Python
reader. It holds no camera images, no per-person demographics and no recording dates, and it
works without this repository. The raw recorder sessions that the analysis pipeline reads are
not shared ([details](docs/analysis/README.md#data-availability)).

## Versions and provenance

This is release 1.1.2 (2026-12-30), built from commit `63319158` of the
working repository. The revised manuscripts and the systems paper name the commit their results
were exported from (`d00c7900, d3f7fe28`, listed per paper in [`PROVENANCE.json`](PROVENANCE.json))
and the frozen snapshots (dataset `r25a`, analysis of record `r25`, validation `v23`), which carry the hash of the analysis code
`c3f48cd492fe27e4`. The submitted versions of the JNER and ICORR papers cite earlier
exports. The Python packages keep version 1.1.1, because their analysis code is unchanged since
that release. This
repository computes `c3f48cd492fe27e4` with
`python -c "from biomech import pipeline; print(pipeline.code_hash())"`.
Every hashed file of the analysis code is
the source file byte for byte, so the two hashes are equal, and the build of a release fails
otherwise. The repository holds the released states without the development history, and every
release has a tag. Left out are the files that
describe individual participants (cohort files, session names, recording dates), internal work
plans, third-party datasheets and manufacturer 3D models.

## How to cite

Cite the article that describes the part you use, and this repository for the system and the
code ([`CITATION.cff`](CITATION.cff)). The system and its validation are described in the
*IEEE Sensors Journal* article, the dataset study in the JNER article
([preprint](https://doi.org/10.21203/rs.3.rs-11775000/v1)) and the camera-free jaw tracking in
the ICORR 2027 paper (see [Papers](#papers)). Every release is archived on Zenodo.
[10.5281/zenodo.24275718](https://doi.org/10.5281/zenodo.24275718) resolves to the latest
version, and each version has its own DOI (1.1.1:
[10.5281/zenodo.25127604](https://doi.org/10.5281/zenodo.25127604), 1.1.0:
[10.5281/zenodo.25064216](https://doi.org/10.5281/zenodo.25064216), 1.0.2:
[10.5281/zenodo.24283858](https://doi.org/10.5281/zenodo.24283858), 1.0.1:
[10.5281/zenodo.24281877](https://doi.org/10.5281/zenodo.24281877), 1.0.0:
[10.5281/zenodo.24275719](https://doi.org/10.5281/zenodo.24275719)). Cite the version you used.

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

The optional JTS package (`jtsmm[jts]`, not part of this repository) is licensed under
CC BY-NC-SA 4.0, which allows non-commercial use only. The analysis does not need it.

Every file states its licence in an SPDX header or in [`REUSE.toml`](REUSE.toml). The licence
texts are in [`LICENSES/`](LICENSES/). The licence of every path, and what this repository
leaves out, is listed in [`docs/LICENSING.md`](docs/LICENSING.md).

## Acknowledgement

Partially funded by the Deutsche Forschungsgemeinschaft (DFG, German Research Foundation),
project number 450821862 (Research Training Group 2761 LokoAssist).
