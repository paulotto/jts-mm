<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# h06 — Camera trigger cables (assembly)

The HAT starts every camera exposure with a pulse on a trigger line, so all camera frames get a
time stamp on the HAT's master clock ([`h06_synchronization.md`](h06_synchronization.md)). Each
of the two cameras gets its own trigger cable from the HAT. Which cable a camera needs depends on
the voltage its trigger input takes. The HAT (board revision 0.0.1) gives about 1.8 V, the level
of the Raspberry Pi Global Shutter Camera. The InnoMaker cameras of the recordings need 3.3 to
5 V, so their cables got a small NPN switch (alternative below). This page describes both
cables.

| Camera trigger input | HAT trigger output | Cable |
|---|---|---|
| 1.8 V logic (Raspberry Pi Global Shutter Camera) | as built, about 1.8 V | plain twisted pair (first sketch) |
| 3.3 to 5 V (InnoMaker IMX296, optocoupler input) | as built, about 1.8 V | twisted pair with NPN switch (second sketch; used in the recordings) |
| 3.3 to 5 V | reworked to 3.3 V (`R57` / `R59` bridged, `R58` / `R60` removed) | plain twisted pair (first sketch) |

So either rework the HAT before you build the cables, or build the cables with the NPN switch.
The next board revision gets a jumper per output to choose 1.8 V or 3.3 V
([`IMPROVEMENTS.md`](../../IMPROVEMENTS.md)).

<picture>
<source media="(prefers-color-scheme: dark)" srcset="../media/assembly/wiring_trigger_dark.png">
<img src="../media/assembly/wiring_trigger.png" alt="Wiring of a camera trigger cable from the 2-pin JST-SH plug at the HAT to the Trig+ and Trig- pins of the camera" width="100%">
</picture>

*Wiring of a plain trigger cable, for a camera with a 1.8 V trigger input or a HAT reworked to
3.3 V (source: [`wiring_trigger.svg`](../media/assembly/wiring_trigger.svg), made by
[`scripts/media/wiring.py`](../../scripts/media/wiring.py)).*

<picture>
<source media="(prefers-color-scheme: dark)" srcset="../media/assembly/wiring_trigger_npn_dark.png">
<img src="../media/assembly/wiring_trigger_npn.png" alt="Alternative wiring of a camera trigger cable with an NPN switch: the HAT trigger drives the base of an NPN transistor through a resistor, the emitter goes to the HAT ground, a lead from the 3.3 V pin of the Raspberry Pi header goes to Trig+ and the collector to Trig- of the camera" width="100%">
</picture>

*Alternative: trigger cable with NPN switch, as built for the InnoMaker cameras of the
recordings (source: [`wiring_trigger_npn.svg`](../media/assembly/wiring_trigger_npn.svg), made
by [`scripts/media/wiring.py`](../../scripts/media/wiring.py); schematic in
[`hardware/trigger_cable/`](../../hardware/trigger_cable/README.md)).*

![Schematic of the trigger cable with the NPN switch and, for reference, the trigger input inside the InnoMaker camera](../../hardware/trigger_cable/trigger_cable.png)

*Schematic of the cable with the NPN switch (left) and the trigger input on the camera board
as its manual draws it (right, not part of the cable). KiCad source and PDF:
[`hardware/trigger_cable/`](../../hardware/trigger_cable/README.md).*

## Cameras

Any global-shutter camera module with the Sony IMX296 sensor (1456 × 1088 pixels) and an
external trigger input works; the recorder uses the `imx296` driver of Raspberry Pi OS. The
recordings used two InnoMaker IMX296 modules (about 88 EUR the pair) with 6 mm CS-mount
lenses. This module has the trigger input on two header pins (`J3`) labelled Trig+ and
**Trig−**, so the Dupont sockets below plug straight on. Its manual (CAM-IMX296 user manual, version 2.0.2)
gives Trig+ as a "3.3V-5.0V External Trigger Input" and Trig− as the external ground. The input
is isolated: Trig+ feeds the LED of an optocoupler through 200 Ω on the camera board, and the
optocoupler's transistor pulls the sensor's trigger pin up to its 1.8 V supply, with a 10 kΩ
pull-down. The current through that LED switches the camera. About 10 mA flow at 3.3 V. The
HAT's 1.8 V divider output drives less than 1 mA through it, too little for a reliable
trigger. With the LED dark the sensor exposes, so the camera does not invert the trigger
(exposure on the low phase, as on the Raspberry Pi Global Shutter Camera).

Other modules name the pins XTR+ / XTR−; check their trigger level before building the
cables. On the Raspberry Pi Global Shutter Camera the trigger input is a pair of solder pads
(XTR and GND) instead of pins, takes 1.8 V logic directly at the sensor, and that board
needs a resistor removed before it accepts an external trigger (the "Preparation" section of the
Raspberry Pi documentation of that camera).
[`h01_camera_subsystem.md`](h01_camera_subsystem.md) §3.1 compares the modules.

## Parts

For two cameras. Make each cable long enough to reach the camera from the HAT with some slack.

| Part | Product | Count |
|---|---|---|
| Wire | stranded, 28 AWG, two colours (one for the trigger, one for ground) | 2 pieces per cable |
| HAT plug | JST SHR-02V-S-B housing (2 positions, 1.0 mm pitch) with two SSH-003T-P0.2-H crimp contacts | 1 per cable |
| Camera plug | 2.54 mm Dupont female crimp contacts, each in a 1-pin housing | 2 per cable |
| Heat-shrink tube and labels | | |

The cable with the NPN switch needs in addition, per cable:

| Part | Product | Count |
|---|---|---|
| NPN transistor `Q1` | any small-signal NPN, for example 2N3904 or BC547B (TO-92) or MMBT3904 (SOT-23). The pin order differs between them (2N3904 E-B-C, BC547B C-B-E, flat side facing you, leads down): check the data sheet | 1 |
| Base resistor `R1` | 470 Ω, 1/4 W (330 Ω to 1 kΩ work) | 1 |
| 3.3 V lead | 28 AWG wire with a 2.54 mm Dupont female crimp contact in a 1-pin housing for the Raspberry Pi header: pin 1 (3V3) for cable 1, pin 17 (3V3) for cable 2, reached on the stacking extension below the HAT (see Connecting) | 1 |
| Heat-shrink sleeve | over `Q1` and `R1` | 1 |

The values: the HAT's divider behaves like a 1.8 V source behind about 820 Ω, so `R1` = 470 Ω
gives about 0.8 mA of base current. The LED current of about 10 mA ((3.3 V − 1.2 V) / 200 Ω)
then flows with `Q1` fully switched on. The two cameras together draw about 20 mA from the
3.3 V rail of the Raspberry Pi.

## Why the cables are built this way

- **Trigger level.** The HAT drives the line from a 3.3 V buffer through a resistor divider
  (`R57` / `R59` 1.5 kΩ in series, `R58` / `R60` 1.8 kΩ to ground), so pin 1 of each connector
  carries about 1.8 V high. That is right for a camera with a 1.8 V input and needs no level
  shifting in the cable. A camera with a 3.3 to 5 V input needs the NPN switch or the reworked
  HAT (table above).
- **NPN switch.** `Q1` sits between the camera's trigger input and the HAT ground: the 3.3 V
  lead from the Raspberry Pi header goes to Trig+, Trig− goes to the collector, the emitter to
  pin 2 of the HAT plug, and the HAT trigger reaches the base through `R1`. Trigger high
  switches `Q1` on and lights the optocoupler (no exposure). Trigger low switches it off, and the
  camera exposes. The pulse is therefore not inverted, and the trigger configuration
  (`polarity: imx296_fast`) stays the same. The optocoupler adds a short switching delay. It
  is constant and part of the fixed offset between trigger and frame
  ([`h06_synchronization.md`](h06_synchronization.md) §3.3).
- **Twisted pair with its own ground.** The pulse returns through the second wire to the
  HAT's digital ground (`DGND`) instead of through the CSI ribbon or the lab bench. Twisting
  the two wires keeps the loop small, so the steep edges couple less into the sEMG cables
  next to them.
- **No shield.** The trigger is a slow, strong digital signal (40 pulses per second in the
  recordings; the low phase of each pulse is the exposure, 12 ms in the template
  configuration), and the twisted pair is enough over the length to the cameras.

## Assembly

The steps for the plain cable. For the cable with the NPN switch, also follow the extra steps
after them.

1. **Cut** two wires of each colour to the distance from the HAT to the camera plus some slack
   for moving the camera stand.
2. **Twist** each pair of a trigger and a ground wire together, about two to three turns per
   centimetre, leaving 2 to 3 cm untwisted at both ends.
3. **HAT end.** Crimp an SSH contact on each wire and push the trigger wire into position 1
   and the ground wire into position 2 of the SHR-02V-S-B housing. Pin 1 of `J_TRIG_CSI1` / `J_TRIG_CSI2` is the end
   marked on the board's silkscreen; compare before plugging in.
4. **Camera end.** Crimp a Dupont contact on each wire and push each into a 1-pin housing.
   Label the trigger socket `T+` and the ground socket `T−`.
5. **Labels.** Label both ends of each cable, for example `TRIG 1` and `TRIG 2`. Both
   connectors carry the same pulse, so it does not matter which camera gets which, but a label
   helps to find a broken cable.
6. **Check with a multimeter:** each socket has continuity to its own contact of the JST plug,
   and the two wires have none between them.

**Extra steps for the cable with the NPN switch** (schematic in
[`hardware/trigger_cable/`](../../hardware/trigger_cable/README.md)):

1. **Twisted pair.** Here the pair runs from the switch to the camera: one wire from the 3.3 V
   lead to `T+`, one from the collector of `Q1` to `T−`.
2. **Switch at the HAT end.** Close to the HAT plug, solder `R1` between the trigger wire
   from pin 1 and the base of `Q1`, the ground wire from pin 2 to the emitter, and the `T−`
   wire to the collector. Insulate each joint and cover `Q1` and `R1` with a heat-shrink sleeve.
3. **3.3 V lead.** Splice a wire with a 1-pin Dupont socket into the `T+` wire at the switch and
   label the socket `3V3 pin 1` (cable 1) or `3V3 pin 17` (cable 2).
4. **Check with a multimeter** (diode test): base to emitter and base to collector each show one
   diode drop (about 0.6 V) in the forward direction, and nothing in reverse.

## Connecting and testing

With the Raspberry Pi switched off:

1. Plug the JST housings into `J_TRIG_CSI1` and `J_TRIG_CSI2` on the HAT (keyed, one way round
   only). With the NPN switch, also push the 3.3 V sockets onto pin 1 (cable 1) and pin 17
   (cable 2) of the Raspberry Pi header (3V3). The HAT's socket `J1` covers the header, so
   these pins are reachable only on a stacking extension below the HAT. The recordings reached
   them through the 13.3 mm stacking extension that lifts the HAT above the M.2 HAT+
   ([`h00`](h00_build_guide.md) §3). Without an extension, take 3.3 V from the HAT's test pad
   `TP_3V3D1` with a soldered wire (not tried), or change the HAT outputs to 3.3 V and use plain
   cables ([trigger I/O walkthrough](h06_trigger_io_schematic_build_guide.md) Step 2b).
2. Push `T+` onto the camera's Trig+ pin and `T−` onto Trig−. Swapped, the camera never
   sees a pulse and delivers no frames in trigger mode; nothing is damaged.
3. Switch on and follow the [IMX296 trigger checklist](../../firmware/jtsmm/README.md#imx296-trigger-checklist):
   enable the trigger mode of the camera driver, set the same rate on the HAT and in the camera
   configuration, and check the pulses on the test pad `TP_TRIG_PIO1` (or `TP_TRIG1`) with an
   oscilloscope if frames are missing. With the NPN switch plugged in, `TP_CSI1` / `TP_CSI2`
   show about 1.1 V high instead of 1.8 V, because the base of `Q1` loads the divider. That is
   normal.
4. Run `jtsmm doctor` and a short test recording, then `jtsmm integrity check <session_dir>`.
   It compares the frames of each camera with the trigger pulses and fails when frames are
   missing, so both cameras show one frame per pulse
   ([`h00`](h00_build_guide.md#6-cameras) §6,
   [`op01_setup_checklist.md`](../operations/op01_setup_checklist.md)).

## See also

- [`h06_synchronization.md`](h06_synchronization.md) §3: the trigger timing, the polarity and
  the idle level of the line.
- [`h06_trigger_io_schematic_build_guide.md`](h06_trigger_io_schematic_build_guide.md): the
  trigger circuit on the HAT.
- [`hardware/trigger_cable/`](../../hardware/trigger_cable/README.md): KiCad schematic of the
  cable with the NPN switch.
- [`h01_camera_subsystem.md`](h01_camera_subsystem.md) §3.1.1: the trigger pins of the IMX296
  modules.
- [`hardware/README.md`](../../hardware/README.md#how-to-build): the order of all build steps.

<!-- docs-reviewed: 2026-12-17 -->
