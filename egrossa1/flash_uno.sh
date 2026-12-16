#!/usr/bin/env bash
# egrossa1 - Terminal One-Click Arduino Flash Tool
set -e

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ARDUINO_CLI="${DIR}/bin/arduino-cli"
PORT="${1:-/dev/ttyACM0}"
SKETCH="${2:-${DIR}/firmware/motor_controller_uno}"

echo "=================================================="
echo "    egrossa1 - Terminal Arduino Uno Flash Tool    "
echo "=================================================="
echo "Port:   ${PORT}"
echo "Sketch: ${SKETCH}"
echo "FQBN:   arduino:avr:uno"
echo "--------------------------------------------------"

if [ ! -f "${ARDUINO_CLI}" ]; then
    echo "[!] arduino-cli not found at ${ARDUINO_CLI}."
    exit 1
fi

echo "[*] Step 1: Compiling sketch..."
"${ARDUINO_CLI}" compile --fqbn arduino:avr:uno "${SKETCH}"
echo "[OK] Compilation successful!"

echo ""
echo "--------------------------------------------------"
echo "[*] Step 2: Preparing to upload to ${PORT}..."
echo "--> TIP: If upload pauses or fails, tap the physical"
echo "    RESET button on the Arduino Uno right as upload starts."
echo "--------------------------------------------------"
sleep 1

"${ARDUINO_CLI}" upload -p "${PORT}" --fqbn arduino:avr:uno "${SKETCH}"
echo ""
echo "[OK] Sketch successfully flashed to Arduino Uno!"

