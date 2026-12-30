<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: MIT
-->

# platform/

RP2350 system configuration (clocks, SPI, I2C, USB, PIO, interrupts, buffers).

| File | Role |
|---|---|
| `platform_config.c` | platform settings, applied before the domain blocks |
| `spi_dma.c` | ADS1299 SPI with DMA |
| `i2c_dma.c` | BNO085 I2C and SHTP reads with DMA |
| `dma_irq.c`, `gpio_irq.c` | shared interrupt dispatch |
| `usb/usb_descriptors.c` | USB descriptors (CDC and vendor bulk) |

## See also

Up: [`firmware/jtsmm/`](../../README.md). Build and tests: [Build](../../README.md#build),
[Tests](../../README.md#tests), [`tests/`](../../tests/README.md).

<!-- docs-reviewed: 2026-12-17 -->
