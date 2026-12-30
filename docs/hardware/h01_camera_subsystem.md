<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# h01 — Camera subsystem (design note)

Which cameras JTS-MM uses to track the jaw and head arrays, how they are triggered and mounted,
and which other cameras would work. Read it before you buy cameras or change the trigger. The
step-by-step setup is in [`h00` §6](h00_build_guide.md).

Two tracks were planned. Track B, two triggered global-shutter cameras on the Pi's camera ports,
is built and was used in all recordings. Track A, USB webcams, is not built (§2).

## At a glance

| Item | As built (recordings) |
|------|-----------------------|
| Cameras | 2× InnoMaker IMX296 (Sony IMX296 global-shutter sensor, 1456 × 1088 pixels), 88 EUR the pair |
| Lenses | 6 mm CS-mount (CLENS-6WW) for visible light, about 45° horizontal field of view |
| Mounting | two-axis metal holders (BBG-CAM-H) on a wooden base, 450 mm apart (`expected_baseline_mm` in [`optical.yaml`](../../software/optical/etc/optical.yaml)) |
| Connection | the Pi 5's two camera ports (CSI), 500 mm cables (RPI-CC-SM-50) |
| Trigger | `J_TRIG_CSI1` / `J_TRIG_CSI2` on the HAT, cables with an NPN switch (§3.1.1) |
| Rate | 40 Hz, 12 ms exposure (§3.3) |
| Markers | printed ArUco `DICT_4X4_50` tags of 30 mm, two per array (§3.5) |
| Stored images | none by default (§4) |
| Cost | cameras, lenses and holders 167 EUR ([catalog §8](../04_component_catalog.md#8-cameras)) |

## 1. Requirements

The first-generation jaw tracking system (JTS) of the IEEE SENSORS 2025 paper used a Qualisys
Oqus camera system and recorded at 200 Hz with about 182 µm precision. JTS-MM does not aim to
match that. It aims to be good enough for intent recognition in a jaw exoskeleton, with the whole system below 1 kEUR. The planning targets were two or three
cameras with overlapping views of the head, at least 30 frames per second, a precision better
than 2 mm RMS, a hardware trigger, open-source software (libcamera, picamera2, OpenCV), at most
500 EUR for the optical parts, and tags on the existing jaw and head arrays (MTA, CRA).

## 2. Track A, USB webcams (not built)

USB webcams such as the Logitech C920 (rolling shutter) or the Arducam B0298 (global shutter) are
the cheapest path, but they have no trigger input. `optical track --backend v4l2` reads them, without
the HAT, so their frames are not on the master clock. The planned fix, a sync LED flashed by the
microcontroller and found in the images, exists only in the firmware
([`h06` sync §4](h06_synchronization.md)). Track A was not used in the recordings.

## 3. Track B, triggered global-shutter CSI cameras (built)

### 3.1 Hardware

Any camera module with the IMX296 sensor and an external trigger input works. The recorder uses
the `imx296` driver of Raspberry Pi OS.

| Module | Trigger input | Notes |
|--------|---------------|-------|
| InnoMaker IMX296 | Trig+ / Trig− on header `J3`, optocoupler input for 3.3 to 5 V | used in the recordings. Needs the cable with the NPN switch, or a HAT reworked to 3.3 V outputs |
| [Raspberry Pi Global Shutter Camera](https://www.raspberrypi.com/products/global-shutter-camera/) | XTR and GND solder pads, 1.8 V logic at the sensor | the alternative, matches the HAT outputs with a plain cable. Needs a small board change first (remove R11, "Preparation" in the [Raspberry Pi documentation](https://www.raspberrypi.com/documentation/accessories/global-shutter-camera.html)) |
| Waveshare IMX296 Global Camera (A) | XTR+ / XTR− on a header, plus XVS, XHS, MAS | check the trigger level before you build the cables |

Use a lens for visible light. An 850 nm infrared-pass lens does not work with printed tags. Other
cameras and planning prices are in the [catalog §8.3](../04_component_catalog.md#83-camera-alternatives-matrix).

#### 3.1.1 IMX296 trigger and sync pins

The pad names vary by vendor, but they carry the same sensor signals.

| Label (typical) | Role | Used in JTS-MM? |
|-----------------|------|-----------------|
| XTR+ / Trig+ / pad XTR | external trigger input. Sensor pin XTRIG (1.8 V) on the Pi camera, optocoupler input (3.3 to 5 V) on the InnoMaker module | yes, from pin 1 of `J_TRIG_CSI1` / `J_TRIG_CSI2` (InnoMaker: through the NPN switch) |
| XTR− / Trig− / GND next to it | return of the trigger input. On the InnoMaker module the cathode of the optocoupler LED, isolated from the module ground | yes, to DGND on pin 2 (InnoMaker: to the collector of the NPN switch) |
| XVS, XHS | vertical and horizontal sync, for chaining cameras as master and slave | no. One trigger from the microcontroller goes to both cameras |
| MAS | master/slave strap, read at boot | no. Leave it at the factory default |

XTR− is a return, not a second trigger signal. Each camera gets a two-wire cable, signal to XTR+
and return to XTR−. Do not wire the XVS/XHS chain. The `imx296` stack of the Pi is built around
the external trigger on XTRIG.

**Fast trigger mode.** This is the mode JTS-MM uses
([Raspberry Pi external trigger documentation](https://www.raspberrypi.com/documentation/accessories/global-shutter-camera.html)).
The low time on XTRIG sets the exposure (low pulse width + 14.26 µs), and the frame rate follows
the pulse rate. Turn it on with `echo 1 | sudo tee /sys/module/imx296/parameters/trigger_mode`
and fix gain and exposure in picamera2, so the automatic gain does not fight the pulse. The
setting is lost at reboot
([IMX296 trigger checklist](../../firmware/jtsmm/README.md#imx296-trigger-checklist)).

Trigger levels:

- **HAT output.** The buffer `U_CSI_1` (74LVC2G241) drives 3.3 V into a divider per output,
  `R57` / `R58` and `R59` / `R60` (1.5 kΩ / 1.8 kΩ), so pin 1 of each connector sits at about
  1.8 V ([trigger I/O walkthrough](h06_trigger_io_schematic_build_guide.md)). For 3.3 V, bridge
  `R57` / `R59` and remove `R58` / `R60`. The next board revision gets a jumper per output
  ([`IMPROVEMENTS.md`](../../IMPROVEMENTS.md)).
- **Pi Global Shutter Camera.** XTRIG takes 1.8 V. Do not drive it from 3.3 V without a divider
  (the Pi documentation uses 1.5 kΩ in series and 1.8 kΩ to GND, as on the HAT).
- **InnoMaker IMX296.** The optocoupler input needs about 10 mA at 3.3 to 5 V (CAM-IMX296 user
  manual, version 2.0.2), more than the 1.8 V divider can deliver. Each cable of the recordings
  switches the 3.3 V of the Pi header (pin 1 for camera 1, pin 17 for camera 2) with an NPN
  transistor ([`h06` cables](h06_trigger_cable_assembly.md),
  [`hardware/trigger_cable/`](../../hardware/trigger_cable/README.md)). The module does not
  invert. LED dark means exposure, as with a low XTRIG.

### 3.2 Mounting and field of view

Both cameras stand in front of the participant, 450 mm apart, aimed at the face. Each 30 mm tag
should span at least about 30 pixels in the live view (`jtsmm view`). Check this at your working
distance before you glue the tags. The holders must not move between the calibration and the end
of a session.

### 3.3 Trigger rate and synchronization

The microcontroller triggers both cameras from one PIO pulse train. Every frame gets the
`t_master_us` of its trigger pulse, paired through the camera's `SensorTimestamp`. The method and
the achieved residual (4.6 µs RMS) are in [`h06` sync](h06_synchronization.md).

**Trigger rate.** The operator template
[`software/jtsmm/etc/jtsmm.yaml`](../../software/jtsmm/etc/jtsmm.yaml) triggers both cameras at
40 Hz with a 12 ms low pulse (about 12 ms exposure, 25 ms period). All recordings of the dataset
used it. Keep it for study sessions so all participants share one rate. `mcu.trigger.rate_hz`
must equal every `host.cameras.list[].trigger.expect_rate_hz` (`jtsmm config validate`). Other
rates in the code:

- The `imx296_dual_csi` profile preset and the firmware boot default are 30 Hz / 12 ms. A bare
  `trig_start` uses the configuration the host applied last, so 40 Hz with the template.
- `optical calibrate` pulses at 30 Hz regardless of `jtsmm.yaml` (`CALIBRATE_TRIGGER_RATE_HZ`).
  Full-resolution copies of both cameras overrun shorter periods, and a still board does not
  need the study rate.

### 3.4 Calibration

ChArUco intrinsics per camera and the extrinsics of the pair
([`cv01`](../calibration_validation/cv01_camera_calibration.md)).

### 3.5 Marker detection and pose

The tags are configured in [`software/optical/etc/optical.yaml`](../../software/optical/etc/optical.yaml).
An AprilTag dictionary (`DICT_APRILTAG_36h11`) needs only a dictionary change and reprinted tags.
The key `host.cameras.marker_detector` in `jtsmm.yaml` is only a label. Per frame the tracker
detects the tags, solves PnP per tag and fuses the tags of one array into a rigid pose
([`s03`](../software/s03_camera_pipeline.md)). Use diffuse visible light and avoid glare on the
tags. Retroreflective spheres and infrared light are only for a comparison with Qualisys
([catalog §9](../04_component_catalog.md#9-fiducials--scene-lighting)).

## 4. Data rate and storage

The capture keeps the metadata of the full-resolution stream and passes a half-resolution copy
(728 × 544, the lores stream) to the optical tracker, which detects the tags in a worker thread
([`s03`](../software/s03_camera_pipeline.md)). No video is encoded or stored. A session keeps
the poses in `/optical`, the frame times in `/cameras` and, in recordings with the experiment
plan, small preview JPEGs of the active phases. Raw frames (PNG) are kept only on request, for
example with `optical track --persist-frames` or during the camera calibration
([`s07`](../software/s07_visualization_storage.md)).

## 5. Trigger outputs on the HAT

Revision 0.0.1 has the two camera outputs `J_TRIG_CSI1` / `J_TRIG_CSI2` (§3.1.1) and a scope copy
on the test pad `TP_TRIG1`. It has no isolated output for a third USB3 camera (for example
Arducam UC-599) and no driver for the Track A sync LED. The firmware toggles the sync LED
line (GPIO14), but it ends at the microcontroller, so it needs an added LED driver
([trigger I/O walkthrough, Step 4](h06_trigger_io_schematic_build_guide.md#step-4--options-not-on-revision-001)).

## 6. Possible extensions

A learned tag detector for frames with motion blur, a retroreflective mode in the software (no
change to the HAT), and bundle adjustment on recorded sessions to refine the extrinsics.

## See also

[`h06` trigger cables](h06_trigger_cable_assembly.md),
[`h06` synchronization](h06_synchronization.md),
[trigger I/O walkthrough](h06_trigger_io_schematic_build_guide.md),
[`h00` build guide](h00_build_guide.md),
[`s03` camera pipeline](../software/s03_camera_pipeline.md),
[`cv01` camera calibration](../calibration_validation/cv01_camera_calibration.md),
[component catalog §8](../04_component_catalog.md#8-cameras).

<!-- docs-reviewed: 2026-12-17 -->
