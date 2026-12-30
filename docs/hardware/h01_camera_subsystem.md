<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# h01 — Camera subsystem (design note)

JTS-MM tracks the jaw and the head with two cameras that a hardware signal triggers at the same
moment. This page explains why it is done this way, which cameras work and how the trigger controls
them. Read it before you buy cameras or change the trigger. The setup steps are in the
[build guide](h00_build_guide.md#6-cameras) §6.

## At a glance

| Item | As used in the recordings |
|---|---|
| Cameras | two InnoMaker IMX296, global shutter, 1456 × 1088 pixels, 88 EUR the pair |
| Lenses | 6 mm CS-mount (CLENS-6WW) for visible light, about 45° horizontal field of view |
| Mounting | two-axis holders (BBG-CAM-H) on a wooden base, 450 mm apart |
| Connection | the two camera ports (CSI) of the Pi 5, 500 mm cables (RPI-CC-SM-50) |
| Trigger | `J_TRIG_CSI1` and `J_TRIG_CSI2` on the HAT, cables with an NPN switch |
| Rate | 40 Hz, 12 ms exposure |
| Cost | cameras, lenses and holders 167 EUR ([catalog](../04_component_catalog.md#8-cameras)) |

## The idea

The question is where the jaw is relative to the head, in all six directions of movement. Printed square
tags sit on the lower teeth and on the forehead. A camera sees the corners of a tag, and because the
real size of the tag is known, the corners reveal its position and rotation. The
[theory page](../05_theory.md#2-from-camera-images-to-a-pose) explains this step by step.

Three choices make this accurate for a moving jaw.

- **Two cameras.** One camera measures sideways movement well and distance poorly. A second view from
  another side fixes the distance.
- **A global shutter.** Every pixel is exposed at the same time. A webcam reads its image line by line
  (rolling shutter), which distorts a moving tag.
- **A hardware trigger.** Both cameras expose at the same instant, and the board notes the time. The
  images then match the muscle and motion signals without guessing.

The method fails when a tag is hidden, too small in the image, blurred by fast motion or washed out by
glare. A pose also becomes wrong when a camera was moved after the calibration.

## 1. Requirements

JTS-MM aims to be accurate enough for detecting movement intent in a jaw exoskeleton, with the whole
system below 1000 EUR. It does not aim to match its predecessor, which used a Qualisys motion-capture
system (200 Hz, about 182 µm precision).

| Planning target | Value |
|---|---|
| Cameras | two or three with overlapping views of the head, hardware trigger |
| Frame rate | at least 30 frames per second |
| Precision | better than 2 mm RMS |
| Cost of the optical parts | at most 500 EUR |
| Software | open source |

## 2. Track A, USB webcams (not built)

Webcams are the cheapest option, but they have no trigger input. `optical track --backend v4l2` reads
them without the HAT, so their frames are not on the master clock. A sync LED in the image was planned
to fix this ([`h06`](h06_synchronization.md) §4). No recording used webcams.

## 3. Track B, triggered global-shutter CSI cameras (built)

### 3.1 Hardware

Any module with the Sony IMX296 sensor and an external trigger input works with the driver of
Raspberry Pi OS. The voltage of its trigger input decides which cable you need.

| Module | Trigger input | What it needs |
|---|---|---|
| InnoMaker IMX296 (recordings) | Trig+ and Trig− pins on `J3`, optocoupler, 3.3 to 5 V | cable with NPN switch, or a HAT changed to 3.3 V outputs |
| [Raspberry Pi Global Shutter Camera](https://www.raspberrypi.com/products/global-shutter-camera/) | XTR and GND solder pads, 1.8 V | plain cable, resistor R11 removed from the camera ([Raspberry Pi guide](https://www.raspberrypi.com/documentation/accessories/global-shutter-camera.html)) |
| Waveshare IMX296 Global Camera (A) | XTR+ and XTR− pins | check the voltage before you build the cables |

Use a lens for visible light. An 850 nm infrared-pass lens does not work with printed tags. More
cameras are in the [catalog](../04_component_catalog.md#83-camera-alternatives-matrix) §8.3.

#### 3.1.1 IMX296 trigger and sync pins

Each camera gets a two-wire cable, one wire for the signal and one for its return.

| Label on the module | Role | In JTS-MM |
|---|---|---|
| XTR+, Trig+ or XTR | trigger input | from pin 1 of the HAT connector, InnoMaker from the 3.3 V lead |
| XTR−, Trig− or GND | return, not a second signal | to pin 2 (`DGND`), InnoMaker to the collector of the NPN switch |
| XVS, XHS | sync for camera chains | not connected, one trigger goes to both cameras |
| MAS | master or slave, read at boot | factory setting |

**Fast trigger mode.** In this mode the trigger line itself is the shutter button. The camera exposes
while the line is low, so the low time sets the exposure (low time + 14.26 µs) and the pulse rate sets
the frame rate. A longer exposure gives a brighter image but more motion blur. Switch the mode on after
every boot. `jtsmm doctor` reports when it is off.

```bash
echo 1 | sudo tee /sys/module/imx296/parameters/trigger_mode
```

**Trigger levels.**

| Part | Level |
|---|---|
| HAT output | about 1.8 V, from the 3.3 V buffer `U_CSI_1` through a divider (1.5 kΩ / 1.8 kΩ) |
| HAT output, changed | 3.3 V after bridging `R57` and `R59` and removing `R58` and `R60` |
| Raspberry Pi camera | 1.8 V |
| InnoMaker camera | about 10 mA at 3.3 to 5 V, more than the 1.8 V divider can deliver |

> [!WARNING]
> Do not drive the trigger pad of the Raspberry Pi camera with 3.3 V. It takes 1.8 V.

The NPN cable switches the 3.3 V of the Pi header instead
([trigger cables](h06_trigger_cable_assembly.md)). The InnoMaker module does not invert the signal, so
both cameras expose while the trigger is low.

### 3.2 Mounting and field of view

Both cameras stand in front of the participant, 450 mm apart, and aim at the face. Each 30 mm tag
should span at least about 30 pixels in the image used for the tag detection. Check this at your
working distance before you glue the tags. The holders must not move between the calibration and the
end of a session.

### 3.3 Trigger rate and synchronization

One pulse train triggers both cameras. Every frame gets the time stamp of its trigger pulse, with a
residual of 4.6 µs RMS ([`h06`](h06_synchronization.md)).

| Where | Rate | Low time |
|---|---|---|
| Configuration template [`jtsmm.yaml`](../../software/jtsmm/etc/jtsmm.yaml), all recordings | 40 Hz | 12 ms |
| Firmware default before any configuration | 30 Hz | 12 ms |
| `optical calibrate`, always | 30 Hz | |

Keep 40 Hz for a study, so all participants share one rate. The setting `mcu.trigger.rate_hz` must
equal `trigger.expect_rate_hz` of each camera. `jtsmm config validate` checks this.

### 3.4 Calibration

Calibration measures the lens of each camera and how the two cameras stand to each other. You do it
with a printed ChArUco board ([`cv01`](../calibration_validation/cv01_camera_calibration.md)).

### 3.5 Marker detection and pose

Each array carries two printed ArUco tags (`DICT_4X4_50`, 30 mm), set in
[`optical.yaml`](../../software/optical/etc/optical.yaml). The tracker finds the tags in every frame
and combines those of one array into one pose ([`s03`](../software/s03_camera_pipeline.md)). Use
diffuse visible light and avoid glare on the tags.

## 4. Data rate and storage

No video is stored by default. The tracker works on a half-resolution copy (728 × 544 pixels) of each
frame.

| Stored in a session | Where |
|---|---|
| Poses of the arrays | `/optical` |
| Frame times | `/cameras` |
| Small preview images of the active phases | only in recordings with the experiment plan |
| Raw frames (PNG) | only on request, for example `optical track --persist-frames` |

## 5. Trigger outputs on the HAT

Revision 0.0.1 has two camera outputs and a copy for the oscilloscope on the test pad `TP_TRIG1`. It
has no isolated output for a third camera and no driver for a sync LED
([trigger walkthrough](h06_trigger_io_schematic_build_guide.md#step-4--options-not-on-revision-001)).

## 6. Possible extensions

- a learned tag detector for frames with motion blur
- a mode for retroreflective markers, without a change of the HAT
- bundle adjustment on recorded sessions to refine the camera calibration

## See also

- [`05` theory in plain words](../05_theory.md)
- [`h06` trigger cables](h06_trigger_cable_assembly.md)
- [`h06` synchronization](h06_synchronization.md)
- [`s03` camera pipeline](../software/s03_camera_pipeline.md)
- [`cv01` camera calibration](../calibration_validation/cv01_camera_calibration.md)

<!-- docs-reviewed: 2026-12-30 -->
