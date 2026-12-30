<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# op05 — Remote viewer over the network

The viewer shows the live signals of a recording in the browser of a laptop. The Pi keeps the USB link to
the HAT and sends the picture over the network. The laptop needs no software except a browser.

> [!WARNING]
> With electrodes on a participant, the laptop reaches the Pi over Wi-Fi only. Use Ethernet only for
> installing and for bench work without electrodes ([`op04`](op04_emg_study_safety_sop.md)).

```mermaid
flowchart LR
  subgraph pi [Raspberry_Pi_5]
    Record[jtsmm_record]
    Viewer[ViewerServer_8770]
    HAT_USB[HAT_USB]
    Record --> HAT_USB
    Record -->|TapSource| Viewer
  end
  subgraph laptop [Operator_laptop]
    Browser[Browser]
  end
  HAT_USB --- MCU[RP2350_HAT]
  Browser -->|HTTP_WS_port_8770| Viewer
  laptop -->|SSH_optional| pi
```

## 1. In each session

You need the installed recorder ([`h00`](../hardware/h00_build_guide.md)) and a laptop on the same Wi-Fi as the
Pi.

1. Log in to the Pi from the laptop.

   ```bash
   ssh pi@jtsmm.local
   source ~/jtsmm/venv/bin/activate
   ```

2. Start one of the programs below. The terminal prints the address of the viewer.
3. Open `http://jtsmm.local:8770/` in the browser. If the name is not found, use the IP address of the Pi,
   `http://<pi-ip>:8770/`.
4. The curves run. If not, see §5.

| Goal | Command on the Pi |
|------|-------------------|
| Record with live view (default) | `jtsmm record` |
| Record without viewer | `jtsmm record --no-viewer` |
| Look at the signals without recording | `jtsmm view` |
| Replay a finished session | `jtsmm replay ~/jtsmm_data/.../session.h5` |

> [!NOTE]
> Never run `jtsmm view` next to `jtsmm record`. Only one program can use the USB link of the HAT, and the
> recording already contains the viewer.

If the network blocks the port, use an SSH tunnel and open `http://localhost:8770/`.

```bash
ssh -L 8770:127.0.0.1:8770 pi@jtsmm.local
```

## 2. Notes during a take

Type into the note bar at the bottom and press Enter. During `jtsmm record` the viewer shows "note saved
to session file". The note is stored in `/events` with the time of its arrival on the Pi, a few
milliseconds after you typed it. The summary at the end prints how many notes were saved.

In `jtsmm view` and `jtsmm replay`, notes are not saved to a file.

## 3. Set up the network once

The installer sets the name `jtsmm`, opens the firewall for SSH and port 8770, and creates the Wi-Fi
profiles. It is part of the build ([`h00`](../hardware/h00_build_guide.md)). To set or change the Wi-Fi later,
run these commands in the repository on the Pi.

```bash
export JTSMM_WIFI_SSID='<network>' JTSMM_WIFI_PSK='<password>'
./scripts/pi_network.sh          # without sudo, which would drop the two variables
```

It worked when `nmcli connection show | grep jtsmm-wifi-` lists the profiles. Each network gets one profile
for 5 GHz (preferred) and one for 2.4 GHz.

| Goal | Command |
|------|---------|
| Install without Wi-Fi, for the bench | `./scripts/install_pi.sh --skip-wifi` |
| Add another network | `sudo ./scripts/pi_network.sh --wifi-ssid <network> --wifi-psk '<password>'` |
| Use only one band | add `--wifi-band 5` or `--wifi-band 2.4` |

To keep the password out of the terminal history, put both variables into `~/.jtsmm/wifi.env` and protect the
file with `chmod 600`. The installer reads it, also with `sudo`.

Optional entries are `JTSMM_WIFI_BAND` (both, 5 or 2.4) and `JTSMM_WIFI_CHANNEL`.

## 4. Settings

The viewer is set in the configuration file. The options `--viewer`, `--no-viewer`, `--viewer-host` and
`--viewer-port` override it for one run.

```yaml
host:
  viewer:
    enabled: true
    bind_host: 0.0.0.0
    port: 8770
```

**Wi-Fi off on the bench.** Without electrodes on a person and with an Ethernet connection, the Wi-Fi radio can
be switched off to keep it away from the sEMG. The setting survives a reboot. During a session with a
participant Wi-Fi stays on, because it is the only link to the Pi.

```bash
pi_wifi disable --duration 3h
pi_wifi enable                   # or automatic after the time
```

## 5. Troubleshooting

| Symptom | Cause | Fix |
|---------|-------|-----|
| Browser reports "connection refused" | viewer not running, wrong port or firewall | start `jtsmm record`, check `sudo ufw status` for `8770/tcp` |
| `ImportError: fastapi` | viewer package missing | run `./scripts/install_pi.sh` again |
| USB conflict or broken signals | `jtsmm view` and `jtsmm record` at the same time | stop `jtsmm view` |
| No `jtsmm-wifi-` profile | network not visible on the band | add `--wifi-band 2.4`, or `--wifi-band 5 --wifi-channel 36` |
| Script stops at once | error in `wifi.env` or missing rights | check the file, run `bash -x ./scripts/pi_network.sh ...` |

## See also

- [`op01` setup checklist](op01_setup_checklist.md)
- [`op03` troubleshooting](op03_troubleshooting.md)
- [`s07` live view and storage](../software/s07_visualization_storage.md)

<!-- docs-reviewed: 2026-12-30 -->
