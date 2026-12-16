#!/usr/bin/env bash
# ==============================================================================
# 01_hp_setup_ethernet.sh — RUN ON THIS HP LAPTOP (Source)
#
# Configures static direct-Ethernet link 10.77.0.1/24 on enp1s0 WITHOUT touching
# your Wi-Fi connection, and generates a dedicated passwordless migration SSH key.
# ==============================================================================
set -euo pipefail

if [[ $EUID -ne 0 ]]; then
  echo "Please run with sudo: sudo bash $0"
  exit 1
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
RUNTIME_DIR="$SCRIPT_DIR/.runtime"
KEY_FILE="$RUNTIME_DIR/mig_id_ed25519"
HP_IP="10.77.0.1/24"
LAT_IP="10.77.0.2"

mkdir -p "$RUNTIME_DIR"

# Auto-detect wired ethernet (prefers enp1s0 if present)
ETH_IFACE="${1:-}"
if [[ -z "$ETH_IFACE" ]]; then
  if [[ -d /sys/class/net/enp1s0 ]]; then
    ETH_IFACE="enp1s0"
  else
    for path in /sys/class/net/*; do
      iface="$(basename "$path")"
      [[ "$iface" == "lo" ]] && continue
      if [[ -d "$path/device" && ! -d "$path/wireless" ]]; then
        ETH_IFACE="$iface"
        break
      fi
    done
  fi
fi

if [[ -z "$ETH_IFACE" ]]; then
  echo "[ERROR] No wired Ethernet interface detected."
  exit 1
fi

echo "[1/3] Configuring HP Ethernet '$ETH_IFACE' -> $HP_IP (Wi-Fi untouched)..."
if command -v nmcli >/dev/null 2>&1; then
  nmcli dev set "$ETH_IFACE" managed no 2>/dev/null || true
fi
ip link set "$ETH_IFACE" up
ip addr flush dev "$ETH_IFACE" 2>/dev/null || true
ip addr add "$HP_IP" dev "$ETH_IFACE"

CARRIER="$(cat "/sys/class/net/$ETH_IFACE/carrier" 2>/dev/null || echo 0)"
SPEED="$(cat "/sys/class/net/$ETH_IFACE/speed" 2>/dev/null || echo unknown)"
echo "      Interface: $ETH_IFACE | Carrier: $CARRIER | Speed: ${SPEED} Mbps | IP: $HP_IP"

echo "[2/3] Ensuring dedicated migration SSH key..."
if [[ ! -f "$KEY_FILE" ]]; then
  ssh-keygen -t ed25519 -N "" -C "latitude-control-desk" -f "$KEY_FILE" >/dev/null
  chmod 600 "$KEY_FILE"
  chmod 644 "${KEY_FILE}.pub"
  echo "      Generated $KEY_FILE"
else
  echo "      Using existing $KEY_FILE"
fi

echo "[3/3] Testing direct Ethernet reachability to Spare Latitude ($LAT_IP)..."
if ping -c 2 -W 1 "$LAT_IP" >/dev/null 2>&1; then
  echo "      [OK] Spare Latitude ($LAT_IP) is REACHABLE!"
else
  echo "      [WAITING] Spare Latitude ($LAT_IP) is not up yet."
  echo "      Run the setup command shown in Latitude Control Desk on the spare Latitude."
fi

