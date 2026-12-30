<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# h04 — IMU cables (assembly)

Each of the two IMUs (BNO085 on an Adafruit 4754 breakout, one on the jaw array and one on the
head array) is connected to the HAT by its own shielded cable. The cable carries the I²C bus,
the interrupt and reset lines and the 3.3 V supply. This page describes the cables as they were
made for the recordings of both studies. The IMU itself is described in
[`h04_imu_subsystem.md`](h04_imu_subsystem.md).

<picture>
<source media="(prefers-color-scheme: dark)" srcset="../media/assembly/wiring_imu_dark.png">
<img src="../media/assembly/wiring_imu.png" alt="Wiring of an IMU cable from the 7-pin JST-SH plug at the HAT to the pads of the BNO085 breakout" width="100%">
</picture>

*Wiring of an IMU cable (source: [`wiring_imu.svg`](../media/assembly/wiring_imu.svg), made by [`scripts/media/wiring.py`](../../scripts/media/wiring.py)).*

## Parts

For two IMUs. The recordings used 1 m for the jaw-array IMU and 1.5 m for the head-array IMU.

| Part | Product as used | Count | Bill of materials |
|---|---|---|---|
| IMU breakout | **Adafruit 4754** (BNO085) | 2 | `I-01` |
| Cable | **LAPP UNITRONIC LiYCY (TP) 3 × 2 × 0.14 mm²** (MPN 0035141): three twisted pairs, overall copper braid shield, grey PVC jacket | 2 cables | `I-02` |
| HAT plug | JST **SHR-07V-S-B** housing (7 positions, 1.0 mm pitch) with seven **SSH-003T-P0.2-H** crimp contacts | 1 per cable | `I-03` |
| Heat-shrink tube and labels | | | `L-06` |

JST specifies the SSH contacts for 28 to 32 AWG. The 0.14 mm² wires of the LAPP cable (about
26 AWG) are slightly thicker; for the recordings they were crimped directly and held. Check
every crimp by pulling gently, or use pre-crimped JST-SH leads soldered to the cable wires and
insulated with heat-shrink. A crimp tool for JST SH contacts is needed either way.

## Pinout

The three 7-pin connectors on the HAT are the same: `J_IMU_MTA1` for the jaw array (mandible
IMU), `J_IMU_CRA1` for the head array (cranial IMU) and `J_IMU_DP1`, the free one (meant for an
optional IMU on the pointer; the recordings used its pin 7 for the shield wire of the sEMG
cables, [`h03_emg_cable_assembly.md`](h03_emg_cable_assembly.md)).

| HAT pin | Signal | Pair in the cable | Breakout pad |
|---|---|---|---|
| 1 | +3.3 V supply (`+3V3D`) | 1 | **VIN** |
| 2 | ground (`DGND`) | 1 | **GND** |
| 3 | I²C data (SDA) | 2 | **SDA** |
| 4 | I²C clock (SCL) | 2 | **SCL** |
| 5 | interrupt (INT, from the IMU) | 3 | **INT** |
| 6 | reset (nRST, to the IMU, shared by all IMUs) | 3 | **RST** |
| 7 | shield (`AGND`) | braid | not connected |

Pin 1 of each HAT socket is the end marked on the board's silkscreen; compare the housing with the socket before you crimp the last contact. The other pads of the breakout stay
free; it starts in I²C mode by default.

## Why the cables are built this way

- **Twisted pairs.** Each signal runs together with its partner, which keeps the loops small:
  the supply with its ground, the two I²C lines, and the interrupt with the reset line.
- **Shield on analog ground, at the HAT only.** The braid catches interference before it
  reaches the wires. It is connected at one end only, to `AGND` through pin 7, so no ground
  loop forms along the cable. It is not connected to pin 2: pin 2 carries the supply current of
  the IMU on the digital ground, and the shield current should not share that path
  ([`h07_power_grounding_safety.md`](h07_power_grounding_safety.md) §2.3).
- **Soldered at the IMU.** A connector at the breakout would add mass to the jaw array. The
  wires are soldered to the pads, and the cable is fixed to the array so a pull on the cable
  does not reach the solder joints.

## Assembly

1. **Cut** the cable to the distance from the array, over the shoulder, to the HAT, plus some
   slack for head movement. Slide the heat-shrink pieces on.
2. **IMU end.** Remove about 3 cm of jacket. Cut the braid back to the jacket and cover the end
   with heat-shrink, so the braid cannot touch a pad or a wire. Strip the six wires by 2 mm,
   tin them and solder them to the pads of the breakout as in the pinout table.
3. **HAT end.** Remove about 2 cm of jacket. Twist the braid into one strand (or solder a short
   thin wire to it) and insulate it with heat-shrink up to its end. Crimp a contact on each of
   the six wires and on the braid strand, and push them into the housing in the order of the
   pinout table, the braid in **position 7**.
4. **Labels.** Label both ends `MTA` (jaw array) or `CRA` (head array).
5. **Check with a multimeter:** each breakout pad has continuity to its own contact of the
   plug and to no other; the braid (pin 7) has no continuity to any wire, in particular not to
   pin 2 (ground).
6. **Mount** the breakout in the IMU seat of its array with two cable ties, each through the two
   mounting holes along one edge of the board and the holes drilled in the seat behind them
   ([`h00_build_guide.md`](h00_build_guide.md) §7). Fix the cable to the array close to the
   breakout, so a pull does not reach the solder joints.

## Connecting and testing

With the Raspberry Pi switched off, plug the jaw-array cable into `J_IMU_MTA1` and the
head-array cable into `J_IMU_CRA1`. The housings are keyed. Then switch on and run
`jtsmm doctor --mcu-selftest` and `jtsmm doctor imu-rates`: the second streams both IMUs for
10 s and compares the rates of their reports with the configured ones. With the 390 Hz
orientation rate of the template, the BNO085 delivers fewer reports (the delivered rate of the
recordings is in [`an04`](../analysis/an04_imu_processing.md#1-what-was-recorded) §1), which the
tool reports as about 9 to 10 % low ([`h05`](h05_microcontroller_firmware.md) §12.1). A missing or miswired IMU
delivers no data. The firmware's bench command `imu_status` gives the details of each IMU
([`firmware/jtsmm/README.md`](../../firmware/jtsmm/README.md),
[`op03_troubleshooting.md`](../operations/op03_troubleshooting.md)).

## Other ways to build it

- **Connector at the breakout.** A 7-pin JST-GH plug (GHR-07V-S) on a small adapter board
  soldered to the breakout makes the IMU removable. Leave pin 7 unconnected on the adapter, so
  the shield stays connected at the HAT end only.
- **SPI.** The BNO085 also supports SPI. It needs eight signals plus the shield, so a 9-pin
  cable and connector; the HAT does not provide it.

## See also

- [`h04_imu_subsystem.md`](h04_imu_subsystem.md): the IMU, its mounting on the arrays, the
  I²C bus and the time stamps.
- [`h06_trigger_cable_assembly.md`](h06_trigger_cable_assembly.md) and
  [`h03_emg_cable_assembly.md`](h03_emg_cable_assembly.md): the other cables.
- [`hardware/README.md`](../../hardware/README.md#how-to-build): the order of all build steps.

<!-- docs-reviewed: 2026-12-17 -->
