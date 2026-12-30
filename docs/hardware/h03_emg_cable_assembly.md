<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# h03 — sEMG cables (assembly)

How to make the sEMG cables that connect the skin electrodes to the HAT, as they were made by
hand for the recordings of both studies. Six bipolar channels need twelve signal wires, and the
bias electrode (DRL) one more. The recordings used:

- **three shielded 2-channel cables**, one for each region of the face (right side, left side,
  under the chin), with electrode snaps at one end and 2.54 mm Dupont sockets at the other,
- **one DRL lead** with a snap and a Dupont socket,
- **one shield wire** that joins the shields of the three cables and takes them to analog ground
  (`AGND`) of the HAT.

The snaps and the sockets are soldered by hand. Electrode placement and skin preparation are in
[`op02_subject_preparation.md`](../operations/op02_subject_preparation.md). The design study
behind this choice (cable types, length budget, ready-made alternatives) is
[`h03_emg_frontend.md`](h03_emg_frontend.md) §10.

<picture>
<source media="(prefers-color-scheme: dark)" srcset="../media/assembly/wiring_emg_dark.png">
<img src="../media/assembly/wiring_emg.png" alt="Wiring of the three sEMG cables, the DRL lead and the shield wire from the HAT pins to the electrode snaps" width="100%">
</picture>

*Wiring of the sEMG cables (source: [`wiring_emg.svg`](../media/assembly/wiring_emg.svg), made by [`scripts/media/wiring.py`](../../scripts/media/wiring.py)).*

## Parts

For one system. The recordings used 1.5 m for each sEMG cable and for the DRL lead.

| Part | Product as used | Count | Bill of materials |
|---|---|---|---|
| sEMG cable | **Belden 8723** (1.5 m each): 2 twisted pairs of 22 AWG, each pair with its own aluminium-foil shield and drain wire, grey PVC jacket | 3 cables | `E-LEAD` |
| DRL lead | **HELU SiF 0.25 mm²** (MPN 23205, 1.5 m): one silicone-insulated stranded wire, unshielded | 1 | `E-DRL` |
| Electrode snap | 3.5 mm snaps cut from ready-made TENS/EMS lead cables (axion, two cables with two snaps each per pack; 4 packs) with a short piece of their lead; any snap that fits the electrode stud works | 13 (12 + DRL) | `E-SNAP` |
| Dupont socket | 2.54 mm female crimp contact with a 1-pin housing | 13 | `L-03` |
| Shield-wire plug | JST **SHR-07V-S-B** housing with one **SSH-003T-P0.2-H** contact (the IMU cable parts) | 1 | `I-03` |
| Shield wire | thin stranded wire, 28 AWG (the JST contact takes 28 to 32 AWG) | 1 short piece | `L-03` |
| Heat-shrink tube and labels | | | `L-06` |
| Electrodes | **Ambu BlueSensor P-00-S**, pre-gelled Ag/AgCl with snap, single use | 13 per session | `E-01` |

The bill of materials is [`hardware/bom/bom.yaml`](../../hardware/bom/bom.yaml), the products
are listed in [`04_component_catalog.md`](../04_component_catalog.md) §6.1.

## Which cable carries which channel

Muscles are grouped by region, so the two pairs of one cable run to muscles that lie close
together, and no cable crosses the face. The channel numbers and muscles are the montage of
[`an03_emg_processing.md`](../analysis/an03_emg_processing.md#1-montage) (sides are the
participant's).

| Cable | Pair | Channel | Muscle | HAT pins |
|---|---|---|---|---|
| right face | 1 | CH1 | masseter, right | `J_EMG_P1` pin 1 (`IN1P`), `J_EMG_N1` pin 1 (`IN1N`) |
| right face | 2 | CH2 | anterior temporalis, right | `J_EMG_P1` pin 2, `J_EMG_N1` pin 2 |
| chin | 1 | CH3 | anterior digastric, right | `J_EMG_P1` pin 3, `J_EMG_N1` pin 3 |
| chin | 2 | CH4 | anterior digastric, left | `J_EMG_P1` pin 4, `J_EMG_N1` pin 4 |
| left face | 1 | CH5 | masseter, left | `J_EMG_P1` pin 5, `J_EMG_N1` pin 5 |
| left face | 2 | CH6 | anterior temporalis, left | `J_EMG_P1` pin 6, `J_EMG_N1` pin 6 |
| DRL lead | | bias | forehead | `J_EMG_DRL1` |
| shield wire | | | | `J_IMU_DP1` pin 7 (`AGND`) |

`J_EMG_P1` is meant for the non-inverting inputs and `J_EMG_N1` for the inverting inputs of the
ADS1299. On board revision 0.0.1, channels 2, 4 and 6 are crossed on the board: their
`J_EMG_P1` pin reaches the inverting input, so their raw signal has the opposite sign of the
odd channels ([`IMPROVEMENTS.md`](../../IMPROVEMENTS.md)). Both are 1 × 6 pin headers next to each other on the
analog end of the HAT. Pin 1 is the square pad, and the reference designators are printed on
the board. The two wires of one pair always go to the same pin number on both headers.

Which electrode of a pair goes to `J_EMG_P1` only sets the sign of the raw signal, which the
amplitude-based analyses do not use. The recordings used the same wiring in all sessions, but
which electrode of a pair was on `J_EMG_P1` is not documented. For a new build, choose one rule
for all channels, for example the upper electrode on `J_EMG_P1`, and write it on the labels.

## Why the cables are built this way

- **Twisted pairs, one per channel.** Both wires of a channel run together, so interference
  from the mains and the lab reaches both inputs alike. The amplifier measures only their
  difference and rejects what is common, helped by the bias drive (DRL).
- **Shield at one end only.** A shield works when it is connected to a fixed potential at one
  end. Connected at both ends it forms a ground loop that can carry mains current along the
  cable. The shields therefore end at the HAT on `AGND` and are cut back and insulated at the
  electrode end ([`h07_power_grounding_safety.md`](h07_power_grounding_safety.md) §2.3).
- **Unshielded pigtails of 5 to 10 cm.** The last few centimetres to the snaps are left without
  shield, so the two wires can reach electrodes about 20 to 30 mm apart and stay flexible on
  the skin.
- **Shield ground through the third IMU connector.** The sEMG pin headers have no `AGND` pin.
  Pin 7 of every 7-pin IMU connector is `AGND` (it takes the shield of an IMU cable), and the
  third IMU connector `J_IMU_DP1`, meant for an optional IMU on the pointer, was not used in the
  recordings. The shield wire is plugged in there. A later board revision gets its own `AGND`
  pins at the sEMG headers ([`IMPROVEMENTS.md`](../../IMPROVEMENTS.md)).

## Assembly

Measure and cut first, solder last, and slide every piece of heat-shrink on before you solder.

<p>
<img src="../media/assembly/photo_emg_snap_end.webp" alt="Electrode end of the three sEMG cables: the grey jacket ends, the twisted pairs run on as black pigtails to the snaps, the joints are under heat-shrink, and white labels name the muscle and side; one snap holds an electrode" width="49%">
<img src="../media/assembly/photo_emg_hat_end.webp" alt="HAT end of the sEMG cables: the three cables end together under a black heat-shrink tube, the red, green and white signal wires go into black Dupont sockets, and the blue shield wire leaves the joint with a white 7-pin JST housing at its end" width="49%">
</p>

*The cables of the recordings. Left, the electrode end (steps 2, 3 and 5): pigtails with the
snaps under heat-shrink, labelled by muscle and side. Right, the HAT end (steps 4 and 6): the
three cables end under one heat-shrink tube, the signal wires in their Dupont sockets, the
drain wires joined in the blue shield wire with its 7-pin JST housing.*

1. **Cut** the three Belden cables and the DRL lead to length. They run from the face over the
   shoulder to the HAT, so measure on the set-up you will record with and add some slack for
   head movement. Shorter cables pick up less interference
   ([`h03_emg_frontend.md`](h03_emg_frontend.md) §10.1).
2. **Electrode end.** Remove 5 to 10 cm of the outer jacket and separate the two pairs. Unwrap
   the foil of each pair and cut the foil and the drain wire off where the jacket ends. Cover
   the cut end with heat-shrink, so neither the foil nor the drain can touch a wire, the skin or
   an electrode.
3. **Snaps.** Cut the snaps from the TENS/EMS lead cables with a few centimetres of their lead.
   Strip that lead and each of the four Belden wires by a few millimetres, solder them together
   and cover the joint with heat-shrink. Test the fit on an electrode: the snap should
   click on and hold.
4. **HAT end.** Remove a few centimetres of jacket and foil. Keep the drain wires of both pairs
   and twist them together. Crimp (or solder) a Dupont socket to each of the four signal wires
   and push it into a 1-pin housing. The board of the recordings carries right-angle (90°)
   pin headers, so the sockets in the photos leave the board flat
   ([`h00` §2](h00_build_guide.md#2-hat)).
5. **Labels.** Label every Dupont socket with its channel and input, for example `1+` and `1−`
   for CH1 on `J_EMG_P1` and `J_EMG_N1`, and the cable itself near both ends with its
   channels. The recordings used labelled cables, and the montage follows the labels.
6. **Shield wire.** Join the drain wires of the three cables (two per cable) to one short wire
   by soldering, and cover the joint with heat-shrink. Crimp a JST SH contact to the other end
   and push it into **position 7** of a 7-pin SHR-07V-S-B housing. **Leave positions 1 to 6
   empty**: on the HAT, pin 1 is +3.3 V and pin 2 is digital ground.
7. **DRL lead.** Solder a snap (with its short lead) to one end of the HELU wire and a Dupont socket to the other,
   with heat-shrink over both joints, and label it `DRL`.
8. **Check with a multimeter** before the first use:
   - each snap has continuity to its own Dupont socket and to no other conductor;
   - no signal wire has continuity to the shield wire;
   - the shield wire contact has continuity to the drain wires of all three cables;
   - at the electrode end, the foil and the drain wires are not exposed.

## Connecting to the HAT

With the Raspberry Pi switched off:

1. Push the twelve signal sockets onto `J_EMG_P1` and `J_EMG_N1` as in the table above, and the
   DRL socket onto `J_EMG_DRL1`.
2. Plug the shield-wire housing into `J_IMU_DP1`. The three 7-pin IMU connectors sit in a row
   at the board edge, in the order `J_IMU_MTA1` (mandible IMU), `J_IMU_CRA1` (head IMU) and
   `J_IMU_DP1`, which is the free one. The keyed housing fits only one way round.
3. Optional check: with the board unpowered, the shield wire has continuity to the test pad
   `TP_AGND1` below the ADS1299.

<p>
<img src="../media/assembly/photo_emg_sockets.webp" alt="Close-up of the analog end of the HAT: two rows of six Dupont sockets on the sEMG headers next to the ADS1299, the white DRL lead with its socket on the pin above them, and the shielded cables entering under black heat-shrink" width="49%">
<img src="../media/assembly/photo_emg_hat_side.webp" alt="The HAT on the Raspberry Pi seen from its analog end, with the sEMG sockets, the white DRL lead and the blue shield wire running to the third of the three white IMU connectors" width="49%">
</p>

*Plugged in: the twelve signal sockets on `J_EMG_P1` and `J_EMG_N1`, the DRL socket on
`J_EMG_DRL1` (left), and the shield wire in `J_IMU_DP1`, the last of the three IMU connectors
(right).*

Then switch on, place the electrodes ([`op02`](../operations/op02_subject_preparation.md) §2
to §3), snap the cables on and run `jtsmm emg check`
([`op01_setup_checklist.md`](../operations/op01_setup_checklist.md)). It tests every electrode
for contact (lead-off) and measures the noise and the mains pickup of every channel and the
bias drive. A loose wire or a broken snap shows up there as a lost electrode or a noisy
channel.

## See also

- [`h03_emg_frontend.md`](h03_emg_frontend.md): the sEMG front end on the HAT, its input
  filters, the bias drive and the cable study of §10.
- [`h04_imu_cable_assembly.md`](h04_imu_cable_assembly.md): the IMU cables, built with the same
  7-pin JST parts.
- [`hardware/README.md`](../../hardware/README.md#how-to-build): the order of all build steps.

<!-- docs-reviewed: 2026-12-17 -->
