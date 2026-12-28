#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BLENDER="$HOME/development/blender/blender"
if [ ! -x "$BLENDER" ]; then
  echo "[!] Blender not found at $BLENDER — run ./scripts/install_blender.sh first."
  exit 1
fi
echo "[*] Opening NUST Technovation Centre in Blender 4.2 LTS..."
nohup "$BLENDER" "$ROOT/blender/technovation_centre.blend" >/dev/null 2>&1 &

