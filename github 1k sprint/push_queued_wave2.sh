#!/usr/bin/env bash
# Idempotently publish or sync all 6 Wave 2 repositories on GitHub.
# Safe to re-run: checks if each repo already exists before creating, then pushes origin/main.
set -euo pipefail

GH_BIN="${GH_BIN:-/home/mphatic/.gemini/config/plugins/github/skills/github/scripts/gh}"
OWNER="theteqmaster-cyber"

publish_repo() {
  local name="$1"
  local dir="$2"
  local desc="$3"
  local created=0

  echo "=== Syncing ${OWNER}/${name} from ${dir} ==="
  if "$GH_BIN" repo view "${OWNER}/${name}" --json name >/dev/null 2>&1; then
    echo "  Repo already exists on GitHub — pushing latest commits..."
  else
    "$GH_BIN" repo create "${OWNER}/${name}" --public --description "$desc"
    created=1
  fi
  git -C "$dir" push -u origin main
  echo ">>> Done: https://github.com/${OWNER}/${name} ($(git -C "$dir" rev-list --count HEAD) commits @ $(git -C "$dir" rev-parse --short HEAD))"
  if [ "$created" -eq 1 ]; then
    echo "Sleeping 10s after repo creation to respect GitHub secondary rate limits..."
    sleep 10
  fi
}

publish_repo "mspin-flutter" "/var/www/html/mspin_flutter" \
  "MSpin Flutter — Offline Android exam drill & worked solutions companion for NUST SCS courses"

publish_repo "mspot-flutter" "/var/www/html/mspot_flutter" \
  "MSpot Native Flutter — Offline-first local Wi-Fi music streaming, QLinker, and Top-10 analytics app"

publish_repo "mphatic-gateway" "/var/www/html" \
  "Mphatic Gateway Core — Local-first Apache/PHP/Python portal, CI telemetry, Morning Press, Timio mirror, QR pairing & MCR Core bridge"

publish_repo "mspeed" "/home/mphatic/Desktop/mspeed" \
  "MSpeed — Linux cellular LTE bufferbloat diagnostics, TCP BBR tuning, and TelOne keepalive toolkit"

publish_repo "specspan" "/home/mphatic/Desktop/specspan" \
  "SpecSpan — Multi-interface Linux dual-Wi-Fi traffic splitting, ciRoute CLI, and netns lab blueprints"

publish_repo "grosa-droid" "/home/mphatic/Desktop/grosa droid" \
  "Grosa Droid — Autonomous Arduino Uno dual-sensor delivery rover firmware & Python dispatch web console"

echo "All 6 Wave 2 repositories published & synced cleanly!"
