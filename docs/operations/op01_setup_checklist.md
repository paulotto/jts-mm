<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-FileCopyrightText: 2026 David Stebich
SPDX-License-Identifier: CC-BY-4.0
-->

# op01 — Setup checklist for a session

This is the checklist for one recording session, from top to bottom. Print it and keep it on the
bench. A trained operator needs about 30 minutes before the takes, the first sessions about 45.

**What must be ready before the first session**

- The recorder is built and tested ([`h00`](../hardware/h00_build_guide.md)).
- Your study has an ethics approval and consent forms. The recordings of this project ran under
  TU Darmstadt EK 73/2026, which does not cover your study.
- The operator has read the safety procedure ([`op04`](op04_emg_study_safety_sop.md)).

> [!WARNING]
> Run the Pi from the battery only while electrodes are on the participant. Connect no
> mains-powered device and no Ethernet cable to it. The laptop reaches the Pi over Wi-Fi only.

| When | What | Section |
|------|------|---------|
| Once per study | configuration, pointer tip, IMU mounting | 1 |
| 30 min before | recorder, cameras, cables | 1 |
| 15 min before | consent, exclusion criteria, electrical checks | 2 |
| 10 min before | electrodes, head array, teeth attachment | 3 |
| Take 1 | maximum contractions, sEMG only | 4 |
| Take 2 | landmarks and movements | 5 |
| After | check, clean, copy | 6, 7 |

The jaw array is called MTA, the head array CRA and the pointer CT in commands and files
([naming table](../README.md#naming-and-the-hardware-stack)). All commands run on the Pi, in a terminal
over SSH.

```bash
ssh pi@jtsmm.local
source ~/jtsmm/venv/bin/activate
```

## 1. Preparation

### Once per study

Repeat a step when its part or the configuration changes.

- [ ] **Configuration.** Put the settings of your study into `~/jtsmm.yaml`
      ([`s08`](../software/s08_runtime_configuration.md#which-file-is-loaded)). `jtsmm config validate`
      prints `OK` and the file in use.
- [ ] **IMU settings.** A new study requests the orientation at 200 Hz
      ([`s08`](../software/s08_runtime_configuration.md#mcuimu_mta--mcuimu_cra)) and switches the
      calibration on the chip off ([`cv02`](../calibration_validation/cv02_imu_calibration.md)).
      Additions to the existing dataset keep the template values.
- [ ] **Trigger rate.** 40 Hz in `mcu.trigger.rate_hz` and in
      `host.cameras.list[].trigger.expect_rate_hz`. Keep it for all participants.
- [ ] **Electrode contact.** Keep `mcu.emg.leadoff.during_recording: true`, as in the recordings, so that
      a loose electrode is noticed during a take.
- [ ] **Pointer tip.** Run `jtsmm ct-calibrate` on first use, after the camera calibration, and whenever
      the tip was refitted ([steps](../../software/jtsmm/README.md#ct-tip-pivot-calibration)). The tip
      file in the repository belongs to the authors' pointer.
- [ ] **IMU mounting.** Run `jtsmm imu calibrate --mode record` on first use and after an IMU was
      re-mounted ([steps](../calibration_validation/cv02_imu_calibration.md#6-mounting-transform-rotation-now-translation-later)).
      Without it, the takes carry no mounting.

### Before the participant arrives (30 min before)

**Power and connections**

- [ ] The Pi runs from the USB-C power bank through the 5 V / 5 A power module.
      `vcgencmd get_throttled` prints `throttled=0x0`.
- [ ] No mains-powered device (laptop, monitor, hub) and no Ethernet cable is connected to the Pi.
- [ ] The laptop is on the Wi-Fi of the Pi and opens the terminal and the viewer
      ([`op05`](op05_remote_viewer.md)).
- [ ] The HAT is on the Pi with its USB cable plugged in. `ls -l /dev/jtsmm_hat` shows the device.
- [ ] IMU cables are on `J_IMU_MTA1` (jaw array) and `J_IMU_CRA1` (head array).
- [ ] sEMG cables are on the HAT as labelled: twelve sockets on `J_EMG_P1` and `J_EMG_N1`, the bias
      lead (DRL) on `J_EMG_DRL1`, the shield wire on pin 7 of `J_IMU_DP1`
      ([`h03`](../hardware/h03_emg_cable_assembly.md)).

**Cameras**

- [ ] Both cameras are in their holders at the final position. Do not move them until the end.
- [ ] The light on the face is diffuse, without infrared lamps.
- [ ] After every boot of the Pi, set the cameras to external trigger.

  ```bash
  echo 1 | sudo tee /sys/module/imx296/parameters/trigger_mode
  ```

- [ ] Calibrate the cameras for this session ([`cv01`](../calibration_validation/cv01_camera_calibration.md)).
      The terminal ends with `Wrote calibration bundle`.

**Software**

- [ ] `jtsmm config audit --strict` passes.
- [ ] `jtsmm info` shows the expected firmware version.
- [ ] `jtsmm doctor` prints no line that starts with `error:`.
- [ ] `df -h ~/jtsmm_data` shows some GB free. A 5-minute motion take needs about 130 MB.

If a check fails, look up the symptom in [`op03`](op03_troubleshooting.md).

**On the bench**

- [ ] 13 electrodes and spares, skin preparation, tape, gloves, teeth attachment, bite-registration
      material ([full list](op02_subject_preparation.md#1-materials)).

## 2. Arrival and consent (15 min before)

- [ ] Welcome the participant and go through the signed consent form.
- [ ] Go through the exclusion criteria
      ([`op04` §3](op04_emg_study_safety_sop.md#3-subject-exclusion-criteria-verify-before-each-session)).
      Active implants such as a pacemaker exclude the participant.
- [ ] Ask about dental appliances that would get in the way of the teeth attachment.
- [ ] Do the electrical checks
      ([`op04` §4](op04_emg_study_safety_sop.md#4-pre-session-electrical-and-hardware-checks-operator))
      and sign off the session
      ([`op04` §10](op04_emg_study_safety_sop.md#10-operator-sign-off-per-session)).
- [ ] Seat the participant with the head in the view of both cameras.

## 3. Sensors on the participant (10 min before)

The details of each step are in [`op02`](op02_subject_preparation.md).

- [ ] Skin prepared, twelve electrodes on the six muscle sites, bias electrode on the forehead.
- [ ] `jtsmm emg check` ends with `overall: PASS`.
- [ ] Head array on the forehead band. It does not slip.
- [ ] Teeth attachment with jaw array fixed with the bite-registration material. The material sets
      within minutes, so place the electrodes before you mix it.
- [ ] sEMG cables do not hang near equipment on the floor, where someone could pull an electrode off.
- [ ] `jtsmm view` shows all of the following in the browser.
  - Both tags of each array in both cameras.
  - Both IMUs move smoothly when the participant moves the head.
  - All six sEMG channels respond to opening and clenching.
- [ ] Stop `jtsmm view` with Ctrl-C. Only one program can use the HAT.

## 4. Take 1, maximum contractions

- [ ] Enter the name of the participant's session in the configuration,
      `session.experiment.name: s01_f_99` for example (id, sex, age). The folder is named after it and the
      analysis reads it ([your own recordings](../analysis/README.md#12-your-own-recordings)). No option
      on the command line sets it. The MVC take gets the ending `_mvc`.
- [ ] Start the take. It checks the sEMG contacts first and stops if one fails. Fix the electrode and
      start again.

  ```bash
  jtsmm record --mvc --subject <code>
  ```

- [ ] SPACE starts and ends each phase, in the terminal. Each phase lasts about 10 s.

  | Phase | Task |
  |-------|------|
  | `mvc_opening` | open the mouth as hard as possible, without resistance |
  | `mvc_closing` | clench as hard as possible, teeth in contact |

- [ ] The signals in the viewer rise clearly above rest and do not clip.
- [ ] `jtsmm emg check` after the take still passes for all six channels
      ([`cv03`](../calibration_validation/cv03_emg_setup_mvc.md#7-validation-acceptance-criteria)).

## 5. Take 2, landmarks and movements

- [ ] Start the take. The prompt shows the next phase, and SPACE starts and ends it.

  ```bash
  jtsmm record --subject <code>
  ```

- [ ] **Landmarks.** Hold the pointer tip still on the point for 2 to 5 s between the two SPACE
      presses. Left and right are the participant's.

  | Phase | Landmark |
  |---|---|
  | `mand_point_1` | lower central incisor (incisal edge, midline) |
  | `mand_point_2` | lower left second molar |
  | `mand_point_3` | lower right second molar |
  | `max_point_1` | upper central incisor (incisal edge, midline) |
  | `max_point_2` | upper left second molar |
  | `max_point_3` | upper right second molar |
  | `tmj_left`, `tmj_right` | condyles, palpated on the skin |

  Use the same molar in every participant. If one cannot be reached, write the tooth used into the note
  bar.

- [ ] **Movements**, in a comfortable range and speed. Do not prescribe a pace.

  | Order | Movement | Amount |
  |-------|----------|--------|
  | 1 | rest | 10 s |
  | 2 | opening and closing | 10 times |
  | 3 | protrusion and retrusion | 10 times |
  | 4 | left and right laterotrusion | 10 times |
  | 5 | chewing without food | 5 times on each side |
  | 6 | free motion, also used to calibrate the IMUs | 15 s |

- [ ] Type remarks into the note bar of the viewer at any time ("reports a jaw click"). They are stored
      in the session.

To abort, press Ctrl-C. The file is closed with what was recorded. Start a new take. If something seems
off, such as a smell, a reset or a tag that stays lost, stop and run `jtsmm doctor`. If the participant
reports pain or tingling, follow [`op04` §7](op04_emg_study_safety_sop.md#7-emergency-stop-and-incident-response).

## 6. After the takes

- [ ] The take stops by itself after its last phase and runs the integrity check. Read the result in the
      terminal or in `integrity.txt` of the session folder.
- [ ] Run the stricter check before the participant leaves. All streams must be present and the tracking
      within its limits. If it fails, see [`op03`](op03_troubleshooting.md).

  ```bash
  jtsmm integrity check --strict ~/jtsmm_data/<session_dir>
  ```

- [ ] Remove the teeth attachment, then the head array, then the electrodes. Peel slowly
      ([`op02`](op02_subject_preparation.md)).
- [ ] Ask about discomfort and look for skin irritation. Put the electrodes into the waste.
- [ ] Copy the session folder to the lab storage.

  ```bash
  rsync -av ~/jtsmm_data/<session_dir>/ <backup-host>:<path>/<session_dir>/
  ```

## 7. End of the day

- [ ] All sessions passed `jtsmm integrity check`.
- [ ] Shut down the Pi with `sudo shutdown -h now`. The cameras go off with it.

## See also

- [`op02` participant preparation](op02_subject_preparation.md)
- [`op03` troubleshooting](op03_troubleshooting.md)
- [`op04` safety procedure](op04_emg_study_safety_sop.md)
- [`op05` remote viewer](op05_remote_viewer.md)

<!-- docs-reviewed: 2026-12-30 -->
