#!/usr/bin/env bash
set -euo pipefail

export ANDROID_HOME="${ANDROID_HOME:-$HOME/Android/Sdk}"
export PATH="$HOME/development/flutter/bin:$ANDROID_HOME/platform-tools:$ANDROID_HOME/emulator:$PATH"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT="${1:-lab_01_basics}"
MODE="${2:-android}"

if [ ! -d "$SCRIPT_DIR/$PROJECT" ]; then
  echo "[!] Project folder '$PROJECT' not found in $SCRIPT_DIR"
  echo "Available projects:"
  ls -1d "$SCRIPT_DIR"/*/pubspec.yaml 2>/dev/null | xargs -n1 dirname | xargs -n1 basename
  exit 1
fi

cd "$SCRIPT_DIR/$PROJECT"

if [ "$MODE" = "--linux" ] || [ "$MODE" = "linux" ]; then
  echo "[*] Running $PROJECT on Linux Desktop (fast preview mode)..."
  exec flutter run -d linux
fi

# Ensure Android emulator or USB phone is connected
DEVICE_ID="$(adb devices | awk '/\tdevice$/{print $1; exit}')"
if [ -z "$DEVICE_ID" ]; then
  echo "[*] No Android device detected — booting emulator first..."
  "$SCRIPT_DIR/start-emulator.sh"
  DEVICE_ID="$(adb devices | awk '/\tdevice$/{print $1; exit}')"
fi

echo "[*] Launching $PROJECT in debug mode on $DEVICE_ID"
echo "    Hotkeys: [r] Hot Reload  |  [R] Hot Restart  |  [p] Layout Grid  |  [q] Quit"
exec flutter run -d "$DEVICE_ID"

