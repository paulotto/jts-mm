<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# h08 — RP2350 flashing and debugging (SWD)

How to load firmware onto the RP2350A microcontroller of the HAT, over SWD with the Raspberry Pi
Debug Probe or over USB with the UF2 bootloader. Read it before the first flash of a new board
and when a board no longer answers over USB. The firmware build is in the
[firmware README](../../firmware/jtsmm/README.md#build).

## At a glance

| Item | On revision 0.0.1 |
|------|-------------------|
| Debug socket | `J_SWD1`, JST-SH 3-pin, top side. Pin 1 DGND, pin 2 SWCLK, pin 3 SWDIO |
| Probe | Raspberry Pi Debug Probe (catalog D-03) with its 3-wire JST cable |
| Pin order | **differs from the Debug Probe cable**, swap two contacts in the cable (§2) |
| Power | 5 V on the Pi header (the Pi, or a bench supply), not from the debug cable or the USB-C socket (§3) |
| Script | `./scripts/flash_swd.sh` from the repository root (§6.2) |
| Without probe | UF2 over the HAT's USB-C with `SW_BOOTSEL1` and `SW_RESET1` (§6.2) |
| Sign of life | the production firmware blinks the green heartbeat LED `LED_HB1` |

## 1. What SWD is

SWD (Serial Wire Debug) is the two-wire debug interface of Arm Cortex-M cores, here the two
Cortex-M33 cores of the RP2350. The debugger clocks SWCLK and moves data on SWDIO. With a common
ground that makes three wires. The chip is powered by its own board while the probe writes the
external flash. The RP2350's RISC-V debug mode is not used here.

## 2. Three pins vs ten pins (do not confuse them)

The Raspberry Pi Debug Probe uses a 3-wire cable with GND, SWCLK and SWDIO and no supply line. It
ships with three versions of it: JST-SH to JST-SH (for `J_SWD1`), JST-SH to 0.1″ sockets and
JST-SH to 0.1″ pins. The 10-pin 1.27 mm Arm debug header is a different standard that the HAT
does not have (§4.3).

> **As built: the pin order of `J_SWD1` differs from the probe cable.** `J_SWD1` has
> pin 1 = DGND, pin 2 = SWCLK, pin 3 = SWDIO. The Debug Probe's JST cable has SWCLK on pin 1
> and GND on pin 2 (SWDIO on pin 3 in both). Swap the contacts of pins 1 and 2 in one housing
> of the JST-to-JST cable (lift the latch, pull, swap), or use the cable with 0.1″ sockets and
> three jumper wires to a JST-SH lead. The keyed plug cannot be turned around. A later board
> revision swaps the pins ([`IMPROVEMENTS.md`](../../IMPROVEMENTS.md)).

## 3. How +3V3D is provided (not over the debug cable)

```text
  Pi 5 V (header) → +5V_IN → U_DLDO1 (TPS73633) → +3V3D → RP2350A, flash, ...
```

`+3V3D` also feeds the RP2350's on-chip switching regulator, which makes the 1.1 V core supply
`DVDD` through the inductor `L2` ([MCU walkthrough §1.1](h05_mcu_schematic_build_guide.md)).
There is no separate rail to supply during flashing.

1. Mount the HAT on the Pi 5 and switch the Pi on. The HAT has no power input of its own. On
   the bench, 5 V from a bench supply on header pins 2 and 4 works as well, with the HAT off
   the Pi ([`h02`](h02_custom_hat_shield.md#12-bring-up-bench-script) §12).
2. Check `+3V3D` ≈ 3.3 V at `TP_3V3D1` (or `J_IMU_MTA1` pin 1 against pin 2). `DVDD` has no
   test pad ([MCU walkthrough §1.6b](h05_mcu_schematic_build_guide.md)).
3. Connect the Debug Probe's USB to the computer and its cable (with the swapped contacts) to
   `J_SWD1`. The probe's GND must reach the HAT's DGND.
4. Flash (§6.2).

## 4. What is on the PCB

### 4.1 Required for flash and run

| Part | Connection |
|------|------------|
| `U_MCU1` RP2350A, `U_FLASH1` W25Q128JVP (16 MiB) | QSPI. The program sits in the external flash |
| `L2` 3.3 µH, `Y1` 12 MHz | core regulator inductor, crystal |
| `SW_BOOTSEL1` | `QSPI_SS` through `R17` (1 kΩ) to ground, selects the UF2 bootloader at reset |
| `SW_RESET1` | `RUN` |
| `J_USB1` USB-C | USB D+ / D− through `U_USB_ESD1`. VBUS does not power the board |
| `J_SWD1` | SWCLK (pin 24), SWDIO (pin 25), DGND |
| `LED_HB1` | GPIO15 through `R41` (470 Ω), heartbeat of the firmware |

### 4.2 SWD breakout

The board has a JST-SH 3-pin socket (`J_SWD1`, SM03B-SRSS-TB, horizontal), which takes the
JST-to-JST cable. Three 2.54 mm pins or sockets would take the other two cables. For a new
design, put SWCLK on pin 1, GND on pin 2 and SWDIO on pin 3, the order of the Debug Probe cable,
and print pin 1 and the net names on the silkscreen.

> **Erratum RP2350-E9.** An input with the internal pull-down enabled can latch at about 2.2 V.
> The HAT does not rely on internal pull-downs
> ([MCU walkthrough §1.4](h05_mcu_schematic_build_guide.md#14-buttons--run-bootsel-user-rp2350-minimal-pattern)).

### 4.3 Optional: 2×5 Arm debug header (10 pins)

Not on the board and not needed for the Debug Probe. It only helps with a 10-pin ribbon to
another CMSIS-DAP probe. If a later revision adds one (1.27 mm pitch), wire pin 1 VTref to
`+3V3D` (sense only), 2 SWDIO, 4 SWCLK, 3/5/9 GND and 10 nRESET to `RUN`. Leave 6 (SWO) and 8
open. Pin 7 is the key.

## 5. Pinout reference

| `J_SWD1` pin | Net | RP2350A pin | Debug Probe cable pin |
|--------------|-----|-------------|-----------------------|
| 1 | DGND | ground | 2 (GND) |
| 2 | SWCLK | 24 | 1 (SWCLK) |
| 3 | SWDIO | 25 | 3 (SWDIO) |

SWCLK and SWDIO are dedicated pins, not GPIOs ([`h05`](h05_microcontroller_firmware.md) §1.1).

## 6. Two ways to load firmware

| Method | When | Needs |
|--------|------|-------|
| A. SWD | first bring-up, debugging, USB not working | powered HAT, Debug Probe, RP2350-aware OpenOCD |
| B. UF2 | updates once USB works | powered HAT, USB-C cable, the two buttons |

Both write the external flash. After a reset the RP2350A boots from it.

### 6.1 Build firmware

Build with pico-sdk 2.2.0 as in the [firmware README](../../firmware/jtsmm/README.md#build). It
writes `firmware/jtsmm/build/jtsmm.elf` (SWD) and `build/jtsmm.uf2` (UF2).

### 6.2 Flash to the HAT

SWD needs an OpenOCD that knows the RP2350. The `openocd` package of the distribution is too
old. `scripts/install_openocd.sh` installs the Raspberry Pi build (from the `pico-sdk-tools`
releases) once to `~/pico/openocd/`. Then, from the repository root, with the HAT powered (§3)
and the probe on `J_SWD1`:

```bash
./scripts/flash_swd.sh
```

The script programs `jtsmm.elf`, verifies it and resets the chip. It tries the SWD clock at
1000, 500, 100 and 1000 kHz in turn. If all fail, it prints the usual fixes (power, ground, the
swapped cable contacts, a lower speed, probe firmware, rescue, UF2).

| Option | Effect |
|--------|--------|
| `--speed N` | SWD clock in kHz instead of the list above |
| `--rescue` | uses `target/rp2350-rescue.cfg`, for a chip stuck in a bad flash state (try with `--speed 100`) |
| `--reset` | only resets the chip so it boots from flash, no programming |
| `OPENOCD` | path of the `openocd` binary (default `~/pico/openocd/openocd`) |
| `OPENOCD_SCRIPTS` | path of its `scripts/` folder |
| `SWD_SPEED` | one speed in kHz, same as `--speed` |

If the probe does not connect, hold `SW_RESET1` while the script starts and release it after the
"clock speed" line. The same flash by hand, from `firmware/jtsmm/`:

```bash
~/pico/openocd/openocd -s ~/pico/openocd/scripts \
  -f interface/cmsis-dap.cfg -f target/rp2350.cfg \
  -c "adapter speed 1000" \
  -c "program build/jtsmm.elf verify reset exit"
```

**UF2.** Connect the HAT's USB-C to the computer. Hold `SW_BOOTSEL1`, press and release
`SW_RESET1` (or power-cycle the Pi), then release `SW_BOOTSEL1`. The RP2350 appears as a USB
drive labelled `RP2350`. A desktop system mounts it by itself (for example at
`/media/$USER/RP2350/`). Raspberry Pi OS Lite does not, so mount it by hand and copy the file,
from `firmware/jtsmm/`:

```bash
lsblk -o NAME,LABEL,SIZE                      # the drive labelled RP2350
sudo mount /dev/disk/by-label/RP2350 /mnt
sudo cp build/jtsmm.uf2 /mnt/ && sync         # the RP2350 restarts into the new firmware
sudo umount /mnt                              # an error here is harmless, the drive is gone
```

Plugging in USB-C alone does not reset the RP2350, because the board is powered from the Pi
header.

**Check.** `picocom -b 115200 --echo /dev/jtsmm_hat` (or `/dev/ttyACM0`, install it once with
`sudo apt install -y picocom`), then `info`. The command list is in the
[firmware README](../../firmware/jtsmm/README.md#bench-verification).

Other tools work too: the VS Code extension "Raspberry Pi Pico" with the interface "Raspberry Pi
Debug Probe", or a spare Raspberry Pi Pico 2 or Pico with the debugprobe firmware (formerly
Picoprobe, catalog D-01) instead of the Debug Probe.

## 7. Bench items (flash only)

The Debug Probe ([catalog D-03](../04_component_catalog.md#12-development--bring-up-only)) with
its cables, a USB cable from the probe to the computer, a USB-C data cable from the HAT to the
computer for UF2, and a multimeter to check `+3V3D` before the first flash.

## 8. Bring-up order (summary)

1. Visual check of `U_MCU1`, `U_FLASH1` and `J_USB1` ([`h02`](h02_custom_hat_shield.md) §12).
2. Power: Pi on, measure `+3V3D` and `+5VA` ([`h07`](h07_power_grounding_safety.md) §1).
3. SWD: flash the firmware (§6.2). `LED_HB1` blinks.
4. USB: the HAT appears as a USB serial device (`/dev/jtsmm_hat` with the rule of
   `scripts/install_udev.sh`, else `/dev/ttyACM0`), and `jtsmm info` shows the firmware version
   ([`h05`](h05_microcontroller_firmware.md)).
5. UF2: try the button sequence once, for later updates without the probe.

## See also

[firmware README](../../firmware/jtsmm/README.md),
[`h05` firmware](h05_microcontroller_firmware.md) §7,
[MCU walkthrough](h05_mcu_schematic_build_guide.md),
[`h00` build guide](h00_build_guide.md),
[`scripts/flash_swd.sh`](../../scripts/flash_swd.sh).

<!-- docs-reviewed: 2026-12-17 -->
