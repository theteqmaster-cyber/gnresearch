#!/usr/bin/env bash
# Multi-stream auto-resuming downloader (aria2c) tailored for TelOne Blaze LTE.
# Beats single-flow burst decay (2 Mbps -> 48 KB/s) by splitting into 8 parallel
# HTTP byte-range streams and auto-reconnecting any stream that stalls below 80 KB/s.
#
# Usage:
#   ./fast-dl.sh "<URL>" [optional_output_filename]
set -euo pipefail

if [ $# -lt 1 ]; then
  echo "Usage: $0 \"<URL>\" [output_filename]"
  exit 1
fi

URL="$1"
OUT_ARGS=()
if [ $# -ge 2 ]; then
  OUT_ARGS=(-o "$2")
fi

if command -v aria2c >/dev/null 2>&1; then
  exec aria2c \
    -x 8 -s 8 -k 1M \
    --continue=true \
    --lowest-speed-limit=80K \
    --retry-wait=3 \
    --max-tries=0 \
    --connect-timeout=15 \
    --timeout=20 \
    --summary-interval=5 \
    "${OUT_ARGS[@]}" \
    "$URL"
else
  echo "[!] aria2c not found — falling back to auto-resuming curl."
  OUT_FLAG=(-O)
  [ $# -ge 2 ] && OUT_FLAG=(-o "$2")
  for attempt in $(seq 1 30); do
    curl -fL -C - --speed-limit 60000 --speed-time 15 "${OUT_FLAG[@]}" "$URL" && exit 0
    echo "[*] Stalled/dropped (attempt $attempt/30), resuming in 2s..."
    sleep 2
  done
  exit 1
fi

