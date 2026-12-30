<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-FileCopyrightText: 2026 David Stebich
SPDX-License-Identifier: MIT
-->

# jtsmm: the recorder on the Raspberry Pi 5

The production host package of JTS-MM. It reads the HAT over USB, runs the two triggered
cameras, writes one HDF5 session per take and checks the configuration from
[`schema/v1/`](../../schema/v1/). The names of the arrays (`MP`, `HP`, `CT`) and terms such as
PnP, Kabsch or ZUPT are explained in the [docs index](../../docs/README.md#naming-and-the-hardware-stack).

```bash
jtsmm config validate                  # strict check of the loaded configuration
jtsmm doctor                           # host pre-flight checks
jtsmm record --optical-track --optical-config software/optical/etc/optical.yaml
jtsmm integrity check --strict session.h5
```

| Package | Role |
|---------|------|
| `jtsmm/config/` | Load monolithic YAML, strict validate, registry accessors, MCU `config apply` JSON |
| `jtsmm/protocol/` | `0x55 0xAA` frame encode/decode |
| `jtsmm/capture/` | MCU reader, cameras, [`OpticalTrackBridge`](jtsmm/capture/optical_bridge.py) for `--optical-track` |
| `jtsmm/native/` | C++/libusb capture + libhdf5 writer (required for real, non-mock recording) |
| `jtsmm/sync/` | Clock alignment (`t_master_us`) |
| `jtsmm/io/` | HDF5 writer, session open/close |
| `jtsmm/cli/` | `jtsmm record`, `ct-calibrate`, `trigger`, `config {init,validate,audit,show,apply}`, `emg {check,impedance}`, `imu calibrate`, `doctor`, `info`, `integrity`, `view`/`replay` |
| `jtsmm/viewer/` | Live/replay/mock web viewer (EMG + IMU kinematics + cameras) |
| `jtsmm/imu/` | BNO085 int16→SI units and derived jaw kinematics |

## Live viewer / replay

`jtsmm view` (live), `jtsmm replay <session.h5>`, or the mock source serve a web
UI with EMG traces, per-IMU orientation (fusion quaternion) and
accelerometer / gyroscope / magnetometer / linear-acceleration strips, and a
shared 3D dual-body (cranium + mandible) scene. [`op05`](../../docs/operations/op05_remote_viewer.md)
explains how to open it from a laptop.

> **The 3D "estimated translation" trail is a drift-prone IMU estimate, not
> optical ground truth.** IMUs give orientation directly but not position.
> The relative translation is a short-term ZUPT-bounded double-integration of
> linear acceleration (auto-resets, labeled "est."). Use the optical/camera
> pipeline for measured position.

## Camera trigger only

Arm/disarm the MCU PIO trigger **without** applying config or starting EMG/IMU:

```bash
jtsmm trigger                 # trig_start using MCU's last-applied rate/pulse
jtsmm trigger --rate 30       # override rate for this start
jtsmm trigger --rate 100 --width-us 2000
jtsmm trigger --status
jtsmm trigger --stop
```

## IMU sample-rate validation

```bash
# apply a preset over J_USB1, capture, and report measured-vs-configured Hz + drops
jtsmm doctor --port /dev/jtsmm_hat imu-rates --all-presets --duration 10 \
    --report imu_rates_$(date +%F).md
# offline fallback from a recorded session:
python -m jtsmm.tools.imu_rate_report session.h5

# MP world-frame X/Y/Z from /optical (or bodies/MP):
python -m jtsmm.tools.plot_mp_trajectory session.h5
python -m jtsmm.tools.plot_mp_trajectory session.h5 --save mp_xyz.png --no-show
python -m jtsmm.tools.plot_mp_trajectory session.h5 --no-cycles --save mp_xyz.png --no-show

# Optical lock timeline and working volume:
python -m jtsmm.tools.eval_optical_session session.h5 --no-show
# Same lock / SE(3) / drop budgets as jtsmm integrity (exit 2 on errors or warnings):
python -m jtsmm.tools.eval_optical_session session.h5 --no-show --strict
jtsmm integrity check --strict session.h5   # EMG + IMU + cameras + /optical
```

## Install

Rig (Pi 5): [`scripts/install_pi.sh`](../../scripts/install_pi.sh). Development (repo root, in a venv):

```bash
pip install -e software/jtsmm -e software/optical
python -c "import jtsmm; print(jtsmm.__version__)"
```

Operator config: one file with every tunable parameter, the template
[`etc/jtsmm.yaml`](etc/jtsmm.yaml). [`scripts/install_pi.sh`](../../scripts/install_pi.sh) (or
`build_install.sh --config`) writes a copy to `~/jtsmm.yaml`.
[`s08`](../../docs/software/s08_runtime_configuration.md#which-file-is-loaded) says which file
a command loads and gives the recommended setup with that copy.

```bash
jtsmm config validate          # strict check before sessions
jtsmm config audit --strict    # parameter coverage gate
jtsmm config show --mcu-json   # inspect MCU apply payload
```

See [`docs/software/s08_runtime_configuration.md`](../../docs/software/s08_runtime_configuration.md) and [`docs/operations/op06_config_hardware_validation.md`](../../docs/operations/op06_config_hardware_validation.md).

## Native capture backend

"Native" means compiled code that runs directly on the CPU, as opposed to Python code run by
the interpreter. The native capture backend is a C++ extension module, built with CMake and
pybind11 from [`native/`](native/) and loaded by the Python package. It keeps several USB
transfers in flight and parses outside Python's global interpreter lock, so the 4-kHz sEMG
stream arrives without the jitter of the former Python reader
([`s01`](../../docs/software/s01_pi5_software_stack.md) §3.3). [`scripts/install_pi.sh`](../../scripts/install_pi.sh)
builds it. The commands below do the same by hand, for a development computer or after a change
in `native/`.

Real recording always uses the C++/libusb USB capture (`NativeCapture`) and errors without the build.
HDF5 goes through the native **libhdf5** writer (`NativeWriter`) unless `--optical-track`, CT
calibration or an experiment plan is active (then the Python `Hdf5Writer`). `host.capture.native_prefer: false`
only selects the Python writer. `JTSMM_NATIVE=0` works for `--mock` only. A real recording then errors.

```bash
# system build deps (Debian/Ubuntu/Pi OS)
sudo apt install build-essential cmake ninja-build pkg-config python3-dev libusb-1.0-0-dev libhdf5-dev

# build the extension into software/jtsmm/jtsmm/native/ (start at the repository root)
cd software/jtsmm
pip install -e ".[native]"        # pulls pybind11
./native/build.sh --python "$(command -v python)"

python -c "from jtsmm import native; print('native available:', native.is_available())"
```

## Optical tracking in a multimodal session

```bash
jtsmm record --optical-track \
  --optical-config software/optical/etc/optical.yaml
```

Or set `optical_track` and `optical_config` under `session:`
([`s08`](../../docs/software/s08_runtime_configuration.md#session) lists every `session` key).

ArUco runs on a half-res picamera2 **lores** stream so camera metadata and `/optical/` stay near trigger rate.
Poses that fail PnP RMS / Kabsch / SE(3) are stored as NaN. Per-row `n_tags` / RMS live under `/optical/quality/`.
See [`docs/software/s03_camera_pipeline.md`](../../docs/software/s03_camera_pipeline.md), [`docs/software/s02_data_pipeline.md`](../../docs/software/s02_data_pipeline.md) §8.5, and [`software/optical/README.md`](../optical/README.md).

## CT tip pivot calibration

The tip of the pointer (calibration tool, CT) is removable, so its offset in the pointer's body
frame changes whenever the tip is refitted. Calibrate it after the camera calibration, with the
tip in the pivot cup (`hardware/mechanical/parts/ct_calibrater/`):

1. Run `jtsmm ct-calibrate` on the Pi. It serves the live picture with the detected tags on
   port 5000. Open it on the laptop through `ssh -L 5000:127.0.0.1:5000 pi@jtsmm.local` at
   `http://localhost:5000/`. The status bar shows `CT=OK` while the pointer is tracked.
2. Seat the tip in the cup. Tilt the pointer to a new orientation, hold still and press SPACE
   in the terminal. The terminal prints the pose (at most 3 s later) or `CT not visible`, then
   SPACE again. Tilt in two directions. The terminal warns when the poses are too similar.
   Q or ESC aborts.
3. After `ct_calibration_n_poses` poses (20 by default, at least 3) the tip is fitted by least
   squares. The worst pose is dropped while its residual exceeds 4 mm, keeping at least half of
   the poses. With an RMS of at most 5 mm the tip goes to the reusable file
   `ct_tip_calibration`. A larger RMS keeps it only in this session folder, so repeat the
   calibration.

`jtsmm ct-calibrate --persist-ct-calibration` also keeps the poses and frames. In a recording,
`session.ct_calibration: true` (or `--ct-calibration`) runs the same steps before the take
(keys in [`s08`](../../docs/software/s08_runtime_configuration.md#session)).

Later takes (no re-calib): set `ct_calibration: false` and keep the same
`ct_tip_calibration` path. The tip offset is loaded and applied to
`/optical/pose_ct`. Each calib also writes a copy into the session dir as
`ct_tip_calibration.json`. With `persist_ct_calibration: true` (or
`--persist-ct-calibration`), SPACE poses and camera frames are also written
under `ct_calibration_recordings_dir` (default
`~/experiments/5_2_1_pivot_calibration_repeatability/recordings`, leaf folder
`{experiment_slug}_{timestamp}`).

The default folders under `~/experiments/` on the recorder Pi keep the earlier names of the
method studies (`5_2_1_pivot_calibration_repeatability` is now
[`experiments/system_checks/pivot_calibration_repeatability/`](../../experiments/system_checks/pivot_calibration_repeatability/README.md),
`5_2_2_imu_optical_handeye` is
[`experiments/system_checks/imu_optical_handeye/`](../../experiments/system_checks/imu_optical_handeye/README.md)),
so recordings outside the repository stay where they were before the folders moved to
`system_checks/` ([`docs/MOVED.md`](../../docs/MOVED.md)).

## IMU mounting calibration (hand-eye)

`jtsmm imu calibrate --mode record` captures optical + IMU figure-eights (EMG
off) and fits `R_mount`. With `persist_imu_calibration: true` (the template default, or
`--persist-imu-calibration`), the session plus `imu_mounting.json` (`R_mount`,
`n_pairs`, RMS, `run`) are copied under `imu_calibration_recordings_dir`
(default `~/experiments/5_2_2_imu_optical_handeye/recordings`). Extra takes of
the same rigid pair feed the **repeatability** eval. One operational
cal after each remount is enough. Eval:
`python experiments/system_checks/imu_optical_handeye/eval_handeye.py` (from the repository root).

## Experiment phases (interactive SPACE)

`session.use_experiment_plan: true` walks the phases of `session.experiment.phases` in the
loaded configuration (the template lists rest, open_close, protrusion_retrusion, left_right,
chewing and free_motion). `session.mvc: true` (or `--mvc`) records the sEMG MVC take instead.
Keys: [`s08`](../../docs/software/s08_runtime_configuration.md#session).

```bash
# Motion battery + landmark calibration
jtsmm record --use-experiment-plan \
  --optical-track \
  --optical-config software/optical/etc/optical.yaml

# Separate EMG MVC take (opening then closing SPACE)
jtsmm record --mvc
```

Or `--no-use-experiment-plan` to record without walking phases even if the YAML switch is on. Optional `--experiment-plan <json>` overrides `session.experiment`. `--mvc` cannot be combined with `--use-experiment-plan`.

Capture **keeps running** between SPACE presses on a motion plan. Landmark digitization is inserted before motion. MVC is a **separate** `--mvc` recording (EMG only: cameras and ArUco off). Edges are stamped onto MCU `t_master_us` under `/events` and `/phases`. The default 10 s timed-capture duration does **not** apply while walking phases. Optional `--duration` is a safety timeout only. Optional JTS sidecar: `<session>/<slug>_jts_config.json` (motion/optical takes).

C/C++ layout and Doxygen comment conventions: [`docs/software/s09_c_cpp_api_comments.md`](../../docs/software/s09_c_cpp_api_comments.md) (`cd native && doxygen Doxyfile`).

## See also

Up: [`software/`](../README.md). Firmware: [`firmware/jtsmm/`](../../firmware/jtsmm/README.md).
Operations: [`op01_setup_checklist.md`](../../docs/operations/op01_setup_checklist.md). Data format:
[`s02_data_pipeline.md`](../../docs/software/s02_data_pipeline.md).
