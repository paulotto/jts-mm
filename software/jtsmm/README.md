<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-FileCopyrightText: 2026 David Stebich
SPDX-License-Identifier: MIT
-->

# jtsmm: the recorder on the Raspberry Pi 5

This package records a session. It reads the HAT, runs the two cameras, shows the signals live and writes
one `session.h5` per recording. It also checks the settings before and the data after each recording.

## Install

- **On the Raspberry Pi**, follow the
  [software setup](../../docs/software/s01_pi5_software_stack.md#9-install-procedure). It includes the
  camera packages and the native capture backend.
- **On a PC**, for replay, checks and development, follow [`software/`](../README.md#install).

## Record

Start the Python environment first, `source ~/jtsmm/venv/bin/activate`.

```bash
jtsmm config validate      # checks the settings and prints the file it used
jtsmm doctor               # checks HAT, cameras and system
jtsmm record               # records with the protocol of the settings file
jtsmm integrity check --strict ~/jtsmm_data/<session_dir>/session.h5
```

The settings are explained in
[`s08`](../../docs/software/s08_runtime_configuration.md#which-file-is-loaded), a full session with a
participant in the [setup checklist](../../docs/operations/op01_setup_checklist.md).

| Command | Purpose |
|---|---|
| `jtsmm record` | record a session |
| `jtsmm view`, `jtsmm replay` | live view without recording, view of a stored session |
| `jtsmm emg check`, `jtsmm emg impedance` | electrode contact and noise |
| `jtsmm ct-calibrate` | position of the pointer tip (below) |
| `jtsmm imu calibrate` | mounting rotation of the IMUs (below) |
| `jtsmm trigger` | camera trigger alone, `--rate 30`, `--status`, `--stop` |
| `jtsmm doctor imu-rates` | delivered rates of the IMUs |
| `jtsmm integrity check` | data check of a stored session |
| `jtsmm config`, `jtsmm info` | settings, firmware version |

## Experiment phases

The recorder guides the operator through the protocol. SPACE starts and ends each phase, and the recording
runs on in between.

1. The landmarks of the head and jaw are marked with the pointer.
2. The motion phases of `session.experiment` follow. The template has rest, opening and closing, protrusion
   and retrusion, left and right, chewing, and free motion.
3. The times of the phases are stored in `/events` and `/phases`.

The reference contractions of the sEMG are a separate recording without cameras, `jtsmm record --mvc`.
`--no-use-experiment-plan` records without phases for `--duration` seconds.

## Live viewer / replay

`jtsmm record` prints an address. Open it in the browser of the laptop
([`op05`](../../docs/operations/op05_remote_viewer.md)).

> [!NOTE]
> The "estimated translation" in the 3D view comes from the IMUs alone and drifts. It is only a visual aid.
> The measured position comes from the cameras.

## Optical tracking in a multimodal session

Tag tracking is on by default. The poses are in `/optical` of the session, invalid ones as NaN
([`s03`](../../docs/software/s03_camera_pipeline.md)). It needs a camera calibration
([`cv01`](../../docs/calibration_validation/cv01_camera_calibration.md)).

```bash
python -m jtsmm.tools.eval_optical_session session.h5 --no-show   # report on the poses
python -m jtsmm.tools.plot_mp_trajectory session.h5               # path of the jaw array
```

## CT tip pivot calibration

The pointer (CT) touches the landmarks with its tip, but the cameras see only its tags. This calibration
finds where the tip is relative to the tags. When the tip stays at one point and the pointer tilts, only
one position of the tip fits all poses. The calibration computes it by least squares.

Do it on first use, after the camera calibration, and whenever the tip was refitted.

**You need** the calibrated cameras, the pointer with its tip, and the pivot cup
(`hardware/mechanical/parts/ct_calibrater/`), fixed on the table.

1. Run `jtsmm ct-calibrate` on the Pi.
2. On the laptop, run `ssh -L 5000:127.0.0.1:5000 pi@jtsmm.local` and open `http://localhost:5000/`. You see
   the camera image with the detected tags. The status shows `CT=OK` while the pointer is tracked.
3. Put the tip into the cup.
4. Tilt the pointer to a new direction, hold it still and press SPACE in the terminal of the Pi. The
   terminal prints the pose. If it prints `CT not visible`, turn the tags to the cameras and press SPACE
   again.
5. Repeat step 4 until all 20 poses are taken. Tilt in two directions. The terminal warns when the poses
   are too similar. Q or ESC aborts.

**Check.** The terminal prints the residual (RMS). Up to 5 mm the result is saved in `ct_tip_calibration`
and used from then on. Above 5 mm it is kept only with this session, so repeat the calibration.

The fit drops the worst pose while its residual is above 4 mm and keeps at least half of the poses. The
settings are in [`s08`](../../docs/software/s08_runtime_configuration.md#session).

## IMU mounting calibration (hand-eye)

This calibration finds how each IMU is turned on its array. Do it once and again after an IMU was
remounted. The idea is explained in [`s05` §3](../../docs/software/s05_imu_processing.md#3-mounting-transform), the
steps and limits in [`cv02` §6](../../docs/calibration_validation/cv02_imu_calibration.md).

```bash
jtsmm imu calibrate --mode record     # move each array in figure eights in front of the cameras
```

The command also computes the rotation and prints whether it was accepted. An accepted result is used from
then on.

Every recording is also copied to `~/experiments/5_2_2_imu_optical_handeye/recordings`. Keep these copies,
because the analysis reads the mounting of each date from them.
[`imu_optical_handeye/`](../../experiments/system_checks/imu_optical_handeye/README.md) evaluates how well
repeated calibrations agree.

## Native capture backend

The HAT sends 4000 sEMG samples per second and channel. Python alone reads them too unevenly, so a
compiled C++ module reads the USB stream. A real recording does not start without it. The installer of the
Pi builds it. Build it by hand on another computer or after a change in [`native/`](native/).

1. Install the build tools.

   ```bash
   sudo apt install build-essential cmake ninja-build pkg-config python3-dev libusb-1.0-0-dev libhdf5-dev
   ```

2. Build the module, from the repository root with the Python environment started.

   ```bash
   pip install -e "software/jtsmm[native]"
   software/jtsmm/native/build.sh --python "$(command -v python)"
   ```

3. Check it. The command prints `native available: True`.

   ```bash
   python -c "from jtsmm import native; print('native available:', native.is_available())"
   ```

## Where it is in the code

| Folder in `jtsmm/` | Content |
|---|---|
| `cli/` | commands |
| `config/` | settings file, checks, transfer to the HAT |
| `capture/`, `native/` | HAT, cameras, tag tracking |
| `protocol/` | format of the USB records |
| `sync/` | time of the camera frames |
| `io/` | writer and reader of `session.h5` |
| `integrity/`, `doctor/` | checks after and before a recording |
| `viewer/` | live viewer |
| `emg/`, `imu/` | signal functions |

## See also

Up: [`software/`](../README.md). Firmware: [`firmware/jtsmm/`](../../firmware/jtsmm/README.md).
Data format: [`s02`](../../docs/software/s02_data_pipeline.md#8-hdf5-schema). Help:
[`op03`](../../docs/operations/op03_troubleshooting.md).
