#!/usr/bin/env bash
# Quick launcher for Naruto Senki PC Edition (Flutter native Linux)
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$DIR/naruto_senki_pc"
exec ./build/linux/x64/debug/bundle/naruto_senki_pc "$@"
