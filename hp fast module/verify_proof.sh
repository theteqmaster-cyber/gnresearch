#!/usr/bin/env bash
# hp fast module - Read-only Live Performance Proof & Telemetry Check
set -euo pipefail

echo "============================================================"
echo "    HP ProBook 450 G6 — Live Performance & Bottleneck Audit"
echo "============================================================"

echo "[1] Power Profile & CPU Policy:"
echo "  Active Profile : $(powerprofilesctl get 2>/dev/null || echo 'N/A')"
echo "  CPU0 Governor  : $(cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor)"
echo "  CPU0 EPP       : $(cat /sys/devices/system/cpu/cpu0/cpufreq/energy_performance_preference)"
echo "  AC Online      : $(cat /sys/class/power_supply/AC/online 2>/dev/null || echo 'N/A')"

echo ""
echo "[2] CPU Clocks (MHz) & Package Temp:"
FREQS=$(awk '{printf "%.0f ", $1/1000}' /sys/devices/system/cpu/cpu*/cpufreq/scaling_cur_freq)
TEMP=$(awk '{printf "%.1f", $1/1000}' /sys/class/thermal/thermal_zone13/temp 2>/dev/null || echo "N/A")
echo "  Core MHz       : ${FREQS}"
echo "  Package Temp   : ${TEMP}°C"
echo "  Load Average   : $(cut -d' ' -f1-3 /proc/loadavg)"

echo ""
echo "[3] Pressure Stall Info (Disk I/O & CPU Wait):"
echo "  IO Pressure    : $(grep '^full' /proc/pressure/io)"
echo "  CPU Pressure   : $(grep '^some' /proc/pressure/cpu)"

echo ""
echo "[4] Root Storage & Memory:"
df -h / | tail -n 1 | awk '{printf "  Root (/) Usage : %s used of %s (%s free, %s)\n", $3, $2, $4, $5}'
echo "  vm.swappiness  : $(cat /proc/sys/vm/swappiness)"
echo "  /var/log Size  : $(du -sh /var/log 2>/dev/null | cut -f1)"

echo ""
echo "[5] Top 6 CPU Consumers:"
ps -eo pid,%cpu,%mem,comm --sort=-%cpu | head -n 7 | sed 's/^/  /'
echo "============================================================"

