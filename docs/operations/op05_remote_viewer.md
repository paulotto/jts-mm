<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# op05 — Remote viewer over the network

Operator guide for live EMG/IMU viewing from a laptop while the Pi owns the HAT USB connection.
During a participant session the laptop reaches the Pi over Wi-Fi only
([`op04`](op04_emg_study_safety_sop.md) E1). Ethernet is for installing and bench work without
electrodes.

## Architecture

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

| Role | USB | Network |
|------|-----|---------|
| **Pi (production)** | HAT → Pi USB | Serves viewer on `0.0.0.0:8770` |
| **Laptop** | Not required | Opens `http://<pi-ip>:8770/` |
| **Dev PC** | HAT → PC USB | Viewer on localhost |

**Important:** only one process may own the HAT USB bulk endpoint. During recording use `jtsmm record` (with `host.viewer.enabled: true` or `--viewer`), not a separate `jtsmm view` in parallel.

## One-time Pi setup

```bash
# Wi-Fi rig (needed for participant sessions) — prefer running WITHOUT sudo (privileged steps use sudo internally).
# sudo strips exported JTSMM_WIFI_* unless you use sudo -E or ~/.jtsmm/wifi.env
export JTSMM_WIFI_SSID='LabNet'
export JTSMM_WIFI_PSK='secret'
./scripts/install_pi.sh

# Or credentials file (works with sudo ./scripts/install_pi.sh):
mkdir -p ~/.jtsmm
printf '%s\n' "JTSMM_WIFI_SSID='LabNet'" "JTSMM_WIFI_PSK='secret'" > ~/.jtsmm/wifi.env
chmod 600 ~/.jtsmm/wifi.env
sudo ./scripts/install_pi.sh

# Re-install on same network: SSID only (password optional)
./scripts/install_pi.sh --wifi-ssid 'LabNet'

# Ethernet-only rig, for installing and bench work without electrodes (no Wi-Fi profile):
./scripts/install_pi.sh --skip-wifi
```

The installer sets hostname **`jtsmm`**, mDNS (`jtsmm.local`), `ufw` (SSH + port 8770), and Wi-Fi profiles when configured. Default: **dual profiles** per SSID (`jtsmm-wifi-<ssid>-5` and `-24`); **5 GHz autoconnect priority 100**, 2.4 GHz **50**.

Manual Wi-Fi re-run when the password is already stored:

```bash
# Each SSID gets dual profiles: jtsmm-wifi-<ssid>-5 (preferred) and -24
sudo ./scripts/pi_network.sh --wifi-ssid LabNet --wifi-psk 'secret'
sudo ./scripts/pi_network.sh --wifi-ssid OtherNet --wifi-psk 'secret'   # both bands if visible
sudo ./scripts/pi_network.sh --wifi-ssid LabNet --wifi-band 5      # 5 GHz only
# pass --wifi-psk only for a new SSID or password rotation
```

Optional `~/.jtsmm/wifi.env` keys: `JTSMM_WIFI_BAND=both|5|2.4`, `JTSMM_WIFI_CHANNEL=36`.

List profiles: `nmcli connection show | grep jtsmm-wifi-`  
Active profile is tracked in `/var/lib/jtsmm/wifi_active_profile` (used by `pi_wifi enable`).

## Each session

**On the Pi (SSH):**

```bash
source ~/jtsmm/venv/bin/activate
jtsmm doctor
jtsmm record
# stderr prints LAN viewer URLs when host.viewer.enabled is true
```

The commands load the configuration file of the recommended setup
([`s08`](../software/s08_runtime_configuration.md#which-file-is-loaded)). The full checklist of a
session is [`op01`](op01_setup_checklist.md).

**On the laptop (on the Wi-Fi network of the Pi):**

```
http://jtsmm.local:8770/
# or http://<pi-ip>:8770/
```

**SSH tunnel fallback:**

```bash
ssh -L 8770:127.0.0.1:8770 pi@jtsmm.local
# laptop browser: http://localhost:8770/
```

## Modes

| Goal | Pi command | Laptop |
|------|------------|--------|
| Record + live view | `jtsmm record` (viewer on by default in Pi template) | Browser → `:8770` |
| Record without viewer | `jtsmm record --no-viewer` | — |
| Live monitor only | `jtsmm view` | Browser → `:8770` |
| Replay finished session | `jtsmm replay ~/jtsmm_data/.../session.h5` | Browser → `:8770` |

## Operator notes

Type into the note bar at the bottom and press Enter (or **mark**).

During `jtsmm record` each note is written to `/events` of the session file (`kind = "note"`).
It carries the master-clock time of its arrival on the Pi, a few milliseconds after it was typed.
The viewer flashes "note saved to session file", and the summary at the end of the take prints
`viewer notes: N saved to /events`.

In `jtsmm view` and `jtsmm replay` the notes stay in the memory of the viewer only. Check the
stored notes afterwards with `jtsmm integrity check` (row "viewer notes") or
`Session.open(path).notes()`.

## Wi-Fi off during capture (RF quiet)

On the bench over Ethernet, without electrodes on a person, Wi-Fi can be switched off near the
sEMG rig. During a participant session Wi-Fi stays on, because it is the only link to the Pi
([`op04`](op04_emg_study_safety_sop.md) E1).

```bash
pi_wifi disable --duration 3h
jtsmm record ...
pi_wifi enable   # or auto after duration
```

State persists across reboot via `jtsmm-wifi-guard.service` + timer.

## Configuration (`host.viewer`)

```yaml
host:
  viewer:
    enabled: true
    bind_host: 0.0.0.0
    port: 8770
```

CLI flags (`--viewer`, `--no-viewer`, `--viewer-host`, `--viewer-port`) override YAML.

## Troubleshooting

| Symptom | Likely cause | Fix |
|---------|--------------|-----|
| Connection refused on laptop | Viewer not running, wrong port, or `ufw` | `jtsmm record`; check `sudo ufw status` for `8770/tcp` |
| `ImportError: fastapi` on Pi | Viewer extra not installed | Re-run `install_pi.sh` or `pip install 'jtsmm[viewer]'` |
| USB conflict / garbled capture | `jtsmm view` + `jtsmm record` together | Use in-recording tap only (`record`, not parallel `view`) |
| Wi-Fi install fails / no `jtsmm-wifi-*` profile | AP not visible on scanned band, or script exited before Wi-Fi step | `git pull`; for 2.4-only SSID use `--wifi-band 2.4`; for lab 5 GHz use `--wifi-band 5 --wifi-channel 36` |
| Script stops after first line | `set -e` exit (bad `wifi.env`, sudo, nmcli) | Re-run with `bash -x ./scripts/pi_network.sh ...`; check `~/.jtsmm/wifi.env` syntax |

## See also

[`op01` setup checklist](op01_setup_checklist.md),
[`s07` live view and storage](../software/s07_visualization_storage.md).

<!-- docs-reviewed: 2026-12-17 -->
