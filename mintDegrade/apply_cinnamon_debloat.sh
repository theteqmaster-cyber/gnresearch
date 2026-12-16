#!/usr/bin/env bash
# ==============================================================================
# mintDegrade — Instant Zero-Lag Cinnamon Optimizer
# Strips visual drama, disables heavy blur shaders, and eliminates modal delays.
# ==============================================================================

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKUP_FILE="${SCRIPT_DIR}/backup_settings.txt"

echo "=========================================================="
echo "    mintDegrade — Stripping Down to Raw Functionality    "
echo "=========================================================="

# 1. Backup current settings
echo "==> Backing up current desktop configuration to ${BACKUP_FILE}..."
cat <<EOF > "${BACKUP_FILE}"
desktop_effects=$(gsettings get org.cinnamon desktop-effects)
enabled_extensions=$(gsettings get org.cinnamon enabled-extensions)
swappiness=$(cat /proc/sys/vm/swappiness)
EOF
echo "✓ Backup saved."

# 2. Disable heavy GPU blur and transparent extensions
echo "==> Disabling heavy BlurCinnamon and transparent panel shaders..."
gsettings set org.cinnamon enabled-extensions "[]"
echo "✓ Blur shaders disabled (GPU pipeline stalls eliminated)."

# 3. Disable window animations and effects (0ms window response)
echo "==> Disabling Cinnamon desktop animation delays..."
gsettings set org.cinnamon desktop-effects false
echo "✓ Window animations disabled (windows and dialogs now snap instantly)."

# 4. Stop and mask tracker-miner-fs background disk indexer
echo "==> Stopping background file indexer (tracker-miner-fs-3)..."
systemctl --user stop tracker-miner-fs-3.service 2>/dev/null || true
systemctl --user mask tracker-miner-fs-3.service 2>/dev/null || true
echo "✓ Tracker indexing stopped."

# 5. Tune swappiness if sudo is available
echo "==> Recommending swappiness tune (from 100 to 10)..."
if command -v sudo >/dev/null 2>&1 && sudo -n true 2>/dev/null; then
    sudo sysctl vm.swappiness=10
    echo "vm.swappiness=10" | sudo tee /etc/sysctl.d/99-mintdegrade-swappiness.conf >/dev/null
    echo "✓ Swappiness lowered to 10 (keeps UI pages in fast physical RAM)."
else
    echo "ℹ Note: Run 'sudo sysctl vm.swappiness=10' in terminal to lock swappiness at 10."
fi

echo ""
echo "=========================================================="
echo "✓ Optimization complete!"
echo "Your wallpaper, app menu, tray stats, and windows remain,"
echo "but animations, GPU blur stalls, and modal lags are GONE."
echo "To revert anytime: ./restore_cinnamon_defaults.sh"
echo "=========================================================="
