#!/usr/bin/env python3
"""
egrossa1 - Real-time Keyboard Teleoperation Controller
Controls the Arduino Uno differential drive rover over USB serial.

Controls:
  [W] : Move Forward
  [S] : Move Backward
  [A] : Pivot Left
  [D] : Pivot Right
  [SPACE] : Full Stop (Brake)
  [+] : Increase Speed (+20 PWM)
  [-] : Decrease Speed (-20 PWM)
  [Q] : Quit
"""

import sys
import time
import tty
import termios
import select
import threading

try:
    import serial
except ImportError:
    print("[!] pyserial missing. Activate venv: source egrossa1/.venv/bin/activate")
    sys.exit(1)

PORT = '/dev/ttyACM0'
BAUD = 115200

running = True
current_speed = 180
active_cmd = 'S'
lock = threading.Lock()


def getch():
    """Read a single keypress without waiting for enter."""
    fd = sys.stdin.fileno()
    old_settings = termios.tcgetattr(fd)
    try:
        tty.setraw(fd)
        ch = sys.stdin.read(1)
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)
    return ch


def heartbeat_thread(ser):
    """Continuously send active motion command every 300ms to keep watchdog happy."""
    global running, active_cmd, current_speed
    while running:
        with lock:
            cmd = active_cmd
            spd = current_speed
        
        if cmd == 'W':
            msg = f"M {spd} {spd}\n"
        elif cmd == 'S':
            msg = f"M {-spd} {-spd}\n"
        elif cmd == 'A':
            msg = f"M {-spd} {spd}\n"
        elif cmd == 'D':
            msg = f"M {spd} {-spd}\n"
        else:
            msg = "S\n"

        try:
            ser.write(msg.encode('utf-8'))
        except Exception:
            break
        time.sleep(0.3)


def main():
    global running, active_cmd, current_speed
    print("==================================================")
    print("      egrossa1 - Keyboard Rover Teleoperation     ")
    print("==================================================")
    print(f"Connecting to {PORT} at {BAUD} baud...")

    try:
        ser = serial.Serial(PORT, BAUD, timeout=0.1)
    except Exception as e:
        print(f"[!] Error opening {PORT}: {e}")
        print("    Try running: sudo chmod 666 /dev/ttyACM0")
        print("    or: ./egrossa1/setup_permissions.sh")
        return

    time.sleep(1.5)  # Let Arduino initialize
    ser.flushInput()
    ser.flushOutput()

    # Start watchdog heartbeat thread
    hb = threading.Thread(target=heartbeat_thread, args=(ser,), daemon=True)
    hb.start()

    print("\n[OK] Connected! Rover is READY.")
    print("--------------------------------------------------")
    print(" Controls: W=Forward | S=Backward | A=Left | D=Right")
    print("           SPACE=Stop | +=Faster | -=Slower | Q=Exit")
    print(f" Initial Speed: {current_speed} / 255")
    print("--------------------------------------------------\n")

    try:
        while True:
            # Check for incoming telemetry from Arduino
            if ser.in_waiting > 0:
                resp = ser.readline().decode('utf-8', errors='replace').strip()
                if resp:
                    print(f"  << [ARDUINO]: {resp}")

            # Check for keypress
            r, _, _ = select.select([sys.stdin], [], [], 0.05)
            if r:
                key = getch()
                if key.lower() == 'q':
                    print("\n[!] Exiting teleop...")
                    break
                elif key.lower() == 'w':
                    with lock:
                        active_cmd = 'W'
                    print(f"\r[ACTION] Forward  (Speed: {current_speed})", end='', flush=True)
                elif key.lower() == 's':
                    with lock:
                        active_cmd = 'S'
                    print(f"\r[ACTION] Backward (Speed: {current_speed})", end='', flush=True)
                elif key.lower() == 'a':
                    with lock:
                        active_cmd = 'A'
                    print(f"\r[ACTION] Left Turn (Speed: {current_speed})", end='', flush=True)
                elif key.lower() == 'd':
                    with lock:
                        active_cmd = 'D'
                    print(f"\r[ACTION] Right Turn (Speed: {current_speed})", end='', flush=True)
                elif key == ' ':
                    with lock:
                        active_cmd = 'STOP'
                    print("\r[ACTION] BRAKE / STOP              ", end='', flush=True)
                elif key in ('+', '='):
                    with lock:
                        current_speed = min(255, current_speed + 20)
                    print(f"\r[SPEED] Increased to: {current_speed}   ", end='', flush=True)
                elif key in ('-', '_'):
                    with lock:
                        current_speed = max(60, current_speed - 20)
                    print(f"\r[SPEED] Decreased to: {current_speed}   ", end='', flush=True)

    except KeyboardInterrupt:
        pass
    finally:
        running = False
        with lock:
            active_cmd = 'STOP'
        try:
            ser.write(b"S\n")
            time.sleep(0.1)
            ser.close()
        except Exception:
            pass
        print("\n[OK] Rover stopped and serial disconnected cleanly.")


if __name__ == '__main__':
    main()

