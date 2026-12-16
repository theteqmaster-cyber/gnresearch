#!/usr/bin/env bash
# Roll back TCP congestion control to Linux Mint defaults (cubic + fq_codel).
set -euo pipefail

echo "=== Reverting TCP BBR back to Linux Mint defaults ==="
sudo rm -f /etc/sysctl.d/99-telone-bbr.conf /etc/modules-load.d/99-telone-bbr.conf
sudo sysctl -w net.core.default_qdisc=fq_codel net.ipv4.tcp_congestion_control=cubic >/dev/null
echo "[✓] Active now: congestion=$(sysctl -n net.ipv4.tcp_congestion_control) | qdisc=$(sysctl -n net.core.default_qdisc)"

