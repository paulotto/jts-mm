<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# h06 — Camera trigger cables (assembly)

This page shows how to build and test the two cables that carry the trigger pulse from the HAT to the
cameras, one per camera. Each pulse starts one exposure, so the time of every frame is known
([`h06` synchronization](h06_synchronization.md)). There are two kinds of cable. Choose first, then
build.

## 1. Choose the cable

The voltage that the camera needs at its trigger input decides. The HAT gives about 1.8 V.

| Your camera | Cable |
|---|---|
| Raspberry Pi Global Shutter Camera (1.8 V) | plain cable (§3) |
| InnoMaker IMX296 of the recordings (3.3 to 5 V) | cable with NPN switch (§4) |
| Camera for 3.3 to 5 V and a HAT reworked to 3.3 V | plain cable (§3) |

- For another camera look up the trigger voltage in its manual. [`h01`](h01_camera_subsystem.md) §3.1
  compares some modules. The camera must have the Sony IMX296 sensor and an external trigger input.
- The rework of the HAT (bridge `R57` and `R59`, remove `R58` and `R60`) is described in the
  [trigger sheet](h06_trigger_io_schematic_build_guide.md) Step 2b. Do it before you build cables.
- The input of the Raspberry Pi Global Shutter Camera is a pair of solder pads (XTR and GND), not
  pins. One resistor of that board must be removed first. See the section "Preparation" of the
  Raspberry Pi documentation of the camera.

> [!WARNING]
> Never connect a 1.8 V camera input to 3.3 V, neither from a reworked HAT nor through the cable with
> the NPN switch.

<picture>
<source media="(prefers-color-scheme: dark)" srcset="../media/assembly/wiring_trigger_dark.png">
<img src="../media/assembly/wiring_trigger.png" alt="Wiring of a camera trigger cable from the 2-pin JST-SH plug at the HAT to the Trig+ and Trig- pins of the camera" width="100%">
</picture>

*Plain trigger cable (source: [`wiring_trigger.svg`](../media/assembly/wiring_trigger.svg), made by
[`scripts/media/wiring.py`](../../scripts/media/wiring.py)).*

<picture>
<source media="(prefers-color-scheme: dark)" srcset="../media/assembly/wiring_trigger_npn_dark.png">
<img src="../media/assembly/wiring_trigger_npn.png" alt="Alternative wiring of a camera trigger cable with an NPN switch: the HAT trigger drives the base of an NPN transistor through a resistor, the emitter goes to the HAT ground, a lead from the 3.3 V pin of the Raspberry Pi header goes to Trig+ and the collector to Trig- of the camera" width="100%">
</picture>

*Trigger cable with NPN switch, as built for the recordings (source:
[`wiring_trigger_npn.svg`](../media/assembly/wiring_trigger_npn.svg)).*

## 2. Parts and tools

Both cables need, per cable:

| Part | Product | Count |
|---|---|---|
| Wire | stranded, 28 AWG, two colours, long enough from the HAT to the camera plus some slack | 1 per colour |
| Plug for the HAT | JST SHR-02V-S-B housing (2 pins, 1.0 mm pitch) | 1 |
| Contacts for this plug | JST SSH-003T-P0.2-H | 2 |
| Sockets for the camera | 2.54 mm Dupont female contact, each in a 1-pin housing | 2 |
| Heat-shrink tube, labels | | |

The cable with the NPN switch needs in addition, per cable:

| Part | Product | Count |
|---|---|---|
| NPN transistor `Q1` | any small-signal type, for example 2N3904, BC547B or MMBT3904 | 1 |
| Resistor `R1` | 470 Ω, 1/4 W (330 Ω to 1 kΩ work) | 1 |
| 3.3 V lead | 28 AWG wire with one Dupont female contact in a 1-pin housing | 1 |
| Heat-shrink sleeve | wide enough for `Q1` and `R1` | 1 |

**Tools.** Wire stripper, crimp tools for JST-SH and Dupont contacts, a multimeter, and for the NPN
cable a soldering iron and a multimeter with diode test.

## 3. Build the plain cable

1. **Cut** one wire of each colour. One colour is the trigger, the other the ground.
2. **Twist** the two wires together, two to three turns per centimetre. Leave 2 to 3 cm free at both
   ends.
3. **Crimp** a JST contact on each wire at the HAT end.
4. **Push** the trigger wire into position 1 and the ground wire into position 2 of the JST housing.
   Pin 1 of the connector is marked on the board. Compare before you plug in.
5. **Crimp** a Dupont contact on each wire at the camera end and push each into its own housing.
6. **Label** the trigger socket `T+` and the ground socket `T−`. Label both ends of the cable `TRIG 1`
   or `TRIG 2`. Both outputs carry the same pulse, so either cable fits either camera.
7. **Check** with the multimeter. Pin 1 is connected to `T+`, pin 2 to `T−`, and there is no
   connection between the two wires.

Continue with [Connecting and testing](#connecting-and-testing).

## 4. Build the cable with the NPN switch

The transistor sits close to the HAT plug and switches the 3.3 V of the Raspberry Pi header:

![Schematic of the trigger cable with the NPN switch and, for reference, the trigger input inside the InnoMaker camera](../../hardware/trigger_cable/trigger_cable.png)

*Left: the cable. Right: the trigger input inside the InnoMaker camera, for reference. KiCad source and
PDF are in [`hardware/trigger_cable/`](../../hardware/trigger_cable/README.md).*

The transistor has three legs, base (B), emitter (E) and collector (C). Their order differs between
types. With the flat side towards you and the legs down it is E-B-C on the 2N3904 and C-B-E on the
BC547B. Check the data sheet of yours.

1. **Cut** two long wires, `T+` and `T−`, from the HAT to the camera, and three short ones, for the
   trigger, the ground and the 3.3 V lead.
2. **Twist** the two long wires together, two to three turns per centimetre. Leave 2 to 3 cm free at
   both ends.
3. **Crimp** a JST contact on the short trigger wire and on the short ground wire. Push the trigger wire
   into position 1 and the ground wire into position 2 of the JST housing.
4. **Slide** the pieces of heat-shrink tube onto the wires before you solder.
5. **Solder** the trigger wire to one end of `R1` and the other end of `R1` to the base of `Q1`.
6. **Solder** the ground wire to the emitter.
7. **Solder** the long `T−` wire to the collector.
8. **Solder** the long `T+` wire to the 3.3 V lead. It does not touch the transistor.
9. **Check** with the diode test of the multimeter, red probe on the base. Base to emitter and base to
   collector each show about 0.6 V. With the probes swapped nothing is shown.
10. **Insulate** each joint and shrink the wide sleeve over `Q1` and `R1`.
11. **Crimp** Dupont contacts on the free ends of `T+`, `T−` and the 3.3 V lead and push each into its
    own housing.
12. **Label** the sockets `T+` and `T−`, and the lead `3V3 pin 1` for cable 1 or `3V3 pin 17` for
    cable 2. Label the cables `TRIG 1` and `TRIG 2`.

## Connecting and testing

You need the HAT with firmware ([`h08`](h08_rp2350_flashing.md)), the recorder on the Raspberry Pi
([`h00`](h00_build_guide.md) §3) and, for the test recording, both IMUs connected
([`h00`](h00_build_guide.md) §8). An oscilloscope is helpful, not required.

1. **Switch off** the Raspberry Pi.
2. **Plug** the JST plugs into `J_TRIG_CSI1` and `J_TRIG_CSI2`. They fit only one way round.
3. **NPN cable only.** Push the 3.3 V socket of cable 1 onto pin 1 of the Raspberry Pi header and the
   one of cable 2 onto pin 17. The HAT covers the header, so you reach the pins only on a stacking
   extension below the HAT ([`h00`](h00_build_guide.md) §3).
4. **Push** `T+` onto Trig+ of the camera and `T−` onto Trig−.
5. **Switch on** and turn on the trigger mode of the camera driver. Repeat this after every boot.

   ```bash
   echo 1 | sudo tee /sys/module/imx296/parameters/trigger_mode
   ```

6. **Run** `jtsmm doctor`. It must not report an error for `trigger_mode`.
7. **Record** 10 s and check the session folder that the command prints:

   ```bash
   jtsmm record --duration 10 --no-optical-track --no-use-experiment-plan --no-emg-check
   jtsmm integrity check <session_dir>
   ```

It works when both cameras show one frame per pulse, 40 per second. If not:

| What you see | Cause and remedy |
|--------------|------------------|
| No frames from one camera | `T+` and `T−` swapped. Nothing is damaged, swap them |
| No frames from a 3.3 to 5 V camera | plain cable at 1.8 V, or the 3.3 V lead is not on pin 1 or 17 |
| No frames at all | trigger mode off, or no pulses. Run `jtsmm trigger` and check `TP_TRIG1` with an oscilloscope ([trigger sheet](h06_trigger_io_schematic_build_guide.md) Step 2c) |
| `TP_CSI1` or `TP_CSI2` shows 1.1 V instead of 1.8 V | normal with the NPN cable |
| Rate does not match | set `mcu.trigger.rate_hz` and `expect_rate_hz` of both cameras to the same value |

More help is in [`op03`](../operations/op03_troubleshooting.md#4-camera-issues). The complete list for
the first capture is the
[IMX296 trigger checklist](../../firmware/jtsmm/README.md#imx296-trigger-checklist).

**Without a stacking extension** you can take 3.3 V from the test pad `TP_3V3D1` with a soldered wire
(not tried), or rework the HAT outputs to 3.3 V and use plain cables.

## How it works

**Why the InnoMaker camera needs a switch.** Its trigger input is an optocoupler. That is an LED next
to a light-sensitive transistor, which passes the signal on as light and so keeps camera and HAT
electrically apart. The LED needs about 10 mA. The 1.8 V output of the HAT gives less than 1 mA. The
transistor in the cable solves this. The small current of the HAT switches the larger current from the
3.3 V pin.

**The pulse is not inverted.** The camera exposes while the trigger is low, as the Raspberry Pi camera
does:

| HAT output | `Q1` | LED in the camera | Camera |
|------------|------|-------------------|--------|
| high | on | lit | waits |
| low | off | dark | exposes |

So the setting `polarity: imx296_fast` is the same for both cables. The optocoupler adds a short,
constant delay ([`h06`](h06_synchronization.md) §3.2).

**The value of `R1`.** For the cable the divider of the HAT looks like 1.8 V behind about 820 Ω. The
base-emitter path takes about 0.7 V, and the rest drives the base current:

```text
base current  = (1.8 V − 0.7 V) / (820 Ω + 470 Ω) ≈ 0.85 mA
LED current   = (3.3 V − 1.2 V) / 200 Ω           ≈ 10 mA
```

The LED takes 1.2 V, and 200 Ω is the resistor in the camera. The LED current is about 12 times the
base current. A small-signal transistor amplifies more than that, so it is fully on. Both cameras
together draw about 20 mA from the 3.3 V of the Raspberry Pi.

**Why twisted wires.** The current returns in the second wire right next to the first. Their magnetic
fields cancel, so the sharp edges disturb the nearby sEMG cables less. A shield is not needed.

The camera data are from the InnoMaker CAM-IMX296 user manual, version 2.0.2.

## See also

- [`h06` synchronization](h06_synchronization.md) §3, timing and polarity
- [Trigger sheet](h06_trigger_io_schematic_build_guide.md), the circuit on the HAT
- [`hardware/trigger_cable/`](../../hardware/trigger_cable/README.md), KiCad schematic of the NPN cable
- [`h01` cameras](h01_camera_subsystem.md) §3.1.1, trigger pins of the camera modules
- [`h00` build guide](h00_build_guide.md#6-cameras) §6, the cameras in the whole build

<!-- docs-reviewed: 2026-12-30 -->
