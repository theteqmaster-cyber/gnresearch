#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
"$HOME/development/blender/blender" --background "$ROOT/blender/technovation_centre.blend" --python "$ROOT/scripts/export_glb_from_blend.py"

