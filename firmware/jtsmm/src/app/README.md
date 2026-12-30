<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: MIT
-->

# app/

This folder starts the firmware, runs the two processor cores and handles faults.

| File | Role |
|---|---|
| `main.c` | start of the program |
| `sensor_core.c` | reads the sEMG converter and the IMUs, on physical core 1 |
| `comms_core.c` | sends the records, handles commands and settings, on physical core 0 |
| `fault.c` | SOS blinking after a crash, reason of the last restart, optional watchdog |
| `selftest.c` | the command `selftest` |

Only the sensor core writes into the buffers, and only the comms core reads them. The watchdog is off by
default and is switched on with `-DJTSMM_WATCHDOG_MS=4000`.

The file names follow the task, not the number of the core. The table of both is in
[`h05` §3](../../../../docs/hardware/h05_sensor_pipeline_architecture.md#3-dual-core-model-and-the-core-naming-trap).

## See also

Up: [`firmware/jtsmm/`](../../README.md). Build and tests: [Build](../../README.md#build),
[Tests](../../README.md#tests), [`tests/`](../../tests/README.md).

<!-- docs-reviewed: 2026-12-30 -->
