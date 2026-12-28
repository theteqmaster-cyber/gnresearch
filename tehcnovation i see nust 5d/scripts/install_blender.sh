#!/usr/bin/env bash
set -euo pipefail

VER="4.2.9"
URL="https://download.blender.org/release/Blender4.2/blender-${VER}-linux-x64.tar.xz"
DEST="$HOME/development/blender"
TAR="/tmp/blender-${VER}-linux-x64.tar.xz"

if [ -x "$DEST/blender" ]; then
  echo "[OK] Blender already installed at $DEST/blender:"
  "$DEST/blender" --version | head -n 2
  exit 0
fi

mkdir -p "$HOME/development"
echo "[*] Downloading official Blender ${VER} LTS (auto-resuming curl -C -)..."
for attempt in $(seq 1 30); do
  if curl -fL -C - --connect-timeout 20 --speed-time 35 --speed-limit 1024 -o "$TAR" "$URL"; then
    break
  fi
  echo "[!] Connection interrupted on attempt $attempt (keeping partial download) — resuming in 3s..."
  sleep 3
done

echo "[*] Extracting into $DEST..."
rm -rf "$DEST"
mkdir -p "$DEST"
tar -xf "$TAR" --strip-components=1 -C "$DEST"
rm -f "$TAR"

if ! grep -q 'development/blender' "$HOME/.bashrc" 2>/dev/null; then
  echo 'export PATH="$HOME/development/blender:$PATH"' >> "$HOME/.bashrc"
fi

# Create clean Linux Mint desktop menu entry
mkdir -p "$HOME/.local/share/applications"
cat > "$HOME/.local/share/applications/blender-lts.desktop" <<EOF
[Desktop Entry]
Name=Blender 4.2 LTS
GenericName=3D Modeler
Comment=NUST 3D/VR Club Modeling Suite
Exec=$DEST/blender %f
Icon=$DEST/blender.svg
Terminal=false
Type=Application
Categories=Graphics;3DGraphics;
EOF

echo "[✓] Blender ${VER} LTS ready!"
"$DEST/blender" --version | head -n 2

