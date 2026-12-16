#!/usr/bin/env bash
# Safe git status / commit / push helper across 1 or all 5 iDevMight29K Vercel repos.
# Usage:
#   ./publish.sh status                          # Check git status of all 5 repos
#   ./publish.sh push idevmight29k "Message"     # Stage, commit & push 1 repo
#   ./publish.sh push all "Message"              # Stage, commit & push all modified repos
set -euo pipefail
REPOS_ROOT="/home/mphatic/Desktop/idevmight29k"
ALL_REPOS=(idevmight29k idevmight29kblog mphathisim siyapk vongaim)

CMD="${1:-status}"
TARGET="${2:-all}"
MSG="${3:-Update iDevMight29K site build}"

if [ "$CMD" = "status" ]; then
  for r in "${ALL_REPOS[@]}"; do
    echo "=== $r ==="
    git -C "$REPOS_ROOT/$r" status -s || true
  done
  exit 0
fi

if [ "$CMD" = "push" ]; then
  if [ "$TARGET" = "all" ]; then
    LIST=("${ALL_REPOS[@]}")
  else
    LIST=("$TARGET")
  fi
  for r in "${LIST[@]}"; do
    DIR="$REPOS_ROOT/$r"
    if [ -n "$(git -C "$DIR" status --porcelain)" ]; then
      echo "[*] Pushing $r..."
      git -C "$DIR" add -A
      git -C "$DIR" commit -m "$MSG"
      git -C "$DIR" push origin main
      echo "[✓] Pushed $r -> Vercel auto-deploy triggered!"
    else
      echo "[=] $r has no changes."
    fi
  done
  exit 0
fi

echo "Usage: $0 [status | push <repo|all> \"commit message\"]"
exit 1

