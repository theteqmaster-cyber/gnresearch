#!/usr/bin/env bash
# ==============================================================================
# Raspberry Pi 4 (4GB) Plug-and-Play SD Card Flasher & Cloud-Init Provisioner
# Target OS : Raspberry Pi OS 64-bit Desktop (Debian Trixie, cloudinit-rpi)
# Safety    : Strictly targets MMC SD card (/dev/mmcblk0) — never SATA/NVMe!
# ==============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
IMG_DIR="$SCRIPT_DIR/images"
IMG_FILE="$IMG_DIR/2026-10-06-raspios-trixie-arm64.img.xz"
SHA_FILE="$IMG_FILE.sha256"
TARGET_DEV="/dev/mmcblk0"
MOUNT_DIR="/tmp/pi4_bootfs_mnt"

echo "=================================================================="
echo "   Raspberry Pi 4 (4GB) — Official 64-bit OS SD Card Flasher      "
echo "=================================================================="

# 1. Verify image & SHA-256 exist
if [[ ! -f "$IMG_FILE" ]]; then
  echo "[ERROR] Image file not found: $IMG_FILE"
  exit 1
fi

echo "[1/6] Verifying official SHA-256 checksum of downloaded image..."
if [[ -f "$SHA_FILE" ]]; then
  (cd "$IMG_DIR" && sha256sum -c "$(basename "$SHA_FILE")")
else
  echo "[WARN] Checksum file missing; continuing without SHA check."
fi

# 2. Strict Hardware Safety Checks (MMC SD card ONLY)
echo ""
echo "[2/6] Inspecting target SD card ($TARGET_DEV)..."
if [[ ! -b "$TARGET_DEV" ]]; then
  echo "[ERROR] SD card $TARGET_DEV not detected. Please insert the SD card and retry."
  exit 1
fi

TRAN_TYPE="$(lsblk -no TRAN "$TARGET_DEV" | head -n1 | tr -d '[:space:]')"
if [[ "$TRAN_TYPE" != "mmc" ]]; then
  echo "[SAFETY ABORT] $TARGET_DEV is transport '$TRAN_TYPE', NOT 'mmc' SD card! Refusing to write."
  exit 1
fi

if [[ "$(cat /sys/block/mmcblk0/ro 2>/dev/null || echo 1)" != "0" ]]; then
  echo "[ERROR] SD card is write-protected (ro=1). Flip the lock slider on the SD adapter and retry."
  exit 1
fi

lsblk -o NAME,SIZE,TYPE,TRAN,FSTYPE,LABEL,MOUNTPOINT "$TARGET_DEV"
echo ""

# 3. Collect First-Boot Configuration (Prompts cleanly in terminal, never stored in repo)
DEFAULT_USER="mphatic"
DEFAULT_HOST="pi4"
DEFAULT_SSID="$(nmcli -t -f active,ssid dev wifi 2>/dev/null | awk -F: '$1=="yes"{print $2; exit}' || true)"
DEFAULT_COUNTRY="ZW"
DEFAULT_TZ="Africa/Harare"
PUBKEY_FILE="${HOME}/.ssh/id_ed25519.pub"
SSH_PUBKEY=""
if [[ -f "$PUBKEY_FILE" ]]; then
  SSH_PUBKEY="$(cat "$PUBKEY_FILE")"
fi

echo "[3/6] Configure First-Boot Plug-and-Play Settings (press Enter for defaults):"
read -rp "  Hostname          [$DEFAULT_HOST]: " PI_HOST
PI_HOST="${PI_HOST:-$DEFAULT_HOST}"

read -rp "  Username          [$DEFAULT_USER]: " PI_USER
PI_USER="${PI_USER:-$DEFAULT_USER}"

while true; do
  read -rsp "  Login Password    (input hidden): " PI_PASS
  echo ""
  if [[ -z "$PI_PASS" ]]; then
    echo "  [!] Password cannot be empty."
    continue
  fi
  read -rsp "  Confirm Password  (input hidden): " PI_PASS2
  echo ""
  if [[ "$PI_PASS" == "$PI_PASS2" ]]; then
    break
  fi
  echo "  [!] Passwords did not match. Try again."
done

read -rp "  Wi-Fi SSID        [${DEFAULT_SSID:-skip}]: " WIFI_SSID
WIFI_SSID="${WIFI_SSID:-$DEFAULT_SSID}"
WIFI_PASS=""
if [[ -n "$WIFI_SSID" && "$WIFI_SSID" != "skip" ]]; then
  read -rsp "  Wi-Fi Password    (input hidden, Enter if open): " WIFI_PASS
  echo ""
fi

read -rp "  Wi-Fi Country     [$DEFAULT_COUNTRY]: " WIFI_COUNTRY
WIFI_COUNTRY="${WIFI_COUNTRY:-$DEFAULT_COUNTRY}"
WIFI_COUNTRY="$(echo "$WIFI_COUNTRY" | tr '[:lower:]' '[:upper:]')"

read -rp "  Timezone          [$DEFAULT_TZ]: " PI_TZ
PI_TZ="${PI_TZ:-$DEFAULT_TZ}"

echo ""
echo "------------------------------------------------------------------"
echo "  READY TO FLASH:"
echo "    Device   : $TARGET_DEV ($(lsblk -no SIZE "$TARGET_DEV" | head -n1 | tr -d '[:space:]') SD Card)"
echo "    OS Image : $(basename "$IMG_FILE")"
echo "    Hostname : ${PI_HOST}.local"
echo "    Username : $PI_USER"
echo "    SSH Key  : $([[ -n "$SSH_PUBKEY" ]] && echo "Included ($PUBKEY_FILE)" || echo "Password login")"
echo "    Wi-Fi    : $([[ -n "$WIFI_SSID" && "$WIFI_SSID" != "skip" ]] && echo "$WIFI_SSID ($WIFI_COUNTRY)" || echo "Skipped (Ethernet/HDMI)")"
echo "    Timezone : $PI_TZ"
echo "------------------------------------------------------------------"
read -rp "Type FLASH to wipe $TARGET_DEV and write Raspberry Pi OS: " CONFIRM
if [[ "$CONFIRM" != "FLASH" ]]; then
  echo "Cancelled. Nothing was written to $TARGET_DEV."
  exit 0
fi

# Generate SHA-512 password hash cleanly
PASS_HASH="$(openssl passwd -6 "$PI_PASS")"
unset PI_PASS PI_PASS2

# 4. Unmount any auto-mounted partitions and stream-flash the image
echo ""
echo "[4/6] Requesting sudo to flash $TARGET_DEV (takes ~3-5 minutes)..."
sudo -v

for part in $(lsblk -nr -o NAME "$TARGET_DEV" | tail -n +2); do
  sudo umount "/dev/$part" 2>/dev/null || true
done

xzcat "$IMG_FILE" | sudo dd of="$TARGET_DEV" bs=4M conv=fsync status=progress
sync
sudo partprobe "$TARGET_DEV" 2>/dev/null || true
sudo udevadm settle --timeout=10 2>/dev/null || true
sleep 2

# 5. Mount bootfs partition and apply official Trixie cloud-init provisioning
BOOT_PART="${TARGET_DEV}p1"
if [[ ! -b "$BOOT_PART" ]]; then
  echo "[ERROR] Boot partition $BOOT_PART did not appear after flashing."
  exit 1
fi

echo ""
echo "[5/6] Writing cloud-init configuration (user-data & network-config) to $BOOT_PART..."
sudo mkdir -p "$MOUNT_DIR"
trap 'sudo umount "$MOUNT_DIR" 2>/dev/null || true; sudo rmdir "$MOUNT_DIR" 2>/dev/null || true' EXIT
sudo mount "$BOOT_PART" "$MOUNT_DIR"

# Generate valid, properly escaped cloud-init YAML files via Python
PI_HOST="$PI_HOST" PI_USER="$PI_USER" PASS_HASH="$PASS_HASH" \
PI_TZ="$PI_TZ" SSH_PUBKEY="$SSH_PUBKEY" \
WIFI_SSID="$WIFI_SSID" WIFI_PASS="$WIFI_PASS" WIFI_COUNTRY="$WIFI_COUNTRY" \
python3 - <<'PY' | sudo tee "$MOUNT_DIR/user-data" > /dev/null
import os, json

host = os.environ["PI_HOST"]
user = os.environ["PI_USER"]
phash = os.environ["PASS_HASH"]
tz = os.environ["PI_TZ"]
pubkey = os.environ.get("SSH_PUBKEY", "").strip()

lines = [
    "#cloud-config",
    f"hostname: {json.dumps(host)}",
    "manage_etc_hosts: true",
    f"timezone: {json.dumps(tz)}",
    "ssh_pwauth: true",
    "enable_ssh: true",
    "users:",
    f"  - name: {json.dumps(user)}",
    "    groups: users,adm,dialout,audio,netdev,video,plugdev,cdrom,games,input,gpio,spi,i2c,render,sudo",
    "    shell: /bin/bash",
    "    lock_passwd: false",
    f"    passwd: {json.dumps(phash)}",
    "    sudo: ALL=(ALL) NOPASSWD:ALL",
]
if pubkey:
    lines.append("    ssh_authorized_keys:")
    lines.append(f"      - {json.dumps(pubkey)}")

lines.extend([
    "runcmd:",
    "  - [ systemctl, enable, ssh ]",
    "  - [ systemctl, start, ssh ]",
])
print("\n".join(lines))
PY

# Belt-and-suspenders SSH flag file
sudo touch "$MOUNT_DIR/ssh"

if [[ -n "$WIFI_SSID" && "$WIFI_SSID" != "skip" ]]; then
  WIFI_SSID="$WIFI_SSID" WIFI_PASS="$WIFI_PASS" WIFI_COUNTRY="$WIFI_COUNTRY" \
  python3 - <<'PY' | sudo tee "$MOUNT_DIR/network-config" > /dev/null
import os, json

ssid = os.environ["WIFI_SSID"]
wpass = os.environ.get("WIFI_PASS", "")
country = os.environ.get("WIFI_COUNTRY", "ZW")

lines = [
    "version: 2",
    "ethernets:",
    "  eth0:",
    "    dhcp4: true",
    "    optional: true",
    "wifis:",
    "  wlan0:",
    "    dhcp4: true",
    "    optional: true",
    f"    regulatory-domain: {json.dumps(country)}",
    "    access-points:",
    f"      {json.dumps(ssid)}:",
]
if wpass:
    lines.append(f"        password: {json.dumps(wpass)}")
else:
    lines.append("        {}")
print("\n".join(lines))
PY
fi

unset WIFI_PASS PASS_HASH

# 6. Safely flush and unmount
echo ""
echo "[6/6] Syncing buffers and safely ejecting SD card..."
sync
sudo umount "$MOUNT_DIR"
sudo rmdir "$MOUNT_DIR"
trap - EXIT

echo ""
lsblk -o NAME,SIZE,FSTYPE,LABEL "$TARGET_DEV"
echo ""
echo "=================================================================="
echo "  DONE! Your Raspberry Pi 4 SD card is 100% ready to boot!        "
echo "=================================================================="
echo "  Next steps:"
echo "    1. Remove the SD card and insert it into your Raspberry Pi 4."
echo "    2. Power on the Pi 4 (first boot takes ~60-90s while cloud-init"
echo "       expands the 16 GB card and applies Wi-Fi/SSH settings)."
echo "    3. Connect from this laptop via SSH:"
echo "         ssh ${PI_USER}@${PI_HOST}.local"
echo "       (Or plug in micro-HDMI + keyboard/mouse for the Desktop GUI!)"
echo "=================================================================="

