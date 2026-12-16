#!/usr/bin/env bash
# Deploy & enable Master Pi headless stack on master@master.local (SSH-only, no screen required)
set -euo pipefail

PI_HOST="${1:-master@master.local}"
SRC_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/masterpi" && pwd)"

echo "[1/5] Syncing Master Pi codebase to $PI_HOST:/home/master/masterpi/ ..."
ssh -o BatchMode=yes "$PI_HOST" "rm -rf /home/master/masterpi/static && mkdir -p /home/master/masterpi/static/assets"
scp -q "$SRC_DIR/bt_clock_sync.py" "$SRC_DIR/headless_boot.sh" "$SRC_DIR/masterpi_server.py" "$PI_HOST:/home/master/masterpi/"
scp -qr "$SRC_DIR/static/." "$PI_HOST:/home/master/masterpi/static/"

echo "[2/5] Hardening headless Pi (lingering, locale, boot chime, permissions)..."
ssh -o BatchMode=yes "$PI_HOST" '
chmod +x /home/master/masterpi/bt_clock_sync.py /home/master/masterpi/headless_boot.sh /home/master/masterpi/masterpi_server.py
sudo loginctl enable-linger master

# Fix missing en_US.UTF-8 locale warning cleanly
if ! locale -a 2>/dev/null | grep -qi "en_US.utf8"; then
  sudo sed -i "s/^# *en_US.UTF-8 UTF-8/en_US.UTF-8 UTF-8/" /etc/locale.gen
  sudo locale-gen en_US.UTF-8 >/dev/null 2>&1 || true
fi

# Install bt-clock-sync.service (system service for BlueZ MAP 0x1132 clock sync)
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

# Install masterpi.service (runs as master with PipeWire access + CAP_NET_BIND_SERVICE for port 80)
sudo tee /etc/systemd/system/masterpi.service >/dev/null <<EOF
[Unit]
Description=Master Pi Headless Camera & Gateway Music Server
After=network-online.target bluetooth.service bt-clock-sync.service
Wants=network-online.target bt-clock-sync.service

[Service]
Type=simple
User=master
Group=master
WorkingDirectory=/home/master/masterpi
Environment=MASTERPI_PORT=80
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

echo "[3/5] Waiting 3s for services to settle..."
sleep 3

echo "[4/5] Verifying systemd service status & BT3401 clock sync..."
ssh -o BatchMode=yes "$PI_HOST" '
systemctl is-active bt-clock-sync.service masterpi.service
curl -sS --max-time 4 http://127.0.0.1/api/status | head -c 600
echo ""
'

echo "[5/5] Done! Master Pi deployed cleanly."
