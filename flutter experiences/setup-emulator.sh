#!/usr/bin/env bash
set -euo pipefail

export ANDROID_HOME="${ANDROID_HOME:-$HOME/Android/Sdk}"
export ANDROID_SDK_ROOT="$ANDROID_HOME"
export PATH="$ANDROID_HOME/cmdline-tools/latest/bin:$ANDROID_HOME/emulator:$ANDROID_HOME/platform-tools:$HOME/development/flutter/bin:$PATH"

IMG="system-images;android-34;default;x86_64"
AVD="Flutter_Pixel_7"

echo "[*] Installing Android 14 (API 34) lean x86_64 system image (~687 MB)..."
yes | sdkmanager --install "$IMG"

echo "[*] Creating KVM-accelerated AVD: $AVD (Pixel 7)..."
echo "no" | avdmanager create avd --force --name "$AVD" --package "$IMG" --device "pixel_7"

CFG="$HOME/.android/avd/${AVD}.avd/config.ini"
for kv in "hw.keyboard=yes" "hw.gpu.enabled=yes" "hw.gpu.mode=auto" "hw.ramSize=2048"; do
  key="${kv%%=*}"
  if grep -q "^${key}=" "$CFG"; then
    sed -i "s/^${key}=.*/${kv}/" "$CFG"
  else
    echo "$kv" >> "$CFG"
  fi
done

echo "[✓] AVD '$AVD' is ready! Boot it anytime with: ./start-emulator.sh"
flutter emulators

