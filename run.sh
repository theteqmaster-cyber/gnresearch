#!/usr/bin/env bash
# Quick launcher for gnresearch v2 (Release Native Linux Binary)
set -e
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" >/dev/null 2>&1 && pwd)"
cd "$DIR"

BIN="./build/linux/x64/release/bundle/gnresearch"
if [ ! -f "$BIN" ]; then
  flutter build linux --release
fi

exec "$BIN" "$@"
