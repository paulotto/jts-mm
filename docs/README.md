<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-FileCopyrightText: 2026 David Stebich
SPDX-License-Identifier: CC-BY-4.0
-->

# Documentation

The design, operation and analysis documentation of JTS-MM, from the idea to the papers.

JTS-MM is the second-generation, multimodal extension of the open-source jaw tracking system
of P.-O. Müller, S. Suppelt, M. Kupnik, O. von Stryk, "An Optical Measurement System for
Open-Source Tracking of Jaw Motions", 2025 IEEE SENSORS,
doi: [10.1109/SENSORS59705.2025.11330651](https://doi.org/10.1109/SENSORS59705.2025.11330651)
([paulotto/jaw_tracking_system](https://github.com/paulotto/jaw_tracking_system)). It replaces
the commercial Qualisys back end with two triggered global-shutter cameras and adds six sEMG
channels and two IMUs, all on one master clock. [`00_overview.md`](00_overview.md) gives the
idea and the motivation, and [`01_architecture.md`](01_architecture.md) the architecture.

## Naming and the hardware stack

| Name | Refers to |
|------|-----------|
| **JTS-MM** | the system, the second-generation **M**ulti**M**odal Jaw Tracking System |
| **JTS** | the first-generation (Qualisys) system of the IEEE SENSORS 2025 paper |
| **`jtsmm`** | the Python package and its CLI on the Pi 5, and the firmware in `firmware/jtsmm/` |
| **the HAT** | the custom analog and timing board (ADS1299, RP2350A, IMU and camera I/O) |
| **jaw array** = mouth marker = **MTA** | the mandibular tracking array on the teeth attachment, with the mandible IMU (tags `MP` in `optical.yaml`) |
| **head array** = head marker = **CRA** | the cranial reference array worn on the forehead, with the head IMU (tags `HP`) |
| **pointer** = calibration tool = **CT** | the hand-held tool whose steel tip marks the landmarks (tags `CT`), also DP (digitizing pointer) in the design notes |
| **pivot cup** = CT calibrater | the bench part for the pivot calibration of the pointer tip |

**Physical stack (bottom to top):** Raspberry Pi 5, **M.2 HAT+** (NVMe SSD for the sessions),
**custom HAT** (this project). The custom board follows the Raspberry Pi HAT+ specification,
and its stacking header clears the M.2 HAT+ underneath
([`hardware/h02_custom_hat_shield.md`](hardware/h02_custom_hat_shield.md) §11.5).

## How to read these docs

The docs run top-down, from the system's intent to concrete component choices. New readers
read them in the order of the table.

| Section | Purpose | Audience |
|---------|---------|----------|
| [`00_overview.md`](00_overview.md) | The idea, motivation, what changes vs. the published system | Everyone |
| [`01_architecture.md`](01_architecture.md) | Block diagram, data flow, system modes | Architects, integrators |
| [`02_components_bom.md`](02_components_bom.md) | Budget, cost scenarios, ordering checklist, fab notes | Procurement |
| [`04_component_catalog.md`](04_component_catalog.md) | **Line-item parts only:** MPN, specs, cost, alternatives | PCB assembly, Mouser orders |
| [`../IMPROVEMENTS.md`](../IMPROVEMENTS.md) | Planned improvements: next HAT revision, printed parts, firmware | Builders, contributors |
| `hardware/` | Per-subsystem hardware design docs | Electronics designers |
| `software/` | Pi 5 / RP2350A software architecture | Software developers |
| `calibration_validation/` | Calibration protocols + validation experiments | Experimentalists |
| `operations/` | Per-session checklists + troubleshooting | Operators |
| `optical/` | ArUco multi-camera tracking (Qualisys replacement) | Camera / kinematics developers |
| [`analysis/`](analysis/README.md) | Offline study analysis (`biomech`): cohort, QC, kinematics, EMG, timing, statistics, export | Analysts, paper authors |
| [`ml/`](ml/README.md) | Jaw-motion intent decoding (`ml`): labels, causal EMG + IMU windows, models, protocols, fusion | ML developers, analysts |
| [`../experiments/`](../experiments/README.md) | Study configurations and evaluation scripts: the dataset and validation studies, the checks of the recording system (`experiments/system_checks/`) | Analysts, paper authors |
| [`media/`](media/) | Figures, GIFs and videos of the READMEs, made by [`scripts/media/`](../scripts/media/README.md) | Everyone |
| [`README_TEMPLATE.md`](README_TEMPLATE.md) | The common form of every README in the repository | Contributors |
| [`MOVED.md`](MOVED.md) | Old paths named in the papers and where they are now (folders renamed in release 1.1.0) | Paper readers |
| `LICENSING.md` | Licence of every path and what the public release leaves out. Written by the build of the public release, so it exists only there | Users of the release |
| `tests/` | Link and anchor test of the documentation (`pytest -q docs/tests`) | Contributors |

### Optical tracking (`optical/`)

| File | Topic |
|------|-------|
| [`01_marker_setup.md`](optical/01_marker_setup.md) | Tag dictionary, ID plan, printable fiducials |
| [`02_calibration_and_frames.md`](optical/02_calibration_and_frames.md) | Multi-cam intrinsics/extrinsics, calibration bundle |
| [`03_pose_estimation_and_output.md`](optical/03_pose_estimation_and_output.md) | PnP/triangulation, HDF5 output (standalone + `/optical/quality`), coordinate frames, integrity |
| [`04_migration_from_qualisys.md`](optical/04_migration_from_qualisys.md) | JTS integration via `aruco_camera` data source |

Implementation: [`software/optical/README.md`](../software/optical/README.md). Configs: [`software/optical/etc/`](../software/optical/etc/).

### Machine learning (`ml/`)

| File | Topic |
|------|-------|
| [`README.md`](ml/README.md) | Architecture (one core, CLI + biomech stages), classes, data contract, quick start |
| [`ml01_ground_truth_labeling.md`](ml/ml01_ground_truth_labeling.md) | Label sources (`ml label`, `ml labels from-biomech`), sidecar format |
| [`ml02_emg_preprocessing.md`](ml/ml02_emg_preprocessing.md) | Causal EMG chain, masks, normalization, leakage rules |
| [`ml03_feature_extraction.md`](ml/ml03_feature_extraction.md) | Windows, window labels, feature registry, dataset file |
| [`ml04_models_and_training.md`](ml/ml04_models_and_training.md) | Model registry, `loso_subject` / `loso_session` / `blocked`, `ml train` |
| [`ml05_evaluation.md`](ml/ml05_evaluation.md) | Metrics, run artifacts, `ml eval`, comparison |
| [`ml06_sensor_fusion.md`](ml/ml06_sensor_fusion.md) | IMU features, early and late fusion |
| [`ml07_array_pipeline.md`](ml/ml07_array_pipeline.md) | biomech stages `ml_windows` / `ml_eval` |

Implementation: [`software/ml/README.md`](../software/ml/README.md). Config: [`software/ml/etc/ml.yaml`](../software/ml/etc/ml.yaml).

## Subsystem index

### Hardware (`hardware/`)

The design files themselves (KiCad, FreeCAD, bill of materials, bench tables) are in
[`../hardware/`](../hardware/README.md).

| File | Topic |
|------|-------|
| [`h00_build_guide.md`](hardware/h00_build_guide.md) | **Start here to build one:** the step-by-step build guide, from the parts to the first recording |
| [`h01_camera_subsystem.md`](hardware/h01_camera_subsystem.md) | Camera Track A (USB webcams) and Track B (Pi global-shutter CSI), with trade-offs |
| [`h02_custom_hat_shield.md`](hardware/h02_custom_hat_shield.md) | HAT mechanical/electrical design philosophy and KiCad layout rules |
| [`h03_emg_frontend.md`](hardware/h03_emg_frontend.md) | ADS1299 schematic, input protection, electrodes, SENIAM placement |
| [`h03_emg_cable_assembly.md`](hardware/h03_emg_cable_assembly.md) | sEMG cables as built: three shielded 2-channel cables, DRL lead, shield wire, assembly and checks |
| [`h04_imu_subsystem.md`](hardware/h04_imu_subsystem.md) | BNO085 vs ICM-42688-P, mounting on MTA/CRA, cabling |
| [`h04_imu_cable_assembly.md`](hardware/h04_imu_cable_assembly.md) | IMU cables: 7-pin SH/GH, shielding, crimp |
| [`h05_microcontroller_firmware.md`](hardware/h05_microcontroller_firmware.md) | RP2350A pin map, task model, PIO, USB protocol, ADS1299 registers |
| [`h05_sensor_pipeline_architecture.md`](hardware/h05_sensor_pipeline_architecture.md) | End-to-end sample flow: dual-core split, SPI/I2C DMA, USB vendor bulk vs CDC, SPSC rings, back-pressure |
| [`h06_synchronization.md`](hardware/h06_synchronization.md) | HW camera trigger + LED-flash fallback + clock disciplining |
| [`h06_trigger_cable_assembly.md`](hardware/h06_trigger_cable_assembly.md) | Camera trigger cables: twisted 28 AWG pairs, JST-SH at the HAT, Dupont on the camera pins; the NPN switch for cameras with a 3.3 V trigger input (as built for the InnoMaker cameras) |
| [`h07_power_grounding_safety.md`](hardware/h07_power_grounding_safety.md) | Power tree, star ground, IEC 60601 awareness |
| [`h08_rp2350_flashing.md`](hardware/h08_rp2350_flashing.md) | RP2350A SWD (3-wire Debug Probe), power, BOOTSEL/UF2, optional 10-pin header |
| [`h09_footprint_master_table.md`](hardware/h09_footprint_master_table.md) | Cross-sheet footprint index and BOM field conventions |
| [`h09_component_field_conventions.md`](hardware/h09_component_field_conventions.md) | Component field conventions (BOM / procurement fields in the schematic) |
| [`h10_schematic_logical_review.md`](hardware/h10_schematic_logical_review.md) | Record of the schematic review before the PCB layout (per sheet, ERC summary, findings and changes) |
| [`h10_kicad_pcb_layout_guide.md`](hardware/h10_kicad_pcb_layout_guide.md) | KiCad 10 PCB layout: 4-layer stack-up, AGND/DGND star tie |
| [`h11_mechanical_parts.md`](hardware/h11_mechanical_parts.md) | 3D-printed parts (teeth attachment, markers, tools): versions, design analyses, CAD-vs-configuration check, files in [`../hardware/mechanical/`](../hardware/mechanical/README.md) |

**KiCad schematic capture walkthroughs** (ASCII wiring diagrams, step by step, to read with the spec docs above)

| Build guide | Sheet |
|-------------|--------|
| [`h02_hat_plus_schematic_build_guide.md`](hardware/h02_hat_plus_schematic_build_guide.md) | `hat_plus` + top-level buses |
| [`h02_hat_plus_eeprom_flashing.md`](hardware/h02_hat_plus_eeprom_flashing.md) | HAT+ ID EEPROM (`eepmake` / `eepflash`, AT24CS64) |
| [`h07_power_schematic_build_guide.md`](hardware/h07_power_schematic_build_guide.md) | `power` |
| [`h05_mcu_schematic_build_guide.md`](hardware/h05_mcu_schematic_build_guide.md) | `mcu` |
| [`h04_imu_schematic_build_guide.md`](hardware/h04_imu_schematic_build_guide.md) | `imu_connectors` |
| [`h04_imu_kicad_implementation.md`](hardware/h04_imu_kicad_implementation.md) | KiCad checklist: SM07B + `IMU_SHLD` → AGND |
| [`h03_emg_schematic_build_guide.md`](hardware/h03_emg_schematic_build_guide.md) | `emg` |
| [`h06_trigger_io_schematic_build_guide.md`](hardware/h06_trigger_io_schematic_build_guide.md) | `trigger_io` |

Conventions: [`hardware/_schematic_build_guide_conventions.md`](hardware/_schematic_build_guide_conventions.md).

### Firmware

| Resource | Topic |
|----------|-------|
| **[`firmware/jtsmm/README.md`](../firmware/jtsmm/README.md)** | **Production**, build and flash, dual-core polling/DMA, `0x55 0xAA` framed records over USB vendor bulk + CDC |
| [`hardware/h05_microcontroller_firmware.md`](hardware/h05_microcontroller_firmware.md) §7 | Build flow summarized in the MCU spec |
| [`hardware/h08_rp2350_flashing.md`](hardware/h08_rp2350_flashing.md) §6 | SWD wiring, OpenOCD, UF2 |

### Software

Install the recorder and flash the firmware: the commands in the top-level
[README](../README.md#recorder-and-firmware), explained in
[`s01`](software/s01_pi5_software_stack.md) §9.
The packages in one table with their data flow: [`../software/README.md`](../software/README.md).
Helper scripts by purpose: [`../scripts/README.md`](../scripts/README.md).

| File | Topic |
|------|-------|
| **[`software/jtsmm/README.md`](../software/jtsmm/README.md)** | **Production**, multimodal capture, native capture backend (compiled C++), YAML config, HDF5 sessions |
| **[`software/optical/README.md`](../software/optical/README.md)** | **Optical tracking**, ArUco calibration, pose estimation, experiment phases |
| **[JTS](https://github.com/paulotto/jaw_tracking_system)** | **JTS analysis**, jaw kinematics of the IEEE SENSORS 2025 system (external package `jaw-tracking-system` >= 1.2.0, installed from PyPI) |
| [`schema/README.md`](../schema/README.md) | Shared config contract (JSON Schema v1) |
| [`s01_pi5_software_stack.md`](software/s01_pi5_software_stack.md) | OS, install and update procedure, dependencies, real-time scheduling, services |
| [`s02_data_pipeline.md`](software/s02_data_pipeline.md) | Multi-process capture + **canonical HDF5 schema** (strict superset of JTS) |
| [`s03_camera_pipeline.md`](software/s03_camera_pipeline.md) | Cameras + ArUco in `jtsmm record --optical-track` (lores) and standalone [`software/optical/`](../software/optical/README.md) |
| [`s04_emg_signal_processing.md`](software/s04_emg_signal_processing.md) | Filter chain, envelope, features, onset detection |
| [`s05_imu_processing.md`](software/s05_imu_processing.md) | Fusion, drift correction, mandible-vs-cranium quaternion |
| [`s06_time_synchronization.md`](software/s06_time_synchronization.md) | Software clock alignment, PTS handling, drift model |
| [`s07_visualization_storage.md`](software/s07_visualization_storage.md) | Live UI, replay, on-disk file layout (schema itself is in `s02`) |
| [`s08_runtime_configuration.md`](software/s08_runtime_configuration.md) | Runtime configuration (schema v1): every key, defaults, integrity gates |
| [`s09_c_cpp_api_comments.md`](software/s09_c_cpp_api_comments.md) | C/C++ API comment conventions and layout (firmware) |
| [`s09_mains_removal.md`](software/s09_mains_removal.md) | Mains-interference removal in EMG (harmonic fit and subtraction) |

### Calibration & validation (`calibration_validation/`)

| File | Topic |
|------|-------|
| [`cv01_camera_calibration.md`](calibration_validation/cv01_camera_calibration.md) | Intrinsics (ChArUco) and multi-camera extrinsics |
| [`cv02_imu_calibration.md`](calibration_validation/cv02_imu_calibration.md) | 6-position static, Allan variance, magnetometer ellipsoid |
| [`cv03_emg_setup_mvc.md`](calibration_validation/cv03_emg_setup_mvc.md) | Skin preparation, MVC normalization protocol |
| [`cv04_phantom_and_qualisys_validation.md`](calibration_validation/cv04_phantom_and_qualisys_validation.md) | Phantom rig (future work) + side-by-side comparison with Qualisys |
| [`cv05_reference_validation_protocol.md`](calibration_validation/cv05_reference_validation_protocol.md) | Executable reference-validation protocol: step-ladder trueness, Qualisys Oqus frame lock, Delsys Trigno sEMG, what to record for offline evaluation |

### Operations (`operations/`)

| File | Topic |
|------|-------|
| [`op01_setup_checklist.md`](operations/op01_setup_checklist.md) | Per-session setup checklist |
| [`op02_subject_preparation.md`](operations/op02_subject_preparation.md) | Electrode placement, MTA/CRA fit, skin prep |
| [`op03_troubleshooting.md`](operations/op03_troubleshooting.md) | Common failure modes + recovery |
| [`op04_emg_study_safety_sop.md`](operations/op04_emg_study_safety_sop.md) | One-page EMG safety SOP for ethics / operator training |
| [`op05_remote_viewer.md`](operations/op05_remote_viewer.md) | Remote viewer over the LAN |
| [`op06_config_hardware_validation.md`](operations/op06_config_hardware_validation.md) | Validating a configuration on the hardware |

## Quick links

- Original system code: <https://github.com/paulotto/jaw_tracking_system>
- Reference open-hardware EMG board, the design the HAT undercuts on cost: [Couby/OpenBCI_hardware_KiCAD](https://github.com/Couby/OpenBCI_hardware_KiCAD)
- OpenBCI Cyton-GS, the commercial reference: <https://docs.openbci.com/GettingStarted/Boards/CytonGS/>

## Reading the docs as PDF

A built copy of the whole documentation as one book is [`pdf/jtsmm_docs.pdf`](pdf/jtsmm_docs.pdf).
`scripts/docs_pdf/build_docs_pdf.py` typesets every markdown file of the repository (these
docs and the READMEs and reports next to the code) as one book with live links,
in parts from the idea to the papers (`PARTS` in the script). It also checks links and
anchors, tables, code fences, `\num` macros, stale snapshot names, the indexes above, the age
of each doc against the code it cites, and the typeset result. The findings go to
`report.md` in the output folder (default `build/docs_pdf/`).

```bash
software/jtsmm/.venv/bin/python scripts/docs_pdf/build_docs_pdf.py                 # the book
software/jtsmm/.venv/bin/python scripts/docs_pdf/build_docs_pdf.py --checks-only
software/jtsmm/.venv/bin/python scripts/docs_pdf/build_docs_pdf.py --volumes       # one PDF per part
software/jtsmm/.venv/bin/python scripts/docs_pdf/build_docs_pdf.py --part hardware
```

Requirements are pandoc 3.1 or newer, TeX Live with LuaLaTeX (Libertinus, KOMA-Script,
tcolorbox, listings, fancyvrb, xurl if present) and poppler-utils. Diagrams need Node.js and
`@mermaid-js/mermaid-cli` (`mmdc` on the `PATH`, or `DOCS_PDF_MMDC`, the script also looks in
`~/.local/opt/`). Without `mmdc` a diagram appears as its source.

## Conventions

- **Optical markers.** The system uses ArUco `DICT_4X4_50` (30 mm tags, two per array,
  `software/optical/etc/optical.yaml`) on MTA and CRA under visible diffuse light, as in the
  recordings. An AprilTag dictionary is an alternative that needs only a configuration change
  ([`hardware/h01_camera_subsystem.md`](hardware/h01_camera_subsystem.md)). IR retroreflective spheres and per-camera IR rings are an
  optional kit for the Qualisys comparison and are not powered from the HAT in the default
  build ([`hardware/h07_power_grounding_safety.md`](hardware/h07_power_grounding_safety.md) §1).
- **Time.** Time stamps are always called `t_master_us`, in microseconds since the power-on of
  the microcontroller. Every record in every stream carries one. This rule is what makes the
  multimodal fusion tractable.
- **Frames.** Coordinate frames follow the original JTS paper (`CSMTA`, `CSCRA`, `CSAnatMand`,
  `CSAnatMax`, `OOMoCap`, `OVM`).
- **Units.** SI unless stated. Angles are radians in code and degrees in plots and docs where
  convenient.

## See also

Up: [repository overview](../README.md). Folders: [`hardware/`](../hardware/README.md),
[`software/`](../software/README.md), [`experiments/`](../experiments/README.md),
[`scripts/`](../scripts/README.md).
