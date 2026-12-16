#!/usr/bin/env python3
"""
egrossa1 - Droid Hardware & Firmware Inspector
Probes the connected Arduino Uno for active telemetry, listens across
common baud rates, interrogates components, and dumps flash memory strings.
"""

import os
import sys
import time
import subprocess
import glob

try:
    import serial
    import serial.tools.list_ports
except ImportError:
    print("[!] pyserial missing. Run: source egrossa1/.venv/bin/activate")
    sys.exit(1)

PORT = '/dev/ttyACM0'
BAUDS = [115200, 9600, 57600, 38400, 19200, 4800]
PROBE_COMMANDS = ["\n", "?\n", "help\n", "HELP\n", "STATUS\n", "INFO\n", "PING\n", "GET\n", "1\n", "0\n"]


def check_port_accessible(port):
    if not os.path.exists(port):
        return False, "Device node does not exist."
    if not os.access(port, os.R_OK | os.W_OK):
        return False, "Permission denied. Run: sudo chmod 666 " + port
    return True, "Accessible"


def find_avrdude():
    """Locate avrdude installed via arduino-cli or system."""
    candidates = glob.glob(os.path.expanduser('~/.arduino15/packages/arduino/tools/avrdude/*/bin/avrdude'))
    if candidates:
        return candidates[0]
    which_system = subprocess.run(['which', 'avrdude'], capture_output=True, text=True)
    if which_system.returncode == 0:
        return which_system.stdout.strip()
    return None


def probe_baud(port, baud, duration=2.5):
    """Listen for broadcast data, and send probe queries."""
    print(f"[*] Testing {baud} baud (listening for {duration}s)...")
    try:
        ser = serial.Serial(port, baudrate=baud, timeout=0.2)
    except Exception as e:
        print(f"    [-] Could not open at {baud}: {e}")
        return []

    # Reset trigger: toggle DTR to restart ATmega328P into setup()
    ser.dtr = False
    time.sleep(0.1)
    ser.dtr = True
    time.sleep(0.5)

    captured = []
    start = time.time()
    
    # Phase A: Listen for passive broadcast
    while time.time() - start < duration:
        if ser.in_waiting > 0:
            raw = ser.readline()
            text = raw.decode('utf-8', errors='replace').strip()
            if text:
                print(f"    << [BROADCAST @ {baud}]: {text}")
                captured.append(text)

    # Phase B: Active interrogation probes
    for cmd in PROBE_COMMANDS:
        try:
            ser.write(cmd.encode('utf-8'))
            time.sleep(0.15)
            if ser.in_waiting > 0:
                raw = ser.read(ser.in_waiting)
                text = raw.decode('utf-8', errors='replace').strip()
                if text:
                    print(f"    << [RESPONSE to '{cmd.strip()}']: {text}")
                    captured.append(f"CMD({cmd.strip()}) -> {text}")
        except Exception:
            pass

    ser.close()
    return captured


def dump_flash_strings(port):
    """Dump Arduino flash ROM with avrdude and inspect compiled strings."""
    avrdude_bin = find_avrdude()
    if not avrdude_bin:
        print("[-] avrdude not found. Skipping ROM flash dump.")
        return

    avrdude_conf = os.path.join(os.path.dirname(os.path.dirname(avrdude_bin)), 'etc', 'avrdude.conf')
    if not os.path.exists(avrdude_conf):
        avrdude_conf = '/etc/avrdude.conf'

    dump_file = '/home/mphatic/Desktop/gnresearch/egrossa1/firmware_dump.hex'
    print(f"\n[*] Attempting to dump ATmega328P flash memory via {avrdude_bin}...")

    cmd = [
        avrdude_bin,
        '-C', avrdude_conf,
        '-p', 'm328p',
        '-c', 'arduino',
        '-P', port,
        '-b', '115200',
        '-U', f'flash:r:{dump_file}:i'
    ]

    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
        if res.returncode == 0 and os.path.exists(dump_file):
            print(f"[OK] Flash ROM dumped successfully to {dump_file} ({os.path.getsize(dump_file)} bytes)!")
            print("[*] Extracting embedded strings and component signatures...")
            strings_res = subprocess.run(['strings', dump_file], capture_output=True, text=True)
            if strings_res.stdout:
                lines = [line.strip() for line in strings_res.stdout.splitlines() if len(line.strip()) > 3]
                print(f"[+] Found {len(lines)} candidate strings in firmware:")
                for l in lines[:30]:
                    print(f"    * {l}")
        else:
            print(f"[-] avrdude flash read failed or timed out: {res.stderr[:200]}")
    except Exception as e:
        print(f"[-] Error dumping flash: {e}")


def main():
    print("==================================================")
    print("      egrossa1 - Droid Hardware & Code Inspector  ")
    print("==================================================")

    ports = list(serial.tools.list_ports.comports())
    usb_ports = [p.device for p in ports if 'ttyACM' in p.device or 'ttyUSB' in p.device]
    target_port = usb_ports[0] if usb_ports else PORT

    print(f"Target Port: {target_port}")
    accessible, reason = check_port_accessible(target_port)
    if not accessible:
        print(f"\n[!] ERROR: Cannot access {target_port} ({reason})")
        print("    Run this in your terminal to unlock the port:")
        print(f"    sudo chmod 666 {target_port}")
        print("    Then re-run this inspector.")
        sys.exit(1)

    print(f"[OK] Port {target_port} is read/write accessible!\n")

    # Step 1: Scan baud rates & listen for active communications
    total_findings = []
    for b in BAUDS:
        out = probe_baud(target_port, b)
        if out:
            total_findings.extend(out)
            print(f"===> Captured {len(out)} messages on {b} baud!\n")

    if total_findings:
        print("\n==================================================")
        print("              INSPECTION FINDINGS                 ")
        print("==================================================")
        for item in total_findings:
            print(f" - {item}")
    else:
        print("\n[*] No plain ASCII text was broadcasted on standard baud rates.")
        print("    The board might be running silent code or awaiting specific binary packets.")

    # Step 2: Try reading flash memory directly
    dump_flash_strings(target_port)


if __name__ == '__main__':
    main()

