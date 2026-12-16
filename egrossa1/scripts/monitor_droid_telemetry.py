#!/usr/bin/env python3
"""
egrossa1 - Real-time Droid Sensor & State Telemetry Monitor
Streams live readings from the droid (IR sensors, dual ultrasonic, motion decisions) @ 9600 baud.
"""

import sys
import time

try:
    import serial
except ImportError:
    print("[!] pyserial missing. Run: source egrossa1/.venv/bin/activate")
    sys.exit(1)

PORT = '/dev/ttyACM0'
BAUD = 9600


def main():
    print("==================================================")
    print("       egrossa1 - Live Droid Telemetry Stream     ")
    print(f"       Connecting to {PORT} @ {BAUD} baud...      ")
    print("==================================================")

    try:
        ser = serial.Serial(PORT, BAUD, timeout=1.0)
    except Exception as e:
        print(f"[!] Error opening {PORT}: {e}")
        print("    Try: sudo chmod 666 /dev/ttyACM0")
        return

    time.sleep(1.0)
    ser.flushInput()
    print("[OK] Connected! Listening for sensor events (Press Ctrl+C to stop)...\n")

    try:
        while True:
            if ser.in_waiting > 0:
                line = ser.readline().decode('utf-8', errors='replace').strip()
                if not line:
                    continue

                if "OBSTACLE DETECTED" in line:
                    print(f"\033[91;1m[!] {line}\033[0m")
                elif "BOUNDARY DETECTED" in line:
                    print(f"\033[93;1m[!] {line}\033[0m")
                elif "TURNING" in line:
                    print(f"\033[96;1m[>>] {line}\033[0m")
                elif "DISTANCE" in line:
                    print(f"\033[92m[RANGING]  {line}\033[0m")
                elif "IR" in line:
                    print(f"\033[94m[INFRARED] {line}\033[0m")
                else:
                    print(f"[*] {line}")
            time.sleep(0.01)

    except KeyboardInterrupt:
        print("\n[OK] Telemetry monitor stopped.")
    finally:
        ser.close()


if __name__ == '__main__':
    main()

