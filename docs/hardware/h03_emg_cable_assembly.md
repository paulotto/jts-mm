<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# h03 — sEMG cables (assembly)

These cables connect the electrodes on the skin to the HAT. This page shows how to make them by hand, as
for the recordings of both studies. You make three kinds.

| Cable | Count | From | To |
|---|---|---|---|
| Shielded 2-channel cable | 3 (right face, left face, chin) | four electrode snaps each | `J_EMG_P1` and `J_EMG_N1` |
| Lead of the bias electrode (DRL) | 1 | one snap on the forehead | `J_EMG_DRL1` |
| Shield wire | 1 | the shields of the three cables | analog ground, pin 7 of `J_IMU_DP1` |

<picture>
<source media="(prefers-color-scheme: dark)" srcset="../media/assembly/wiring_emg_dark.png">
<img src="../media/assembly/wiring_emg.png" alt="Wiring of the three sEMG cables, the DRL lead and the shield wire from the HAT pins to the electrode snaps" width="100%">
</picture>

*Wiring of the sEMG cables (drawing: [`wiring_emg.svg`](../media/assembly/wiring_emg.svg)).*

## Parts

For one system. The codes are those of the [bill of materials](../../hardware/bom/bom.yaml).

| Part | Product as used | Count | Code |
|---|---|---|---|
| Shielded cable | Belden 8723, two twisted pairs of 22 AWG, each with foil shield and drain wire | 3 × 1.5 m | `E-LEAD` |
| DRL lead | HELU SiF 0.25 mm² (MPN 23205), silicone, unshielded | 1.5 m | `E-DRL` |
| Electrode snaps | 3.5 mm, cut from TENS/EMS lead cables (axion, 4 packs) | 13 | `E-SNAP` |
| Dupont sockets | 2.54 mm female crimp contact with 1-pin housing | 13 | `L-03` |
| Shield-wire plug | JST SHR-07V-S-B housing with one SSH-003T-P0.2-H contact | 1 | `I-03` |
| Shield wire | thin stranded wire, 28 AWG (the contact takes 28 to 32 AWG) | 1 short piece | `L-03` |
| Heat-shrink tube, labels | | | `L-06` |
| Electrodes | Ambu BlueSensor P-00-S, Ag/AgCl with snap, single use | 13 per session | `E-01` |

Each axion pack has two cables with two snaps each. Any other snap that fits the electrode stud works.

**Tools:** soldering iron and solder, wire stripper, side cutter, crimp tools for Dupont and JST-SH
contacts, heat source for the heat-shrink, multimeter.

## Which cable carries which channel

Muscles that lie close together share a cable, and no cable crosses the face. The sides are those of the
participant ([montage](../analysis/an03_emg_processing.md#1-montage)).

| Cable | Pair | Channel | Muscle | Pin on both headers |
|---|---|---|---|---|
| right face | 1 | CH1 | masseter, right | 1 |
| right face | 2 | CH2 | anterior temporalis, right | 2 |
| chin | 1 | CH3 | anterior digastric, right | 3 |
| chin | 2 | CH4 | anterior digastric, left | 4 |
| left face | 1 | CH5 | masseter, left | 5 |
| left face | 2 | CH6 | anterior temporalis, left | 6 |

The two wires of a pair go to the **same pin number**, one on `J_EMG_P1` and one on `J_EMG_N1`. Both
headers sit next to each other at the analog end of the HAT. Pin 1 is the square pad, and the names are
printed on the board.

**Which wire goes to which header?** It only sets the sign of the raw signal, and the analyses do not use
the sign. Choose one rule for all channels, for example the upper electrode on `J_EMG_P1`, and write it on
the labels. The rule of the recordings is not documented.

> [!NOTE]
> On board revision 0.0.1 the inputs of channels 2, 4 and 6 are swapped, so their raw signal has the
> opposite sign ([`h03`](h03_emg_frontend.md#2-channel-assignments) §2). You need not correct this in the
> cable.

## Why the cables are built this way

A cable picks up the electric field of the mains like an antenna. Four choices keep this small.

- **A twisted pair per channel.** Both wires pick up the same interference. The amplifier measures only
  their difference, so it cancels.
- **A shield, connected at one end.** The shield catches the field before it reaches the wires. Connected
  at both ends it would form a ground loop, which carries mains current along the cable
  ([`h07`](h07_power_grounding_safety.md) §2.3).
- **Short unshielded ends.** The last 5 to 10 cm have no shield, so the wires reach electrodes 20 to
  30 mm apart and stay flexible on the skin.
- **The shield wire on the free IMU connector.** The sEMG headers have no ground pin. Pin 7 of
  `J_IMU_DP1` is analog ground (`AGND`) and is not used otherwise.

## Assembly

Slide every piece of heat-shrink on **before** you solder.

<p>
<img src="../media/assembly/photo_emg_snap_end.webp" alt="Electrode end of the three sEMG cables: the grey jacket ends, the twisted pairs run on as black pigtails to the snaps, the joints are under heat-shrink, and white labels name the muscle and side; one snap holds an electrode" width="49%">
<img src="../media/assembly/photo_emg_hat_end.webp" alt="HAT end of the sEMG cables: the three cables end together under a black heat-shrink tube, the red, green and white signal wires go into black Dupont sockets, and the blue shield wire leaves the joint with a white 7-pin JST housing at its end" width="49%">
</p>

*Left, the electrode end (steps 2 to 6). Right, the HAT end with the blue shield wire (steps 7 to 11).*

**Cut**

1. Cut the three Belden cables and the DRL lead to length. They run from the face over the shoulder to the
   HAT. Measure on your set-up and add slack for head movement. Shorter cables pick up less interference.

**Electrode end, for each of the three cables**

2. Remove 5 to 10 cm of the outer jacket and separate the two pairs.
3. Unwrap the foil of each pair. Cut foil and drain wire off where the jacket ends.
4. Cover this end with heat-shrink. Foil and drain must not touch a wire, the skin or an electrode.
5. Cut the snaps from the TENS/EMS cables with a few centimetres of their lead. Strip the leads and the
   four Belden wires by a few millimetres.
6. Solder one snap to each wire and cover each joint with heat-shrink. Test the fit on an electrode. The
   snap clicks on and holds.

**HAT end, for each of the three cables**

7. Remove a few centimetres of jacket and foil. Keep the drain wires of both pairs and twist them
   together.
8. Crimp a Dupont contact to each of the four signal wires and push it into a 1-pin housing. It locks with
   a click. Soldering works as well.
9. Label each socket with channel and input, for example `1+` for `J_EMG_P1` and `1−` for `J_EMG_N1`. The
   multimeter shows which socket belongs to which snap. Label the cable near both ends with its muscles.

**Shield wire, once**

10. Solder the drain wires of all three cables to one short wire and cover the joint with heat-shrink.
11. Crimp a JST-SH contact to its other end and push it into **position 7** of the SHR-07V-S-B housing.

> [!WARNING]
> Leave positions 1 to 6 of this housing empty. On the HAT, pin 1 is the 3.3 V supply and pin 2 is
> digital ground.

**DRL lead, once**

12. Solder a snap to one end of the HELU wire and a Dupont socket to the other. Cover both joints with
    heat-shrink and label the lead `DRL`.

**Check with a multimeter before the first use**

| Measure | Expect |
|---|---|
| each snap to its own Dupont socket | continuity |
| each snap to every other socket | no continuity |
| each signal wire to the shield wire | no continuity |
| contact 7 of the JST plug to the drain wires of all three cables | continuity |
| electrode end | no bare foil or drain wire visible |

If a measurement is wrong, open the joint and solder it again. A short to the shield usually sits where the
foil was cut.

## Connecting to the HAT

1. **Switch the Raspberry Pi off.**
2. **Plug in the signal sockets**, `1+` to `6+` on `J_EMG_P1` and `1−` to `6−` on `J_EMG_N1`.
3. **Plug the DRL socket** onto `J_EMG_DRL1`.
4. **Plug the shield wire** into `J_IMU_DP1`. It is the last of the three IMU connectors in the row, after
   `J_IMU_MTA1` and `J_IMU_CRA1`. The plug fits only one way round.
5. **Check the shield** (optional). With the board switched off, the shield wire has continuity to the test
   pad `TP_AGND1` below the ADS1299.

<p>
<img src="../media/assembly/photo_emg_sockets.webp" alt="Close-up of the analog end of the HAT: two rows of six Dupont sockets on the sEMG headers next to the ADS1299, the white DRL lead with its socket on the pin above them, and the shielded cables entering under black heat-shrink" width="49%">
<img src="../media/assembly/photo_emg_hat_side.webp" alt="The HAT on the Raspberry Pi seen from its analog end, with the sEMG sockets, the white DRL lead and the blue shield wire running to the third of the three white IMU connectors" width="49%">
</p>

*Plugged in. Left, the signal sockets and the white DRL lead. Right, the blue shield wire in `J_IMU_DP1`.*

## Test on the skin

> [!WARNING]
> Run the system on battery only while electrodes are on a person
> ([safety rules](../operations/op04_emg_study_safety_sop.md)).

1. **Place the electrodes** ([`op02`](../operations/op02_subject_preparation.md) §2 and §3) and snap the
   cables on.
2. **Switch on** and run `jtsmm emg check`. It tests the contact of every electrode and measures noise and
   mains pickup of every channel.

**Check:** the table ends with `overall: PASS`.

**If not,** look at the line that says FAIL.

| Sign | Likely cause |
|---|---|
| one channel has no contact | loose electrode, broken snap joint or loose socket |
| one channel is noisy | poor skin contact or a weak joint |
| all channels show mains noise | DRL electrode, shield wire or a mains-powered device ([`op03`](../operations/op03_troubleshooting.md#2-emg-quality-issues) §2) |

## See also

- [`h03` sEMG front end](h03_emg_frontend.md), how the signal is measured
- [`h04` IMU cables](h04_imu_cable_assembly.md), the next cables
- [`h00` build guide](h00_build_guide.md)
- [`op02` participant preparation](../operations/op02_subject_preparation.md)

<!-- docs-reviewed: 2026-12-30 -->
