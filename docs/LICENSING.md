<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# Licences by path

Every file of this repository carries its licence, in an SPDX header or in `REUSE.toml` at the top level (REUSE specification). The texts of the licences are in [`LICENSES/`](../LICENSES/). This page lists which licence applies where.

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

## Paths

A path that ends in a folder stands for everything below it, unless a narrower row names a part of it.

| Path | Contents | Papers | Licence |
|---|---|---|---|
| `firmware/jtsmm/third_party/cjson` | cJSON parser used by the firmware (third party). | systems | MIT |
| `firmware/jtsmm/pio/ws2812.pio` | WS2812 PIO program from the Raspberry Pi Pico examples (third party). | systems | BSD-3-Clause |
| `software/jtsmm/viewer_web/vendor/three.module.js` | three.js for the live viewer (third party). | systems | MIT |
| `software/jtsmm/viewer_web/vendor/uPlot*` | uPlot for the live viewer (third party). | systems | MIT |
| `requirements_pi.txt`<br>`.gitignore`<br>`.clangd`<br>`docs/tests`<br>`scripts/docs_pdf` | Repository-wide configuration and the documentation link test. | all | MIT |
| `docs/*.md`<br>`docs/pdf/jtsmm_docs.pdf`<br>`IMPROVEMENTS.md` | Documentation index, system overview, architecture, components, the README template, the table of moved paths and the planned improvements (IMPROVEMENTS.md). | all | CC-BY-4.0 |
| `hardware/README.md`<br>`hardware/jtsmm_hat/README.md`<br>`hardware/trigger_cable/README.md`<br>`software/README.md`<br>`scripts/README.md` | Overview READMEs of the hardware, software and scripts folders. | all | CC-BY-4.0 |
| `docs/media`<br>`scripts/media/README.md`<br>`scripts/media/scene3d/README.md` | Figures, animations and short videos of the READMEs, made by scripts/media. The TU Darmstadt and SIM logos in the fit animation (docs/media/fit.*, fit_still.png) are marks of Technische Universität Darmstadt and are not licensed under CC-BY-4.0. | all | CC-BY-4.0 |
| `scripts/media` | Scripts that make the README media from the repository and the pinned paper exports. | all | MIT |
| `firmware/jtsmm` | RP2350 firmware of the HAT: acquisition, master clock, USB framing. | systems | MIT |
| `hardware/jtsmm_hat`<br>`hardware/jtsmm_hat_schematics.pdf`<br>`hardware/trigger_cable` | KiCad project of the Raspberry Pi 5 HAT: schematic, PCB, libraries, production files, EEPROM; KiCad schematic of the camera trigger cable with the NPN switch. | systems | CERN-OHL-P-2.0 |
| `hardware/mechanical/viewer/vendor` | OrbitControls of three.js for the 3D viewer of the parts (third party). | systems | MIT |
| `hardware/mechanical/analyses/**/scripts`<br>`hardware/mechanical/viewer/index.html`<br>`hardware/mechanical/viewer/viewer.js`<br>`hardware/mechanical/viewer/viewer.css` | Scripts of the design and concept studies of the tooth attachment, and the 3D viewer of the parts. | systems | MIT |
| `hardware/mechanical/analyses` | Design and concept studies of the tooth attachment (report, figures, CAD exports). | systems | CC-BY-4.0 |
| `hardware/mechanical/tools`<br>`hardware/mechanical/Makefile`<br>`hardware/mechanical/.gitignore` | Scripts that build the parts tables, renders and variants from the FreeCAD files. | systems, data set | MIT |
| `hardware/mechanical/*.md`<br>`hardware/mechanical/tables`<br>`hardware/mechanical/renders`<br>`hardware/mechanical/figures`<br>`hardware/mechanical/legacy/README.md` | Parts tables, renders and figures of the 3D-printed parts. | systems, data set | CC-BY-4.0 |
| `hardware/mechanical` | 3D-printed parts: teeth attachment, markers, calibration tool (FreeCAD, STL, print files, parts.yaml). | systems, data set | CERN-OHL-P-2.0 |
| `hardware/bom` | Bill of materials of one JTS-MM system, the single source of the cost values in the papers. | systems | CERN-OHL-P-2.0 |
| `scripts/bench` | EMG bench measurements (noise, impedance) and the IMU bench of firmware 1.2.0. | systems | MIT |
| `hardware/bench` | Results of the EMG bench measurements. | systems | CC-BY-4.0 |
| `software/jtsmm` | Raspberry Pi 5 host software: multimodal capture, configuration, HDF5 sessions, live viewer. | systems, data set, camera-free | MIT |
| `software/optical` | Optical tracking: multi-camera ArUco calibration and pose estimation. | systems, data set, camera-free | MIT |
| `schema` | Configuration schema shared by firmware and host. | systems | MIT |
| `hardware/markers` | ArUco marker images. | systems | CC-BY-4.0 |
| `scripts/build_install.sh`<br>`scripts/check_session_integrity.sh`<br>`scripts/flash_swd.sh`<br>`scripts/install_openocd.sh`<br>`scripts/install_pi.sh`<br>`scripts/install_udev.sh`<br>`scripts/led_panel.sh`<br>`scripts/pi_network.sh`<br>`scripts/pi_tune.sh`<br>`scripts/pi_wifi.sh`<br>`scripts/pi_wifi_lib.sh`<br>`scripts/set_config_value.py`<br>`scripts/sync_config_template.py`<br>`scripts/test_build_install.sh`<br>`scripts/test_pi_wifi_lib.sh`<br>`scripts/dev`<br>`scripts/hil` | Installation, flashing and network scripts of the recorder. | systems | MIT |
| `docs/calibration_validation/*.py` | Simulation scripts of the synchronisation estimate. | systems | MIT |
| `docs/hardware`<br>`docs/software`<br>`docs/optical`<br>`docs/calibration_validation`<br>`docs/operations` | Hardware, software, optical, calibration and operation documentation. | systems | CC-BY-4.0 |
| `experiments/system_checks`<br>`experiments/data` | Evaluation scripts of the system experiments (accuracy, marker size, pivot, hand-eye, timing, EMG, IMU), smoke-tested by the biomech tests. | systems | MIT |
| `experiments/jtsmm_validation/*.md`<br>`experiments/jtsmm_validation/supplementary_results` | Analysis plan of the validation study and the supplementary results of the systems paper. | systems | CC-BY-4.0 |
| `experiments/jtsmm_validation` | Validation study against Qualisys and Delsys: study configuration, analysis plan, paper numbers. | systems | MIT |
| `software/biomech`<br>`software/constraints_results.txt` | Analysis pipeline: kinematics, EMG, IMU, statistics, figures and paper export. | data set, camera-free, systems | MIT |
| `software/ml` | Intent decoding: features, models, offline and simulated real-time evaluation. | data set, camera-free | MIT |
| `experiments/dataset_study/study.yaml`<br>`experiments/dataset_study/Makefile`<br>`experiments/dataset_study/numbers_dataset.yaml`<br>`experiments/dataset_study/paper_*.yaml`<br>`experiments/dataset_study/captions_*.yaml`<br>`experiments/dataset_study/typed_allow_*.yaml`<br>`experiments/dataset_study/imu_mounting_repeat_mean.json`<br>`scripts/paper/build_supplementary_results.py` | Data-set study: configuration, paper sets, numbers and captions of both papers. | data set, camera-free | MIT |
| `experiments/dataset_study/README.md`<br>`experiments/dataset_study/analysis_plan.md`<br>`experiments/dataset_study/change_log.md`<br>`experiments/dataset_study/supplement`<br>`experiments/dataset_study/supplementary_results`<br>`experiments/README.md` | Analysis plan of the data-set study and the supplementary results of the JNER paper. | data set, camera-free | CC-BY-4.0 |
| `scripts/audit_recompute` | Scripts of the analyses added after the plan was frozen. They write the result files that the derived tables of the paper exports read. | data set, camera-free, systems | MIT |
| `docs/analysis`<br>`docs/ml` | Method documentation of the analysis and the decoder. | data set, camera-free, systems | CC-BY-4.0 |

## Not in this repository

- Recorded data (raw sessions and analyzed result stores). They are available from the authors on request, and a data descriptor is planned.
- Per-participant age, sex and recording times (the cohort files of the studies). They come with the data.
- Data sheets of third-party parts and the 3D models of their manufacturers. Their terms do not allow redistribution; the bill of materials names every part.
- Internal working notes, work plans and the exporter that builds this repository. The analysis plans are published as frozen, and every later change is in the change logs.
- Bench bring-up code of the first prototype, superseded by firmware/ and software/jtsmm.
