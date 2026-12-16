#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
STUDIO_BIN="$HOME/Downloads/android-studio/bin/studio"
TARGET="${1:-lab_01_basics}"

if [ ! -x "$STUDIO_BIN" ]; then
  echo "[!] Android Studio binary not found at $STUDIO_BIN"
  exit 1
fi

if [ ! -d "$SCRIPT_DIR/$TARGET" ]; then
  echo "[!] Folder '$TARGET' not found."
  exit 1
fi

echo "[*] Opening $TARGET in Android Studio..."
nohup "$STUDIO_BIN" "$SCRIPT_DIR/$TARGET" >/dev/null 2>&1 &

