<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# h08 — RP2350 flashing and debugging (SWD)

A new HAT has no firmware. This page shows how to load it, over the debug port with a Raspberry Pi
Debug Probe or over USB. Use the debug port the first time and whenever the HAT no longer answers over
USB. Later updates go over USB without a probe.

## At a glance

| Item | On revision 0.0.1 |
|------|-------------------|
| Debug socket | `J_SWD1`, 3-pin JST-SH, top side |
| Probe cable | two contacts must be **swapped** first (§2) |
| Power | 5 V on the Pi header. Neither the probe nor the USB-C socket powers the HAT (§3) |
| Flash with the probe | `./scripts/flash_swd.sh` (§6.2) |
| Flash without the probe | two buttons and a file copy (§6.2) |
| It worked when | the green LED `LED_HB1` blinks |

**You need:**

- the HAT on a Raspberry Pi 5, or a bench supply for 5 V,
- a computer with Linux and this repository, for example the Raspberry Pi itself,
- for the first flash the Raspberry Pi Debug Probe with its JST-to-JST cable and a USB cable,
- a USB-C data cable from the HAT to the computer,
- a multimeter, to check the supply before the first flash.

## 1. What SWD is

SWD (Serial Wire Debug) is the debug port of Arm processors. The probe sends a clock on one wire
(SWCLK) and exchanges data on a second one (SWDIO). The third wire is ground. Through these wires the
probe can stop the processor and write its flash memory, even when no program is on it yet. This is why
SWD also rescues a board whose USB no longer works.

The flash is a separate chip next to the microcontroller. After each reset the microcontroller runs
the program it finds there.

## 2. Three pins vs ten pins (do not confuse them)

> [!WARNING]
> The pin order of `J_SWD1` differs from the cable of the Debug Probe. Swap two contacts of the cable
> before you use it.

| `J_SWD1` pin | HAT | Debug Probe cable, same pin |
|---|---|---|
| 1 | DGND | SWCLK |
| 2 | SWCLK | GND |
| 3 | SWDIO | SWDIO |

Do this in **one** plug of the JST-to-JST cable:

1. Lift the small latch at pin 1 with a fine needle and pull the contact out by its wire.
2. Do the same at pin 2.
3. Push the two contacts back in the other order. Each one clicks into place.
4. Check with the multimeter that pin 1 of one plug is now connected to pin 2 of the other, pin 2 to
   pin 1 and pin 3 to pin 3.
5. Label the changed plug `HAT`. It goes into `J_SWD1`, the other one into the probe.

The plug fits only one way round, so turning it does not help. You can also use the probe cable with
0.1″ sockets, three jumper wires and a JST-SH lead. The probe has no 10-pin Arm connector, and the HAT
does not need one (§4.3). The next board revision swaps the pins
([`IMPROVEMENTS.md`](../../IMPROVEMENTS.md)).

## 3. How +3V3D is provided (not over the debug cable)

The HAT makes its 3.3 V (`+3V3D`) from the 5 V of the Pi header:

```text
Pi 5 V (header) → +5V_IN → U_DLDO1 (TPS73633) → +3V3D → RP2350A, flash
```

1. **Power the HAT.** Put it on the Pi 5 and switch the Pi on. On the bench you can instead give 5 V to
   header pins 2 and 4 and ground to pin 6, with the HAT off the Pi. Check the polarity first, the board
   has no reverse-polarity protection ([`h02`](h02_custom_hat_shield.md#12-bring-up-bench-script)
   §12).
2. **Measure** `TP_3V3D1` against `TP_DGND_PWR1`. Expect about 3.3 V. If not, do not flash. Find the
   fault first ([`h07`](h07_power_grounding_safety.md)).
3. **Connect the probe.** Its USB cable goes to the computer, the changed plug into `J_SWD1`.

## 4. What is on the PCB

### 4.1 Parts involved

| Part | Role |
|------|------|
| `U_MCU1` RP2350A, `U_FLASH1` W25Q128JVP | microcontroller and the 16 MiB flash with the program |
| `L2` 3.3 µH, `Y1` 12 MHz | core supply and clock |
| `SW_BOOTSEL1` | held at reset, starts the USB loader |
| `SW_RESET1` | reset |
| `J_USB1` | USB-C, data only |
| `J_SWD1` | debug socket (SM03B-SRSS-TB) |
| `LED_HB1` | GPIO15, blinks while the firmware runs |

The circuit is in the [MCU walkthrough](h05_mcu_schematic_build_guide.md).

### 4.2 For a new board design

Put SWCLK on pin 1, GND on pin 2 and SWDIO on pin 3, as on the probe cable. Print pin 1 and the names
on the board. Do not rely on the internal pull-downs of the RP2350 (erratum RP2350-E9).

### 4.3 Optional: 2×5 Arm debug header (10 pins)

This header is not on the board. It helps only with a debug probe that has a 10-pin ribbon. To add one
(1.27 mm pitch), wire it like this:

| Pin | Signal |
|-----|--------|
| 1 | VTref to `+3V3D`, sense only |
| 2 | SWDIO |
| 4 | SWCLK |
| 3, 5, 9 | GND |
| 10 | nRESET to `RUN` |
| 6, 8 | open (6 is SWO) |
| 7 | key, no pin |

## 5. Pinout reference

SWCLK is package pin 24 of the RP2350A and SWDIO pin 25. Both are dedicated pins, not GPIOs. The whole
pin map is in [`h05`](h05_microcontroller_firmware.md) §1.1.

## 6. Two ways to load firmware

| Method | When | Needs |
|--------|------|-------|
| SWD | first flash, USB not working, debugging | powered HAT, Debug Probe |
| UF2 (over USB) | updates | powered HAT, USB-C cable |

### 6.1 Build firmware

Install the build tools once, as in the [firmware README](../../firmware/jtsmm/README.md#build). Then
build from the folder of the repository:

```bash
export PICO_SDK_PATH=~/pico/pico-sdk
cmake -S firmware/jtsmm -B firmware/jtsmm/build -DPICO_PLATFORM=rp2350
cmake --build firmware/jtsmm/build -j"$(nproc)"
```

You get two files with the same program, `firmware/jtsmm/build/jtsmm.elf` for SWD and `jtsmm.uf2` for
USB.

### 6.2 Flash to the HAT

**With the Debug Probe (SWD)**

1. Install the flashing tool once. The `openocd` package of the distribution is too old for this chip.

   ```bash
   ./scripts/install_openocd.sh
   ```

2. Power the HAT and connect the probe (§3).
3. Flash:

   ```bash
   ./scripts/flash_swd.sh
   ```

   The script writes the program, compares it and resets the chip. It ends with `Flash OK at … kHz`.
4. Look at `LED_HB1`. It blinks green.

If the script cannot connect, it tries lower speeds by itself. If all fail, go through this list:

| Check or try | How |
|--------------|-----|
| Power | `TP_3V3D1` reads about 3.3 V |
| Cable | contacts of pins 1 and 2 swapped, plug marked `HAT` in `J_SWD1` (§2) |
| Low speed | `./scripts/flash_swd.sh --speed 100` |
| Connect under reset | hold `SW_RESET1`, start the script, release after the line "clock speed" |
| Chip stuck | `./scripts/flash_swd.sh --rescue --speed 100` |
| Probe | update its [firmware](https://github.com/raspberrypi/debugprobe/releases) |
| No probe at all | use UF2 below |

`--reset` only restarts the chip. The script finds another OpenOCD through `OPENOCD` and
`OPENOCD_SCRIPTS`.

**Over USB (UF2)**

1. Connect the USB-C socket of the powered HAT to the computer.
2. Hold `SW_BOOTSEL1`.
3. Press and release `SW_RESET1`. Plugging in the USB cable does not reset the chip, because the Pi
   header powers it.
4. Release `SW_BOOTSEL1`. A USB drive with the name `RP2350` appears.
5. Copy `firmware/jtsmm/build/jtsmm.uf2` onto the drive. On a desktop use the file manager. Raspberry
   Pi OS Lite does not mount drives by itself, so type:

   ```bash
   lsblk -o NAME,LABEL,SIZE                      # shows the drive RP2350
   sudo mount /dev/disk/by-label/RP2350 /mnt
   sudo cp firmware/jtsmm/build/jtsmm.uf2 /mnt/ && sync
   sudo umount /mnt                              # an error here is harmless, the drive is gone
   ```

6. The drive disappears, the HAT restarts and `LED_HB1` blinks.

**Check**

1. Connect the USB-C socket of the HAT to the Pi, if it is not yet.
2. Run `jtsmm info` with the recorder environment active (`source ~/jtsmm/venv/bin/activate`). It
   reports the firmware version.

Without the recorder, open the serial port and send `info`:

```bash
sudo apt install -y picocom
picocom -b 115200 --echo /dev/ttyACM0       # quit with Ctrl-A Ctrl-X
```

If the HAT does not answer, see
[`op03`](../operations/op03_troubleshooting.md#1-boot--enumeration-issues) §1. With both IMUs
connected, `selftest` in the same terminal tests the whole board
([firmware README](../../firmware/jtsmm/README.md#bench-verification)).

**Other tools.** The VS Code extension "Raspberry Pi Pico" works with the Debug Probe. A spare
Raspberry Pi Pico with the debugprobe firmware can replace the probe. By hand, the flash command is:

```bash
~/pico/openocd/openocd -s ~/pico/openocd/scripts \
  -f interface/cmsis-dap.cfg -f target/rp2350.cfg \
  -c "adapter speed 1000" \
  -c "program firmware/jtsmm/build/jtsmm.elf verify reset exit"
```

## See also

- [Firmware README](../../firmware/jtsmm/README.md), build and bench tests
- [`h05` firmware](h05_microcontroller_firmware.md), pins and commands
- [`h02`](h02_custom_hat_shield.md#12-bring-up-bench-script) §12, the whole bring-up of a new board
- [`h00` build guide](h00_build_guide.md)

<!-- docs-reviewed: 2026-12-30 -->
