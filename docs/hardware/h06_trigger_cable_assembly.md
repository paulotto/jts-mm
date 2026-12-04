<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# h06 — Camera trigger cables, as built

The HAT starts every camera exposure with a pulse on a trigger line, so all camera frames get a
time stamp on the HAT's master clock ([`h06_synchronization.md`](h06_synchronization.md)). Each
of the two cameras gets its own trigger cable from the HAT. This page describes the cables as
they were made for the recordings of both studies.

<picture>
<source media="(prefers-color-scheme: dark)" srcset="../media/assembly/wiring_trigger_dark.png">
<img src="../media/assembly/wiring_trigger.png" alt="Wiring of a camera trigger cable from the 2-pin JST-SH plug at the HAT to the Trig+ and Trig- pins of the camera" width="100%">
</picture>

*Wiring of a trigger cable (source: [`wiring_trigger.svg`](../media/assembly/wiring_trigger.svg), made by [`scripts/media/wiring.py`](../../scripts/media/wiring.py)).*

## Cameras

Any global-shutter camera module with the Sony IMX296 sensor (1456 × 1088 pixels) and an
external trigger input works; the recorder uses the `imx296` driver of Raspberry Pi OS. The
recordings used two **InnoMaker IMX296** modules (about 88 EUR the pair) with 6 mm CS-mount
lenses. This module has the trigger input on two header pins labelled **Trig+** (trigger input,
1.8 V logic) and **Trig−** (its ground), so the Dupont sockets below plug straight on. Other
modules name them XTR+ / XTR− and work the same way. On the Raspberry Pi Global Shutter
Camera the trigger input is a pair of solder pads (**XTR** and **GND**) instead of pins, and
that board needs a resistor removed before it accepts an external trigger (the "Preparation"
section of the Raspberry Pi documentation of that camera).
[`h01_camera_subsystem.md`](h01_camera_subsystem.md) §3.1 compares the modules.

## Parts

For two cameras. Make each cable long enough to reach the camera from the HAT with some slack.

| Part | Product | Count |
|---|---|---|
| Wire | stranded, 28 AWG, two colours (one for the trigger, one for ground) | 2 pieces per cable |
| HAT plug | JST **SHR-02V-S-B** housing (2 positions, 1.0 mm pitch) with two **SSH-003T-P0.2-H** crimp contacts | 1 per cable |
| Camera plug | 2.54 mm Dupont female crimp contacts, each in a 1-pin housing | 2 per cable |
| Heat-shrink tube and labels | | |

## Why the cables are built this way

- **Trigger level.** The camera's trigger input takes 1.8 V logic. The HAT drives the line
  from a 3.3 V buffer through a resistor divider (1.5 kΩ in series, 1.8 kΩ to ground), so pin 1
  of each connector carries about 1.8 V high. No level shifting is needed in the cable.
- **Twisted pair with its own ground.** The pulse returns through the second wire to the
  HAT's digital ground (`DGND`) instead of through the CSI ribbon or the lab bench. Twisting
  the two wires keeps the loop small, so the steep edges couple less into the sEMG cables
  next to them.
- **No shield.** The trigger is a slow, strong digital signal (40 pulses per second in the
  recordings; the low phase of each pulse is the exposure, 12 ms in the template
  configuration), and the twisted pair is enough over the length to the cameras.

## Assembly

1. **Cut** two wires of each colour to the distance from the HAT to the camera plus some slack
   for moving the camera stand.
2. **Twist** each pair of a trigger and a ground wire together, about two to three turns per
   centimetre, leaving 2 to 3 cm untwisted at both ends.
3. **HAT end.** Crimp an SSH contact on each wire and push the trigger wire into **position 1**
   and the ground wire into **position 2** of the SHR-02V-S-B housing. Pin 1 of `J_TRIG_CSI1` / `J_TRIG_CSI2` is the end
   marked on the board's silkscreen; compare before plugging in.
4. **Camera end.** Crimp a Dupont contact on each wire and push each into a 1-pin housing.
   Label the trigger socket `T+` and the ground socket `T−`.
5. **Labels.** Label both ends of each cable, for example `TRIG 1` and `TRIG 2`. Both
   connectors carry the same pulse, so it does not matter which camera gets which, but a label
   helps to find a broken cable.
6. **Check with a multimeter:** each socket has continuity to its own contact of the JST plug,
   and the two wires have none between them.

## Connecting and testing

With the Raspberry Pi switched off:

1. Plug the JST housings into `J_TRIG_CSI1` and `J_TRIG_CSI2` on the HAT (keyed, one way round
   only).
2. Push `T+` onto the camera's **Trig+** pin and `T−` onto **Trig−**. Swapped, the camera never
   sees a pulse and delivers no frames in trigger mode; nothing is damaged.
3. Switch on and follow the [IMX296 trigger checklist](../../firmware/jtsmm/README.md#imx296-trigger-checklist):
   enable the trigger mode of the camera driver, set the same rate on the HAT and in the camera
   configuration, and check the pulses on the test pad `TP_TRIG_PIO1` (or `TP_TRIG1`) with an
   oscilloscope if frames are missing.
4. `jtsmm doctor` and a short test recording then show one camera frame per trigger pulse on
   both cameras ([`op01_setup_checklist.md`](../operations/op01_setup_checklist.md)).

## See also

- [`h06_synchronization.md`](h06_synchronization.md) §3: the trigger timing, the polarity and
  the idle level of the line.
- [`h06_trigger_io_schematic_build_guide.md`](h06_trigger_io_schematic_build_guide.md): the
  trigger circuit on the HAT.
- [`hardware/README.md`](../../hardware/README.md#how-to-build): the order of all build steps.
