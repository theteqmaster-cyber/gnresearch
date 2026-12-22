#!/usr/bin/env bash
# ==============================================================================
# Master Pi 4 SD Card Wi-Fi Recovery & Permanent Hardening Script
# Fixes 0-byte truncated /etc/netplan/*.yaml after unclean power loss,
# restores harley 5G (+ harley 2.4GHz fallback) directly from /bootfs/network-config,
# disables Broadcom Wi-Fi power-save sleep, enables 64M persistent journal,
# and safely unmounts the SD card.
# ==============================================================================
set -euo pipefail

if [[ "${EUID}" -ne 0 ]]; then
  echo "[ERROR] Run with sudo:"
  echo "  sudo bash \"$0\""
  exit 1
fi

BOOTFS="$(lsblk -rn -o LABEL,MOUNTPOINT | awk '$1=="bootfs" && $2!="" {print $2; exit}')"
ROOTFS="$(lsblk -rn -o LABEL,MOUNTPOINT | awk '$1=="rootfs" && $2!="" {print $2; exit}')"

if [[ -z "${BOOTFS}" || -z "${ROOTFS}" ]]; then
  echo "[ERROR] Pi SD card partitions (bootfs / rootfs) are not mounted."
  lsblk -o NAME,SIZE,FSTYPE,LABEL,MOUNTPOINT,TRAN
  exit 1
fi

echo "Found Pi SD card:"
echo "  bootfs = ${BOOTFS}"
echo "  rootfs = ${ROOTFS}"

# 1. Read existing SSID & password cleanly from intact bootfs/network-config (never echoed)
NETCFG="${BOOTFS}/network-config"
if [[ ! -f "${NETCFG}" ]]; then
  echo "[ERROR] ${NETCFG} not found."
  exit 1
fi

python3 - "${NETCFG}" "${ROOTFS}" <<'PY'
import os, re, sys
from pathlib import Path

netcfg_path = Path(sys.argv[1])
rootfs = Path(sys.argv[2])
text = netcfg_path.read_text(encoding="utf-8")

# Extract regulatory domain, SSID, and password from bootfs/network-config
reg_m = re.search(r'regulatory-domain:\s*["\']?([A-Za-z]{2})["\']?', text)
reg = reg_m.group(1).upper() if reg_m else "ZW"

# Parse first access-point entry cleanly
ap_m = re.search(r'access-points:\s*\n\s*["\']?([^"\':\n]+)["\']?:\s*\n\s*password:\s*["\']?([^"\'\n]+)["\']?', text)
if not ap_m:
    sys.exit("[ERROR] Could not parse SSID/password from bootfs/network-config")

primary_ssid = ap_m.group(1).strip()
wifi_pass = ap_m.group(2).strip()

netplan_dir = rootfs / "etc/netplan"
netplan_dir.mkdir(parents=True, exist_ok=True)

# Remove corrupted 0-byte netplan YAML files
removed = 0
for p in netplan_dir.glob("*.yaml"):
    if p.stat().st_size == 0:
        p.unlink()
        removed += 1
        print(f"  -> Removed corrupted 0-byte file: {p.name}")

# Build clean netplan YAML (NetworkManager renderer) with primary SSID + 2.4GHz fallback if "5G" suffix
aps = [primary_ssid]
if primary_ssid.endswith(" 5G"):
    fallback = primary_ssid[:-3].strip()
    if fallback and fallback not in aps:
        aps.append(fallback)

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
for ssid in aps:
    safe_ssid = ssid.replace('"', '\\"')
    safe_pass = wifi_pass.replace('"', '\\"')
    lines.append(f'        "{safe_ssid}":')
    lines.append(f'          password: "{safe_pass}"')

out_yaml = netplan_dir / "50-masterpi-wifi.yaml"
out_yaml.write_text("\n".join(lines) + "\n", encoding="utf-8")
os.chmod(out_yaml, 0o600)
print(f"  -> Wrote {out_yaml} (SSIDs: {', '.join(aps)}, regdom: {reg}, mode 0600)")
PY

# 2. Permanently disable Broadcom Wi-Fi power-save sleep
NM_CONF_DIR="${ROOTFS}/etc/NetworkManager/conf.d"
mkdir -p "${NM_CONF_DIR}"
cat > "${NM_CONF_DIR}/99-wifi-powersave-off.conf" <<'EOF'
[connection]
wifi.powersave = 2
EOF
chmod 0644 "${NM_CONF_DIR}/99-wifi-powersave-off.conf"
echo "  -> Disabled Wi-Fi power-save (wifi.powersave = 2)"

# 3. Enable lightweight persistent journald (max 64M) — remove conflicting volatile drop-in if present
J_DIR="${ROOTFS}/etc/systemd/journald.conf.d"
mkdir -p "${J_DIR}"
rm -f "${J_DIR}/50-masterpi-volatile.conf"
cat > "${J_DIR}/50-masterpi-persist.conf" <<'EOF'
[Journal]
Storage=persistent
SystemMaxUse=64M
EOF
chmod 0644 "${J_DIR}/50-masterpi-persist.conf"
echo "  -> Enabled 64M capped persistent journald logs (removed any conflicting volatile override)"

# 4. Flush buffers & safely unmount both partitions
echo ""
echo "Flushing disk buffers & unmounting Pi SD card safely..."
sync
umount "${BOOTFS}" || true
umount "${ROOTFS}" || true
sync
echo ""
echo "=================================================================="
echo " DONE! Safe to remove the microSD card and boot your Raspberry Pi 4."
echo " Give it ~25s after power-on, then check http://192.168.10.58 or ./show_pi_qr.sh"
echo "=================================================================="

