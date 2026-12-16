#!/usr/bin/env bash
set -euo pipefail

export ANDROID_HOME="${ANDROID_HOME:-$HOME/Android/Sdk}"
export PATH="$HOME/development/flutter/bin:$ANDROID_HOME/platform-tools:$PATH"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if [ $# -lt 1 ]; then
  echo "Usage: ./new-lab.sh <folder_name>"
  echo "Example: ./new-lab.sh lab_04_forms"
  exit 1
fi

NAME="$(echo "$1" | tr '[:upper:]' '[:lower:]' | sed 's/[^a-z0-9_]/_/g')"
if [[ ! "$NAME" =~ ^[a-z][a-z0-9_]*$ ]]; then
  echo "[!] Project name must start with a letter and contain only lowercase letters, numbers, or underscores (e.g. lab_04_forms)."
  exit 1
fi

TARGET="$SCRIPT_DIR/$NAME"
if [ -d "$TARGET" ]; then
  echo "[!] Folder '$TARGET' already exists."
  exit 1
fi

echo "[*] Creating clean Flutter starter project: $NAME"
flutter create --org com.mphatic.learn --project-name "$NAME" --platforms android,linux "$TARGET"

cat > "$TARGET/android/local.properties" <<EOF
sdk.dir=$ANDROID_HOME
flutter.sdk=$HOME/development/flutter
flutter.buildMode=debug
flutter.versionName=1.0.0
flutter.versionCode=1
EOF

# Keep Gradle RAM footprint smooth alongside Android Studio + Emulator
sed -i 's/-Xmx8G -XX:MaxMetaspaceSize=4G/-Xmx2G -XX:MaxMetaspaceSize=1G/' "$TARGET/android/gradle.properties" 2>/dev/null || true

echo ""
echo "[✓] Ready! Open in Android Studio or run:"
echo "    ./open-studio.sh $NAME"
echo "    ./debug-run.sh $NAME"
