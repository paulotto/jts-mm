<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# h02 — HAT+ ID EEPROM (configuration and flashing)

The HAT carries a small memory chip that tells Raspberry Pi OS which board is on the header. This page
shows how to write it. The step is **optional**, because the recorder works without it. You do it once
per board, and again only when the product data change.

## At a glance

| Item | Value |
|---|---|
| Chip | `U1`, AT24CS64-SSHM-B, 8192 bytes, powered by the Pi's 3.3 V |
| Bus and address | `i2c-0` on header pins 27 (SDA) and 28 (SCL), address 0x50 |
| Write protection | on by default, off while the pads `WP1` and `GND1` are shorted |
| Image for right-angle sEMG headers | `jtsmm_hat_eeprom_hori.eep` (the board of the recordings) |
| Image for upright sEMG headers | `jtsmm_hat_eeprom_vert.eep` |
| Folder | [`hardware/jtsmm_hat/eeprom/`](../../hardware/jtsmm_hat/eeprom/) |

> [!NOTE]
> On the Pi 5, use the overlay `i2c0`. Older HAT guides name `i2c-gpio`, which does not work here.

## 1. Procedure

**You need** the HAT on a switched-on Raspberry Pi 5, a terminal on the Pi, this repository on the Pi,
and tweezers or a clip to join two pads on the bottom of the HAT. An M.2 HAT+ in between does not
disturb. Its own memory answers at 0x51.

1. **Install the tools** (once).

   ```bash
   sudo apt install i2c-tools cmake build-essential
   git clone https://github.com/raspberrypi/utils.git
   cd utils/eeptools && cmake . && make && sudo make install   # eepflash.sh stays in this folder
   ```

2. **Check the image.** Put in the path of your copy of the repository. The command lists the product
   data and must finish without WARNING lines.

   ```bash
   EEP=/path/to/jts-mm/hardware/jtsmm_hat/eeprom/jtsmm_hat_eeprom_hori.eep
   eepdump "$EEP"
   ```

3. **Short `WP1` to `GND1`** on the bottom side. The pads are below `U1` (x ≈ 60 and 62 mm,
   y ≈ 39 mm). Keep the short until step 6 is done.
4. **Open the bus.** The list must contain `i2c-0` (Synopsys DesignWare I2C adapter). The scan must
   show `50` or `UU` at 0x50. If it shows `--`, go to §4 first.

   ```bash
   sudo modprobe i2c-dev
   sudo dtoverlay i2c0
   i2cdetect -l
   sudo i2cdetect -y 0
   ```

5. **Write the image** in the same terminal, from the folder `utils/eeptools`. `238 bytes copied` is
   the normal answer.

   ```bash
   sudo ./eepflash.sh -y -w -d=0 -t=24c64 -a=50 -f="$EEP"     # bus 0, 64 kbit, address 0x50
   ```

6. **Read it back and compare.** The last command must print nothing. If it prints differences, see
   §4 and write again.

   ```bash
   sudo ./eepflash.sh -y -r -d=0 -t=24c64 -a=50 -f=readback.eep
   hexdump -C readback.eep | head -1     # starts with 52 2d 50 69 02 00 03 00 ("R-Pi")
   eepdump "$EEP" | grep -v WARNING > /tmp/expected.txt
   eepdump readback.eep | grep -v WARNING > /tmp/got.txt
   diff -u /tmp/expected.txt /tmp/got.txt
   ```

7. **Remove the short** and reboot.
8. **Check what the Pi read at boot.** If the folder `/proc/device-tree/hat/` is missing, see §4.

   ```bash
   cat /proc/device-tree/hat/vendor        # TU Darmstadt ExoFusion
   cat /proc/device-tree/hat/product       # JTS-MM — Multimodal Jaw Tracking System HAT+
   cat /proc/device-tree/hat/product_uuid
   ```

The Pi reads the memory on its own at every boot. The overlay is needed only for programming. If you
program many boards, put `dtoverlay=i2c0` into `/boot/firmware/config.txt`.

## 2. The image

Rebuild the image only when you change the settings file. Then commit both files.

```bash
cd hardware/jtsmm_hat/eeprom
eepmake jtsmm_hat_eeprom_hori.txt jtsmm_hat_eeprom_hori.eep
eepdump jtsmm_hat_eeprom_hori.eep
```

| Field | `_vert` | `_hori` | Meaning |
|---|---|---|---|
| `product_uuid` | `63846de3-…-643a4ebdc25f` | `1a2cae9b-…-db868e6b761f` | fixed UUID per file |
| `product_id` | `0x4A54` | `0x0002` | product number. Why the files differ is not recorded |
| `product_ver` | `0x0001` | `0x0001` | board revision 0.0.1 |
| `vendor` | `TU Darmstadt ExoFusion` | same | shown under `/proc/device-tree/hat/` |
| `product` | `JTS-MM — Multimodal Jaw Tracking System HAT+` | same | shown under `/proc/device-tree/hat/` |
| `current_supply` | `2500` | `2500` | peak 5 V current in mA, according to the file comment (not verified) |
| `custom_data` | one line on the board | same | shown by `eepdump` |

- **UUID.** With an all-zero `product_uuid`, `eepmake` creates a new one on every build. Copy the
  printed value into the settings file.
- **No device-tree overlay.** The HAT needs no GPIO setup of the Pi, because everything reaches it
  over USB.
- **Size.** The image has 238 bytes and the chip 8192. A readback of the whole chip therefore ends with
  three harmless warnings about its length.

## 3. Hardware

The circuit and all parts are in the
[`hat_plus` walkthrough](h02_hat_plus_schematic_build_guide.md#step-2--hat-id-eeprom), Step 2. These
points matter while you program.

- `R4` holds the write-protect pin high. The chip then still answers and `eepflash.sh` prints `Done.`,
  but nothing is written.
- The solder jumper `A1` is not the address pin A1 of the chip. Left open, the address is 0x50. Closed,
  it is 0x51.

## 4. Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| only `i2c-13` and `i2c-14` in `i2cdetect -l` | ID bus not enabled | `sudo dtoverlay i2c0` |
| `/dev/i2c-9` missing, or `Failed to apply overlay 'i2c-gpio'` | instructions for older Pis | use `i2c0` and bus 0 |
| `--` at 0x50 | `U1` badly soldered, HAT not seated, no 3.3 V, or SDA held low | inspect, reseat, measure 3.3 V at `U1` pin 8, see below |
| `SDA stuck at low` in `dmesg` | the data line does not return high | see below |
| `50` with jumper wires, `--` when stacked | poor contact in `J1` | see below |
| `Permission denied` on `.../eeprom` | no chip found at 0x50 | fix the bus first |
| `Done.`, but the readback is all `0xFF` | chip was write-protected | short `WP1` to `GND1`, write again |
| short readback, or `Format signature mismatch` | blank chip, failed write or bus fault | fix the bus, write again with the short in place |
| `new_device`, then at once `delete_device` in `dmesg` | the first read failed | a bus fault, not a missing driver |
| UUID changes on every build | `product_uuid` is zero | copy the printed UUID into the settings file |
| no `/proc/device-tree/hat/` after the reboot | invalid image, failed write or bus fault at boot | check image and readback with `eepdump`, write again |

These signs are normal.

- `UU` at 0x50 means that a kernel driver already uses the chip.
- `supply vcc not found, using dummy regulator` is a usual message of the driver.
- A stray `58` next to `50` can be ignored if writing works.

### SDA stuck low

Check in this order.

1. With the Pi on, header pins 27 and 28 sit at about 3.3 V.
2. `U1` is the right way round and has no solder bridge at pins 5 and 6.
3. With the HAT off the Pi, `pinctrl get 0-1` does not show `lo` (after `sudo dtoverlay i2c0`).
4. With the Pi off, pins 27 and 28 have no short to ground.

The short from `WP1` to `GND1` does not cause this fault.

### Works with jumper wires, fails when fully stacked

On revision 0.0.1 the cause was the contact between `J1` and a stacking extension with thin
rectangular pins. The idle voltages looked normal, but transfers failed. Square 0.025″ pins or the
Pi's own pins fix it ([`h02`](h02_custom_hat_shield.md#1151-stacking-pins-below-j1) §11.5.1).

If your pins are already square:

1. **Connect only the needed pins** 1, 6, 27 and 28, plus 2 and 4 if the rest of the HAT should run.
   Tape off the others. If `50` appears now, another pin disturbs the bus. Add the others in groups to
   find it.
2. **Tape off only 5 V** (pins 2 and 4). If `50` appears, the fault comes with the powered HAT. Also try
   with `SW_RESET1` held and with the USB cable unplugged.
3. **Probe SDA** at `U1` pin 5 with a scope during a scan. A line held low during clock edges means that
   two drivers fight on the bus.

## 5. Before the board leaves the bench

- The settings file has a fixed `product_uuid` and is committed with its `.eep`.
- `U1` is programmed and the short removed.
- `/proc/device-tree/hat/product` shows the right name.
- With an M.2 HAT+ in the stack, its memory at 0x51 is unchanged.

## See also

- [`hat_plus` walkthrough](h02_hat_plus_schematic_build_guide.md)
- [`h02` HAT design](h02_custom_hat_shield.md)
- [`h00` build guide](h00_build_guide.md)
- [HAT+ specification](https://datasheets.raspberrypi.com/hat/hat-plus-specification.pdf)
- [eeptools](https://github.com/raspberrypi/utils/tree/master/eeptools)

<!-- docs-reviewed: 2026-12-30 -->
