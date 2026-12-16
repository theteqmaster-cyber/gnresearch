#!/usr/bin/env bash
# egrossa1 - USB Serial Permission Setup Script
set -e

echo "=== egrossa1: Configuring USB Serial Port Permissions ==="

TARGET_USER="${SUDO_USER:-$USER}"

echo "[*] Adding user '${TARGET_USER}' to the 'dialout' group..."
sudo usermod -a -G dialout "${TARGET_USER}"

echo "[*] Setting read/write permissions on /dev/ttyACM* and /dev/ttyUSB*..."
sudo chmod 666 /dev/ttyACM* 2>/dev/null || true
sudo chmod 666 /dev/ttyUSB* 2>/dev/null || true

# Install permanent udev rule for FIREPHX (0843:5740) and standard Arduino boards
UDEV_RULE_PATH="/etc/udev/rules.d/99-egrossa-arduino.rules"
echo "[*] Installing permanent udev rule to ${UDEV_RULE_PATH}..."
sudo bash -c "cat << 'EOF' > ${UDEV_RULE_PATH}
# FIREPHX 0843:5740 (Arduino Uno / Nano clone)
SUBSYSTEM==\"tty\", ATTRS{idVendor}==\"0843\", ATTRS{idProduct}==\"5740\", MODE=\"0666\", GROUP=\"dialout\", SYMLINK+=\"egrossa_uno\"
# Arduino Uno standard
SUBSYSTEM==\"tty\", ATTRS{idVendor}==\"2341\", MODE=\"0666\", GROUP=\"dialout\"
# CH340 / CP2102 clones
SUBSYSTEM==\"tty\", ATTRS{idVendor}==\"1a86\", MODE=\"0666\", GROUP=\"dialout\"
SUBSYSTEM==\"tty\", ATTRS{idVendor}==\"10c4\", MODE=\"0666\", GROUP=\"dialout\"
EOF"

echo "[*] Reloading udev rules..."
sudo udevadm control --reload-rules
sudo udevadm trigger

echo ""
echo "=========================================================="
echo " Permissions configured successfully!"
echo " Note: For group membership changes to take effect in your"
echo " current shell, you can run: newgrp dialout"
echo " or log out and log back in."
echo " Device link: /dev/egrossa_uno -> /dev/ttyACM0"
echo "=========================================================="

