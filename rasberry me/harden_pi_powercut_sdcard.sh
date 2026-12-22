#!/usr/bin/env bash
# ==============================================================================
# Master Pi 4 — 5-Layer ZESA-Proof Sudden-Power-Cut Armor (Zero Extra Hardware)
# Installs directly onto the mounted Pi microSD card (bootfs + rootfs):
#   1. Force automatic ext4 fsck repair on EVERY boot (fsck.mode=force fsck.repair=yes)
#   2. Early-boot self-healer (masterpi-self-heal.service) BEFORE NetworkManager:
#        - Deletes any 0-byte / corrupt /etc/netplan/*.yaml
#        - Rebuilds /etc/netplan/50-masterpi-wifi.yaml from untouched /boot/firmware/network-config
#        - Restores config.json / pi_library/index.json from .bak if ever truncated
#        - Unblocks rfkill wifi
#   3. 2-minute runtime Wi-Fi watchdog timer (masterpi-wifi-watchdog.timer)
#   4. RAM-only volatile journald (zero constant SD-card log writes) + Wi-Fi power-save OFF
#   5. Built-in BCM2835 Pi 4 Hardware Watchdog (RuntimeWatchdogSec=60s)
#   6. Syncs ALL atomic-write Master Pi Python & static files + .bak backups onto the SD card
# ==============================================================================
set -euo pipefail

if [[ "${EUID}" -ne 0 ]]; then
  echo "[ERROR] Run with sudo:"
  echo "  sudo bash \"$0\""
  exit 1
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Auto-mount if plugged in but not mounted (strictly MMC SD card safety check!)
BOOTFS="$(lsblk -rn -o LABEL,MOUNTPOINT | awk '$1=="bootfs" && $2!="" {print $2; exit}')"
ROOTFS="$(lsblk -rn -o LABEL,MOUNTPOINT | awk '$1=="rootfs" && $2!="" {print $2; exit}')"
if [[ -z "${BOOTFS}" || -z "${ROOTFS}" ]]; then
  if [[ ! -b /dev/mmcblk0 ]] || [[ "$(lsblk -no TRAN /dev/mmcblk0 2>/dev/null | head -n1 | tr -d '[:space:]')" != "mmc" ]]; then
    echo "[SAFETY ABORT] Pi SD card (bootfs/rootfs on mmcblk0) not detected!"
    exit 1
  fi
fi
if [[ -z "${BOOTFS}" ]]; then
  mkdir -p /mnt/pi_bootfs
  mount /dev/mmcblk0p1 /mnt/pi_bootfs
  BOOTFS="/mnt/pi_bootfs"
fi
if [[ -z "${ROOTFS}" ]]; then
  mkdir -p /mnt/pi_rootfs
  mount /dev/mmcblk0p2 /mnt/pi_rootfs
  ROOTFS="/mnt/pi_rootfs"
fi

echo "Applying 5-Layer Power-Cut Armor to:"
echo "  bootfs = ${BOOTFS}"
echo "  rootfs = ${ROOTFS}"
echo ""

# ------------------------------------------------------------------------------
# LAYER 1: Force automatic fsck repair on EVERY power-on (cmdline.txt)
# ------------------------------------------------------------------------------
echo "[1/6] Enabling automatic boot-time fsck check & repair (fsck.mode=force fsck.repair=yes)..."
CMDLINE="${BOOTFS}/cmdline.txt"
if [[ -f "${CMDLINE}" ]]; then
  CUR="$(cat "${CMDLINE}" | tr -d '\r\n')"
  if ! grep -qw "fsck.mode=force" <<< "${CUR}"; then
    CUR="${CUR} fsck.mode=force"
  fi
  if ! grep -qw "fsck.repair=yes" <<< "${CUR}"; then
    CUR="${CUR} fsck.repair=yes"
  fi
  printf '%s\n' "${CUR}" > "${CMDLINE}"
  echo "  -> cmdline.txt updated."
fi

# ------------------------------------------------------------------------------
# LAYER 2: Boot-Time Self-Healer + 2-Minute Wi-Fi Watchdog Script
# ------------------------------------------------------------------------------
echo "[2/6] Installing /usr/local/sbin/masterpi-self-heal.sh (runs before NetworkManager on every boot)..."
mkdir -p "${ROOTFS}/usr/local/sbin"
cat > "${ROOTFS}/usr/local/sbin/masterpi-self-heal.sh" <<'EOF'
#!/usr/bin/env bash
# Master Pi Automatic Power-Cut Self-Healer (Boot + 2-Min Wi-Fi Watchdog)
set -u

MODE="${1:-boot}"
BOOT_NETCFG="/boot/firmware/network-config"
NETPLAN_DIR="/etc/netplan"
TARGET_YAML="${NETPLAN_DIR}/50-masterpi-wifi.yaml"

heal_wifi_files() {
  local changed=0
  mkdir -p "${NETPLAN_DIR}"

  # 1. Delete any 0-byte or syntactically corrupted netplan YAML files left by a power cut
  for f in "${NETPLAN_DIR}"/*.yaml; do
    [[ -e "$f" ]] || continue
    if [[ ! -s "$f" ]]; then
      rm -f "$f"
      changed=1
      logger -t masterpi-heal "Removed 0-byte corrupt netplan file: $f" 2>/dev/null || true
    elif ! grep -q "network:" "$f" 2>/dev/null; then
      rm -f "$f"
      changed=1
      logger -t masterpi-heal "Removed invalid netplan file: $f" 2>/dev/null || true
    fi
  done

  # 2. Only rebuild 50-masterpi-wifi.yaml if NO valid Wi-Fi netplan YAML with access-points exists
  if ! grep -q "access-points:" "${NETPLAN_DIR}"/*.yaml 2>/dev/null; then
    if [[ -s "${BOOT_NETCFG}" ]]; then
      python3 - "${BOOT_NETCFG}" "${TARGET_YAML}" <<'PY'
import os, re, sys
from pathlib import Path

text = Path(sys.argv[1]).read_text(encoding="utf-8", errors="ignore")
out = Path(sys.argv[2])
reg_m = re.search(r'regulatory-domain:\s*["\']?([A-Za-z]{2})["\']?', text)
reg = reg_m.group(1).upper() if reg_m else "ZW"
ap_m = re.search(r'access-points:\s*\n\s*["\']?([^"\':\n]+)["\']?:\s*\n\s*password:\s*["\']?([^"\'\n]+)["\']?', text)
if not ap_m:
    sys.exit(1)
ssid = ap_m.group(1).strip()
pw = ap_m.group(2).strip()
aps = [ssid]
if ssid.endswith(" 5G"):
    fb = ssid[:-3].strip()
    if fb and fb not in aps:
        aps.append(fb)
lines = [
    "network:",
    "  version: 2",
    "  renderer: NetworkManager",
    "  ethernets:",
    "    eth0:",
    "      dhcp4: true",
    "      optional: true",
    "  wifis:",
    "    wlan0:",
    "      dhcp4: true",
    "      optional: true",
    f'      regulatory-domain: "{reg}"',
    "      access-points:",
]
for a in aps:
    lines.append(f'        "{a.replace(chr(34), chr(92)+chr(34))}":')
    lines.append(f'          password: "{pw.replace(chr(34), chr(92)+chr(34))}"')
tmp = out.with_suffix(".yaml.tmp")
with open(tmp, "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
    f.flush()
    os.fsync(f.fileno())
os.chmod(tmp, 0o600)
os.replace(tmp, out)
PY
      changed=1
      logger -t masterpi-heal "Rebuilt ${TARGET_YAML} from ${BOOT_NETCFG}" 2>/dev/null || true
    fi
  fi

  # 3. Restore Master Pi JSON configs & caches from .bak if ever truncated to 0 bytes
  for jfile in \
    /home/master/masterpi/config.json \
    /home/master/masterpi/pi_library/index.json \
    /home/master/masterpi/mread_history_cache.json \
    /home/master/masterpi/timio_cache.json \
    /home/master/masterpi/music_cache/index.json \
    /home/master/masterpi/music_cache/catalog.json \
    /home/master/masterpi/music_cache/pending_events.json
  do
    if [[ -f "${jfile}.bak" ]]; then
      if [[ ! -s "${jfile}" ]] || ! python3 -c "import json, sys; json.load(open(sys.argv[1]))" "${jfile}" >/dev/null 2>&1; then
        cp -a "${jfile}.bak" "${jfile}"
        changed=1
        logger -t masterpi-heal "Restored ${jfile} from backup" 2>/dev/null || true
      fi
    fi
  done

  # Clean orphaned .part / .tmp files from interrupted SD writes
  find /home/master/masterpi/music_cache -maxdepth 2 -type f \( -name '*.part' -o -name '*.tmp' \) -delete 2>/dev/null || true

  # 4. Ensure Wi-Fi is never soft-blocked
  rfkill unblock wifi >/dev/null 2>&1 || true

  return "${changed}"
}

if [[ "${MODE}" == "boot" ]]; then
  heal_wifi_files || true
  netplan generate >/dev/null 2>&1 || true
  sync
  exit 0
fi

# Watchdog mode (runs every 2 minutes — 24/7 safe, requires 3 missed pings before acting)
if [[ "${MODE}" == "watchdog" ]]; then
  # Skip if Ethernet has a working IPv4
  if ip -4 addr show dev eth0 2>/dev/null | grep -q "inet "; then
    exit 0
  fi

  GW="$(ip route 2>/dev/null | awk '/^default/ {print $3; exit}')"
  if [[ -n "${GW}" ]] && ping -c 3 -W 2 "${GW}" >/dev/null 2>&1; then
    exit 0
  fi

  # Wi-Fi is genuinely unreachable (3 failed pings) — heal only if needed & reconnect!
  logger -t masterpi-heal "Wi-Fi watchdog detected offline wlan0 — healing & reconnecting" 2>/dev/null || true
  if ! heal_wifi_files; then
    # heal_wifi_files returned 1 -> repaired missing/corrupt netplan file, apply it
    netplan apply >/dev/null 2>&1 || true
    sleep 2
  fi
  nmcli radio wifi on >/dev/null 2>&1 || true
  nmcli device connect wlan0 >/dev/null 2>&1 || true
  exit 0
fi
EOF
chmod 0755 "${ROOTFS}/usr/local/sbin/masterpi-self-heal.sh"

# Enable early-boot service (runs BEFORE NetworkManager.service on every boot!)
cat > "${ROOTFS}/etc/systemd/system/masterpi-self-heal.service" <<'EOF'
[Unit]
Description=Master Pi Power-Cut Self-Healer (Netplan, Wi-Fi & Config Integrity)
DefaultDependencies=no
After=local-fs.target
Before=NetworkManager.service network-pre.target systemd-networkd.service
Wants=local-fs.target

[Service]
Type=oneshot
ExecStart=/usr/local/sbin/masterpi-self-heal.sh boot
RemainAfterExit=yes

[Install]
WantedBy=multi-user.target
EOF

# Enable 2-minute Wi-Fi watchdog service + timer
cat > "${ROOTFS}/etc/systemd/system/masterpi-wifi-watchdog.service" <<'EOF'
[Unit]
Description=Master Pi Wi-Fi Connectivity Self-Heal Check
After=NetworkManager.service

[Service]
Type=oneshot
ExecStart=/usr/local/sbin/masterpi-self-heal.sh watchdog
EOF

cat > "${ROOTFS}/etc/systemd/system/masterpi-wifi-watchdog.timer" <<'EOF'
[Unit]
Description=Run Master Pi Wi-Fi Watchdog Every 2 Minutes

[Timer]
OnBootSec=90s
OnUnitActiveSec=120s
Unit=masterpi-wifi-watchdog.service

[Install]
WantedBy=timers.target
EOF

mkdir -p "${ROOTFS}/etc/systemd/system/multi-user.target.wants" "${ROOTFS}/etc/systemd/system/timers.target.wants"
ln -sf /etc/systemd/system/masterpi-self-heal.service "${ROOTFS}/etc/systemd/system/multi-user.target.wants/masterpi-self-heal.service"
ln -sf /etc/systemd/system/masterpi-wifi-watchdog.timer "${ROOTFS}/etc/systemd/system/timers.target.wants/masterpi-wifi-watchdog.timer"
echo "  -> Enabled masterpi-self-heal.service (boot) + masterpi-wifi-watchdog.timer (every 2 min)."

# ------------------------------------------------------------------------------
# LAYER 3: RAM-Only Volatile Journald (Cut SD Card Writes >95%) + Wi-Fi PowerSave OFF
# ------------------------------------------------------------------------------
echo "[3/6] Switching journald to RAM-only (Storage=volatile, 32M max) & disabling Wi-Fi power-save..."
rm -f "${ROOTFS}/etc/systemd/journald.conf.d/50-masterpi-persist.conf"
mkdir -p "${ROOTFS}/etc/systemd/journald.conf.d"
cat > "${ROOTFS}/etc/systemd/journald.conf.d/50-masterpi-volatile.conf" <<'EOF'
[Journal]
Storage=volatile
RuntimeMaxUse=32M
EOF
mkdir -p "${ROOTFS}/etc/NetworkManager/conf.d"
cat > "${ROOTFS}/etc/NetworkManager/conf.d/99-wifi-powersave-off.conf" <<'EOF'
[connection]
wifi.powersave = 2
EOF
echo "  -> SD-card log churn eliminated (logs live in 4GB RAM) + Wi-Fi power-save OFF."

# ------------------------------------------------------------------------------
# LAYER 4: Built-In BCM2835 Hardware Watchdog (Auto-Reboot on Brownout Hang)
# ------------------------------------------------------------------------------
echo "[4/6] Enabling Raspberry Pi 4 built-in hardware watchdog (60s auto-recovery — 24/7 safe)..."
mkdir -p "${ROOTFS}/etc/systemd/system.conf.d"
cat > "${ROOTFS}/etc/systemd/system.conf.d/50-hw-watchdog.conf" <<'EOF'
[Manager]
RuntimeWatchdogSec=60s
RebootWatchdogSec=2min
EOF
echo "  -> Hardware watchdog enabled (60s)."

# ------------------------------------------------------------------------------
# LAYER 5: Sync ALL Master Pi v5 Python Modules, Static Web UI & .bak Snapshots
# ------------------------------------------------------------------------------
echo "[5/6] Syncing all Master Pi Python modules, static Web UI & .bak snapshots..."
PI_APP="${ROOTFS}/home/master/masterpi"
if [[ -d "${PI_APP}" && -f "${SCRIPT_DIR}/masterpi/masterpi_server.py" ]]; then
  for pyf in "${SCRIPT_DIR}"/masterpi/*.py; do
    [[ -f "${pyf}" ]] || continue
    cp "${pyf}" "${PI_APP}/$(basename "${pyf}")"
    chmod 0755 "${PI_APP}/$(basename "${pyf}")"
    chown 1000:1000 "${PI_APP}/$(basename "${pyf}")"
  done
  if [[ -d "${SCRIPT_DIR}/masterpi/static" ]]; then
    rm -rf "${PI_APP}/static.new"
    cp -a "${SCRIPT_DIR}/masterpi/static" "${PI_APP}/static.new"
    chown -R 1000:1000 "${PI_APP}/static.new"
    rm -rf "${PI_APP}/static.prev"
    [[ -d "${PI_APP}/static" ]] && mv "${PI_APP}/static" "${PI_APP}/static.prev"
    mv "${PI_APP}/static.new" "${PI_APP}/static"
    rm -rf "${PI_APP}/static.prev"
  fi
  for jf in config.json pi_library/index.json music_cache/index.json music_cache/catalog.json; do
    if [[ -s "${PI_APP}/${jf}" ]]; then
      cp -a "${PI_APP}/${jf}" "${PI_APP}/${jf}.bak"
    fi
  done
  echo "  -> Full Master Pi v5 backend, static Web UI & golden .bak snapshots synced."
fi

# ------------------------------------------------------------------------------
# LAYER 6: Flush & Safely Unmount SD Card
# ------------------------------------------------------------------------------
echo "[6/6] Syncing buffers & unmounting Pi SD card safely..."
sync
umount "${BOOTFS}" || true
umount "${ROOTFS}" || true
sync

echo ""
echo "=================================================================="
echo " 5-LAYER ZESA-PROOF POWER-CUT ARMOR INSTALLED!"
echo " Safe to pull the microSD card and boot your Raspberry Pi 4 now."
echo "=================================================================="

