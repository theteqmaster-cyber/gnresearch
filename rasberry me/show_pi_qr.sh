#!/usr/bin/env bash
# Discover Master Pi 4 live on Wi-Fi (UDP 45458), display its Host IP + Status + Terminal QR Code
set -euo pipefail

PY_BIN="python3"
if [ -x "/var/www/html/mshare/.venv/bin/python3" ]; then
  PY_BIN="/var/www/html/mshare/.venv/bin/python3"
fi

"$PY_BIN" - <<'PY'
import json, socket, sys, urllib.request

info = None
try:
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        s.settimeout(1.5)
        s.sendto(b"MASTERPI_DISCOVER_V1", ("255.255.255.255", 45458))
        data, _ = s.recvfrom(2048)
    info = json.loads(data.decode("utf-8", errors="ignore"))
except Exception:
    pass

if not info:
    try:
        with open("/tmp/master_pi_last.json") as f:
            cached = json.load(f)
        with urllib.request.urlopen(cached["url"].rstrip("/") + "/api/status", timeout=2.0) as r:
            st = json.loads(r.read().decode("utf-8"))
        info = {
            "lan_ip": st["system"]["lan_ip"],
            "url": st["system"]["url"],
            "temp_c": st["system"]["temp_c"],
            "bt_connected": st["bt"]["connected"],
            "bt_battery": st["bt"]["battery"],
            "wifi_ssid": st["system"]["wifi_ssid"],
        }
    except Exception:
        print("[!] Master Pi not reachable on Wi-Fi right now. Make sure it is powered on.")
        sys.exit(1)

url = info.get("url") or f"http://{info['lan_ip']}"
bt_str = f"BT3401 Connected ({info.get('bt_battery')}%)" if info.get("bt_connected") else "BT3401 Disconnected"
print("======================================================")
print(f"  MASTER PI 4 LIVE  :  {url}")
print(f"  Host IP / Wi-Fi   :  {info.get('lan_ip')}  ({info.get('wifi_ssid') or 'LAN'})")
print(f"  Temp / Speaker    :  {info.get('temp_c')}°C  |  {bt_str}")
print("======================================================\n")

try:
    import qrcode
    qr = qrcode.QRCode(border=2)
    qr.add_data(url)
    qr.make(fit=True)
    qr.print_ascii(invert=True)
except Exception:
    print(f"(Scan/open {url} from your phone or check the Gateway Connect modal for SVG QR!)")
PY

