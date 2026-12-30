<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# op02 — Participant preparation

This page shows how to put the sensors on a participant and how to take them off again. It takes
about 15 to 20 minutes. The participant sits upright with the hair pulled back and without cream on the
face. Work through the sections in order.

> [!WARNING]
> Before the first electrode, complete the exclusion criteria and the electrical checks of
> [`op04`](op04_emg_study_safety_sop.md). JTS-MM is a research instrument, is not certified to
> IEC 60601-1 and is not galvanically isolated. Run the Pi from the USB-C power bank, with no
> mains-powered device connected, as long as electrodes are on the participant.

## 1. Materials

| Item | Amount | Used in the recordings |
|------|--------|------------------------|
| Pre-gelled Ag/AgCl snap electrodes, single use | 13 and spares | Ambu BlueSensor P-00-S |
| Skin-preparation gel, one fresh cotton swab per site | 1 jar | Nuprep |
| Alcohol pads | about 20 | |
| Skin tape | about 30 cm | 3M Micropore |
| Disposable gloves | 1 pair | |
| Teeth attachment, printed in PETG, new for each participant | 1 | [`hardware/mechanical/`](../../hardware/mechanical/README.md) |
| Jaw array (MTA) with IMU | 1 | |
| Dental bite-registration material | small amount | Kanibite hart, Kaniedenta |
| Tissue or air blower | 1 | |
| Head array (CRA) with IMU and hook-and-loop strap (2 cm), disinfected | 1 | |

## 2. Skin preparation procedure

Clean skin lowers the resistance between electrode and muscle and with it the hum in the signal. Repeat
these steps for all 13 sites, about 1 minute each.

1. Find the site (§3).
2. Wipe it with an alcohol pad and let it dry for about 10 s.
3. Rub a little gel in circles with a cotton swab for about 5 s. Stop when the skin turns slightly
   pink. Do not break the skin.
4. Wipe the gel off with a fresh alcohol pad and let it dry for about 10 s.
5. Press the electrode on for 5 s.
6. Push the snap of the cable onto the electrode, with the label of its channel.

## 3. Electrode placement (with landmarks)

Each muscle gets a pair of electrodes along its fibres, 20 to 30 mm apart from centre to centre. The
difference between the two voltages is the signal of the muscle, while disturbances that reach both
cancel. The sides are the participant's.

| Channel | Muscle | Channel | Muscle |
|---------|--------|---------|--------|
| CH1 | masseter right | CH5 | masseter left |
| CH2 | anterior temporalis right | CH6 | anterior temporalis left |
| CH3 | anterior digastric right | CH4 | anterior digastric left |

### 3.1 Masseter (CH1 right, CH5 left)

1. Ask the participant to clench. The muscle bulges at the side of the cheek.
2. Place the first electrode in the middle of the muscle, about 2 cm above the lower edge of the jaw
   angle.
3. Place the second one directly above or below it, along the nearly vertical fibres.
4. If you feel bone underneath, move up by 5 mm.

### 3.2 Anterior temporalis (CH2 right, CH6 left)

1. Ask the participant to clench. The muscle contracts at the temple.
2. Place the first electrode about 2 cm above and 2 cm behind the point where the cheekbone meets the
   temple.
3. Place the second one directly above it, along the nearly vertical fibres.
4. If hair is in the way, trim a small patch with the participant's consent.

### 3.3 Anterior digastric (CH3 right, CH4 left)

1. Push gently up under the chin and ask the participant to open the mouth against your hand. The muscle
   can be felt just behind the chin, beside the midline.
2. Place the first electrode about 10 mm beside the midline.
3. Place the second one directly in front of it, along the fibres.
4. Press firmly but carefully, because the skin is thin there.

### 3.4 Bias electrode (DRL)

This electrode feeds a small correcting voltage back to the body and so reduces the hum of the mains.
Without it, the signals are full of hum.

1. Place one electrode on the forehead, clear of the band of the head array.
2. Connect the DRL lead.

The bone behind the ear (mastoid) or the earlobe are alternatives. The recordings used the forehead.

**Check.** Run `jtsmm emg check`. It ends with `overall: PASS`. If a channel fails, repeat §2 for its
site ([`cv03`](../calibration_validation/cv03_emg_setup_mvc.md#5-signal-quality-checks-before-recording)).

## 4. Head array (CRA)

1. Check that both tags are clean and undamaged and that the IMU sits flat and not twisted.
2. Place the array on the forehead with both tags facing the cameras.
3. Tighten the strap behind the head.
4. Lead the IMU cable along the band to the back of the head.

**Check.** The array does not slip when the participant nods.

## 5. Jaw array (MTA) on the teeth

The teeth attachment carries the jaw array in front of the mouth. It is glued to the lower front teeth
with dental bite-registration material.

1. Place all electrodes first, because the material sets within minutes.
2. Let the participant sit upright with the mouth open.
3. Dry the lower front teeth with a tissue or an air blower.
4. Put a small amount of the material onto the surface that touches the teeth.
5. Press the attachment onto the lower teeth and hold it until the material has set, as long as its
   instructions say.
6. Lead the IMU cable along the cheek to the sEMG cables. The IMU stays outside the mouth.

**Check.** The array does not move when the participant moves the tongue or smiles. Both tags face the
cameras and neither cheek nor lips cover them.

## 6. Cable management

| Cable | Goes to |
|-------|---------|
| right face, shielded | CH1 and CH2 |
| chin, shielded | CH3 and CH4 |
| left face, shielded | CH5 and CH6 |
| DRL lead | forehead electrode |
| two IMU cables | head array and jaw array |

1. Leave a loop of about 5 cm at each electrode, so that head movements do not pull.
2. Tape bends that the participant could touch, for example behind the ear.
3. Lead sEMG and IMU cables together over the shoulder to the HAT.
4. Fix them at one point on the clothing with a clip or tape. A pull then does not reach an electrode or
   an array.

Use only the shielded cables for recordings ([`h03`](../hardware/h03_emg_cable_assembly.md)). Keep them
short, about 1.2 to 1.5 m to the HAT. The IMU cables are built as in
[`h04`](../hardware/h04_imu_cable_assembly.md).

## 7. Checks before recording

- [ ] The participant is comfortable, and no cable pulls.
- [ ] Start `jtsmm view` and let the participant open, close and move the jaw sideways.
  - All six sEMG channels respond.
  - Both IMUs move smoothly.
  - All tags are found in both cameras.
- [ ] Stop `jtsmm view`.
- [ ] The participant knows the protocol and knows to report tingling, burning or discomfort at once.

If the participant reports discomfort at any time, stop, find the cause and write it down
([`op04`](op04_emg_study_safety_sop.md#7-emergency-stop-and-incident-response)).

## 8. Removing the sensors

1. Stop the recording first. Do not remove anything while it runs.
2. Loosen the teeth attachment carefully, with a dental release agent if needed. Offer a glass of water,
   because the teeth may feel sticky for some minutes.
3. Remove the head array.
4. Warn the participant before each electrode and peel it slowly from one edge.
5. Look at the skin and document any redness or irritation.
6. Disinfect the head array and its band.

## 9. Safety facts

- The setup is non-invasive, without needles or high voltages.
- A 220 kΩ resistor limits the current through the bias electrode to at most about 23 µA from the 5 V
  supply.
- The twelve signal electrodes have only 100 Ω in series. They rely on the battery supply and the
  absence of mains. A fault that brings a higher voltage onto the board can drive more current through
  them.
- If a participant had skin irritation in an earlier session, document it and use another brand of
  electrode, for example Skintact F-301.

## 10. Data privacy

- The session file holds the code of the participant and not the name. Only the study lead keeps the
  list that links both, outside the data folder.
- No video is recorded. The small camera images in `preview/` show the face. Treat them as personal data
  and remove them before you share data.

## See also

- [`op01` setup checklist](op01_setup_checklist.md)
- [`cv03` sEMG setup and MVC](../calibration_validation/cv03_emg_setup_mvc.md)
- [`h03` sEMG cables](../hardware/h03_emg_cable_assembly.md)
- [Participant preparation of the first-generation JTS](https://github.com/paulotto/jaw_tracking_system#participant-preparation)
- SENIAM recommendations, Hermens et al. 2000 (electrodes along the fibres), Castroflorio et al. 2005
  (electrode distance for the jaw muscles)

<!-- docs-reviewed: 2026-12-30 -->
