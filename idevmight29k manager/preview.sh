#!/usr/bin/env bash
# Instant local preview of any built iDevMight29K static site on its own unique 2910x port.
# Usage: ./preview.sh [idevmight29k|idevmight29kblog|mphathisim|siyapk|vongaim] [optional_port]
set -euo pipefail
SITE="${1:-idevmight29k}"
case "$SITE" in
  idevmight29k)     DEFAULT_PORT=29100 ;;
  idevmight29kblog) DEFAULT_PORT=29101 ;;
  mphathisim)       DEFAULT_PORT=29102 ;;
  siyapk)           DEFAULT_PORT=29103 ;;
  vongaim)          DEFAULT_PORT=29104 ;;
  *)                DEFAULT_PORT=29105 ;;
esac
PORT="${2:-$DEFAULT_PORT}"
TARGET="/home/mphatic/Desktop/idevmight29k/${SITE}"
if [ ! -d "$TARGET" ]; then
  echo "[!] Site folder not found: $TARGET"
  exit 1
fi
echo "[*] Previewing ${SITE} at http://127.0.0.1:${PORT}/ (Ctrl+C to stop)"
exec php -S "127.0.0.1:${PORT}" -t "$TARGET"
