#!/usr/bin/env bash
set -euo pipefail

export ANDROID_HOME="${ANDROID_HOME:-$HOME/Android/Sdk}"
export ANDROID_SDK_ROOT="$ANDROID_HOME"
export PATH="$ANDROID_HOME/emulator:$ANDROID_HOME/platform-tools:$ANDROID_HOME/cmdline-tools/latest/bin:$HOME/development/flutter/bin:$PATH"

AVD_NAME="${1:-Flutter_Pixel_7}"

if adb devices | grep -qE '^emulator-[0-9]+\s+device$'; then
  echo "[OK] Android emulator is already running:"
  adb devices
  exit 0
fi

if ! emulator -list-avds | grep -qx "$AVD_NAME"; then
  echo "[!] AVD '$AVD_NAME' not found. Available AVDs:"
  emulator -list-avds || true
  exit 1
fi

echo "[*] Booting Android Emulator ($AVD_NAME) with KVM hardware acceleration..."
nohup emulator -avd "$AVD_NAME" \
  -gpu auto \
  -no-boot-anim \
  -netdelay none \
  -netspeed full \
  >/tmp/flutter_emulator.log 2>&1 &

echo "[*] Waiting for Android OS to finish booting..."
adb wait-for-device
until [ "$(adb shell getprop sys.boot_completed 2>/dev/null | tr -d '\r')" = "1" ]; do
  sleep 2
done

echo "[✓] Emulator '$AVD_NAME' is booted and ready for debugging!"
flutter devices

