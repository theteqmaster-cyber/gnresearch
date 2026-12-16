#!/usr/bin/env bash
set -euo pipefail
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
mkdir -p "$HOME/Downloads/Seagate"
exec python3 "$DIR/seagate_gui.py" "$@"
