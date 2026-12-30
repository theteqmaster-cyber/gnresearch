#!/usr/bin/env bash
# Publish the 6 locally committed Wave 2 repositories after GitHub's
# 10-repos/hour createRepository cooldown resets (~11:00 CAT / 09:00 UTC).
set -euo pipefail

GH_BIN="${GH_BIN:-/home/mphatic/.gemini/config/plugins/github/skills/github/scripts/gh}"
OWNER="theteqmaster-cyber"

publish_repo() {
  local name="$1"
  local dir="$2"
  local desc="$3"

  echo "=== Publishing ${OWNER}/${name} from ${dir} ==="
  "$GH_BIN" repo create "${OWNER}/${name}" --public --description "$desc"
  git -C "$dir" push -u origin main
  echo ">>> Done: https://github.com/${OWNER}/${name} ($(git -C "$dir" rev-list --count HEAD) commits)"
  echo "Sleeping 12s to stay well under GitHub secondary rate limits..."
  sleep 12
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

echo "All 6 queued Wave 2 repositories published cleanly!"
