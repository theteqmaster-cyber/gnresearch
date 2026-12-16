#!/usr/bin/env python3
"""Phase 1 Discovery Probe: Wi-Fi Direct (Miracast) Peers + LAN SSDP Samsung TV Check."""

import json
import socket
import subprocess
import sys
import time
import urllib.request
import dbus


def inspect_warp_table():
    print("=== WARP ROUTING TABLE 65743 ===")
    res = subprocess.run(["ip", "route", "show", "table", "65743"], capture_output=True, text=True)
    print(res.stdout.strip() or "(empty)")


def scan_wifi_p2p(timeout_sec=8):
    print("\n=== WI-FI DIRECT (P2P / MIRACAST) PEER SCAN ===")
    bus = dbus.SystemBus()
    nm = bus.get_object("org.freedesktop.NetworkManager", "/org/freedesktop/NetworkManager")
    nm_iface = dbus.Interface(nm, "org.freedesktop.NetworkManager")

    p2p_path = None
    for dev_path in nm_iface.GetDevices():
        dev = bus.get_object("org.freedesktop.NetworkManager", dev_path)
        props = dbus.Interface(dev, "org.freedesktop.DBus.Properties")
        dtype = int(props.Get("org.freedesktop.NetworkManager.Device", "DeviceType"))
        iface = str(props.Get("org.freedesktop.NetworkManager.Device", "Interface"))
        if dtype == 30:  # NM_DEVICE_TYPE_WIFI_P2P
            p2p_path = dev_path
            print(f"Found Wi-Fi P2P device: {iface} ({dev_path})")
            break

    if not p2p_path:
        print("ERROR: No NM Wi-Fi P2P device found!")
        return []

    p2p_obj = bus.get_object("org.freedesktop.NetworkManager", p2p_path)
    p2p_iface = dbus.Interface(p2p_obj, "org.freedesktop.NetworkManager.Device.WifiP2P")
    p2p_props = dbus.Interface(p2p_obj, "org.freedesktop.DBus.Properties")

    print(f"Starting P2P StartFind for {timeout_sec}s...")
    try:
        p2p_iface.StartFind(dbus.Dictionary({"timeout": dbus.Int32(timeout_sec + 2)}, signature="sv"))
    except dbus.DBusException as e:
        print(f"StartFind warning: {e}")

    peers_found = {}
    t_end = time.time() + timeout_sec
    while time.time() < t_end:
        peer_paths = p2p_props.Get("org.freedesktop.NetworkManager.Device.WifiP2P", "Peers")
        for pp in peer_paths:
            if str(pp) in peers_found:
                continue
            p_obj = bus.get_object("org.freedesktop.NetworkManager", pp)
            pp_props = dbus.Interface(p_obj, "org.freedesktop.DBus.Properties")
            all_p = pp_props.GetAll("org.freedesktop.NetworkManager.WifiP2PPeer")
            wfd_bytes = bytes(all_p.get("WfdIEs", []))
            info = {
                "path": str(pp),
                "name": str(all_p.get("Name", "")),
                "hw_address": str(all_p.get("HwAddress", "")),
                "manufacturer": str(all_p.get("Manufacturer", "")),
                "model": str(all_p.get("Model", "")),
                "strength": int(all_p.get("Strength", 0)),
                "flags": int(all_p.get("Flags", 0)),
                "wfd_ies_hex": wfd_bytes.hex(),
            }
            peers_found[str(pp)] = info
            print(f"  [PEER] Name={info['name']!r} MAC={info['hw_address']} "
                  f"Strength={info['strength']}% WFD_IEs={info['wfd_ies_hex'] or '(none)'} "
                  f"Mfg={info['manufacturer']!r} Model={info['model']!r}")
        time.sleep(0.75)

    try:
        p2p_iface.StopFind()
    except dbus.DBusException:
        pass

    if not peers_found:
        print("  No Wi-Fi P2P peers discovered during scan window.")
    return list(peers_found.values())


def scan_lan_ssdp(timeout_sec=3.0):
    print("\n=== LAN SSDP / SAMSUNG TV DISCOVERY (192.168.0.10) ===")
    msg = (
        "M-SEARCH * HTTP/1.1\r\n"
        "HOST: 239.255.255.250:1900\r\n"
        "MAN: \"ssdp:discover\"\r\n"
        "MX: 2\r\n"
        "ST: ssdp:all\r\n\r\n"
    ).encode("utf-8")

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_IF, socket.inet_aton("192.168.0.10"))
    sock.bind(("192.168.0.10", 0))
    sock.settimeout(0.5)
    sock.sendto(msg, ("239.255.255.250", 1900))

    seen = {}
    t_end = time.time() + timeout_sec
    while time.time() < t_end:
        try:
            data, addr = sock.recvfrom(4096)
        except socket.timeout:
            continue
        text = data.decode("utf-8", errors="ignore")
        ip = addr[0]
        if ip not in seen:
            seen[ip] = []
        for line in text.splitlines():
            if line.lower().startswith(("server:", "location:", "st:")):
                if line.strip() not in seen[ip]:
                    seen[ip].append(line.strip())
    sock.close()

    for ip, lines in seen.items():
        print(f"  [LAN {ip}]")
        for l in lines[:6]:
            print(f"    {l}")
        # Check Samsung REST info endpoint (read-only) if Samsung mentioned or on LAN
        if any("samsung" in l.lower() or "tizen" in l.lower() or "dial" in l.lower() for l in lines):
            for port in (8001, 8002):
                try:
                    scheme = "https" if port == 8002 else "http"
                    if scheme == "http":
                        with urllib.request.urlopen(f"http://{ip}:8001/api/v2/", timeout=1.5) as resp:
                            body = json.loads(resp.read().decode("utf-8", errors="ignore"))
                            dev = body.get("device", {})
                            print(f"    [SAMSUNG API :8001] Model={dev.get('modelName')} Name={dev.get('name')} OS={dev.get('OS')} Power={dev.get('PowerState')} WiFiMAC={dev.get('wifiMac')}")
                except Exception:
                    pass
    if not seen:
        print("  No SSDP responses received on 192.168.0.10.")


if __name__ == "__main__":
    inspect_warp_table()
    scan_wifi_p2p(timeout_sec=8)
    scan_lan_ssdp(timeout_sec=3.0)

