<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: MIT
-->

# domain/

Catalogs, profile resolution and the configuration apply of each subsystem.

| File | Role |
|---|---|
| `config_defaults.c` | boot defaults |
| `emg_config.c` | sEMG configuration (checks in `include/jtsmm/domain/emg_config_check.h`) |
| `imu_config.c`, `imu_timing.c` | IMU configuration and IMU sample timestamps |
| `bno085_reports.c` | BNO085 report catalog |
| `trigger_config.c` | camera-trigger configuration |

`runtime/config_apply.c` applies the blocks in the order platform, emg, imu_mta, imu_cra,
trigger.

## See also

Up: [`firmware/jtsmm/`](../../README.md). Build and tests: [Build](../../README.md#build),
[Tests](../../README.md#tests), [`tests/`](../../tests/README.md).

<!-- docs-reviewed: 2026-12-17 -->
