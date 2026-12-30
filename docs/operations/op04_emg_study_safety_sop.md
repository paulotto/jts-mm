<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# op04 — EMG study safety procedure

This is the safety procedure for recordings with electrodes on a participant. Every operator reads it
before the first session and works through §3 and §4 before each one. It also serves as an attachment
to an ethics application. The device is the JTS-MM board (HAT) with its sEMG front end on a Raspberry
Pi 5.

> [!WARNING]
> - Run the Pi **from the battery only** while electrodes are on the participant.
> - Connect **no mains-powered device and no cable** to the Pi, except the battery supply, the cameras
>   and the HAT's own USB link. The laptop uses Wi-Fi only.
> - At tingling, pain or burning, **stop at once** (§7).

## 1. Scope and device classification

| Item | Detail |
|------|--------|
| Use | non-invasive surface EMG with jaw tracking on healthy adult volunteers in a university study |
| Classification | research instrument, not a medical device, not certified to IEC 60601-1 |
| Contact with the participant | 6 bipolar sEMG sites and 1 bias electrode (DRL) on face and jaw. No needles, no broken skin |
| Ethics approval | TU Darmstadt EK 73/2026 (optical motion capture and surface EMG in general terms). Your study needs its own |
| Study lead / operator | *[Name]* / *[Name, trained on this procedure]* |

**Do not use the device** for clinical diagnosis or treatment, for vulnerable patients without separate
approval, or near electrosurgery, defibrillation or other high-voltage procedures.

## 2. Electrical safety rationale

Two things protect the participant. The battery supply and the absence of mains devices keep mains
voltage away from the circuit. A resistor limits the current of the electrode that drives the body.

- **Current limit.** A 220 kΩ resistor in the bias path limits the current to at most about 23 µA DC, even
  if the bias output sits at a limit of the 5 V supply.
- **No compliance claimed.** For comparison, IEC 60601-1 allows applied parts of type BF 10 µA DC in normal
  condition and 50 µA DC under a single fault. The worst case lies between the two, so the resistor
  alone does not show compliance. No leakage current was measured.
- **Signal electrodes.** The twelve signal inputs have only 100 Ω in series. They rely on the battery
  supply and the absence of mains.
- **No galvanic isolation.** The HAT shares its ground with the Pi. The hardware has no barrier against
  mains, so the rules of this page reduce the risk.
- **Ground tie.** The connection of analog and digital ground on the board reduces noise. It is not a
  safety barrier.

The electrical design is described in [`h07`](../hardware/h07_power_grounding_safety.md).

## 3. Subject exclusion criteria (verify before each session)

Do not proceed if one of these applies.

- Pacemaker, ICD or other active implanted electronic device
- Pregnancy, unless the ethics approval explicitly allows it
- Open wounds, eczema or dermatitis at electrode sites
- Known severe allergy to Ag/AgCl electrodes or skin-preparation products
- No ability to give informed consent
- Dental condition that prevents safe use of the teeth attachment, if it is used

Document exclusions in the study log. When in doubt, ask the study lead.

## 4. Pre-session electrical and hardware checks (operator)

Complete all checks before attaching electrodes. Initial each line in the session log.

- [ ] **E1 Power.** The Pi is powered only from the USB-C battery bank through the 5 V / 5 A power module.
      The mains supply is for the bench only. No mains-powered device is connected to the Pi.
- [ ] **E1 Network.** The laptop reaches the Pi over Wi-Fi only (SSH and live viewer) and does not touch
      the participant. No Ethernet, USB or HDMI cable goes to the Pi while electrodes are on. Ethernet is for
      installing and bench work without electrodes.
- [ ] **E2 USB.** No mains-tied USB device is connected to the Pi. If one is unavoidable, connect it through
      a USB isolator rated for the purpose.
- [ ] **E3 Cables.** Shielded leads with touch-proof or snap connectors at the electrode. No bare 2.54 mm pin
      headers at the participant.
- [ ] **E4 Visual.** HAT, cables and electrodes are intact. No frayed insulation, exposed copper or liquid on
      electronics.
- [ ] **E5 Leakage check**, weekly and after any repair.
  1. System off. Measure with a multimeter from each electrode snap to the USB shell of the Pi. The
     resistance is above 1 MΩ.
  2. System on. The operator feels no tingling when touching the electrode snaps with dry fingers.
- [ ] **E6 Software.** `jtsmm doctor` prints no line that starts with `error:`, and `jtsmm emg check` runs and
      lists all six channels. Without electrodes the channels fail the contact test, which is expected here.

If a check fails, do not attach electrodes. Fix the cause first.

## 5. Session setup (participant present)

1. Seat the participant on a non-conductive chair. Remove metal jewellery near the electrodes.
2. Prepare the skin and place fresh single-use electrodes ([`op02`](op02_subject_preparation.md) §2 and §3).
3. Place the bias electrode on the forehead, or on an approved alternative of `op02` §3.4.
4. Lead the cables with strain relief at the collar. The participant confirms that nothing pulls.
5. Keep the operator's place separate from the participant. The live viewer runs on the operator's display
   only.
6. Tell the participant: *"Tell me immediately if you feel tingling, burning, or discomfort."*

## 6. During recording

- The operator keeps the participant in sight.
- If the participant reports tingling, pain or burning of the skin, **stop** (§7).
- Do not attach or detach electrodes while recording is active.
- Keep to the maximum wearing time of the protocol. If skin irritation appears, end the session and
  document it.

## 7. Emergency stop and incident response

| Situation | Action |
|-----------|--------|
| Discomfort or tingling | Press Ctrl-C in the terminal of `jtsmm record` or unplug the battery. Remove the electrodes, inspect the skin, log the incident |
| Smoke, heat or smell | Disconnect the battery or supply. Evacuate if needed. Do not use the HAT again until it was inspected |
| Medical emergency | Call the local emergency number. Do not remove the teeth attachment if the airway is a concern. Follow first-aid training |
| Suspected electrical fault | Tag the HAT out of service. Study lead and an electrical check before it is used again |

**Incident log:** date and time, participant code, symptoms, state of the equipment, action taken, study lead
notified (Y/N).

## 8. End of session

1. Stop the recording.
2. Remove the teeth attachment, if used, then the head array, then the electrodes (`op02` §8).
3. Inspect the skin.
4. Disinfect the reusable head array and its band.

## 9. Limitations (must appear in consent form and paper Methods)

- The device is a non-certified research prototype without reinforced galvanic isolation from mains.
- It is not for clinical diagnosis or therapy.
- A residual risk remains from an extremely unlikely fault of the power supply. The current limit and the
  rules of §4 reduce it.

Isolated power and signals are a possible change of future hardware
([`h07`](../hardware/h07_power_grounding_safety.md)). They are not required for this study if the ethics
committee accepts the measures of §2 to §4.

## 10. Operator sign-off (per session)

| Field | Entry |
|-------|--------|
| Date | |
| Participant code | |
| Operator (print) | |
| E1 to E6 completed (Y/N) | |
| Exclusion criteria cleared (Y/N) | |
| Incidents (Y/N, describe if Y) | |
| Study lead review required (Y/N) | |

## See also

- [`h07` power, grounding and safety](../hardware/h07_power_grounding_safety.md)
- [`h10` schematic review](../hardware/h10_schematic_logical_review.md)
- [`op01` setup checklist](op01_setup_checklist.md)
- [`op02` participant preparation](op02_subject_preparation.md)

<!-- docs-reviewed: 2026-12-30 -->
