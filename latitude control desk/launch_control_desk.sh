#!/usr/bin/env bash
# Launch Latitude Control Desk Visual GUI (http://127.0.0.1:8787)
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if [[ $EUID -ne 0 ]]; then
  echo "Latitude Control Desk needs root to configure Ethernet and read full-OS files (read-only)."
  exec sudo bash "$0" "$@"
fi

chmod +x "$SCRIPT_DIR"/*.sh "$SCRIPT_DIR/control_desk.py"

# Cleanly stop any previous Control Desk instance holding port 8787
pkill -f "[c]ontrol_desk.py" 2>/dev/null || true
sleep 0.4

# Auto-run Step 1 (HP Ethernet 10.77.0.1 + SSH key) on launch so 10.77.0.1 is immediately live
bash "$SCRIPT_DIR/01_hp_setup_ethernet.sh" || true

# Open browser gently for desktop user if DISPLAY is set
if [[ -n "${SUDO_USER:-}" && -n "${DISPLAY:-}" ]]; then
  (sleep 1.4 && sudo -u "$SUDO_USER" DISPLAY="$DISPLAY" xdg-open "http://127.0.0.1:8787" >/dev/null 2>&1) &
fi

echo ""
echo "=================================================================="
echo "  Latitude Control Desk GUI is LIVE at: http://127.0.0.1:8787"
echo "  (Press Ctrl+C here to stop the Control Desk server)"
echo "=================================================================="
exec python3 -u "$SCRIPT_DIR/control_desk.py"

