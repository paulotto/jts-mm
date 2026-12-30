<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-FileCopyrightText: 2026 David Stebich
SPDX-License-Identifier: CC-BY-4.0
-->

# op01 — Setup checklist for a session

The checklist the operator follows for each recording, top to bottom. It assumes the system is
built ([`h00`](../hardware/h00_build_guide.md)), the cameras are calibrated, and the participant
has consented under an ethics approval (the recordings of this project: TU Darmstadt EK 73/2026;
your study needs its own). A trained operator needs about 30 minutes, the first sessions about
45. Print it and keep it on the bench.

## At a glance

- **Battery only** while electrodes are on the participant. No mains-powered device on the Pi
  ([`op04`](op04_emg_study_safety_sop.md)).
- **Order of the takes:** one sEMG-only MVC take (`jtsmm record --mvc`), then the motion take
  with landmark digitizing and the movement protocol (`jtsmm record`).
- **Phases advance with SPACE** in the terminal that runs `jtsmm record` (over SSH). The browser
  viewer shows the signals and takes notes.
- **Configuration.** Every `jtsmm` command reads one configuration file. The recommended setup
  keeps the settings of your study in `~/jtsmm.yaml` and loads it through `JTSMM_CONFIG`
  ([`s08`](../software/s08_runtime_configuration.md#which-file-is-loaded)). The checks below
  mean the file in effect, which `jtsmm config validate` names.
- Names: jaw array (MTA), head array (CRA), pointer (CT), see the
  [naming table](../README.md#naming-and-the-hardware-stack).

## 1. Before the participant arrives (30 min before)

Once for a study, and again after each change of the configuration:

- [ ] Settings of your study in the file in effect
      ([`s08`](../software/s08_runtime_configuration.md#which-file-is-loaded)). The template holds
      the settings of the recordings. A new study requests the orientation report at 200 Hz
      ([`s08`](../software/s08_runtime_configuration.md#mcuimu_mta--mcuimu_cra)) and switches the
      IMU dynamic calibration off after saving it
      ([`cv02` §7.2](../calibration_validation/cv02_imu_calibration.md)). Additions to the
      dataset keep the template values.
- [ ] Pointer tip calibrated with `jtsmm ct-calibrate` on first use (after the camera
      calibration) and whenever the tip was refitted ([pointer tip calibration](../../software/jtsmm/README.md#ct-tip-pivot-calibration)).
      The tip file in the repository holds the offset of the authors' pointer, and every take
      with `session.ct_calibration: false` uses the file it finds.

Before each session:

- [ ] Pi powered from the USB-C power bank through the 5 V / 5 A power module. On the bench
      alone, the 27 W Raspberry Pi supply is fine. `vcgencmd get_throttled` gives `0x0`
      ([`s01` §5](../software/s01_pi5_software_stack.md#5-pi-5-power-and-cpu-scaling)).
- [ ] No mains-powered device (laptop, monitor, hub) and no Ethernet cable connected to the Pi.
      The laptop reaches the Pi over Wi-Fi only ([`op04`](op04_emg_study_safety_sop.md) E1),
      and the viewer runs in its browser ([`op05`](op05_remote_viewer.md)).
- [ ] Some GB free on the data drive (`df -h ~/jtsmm_data`). A 5-minute motion take is about
      130 MB. `jtsmm record` refuses to start when the disk is too full for the take.
- [ ] Cameras in their holders at the calibrated positions. Do not move them during the session.
- [ ] Diffuse room light on the face, no infrared lighting. Exposure and gain are fixed in the
      configuration.
- [ ] HAT on the Pi, its USB cable plugged in, `ls -l /dev/jtsmm_hat` shows the device.
- [ ] `jtsmm config audit --strict` passes ([`op06`](op06_config_hardware_validation.md)).
- [ ] Trigger rate 40 Hz in both places, `mcu.trigger.rate_hz` and
      `host.cameras.list[].trigger.expect_rate_hz`, as in the dataset. Do not change it between
      participants ([`h01`](../hardware/h01_camera_subsystem.md)).
- [ ] After every boot of the Pi, the cameras on external trigger:
      `echo 1 | sudo tee /sys/module/imx296/parameters/trigger_mode`. The setting is lost at
      reboot ([`h01`](../hardware/h01_camera_subsystem.md)).
- [ ] `jtsmm config validate` prints `OK` and the file you expect.
- [ ] `jtsmm info` shows the expected firmware version, and `jtsmm doctor` reports no errors.
- [ ] Camera calibration of this session or day exists:
      `data/optical/calibrations/rig_pi5_lab_v1/calibration_bundle_2cams.h5` (the path in
      `optical.yaml`)
      ([`cv01`](../calibration_validation/cv01_camera_calibration.md)). The recordings
      recalibrated before each session but one.
- [ ] IMU breakouts on the jaw and head arrays, their cables on `J_IMU_MTA1` and `J_IMU_CRA1`.
- [ ] sEMG cables on the HAT: twelve signal sockets on `J_EMG_P1` / `J_EMG_N1` as labelled, the
      DRL lead on `J_EMG_DRL1`, the shield wire on pin 7 of `J_IMU_DP1`
      ([`h03` cables](../hardware/h03_emg_cable_assembly.md)).
- [ ] On the bench: 13 disposable electrodes and spares, skin preparation, tape, gloves, the
      bite-registration material.
- [ ] Mounting calibration of the IMUs on first use of a device and after an IMU was re-mounted
      on its array: `jtsmm imu calibrate --mode record`. No mounting file ships with the
      repository, and without one the takes carry no mounting. The jaw array is turned in the
      hand. The head array is worn on a head and moved with it, on the operator's head when the
      calibration runs before the participant arrives
      ([`cv02`](../calibration_validation/cv02_imu_calibration.md) §6).
      Stop `jtsmm view` first, because only one program can own the HAT's USB link.

## 2. Arrival and consent (15 min before)

- [ ] Welcome the participant and go through the signed consent form.
- [ ] Ask about dental appliances that would get in the way of the teeth attachment, and go
      through the exclusion criteria ([`op04` §3](op04_emg_study_safety_sop.md#3-subject-exclusion-criteria-verify-before-each-session)),
      among them active implants such as a pacemaker. The sEMG uses tiny currents, but the
      policy excludes active implants.
- [ ] Electrical checks of [`op04` §4](op04_emg_study_safety_sop.md#4-pre-session-electrical-and-hardware-checks-operator)
      done. The operator signs off the session as in
      [`op04` §10](op04_emg_study_safety_sop.md#10-operator-sign-off-per-session).
- [ ] Seat the participant with the head in the shared field of view of the cameras.

## 3. Sensors on the participant (10 min before)

Details in [`op02`](op02_subject_preparation.md).

- [ ] Skin preparation and electrodes on the six sEMG sites, the DRL electrode on the forehead.
- [ ] `jtsmm emg check`: all six channels pass the lead-off check.
- [ ] Head array on the forehead band. It must not slip.
- [ ] Teeth attachment with the jaw array, fixed with the bite-registration material
      ([`op02`](op02_subject_preparation.md) §5).
- [ ] `jtsmm view`: both tags of each array are found in both cameras, both IMUs update
      smoothly when the participant moves the head, all six sEMG channels respond to opening
      and clenching. Stop `jtsmm view` before recording.
- [ ] DC lead-off detection stays on during the takes (`mcu.emg.leadoff.during_recording: true`,
      as in the recordings).
- [ ] Before each take, `jtsmm record` runs the sEMG contact check again and stops when a
      contact fails. Fix the electrode, then start the take again.

## 4. MVC take

One per participant, before the motion take.

- [ ] Experiment name of the participant set in the file in effect,
      `session.experiment.name: s01_f_99` for example. The session folders are named after it
      ([`s07` §2](../software/s07_visualization_storage.md#2-storage-layout-on-disk)), and no
      command-line option sets it. `--mvc` appends `_mvc` to the name of the MVC take. The
      analysis reads id, sex and age from the folder name
      ([your own recordings](../analysis/README.md#12-your-own-recordings)).
- [ ] `jtsmm record --mvc --subject <code>`. sEMG only, two phases of about 10 s each.
      `--subject` writes the code into `/meta` only.
- [ ] `mvc_opening` (first): the participant opens the mouth as hard as possible, without
      resistance. Without resistance the digastric reference is submaximal.
- [ ] `mvc_closing` (second): the participant clenches maximally with the teeth in contact.
- [ ] The envelopes in the viewer rise clearly above rest and do not clip.
- [ ] `jtsmm emg check` after the take: all six channels still pass the lead-off check
      ([`cv03` §7](../calibration_validation/cv03_emg_setup_mvc.md#7-validation-acceptance-criteria)).

## 5. Motion take

- [ ] `jtsmm record --subject <code>`. With the template, the take tracks the tags and walks
      through the protocol phases of `session.experiment`. Each SPACE press starts or ends a
      phase. The prompt shows what comes next.
- [ ] Landmarks (eight phases): hold the pointer tip still for 2 to 5 s between the two SPACE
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

  The incisor comes first, because JTS puts the origin of the landmark frame at the first point.
  Use the same molar in every participant. If one cannot be reached, write the tooth used into
  the note bar.
- [ ] Movements, in the order of the template and the dataset:
  1. rest, 10 s;
  2. opening and closing, 10 times;
  3. protrusion and retrusion, 10 times;
  4. left and right laterotrusion, 10 times;
  5. chewing without food, 5 times on each side;
  6. free motion, 15 s (also used to calibrate the IMUs in the analysis).

  Ask for a comfortable range and speed. Do not prescribe a pace.
- [ ] Notes at any time in the note bar of the viewer ("reports a jaw click"). They are stored
      in `/events` of the session.
- [ ] To abort, press Ctrl-C. `jtsmm record` closes the file with what was recorded. Start a new
      take.

## 6. After the takes

- [ ] A plan take (MVC and motion) stops by itself after its last phase. `jtsmm record` then
      runs the integrity check and writes `integrity.json` and `integrity.txt` into the session
      folder `~/jtsmm_data/<session_dir>/` ([`s07` §2](../software/s07_visualization_storage.md#2-storage-layout-on-disk)).
- [ ] `jtsmm integrity check --strict ~/jtsmm_data/<session_dir>` as the stricter re-check: all
      streams present, tracking quality within limits
      ([`s02` §8.5](../software/s02_data_pipeline.md), [`op03`](op03_troubleshooting.md) §5b).
- [ ] Remove the teeth attachment, the head array, then the electrodes (peel gently).
- [ ] Electrodes into the waste. Ask the participant about discomfort or skin irritation.
- [ ] Copy the session folder to the lab storage, for example
      `rsync -av ~/jtsmm_data/<session_dir>/ <backup-host>:<path>/<session_dir>/`.

## 7. End of the day

- [ ] All sessions passed `jtsmm integrity check`.
- [ ] Shut down the Pi with `sudo shutdown -h now`. The cameras go off with it.

## Things to remember

- Never leave the sEMG cables hanging near equipment on the floor. A pulled cable pulls on an
  electrode.
- The bite-registration material sets within minutes. Place the electrodes before you mix it.
- If something seems off (a smell, a reset, a tag not found after a known fix), stop and run
  `jtsmm doctor`.

## See also

[`op02` participant preparation](op02_subject_preparation.md),
[`op03` troubleshooting](op03_troubleshooting.md), [`op04` safety](op04_emg_study_safety_sop.md),
[`op05` remote viewer](op05_remote_viewer.md), [`cv03` sEMG setup and MVC](../calibration_validation/cv03_emg_setup_mvc.md).

<!-- docs-reviewed: 2026-12-17 -->
