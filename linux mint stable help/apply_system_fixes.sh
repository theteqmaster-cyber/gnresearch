#!/usr/bin/env bash
# ==============================================================================
# Linux Mint 22.1 Stability Remediation Script (Phases 1 -> 3)
# Strictly avoids disk-space cleanup / swapfile resizing per user request.
# Run with: sudo bash "/home/mphatic/Desktop/gnresearch/linux mint stable help/apply_system_fixes.sh"
# ==============================================================================
set -euo pipefail

if [[ "${EUID}" -ne 0 ]]; then
  echo "[ERROR] Please run with sudo:"
  echo "  sudo bash \"$0\""
  exit 1
fi

echo "=================================================================="
echo " Linux Mint 22.1 Stability Fixer (Phases 1 -> 3)"
echo " (No swapfile changes or user disk-space cleanup will be done)"
echo "=================================================================="
echo ""

# ------------------------------------------------------------------------------
# PHASE 1 (Root): Stop crash-looping ttyd.service
# ------------------------------------------------------------------------------
echo "[Phase 1/3] Stopping & disabling crash-looping ttyd.service..."
if systemctl list-unit-files ttyd.service --no-legend 2>/dev/null | grep -q "ttyd.service"; then
  systemctl disable --now ttyd.service || true
  systemctl reset-failed ttyd.service 2>/dev/null || true
  echo "  -> ttyd.service stopped and disabled."
else
  echo "  -> ttyd.service not present (already clean)."
fi
echo ""

# ------------------------------------------------------------------------------
# PHASE 2 (Root): Remove light-locker clash + Full OS/Kernel/Cinnamon Upgrade
# ------------------------------------------------------------------------------
echo "[Phase 2/3] Removing light-locker (stops SIGTRAP login crashes under gdm3)..."
if dpkg -s light-locker >/dev/null 2>&1; then
  DEBIAN_FRONTEND=noninteractive apt-get remove -y light-locker
  echo "  -> light-locker removed (Cinnamon uses cinnamon-screensaver)."
else
  echo "  -> light-locker already removed."
fi

echo ""
echo "[Phase 2/3] Disabling 2 broken 3rd-party APT repo files (reversible .disabled rename)..."
for broken_repo in /etc/apt/sources.list.d/cursor.list /etc/apt/sources.list.d/v2raya.list; do
  if [[ -f "${broken_repo}" ]]; then
    mv "${broken_repo}" "${broken_repo}.disabled"
    echo "  -> Disabled ${broken_repo} (renamed to ${broken_repo}.disabled)"
  fi
done

echo ""
echo "[Phase 2/3] Refreshing package lists & installing core OS stability updates"
echo "            (Kernel 6.8.0-51 -> 6.8.0-151, Cinnamon 6.4.6 -> 6.4.14, Xorg, Mesa, Firmware)..."
apt-get update
DEBIAN_FRONTEND=noninteractive apt-get full-upgrade -y \
  -o Dpkg::Options::="--force-confdef" \
  -o Dpkg::Options::="--force-confold"

# Remove only the freshly downloaded .deb archive cache from /var/cache/apt/archives
# so upgrading doesn't add extra disk footprint on /.
apt-get clean
echo "  -> Core OS, kernel, Cinnamon, Xorg, Mesa, and firmware upgraded."
echo ""

# ------------------------------------------------------------------------------
# PHASE 3 (Root): WARP Pre-Suspend Hook + earlyoom Freeze Protection
# ------------------------------------------------------------------------------
echo "[Phase 3/3] Installing systemd-sleep pre-suspend hook for Cloudflare WARP..."
HOOK_PATH="/usr/lib/systemd/system-sleep/99-warp-suspend-fix.sh"
cat > "${HOOK_PATH}" <<'EOF'
#!/usr/bin/env bash
# Prevents Cloudflare WARP (warp-svc) firewall/TUN teardown from racing
# kernel PM: suspend entry (deep) on HP ProBook 450 G6.
STATE_FILE="/run/warp-was-active"

case "$1" in
  pre)
    if systemctl is-active --quiet warp-svc.service; then
      touch "${STATE_FILE}"
      if command -v warp-cli >/dev/null 2>&1; then
        timeout 4 warp-cli disconnect >/dev/null 2>&1 || true
      fi
      timeout 6 systemctl stop warp-svc.service >/dev/null 2>&1 || true
    fi
    ;;
  post)
    if [[ -f "${STATE_FILE}" ]]; then
      rm -f "${STATE_FILE}"
      systemctl start --no-block warp-svc.service >/dev/null 2>&1 || true
    fi
    ;;
esac
exit 0
EOF
chmod 0755 "${HOOK_PATH}"
echo "  -> Installed ${HOOK_PATH}"

echo ""
echo "[Phase 3/3] Installing & configuring earlyoom (prevents hard OOM desktop freezes)..."
DEBIAN_FRONTEND=noninteractive apt-get install -y earlyoom
cat > /etc/default/earlyoom <<'EOF'
# Managed by Linux Mint Stable Help (Phases 1-3)
# Protects core desktop/system daemons and prefers killing runaway office/browser tabs
# before memory exhaustion freezes the entire desktop.
EARLYOOM_ARGS="-r 60 -m 5 -s 5 --avoid '(^|/)(init|systemd|Xorg|cinnamon|gdm3?|lightdm|sshd)$' --prefer '(^|/)(soffice\.bin|Web Content|Isolated Web Co)$'"
EOF
systemctl enable --now earlyoom.service
systemctl restart earlyoom.service
apt-get clean
echo "  -> earlyoom.service active."

echo ""
echo "=================================================================="
echo " ALL PHASE 1 -> 3 SYSTEM FIXES APPLIED SUCCESSFULLY!"
echo "------------------------------------------------------------------"
echo " Next Step: REBOOT your PC once so the new kernel (6.8.0-151)"
echo " and updated Cinnamon (6.4.14+xia) load cleanly."
echo " After reboot, run verify_stability.sh to confirm everything is green."
echo "=================================================================="

