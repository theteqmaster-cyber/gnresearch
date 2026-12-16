#!/usr/bin/env bash
# Enable Google TCP BBR + Fair Queue (fq) persistently on Linux Mint / Ubuntu.
# Ideal for jittery / congested LTE connections (e.g., TelOne Blaze Band 20)
# where default TCP cubic collapses single-stream throughput after packet drops.
set -euo pipefail

echo "=== Enabling TCP BBR + Fair Queue (fq) ==="
echo "Current: congestion=$(sysctl -n net.ipv4.tcp_congestion_control) | qdisc=$(sysctl -n net.core.default_qdisc)"

# 1. Load kernel modules immediately & persist across reboots
sudo modprobe tcp_bbr
sudo modprobe sch_fq
printf "tcp_bbr\nsch_fq\n" | sudo tee /etc/modules-load.d/99-telone-bbr.conf >/dev/null

# 2. Persist sysctl tuning
cat <<'EOF' | sudo tee /etc/sysctl.d/99-telone-bbr.conf >/dev/null
# iLocate TelOne — TCP BBR + FQ pacing for LTE resilience
net.core.default_qdisc = fq
net.ipv4.tcp_congestion_control = bbr
EOF

# 3. Apply live immediately
sudo sysctl --system >/dev/null

# 4. Verify
CC="$(sysctl -n net.ipv4.tcp_congestion_control)"
QD="$(sysctl -n net.core.default_qdisc)"
echo ""
echo "[✓] Active now: congestion=${CC} | qdisc=${QD}"
if [ "$CC" = "bbr" ] && [ "$QD" = "fq" ]; then
  echo "[✓] Persistent across reboots (/etc/sysctl.d/99-telone-bbr.conf)."
  echo "    Tip: Run 'python3 probe.py' to benchmark BBR vs your earlier cubic baseline."
else
  echo "[!] Unexpected sysctl state — check dmesg or /etc/sysctl.d/99-telone-bbr.conf"
  exit 1
fi

