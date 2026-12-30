<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-FileCopyrightText: 2026 David Stebich
SPDX-License-Identifier: CC-BY-4.0
-->

# Documentation

Everything about building, using and understanding JTS-MM. Pick your path first. The full list of
pages follows below, and the same content is available as one [PDF](pdf/jtsmm_docs.pdf).

## Where to start

| I want to | Read in this order |
|---|---|
| know what JTS-MM is | [overview](00_overview.md), then [architecture](01_architecture.md) |
| understand the theory | [the theory in plain words](05_theory.md), which links the full methods |
| build the device | [build guide](hardware/h00_build_guide.md), which links every other page you need |
| record a session | [setup checklist](operations/op01_setup_checklist.md), [safety rules](operations/op04_emg_study_safety_sop.md), [participant preparation](operations/op02_subject_preparation.md) |
| fix a problem | [troubleshooting](operations/op03_troubleshooting.md) |
| analyse recordings | [analysis guide](analysis/README.md) |
| use the data in my own code | [session file format](software/s02_data_pipeline.md), [coordinate frames](analysis/an02_frames_and_kinematics.md), [data availability](analysis/README.md#data-availability) |
| change the design | the design notes under [Hardware](#hardware) and the pages under [Software](#software) |

## Naming and the hardware stack

| Name | Meaning |
|---|---|
| JTS-MM | this system, the multimodal jaw tracking system |
| JTS | the earlier camera-only system, which used Qualisys cameras |
| `jtsmm` | the recorder software on the Raspberry Pi, and the firmware |
| HAT | the custom board on the Raspberry Pi |
| jaw array (`MP`, MTA) | the marker array on the lower teeth, with an IMU |
| head array (`HP`, CRA) | the marker array on the forehead, with an IMU |
| pointer (`CT`, DP) | the hand-held tool whose tip marks the landmarks |
| pivot cup | the bench part for calibrating the pointer tip |

From bottom to top, the hardware is a Raspberry Pi 5, an optional M.2 HAT+ with an SSD, and the
custom HAT.

### Technical terms

| Term | Meaning |
|---|---|
| sEMG, IMU | surface electromyography, and inertial measurement unit |
| AGND, DGND | analog and digital ground of the HAT, joined at one point |
| ArUco, ChArUco | printed square tags, and a calibration board that carries them |
| DRDY | signal of the sEMG converter that marks each new sample |
| DRL | bias electrode on the forehead ("driven right leg") |
| HAT+ | Raspberry Pi's specification for add-on boards |
| `lores` | the half-resolution camera stream used to find the tags |
| MVC | maximal voluntary contraction, the reference for the sEMG amplitude |
| PIO | small state machines in the microcontroller that generate the camera trigger |
| PnP, triangulation | pose from one camera, and position from two cameras |
| `pps` | the clock handshake between the Raspberry Pi and the HAT |
| SE(3), Kabsch | a rigid pose, and the best fit of one between two point sets |
| SHTP | the packet protocol of the IMU |

The short codes of the studies, such as C2 or J33, are in the
[analysis glossary](analysis/README.md#glossary).

## Conventions

- **Time** is always `t_master_us`, in microseconds since the microcontroller started.
- **Units** are mm, µs, µV and degrees. Column names carry the unit, for example `_mm`.
- **Frames** are W (camera), HP (head array), MP (jaw array), CT (pointer) and Max (upper jaw),
  defined in [an02](analysis/an02_frames_and_kinematics.md).

## All pages

### General

| Page | What you find |
|---|---|
| [`00`](00_overview.md) | what JTS-MM is and why it was built |
| [`01`](01_architecture.md) | how the parts work together |
| [`02`](02_components_bom.md) | cost and ordering |
| [`04`](04_component_catalog.md) | every part with its number |
| [`05`](05_theory.md) | the theory behind the measurement and the analysis, in plain words |
| [Improvements](../IMPROVEMENTS.md) | what is planned next |
| [Moved paths](MOVED.md) | old paths named in the papers |
| [Writing rules](README_TEMPLATE.md) | how these pages are written |
| `LICENSING.md` | the licence of every path (only in the public release) |

### Hardware

The design files are in [`hardware/`](../hardware/README.md).

| Page | What you find |
|---|---|
| [`h00`](hardware/h00_build_guide.md) | **build guide, start here** |
| [`h01`](hardware/h01_camera_subsystem.md) | cameras and lenses |
| [`h02`](hardware/h02_custom_hat_shield.md) | the HAT, its blocks and connectors |
| [`h02` EEPROM](hardware/h02_hat_plus_eeprom_flashing.md) | programming the ID memory of the HAT |
| [`h03`](hardware/h03_emg_frontend.md) | sEMG input and converter |
| [`h03` cables](hardware/h03_emg_cable_assembly.md) | making the sEMG cables |
| [`h04`](hardware/h04_imu_subsystem.md) | the two IMUs |
| [`h04` cables](hardware/h04_imu_cable_assembly.md) | making the IMU cables |
| [`h05`](hardware/h05_microcontroller_firmware.md) | microcontroller and firmware |
| [`h05` pipeline](hardware/h05_sensor_pipeline_architecture.md) | the way of a sample from sensor to file |
| [`h06`](hardware/h06_synchronization.md) | one clock for all signals |
| [`h06` cables](hardware/h06_trigger_cable_assembly.md) | making the camera trigger cables |
| [`h07`](hardware/h07_power_grounding_safety.md) | power, grounding and patient safety |
| [`h08`](hardware/h08_rp2350_flashing.md) | flashing the microcontroller |
| [`h10`](hardware/h10_kicad_pcb_layout_guide.md) | layout of the circuit board |
| [`h11`](hardware/h11_mechanical_parts.md) | 3D-printed parts |

These pages go through the circuit diagram sheet by sheet, for anyone who changes the board.

| Page | Sheet |
|---|---|
| [conventions](hardware/_schematic_build_guide_conventions.md) | how to read the walkthroughs |
| [`h02`](hardware/h02_hat_plus_schematic_build_guide.md) | main sheet and ID memory |
| [`h03`](hardware/h03_emg_schematic_build_guide.md) | sEMG |
| [`h04`](hardware/h04_imu_schematic_build_guide.md) | IMU connectors |
| [`h04` as built](hardware/h04_imu_kicad_implementation.md) | IMU connectors on revision 0.0.1 |
| [`h05`](hardware/h05_mcu_schematic_build_guide.md) | microcontroller |
| [`h06`](hardware/h06_trigger_io_schematic_build_guide.md) | camera trigger |
| [`h07`](hardware/h07_power_schematic_build_guide.md) | power |
| [`h09` footprints](hardware/h09_footprint_master_table.md) | footprint of every part |
| [`h09` fields](hardware/h09_component_field_conventions.md) | part fields used for ordering |
| [`h10` review](hardware/h10_schematic_logical_review.md) | review of revision 0.0.1 |

### Software

The packages are in [`software/`](../software/README.md), the firmware in
[`firmware/jtsmm/`](../firmware/jtsmm/README.md) and the helper scripts in
[`scripts/`](../scripts/README.md).

| Page | What you find |
|---|---|
| [`s01`](software/s01_pi5_software_stack.md) | installing and updating the Raspberry Pi |
| [`s02`](software/s02_data_pipeline.md) | recording process and session file |
| [`s03`](software/s03_camera_pipeline.md) | camera frames and tag detection |
| [`s04`](software/s04_emg_signal_processing.md) | sEMG processing |
| [`s05`](software/s05_imu_processing.md) | IMU processing |
| [`s06`](software/s06_time_synchronization.md) | matching the clocks |
| [`s07`](software/s07_visualization_storage.md) | live view, replay and storage |
| [`s08`](software/s08_runtime_configuration.md) | every configuration key |
| [`s09` mains](software/s09_mains_removal.md) | removing mains interference from the sEMG |
| [`s09` comments](software/s09_c_cpp_api_comments.md) | comment style of the C and C++ code |
| [schema](../schema/README.md) | the configuration schema shared with the firmware |

### Optical tracking

| Page | What you find |
|---|---|
| [`opt01`](optical/01_marker_setup.md) | tags and marker arrays |
| [`opt02`](optical/02_calibration_and_frames.md) | camera calibration and frames |
| [`opt03`](optical/03_pose_estimation_and_output.md) | from tags to poses, and the output files |
| [`opt04`](optical/04_migration_from_qualisys.md) | use with Qualisys and the JTS package |

### Calibration and validation

| Page | What you find |
|---|---|
| [`cv01`](calibration_validation/cv01_camera_calibration.md) | calibrating the cameras |
| [`cv02`](calibration_validation/cv02_imu_calibration.md) | calibrating the IMUs |
| [`cv03`](calibration_validation/cv03_emg_setup_mvc.md) | electrodes and reference contractions |
| [`cv05`](calibration_validation/cv05_reference_validation_protocol.md) | validation against Qualisys and Delsys |
| [`cv04`](calibration_validation/cv04_phantom_and_qualisys_validation.md) | the earlier validation plan, replaced by cv05 |

### Operations

| Page | What you find |
|---|---|
| [`op01`](operations/op01_setup_checklist.md) | checklist for every session |
| [`op02`](operations/op02_subject_preparation.md) | preparing the participant |
| [`op03`](operations/op03_troubleshooting.md) | problems and fixes |
| [`op04`](operations/op04_emg_study_safety_sop.md) | **safety rules** |
| [`op05`](operations/op05_remote_viewer.md) | live view on a laptop |
| [`op06`](operations/op06_config_hardware_validation.md) | testing a configuration on the hardware |

### Analysis and machine learning

| Folder | What you find |
|---|---|
| [`analysis/`](analysis/README.md) | methods and results of the studies, pages an01 to an20 |
| [`ml/`](ml/README.md) | decoding of jaw-motion intent, pages ml01 to ml08 |
| [`experiments/`](../experiments/README.md) | study configurations, analysis plans and system checks |

## Reading the docs as PDF

[`pdf/jtsmm_docs.pdf`](pdf/jtsmm_docs.pdf) holds the pages above as one book with working links.
To build it yourself, run

```bash
software/jtsmm/.venv/bin/python scripts/docs_pdf/build_docs_pdf.py
```

It needs pandoc 3.1 or newer, TeX Live with LuaLaTeX and poppler-utils. The diagrams also need
the Mermaid command line tool `mmdc`. The option `--checks-only` checks links, tables and numbers
without building the book.

## See also

Up: [repository overview](../README.md).

<!-- docs-reviewed: 2026-12-30 -->
