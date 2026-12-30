<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: MIT
-->

# domain/

This folder holds the settings of sEMG, IMUs and trigger, with their defaults, presets and checks.

| File | Role |
|---|---|
| `config_defaults.c` | boot defaults |
| `emg_config.c` | sEMG settings |
| `imu_config.c` | IMU settings |
| `imu_timing.c` | time stamps of the IMU samples |
| `bno085_reports.c` | list of the reports of the IMU |
| `trigger_config.c` | settings of the camera trigger |

`runtime/config_apply.c` applies the settings in the order platform, sEMG, jaw IMU, head IMU, trigger.

## See also

Up: [`firmware/jtsmm/`](../../README.md). Build and tests: [Build](../../README.md#build),
[Tests](../../README.md#tests), [`tests/`](../../tests/README.md).

<!-- docs-reviewed: 2026-12-30 -->
