#!/usr/bin/env bash
# ==============================================================================
# 03_hp_sync_os.sh — RUN ON THIS HP LAPTOP (Source)
#
# Usage:
#   sudo bash 03_hp_sync_os.sh           # Pass 1: Live Resumable Bulk Sync
#   sudo bash 03_hp_sync_os.sh --final   # Pass 2: Brief DB quiesce + --delete delta
# ==============================================================================
set -euo pipefail

if [[ $EUID -ne 0 ]]; then
  echo "Please run with sudo: sudo bash $0"
  exit 1
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
RUNTIME_DIR="$SCRIPT_DIR/.runtime"
KEY_FILE="$RUNTIME_DIR/mig_id_ed25519"
SAFE_KEY="/tmp/lcd_mig_id_ed25519"
cp -f "$KEY_FILE" "$SAFE_KEY" && chmod 600 "$SAFE_KEY"
EXCLUDES="$SCRIPT_DIR/excludes.txt"
TARGET_HOST="root@10.77.0.2"
TARGET_DIR="/mnt/target512/"
FINAL_PASS=0
[[ "${1:-}" == "--final" ]] && FINAL_PASS=1

SSH_OPTS="-i $SAFE_KEY -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o ConnectTimeout=5 -c aes128-gcm@openssh.com"

# Pre-flight: verify target is mounted
if ! ssh $SSH_OPTS "$TARGET_HOST" "mountpoint -q /mnt/target512 && mountpoint -q /mnt/target512/boot/efi"; then
  echo "[ERROR] /mnt/target512 (and /boot/efi) is NOT mounted on 10.77.0.2!"
  echo "        Run 02_latitude_prepare_target.sh on the spare Latitude first."
  exit 1
fi

RSYNC_ARGS=(
  -aAXHS
  --numeric-ids
  --one-file-system
  --partial
  --compress
  --compress-choice=zstd
  --compress-level=1
  --info=progress2
  --exclude-from="$EXCLUDES"
  -e "ssh $SSH_OPTS"
)

if (( FINAL_PASS == 1 )); then
  RSYNC_ARGS+=(--delete)
  echo "=================================================================="
  echo "  PASS 2 — FINAL CONSISTENCY DELTA SYNC (SQLite & Apache Safe)"
  echo "=================================================================="
  APACHE_WAS_ACTIVE=0
  if systemctl is-active --quiet apache2; then
    APACHE_WAS_ACTIVE=1
    echo "[*] Pausing apache2 briefly for 100% clean SQLite/Gateway snapshot..."
    systemctl stop apache2 || true
  fi
  trap 'if (( APACHE_WAS_ACTIVE == 1 )); then echo "[*] Restarting apache2..."; systemctl start apache2 || true; fi' EXIT
else
  echo "=================================================================="
  echo "  PASS 1 — LIVE RESUMABLE FULL OS SYNC (HP / -> 512 GB SSD)"
  echo "  (Press Ctrl+C anytime to pause; re-run to resume cleanly)"
  echo "=================================================================="
fi

# 1. Sync root filesystem (/) -> /mnt/target512/
set +e
rsync "${RSYNC_ARGS[@]}" / "${TARGET_HOST}:${TARGET_DIR}"
RC=$?
set -e

# Exit code 24 = "vanished source files" (normal on a live desktop OS)
if [[ $RC -ne 0 && $RC -ne 24 ]]; then
  echo "[ERROR] rsync exited with code $RC"
  exit $RC
fi

# 2. Also sync /boot/efi contents cleanly (without overwriting fresh GRUB if already made bootable)
if (( FINAL_PASS == 0 )); then
  echo ""
  echo "[*] Syncing /boot/efi..."
  rsync -rltD --no-perms --no-owner --no-group -e "ssh $SSH_OPTS" /boot/efi/ "${TARGET_HOST}:/mnt/target512/boot/efi/" || true
fi

echo ""
echo "[OK] Sync pass complete! (rsync exit code: $RC)"

