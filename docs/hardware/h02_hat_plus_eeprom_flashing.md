<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# h02 — HAT+ ID EEPROM (configuration and flashing)

How to build the image of the HAT ID EEPROM and write it into `U1` on a Raspberry Pi 5, so that
Raspberry Pi OS recognizes the JTS-MM board as a HAT+. It is needed once per assembled board,
and again only when the vendor or product data change. The EEPROM has nothing to do with sEMG,
IMU or trigger data, which reach the Pi from the RP2350A over USB.

## At a glance

- **Chip:** `U1`, AT24CS64-SSHM-B (64 kbit, 8192 bytes), at I2C address 0x50 on the Pi's ID pins
  (GPIO0 `ID_SDA` on header pin 27, GPIO1 `ID_SCL` on pin 28). It is powered by the Pi's 3.3 V
  (`HAT_3V3`, header pins 1 and 17). Circuit in the
  [`hat_plus` walkthrough](h02_hat_plus_schematic_build_guide.md) Step 2.
- **Write protection:** `R4` holds WP high. Short the bottom-side pads `WP1` and `GND1` for the
  whole write.
- **Image:** [`hardware/jtsmm_hat/eeprom/`](../../hardware/jtsmm_hat/eeprom/) holds the settings
  `jtsmm_hat_eeprom_vert.txt` and `jtsmm_hat_eeprom_hori.txt` (board with vertical or horizontal
  sEMG pins) and their prebuilt 238-byte images (`.eep`). The board of the recordings has
  right-angle headers in the vertical footprints, so its pins point sideways
  ([`h02`](h02_custom_hat_shield.md#10-manufacturing) §10), and it carries the `_hori` image.
  The commands below name the `_hori` files. Use the `_vert` files for a board with upright pins.
- **Tools:** `eepmake`, `eepdump` and `eepflash.sh` from Raspberry Pi
  [`utils/eeptools`](https://github.com/raspberrypi/utils/tree/master/eeptools), `i2c-tools`.
- **Pi 5:** the ID bus appears to Linux as `i2c-0` after `sudo dtoverlay i2c0`. Do not use the
  `i2c-gpio` overlay of older HAT guides.

## 1. Procedure

On the Raspberry Pi 5, with the HAT on the Pi and the Pi powered. An M.2 HAT+ in between changes
nothing, its own EEPROM answers at 0x51.

1. Install the tools once:

   ```bash
   sudo apt install i2c-tools cmake build-essential
   git clone https://github.com/raspberrypi/utils.git
   cd utils/eeptools && cmake . && make && sudo make install   # eepflash.sh stays in this folder
   ```

2. Check the image (§2 if you change the settings). `EEP` names the image in your checkout of
   the repository, and the later steps use it too:

   ```bash
   EEP=/path/to/jts-mm/hardware/jtsmm_hat/eeprom/jtsmm_hat_eeprom_hori.eep
   eepdump "$EEP"                        # must finish without WARNING lines
   ```

3. Short `WP1` to `GND1` on the bottom side (x ≈ 60 and 62 mm, y ≈ 39 mm, below `U1`) with
   tweezers or a clip. Keep the short until step 6 is done.
4. Make the ID bus visible to Linux:

   ```bash
   sudo modprobe i2c-dev
   sudo dtoverlay i2c0
   i2cdetect -l                  # expect i2c-0 (Synopsys DesignWare I2C adapter)
   sudo i2cdetect -y 0           # expect 50 (or UU) at 0x50
   ```

   A `--` at 0x50 means the chip does not answer. Fix that first (§4).
5. Write the image:

   ```bash
   sudo ./eepflash.sh -y -w -d=0 -t=24c64 -a=50 -f="$EEP"     # in utils/eeptools
   ```

   `-d=0` is bus `i2c-0`, `-t=24c64` the 64 kbit EEPROM type, `-a=50` the address 0x50 (hex
   without `0x`), `-y` skips the prompt. The script loads the `at24` driver, binds the chip,
   copies the file with `dd` and unbinds it again. `238 bytes copied` is normal, it is the image
   size.
6. Read back and compare:

   ```bash
   sudo ./eepflash.sh -y -r -d=0 -t=24c64 -a=50 -f=readback.eep
   hexdump -C readback.eep | head -1     # starts with 52 2d 50 69 02 00 03 00 ("R-Pi")
   eepdump "$EEP" | grep -v WARNING > /tmp/expected.txt
   eepdump readback.eep | grep -v WARNING > /tmp/got.txt
   diff -u /tmp/expected.txt /tmp/got.txt   # empty
   ```

7. Remove the `WP1`–`GND1` short and reboot.
8. Check what the Pi firmware read at boot:

   ```bash
   cat /proc/device-tree/hat/vendor        # TU Darmstadt ExoFusion
   cat /proc/device-tree/hat/product       # JTS-MM — Multimodal Jaw Tracking System HAT+
   cat /proc/device-tree/hat/product_uuid
   ```

   No `/proc/device-tree/hat/` node means a blank or invalid image, or a bus fault at boot.

The Pi firmware reads the EEPROM once, early in boot, on its own. The `i2c0` overlay is only for
the Linux tools during programming. For a bench that programs many boards, put
`dtoverlay=i2c0` into `/boot/firmware/config.txt` instead of loading it by hand.

A minimal script for steps 3 to 5:

```bash
#!/usr/bin/env bash
set -euo pipefail
EEPTOOLS="${EEPTOOLS:-$HOME/utils/eeptools}"
EEP_FILE="${1:?usage: flash_jtsmm_hat_eeprom.sh /path/to/jtsmm_hat_eeprom_hori.eep}"
echo "Short WP1 to GND1, then press Enter"; read -r
sudo modprobe i2c-dev
sudo dtoverlay i2c0
sudo i2cdetect -y 0 | grep -qE ' 50|UU' || { echo "0x50 not found on i2c-0"; exit 1; }
sudo "$EEPTOOLS/eepflash.sh" -y -w -d=0 -t=24c64 -a=50 -f="$EEP_FILE"
echo "Remove the WP1 short and reboot"
```

## 2. The image

`eepmake` turns the settings file into a binary image in HAT+ format (format version 2):

```bash
cd hardware/jtsmm_hat/eeprom
eepmake jtsmm_hat_eeprom_hori.txt jtsmm_hat_eeprom_hori.eep
eepdump jtsmm_hat_eeprom_hori.eep
```

The image starts with the signature `R-Pi` (`52 2d 50 69`), the format version (`02`) and the
number of atoms, here three (`03 00`). The atoms are blocks of typed data with a CRC each. The
settings files set:

| Field | `_vert` | `_hori` | Meaning |
|-------|---------|---------|---------|
| `product_uuid` | `63846de3-…-643a4ebdc25f` | `1a2cae9b-…-db868e6b761f` | fixed UUID per file |
| `product_id` | `0x4A54` | `0x0002` | 16-bit product number. Why the two files differ is not recorded |
| `product_ver` | `0x0001` | `0x0001` | board revision 0.0.1 |
| `vendor`, `product` | `TU Darmstadt ExoFusion`, `JTS-MM — Multimodal Jaw Tracking System HAT+` | same | shown under `/proc/device-tree/hat/` |
| `current_supply` | `2500` | `2500` | the comment in the file calls it the peak 5 V current in mA that the HAT may draw from the header. This meaning is not verified, because the HAT+ specification does not describe this field |
| `custom_data` | one line describing the board | same | shown by `eepdump` |

There is no `dt_blob` (device-tree overlay). The HAT needs no Pi GPIO configuration, because
everything runs on the RP2350A and reaches the Pi over USB.

If `product_uuid` is left all-zero, `eepmake` creates a new UUID on every build and prints it.
Copy it into the settings file so rebuilds stay the same. After any change, rebuild the `.eep`,
check it with `eepdump` and commit both files.

The chip holds 8192 bytes, the image only 238. `eepflash.sh` writes the image to the start of
the chip, and the rest stays erased (`0xFF`). A full-chip readback is therefore 8192 bytes and
`eepdump readback.eep` ends with three harmless warnings (`Dump finished before EOF`,
`EOF does not match length specified in header`, `8192 bytes of file not processed`). To avoid
them, cut the readback to the image length first:
`dd if=readback.eep of=readback_238.eep bs=238 count=1`.

## 3. Hardware

| Ref | Part | Role |
|-----|------|------|
| `U1` | AT24CS64-SSHM-B, SOIC-8, top side | HAT ID EEPROM |
| `U2` | AT24CS64-MAHM-T, DFN-8 | other package on the same nets, not fitted (DNP) |
| `R2`, `R3` | 3.9 kΩ | pull-ups of `ID_SCL` and `ID_SDA` to `HAT_3V3` |
| `R4` | 3.9 kΩ | pull-up of WP to `HAT_3V3`, so writes are blocked by default |
| `R1` | 3.9 kΩ | pulls address pin A0 to `DGND` |
| `A1` | solder jumper, open | closed, it sets A0 high and the address to 0x51 |
| `WP1`, `GND1` | test pads, bottom side | WP pin and `DGND` |
| `C1` | 100 nF | decoupling of `HAT_3V3` |

Address pins A1 and A2 of `U1` are tied to `DGND`. The solder jumper `A1` and the address pin A1
of the chip are two different things. With the jumper open the address is 0x50.

With WP high the chip still answers on the bus and `eepflash.sh` prints `Done.`, but nothing is
written. A readback that is all `0xFF` after a "successful" write almost always means WP was not
shorted.

## 4. Troubleshooting

| Symptom | Likely cause | Fix |
|---------|--------------|-----|
| `i2cdetect -l` shows only `i2c-13`, `i2c-14` (RP1 buses) | ID bus not enabled | `sudo dtoverlay i2c0`, look for `i2c-0` |
| `/dev/i2c-9` missing, or `Failed to apply overlay 'i2c-gpio'` | instructions for older Pis | use `i2c0` and bus 0 |
| `--` at 0x50 | `U1` not soldered well, HAT not seated, no 3.3 V on pin 1, SDA held low | inspect `U1`, reseat, measure 3.3 V at `U1` pin 8 against `DGND`, see below |
| `dmesg`: `i2c_dw_handle_tx_abort: SDA stuck at low` | SDA does not return high | see below |
| `eepflash.sh`: `Permission denied` on `.../eeprom` | the `at24` driver did not bind, no chip at 0x50 | fix the bus first, flash only when `i2cdetect` shows `50` or `UU` |
| `Done.` but readback all `0xFF` | WP high | short `WP1`–`GND1` before writing, keep it until `Done.` |
| readback shorter than 8192 bytes, or `eepdump` reports `Format signature mismatch` | blank chip, failed write or bus fault during the read | fix the bus, write again with WP shorted |
| `new_device` followed at once by `delete_device` in `dmesg` | the driver bound but its first read failed | a bus fault, not a missing driver |
| `at24 0-0050: supply vcc not found, using dummy regulator` | normal message of the driver | ignore |
| UUID changes on every build | `product_uuid` left at zero | copy the printed UUID into the settings file |
| no `/proc/device-tree/hat/` after reboot | invalid image or failed write | `eepdump` the image and the readback, write again |
| `50` with jumper wires, `--` when fully stacked | intermittent contact in `J1` | see below |

`i2cdetect` showing `UU` means a kernel driver already owns the address, which is fine for
`eepflash.sh`. A stray `58` next to `50` is usually noise or a weak contact. If writes to 0x50
work, it can be ignored.

### SDA stuck low

The controller could not release `ID_SDA` (pin 27) to idle high. Check in this order:

1. With the Pi on, SDA and SCL at `J1` pins 27/28 sit at about 3.3 V (`R2`, `R3` fitted).
2. `U1` is the right way round, with no bridge on pins 5 (SDA) and 6 (SCL).
3. With the HAT off the Pi, `pinctrl get 0-1` after `sudo dtoverlay i2c0` does not show `lo`.
4. With the Pi off, SDA and SCL show no hard short to `DGND`.

The short `WP1`–`GND1` does not cause a stuck bus.

### Works with jumper wires, fails when fully stacked

The idle voltage on pins 1, 27 and 28 can look normal while the bus still fails during a
transfer. Then `dmesg` shows `SDA stuck at low`, `new_device` and at once `delete_device`.

The confirmed cause on revision 0.0.1 is the contact between the socket `J1` (Samtec HLE) and a
13.3 mm stacking extension with thin rectangular pins (BerryBase RPI-CGST-133). Square 0.025″
posts or the Pi's own pins fix it ([`h02`](h02_custom_hat_shield.md#1151-stacking-pins-below-j1)).

If the pins are already square:

1. Mate only pins 1 (3.3 V), 6 (GND), 27 and 28, plus 2/4 (5 V) if the rest of the HAT should
   run, and tape off the others. If `50` appears now, another pin disturbs the bus. Narrow it
   down by groups.
2. With all pins mated, tape off 5 V (pins 2 and 4). The EEPROM still runs from pin 1. If `50`
   appears, the fault comes with the powered HAT. Also try with `SW_RESET1` held (RP2350A in
   reset) and with the HAT's USB cable unplugged.
3. With a scope or logic analyzer, probe SDA at `U1` pin 5 while `i2cdetect` runs. SDA held low
   during clock edges means two drivers fight on the bus.

RP2350A GPIO0 (SPI MISO of the ADS1299) is not on the ID bus. A failed scan when fully stacked
does not mean that `U1` is unprogrammed.

## 5. Before the board leaves the bench

- The settings files are committed with a fixed `product_uuid`, together with the rebuilt `.eep`.
- `U1` is programmed and the `WP1` short removed.
- `/proc/device-tree/hat/product` shows the right name on the Pi 5.
- With an M.2 HAT+ in the stack, its EEPROM at 0x51 is unchanged.

## See also

[`hat_plus` walkthrough](h02_hat_plus_schematic_build_guide.md),
[`h02` HAT design](h02_custom_hat_shield.md) (bring-up in §12),
[`h00` build guide](h00_build_guide.md),
[HAT+ specification](https://datasheets.raspberrypi.com/hat/hat-plus-specification.pdf)
(Raspberry Pi, 2023), [eeptools](https://github.com/raspberrypi/utils/tree/master/eeptools).

<!-- docs-reviewed: 2026-12-17 -->
