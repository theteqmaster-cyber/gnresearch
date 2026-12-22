#!/usr/bin/env bash
# Deploy & enable Master Pi v5 headless stack on master@192.168.10.58 (atomic zero-downtime static swap)
set -euo pipefail

PI_HOST="${1:-master@192.168.10.58}"
SRC_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/masterpi" && pwd)"
SSH_OPTS=(-o BatchMode=yes -o StrictHostKeyChecking=accept-new -o ConnectTimeout=6)

echo "[1/6] Staging & atomically syncing Wakina v6 codebase to $PI_HOST:/home/master/masterpi/ ..."
ssh "${SSH_OPTS[@]}" "$PI_HOST" "mkdir -p /home/master/masterpi/static.stage /home/master/masterpi/music_cache /home/master/masterpi/wakina_write /home/master/masterpi/snapshots"
scp -q "${SSH_OPTS[@]}" \
  "$SRC_DIR/bt_clock_sync.py" \
  "$SRC_DIR/music_cache.py" \
  "$SRC_DIR/voice_assistant.py" \
  "$SRC_DIR/wakina_write.py" \
  "$SRC_DIR/headless_boot.sh" \
  "$SRC_DIR/masterpi_server.py" \
  "$PI_HOST:/home/master/masterpi/"
scp -qr "${SSH_OPTS[@]}" "$SRC_DIR/static/." "$PI_HOST:/home/master/masterpi/static.stage/"
ssh "${SSH_OPTS[@]}" "$PI_HOST" '
set -euo pipefail
cd /home/master/masterpi
rm -rf static.prev
if [ -d static ]; then mv static static.prev; fi
mv static.stage static
rm -rf static.prev
'

echo "[2/6] Generating local self-signed TLS cert (port :8443 HTTPS Web Mic bridge) if absent..."
ssh "${SSH_OPTS[@]}" "$PI_HOST" '
cd /home/master/masterpi
if [ ! -f tls_cert.pem ] || [ ! -f tls_key.pem ]; then
  LAN_IP="$(hostname -I | awk "{print \$1}")"
  openssl req -x509 -newkey rsa:2048 -nodes \
    -keyout tls_key.pem -out tls_cert.pem -days 3650 \
    -subj "/CN=MasterPi" \
    -addext "subjectAltName=IP:${LAN_IP:-192.168.10.58},DNS:master.local,DNS:localhost,IP:127.0.0.1" \
    >/dev/null 2>&1 || true
  chmod 0600 tls_key.pem 2>/dev/null || true
  chmod 0644 tls_cert.pem 2>/dev/null || true
fi
'

echo "[3/6] Syncing Groq Voice key securely to Pi config.json (0600, never echoed)..."
python3 - "$PI_HOST" <<'PY'
import os, shlex, subprocess, sys
pi_host = sys.argv[1]
key = os.environ.get("GROQ_API_KEY", "").strip()
if not key:
    for p in ("/var/www/html/okum/.env", "/home/mphatic/.env", "/var/www/html/mread/.env"):
        if os.path.isfile(p):
            for ln in open(p, encoding="utf-8", errors="ignore"):
                if ln.strip().startswith("GROQ_API_KEY="):
                    key = ln.strip().split("=", 1)[1].strip().strip("\"'")
                    break
        if key:
            break
if not key:
    print("  [info] No local GROQ_API_KEY found; configure later on Pi & QR page.")
    sys.exit(0)
remote_py = r'''
import json, os, sys
from pathlib import Path
key = sys.stdin.read().strip()
cfg_p = Path("/home/master/masterpi/config.json")
data = {}
if cfg_p.is_file() and cfg_p.stat().st_size > 0:
    try: data = json.loads(cfg_p.read_text(encoding="utf-8"))
    except Exception: data = {}
if key and data.get("groq_api_key") != key:
    data["groq_api_key"] = key
    data.setdefault("voice_name", "troy")
    tmp = cfg_p.with_name("config.json.sync.tmp")
    tmp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    os.chmod(tmp, 0o600)
    os.replace(tmp, cfg_p)
    bak = cfg_p.with_name("config.json.bak")
    bak.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    os.chmod(bak, 0o600)
    print("  -> Synced Groq API key to Pi config.json (0600).")
else:
    print("  -> Pi config.json already has current Groq API key.")
'''
subprocess.run(
    ["ssh", "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=accept-new", pi_host, f"python3 -c {shlex.quote(remote_py)}"],
    input=key,
    text=True,
    check=False,
)
PY

echo "[4/6] Hardening headless Pi & refreshing systemd services..."
ssh "${SSH_OPTS[@]}" "$PI_HOST" '
chmod +x /home/master/masterpi/bt_clock_sync.py /home/master/masterpi/headless_boot.sh /home/master/masterpi/masterpi_server.py
sudo loginctl enable-linger master

if ! locale -a 2>/dev/null | grep -qi "en_US.utf8"; then
  sudo sed -i "s/^# *en_US.UTF-8 UTF-8/en_US.UTF-8 UTF-8/" /etc/locale.gen
  sudo locale-gen en_US.UTF-8 >/dev/null 2>&1 || true
fi

sudo tee /etc/systemd/system/bt-clock-sync.service >/dev/null <<EOF
[Unit]
Description=BT3401 Bluetooth MAP 0x1132 Clock Auto-Sync
After=bluetooth.service
Requires=bluetooth.service

[Service]
Type=simple
ExecStart=/usr/bin/python3 /home/master/masterpi/bt_clock_sync.py
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
EOF

sudo tee /etc/systemd/system/masterpi.service >/dev/null <<EOF
[Unit]
Description=Master Pi v5 Headless Hub (Music Cache, Voice AI, Camera & Gateway)
After=network-online.target bluetooth.service bt-clock-sync.service
Wants=network-online.target bt-clock-sync.service

[Service]
Type=simple
User=master
Group=master
WorkingDirectory=/home/master/masterpi
Environment=MASTERPI_PORT=80
Environment=MASTERPI_HTTPS_PORT=8443
Environment=XDG_RUNTIME_DIR=/run/user/1000
Environment=DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus
AmbientCapabilities=CAP_NET_BIND_SERVICE
ExecStartPre=/bin/bash /home/master/masterpi/headless_boot.sh
ExecStart=/usr/bin/python3 -u /home/master/masterpi/masterpi_server.py
Restart=always
RestartSec=4

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload
sudo systemctl enable --now bt-clock-sync.service
sudo systemctl enable --now masterpi.service
sudo systemctl restart bt-clock-sync.service masterpi.service
'

echo "[5/6] Waiting 3s for services to settle..."
sleep 3

echo "[6/6] Verifying systemd service status & live v5 API..."
ssh "${SSH_OPTS[@]}" "$PI_HOST" '
systemctl is-active bt-clock-sync.service masterpi.service
curl -sS --max-time 4 http://127.0.0.1/api/status | head -c 500
echo ""
'

echo "Done! Wakina v6 deployed cleanly."
