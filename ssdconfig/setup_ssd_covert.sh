#!/usr/bin/env bash
# ==============================================================================
# ssdconfig — Configure /dev/sda3 (77.6 GiB) as /mnt/ssd_covert (ext4)
#
# Mirrors the /mnt/ssd_e (/dev/sda4) setup:
#   - Persistent /etc/fstab mount at /mnt/ssd_covert with nofail
#   - Shared mphatic + www-data read/write access (chown + setgid + POSIX ACLs)
#   - GTK-3 / Nemo file manager sidebar bookmark ("SSD Covert")
#
# WARNING: Formats /dev/sda3 as fresh ext4 (all existing data on sda3 erased).
# ==============================================================================
set -euo pipefail

PART="/dev/sda3"
MOUNT_POINT="/mnt/ssd_covert"
LABEL="ssd_covert"
OLD_UUID="8a55123b-fcd1-4002-bcab-dedbd84e8709"
BOOKMARKS_FILE="${HOME}/.config/gtk-3.0/bookmarks"
BOOKMARK_LINE="file://${MOUNT_POINT} SSD Covert"
AUTO_YES=0

if [[ "${1:-}" == "--yes" ]]; then
    AUTO_YES=1
fi

if [[ "${EUID}" -eq 0 ]]; then
    echo "[!] Run this script as your normal user (mphatic), not via sudo."
    echo "    It invokes sudo internally so user files & bookmarks keep mphatic ownership."
    exit 1
fi

echo "============================================================"
echo "  SSD Partition Setup: ${PART} -> ${MOUNT_POINT} (ext4)"
echo "============================================================"

# 1. Pre-flight safety checks
if [[ ! -b "${PART}" ]]; then
    echo "[!] Error: Block device ${PART} not found."
    exit 1
fi

SDA_MODEL=$(tr -d '\0' < /sys/block/sda/device/model 2>/dev/null | xargs || echo "UNKNOWN")
if [[ "${SDA_MODEL}" != TS256* ]]; then
    echo "[!] Safety abort: /dev/sda model '${SDA_MODEL}' is not expected TS256*."
    exit 1
fi

ROOT_SRC=$(findmnt -no SOURCE / || true)
E_SRC=$(findmnt -no SOURCE /mnt/ssd_e || true)
if [[ "${ROOT_SRC}" == "${PART}" || "${E_SRC}" == "${PART}" ]]; then
    echo "[!] Safety abort: ${PART} is mounted as a critical system/storage mount!"
    exit 1
fi

if findmnt -rn "${PART}" >/dev/null 2>&1 || mountpoint -q "${MOUNT_POINT}" 2>/dev/null; then
    echo "[!] Safety abort: ${PART} or ${MOUNT_POINT} is already mounted."
    echo "    Inspect and unmount manually before running if you truly intend to reformat."
    exit 1
fi

echo "Target partition details:"
lsblk -o NAME,PATH,SIZE,FSTYPE,LABEL,UUID,MOUNTPOINT "${PART}"
echo ""
echo "[!] WARNING: Formatting ${PART} as fresh ext4 will ERASE all existing data on it."
echo "    (/dev/sda4 -> /mnt/ssd_e and /dev/sdb2 -> / will NOT be touched.)"
echo ""

if [[ "${AUTO_YES}" -ne 1 ]]; then
    read -r -p "Type YES to format ${PART} and configure ${MOUNT_POINT}: " confirm_ans
    if [[ "${confirm_ans}" != "YES" ]]; then
        echo "Aborted. Nothing was modified."
        exit 0
    fi
fi

# Refresh sudo credentials upfront
sudo -v

# 2. Format /dev/sda3 cleanly as ext4 (-m 1 reserves only 1% root blocks vs 5% default)
echo ""
echo "[1/5] Formatting ${PART} as ext4 (label=${LABEL})..."
sudo mkfs.ext4 -F -m 1 -L "${LABEL}" "${PART}"
sudo udevadm settle 2>/dev/null || sleep 1

NEW_UUID=$(lsblk -no UUID "${PART}" | xargs)
if [[ -z "${NEW_UUID}" ]]; then
    echo "[!] Error: Could not read new UUID for ${PART} after formatting."
    exit 1
fi
echo "  -> Formatted cleanly. New UUID: ${NEW_UUID}"

# 3. Backup and update /etc/fstab cleanly
FSTAB_BAK="/etc/fstab.bak.$(date +%Y%m%d_%H%M%S)"
echo "[2/5] Backing up /etc/fstab to ${FSTAB_BAK} and adding ${MOUNT_POINT}..."
sudo cp /etc/fstab "${FSTAB_BAK}"

TMP_FSTAB=$(mktemp)
trap 'rm -f "${TMP_FSTAB}"' EXIT
grep -vF "${MOUNT_POINT}" /etc/fstab | grep -vF "${OLD_UUID}" | grep -vF "${NEW_UUID}" > "${TMP_FSTAB}" || true
printf 'UUID=%s %s ext4 defaults,noatime,nofail 0 2\n' "${NEW_UUID}" "${MOUNT_POINT}" >> "${TMP_FSTAB}"

if [[ ! -s "${TMP_FSTAB}" ]] || ! grep -qE '[[:space:]]/[[:space:]]' "${TMP_FSTAB}"; then
    echo "[!] Safety abort: generated fstab failed root entry sanity check."
    exit 1
fi

sudo cp "${TMP_FSTAB}" /etc/fstab
sudo chmod 644 /etc/fstab
sudo systemctl daemon-reload

echo "[3/5] Validating /etc/fstab and mounting ${MOUNT_POINT}..."
sudo findmnt --verify
sudo mkdir -p "${MOUNT_POINT}"
sudo mount "${MOUNT_POINT}"

if ! mountpoint -q "${MOUNT_POINT}"; then
    echo "[!] Error: ${MOUNT_POINT} failed to mount!"
    exit 1
fi

# 4. Configure shared mphatic:www-data read/write permissions + ACL inheritance
echo "[4/5] Applying mphatic:www-data ownership, setgid (2775), and default POSIX ACLs..."
sudo chown mphatic:www-data "${MOUNT_POINT}"
sudo chmod 2775 "${MOUNT_POINT}"
sudo setfacl -m u:mphatic:rwx,g:www-data:rwx -d -m u:mphatic:rwx,g:www-data:rwx,g::rwx,o::rx "${MOUNT_POINT}"

# Ensure lost+found stays root-only cleanly if created by mkfs.ext4
if [[ -d "${MOUNT_POINT}/lost+found" ]]; then
    sudo chown root:root "${MOUNT_POINT}/lost+found"
    sudo chmod 700 "${MOUNT_POINT}/lost+found"
fi

# 5. Add Nemo / GTK-3 sidebar bookmark alongside Second SSD
echo "[5/5] Updating file manager sidebar bookmark (${BOOKMARKS_FILE})..."
mkdir -p "$(dirname "${BOOKMARKS_FILE}")"
touch "${BOOKMARKS_FILE}"
if grep -qF "file://${MOUNT_POINT}" "${BOOKMARKS_FILE}"; then
    echo "  -> Bookmark for ${MOUNT_POINT} already exists."
else
    printf '%s\n' "${BOOKMARK_LINE}" >> "${BOOKMARKS_FILE}"
    echo "  -> Added bookmark: ${BOOKMARK_LINE}"
fi

echo ""
echo "============================================================"
echo "  Setup complete! Running verification:"
echo "============================================================"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
bash "${SCRIPT_DIR}/verify_ssd_covert.sh"
