<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# h05 — MCU sheet (schematic walkthrough)

This page walks through the microcontroller sheet of the HAT,
`hardware/jtsmm_hat/sheets/mcu.kicad_sch`, as built on board revision 0.0.1. Read it to check,
repair or change this part of the board. What the firmware does with the pins is in
[`h05` firmware](h05_microcontroller_firmware.md), how to flash in [`h08`](h08_rp2350_flashing.md).

## At a glance

| Block | Parts | Section |
|-------|-------|---------|
| Microcontroller and supply | RP2350A `U_MCU1`, +3V3D, on-chip 1.1 V converter with `L2` | §1.1 |
| Clock | 12 MHz crystal `Y1` | §1.2, §1.3 |
| Boot flash | 16 MiB `U_FLASH1` | §1.3b |
| USB to the Pi | USB-C `J_USB1`, ESD part `U_USB_ESD1`. The cable does not power the board | §1.5 |
| Debug | 3-pin socket `J_SWD1` | §1.6 |
| Panel | four buttons, five LEDs | §1.4, Step 6 |
| Links to other sheets | sEMG, IMUs, camera trigger | Step 4, 4b, 5 |

Pin numbers are package pins of the QFN-60. GPIO numbers are the names used in the firmware. The
drawing legend is in the [schematic conventions](_schematic_build_guide_conventions.md).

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
| Capacitors | values in §1.1, §1.3b, §1.5 and Step 6 | `Device:C` | 0402: all 100 nF, `C45`, `C66`. 0603: `C40`, `C41`, `C42`, `C44`, `C46`. 0805: `C39` |

The sheet uses the global power symbols `jtsmm:+3V3D`, `jtsmm:+5V_IN` and `jtsmm:DGND`. The I2C
pull-ups of the IMUs are on the [IMU sheet](h04_imu_schematic_build_guide.md).

## Step 1 — RP2350A minimum system

A bare RP2350A needs a supply, a clock, a flash with the program and a way to load it. The circuit
follows the minimal design example in the Raspberry Pi document *Hardware design with RP2350*.

### 1.1 Power, ground, and on-chip 1.1 V SMPS core regulator

The chip runs on 3.3 V (`+3V3D`) and makes its own 1.1 V core supply (`DVDD`). A small switching
converter in the chip chops the 3.3 V at the pin `VREG_LX`. The inductor `L2` and the capacitors
behind it smooth the result to 1.1 V.

| RP2350A pin | Net | Connection |
|-------------|-----|------------|
| IOVDD (1, 11, 20, 30, 38, 45) | `+3V3D` | nine 100 nF 0402 (`C47`, `C48`, `C50`, `C51`, `C67` to `C71`), bulk `C39` 10 µF 0805 |
| ADC_AVDD (44), USB_OTP_VDD (53), QSPI_IOVDD (54) | `+3V3D` | same net and capacitors. Not the VBUS of the USB cable (§1.5) |
| VREG_VIN (49) | `+3V3D` | `C45` 4.7 µF 0402 to `DGND`, input capacitor of the regulator |
| VREG_AVDD (46) | `+3V3D` through `R39` (33 Ω) | `C40` 4.7 µF 0603 to `DGND` |
| VREG_LX (48) | switch node | `L2` pad 2 |
| VREG_FB (50), DVDD (6, 23, 39) | `DVDD` | `L2` pad 1, `C66` 4.7 µF 0402 at `L2`, `C46` 4.7 µF 0603, `C64` and `C65` 100 nF 0402 |
| VREG_PGND (47), exposed pad (61) | `DGND` | four vias of 0.4 mm drill under the exposed pad |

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

- KiCad names the `DVDD` net `Net-(U_MCU1-VREG_FB)`, because it has no label.
- `C49` and `C52` are on this sheet but do not supply the chip. `C49` belongs to USB (§1.5), `C52`
  to the RGB LED (§6.1).
- The sheet has two `PWR_FLAG` symbols, at `L2` and next to `C40`.

### 1.1.2 MCU decoupling — 0402 capacitors and placement

Each supply pin has its own small capacitor close by. It delivers the short current pulses of the
chip, which would otherwise disturb the supply. The table gives the distance from capacitor pad to
chip pad on the board. The chip and all these capacitors are on the bottom side.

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
| C39 | `+3V3D` | bulk capacitor for the whole net | about 9 mm |

| Value | Part (Murata) | Used for |
|-------|---------------|----------|
| 100 nF, 0402 | GRM155R71C104KA88D (X7R, LCSC C71629) | the nine at `+3V3D`, `C64`, `C65` |
| 4.7 µF, 0402 | GRM155R61E475ME15D | `C45`, `C66` |
| 4.7 µF, 0603 | GRM188R61A475KE15D | `C40`, `C46` |

The converter loop (`L2`, `C45`, `C66`) sits next to pins 48 to 50, away from the sEMG inputs
([`h10` layout](h10_kicad_pcb_layout_guide.md) §5.2).

### 1.2 Crystal (12 MHz)

USB and the bootloader need the exact clock of a 12 MHz crystal.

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

### 1.3 Crystal and load capacitors belong together

A crystal runs at its nominal frequency only with the load capacitance `C_L` of its data sheet. The
two capacitors and the stray capacitance of the board make up this load:

```text
C_L ≈ C_ext / 2 + C_stray      so      C_ext ≈ 2 × (C_L − C_stray)
```

`C_ext` is the value of each capacitor, `C_stray` is about 3 pF. `R53` limits the power into the
crystal.

| Tier | Crystal | Accuracy | C_L | Load caps | Series R | On revision 0.0.1 |
|------|---------|-----------|-----|-----------|----------|-------------------|
| Default | ABM8-272-T3 | ±30 ppm | 10 pF | 15 pF (`C41`, `C42`) | `R53` 1 kΩ | fitted |
| Option | ABM8-12.000MHZ-12-B1U-T (LCSC C1986854) | ±10 ppm | 12 pF | 18 pF C0G | none | not on the board |

> [!WARNING]
> Change crystal, capacitors and resistor only as a set. The wrong capacitors detune the oscillator
> and can stop USB and the bootloader.

Crystals with a `C_L` of 18 pF (for example ABM8G-18-D2-T) need 27 to 33 pF and fit neither row.

### 1.3b QSPI boot flash (`U_FLASH1`)

The RP2350A has no internal flash. It boots from the W25Q128JVP (16 MiB) over four data lines.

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

On the board the flash sits on the bottom side, about 14 mm from the chip. The clock track is about
16 mm long. Four vias connect the exposed pad to the `DGND` plane.

### 1.4 Buttons — RUN, BOOTSEL, USER (RP2350 minimal pattern)

Each button pulls its line to ground through 1 kΩ. Idle is high, pressed is low. The resistor limits
the current if the chip drives the line at the same time.

```text
RUN (26)        ──► SW_RESET1 ──[R16 1 kΩ]──► DGND        internal pull-up only
~QSPI_SS (60)   ──[R17 1 kΩ]──► SW_BOOTSEL1 ──► DGND      R51 10 kΩ to +3V3D (§1.3b)
GPIO10          ──[R26 1 kΩ]──► SW_USER1 ──► DGND         internal pull-up (firmware)
GPIO11          ──[R40 1 kΩ]──► SW_USER2 ──► DGND         internal pull-up (firmware)
```

| Button | Effect |
|--------|--------|
| `SW_RESET1` | resets the chip. On release it boots from flash |
| `SW_BOOTSEL1` | held at power-on or reset, starts the USB bootloader instead of the flash |
| `SW_USER1` | starts or stops a capture from the panel |
| `SW_USER2` | runs an LED demo of 15 s |

- To load firmware with these buttons follow [`h08`](h08_rp2350_flashing.md) §6.2.
- Do not press `SW_BOOTSEL1` while the firmware runs. It pulls the select line of the running flash.
- The circuit avoids the internal pull-downs of the RP2350, which have a fault (erratum RP2350-E9).

### 1.5 USB device port (dedicated USB_DM / USB_DP — not GPIO)

The Pi talks to the HAT over USB Full Speed (12 Mbit/s), through a cable from a Pi USB port to
`J_USB1`.

```text
U_MCU1 USB_DM (51) ──[R35 27 Ω]── USB1-DN ── U_USB_ESD1 1 ═ 6 ── USB1-D- ──► J_USB1 A7, B7 (D−)
U_MCU1 USB_DP (52) ──[R36 27 Ω]── USB1-DP ── U_USB_ESD1 3 ═ 4 ── USB1-D+ ──► J_USB1 A6, B6 (D+)
U_USB_ESD1 2 ── DGND

J_USB1 VBUS (A4, A9, B4, B9, one net) ──► U_USB_ESD1 5 ── C49 100 nF ── DGND
J_USB1 CC1 (A5) ──[R37 5.1 kΩ]── DGND     J_USB1 CC2 (B5) ──[R38 5.1 kΩ]── DGND
J_USB1 GND (A1, A12, B1, B12), shield ── DGND     SBU1/2 (A8, B8) not connected
```

> [!WARNING]
> The 5 V of the USB cable (VBUS) powers nothing. Never connect VBUS to USB_OTP_VDD, `+3V3D` or
> `+5V_IN`. The HAT must get its 5 V from the Pi header before USB can work.

| Part | Purpose |
|------|---------|
| `R35`, `R36` (27 Ω) | match the data lines to the cable. They sit at the chip |
| `R37`, `R38` (5.1 kΩ) | tell the host that a USB-C device is connected |
| `U_USB_ESD1` | clamps static discharges. Pins 1 and 6 are one line, 3 and 4 the other. Do not swap D− and D+ |
| `C49` (100 nF) | one capacitor for all four VBUS pads |
| `J_USB1` | horizontal, so the cable leaves at the board edge. Shell pins go through the board |

`USB1-DN`, `USB1-DP`, `USB1-D-` and `USB1-D+` are the net labels on the sheet. KiCad names the VBUS
net `Net-(U_USB_ESD1-VBUS)`. The D± pair has no stubs. Its tracks are 0.15 mm wide, except about
1 mm per line at 0.3 mm next to `R35` and `R36`.

### 1.6 SWD debug (dedicated SWCLK / SWDIO — not GPIO)

| `J_SWD1` pin | Net | RP2350A pin |
|--------------|-----|-------------|
| 1 | `DGND` | |
| 2 | SWCLK | 24 |
| 3 | SWDIO | 25 |

> [!WARNING]
> The cable of the Raspberry Pi Debug Probe has SWCLK on pin 1 and GND on pin 2. Swap these two
> contacts in the cable before use ([`h08`](h08_rp2350_flashing.md) §2).

The probe does not power the board. The reset line is not on the connector, so use `SW_RESET1`.
`J_SWD1` is on the top side, about 12 mm from the chip, with tracks of about 13.5 mm.

### 1.6b Bench test pads

This sheet has no test pads ([map of all pads](h02_custom_hat_shield.md)). Check the part like this:

1. Measure `+3V3D` at `TP_3V3D1` before you flash. Ground is `J_SWD1` pin 1 or `TP_DGND_PWR1`.
   Expect about 3.3 V.
2. Flash the firmware. `LED_HB1` blinks, so supply, clock, core and flash work.
3. If USB does not appear although `+3V3D` is fine, check the 1.1 V converter (`L2`, `C45`, `C66`)
   and the crystal first.

`DVDD` has no pad, because a probe would disturb the converter.

### 1.7 GPIO allocation (this HAT)

The canonical map is [`h05` firmware](h05_microcontroller_firmware.md) §1.1. This table points to the
sections of this page.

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

## Step 4 — SPI0 and ADS1299 control (to emg sheet)

The sEMG converter ADS1299 is on the [`emg` sheet](h03_emg_schematic_build_guide.md). Eight lines
connect it.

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

- The pull-ups keep the three active-low lines high while the RP2350A is in reset.
- The 22 Ω resistors damp ringing on the fast lines (TI SBAS499, Figure 80).
- On the `emg` sheet the label directions are reversed.

## Step 4b — I2C and IMU control (to imu_connectors sheet)

Each IMU has its own I2C bus. The head IMU (CRA) goes through channel 0 of the mux `U_MUX1`, the jaw
IMU (MTA) is connected directly.

| Function | GPIO | Hierarchical label |
|----------|------|--------------------|
| I2C0 SDA, SCL (MTA, direct) | 20, 21 | `IMU_MTA_SDA`, `IMU_MTA_SCL` |
| I2C1 SDA, SCL (through `U_MUX1`) | 18, 19 | `IMU_CRA_SDA`, `IMU_CRA_SCL` |
| INT MTA, INT CRA | 16, 17 | `IMU_MTA_INT`, `IMU_CRA_INT` (input) |
| shared IMU reset | 22 | `IMU_NRST` (output) |
| INT of the pointer IMU | 12 | `IMU_DP_INT` (input) |
| mux reset | 23 | `I2C_MUX_RST` (output) |

`J_IMU_DP1` is fitted for a later pointer IMU. Today it only carries the sEMG cable shield on pin 7.
GPIO12 and GPIO23 are wired but not used by the firmware, and `R47` keeps the mux out of reset. Mux,
pull-ups and connectors are in the [IMU walkthrough](h04_imu_schematic_build_guide.md).

## Step 5 — PIO outputs (to trigger_io sheet)

| Function | GPIO | Hierarchical label | Use on revision 0.0.1 |
|----------|------|--------------------|------------------------|
| Camera trigger | 13 | `TRIG_PIO` (output) | buffers, test pad and LED on the [trigger sheet](h06_trigger_io_schematic_build_guide.md) |
| Sync LED | 14 | `SYNC_LED_PIO` (output) | ends at the port of this sheet, not connected |

## Step 6 — Panel LEDs (`mcu` sheet)

| Ref | GPIO | Colour | Circuit | Meaning |
|-----|------|--------|---------|------------------|
| `LED_HB1` | 15 | green | `R41` 470 Ω | toggles every 500 ms while the firmware runs |
| `LED_FAULT1` | 25 | red | `R24` 470 Ω | on while a fault is set, blinks SOS after a crash |
| `LED_EMG_LO1` | 29 | yellow | `R28` 470 Ω | an sEMG electrode is off |
| `LED_CAP1` | 24 | blue | `+5V_IN`, `R27` 470 Ω, `Q1` (§6.0.2) | on while sEMG streams |
| `LED_USER1` | 4 | RGB | `+5V_IN`, `R25` 220 Ω (§6.1) | state colours |

The LEDs of the IMUs, the trigger and the supplies are on their own sheets
([overview](h02_custom_hat_shield.md) §4).

### 6.0 Single-colour panel LEDs (0603)

#### 6.0.1 Green, red and yellow run from the GPIO

```text
GPIO ──[R 470 Ω]──► LED anode,  LED cathode ── DGND        (GPIO high = LED on)
```

The resistors are RC0603FR-07470RL.

#### 6.0.2 Blue runs from 5 V (`LED_CAP1`, GPIO24, `Q1`)

A blue LED needs about 3.3 V itself, so a 3.3 V pin cannot light it through a resistor. It gets 5 V,
and the transistor `Q1` switches it to ground. GPIO24 high turns it on.

```text
+5V_IN ──[R27 470 Ω]──► LED_CAP1 anode
LED_CAP1 cathode ──► Q1 drain (3)
Q1 source (2) ── DGND
GPIO24 ──[R56 100 Ω]──► Q1 gate (1) ──[R54 100 kΩ]── DGND
```

- `R54` keeps the LED off while GPIO24 floats during boot.
- `R56` limits the current that charges the gate.
- `Q1` pins (AO3400A, SOT-23): 1 gate, 2 source, 3 drain. Check them against the data sheet before
  you solder a replacement.

### 6.1 Programmable user LED (`LED_USER1`, GPIO4)

`LED_USER1` is a WS2812B-2020. It contains a small controller, so one data line sets any colour
([`h05` firmware](h05_microcontroller_firmware.md) §4.4).

```text
+5V_IN ──┬──► LED_USER1 VDD (4)
         └── C52 100 nF ── DGND
GPIO4 ──[R25 220 Ω]──► LED_USER1 DIN (3)
LED_USER1 VSS (2) ── DGND,  DOUT (1) not connected
```

The data line runs at 3.3 V without a level shifter. `R25` sits at the LED, at the end of a track of
about 31 mm.

## Step 7 — Hierarchical power

The sheet has no power ports. It uses the global nets of the
[power sheet](h07_power_schematic_build_guide.md).

| Net | Source | Used here for |
|-----|--------|---------------|
| `+3V3D` | `U_DLDO1` (TPS73633) | `U_MCU1`, `U_FLASH1`, pull-ups |
| `+5V_IN` | Pi header 5 V | `LED_CAP1`, `LED_USER1` |
| `DGND` | power sheet | all grounds. Nothing here connects to `AGND` |

## Step 8 — ERC

Check in KiCad:

- Every supply pin of `U_MCU1` is on the net of §1.1. `DVDD` is not tied to `+3V3D`.
- VREG_FB is on `DVDD`. VREG_PGND and the exposed pads of `U_MCU1` and `U_FLASH1` are on `DGND`.
- All six QSPI nets are connected, including IO2 and IO3.
- The four VBUS pads are one net with one capacitor (`C49`). Both CC resistors are present.
- GPIO1, GPIO14 (only the sheet port), SBU1, SBU2 and `LED_USER1` DOUT stay open or carry a
  no-connect flag.
- All hierarchical labels (`ADS_*`, `IMU_*`, `I2C_MUX_RST`, `LED_IMU_*`, `TRIG_PIO`,
  `SYNC_LED_PIO`) are on the sheet symbol of the root.

## Step 9 — PCB layout

| Side | Parts of this sheet |
|------|---------------------|
| Bottom (`B.Cu`) | `U_MCU1`, `U_FLASH1`, crystal, `L2`, supply capacitors, `Q1`, all resistors except those in the next row |
| Top (`F.Cu`) | `J_USB1`, `U_USB_ESD1`, `J_SWD1`, buttons, LEDs, `C49`, `C52`, `R16`, `R24`, `R25`, `R27`, `R28`, `R37`, `R38`, `R41` |

| Item | Position or length |
|------|--------------------|
| `SW_RESET1`, `SW_BOOTSEL1` | below the 40-pin header, y ≈ 10.5 mm |
| `SW_USER1`, `SW_USER2` | next to the camera cable slot, x ≈ 41 to 45 mm, y ≈ 40 to 44 mm |
| `LED_USER1`, `LED_EMG_LO1`, `LED_FAULT1`, `LED_CAP1` | one column with the IMU LEDs, x ≈ 15 mm |
| `J_USB1` | short edge of the board, x = 65 mm |
| Crystal tracks | XIN about 12 mm, XOUT about 4 mm to `R53` and 4 mm on to `Y1` |
| Long single lines | GPIO4 to `R25` about 31 mm, GPIO24 to `Q1` about 14 mm |

The whole board is in [`h02`](h02_custom_hat_shield.md) §3 and §4.

## Options not on revision 0.0.1

| Option | What it would change |
|--------|----------------------|
| ±10 ppm crystal | set of §1.3 |
| External 1.1 V regulator for `DVDD` | on-chip converter off, no `L2`, less switching noise (RP2350 data sheet, Figure 21) |
| 2×5 Arm debug header | 10-pin ribbon instead of `J_SWD1` ([`h08`](h08_rp2350_flashing.md) §4.3) |
| Sync LED driver on GPIO14 | [trigger sheet](h06_trigger_io_schematic_build_guide.md) Step 4 |

## See also

- [`h05` firmware](h05_microcontroller_firmware.md), the pin map and the commands
- [`h08` flashing](h08_rp2350_flashing.md)
- [`h02` HAT design](h02_custom_hat_shield.md)
- [`h07` power sheet](h07_power_schematic_build_guide.md)
- [`h10` layout](h10_kicad_pcb_layout_guide.md)

<!-- docs-reviewed: 2026-12-30 -->
