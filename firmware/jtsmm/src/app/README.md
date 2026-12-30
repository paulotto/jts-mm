<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: MIT
-->

# app/

Boot, dual-core orchestration, fault handling and the self-test.

| File | Role |
|---|---|
| `main.c` | entry point on physical core 0 (the Pico SDK boot core). Initializes USB and fault handling, then hands off to the comms core |
| `sensor_core.c` | the only sensor producer, launched on physical core 1 with `multicore_launch_core1()`. Owns the sEMG SPI and the IMU I2C and is the only writer to the sEMG and IMU rings |
| `comms_core.c` | the only consumer, on physical core 0 (`comms_core_main`). Drains the rings to the USB vendor bulk endpoint, handles CDC commands and configuration, and runs the 1 Hz housekeeping |
| `fault.c` | HardFault SOS on LED_FAULT, reset reason (`info` answers `last reset:`), optional hardware watchdog (`-DJTSMM_WATCHDOG_MS=4000`, default 0 is off) |
| `selftest.c` | the `selftest` bench command |

The file names follow the logical role, not the physical core number. The mapping table is in
[`h05` §3](../../../../docs/hardware/h05_sensor_pipeline_architecture.md#3-dual-core-model-and-the-core-naming-trap).

## See also

Up: [`firmware/jtsmm/`](../../README.md). Build and tests: [Build](../../README.md#build),
[Tests](../../README.md#tests), [`tests/`](../../tests/README.md).

<!-- docs-reviewed: 2026-12-17 -->
