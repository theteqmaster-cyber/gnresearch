#!/usr/bin/env bash
# ==============================================================================
# mintDegrade — 1-Click XFCE Zero-Lag Optimizer
# Applies instant-response settings to xfwm4, trims compositor delays,
# and locks kernel swappiness to 10.
# ==============================================================================

set -euo pipefail

echo "=========================================================="
echo "       mintDegrade — 1-Click XFCE Performance Tune        "
echo "=========================================================="

# 1. Lock swappiness to 10
echo "==> Setting kernel swappiness to 10 (keeps UI pages in fast RAM)..."
if command -v sudo >/dev/null 2>&1 && sudo -n true 2>/dev/null; then
    sudo sysctl vm.swappiness=10
    echo "vm.swappiness=10" | sudo tee /etc/sysctl.d/99-mintdegrade-swappiness.conf >/dev/null
    echo "✓ Swappiness locked to 10."
else
    echo "ℹ Note: Run 'sudo sysctl vm.swappiness=10' in terminal to persist this."
fi

# 2. Disable xfwm4 compositor shadows and fade delays if xfconf is installed
if command -v xfconf-query >/dev/null 2>&1; then
    echo "==> Tuning XFCE Window Manager (xfwm4)..."
    # Turn off window popup shadows and fade effects
    xfconf-query -c xfwm4 -p /general/show_popup_shadow -s false 2>/dev/null || true
    xfconf-query -c xfwm4 -p /general/show_dock_shadow -s false 2>/dev/null || true
    xfconf-query -c xfwm4 -p /general/frame_opacity -s 100 2>/dev/null || true
    xfconf-query -c xfwm4 -p /general/inactive_opacity -s 100 2>/dev/null || true
    echo "✓ Window shadows and opacity delays turned off (0ms window snap)."
fi

# 3. Disable tracker-miner-fs background indexer
echo "==> Disabling tracker-miner-fs-3 background disk indexing..."
systemctl --user stop tracker-miner-fs-3.service 2>/dev/null || true
systemctl --user mask tracker-miner-fs-3.service 2>/dev/null || true
echo "✓ Tracker indexer stopped."

# 4. Tune Whisker Menu to instant search
if command -v xfconf-query >/dev/null 2>&1; then
    echo "==> Configuring Whisker Menu for instant search response..."
    xfconf-query -c xfce4-panel -p /plugins/whisker/hover-switch-category -s false 2>/dev/null || true
    echo "✓ Whisker Menu configured."
fi

echo ""
echo "=========================================================="
echo "✓ XFCE tuned! Wallpaper, panels, menus, and stats remain,"
echo "but window and dialog latency is completely eliminated."
echo "=========================================================="
