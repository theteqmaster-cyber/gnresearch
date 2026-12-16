#!/usr/bin/env python3
"""
egrossa1 - USB Serial Scanner & Telemetry Probe
Discovers connected Arduino/serial devices and listens for incoming telemetry.
"""

import sys
import time
import glob
import os

try:
    import serial
    import serial.tools.list_ports
except ImportError:
    print("[!] pyserial is not installed. Run:")
    print("    source egrossa1/.venv/bin/activate && pip install pyserial")
    sys.exit(1)


def check_port_permissions(device_path):
    """Check if current process has read & write permissions to device."""
    readable = os.access(device_path, os.R_OK)
    writable = os.access(device_path, os.W_OK)
    return readable and writable


def scan_ports():
    print("==================================================")
    print("        egrossa1 - Hardware USB Serial Scanner    ")
    print("==================================================")
    ports = list(serial.tools.list_ports.comports())
    
    if not ports:
        print("[-] No serial devices found by pyserial.")
        # Fallback check direct /dev paths
        raw_ports = glob.glob('/dev/ttyACM*') + glob.glob('/dev/ttyUSB*')
        if raw_ports:
            print(f"[!] Found raw device paths in /dev: {raw_ports}")
        return []

    # Filter ports: prioritize USB serial devices (ttyACM*, ttyUSB*, or devices with VID)
    usb_ports = [p for p in ports if 'ttyACM' in p.device or 'ttyUSB' in p.device or p.vid is not None]
    if usb_ports:
        target_ports = usb_ports
    else:
        target_ports = ports

    print(f"[+] Found {len(target_ports)} active/USB serial port(s):")
    detected = []
    for p in target_ports:
        print(f"  * Port:        {p.device}")
        print(f"    Description: {p.description}")
        print(f"    Hardware ID: {p.hwid}")
        print(f"    VID:PID:     {hex(p.vid) if p.vid else 'None'}:{hex(p.pid) if p.pid else 'None'}")
        print(f"    Manufacturer:{p.manufacturer}")
        print(f"    Product:     {p.product}")
        print(f"    Serial:      {p.serial_number}")
        
        has_perm = check_port_permissions(p.device)
        print(f"    Permissions: {'[OK] Read/Write' if has_perm else '[FAIL] Permission Denied (need dialout group)'}")
        print("-" * 50)
        detected.append((p.device, has_perm))
        
    return detected


def listen_baud(device, baud, timeout=2.5):
    """Attempt to open and read from device at given baud rate."""
    print(f"[*] Probing {device} @ {baud} baud (listening for {timeout}s)...")
    try:
        ser = serial.Serial(device, baudrate=baud, timeout=0.5)
        # Give Arduino 1.5s in case DTR triggered reboot
        time.sleep(1.2)
        start_time = time.time()
        received = []
        while (time.time() - start_time) < timeout:
            if ser.in_waiting > 0:
                line = ser.readline().decode('utf-8', errors='replace').strip()
                if line:
                    received.append(line)
                    print(f"    << [{baud}] {line}")
        ser.close()
        return received
    except serial.SerialException as e:
        print(f"    [-] Could not open {device} at {baud} baud: {e}")
        return None


def main():
    detected = scan_ports()
    if not detected:
        print("\n[!] Please verify that the Arduino USB cable is plugged into your PC.")
        return

    target_port, has_perm = detected[0]
    if not has_perm:
        print(f"\n[!] PERMISSION ERROR on {target_port}:")
        print(f"    Your user does not currently have read/write access to {target_port}.")
        print("    Fix this by running:")
        print("    sudo chmod 666 /dev/ttyACM* /dev/ttyUSB*")
        print("    or run: ./egrossa1/setup_permissions.sh")
        return

    print(f"\n[+] Probing communication on {target_port} across standard baud rates...")
    common_bauds = [115200, 9600, 57600, 38400]
    found_traffic = False

    for b in common_bauds:
        msgs = listen_baud(target_port, b, timeout=2.0)
        if msgs:
            found_traffic = True
            print(f"    ==> ACTIVE TRAFFIC DETECTED at {b} baud ({len(msgs)} messages received)!\n")

    if not found_traffic:
        print("\n[*] Port opened successfully, but no periodic serial text was heard.")
        print("    This is normal if the Uno is currently blank, running default bootloader,")
        print("    or has a sketch that only listens for input rather than broadcasting.")
        print("    Next step: Flash 'firmware/motor_controller_uno.ino' onto the board!")


if __name__ == '__main__':
    main()
