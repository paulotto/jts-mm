<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# Scripts

Helper scripts around the packages, grouped by purpose. Run them from the repository root.
Python scripts use the venv `software/jtsmm/.venv` and print their options with `--help`.
Two exceptions: `media/parts.py` uses the venv of the mechanical parts
(`hardware/mechanical/.venv`), and `bench/fw120_imu_bench.py` runs on the recorder Pi with the
recorder's venv.

## Contents

### Raspberry Pi setup

| Script | Purpose |
|---|---|
| [`install_pi.sh`](install_pi.sh) | install the recorder on a Raspberry Pi 5 from this checkout (calls `build_install.sh`) |
| [`build_install.sh`](build_install.sh) | build and install the host stack, optionally the firmware and the Pi tuning |
| [`install_udev.sh`](install_udev.sh) | udev rules for the stable `/dev/jtsmm_hat` link and libusb access |
| [`pi_tune.sh`](pi_tune.sh) | groups, CPU governor and USB current of the Pi (sourced by `build_install.sh --pi-tune`) |
| [`pi_network.sh`](pi_network.sh), [`pi_wifi.sh`](pi_wifi.sh), [`pi_wifi_lib.sh`](pi_wifi_lib.sh) | hostname, mDNS, firewall and Wi-Fi profiles, Wi-Fi off for RF-quiet recordings |
| [`set_config_value.py`](set_config_value.py) | set one value in `jtsmm.yaml` and keep its comments |
| [`sync_config_template.py`](sync_config_template.py) | check the template `etc/jtsmm.yaml` against the schema and the coverage list |
| [`test_build_install.sh`](test_build_install.sh), [`test_pi_wifi_lib.sh`](test_pi_wifi_lib.sh) | tests of the installer (temporary home) and of the Wi-Fi helpers (mocked) |

### Firmware

| Script | Purpose |
|---|---|
| [`install_openocd.sh`](install_openocd.sh) | install the Raspberry Pi OpenOCD with RP2350 support to `~/pico/openocd/` |
| [`flash_swd.sh`](flash_swd.sh) | flash `jtsmm.elf` over SWD with the Raspberry Pi Debug Probe |
| [`dev/generate_compile_commands.sh`](dev/generate_compile_commands.sh) | `compile_commands.json` for clangd in each C/C++ project |

### Recording checks

| Script | Purpose |
|---|---|
| [`check_session_integrity.sh`](check_session_integrity.sh) | validate recorded `session.h5` files with the checker of `jtsmm record` |
| [`led_panel.sh`](led_panel.sh) | walk the panel LEDs of the HAT over the serial port |
| [`hil/run_bench.sh`](hil/run_bench.sh), [`hil/run_bench_hw.sh`](hil/run_bench_hw.sh) | firmware build smoke test and the hardware bench matrix over USB |

### Bench measurements

| Script | Purpose |
|---|---|
| [`bench/emg_noise_bench.py`](bench/emg_noise_bench.py) | sEMG noise with shorted inputs per channel, against the pre-take check limits |
| [`bench/emg_impedance_bench.py`](bench/emg_impedance_bench.py) | scale of the electrode-impedance measurement against known resistors |
| [`bench/fw120_imu_bench.py`](bench/fw120_imu_bench.py) | bench test of HAT firmware 1.2.0 with both IMUs (takes, integrity check, timestamp counters) |
| [`bench/pivot_simultaneous_bench.py`](bench/pivot_simultaneous_bench.py) | the pivot calibration of the pointer recorded by JTS-MM and Qualisys at once, residuals per system (VD46) |

The noise, impedance and pivot benches write the tables in
[`hardware/bench/tables/`](../hardware/bench/tables/) that the papers cite.

### Papers and documentation

| Script | Purpose |
|---|---|
| [`paper/build_supplementary_results.py`](paper/build_supplementary_results.py) | build `experiments/*/supplementary_results/` from the paper exports |
| [`docs_pdf/build_docs_pdf.py`](docs_pdf/build_docs_pdf.py) | every markdown file of the repository as one typeset PDF book, with link and consistency checks |

### Audits

[`audit_recompute/`](audit_recompute/) recomputes paper numbers with independent code and
compares runs. The main entry points are these.

| Script | Purpose |
|---|---|
| `recompute.py`, `recompute_used.py` | independent recomputation of the headline numbers, and of every macro a manuscript uses |
| `compare_units.py` | per-unit comparison of two result stores (every stage, participant and cohort unit) |
| `code_equivalence.py` | whether the analysis code at HEAD is the same program as at a pinned commit |
| `seed_robustness.py` | seed robustness of the paper numbers |
| `paper_macros.py`, `results_vs_export.py` | the macros a manuscript uses, and a manuscript's `results/` folder against its export |
| `j*.py`, `vd*.py` and the other scripts | added analyses and checks, each with an entry in the change log of its study |

Their default snapshots are the pins of the paper sets (`_pins.py`).

### README media

[`media/`](media/README.md) makes the figures, GIFs and videos of the READMEs in
[`docs/media/`](../docs/media/) (`make -C scripts/media all`). Some of them need the pinned
result stores and paper exports, which come with the data. Its README names the targets that
rebuild from the repository alone.

## See also

Up: [repository overview](../README.md). Packages: [`software/`](../software/README.md).
Firmware: [`firmware/jtsmm/`](../firmware/jtsmm/README.md).
