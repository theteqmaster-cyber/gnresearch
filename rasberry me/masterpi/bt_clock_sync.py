#!/usr/bin/env python3
"""
BT3401 Bluetooth Clock Auto-Sync Service (Bluetooth MAP 0x1132 MSETime Responder)
Registers a minimal OBEX Message Access Server (MAS, UUID 0x1132) via BlueZ D-Bus.
When the BT3401 speaker connects, it queries x-bt/MAP-convo-listing; replying with
ConnectionId (0xCB) + Application Parameters Tag 0x19 (MSETime) snaps its LED clock
to the Raspberry Pi's NTP-synchronized local time automatically.
"""

import datetime
import json
import os
import socket
import struct
import threading
import time
import dbus
import dbus.mainloop.glib
import dbus.service
from gi.repository import GLib

MAP_MAS_UUID = "00001132-0000-1000-8000-00805f9b34fb"
MAP_TARGET_BYTES = bytes.fromhex("bb582b40420c11dbb0de0800200c9a66")
RFCOMM_CHANNEL = 12
STATE_FILE = "/tmp/bt_clock_last_sync.json"

SDP_RECORD = f"""<?xml version="1.0" encoding="UTF-8" ?>
<record>
  <attribute id="0x0001"><sequence><uuid value="0x1132"/></sequence></attribute>
  <attribute id="0x0004"><sequence>
    <sequence><uuid value="0x0100"/></sequence>
    <sequence><uuid value="0x0003"/><uint8 value="0x{RFCOMM_CHANNEL:02x}"/></sequence>
    <sequence><uuid value="0x0008"/></sequence>
  </sequence></attribute>
  <attribute id="0x0005"><sequence><uuid value="0x1002"/></sequence></attribute>
  <attribute id="0x0009"><sequence><sequence><uuid value="0x1134"/><uint16 value="0x0104"/></sequence></sequence></attribute>
  <attribute id="0x0100"><text value="MAP MAS-TimeSync"/></attribute>
  <attribute id="0x0315"><uint8 value="0x00"/></attribute>
  <attribute id="0x0316"><uint8 value="0x0f"/></attribute>
  <attribute id="0x0317"><uint32 value="0x000000ff"/></attribute>
</record>
"""


def obex_pkt(opcode: int, body: bytes = b"") -> bytes:
    return struct.pack(">BH", opcode, 3 + len(body)) + body


def obex_hdr(hdr_id: int, data: bytes) -> bytes:
    return struct.pack(">BH", hdr_id, 3 + len(data)) + data


def save_sync_state(device_path: str, mse_time: str):
    try:
        payload = {
            "synced": True,
            "device": device_path,
            "mse_time": mse_time,
            "local_time": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "timestamp": int(time.time()),
        }
        tmp = f"{STATE_FILE}.{os.getpid()}.tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(payload, f)
            f.flush()
            os.fsync(f.fileno())
        os.chmod(tmp, 0o644)
        os.replace(tmp, STATE_FILE)
    except Exception:
        pass


def handle_client(fd: int, dev_path: str):
    sock = socket.fromfd(fd, socket.AF_BLUETOOTH, socket.SOCK_STREAM, socket.BTPROTO_RFCOMM)
    os.close(fd)
    sock.settimeout(12.0)
    print(f"[BT-CLOCK] Client connected: {dev_path}", flush=True)
    try:
        while True:
            hdr = b""
            while len(hdr) < 3:
                chunk = sock.recv(3 - len(hdr))
                if not chunk:
                    return
                hdr += chunk
            op, plen = struct.unpack(">BH", hdr)
            rem = max(0, plen - 3)
            pl = b""
            while len(pl) < rem:
                chunk = sock.recv(rem - len(pl))
                if not chunk:
                    break
                pl += chunk

            if op == 0x80:  # OBEX CONNECT
                body = (
                    struct.pack(">BBH", 0x14, 0x00, 0x0258)
                    + struct.pack(">BI", 0xCB, 1)
                    + obex_hdr(0x4A, MAP_TARGET_BYTES)
                )
                sock.sendall(obex_pkt(0xA0, body))
                print("[BT-CLOCK] OBEX CONNECT OK", flush=True)

            elif op in (0x83, 0x03):  # OBEX GET (x-bt/MAP-convo-listing)
                now = datetime.datetime.now().astimezone()
                mse = now.strftime("%Y%m%dT%H%M%S%z").encode("ascii")
                app_params = bytes([0x19, len(mse)]) + mse
                body = (
                    struct.pack(">BI", 0xCB, 1)
                    + obex_hdr(0x4C, app_params)
                    + obex_hdr(0x49, b"")
                )
                sock.sendall(obex_pkt(0xA0, body))
                save_sync_state(dev_path, mse.decode("ascii"))
                print(f"[BT-CLOCK] Synced clock -> MSETime={mse.decode('ascii')}", flush=True)

            elif op == 0x81:  # OBEX DISCONNECT
                sock.sendall(obex_pkt(0xA0))
                return
            else:
                sock.sendall(obex_pkt(0xA0))
    except socket.timeout:
        print("[BT-CLOCK] Session idle complete.", flush=True)
    except Exception as exc:
        print(f"[BT-CLOCK] Session closed: {exc}", flush=True)
    finally:
        try:
            sock.close()
        except Exception:
            pass


class MapClockProfile(dbus.service.Object):
    @dbus.service.method("org.bluez.Profile1", in_signature="", out_signature="")
    def Release(self):
        print("[BT-CLOCK] Profile released.", flush=True)

    @dbus.service.method("org.bluez.Profile1", in_signature="oha{sv}", out_signature="")
    def NewConnection(self, path, fd, properties):
        raw_fd = fd.take()
        threading.Thread(target=handle_client, args=(raw_fd, str(path)), daemon=True).start()

    @dbus.service.method("org.bluez.Profile1", in_signature="o", out_signature="")
    def RequestDisconnection(self, path):
        print(f"[BT-CLOCK] RequestDisconnection: {path}", flush=True)


def main():
    dbus.mainloop.glib.DBusGMainLoop(set_as_default=True)
    # Wait briefly for bluetoothd after boot
    for _ in range(15):
        try:
            bus = dbus.SystemBus()
            mgr = dbus.Interface(bus.get_object("org.bluez", "/org/bluez"), "org.bluez.ProfileManager1")
            break
        except Exception:
            time.sleep(1.0)
    else:
        raise RuntimeError("BlueZ D-Bus service unavailable")

    profile = MapClockProfile(bus, "/org/masterpi/map_timesync")
    mgr.RegisterProfile(
        "/org/masterpi/map_timesync",
        MAP_MAS_UUID,
        {
            "Name": "MAP MAS-TimeSync",
            "Role": "server",
            "Channel": dbus.UInt16(RFCOMM_CHANNEL),
            "AutoConnect": True,
            "ServiceRecord": SDP_RECORD,
        },
    )
    print(f"[BT-CLOCK] Active on MAP 0x1132 (RFCOMM ch {RFCOMM_CHANNEL}).", flush=True)
    GLib.MainLoop().run()


if __name__ == "__main__":
    main()

