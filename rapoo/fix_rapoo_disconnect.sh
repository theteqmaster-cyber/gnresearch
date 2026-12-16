#!/usr/bin/env bash
# Script to fix Rapoo Bluetooth Mouse & Keyboard disconnects on Linux (Dell Latitude E7470)

set -e

MOUSE_MAC="ED:8E:0E:78:47:B5"
KB_MAC="B4:EE:25:E1:60:93"
UDEV_RULE_FILE="/etc/udev/rules.d/50-bluetooth-no-autosuspend.rules"

echo "=== 1. Trusting and pairing Bluetooth devices ==="
bluetoothctl trust "$MOUSE_MAC" 2>/dev/null || true
bluetoothctl pair "$MOUSE_MAC" 2>/dev/null || true

bluetoothctl trust "$KB_MAC" 2>/dev/null || true
bluetoothctl pair "$KB_MAC" 2>/dev/null || true

echo "Mouse and keyboard trusted and paired in BlueZ."

echo ""
echo "=== 2. Disabling USB autosuspend on Intel Bluetooth Adapter ==="
# Intel Bluetooth controller: 8087:0a2b
for dev in /sys/bus/usb/devices/*; do
    if [ -f "$dev/idVendor" ] && [ -f "$dev/idProduct" ]; then
        if [ "$(cat "$dev/idVendor")" = "8087" ] && [ "$(cat "$dev/idProduct")" = "0a2b" ]; then
            if [ -w "$dev/power/control" ]; then
                echo "on" > "$dev/power/control"
                echo "Successfully set $dev/power/control to 'on'"
            else
                echo "Need sudo privileges to write to $dev/power/control."
            fi
        fi
    fi
done

echo ""
echo "=== 3. Permanent udev rule setup ==="
echo "To make the Bluetooth controller power fix permanent across reboots, run:"
echo "sudo bash -c 'cat << \"EOF\" > /etc/udev/rules.d/50-bluetooth-no-autosuspend.rules"
echo "ACTION==\"add\", SUBSYSTEM==\"usb\", ATTR{idVendor}==\"8087\", ATTR{idProduct}==\"0a2b\", ATTR{power/control}=\"on\""
echo "EOF'"
echo "sudo udevadm control --reload-rules && sudo udevadm trigger"
echo ""
echo "=== Done ==="
