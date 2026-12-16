#!/usr/bin/env bash
# Launch live local previews for ALL 5 iDevMight29K static sites on unique ports 29100..29104.
set -euo pipefail
ROOT="/home/mphatic/Desktop/idevmight29k"
PIDS=()
cleanup() {
  for p in "${PIDS[@]}"; do kill "$p" 2>/dev/null || true; done
}
trap cleanup INT TERM EXIT

start_one() {
  local site="$1" port="$2"
  if ss -tln 2>/dev/null | grep -q ":${port} "; then
    echo "[=] ${site} already listening on http://127.0.0.1:${port}/"
  else
    php -S "127.0.0.1:${port}" -t "${ROOT}/${site}" >/dev/null 2>&1 &
    PIDS+=($!)
    echo "[*] ${site} -> http://127.0.0.1:${port}/"
  fi
}

start_one idevmight29k     29100
start_one idevmight29kblog 29101
start_one mphathisim       29102
start_one siyapk           29103
start_one vongaim          29104

wait

