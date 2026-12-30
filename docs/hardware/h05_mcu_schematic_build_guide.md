<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# h05 — MCU sheet (schematic walkthrough)

How the microcontroller part of the HAT is built on the KiCad sheet
`hardware/jtsmm_hat/sheets/mcu.kicad_sch` of board revision 0.0.1. The sheet holds the RP2350A
with its core regulator, crystal and boot flash, the USB-C port to the Pi, the SWD connector,
four buttons and the panel LEDs. Read it to check, repair or modify this part of the board. The
firmware side is in [`h05` firmware](h05_microcontroller_firmware.md), flashing in
[`h08`](h08_rp2350_flashing.md). Diagram legend as in the
[schematic conventions](_schematic_build_guide_conventions.md).

## At a glance

- **MCU.** `U_MCU1`, RP2350A in QFN-60. All pin numbers on this page are package pins of the
  QFN-60 (RP2350 datasheet §14.8.2). GPIO numbers are SDK numbers.
- **Supply.** `+3V3D` from the 3.3 V digital regulator `U_DLDO1` (TPS73633 on the power sheet,
  fed from `+5V_IN`). The 1.1 V core supply `DVDD` comes from the on-chip switching regulator
  with the inductor `L2` (3.3 µH).
- **Clock and boot.** 12 MHz crystal `Y1` (ABM8-272-T3) with `C41`, `C42` (15 pF) and `R53`
  (1 kΩ). Boot flash `U_FLASH1` (W25Q128JVP, 16 MiB, quad SPI).
- **Pi link.** USB Full Speed through `J_USB1` (USB-C) and the ESD protector `U_USB_ESD1`. Binary
  data go over a vendor bulk endpoint, text commands over a CDC serial port
  ([`h05` firmware](h05_microcontroller_firmware.md) §3). The USB cable does not power the board.
- **Debug.** `J_SWD1`, JST-SH 3-pin. Its pin order differs from the Debug Probe cable
  ([`h08`](h08_rp2350_flashing.md) §2).
- **Panel.** `SW_RESET1`, `SW_BOOTSEL1`, `SW_USER1`, `SW_USER2`, and the LEDs `LED_HB1`,
  `LED_FAULT1`, `LED_EMG_LO1`, `LED_CAP1` (blue, switched by `Q1`) and `LED_USER1` (RGB).
- **Not connected on this revision.** GPIO1, and GPIO14 (`SYNC_LED_PIO`), which ends at the
  sheet port. GPIO12 and GPIO23 are wired to the IMU sheet but not used by the firmware.

---

## Step 0 — Parts and symbols

| Ref | Part / value | KiCad symbol | Footprint |
|-----|--------------|--------------|-----------|
| `U_MCU1` | RP2350A (RP2350A-CT, LCSC C42411118) | `MCU_RaspberryPi:RP2350A` | `Package_DFN_QFN:QFN-60-1EP_7x7mm_P0.4mm_EP3.4x3.4mm` |
| `L2` | 3.3 µH, Abracon AOTA-B201610S3R3-101-T | `jtsmm:AOTA-B201610S3R3-101-T` | `jtsmm:AOTAB201610S3R3101T` (2016 size, polarity dot) |
| `U_FLASH1` | W25Q128JVPIM | `Memory_Flash:W25Q128JVP` | `Package_SON:WSON-8-1EP_6x5mm_P1.27mm_EP3.4x4.3mm` |
| `Y1` | 12 MHz ABM8-272-T3 (±30 ppm, C_L 10 pF, LCSC C20625731) | `Device:Crystal_GND24` | `Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm` |
| `C41`, `C42` | 15 pF C0G (GRM1885C1H150JA01D) | `Device:C` | 0603 |
| `R53` | 1 kΩ, in series with XOUT | `Device:R` | 0603 |
| `J_USB1` | GCT USB4105-GF-A, USB-C, USB 2.0, horizontal (LCSC C3020560) | `Connector:USB_C_Receptacle_USB2.0_16P` | `Connector_USB:USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal` |
| `U_USB_ESD1` | USBLC6-2SC6 | `Power_Protection:USBLC6-2SC6` | `Package_TO_SOT_SMD:SOT-23-6` |
| `R35`, `R36` | 27 Ω, USB D− and D+ | `Device:R` | 0603 |
| `R37`, `R38` | 5.1 kΩ, CC1 and CC2 to `DGND` | `Device:R` | 0603 |
| `J_SWD1` | JST SM03B-SRSS-TB | `Connector:Conn_01x03_Pin` | `Connector_JST:JST_SH_SM03B-SRSS-TB_1x03-1MP_P1.00mm_Horizontal` |
| `SW_RESET1`, `SW_BOOTSEL1`, `SW_USER1`, `SW_USER2` | C&K RS-282G05A3-SMRT | `Switch:SW_Push` | `Button_Switch_SMD:SW_SPST_CK_RS282G05A3` |
| `R16`, `R17`, `R26`, `R40` | 1 kΩ, in series with the buttons | `Device:R` | 0603 |
| `R51` | 10 kΩ, pull-up of the flash chip select | `Device:R` | 0603 |
| `R18`, `R19`, `R20`, `R61` | 22 Ω, SPI series resistors (MISO, SCLK, MOSI, /CS) | `Device:R` | 0603 |
| `R21`, `R22`, `R23` | 10 kΩ, pull-ups of ADS1299 /CS, /RESET, /PWDN | `Device:R` | 0603 |
| `LED_HB1`, `LED_FAULT1`, `LED_EMG_LO1` | green LTST-C190KGKT, red LTST-C193KRKT-5A, yellow NCD0603Y1 | `Device:LED` | `LED_SMD:LED_0603_1608Metric` |
| `R41`, `R24`, `R28` | 470 Ω, LED resistors of HB, fault, EMG lead-off | `Device:R` | 0603 |
| `LED_CAP1`, `R27` | blue LTST-C190TBKT, 470 Ω from `+5V_IN` | `Device:LED`, `Device:R` | 0603 |
| `Q1`, `R56`, `R54` | AO3400A N-MOSFET, 100 Ω gate resistor, 100 kΩ gate pull-down | `Transistor_FET:AO3400A` | `Package_TO_SOT_SMD:SOT-23` |
| `LED_USER1`, `R25` | WS2812B-2020 RGB LED, 220 Ω in the data line | `LED:WS2812B-2020` | `LED_SMD:LED_WS2812B-2020_PLCC4_2.0x2.0mm` |
| Capacitors | values and roles in §1.1, §1.3b and Step 6 | `Device:C` | 0402 for all 100 nF and for `C45`, `C66`, 0603 for `C40`, `C41`, `C42`, `C44`, `C46`, 0805 for `C39` |

The sheet uses the global power symbols `jtsmm:+3V3D`, `jtsmm:+5V_IN` and `jtsmm:DGND`. The
I2C pull-ups of the IMU buses are on the `imu_connectors` sheet
([`h04` walkthrough](h04_imu_schematic_build_guide.md)), not here.

---

## Step 1 — RP2350A minimum system

The design follows the Raspberry Pi document *Hardware design with RP2350* (minimal design
example) and the RP2350 datasheet (§6.3 power, §14.8 pinout). The USB bootloader needs a 12 MHz
crystal.

### 1.1 Power, ground, and on-chip 1.1 V SMPS core regulator

All 3.3 V pins of the RP2350A are on `+3V3D`. Unlike the RP2040, which has a linear core
regulator, the RP2350 makes its 1.1 V core supply `DVDD` with an on-chip buck converter. Its
switch pin `VREG_LX` drives the external inductor `L2` into `DVDD` (datasheet §6.3.7 to §6.3.8,
Figure 19, combined supply). The catalog entry is H-PAS-08 in
[`04_component_catalog.md`](../04_component_catalog.md).

| RP2350A pin | Net | Connection |
|-------------|-----|------------|
| IOVDD (1, 11, 20, 30, 38, 45) | `+3V3D` | nine 100 nF 0402 on `+3V3D` (`C47`, `C48`, `C50`, `C51`, `C67` to `C71`, placement §1.1.2), bulk `C39` 10 µF 0805 |
| ADC_AVDD (44), USB_OTP_VDD (53), QSPI_IOVDD (54) | `+3V3D` | same net and capacitors. The ADC is not used. USB_OTP_VDD is not the USB-C VBUS (§1.5) |
| VREG_VIN (49) | `+3V3D` | `C45` 4.7 µF 0402 to `DGND`, input capacitor of the regulator |
| VREG_AVDD (46) | `+3V3D` through `R39` (33 Ω) | `C40` 4.7 µF 0603 to `DGND` |
| VREG_LX (48) | switch node | `L2` pad 2 |
| VREG_FB (50), DVDD (6, 23, 39) | `DVDD` | `L2` pad 1, `C66` 4.7 µF 0402 at `L2`, `C46` 4.7 µF 0603, `C64` and `C65` 100 nF 0402 |
| VREG_PGND (47), exposed pad (61) | `DGND` | four vias of 0.4 mm drill from the exposed pad to the `DGND` plane |

```text
+3V3D ──┬── C39 10 µF ── DGND
        ├──► IOVDD ×6, ADC_AVDD, USB_OTP_VDD, QSPI_IOVDD   (9 × 100 nF on +3V3D)
        ├──► VREG_VIN (49) ── C45 4.7 µF ── DGND
        └──[R39 33 Ω]──► VREG_AVDD (46) ── C40 4.7 µF ── DGND

VREG_LX (48) ──[L2 3.3 µH]──┬──► DVDD (6, 23, 39), VREG_FB (50)
                            ├── C66 4.7 µF ── DGND
                            └── C46 4.7 µF, C64, C65 100 nF ── DGND
VREG_PGND (47), exposed pad ── DGND
```

The `DVDD` net has no label on the sheet. KiCad names it `Net-(U_MCU1-VREG_FB)`. `C49` and `C52`
are not MCU supply capacitors. `C49` sits on the USB-C VBUS (§1.5), `C52` on `+5V_IN` at
`LED_USER1` (§6.1). The sheet has two `PWR_FLAG` symbols, one at `L2` and one next to `C40`.

### 1.1.2 MCU decoupling — 0402 capacitors and placement

*Hardware design with RP2350* (§2.2.1) recommends small capacitors so that each supply pad gets
its own 100 nF. All eleven 100 nF capacitors at the MCU are Murata GRM155R71C104KA88D (0402,
X7R, LCSC C71629). Nine are on `+3V3D`, two (`C64`, `C65`) on `DVDD`. The 4.7 µF parts are
GRM155R61E475ME15D (0402, `C45`, `C66`) and GRM188R61A475KE15D (0603, `C40`, `C46`).

On the board `U_MCU1` and all its supply capacitors are on the bottom side (`B.Cu`). The table
gives the nearest supply pin on the same net and the distance from capacitor pad to MCU pad
(centre to centre):

| Ref | Net | Nearest RP2350A pin(s) | Distance |
| --- | --- | ---------------------- | -------- |
| C50 | `+3V3D` | 1 (IOVDD) | 1.1 mm |
| C48 | `+3V3D` | 11 (IOVDD) | 2.3 mm |
| C67 | `+3V3D` | 20 (IOVDD) | 3.2 mm |
| C68 | `+3V3D` | 30 (IOVDD) | 1.5 mm |
| C69 | `+3V3D` | 38 (IOVDD) | 4.7 mm |
| C71 | `+3V3D` | 45 (IOVDD) / 44 (ADC_AVDD) | 3.7 mm |
| C47 | `+3V3D` | 45 (IOVDD) / 44 (ADC_AVDD) | 4.6 mm |
| C51 | `+3V3D` | 54 (QSPI_IOVDD) / 53 (USB_OTP_VDD) | 3.6 mm |
| C70 | `+3V3D` | 1 (IOVDD) / 54 (QSPI_IOVDD) | 3.8 mm |
| C45 | `+3V3D` | 49 (VREG_VIN), also 53 at 2.1 mm, 54 at 2.4 mm | 1.5 mm |
| C65 | `DVDD` | 6 (DVDD) | 2.4 mm |
| C64 | `DVDD` | 39 (DVDD) | 2.9 mm |
| C46 | `DVDD` | 23 (DVDD) | 3.5 mm |
| C66 | `DVDD` | 50 (VREG_FB), at the output pad of `L2` | 2.8 mm |
| C40 | `VREG_AVDD` | 46 (VREG_AVDD) | 3.6 mm |

The bulk capacitor `C39` is on `B.Cu` about 9 mm from the nearest `+3V3D` pin. The buck loop
(`L2`, `C45`, `C66`) sits on `B.Cu` next to pins 48 to 50, in the digital part of the board,
away from the sEMG front end ([`h10` layout](h10_kicad_pcb_layout_guide.md) §5.2,
[`h07`](h07_power_grounding_safety.md) §2).

### 1.2 Crystal (12 MHz) — default Pi layout

| Pin / part | Connects to | Notes |
|------------|-------------|-------|
| XIN (21) | `Y1` pin 1 and `C41` | `C41` 15 pF C0G to `DGND` |
| XOUT (22) | `R53` (1 kΩ), then `Y1` pin 3 and `C42` | `C42` 15 pF C0G to `DGND` |
| `Y1` pins 2, 4 | `DGND` | case ground |

```text
U_MCU1 XIN  (21) ───────────────► Y1 pin 1 ──── C41 15 pF ── DGND
U_MCU1 XOUT (22) ──[R53 1 kΩ]───► Y1 pin 3 ──── C42 15 pF ── DGND
Y1 pins 2, 4 ── DGND
```

### 1.3 12 MHz crystal — Pi default vs ±10 ppm upgrade

The board uses the crystal circuit of *Hardware design with RP2350* (§4, Figure 10), the same as
on the Pico 2. `R53` limits the drive into the crystal at 3.3 V IOVDD. With two equal load
capacitors the load seen by the crystal is about `C_L ≈ C_ext / 2 + C_stray`, with
`C_stray ≈ 3 pF` in the Pi layout. Recompute the capacitors with `C_ext ≈ 2 × (C_L − C_stray)`
whenever the crystal changes.

| Tier | Crystal | Stability | C_L | Load caps | Series R | On revision 0.0.1 |
|------|---------|-----------|-----|-----------|----------|-------------------|
| Default | ABM8-272-T3 | ±30 ppm | 10 pF | 15 pF (`C41`, `C42`) | `R53` 1 kΩ | fitted |
| ±10 ppm option | ABM8-12.000MHZ-12-B1U-T (LCSC C1986854) | ±10 ppm | 12 pF | 18 pF C0G | none | not on the board |

The option uses the same 3225 land as `Y1` and would replace `Y1`, `C41`, `C42` and `R53` as a
set. Crystals with C_L of 18 pF (for example ABM8G-18-D2-T) need 27 to 33 pF and do not fit
either tier.

> **Never mix tiers.** ABM8-272-T3 with 18 pF, or the ±10 ppm part with 15 pF, detunes the
> oscillator and can break the USB boot.

### 1.3b QSPI boot flash (`U_FLASH1`)

The RP2350A has no internal flash and boots from an external quad SPI flash. The board uses the
W25Q128JVP (16 MiB) instead of the 2 MiB part of the Pico 2, from the same Winbond 3.3 V family.
IO2 and IO3 go to the RP2350A for quad boot and are not tied to a supply.

```text
RP2350A                         W25Q128JVP (U_FLASH1)
~QSPI_SS  (60) ──┬───────────── ~CS (1)
                 ├──[R51 10 kΩ]── +3V3D
                 └──[R17 1 kΩ]─── SW_BOOTSEL1 ── DGND      (§1.4)
QSPI_SCLK (56) ──────────────── CLK (6)
QSPI_SD0  (57) ──────────────── DI/IO0 (5)
QSPI_SD1  (59) ──────────────── DO/IO1 (2)
QSPI_SD2  (58) ──────────────── ~WP/IO2 (3)
QSPI_SD3  (55) ──────────────── ~HOLD/IO3 (7)
+3V3D ───────────────────────── VCC (8), with C43 100 nF 0402 and C44 1 µF 0603
DGND ────────────────────────── GND (4), exposed pad (9)
```

On the board `U_FLASH1` sits on `B.Cu` about 14 mm (centre to centre) from `U_MCU1`. The QSPI
clock track is about 16 mm long. Four vias connect the exposed pad to the `DGND` plane.

### 1.4 Buttons — RUN, BOOTSEL, USER (RP2350 minimal pattern)

All four buttons are normally open and pull their net to `DGND` through a 1 kΩ resistor, as in
the Raspberry Pi `RP2350_60QFN_minimal` design. The resistor limits the current if the pin is
driven while the button is pressed. Idle is high, pressed is low.

```text
RUN (26)        ──► SW_RESET1 ──[R16 1 kΩ]──► DGND        internal pull-up only
~QSPI_SS (60)   ──[R17 1 kΩ]──► SW_BOOTSEL1 ──► DGND      R51 10 kΩ to +3V3D (§1.3b)
GPIO10          ──[R26 1 kΩ]──► SW_USER1 ──► DGND         internal pull-up (firmware)
GPIO11          ──[R40 1 kΩ]──► SW_USER2 ──► DGND         internal pull-up (firmware)
```

| Button | Effect |
|--------|--------|
| `SW_RESET1` | resets the chip. On release it boots from flash |
| `SW_BOOTSEL1` | held low at power-on or reset, it starts the UF2 ROM bootloader instead of the flash |
| `SW_USER1` | starts or stops a capture from the panel and sends a button event record to the Pi |
| `SW_USER2` | runs a short LED demo on the panel |

For a UF2 update, hold `SW_BOOTSEL1`, press and release `SW_RESET1` (or power the Pi), release
`SW_BOOTSEL1` when the RP2350 drive appears ([`h08`](h08_rp2350_flashing.md) §6.2). Do not press
`SW_BOOTSEL1` while the firmware runs, because it pulls the chip select of the running flash.

The RP2350 has internal pull-ups on RUN and ~QSPI_SS, so RUN has no external pull-up. The
firmware enables the internal pull-ups of GPIO10 and GPIO11. Pull-up plus switch to ground also
avoids the RP2350-E9 erratum, which concerns the internal pull-downs. The RP2350 has no TESTEN
pin (the RP2040 had one).

### 1.5 USB device port (dedicated USB_DM / USB_DP — not GPIO)

The Pi talks to the RP2350A over USB Full Speed (12 Mbit/s) through a cable from a Pi USB port
to `J_USB1`. The RP2350A has a USB 1.1 PHY on two dedicated pins, USB_DM (51) and USB_DP (52).

```text
U_MCU1 USB_DM (51) ──[R35 27 Ω]── USB1-DN ── U_USB_ESD1 1 ═ 6 ── USB1-D- ──► J_USB1 A7, B7 (D−)
U_MCU1 USB_DP (52) ──[R36 27 Ω]── USB1-DP ── U_USB_ESD1 3 ═ 4 ── USB1-D+ ──► J_USB1 A6, B6 (D+)
U_USB_ESD1 2 ── DGND

J_USB1 VBUS (A4, A9, B4, B9, one net) ──► U_USB_ESD1 5 ── C49 100 nF ── DGND
J_USB1 CC1 (A5) ──[R37 5.1 kΩ]── DGND     J_USB1 CC2 (B5) ──[R38 5.1 kΩ]── DGND
J_USB1 GND (A1, A12, B1, B12), shield ── DGND     SBU1/2 (A8, B8) not connected
```

`USB1-DN`, `USB1-DP`, `USB1-D-` and `USB1-D+` are the net labels on the sheet. The VBUS net has
no label (KiCad name `Net-(U_USB_ESD1-VBUS)`).

> **VBUS powers nothing.** The cable's 5 V only reaches pin 5 of `U_USB_ESD1`, the reference of
> the ESD clamp, with one capacitor `C49` for all four VBUS pads. The PHY supply USB_OTP_VDD (53)
> is on `+3V3D` from `U_DLDO1`. Never connect VBUS to USB_OTP_VDD, `+3V3D` or `+5V_IN`. The HAT
> must be powered from the Pi header before USB enumerates.

Design choices:

- `R35` and `R36` (27 Ω) sit at the RP2350A pins, as in the RP2350 minimal design (*Hardware
  design with RP2350* §5.1). The RP2040 Pico used 22 Ω.
- `R37` and `R38` (5.1 kΩ) mark the port as a USB-C device.
- `U_USB_ESD1` is only an ESD clamp in the data lines. Pins 1 and 6 are one protected line, 3 and
  4 the other. The board puts D− on 1/6 and D+ on 3/4. Either order works, but D− must not cross
  to D+.
- `J_USB1` (USB4105-GF-A) is horizontal, so the cable leaves at the board edge. It has the same
  16 pin names as the KiCad symbol, through-hole shell stakes and a stock KiCad footprint with a
  3D model. The vertical USB4115 and the SMD-only USB4110 were rejected.
- The RP2350A has no SuperSpeed PHY, so a USB 2.0 receptacle is enough.

On the board the D± pair runs `U_MCU1` → `R35`/`R36` → `U_USB_ESD1` → `J_USB1` without stubs.
The tracks are 0.15 mm wide, apart from about 1 mm per line at 0.3 mm on `B.Cu` between the vias
and `R35`/`R36` ([`h02`](h02_custom_hat_shield.md) §3).

### 1.6 SWD debug (dedicated SWCLK / SWDIO — not GPIO)

| `J_SWD1` pin | Net | RP2350A pin |
|--------------|-----|-------------|
| 1 | `DGND` | |
| 2 | SWCLK | 24 |
| 3 | SWDIO | 25 |

> **Pin order.** The cable of the Raspberry Pi Debug Probe has SWCLK on pin 1 and GND on pin 2.
> Swap these two contacts in the cable before use ([`h08`](h08_rp2350_flashing.md) §2).

RUN (26) is not on `J_SWD1`. Reset the chip with `SW_RESET1`. The probe connects only ground,
SWCLK and SWDIO. `+3V3D` comes from the HAT when the Pi header supplies 5 V. `J_SWD1` is on the
top side (`F.Cu`) about 12 mm from `U_MCU1`, with SWCLK and SWDIO tracks of about 13.5 mm.

### 1.6b Bench test pads

The `mcu` sheet has no test pads (test pad map in [`h02`](h02_custom_hat_shield.md) §6.1).
`DVDD` has no probe point, because the regulator loop (`L2`, `C45`, `C66`) is sensitive to
layout. Check `+3V3D` at `TP_3V3D1` on the power sheet before flashing. For a ground reference
use `J_SWD1` pin 1 or `TP_DGND_PWR1`. The core is healthy if `LED_HB1` blinks and USB or SWD
connects. If USB does not enumerate while `+3V3D` is fine, check the regulator loop and the
crystal before anything else.

### 1.7 GPIO allocation (this HAT)

The canonical map is [`h05` firmware](h05_microcontroller_firmware.md) §1.1 and
`firmware/jtsmm/include/jtsmm/pins.h`.

| GPIO | Function | Goes to |
|------|----------|---------|
| 0, 2, 3, 5 | ADS1299 SPI0 MISO, SCLK, MOSI, /CS | `emg` sheet (Step 4) |
| 1 | not connected | |
| 4 | `LED_USER1` data | `R25` (Step 6, §6.1) |
| 6, 7, 8, 9 | ADS1299 /DRDY, /RESET, /PWDN, START | `emg` sheet (Step 4) |
| 10, 11 | `SW_USER1`, `SW_USER2` | §1.4 |
| 12 | `IMU_DP_INT` | `J_IMU_DP1` pin 5, not used by the firmware (Step 4b) |
| 13 | `TRIG_PIO`, camera trigger | `trigger_io` sheet (Step 5) |
| 14 | `SYNC_LED_PIO` | sheet port only, not connected (Step 5) |
| 15 | `LED_HB1` | `R41` (Step 6) |
| 16, 17 | `IMU_MTA_INT`, `IMU_CRA_INT` | `imu_connectors` sheet (Step 4b) |
| 18, 19 | I2C1 SDA, SCL | `U_MUX1` on `imu_connectors` (Step 4b) |
| 20, 21 | I2C0 SDA, SCL | `J_IMU_MTA1` (Step 4b) |
| 22 | `IMU_NRST` | all three IMU connectors (Step 4b) |
| 23 | `I2C_MUX_RST` | `U_MUX1` RESET, with `R47` 10 kΩ pull-up, not used by the firmware (Step 4b) |
| 24 | `LED_CAP1` | `Q1` through `R56` (§6.0.2) |
| 25 | `LED_FAULT1` | `R24` (Step 6) |
| 26, 27, 28 | `LED_IMU_MTA_ACT`, `LED_IMU_CRA_ACT`, `LED_IMU_DP_ACT` | `LED_MTA1`, `LED_CRA1`, `LED_DP1` on `imu_connectors` (Step 6) |
| 29 | `LED_EMG_LO1` | `R28` (Step 6) |

The HAT+ ID EEPROM is read by the Pi on its own GPIO0 and GPIO1 (header `J1` pins 27 and 28,
[`h02` EEPROM](h02_hat_plus_eeprom_flashing.md)). It has no connection to the RP2350A.

---

## Step 4 — SPI0 and ADS1299 control (to emg sheet)

The ADS1299 on the `emg` sheet hangs on SPI0. The firmware drives /CS (GPIO5) as a plain GPIO.
GPIO1, the hardware chip select of this SPI0 pin set, is not connected.

| Function | GPIO | Hierarchical label | On this sheet |
|----------|------|--------------------|---------------|
| MISO | 0 | `ADS_SPI_MISO` (input) | `R18` 22 Ω |
| SCLK | 2 | `ADS_SPI_CLK` (output) | `R19` 22 Ω |
| MOSI | 3 | `ADS_SPI_MOSI` (output) | `R20` 22 Ω |
| /CS | 5 | `ADS_SPI_CS` (output) | `R61` 22 Ω, `R21` 10 kΩ to `+3V3D` at the GPIO side |
| /DRDY | 6 | `ADS_DRDY` (input) | none. The ADS1299 drives it. `TP_ADS_DRDY1` on the `emg` sheet |
| /RESET | 7 | `ADS_RESET` (output) | `R22` 10 kΩ to `+3V3D` |
| /PWDN | 8 | `ADS_PWDN` (output) | `R23` 10 kΩ to `+3V3D` |
| START | 9 | `ADS_START` (output) | none. The firmware holds it low until the stream starts |

The pull-ups hold the three active-low lines high while the RP2350A is in reset. The 22 Ω series
resistors sit near the RP2350A, at the driving end of each line (TI SBAS499, Figure 80). On the
`emg` sheet the label directions are reversed. The root sheet wiring is in
[`h02` HAT+ walkthrough](h02_hat_plus_schematic_build_guide.md) Part B.

---

## Step 4b — I2C and IMU control (to imu_connectors sheet)

| Function | GPIO | Hierarchical label |
|----------|------|--------------------|
| I2C0 SDA, SCL (MTA, direct) | 20, 21 | `IMU_MTA_SDA`, `IMU_MTA_SCL` |
| I2C1 SDA, SCL (through `U_MUX1`) | 18, 19 | `IMU_CRA_SDA`, `IMU_CRA_SCL` |
| INT MTA, INT CRA | 16, 17 | `IMU_MTA_INT`, `IMU_CRA_INT` (input) |
| shared IMU reset | 22 | `IMU_NRST` (output) |
| INT of the pointer IMU | 12 | `IMU_DP_INT` (input) |
| mux reset | 23 | `I2C_MUX_RST` (output) |

`U_MUX1` (PCA9546APW) and `J_IMU_DP1` are fitted. The CRA IMU reaches I2C1 through mux channel 0,
which the firmware selects at start-up. `J_IMU_DP1` is used only for the sEMG cable shield on its
pin 7. The firmware does not use GPIO12 and GPIO23. `R47` keeps the mux out of reset. Pull-ups,
mux and connectors are described in [`h04` walkthrough](h04_imu_schematic_build_guide.md)
Step 8.

---

## Step 5 — PIO outputs (to trigger_io sheet)

| Function | GPIO | Hierarchical label | Use on revision 0.0.1 |
|----------|------|--------------------|------------------------|
| Camera trigger | 13 | `TRIG_PIO` (output) | the PIO program `trigger_gen` makes the pulses (40 Hz, 12 ms low time in the recordings) |
| Sync LED | 14 | `SYNC_LED_PIO` (output) | ends at the port of the `mcu` sheet, not connected |

`TRIG_PIO` feeds the buffers `U_CSI_1` and `U_TP_1`, the test pad `TP_TRIG_PIO1` and the panel LED
`LED_TRIG1` on the `trigger_io` sheet ([`h06` walkthrough](h06_trigger_io_schematic_build_guide.md)).
The firmware still toggles GPIO14 from a timer for the `flash` command, but no LED driver is on
the board ([`h06` walkthrough](h06_trigger_io_schematic_build_guide.md) Step 4).

---

## Step 6 — Panel LEDs (`mcu` sheet)

| Ref | GPIO | Colour | Circuit | Firmware meaning |
|-----|------|--------|---------|------------------|
| `LED_HB1` | 15 | green | 3.3 V direct, `R41` 470 Ω | heartbeat, toggles every 500 ms |
| `LED_FAULT1` | 25 | red | 3.3 V direct, `R24` 470 Ω | on while a fault is set (EMG watchdog, IMU stream lost), SOS blink after a hard fault |
| `LED_EMG_LO1` | 29 | yellow | 3.3 V direct, `R28` 470 Ω | any sEMG lead-off |
| `LED_CAP1` | 24 | blue | `+5V_IN`, `R27` 470 Ω, switched by `Q1` (§6.0.2) | on while the sEMG stream runs |
| `LED_USER1` | 4 | RGB | `+5V_IN`, data through `R25` 220 Ω (§6.1) | state colours, about 25 % brightness |

The IMU link LEDs (`LED_MTA1`, `LED_CRA1`, `LED_DP1` on GPIO26 to 28) are on the `imu_connectors`
sheet ([`h04` walkthrough](h04_imu_schematic_build_guide.md) Step 6b). The firmware keeps
`LED_DP1` off. The trigger LED `LED_TRIG1` is on the `trigger_io` sheet
([`h06` walkthrough](h06_trigger_io_schematic_build_guide.md) Step 4b), the power LEDs
(`LED_5VIN1`, `LED_3V3D_OK1`, `LED_6V5D_PG1`, `LED_5VA_OK1`) on the power sheet
([`h07` walkthrough](h07_power_schematic_build_guide.md)). The board has no sync LED.

### 6.0 Single-colour panel LEDs (0603)

There are two circuits. Green, red and yellow run directly from a 3.3 V GPIO. The blue LED needs
more voltage and is switched from `+5V_IN`.

#### 6.0.1 3.3 V GPIO-direct (HB, fault, EMG lead-off)

```text
GPIO ──[R 470 Ω]──► LED anode,  LED cathode ── DGND        (GPIO high = LED on)
```

The resistors are RC0603FR-07470RL.

#### 6.0.2 `+5V_IN` switched blue (`LED_CAP1`, GPIO24, `Q1`)

The blue LTST-C190TBKT has a typical forward voltage of about 3.3 V, which leaves no headroom at
a 3.3 V GPIO. It therefore runs from `+5V_IN`, with about 1.7 V across `R27`, and an N-channel
MOSFET switches its cathode. GPIO24 stays active high.

```text
+5V_IN ──[R27 470 Ω]──► LED_CAP1 anode
LED_CAP1 cathode ──► Q1 drain (3)
Q1 source (2) ── DGND
GPIO24 ──[R56 100 Ω]──► Q1 gate (1) ──[R54 100 kΩ]── DGND
```

- GPIO24 high turns `Q1` on (AO3400A, threshold about 1 V), and the LED lights.
- `R54` pulls the gate to ground while GPIO24 floats during reset and boot, so the LED stays off.
- `R56` limits the current that charges the gate capacitance at each edge. The gate draws no
  steady current.
- AO3400A pins in SOT-23: 1 gate, 2 source, 3 drain. Check the footprint against the datasheet
  pinout before soldering.

### 6.1 Programmable user LED (`LED_USER1`, GPIO4)

`LED_USER1` is a WS2812B-2020 addressable RGB LED (catalog H-PAS-09). One GPIO sets any colour
through a one-wire serial protocol, which a PIO program in the firmware generates (colour order
GRB, [`h05` firmware](h05_microcontroller_firmware.md) §4.4).

```text
+5V_IN ──┬──► LED_USER1 VDD (4)
         └── C52 100 nF ── DGND
GPIO4 ──[R25 220 Ω]──► LED_USER1 DIN (3)
LED_USER1 VSS (2) ── DGND,  DOUT (1) not connected
```

- VDD is on `+5V_IN` for correct colours. The data line runs at 3.3 V without a level buffer.
  `R25` sits at the LED, at the end of a track of about 31 mm from GPIO4.
- The firmware scales all colours to about 25 % brightness, because `LED_USER1` and `LED_CAP1`
  both load `+5V_IN`.
- The heartbeat is the separate `LED_HB1`, not the RGB LED.

---

## Step 7 — Hierarchical power

The sheet has no hierarchical power ports. It uses the global power symbols of the power sheet
([`h07` walkthrough](h07_power_schematic_build_guide.md)).

| Net | Source | Used here for |
|-----|--------|---------------|
| `+3V3D` | `U_DLDO1` (TPS73633) on the power sheet | all 3.3 V pins of `U_MCU1`, `U_FLASH1`, pull-ups |
| `+5V_IN` | Pi header 5 V (`HAT_5V0` on the root sheet) | `LED_CAP1` through `R27`, `LED_USER1` VDD |
| `DGND` | power sheet | all grounds on this sheet. Nothing here connects to `AGND` |

---

## Step 8 — ERC

- Every supply pin of `U_MCU1` on its net as in §1.1, `DVDD` not tied to `+3V3D`, VREG_FB on
  `DVDD`, VREG_PGND and both exposed pads (`U_MCU1`, `U_FLASH1`) on `DGND`.
- All six QSPI nets connected, including IO2 and IO3.
- The four VBUS pads on one net with one capacitor (`C49`), CC resistors present.
- GPIO1, GPIO14 (only the sheet port), `J_USB1` SBU1/SBU2 and `LED_USER1` DOUT carry no-connect
  flags or stay open.
- All hierarchical labels of the sheet (`ADS_*`, `IMU_*`, `I2C_MUX_RST`, `LED_IMU_*`,
  `TRIG_PIO`, `SYNC_LED_PIO`) present on the sheet symbol of the root.

---

## Step 9 — PCB layout

On the board (revision 0.0.1):

- **Bottom side (`B.Cu`).** `U_MCU1`, `U_FLASH1`, `Y1` with `C41`, `C42` and `R53`, `L2`, all MCU
  supply capacitors (§1.1.2), `R35`/`R36`, `R18` to `R20`, `R61`, the button and pull-up
  resistors (`R17`, `R21` to `R23`, `R26`, `R40`, `R51`), `R39`, and `Q1` with `R54`/`R56`.
  `U_MCU1` is in the digital part of the board ([`h02`](h02_custom_hat_shield.md) §3 to §4).
- **Top side (`F.Cu`).** `J_USB1`, `U_USB_ESD1` with `C49`, `J_SWD1`, the four buttons and all
  LEDs, including `LED_USER1` (with `R25`, `C52`) and `LED_CAP1` (with `R27`). `SW_RESET1` and
  `SW_BOOTSEL1` sit below the 40-pin header (y ≈ 10.5 mm), `SW_USER1` and `SW_USER2` next to the
  camera cable slot (x ≈ 41 to 45 mm, y ≈ 40 to 44 mm). `LED_USER1`, `LED_EMG_LO1`, `LED_FAULT1`
  and `LED_CAP1` form one column at x ≈ 15 mm together with the IMU LEDs. `LED_HB1` is near
  `SW_USER2` ([`h02`](h02_custom_hat_shield.md) §4).
- **Exposed pads.** Four vias of 0.4 mm drill under `U_MCU1` and four under `U_FLASH1` to the
  `DGND` plane.
- **Crystal.** XIN about 12 mm of track (`U_MCU1` → `Y1` → `C41`), XOUT about 4 mm to `R53` and
  4 mm from `R53` to `Y1`/`C42`, all on `B.Cu`.
- **USB.** `J_USB1` on the short edge of the HAT+ core (x = 65 mm), D± routing as in §1.5.
- **SWD.** Tracks of about 13.5 mm (§1.6).
- **Long single lines.** GPIO4 to `R25` about 31 mm, GPIO24 to `Q1` about 14 mm.

---

## Options not on revision 0.0.1

None of these has a symbol on the sheet or a footprint on the board:

| Option | What it would change |
|--------|----------------------|
| ±10 ppm crystal | ABM8-12.000MHZ-12-B1U-T with 18 pF and no series resistor instead of the default set (§1.3) |
| External 1.1 V LDO for `DVDD` | on-chip regulator off, no `L2` (RP2350 datasheet Figure 21), for lower switching noise |
| 2×5 ARM debug header | 10-pin ribbon instead of `J_SWD1` ([`h08`](h08_rp2350_flashing.md) §4.3) |
| Sync LED driver on GPIO14 | MOSFET, resistor and LED connector ([`h06` walkthrough](h06_trigger_io_schematic_build_guide.md) Step 4) |

## See also

[`h05` firmware](h05_microcontroller_firmware.md), [`h08` flashing](h08_rp2350_flashing.md),
[`h02` HAT design](h02_custom_hat_shield.md), [`h04` IMU sheet](h04_imu_schematic_build_guide.md),
[`h06` trigger I/O sheet](h06_trigger_io_schematic_build_guide.md),
[`h07` power sheet](h07_power_schematic_build_guide.md),
[`h09` footprints](h09_footprint_master_table.md),
[`h10` layout](h10_kicad_pcb_layout_guide.md),
[schematic conventions](_schematic_build_guide_conventions.md).

<!-- docs-reviewed: 2026-12-17 -->
