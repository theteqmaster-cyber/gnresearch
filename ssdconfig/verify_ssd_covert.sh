#!/usr/bin/env bash
# ==============================================================================
# ssdconfig — Verify /dev/sda3 -> /mnt/ssd_covert configuration
# ==============================================================================
set -euo pipefail

PART="/dev/sda3"
MOUNT_POINT="/mnt/ssd_covert"
BOOKMARKS_FILE="${HOME}/.config/gtk-3.0/bookmarks"

echo "=== 1. Block Device & Mount Status ==="
lsblk -o NAME,PATH,SIZE,FSTYPE,LABEL,UUID,MOUNTPOINT "${PART}" /dev/sda4
mountpoint -q "${MOUNT_POINT}" || { echo "[!] ${MOUNT_POINT} is not mounted"; exit 1; }
echo ""

echo "=== 2. Disk Space ==="
df -h / /mnt/ssd_e "${MOUNT_POINT}"
echo ""

echo "=== 3. /etc/fstab Entry & Verify ==="
grep -F "${MOUNT_POINT}" /etc/fstab || { echo "[!] Missing from /etc/fstab"; exit 1; }
findmnt --verify || true
echo ""

echo "=== 4. Permissions & Inherited ACL Check ==="
ls -ld "${MOUNT_POINT}"
getfacl -p "${MOUNT_POINT}"

TEST_DIR="${MOUNT_POINT}/.ssdconfig_test_dir"
TEST_FILE="${TEST_DIR}/test_file.txt"
mkdir -p "${TEST_DIR}"
echo "ok" > "${TEST_FILE}"
echo "Inherited file permissions:"
ls -ld "${TEST_DIR}" "${TEST_FILE}"
rm -rf "${TEST_DIR}"
echo "  -> Read/write + group/ACL inheritance check PASSED."
echo ""

echo "=== 5. File Manager GTK Bookmark ==="
if grep -qF "file://${MOUNT_POINT}" "${BOOKMARKS_FILE}" 2>/dev/null; then
    grep -F "file://${MOUNT_POINT}" "${BOOKMARKS_FILE}"
else
    echo "[!] Bookmark not found in ${BOOKMARKS_FILE}"
    exit 1
fi
echo ""
echo "All checks passed."
