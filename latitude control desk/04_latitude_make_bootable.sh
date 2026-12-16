#!/usr/bin/env bash
# ==============================================================================
# 04_latitude_make_bootable.sh — RUN ON SPARE LATITUDE (directly or via HP GUI)
#
# Makes the migrated 512 GB SSD at /mnt/target512 100% bootable in your OLD
# Latitude E7470 on the very first power-on:
#   1. Recreates empty virtual mountpoints (/dev /proc /sys /tmp /run /mnt /media)
#   2. Recreates 2 GB /swapfile (chmod 600 + mkswap)
#   3. Rewrites /mnt/target512/etc/fstab with the new 512 GB ROOT_UUID & EFI_UUID
#      (keeps /mnt/ssd_e with nofail so missing secondary drives never block boot)
#   4. Installs BOTH standard UEFI GRUB (--bootloader-id=ubuntu) AND fallback
#      removable UEFI GRUB (--removable -> \EFI\BOOT\BOOTX64.EFI) inside chroot
#   5. Runs update-grub + update-initramfs -u -k all
# ==============================================================================
set -euo pipefail

if [[ $EUID -ne 0 ]]; then
  echo "Please run with sudo: sudo bash $0"
  exit 1
fi

MOUNT_DIR="/mnt/target512"
if ! mountpoint -q "$MOUNT_DIR"; then
  echo "[ERROR] $MOUNT_DIR is not mounted! Run 02_latitude_prepare_target.sh first."
  exit 1
fi
if ! mountpoint -q "$MOUNT_DIR/boot/efi"; then
  echo "[ERROR] $MOUNT_DIR/boot/efi is not mounted!"
  exit 1
fi

ROOT_PART="$(findmnt -n -o SOURCE "$MOUNT_DIR")"
EFI_PART="$(findmnt -n -o SOURCE "$MOUNT_DIR/boot/efi")"
ROOT_UUID="$(blkid -s UUID -o value "$ROOT_PART")"
EFI_UUID="$(blkid -s UUID -o value "$EFI_PART")"

echo "=================================================================="
echo "  LATITUDE CONTROL DESK — MAKE 512 GB SSD BOOTABLE (UEFI)"
echo "=================================================================="
echo "  Root : $ROOT_PART (UUID=$ROOT_UUID)"
echo "  EFI  : $EFI_PART (UUID=$EFI_UUID)"
echo ""

# ── 1. Ensure essential system directories exist with proper permissions ──────
echo "[1/5] Recreating system mountpoints..."
mkdir -p "$MOUNT_DIR"/{dev,proc,sys,tmp,run,mnt,mnt/ssd_e,media}
chmod 1777 "$MOUNT_DIR/tmp"
chmod 755 "$MOUNT_DIR"/{dev,proc,sys,run,mnt,media}

# ── 2. Recreate 2 GB /swapfile cleanly on the 512 GB SSD ─────────────────────
echo "[2/5] Creating fresh 2 GB /swapfile on target SSD..."
if [[ ! -f "$MOUNT_DIR/swapfile" ]] || [[ "$(stat -c%s "$MOUNT_DIR/swapfile" 2>/dev/null || echo 0)" -lt 2000000000 ]]; then
  rm -f "$MOUNT_DIR/swapfile"
  fallocate -l 2G "$MOUNT_DIR/swapfile" || dd if=/dev/zero of="$MOUNT_DIR/swapfile" bs=1M count=2048 status=none
  chmod 600 "$MOUNT_DIR/swapfile"
  mkswap "$MOUNT_DIR/swapfile" >/dev/null
  echo "      [OK] 2 GB /swapfile created & formatted."
else
  chmod 600 "$MOUNT_DIR/swapfile"
  echo "      [OK] Existing 2 GB /swapfile verified."
fi

# ── 3. Rewrite /etc/fstab with new 512 GB UUIDs ──────────────────────────────
echo "[3/5] Updating /etc/fstab with new 512 GB partition UUIDs..."
cp -a "$MOUNT_DIR/etc/fstab" "$MOUNT_DIR/etc/fstab.pre_migration.bak" 2>/dev/null || true

cat >"$MOUNT_DIR/etc/fstab" <<EOF
# /etc/fstab — Migrated to 512 GB SSD by Latitude Control Desk ($(date '+%Y-%m-%d %H:%M'))
# Original backup saved at /etc/fstab.pre_migration.bak

# 512 GB Root (ext4)
UUID=${ROOT_UUID} /               ext4    errors=remount-ro 0       1

# 512 GB EFI System Partition (FAT32)
UUID=${EFI_UUID}  /boot/efi       vfat    umask=0077        0       1

# Swapfile (alongside zram0)
/swapfile         none            swap    sw                0       0

# Optional secondary NTFS drive (nofail ensures fast clean boot when absent in Latitude)
UUID=18CECC9532AA2A9E /mnt/ssd_e ntfs-3g defaults,nofail,uid=1000,gid=33,dmask=002,fmask=113,windows_names 0 0
EOF

# Also update resume UUID if initramfs-tools/conf.d/resume references old disk
if [[ -f "$MOUNT_DIR/etc/initramfs-tools/conf.d/resume" ]]; then
  echo "RESUME=none" > "$MOUNT_DIR/etc/initramfs-tools/conf.d/resume"
fi
echo "      [OK] New /etc/fstab written:"
grep -v '^#' "$MOUNT_DIR/etc/fstab" | sed '/^$/d' | sed 's/^/        /'

# ── 4. Bind-mount & chroot to install Dual-Path UEFI GRUB ────────────────────
echo ""
echo "[4/5] Installing UEFI GRUB (ubuntu + --removable fallback for old Latitude)..."
cleanup_binds() {
  for mp in dev/pts dev proc sys run; do
    umount -lf "$MOUNT_DIR/$mp" 2>/dev/null || true
  done
}
trap cleanup_binds EXIT

mount --bind /dev     "$MOUNT_DIR/dev"
mount --bind /dev/pts "$MOUNT_DIR/dev/pts"
mount --bind /proc    "$MOUNT_DIR/proc"
mount --bind /sys     "$MOUNT_DIR/sys"
mount --bind /run     "$MOUNT_DIR/run"

chroot "$MOUNT_DIR" /bin/bash -e <<'CHROOT_EOF'
export DEBIAN_FRONTEND=noninteractive
export PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin

# Install standard EFI entry (no NVRAM mutation needed for transplant -> --no-nvram avoids cluttering spare laptop)
grub-install --target=x86_64-efi --efi-directory=/boot/efi --bootloader-id=ubuntu --no-nvram --recheck

# CRITICAL: Install removable fallback (\EFI\BOOT\BOOTX64.EFI) so the OLD Latitude auto-boots immediately!
grub-install --target=x86_64-efi --efi-directory=/boot/efi --removable --recheck

# Regenerate grub.cfg pointing to the new 512 GB ROOT_UUID
update-grub

# Refresh initramfs so early boot mounts the new root cleanly
update-initramfs -u -k all
CHROOT_EOF

cleanup_binds
trap - EXIT

# ── 5. Flush buffers ─────────────────────────────────────────────────────────
echo ""
echo "[5/5] Syncing disk buffers..."
sync
echo ""
echo "=================================================================="
echo "  [DONE] 512 GB SSD IS NOW 100% UEFI BOOTABLE!"
echo "  - /boot/efi/EFI/BOOT/BOOTX64.EFI installed (old Latitude auto-boot)"
echo "  - /boot/efi/EFI/ubuntu/grubx64.efi installed"
echo "  - /boot/grub/grub.cfg & initramfs updated to UUID=$ROOT_UUID"
echo "=================================================================="

