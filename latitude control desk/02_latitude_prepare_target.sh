#!/usr/bin/env bash
# ==============================================================================
# 02_latitude_prepare_target.sh — RUN ON SPARE LATITUDE (booted from Mint USB)
#
# 1. Configures direct Ethernet static IP 10.77.0.2/24 (point-to-point to HP 10.77.0.1)
# 2. Ensures OpenSSH server + rsync are ready and sets a temporary migration root login
# 3. Auto-detects & BLACKLISTS the booted Mint USB disk so it can NEVER be wiped
# 4. Prompts you to select and explicitly confirm ("WIPE-512GB") the internal 512 GB SSD
# 5. Erases old data cleanly (wipefs + sgdisk --zap-all), builds GPT UEFI layout:
#      - Part 1: 512 MiB FAT32 EFI System Partition (label: EFI)
#      - Part 2: Remaining ~476 GiB ext4 root partition (label: MINT_512G)
# 6. Mounts target cleanly at /mnt/target512 and /mnt/target512/boot/efi
# ==============================================================================
set -euo pipefail

if [[ $EUID -ne 0 ]]; then
  echo "Please run with sudo: sudo bash $0"
  exit 1
fi

TARGET_IP="10.77.0.2/24"
HP_IP="10.77.0.1"
MOUNT_DIR="/mnt/target512"

echo "=================================================================="
echo "  LATITUDE CONTROL DESK — STEP 1: PREPARE 512 GB TARGET SSD"
echo "=================================================================="
echo ""

# ── 1. Bring up direct Ethernet interface ─────────────────────────────────────
ETH_IFACE=""
for path in /sys/class/net/*; do
  iface="$(basename "$path")"
  [[ "$iface" == "lo" ]] && continue
  # Match physical wired ethernet (has /device, not wireless, not virtual)
  if [[ -d "$path/device" && ! -d "$path/wireless" ]]; then
    if [[ "$(cat "$path/carrier" 2>/dev/null || echo 0)" == "1" ]]; then
      ETH_IFACE="$iface"
      break
    fi
    [[ -z "$ETH_IFACE" ]] && ETH_IFACE="$iface"
  fi
done

if [[ -z "$ETH_IFACE" ]]; then
  echo "[!] Could not auto-detect wired Ethernet interface. Available interfaces:"
  ip -br link
  read -rp "Enter wired Ethernet interface name (e.g. enp0s31f6 or eth0): " ETH_IFACE
fi

echo "[1/5] Configuring Ethernet '$ETH_IFACE' -> $TARGET_IP ..."
if command -v nmcli >/dev/null 2>&1; then
  nmcli dev set "$ETH_IFACE" managed no 2>/dev/null || true
fi
ip link set "$ETH_IFACE" up
ip addr flush dev "$ETH_IFACE" 2>/dev/null || true
ip addr add "$TARGET_IP" dev "$ETH_IFACE"
SPEED="$(cat "/sys/class/net/$ETH_IFACE/speed" 2>/dev/null || echo unknown)"
echo "      Link: $ETH_IFACE UP @ ${SPEED} Mbps (IP: $TARGET_IP)"

if ping -c 2 -W 1 "$HP_IP" >/dev/null 2>&1; then
  echo "      [OK] Direct Ethernet ping to HP ($HP_IP) succeeded!"
else
  echo "      [NOTE] HP ($HP_IP) not pinging yet — make sure HP ran Step 1 / Control Desk Ethernet Setup."
fi
echo ""

# ── 2. Ensure SSH + rsync + partitioning tools ────────────────────────────────
echo "[2/5] Checking sshd, rsync, gdisk/parted..."
MISSING=()
command -v rsync >/dev/null 2>&1 || MISSING+=(rsync)
command -v sgdisk >/dev/null 2>&1 || MISSING+=(gdisk)
command -v mkfs.vfat >/dev/null 2>&1 || MISSING+=(dosfstools)
command -v sshd >/dev/null 2>&1 || MISSING+=(openssh-server)

if (( ${#MISSING[@]} > 0 )); then
  echo "      Installing missing packages: ${MISSING[*]}"
  apt-get update -qq && apt-get install -y -qq "${MISSING[@]}"
fi

mkdir -p /etc/ssh/sshd_config.d /root/.ssh
chmod 700 /root/.ssh
cat >/etc/ssh/sshd_config.d/99-latitude-migration.conf <<'EOF'
PermitRootLogin yes
PasswordAuthentication yes
PubkeyAuthentication yes
EOF

# Pull HP's migration public key if Control Desk is serving it on 10.77.0.1:8787
if curl -fsS --max-time 3 "http://${HP_IP}:8787/pubkey" -o /tmp/hp_mig.pub 2>/dev/null && [[ -s /tmp/hp_mig.pub ]]; then
  touch /root/.ssh/authorized_keys
  grep -qxF "$(cat /tmp/hp_mig.pub)" /root/.ssh/authorized_keys 2>/dev/null || cat /tmp/hp_mig.pub >> /root/.ssh/authorized_keys
  chmod 600 /root/.ssh/authorized_keys
  rm -f /tmp/hp_mig.pub
  echo "      [OK] Installed HP migration SSH public key automatically!"
else
  echo "      [INFO] Set a temporary root password for this USB session so HP can push via SSH:"
  passwd root
fi

systemctl enable --now ssh >/dev/null 2>&1 || systemctl restart ssh >/dev/null 2>&1 || service ssh restart
systemctl restart ssh >/dev/null 2>&1 || true
echo "      [OK] OpenSSH server running on 10.77.0.2:22"
echo ""

# ── 3. Detect & BLACKLIST the currently booted Mint USB disk ──────────────────
ROOT_SRC="$(findmnt -n -o SOURCE / || true)"
BOOT_DISK=""
if [[ -n "$ROOT_SRC" ]]; then
  BOOT_DISK="$(lsblk -ndo PKNAME "$ROOT_SRC" 2>/dev/null || true)"
fi
echo "[3/5] Detecting disks (booted USB disk '/dev/${BOOT_DISK:-unknown}' is PROTECTED & BLACKLISTED)..."
echo ""
lsblk -d -o NAME,SIZE,TRAN,MODEL,SERIAL,RM | awk -v bd="$BOOT_DISK" '
  NR==1 { printf "  %-10s %-8s %-6s %-26s %-18s %s\n", $1, $2, $3, $4, $5, "STATUS"; next }
  $1 ~ /^loop|^zram|^sr/ { next }
  {
    st = ($1 == bd) ? "[PROTECTED: BOOTED USB]" : "[CANDIDATE]"
    printf "  %-10s %-8s %-6s %-26s %-18s %s\n", "/dev/"$1, $2, ($3==""?"-":$3), $4, $5, st
  }
'
echo ""

# Show partition details for full clarity
lsblk -o NAME,SIZE,FSTYPE,LABEL,MOUNTPOINT,MODEL | grep -vE "^loop|^zram" || true
echo ""

read -rp "Enter the EXACT 512 GB target disk device (e.g. /dev/sda or /dev/nvme0n1): " TARGET_DISK
TARGET_DISK="${TARGET_DISK//[[:space:]]/}"

if [[ ! -b "$TARGET_DISK" ]]; then
  echo "[ERROR] '$TARGET_DISK' is not a valid block device. Aborting safely."
  exit 1
fi

TARGET_BASE="$(basename "$TARGET_DISK")"
if [[ -n "$BOOT_DISK" && "$TARGET_BASE" == "$BOOT_DISK" ]]; then
  echo "[SAFETY BLOCK] Refusing to wipe '/dev/$BOOT_DISK' — that is your currently booted Mint USB drive!"
  exit 1
fi

# Double-check none of its partitions are mounted as / or /boot
if findmnt -rn -o SOURCE / /boot /boot/efi 2>/dev/null | grep -q "^${TARGET_DISK}"; then
  echo "[SAFETY BLOCK] '$TARGET_DISK' contains an active OS mount! Aborting."
  exit 1
fi

DISK_INFO="$(lsblk -ndo SIZE,MODEL,SERIAL "$TARGET_DISK" 2>/dev/null || true)"
echo ""
echo "=================================================================="
echo "  DANGER ZONE — ABOUT TO PERMANENTLY ERASE TARGET DRIVE"
echo "  Device : $TARGET_DISK"
echo "  Details: $DISK_INFO"
echo "=================================================================="
read -rp "Type EXACTLY 'WIPE-512GB' to erase $TARGET_DISK and format fresh: " CONFIRM
if [[ "$CONFIRM" != "WIPE-512GB" ]]; then
  echo "Aborted — nothing was touched."
  exit 1
fi

# ── 4. Unmount any existing mounts, wipe cleanly, create GPT UEFI layout ──────
echo ""
echo "[4/5] Unmounting old partitions & wiping $TARGET_DISK..."
umount -R "$MOUNT_DIR" 2>/dev/null || true
for part in $(lsblk -ln -o PATH "$TARGET_DISK" | tail -n +2); do
  swapoff "$part" 2>/dev/null || true
  umount -f "$part" 2>/dev/null || true
done

wipefs -a -f "$TARGET_DISK"
sgdisk --zap-all "$TARGET_DISK"
sgdisk -o "$TARGET_DISK"
sgdisk -n 1:2048:+512M -t 1:ef00 -c 1:"EFI System" "$TARGET_DISK"
sgdisk -n 2:0:0        -t 2:8300 -c 2:"Mint512Root" "$TARGET_DISK"
partprobe "$TARGET_DISK" || true
udevadm settle
sleep 1

# Handle both /dev/sda1 and /dev/nvme0n1p1 naming
if [[ "$TARGET_DISK" == *"nvme"* || "$TARGET_DISK" == *"mmcblk"* ]]; then
  EFI_PART="${TARGET_DISK}p1"
  ROOT_PART="${TARGET_DISK}p2"
else
  EFI_PART="${TARGET_DISK}1"
  ROOT_PART="${TARGET_DISK}2"
fi

echo "      Formatting EFI ($EFI_PART) as FAT32..."
mkfs.vfat -F 32 -n EFI "$EFI_PART"
echo "      Formatting Root ($ROOT_PART) as ext4 (label: MINT_512G)..."
mkfs.ext4 -F -L MINT_512G "$ROOT_PART"
udevadm settle

EFI_UUID="$(blkid -s UUID -o value "$EFI_PART")"
ROOT_UUID="$(blkid -s UUID -o value "$ROOT_PART")"

# ── 5. Mount target and save metadata for Control Desk ────────────────────────
echo ""
echo "[5/5] Mounting $ROOT_PART -> $MOUNT_DIR and $EFI_PART -> $MOUNT_DIR/boot/efi ..."
mkdir -p "$MOUNT_DIR"
mount "$ROOT_PART" "$MOUNT_DIR"
mkdir -p "$MOUNT_DIR/boot/efi"
mount "$EFI_PART" "$MOUNT_DIR/boot/efi"

cat >/tmp/target512_meta.env <<EOF
TARGET_DISK=$TARGET_DISK
EFI_PART=$EFI_PART
ROOT_PART=$ROOT_PART
EFI_UUID=$EFI_UUID
ROOT_UUID=$ROOT_UUID
MOUNT_DIR=$MOUNT_DIR
ETH_IFACE=$ETH_IFACE
EOF

echo ""
echo "=================================================================="
echo "  [DONE] 512 GB SSD WIPED, FORMATTED & READY FOR MIGRATION!"
echo "=================================================================="
echo "  Target Disk : $TARGET_DISK"
echo "  EFI Part    : $EFI_PART   (UUID=$EFI_UUID)"
echo "  Root Part   : $ROOT_PART  (UUID=$ROOT_UUID)"
echo "  Mounted At  : $MOUNT_DIR"
echo "  Ethernet IP : 10.77.0.2 (${SPEED} Mbps)"
echo ""
echo "  Return to Latitude Control Desk on your HP laptop and click"
echo "  'Start / Resume Migration'!"
echo "=================================================================="

