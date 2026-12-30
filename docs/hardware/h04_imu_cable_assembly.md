<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# h04 — IMU cables (assembly)

Each of the two IMUs connects to the HAT through its own shielded cable. The cable carries the I²C
bus, the interrupt and reset lines and the 3.3 V supply. This page shows how to build and test
these cables, as made for the recordings of both studies.

<picture>
<source media="(prefers-color-scheme: dark)" srcset="../media/assembly/wiring_imu_dark.png">
<img src="../media/assembly/wiring_imu.png" alt="Wiring of an IMU cable from the 7-pin JST-SH plug at the HAT to the pads of the BNO085 breakout" width="100%">
</picture>

*Wiring of an IMU cable (drawing: [`wiring_imu.svg`](../media/assembly/wiring_imu.svg)).*

## What you need

| Part | Product as used | Count | Bill of materials |
|---|---|---|---|
| IMU breakout | Adafruit 4754 (BNO085) | 2 | `I-01` |
| Cable | LAPP UNITRONIC LiYCY (TP) 3 × 2 × 0.14 mm² (MPN 0035141), three twisted pairs, copper braid | 1 m for the jaw IMU, 1.5 m for the head IMU | `I-02` |
| HAT plug | JST SHR-07V-S-B housing with seven SSH-003T-P0.2-H crimp contacts | 1 per cable | `I-03` |
| Heat-shrink tube and labels | | | `L-06` |
| Cable ties | | 2 per IMU | |

**Tools:** soldering iron and solder, wire stripper, crimp tool for JST SH contacts, multimeter,
heat source for the heat-shrink. The printed arrays need the drilled holes of
[`h00`](h00_build_guide.md) §7.

> [!TIP]
> JST specifies the contacts for 28 to 32 AWG, and the wires of this cable are slightly thicker
> (about 26 AWG). For the recordings they were crimped directly and held. Pre-crimped JST-SH leads,
> soldered to the cable wires and insulated with heat-shrink, are the alternative.

## Pinout

| HAT pin | Signal | Pair in the cable | Breakout pad |
|---|---|---|---|
| 1 | +3.3 V supply (`+3V3D`) | 1 | VIN |
| 2 | ground (`DGND`) | 1 | GND |
| 3 | I²C data (SDA) | 2 | SDA |
| 4 | I²C clock (SCL) | 2 | SCL |
| 5 | interrupt (INT, from the IMU) | 3 | INT |
| 6 | reset (nRST, to the IMU) | 3 | RST |
| 7 | shield (`AGND`) | braid | not connected |

The silkscreen of the board marks pin 1 of each HAT socket. The other pads of the breakout stay
free.

**Why this order.** Each signal runs twisted with its partner, which keeps the current loops small
and the pickup of interference low. The braid catches interference before it reaches the wires.

> [!NOTE]
> Connect the shield at the HAT only, on pin 7. A shield connected at both ends forms a ground
> loop. On pin 2 its current would share the supply return of the IMU
> ([`h07`](h07_power_grounding_safety.md) §2.3).

## Assembly

Do these steps once for each cable.

1. **Cut the cable** to the distance from the array, over the shoulder, to the HAT, plus some slack
   for head movement.
2. **Slide the heat-shrink pieces** onto the cable.
3. **Strip the IMU end.** Remove about 3 cm of jacket.
4. **Cut the braid** back to the jacket at this end and cover the edge with heat-shrink. The braid
   must not touch a pad or a wire.
5. **Prepare the six wires.** Strip them by 2 mm and tin them.
6. **Solder the wires** to the pads of the breakout, in the order of the pinout table.
7. **Strip the HAT end.** Remove about 2 cm of jacket.
8. **Make the shield wire.** Twist the braid into one strand, or solder a short thin wire to it.
   Insulate it with heat-shrink up to its end.
9. **Crimp a contact** on each of the six wires and on the shield wire. Pull gently on each one. It
   must not move.
10. **Compare the housing with the HAT socket** and find pin 1.
11. **Push the contacts** into the housing in the order of the pinout table, the shield wire in
    position 7. Each contact must hold when you pull gently.
12. **Label** both ends `MTA` (jaw array) or `CRA` (head array).

## Check before you plug it in

Use the continuity test of the multimeter.

| Measure | Expected |
|---|---|
| Each breakout pad to its own contact of the plug | continuity |
| Each breakout pad to every other contact | no continuity |
| Pin 7 (braid) to every wire, in particular pin 2 | no continuity |

If a value is wrong, look for a solder bridge at the breakout, a loose strand of the braid or two
swapped contacts in the housing.

## Mount the IMU

1. **Place the breakout** in the IMU seat of its array.
2. **Fix it with two cable ties.** Each tie goes through the two mounting holes along one edge of the
   board and the holes drilled in the seat behind them.
3. **Fix the cable** to the array close to the breakout, so a pull does not reach the solder joints.

An animation and photos are in [`h00`](h00_build_guide.md) §8.

## Connect and test

The HAT needs its firmware and the recorder software for this test
([`h00`](h00_build_guide.md) §3 and §4).

1. Switch the Raspberry Pi off.
2. Plug the jaw-array cable into `J_IMU_MTA1` and the head-array cable into `J_IMU_CRA1`. The
   housings are keyed and fit in one direction only.
3. Switch the Raspberry Pi on.
4. Run the self-test. The first line switches the trigger mode of the cameras on, which the test also
   checks. No line may start with `error:`.

   ```bash
   echo 1 | sudo tee /sys/module/imx296/parameters/trigger_mode
   jtsmm doctor --mcu-selftest
   ```

5. Measure the report rates. The command streams both IMUs for 10 s and must receive reports from
   both.

   ```bash
   jtsmm doctor imu-rates
   ```

With the 390 Hz of the template, the orientation rate shows as about 9 to 10 % low, and the command ends
with `case: FAIL`. This is normal for the BNO085. The wiring is fine when both IMUs show a rate (`meas`),
the only notes are `rate off by`, and `drop%` is below 0.5 ([`h05`](h05_microcontroller_firmware.md) §12.1).

| Problem | What to do |
|---|---|
| No data from one IMU | check supply, SDA and SCL with the continuity table above, then the solder joints |
| No data from the head IMU only | check its cable, then the mux `U_MUX1` on the HAT, which only this IMU uses ([`h04`](h04_imu_subsystem.md) §9) |
| Data freezes or errors on the bus | check pin 7 to the braid and the cable length ([`op03`](../operations/op03_troubleshooting.md#3-imu-issues)) |

The firmware command `imu_status` shows the details of each IMU
([`firmware/jtsmm/README.md`](../../firmware/jtsmm/README.md)).

## Other way to build it

A 7-pin JST-GH plug (GHR-07V-S) on a small adapter board soldered to the breakout makes the IMU
removable, but it adds mass to the jaw array. Leave pin 7 unconnected on the adapter, so the shield
stays connected at the HAT end only.

## See also

- [`h04` design note](h04_imu_subsystem.md): the IMU, its mounting and its time stamps
- [`h03` cables](h03_emg_cable_assembly.md) and [`h06` cables](h06_trigger_cable_assembly.md): the other cables
- [`h00` build guide](h00_build_guide.md): the order of all build steps

<!-- docs-reviewed: 2026-12-30 -->
