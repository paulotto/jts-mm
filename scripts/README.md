<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# Scripts

Helper scripts for setup, flashing, bench tests, papers and pictures. Run them from the repository root.
Python scripts use the environment `software/jtsmm/.venv` ([install](../software/README.md#install)) and
print their options with `--help`.

**Most used**

```bash
./scripts/install_pi.sh        # install the recorder on the Raspberry Pi
./scripts/install_openocd.sh   # once, the flashing tool
./scripts/flash_swd.sh         # flash the firmware
```

## Contents

### Raspberry Pi setup

| Script | Purpose |
|---|---|
| [`install_pi.sh`](install_pi.sh) | install the recorder on a Raspberry Pi 5 from this checkout (calls `build_install.sh`) |
| [`build_install.sh`](build_install.sh) | the installer behind it, with more options |
| [`install_udev.sh`](install_udev.sh) | fixed device name and access rights of the HAT |
| [`pi_tune.sh`](pi_tune.sh) | user groups, CPU governor and USB current of the Pi |
| [`pi_network.sh`](pi_network.sh), [`pi_wifi.sh`](pi_wifi.sh), [`pi_wifi_lib.sh`](pi_wifi_lib.sh) | host name, firewall and Wi-Fi. Wi-Fi off during bench recordings |
| [`set_config_value.py`](set_config_value.py) | set one value in `jtsmm.yaml` and keep its comments |
| [`sync_config_template.py`](sync_config_template.py) | check that the settings template lists every key |
| [`test_build_install.sh`](test_build_install.sh), [`test_pi_wifi_lib.sh`](test_pi_wifi_lib.sh) | tests of the installer and the Wi-Fi helpers |

### Firmware

| Script | Purpose |
|---|---|
| [`install_openocd.sh`](install_openocd.sh) | install the flashing tool OpenOCD with RP2350 support |
| [`flash_swd.sh`](flash_swd.sh) | flash the firmware with the Debug Probe |
| [`dev/generate_compile_commands.sh`](dev/generate_compile_commands.sh) | help files for C/C++ editors |

### Recording checks

| Script | Purpose |
|---|---|
| [`check_session_integrity.sh`](check_session_integrity.sh) | data check of recorded sessions |
| [`led_panel.sh`](led_panel.sh) | test of the panel LEDs |
| [`hil/run_bench.sh`](hil/run_bench.sh), [`hil/run_bench_hw.sh`](hil/run_bench_hw.sh) | test of the firmware build, and of a HAT over USB |

### Bench measurements

| Script | Purpose |
|---|---|
| [`bench/emg_noise_bench.py`](bench/emg_noise_bench.py) | sEMG noise of each channel with shorted inputs |
| [`bench/emg_impedance_bench.py`](bench/emg_impedance_bench.py) | impedance measurement against known resistors |
| [`bench/fw120_imu_bench.py`](bench/fw120_imu_bench.py) | test of firmware 1.2.0 with both IMUs, runs on the recorder Pi |
| [`bench/pivot_simultaneous_bench.py`](bench/pivot_simultaneous_bench.py) | pointer calibration recorded by JTS-MM and Qualisys at once |

The noise, impedance and pivot benches write the tables in
[`hardware/bench/tables/`](../hardware/bench/tables/) that the papers cite.

### Papers and documentation

| Script | Purpose |
|---|---|
| [`paper/build_supplementary_results.py`](paper/build_supplementary_results.py) | build `experiments/*/supplementary_results/` from the paper exports |
| [`docs_pdf/build_docs_pdf.py`](docs_pdf/build_docs_pdf.py) | the whole documentation as one PDF, with link checks |

### Audits

[`audit_recompute/`](audit_recompute/) computes the numbers of the papers again with independent code. These
are the main scripts.

| Script | Purpose |
|---|---|
| `recompute.py`, `recompute_used.py` | recompute the main numbers, and all numbers of a manuscript |
| `compare_units.py` | compare two sets of results |
| `code_equivalence.py` | test whether two versions of the code compute the same |
| `seed_robustness.py` | effect of the random seed on the numbers |
| `paper_macros.py`, `results_vs_export.py` | numbers a manuscript uses, and whether they match the export |
| `j*.py`, `vd*.py` and others | added analyses, each with an entry in the change log of its study |

### README media

[`media/`](media/README.md) makes the figures, GIFs and videos of the READMEs. Its script `parts.py` uses the
environment `hardware/mechanical/.venv`.

## See also

Up: [repository overview](../README.md). Packages: [`software/`](../software/README.md).
Firmware: [`firmware/jtsmm/`](../firmware/jtsmm/README.md).
