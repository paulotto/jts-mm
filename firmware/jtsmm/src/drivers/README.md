<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: MIT
-->

# drivers/

Thin hardware access without profile logic, refactored from the bring-up firmware. The SPI and
I2C DMA helpers are in `platform/`.

| File | Role |
|---|---|
| `ads1299.c` | ADS1299 sEMG converter (registers in `include/jtsmm/drivers/ads1299_regs.h`) |
| `bno085.c`, `imu_bus.c` | BNO085 IMUs and their bus |
| `trigger_pio.c`, `trigger_timing.c` | camera trigger on PIO and the arithmetic of its templates |
| `led_flash_pio.c` | flasher of the webcam sync LED (Track A). Firmware only, no LED driver on the board ([`h06` §4](../../../../docs/hardware/h06_synchronization.md#4-sync-led-for-webcams-track-a-not-built)). Timer-driven, despite the name |
| `panel.c` | panel LEDs and buttons |

## See also

Up: [`firmware/jtsmm/`](../../README.md). Build and tests: [Build](../../README.md#build),
[Tests](../../README.md#tests), [`tests/`](../../tests/README.md).

<!-- docs-reviewed: 2026-12-17 -->
