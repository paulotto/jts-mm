<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: MIT
-->

# platform/

This folder sets up the chip itself, with its clocks, buses, interrupts, buffers and USB.

| File | Role |
|---|---|
| `platform_config.c` | system settings, applied first |
| `spi_dma.c` | fast reads of the sEMG converter |
| `i2c_dma.c` | fast reads of the IMUs |
| `dma_irq.c`, `gpio_irq.c` | shared interrupts |
| `usb/usb_descriptors.c` | USB description of the HAT (serial port and data stream) |

## See also

Up: [`firmware/jtsmm/`](../../README.md). Build and tests: [Build](../../README.md#build),
[Tests](../../README.md#tests), [`tests/`](../../tests/README.md).

<!-- docs-reviewed: 2026-12-30 -->
