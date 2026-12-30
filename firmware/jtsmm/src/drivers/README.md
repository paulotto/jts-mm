<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: MIT
-->

# drivers/

This folder talks to the parts on the board. It knows no presets. The helpers for SPI and I2C are in
`platform/`.

| File | Role |
|---|---|
| `ads1299.c` | ADS1299 sEMG converter |
| `bno085.c`, `imu_bus.c` | BNO085 IMUs and their bus |
| `trigger_pio.c`, `trigger_timing.c` | camera trigger pulses |
| `led_flash_pio.c` | sync LED for webcams. The board has no driver for it |
| `panel.c` | panel LEDs and buttons |

The sync LED is explained in
[`h06` §4](../../../../docs/hardware/h06_synchronization.md#4-sync-led-for-webcams-track-a-not-built). Despite
its name the file uses a timer.

## See also

Up: [`firmware/jtsmm/`](../../README.md). Build and tests: [Build](../../README.md#build),
[Tests](../../README.md#tests), [`tests/`](../../tests/README.md).

<!-- docs-reviewed: 2026-12-30 -->
