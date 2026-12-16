#!/usr/bin/env bash
# ==============================================================================
# mintDegrade — Rollback Script to Restore Previous Cinnamon Settings
# ==============================================================================

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "==> Restoring Cinnamon desktop settings..."

gsettings set org.cinnamon desktop-effects true
gsettings set org.cinnamon enabled-extensions "['transparent-panels@germanfr', 'BlurCinnamon@klangman']"
systemctl --user unmask tracker-miner-fs-3.service 2>/dev/null || true
systemctl --user start tracker-miner-fs-3.service 2>/dev/null || true

if command -v sudo >/dev/null 2>&1 && sudo -n true 2>/dev/null; then
    sudo sysctl vm.swappiness=100
    sudo rm -f /etc/sysctl.d/99-mintdegrade-swappiness.conf
fi

echo "✓ Settings restored to original state."
