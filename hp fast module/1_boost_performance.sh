#!/usr/bin/env bash
# ==============================================================================
# hp fast module — Step 1: Safe CPU, Compositor & Log-Spam Speed Boost
# Fixes:
#   1. Switches power profile from 'power-saver' (800 MHz clamp) -> 'balanced' (up to 3.9 GHz)
#   2. Stops & disables crash-looping ttyd.service (eliminates >56% of syslog spam)
#   3. Vacuums bloated /var/log/journal & truncates massive syslog files (~4.3 GB freed)
#   4. Applies mintDegrade Cinnamon debloat + vm.swappiness=10 + masks tracker-miner-fs-3
# ==============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEBLOAT_SCRIPT="/home/mphatic/Desktop/gnresearch/mintDegrade/apply_cinnamon_debloat.sh"

echo "============================================================"
echo "   HP ProBook 450 G6 — Step 1: Performance & Log Cleanup"
echo "============================================================"

# 1. Unlock CPU frequency from 800 MHz power-saver clamp
echo "[1/5] Switching power profile to 'balanced'..."
powerprofilesctl set balanced
echo "  -> Active profile: $(powerprofilesctl get) | CPU0 EPP: $(cat /sys/devices/system/cpu/cpu0/cpufreq/energy_performance_preference)"

# 2. Stop & disable crash-looping ttyd.service (WorkingDirectory=/var/www/html/mstudio missing)
echo "[2/5] Stopping crash-looping ttyd.service (requires sudo)..."
if systemctl is-active --quiet ttyd.service || systemctl is-enabled --quiet ttyd.service 2>/dev/null; then
    sudo systemctl disable --now ttyd.service || true
    echo "  -> ttyd.service disabled."
else
    echo "  -> ttyd.service already inactive/disabled."
fi

# 3. Clean up 4.6 GB /var/log bloat safely
echo "[3/5] Vacuuming systemd journal to 150M and clearing bloated syslog..."
sudo journalctl --vacuum-size=150M
sudo truncate -s 0 /var/log/syslog
sudo rm -f /var/log/syslog.1 /var/log/syslog.*.gz 2>/dev/null || true
sudo systemctl restart rsyslog.service 2>/dev/null || true
echo "  -> /var/log size is now: $(du -sh /var/log | cut -f1)"

# 4. Apply Cinnamon debloat (disables BlurCinnamon, transparent-panels, animations, tracker3)
echo "[4/5] Applying Cinnamon debloat & masking tracker-miner-fs-3..."
if [ -x "${DEBLOAT_SCRIPT}" ]; then
    bash "${DEBLOAT_SCRIPT}"
else
    gsettings set org.cinnamon enabled-extensions "[]"
    gsettings set org.cinnamon desktop-effects false
    systemctl --user stop tracker-miner-fs-3.service 2>/dev/null || true
    systemctl --user mask tracker-miner-fs-3.service 2>/dev/null || true
fi

# 5. Lock vm.swappiness=10 permanently
echo "[5/5] Setting vm.swappiness=10..."
sudo sysctl -w vm.swappiness=10
echo "vm.swappiness=10" | sudo tee /etc/sysctl.d/99-mintdegrade-swappiness.conf >/dev/null

echo ""
echo "============================================================"
echo "  Step 1 complete! Running live verification:"
echo "============================================================"
bash "${SCRIPT_DIR}/verify_proof.sh"

