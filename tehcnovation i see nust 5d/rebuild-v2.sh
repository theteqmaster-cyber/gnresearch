#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
SKIP_RENDERS="${SKIP_RENDERS:-1}" /home/mphatic/development/blender/blender --background --python scripts/build_v2_modular_greybox.py
echo "Rebuilt all 10 modular GLBs + master .blend cleanly!"
