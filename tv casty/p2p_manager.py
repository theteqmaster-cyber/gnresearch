#!/usr/bin/env python3
"""TV Casty — NetworkManager Wi-Fi Direct (P2P / WFD) Discovery & Connection Manager."""

import time
import uuid
import dbus


# Standard Miracast WFD Source IE:
# 00      = Subelement ID 0 (WFD Device Information)
# 0006    = Length (6 bytes)
# 0010    = WFD Device Info (0x0000 Source | 0x0010 Available for WFD Session)
# 1c44    = Control Port 7236
# 0032    = Max Throughput 50 Mbps
DEFAULT_WFD_SOURCE_IE = bytes.fromhex("00000600101c440032")


class WifiP2PManager:
    def __init__(self, on_log=None):
        self.on_log = on_log or (lambda msg: print(f"[P2P] {msg}", flush=True))
        self.bus = dbus.SystemBus()
        self.nm_obj = self.bus.get_object("org.freedesktop.NetworkManager", "/org/freedesktop/NetworkManager")
        self.nm = dbus.Interface(self.nm_obj, "org.freedesktop.NetworkManager")
        self.p2p_dev_path = self._find_p2p_device()
        self.active_conn_path = None

    def _find_p2p_device(self) -> str:
        for dev_path in self.nm.GetDevices():
            dev = self.bus.get_object("org.freedesktop.NetworkManager", dev_path)
            props = dbus.Interface(dev, "org.freedesktop.DBus.Properties")
            if int(props.Get("org.freedesktop.NetworkManager.Device", "DeviceType")) == 30:
                iface = str(props.Get("org.freedesktop.NetworkManager.Device", "Interface"))
                self.on_log(f"Using Wi-Fi P2P device: {iface}")
                return str(dev_path)
        raise RuntimeError("No Wi-Fi Direct (wifi-p2p) device found in NetworkManager.")

    def scan_peers(self, timeout_sec: float = 8.0, stop_when_mac: str | None = None) -> list[dict]:
        """Scan for Wi-Fi Direct / Miracast peers."""
        dev_obj = self.bus.get_object("org.freedesktop.NetworkManager", self.p2p_dev_path)
        p2p = dbus.Interface(dev_obj, "org.freedesktop.NetworkManager.Device.WifiP2P")
        props = dbus.Interface(dev_obj, "org.freedesktop.DBus.Properties")

        try:
            p2p.StartFind(dbus.Dictionary({"timeout": dbus.Int32(int(timeout_sec) + 4)}, signature="sv"))
        except dbus.DBusException as e:
            self.on_log(f"StartFind notice: {e}")

        target_mac = stop_when_mac.upper() if stop_when_mac else None
        found: dict[str, dict] = {}
        t_end = time.time() + timeout_sec

        while time.time() < t_end:
            peer_paths = props.Get("org.freedesktop.NetworkManager.Device.WifiP2P", "Peers")
            for pp in peer_paths:
                p_obj = self.bus.get_object("org.freedesktop.NetworkManager", pp)
                pp_props = dbus.Interface(p_obj, "org.freedesktop.DBus.Properties")
                try:
                    all_p = pp_props.GetAll("org.freedesktop.NetworkManager.WifiP2PPeer")
                except dbus.DBusException:
                    continue
                mac = str(all_p.get("HwAddress", "")).upper()
                wfd_hex = bytes(all_p.get("WfdIEs", [])).hex()
                info = {
                    "path": str(pp),
                    "name": str(all_p.get("Name", "")),
                    "mac": mac,
                    "manufacturer": str(all_p.get("Manufacturer", "")),
                    "strength": int(all_p.get("Strength", 0)),
                    "wfd_ies": wfd_hex,
                    "is_miracast": len(wfd_hex) >= 12,
                }
                found[mac] = info
                if target_mac and mac == target_mac:
                    self.on_log(f"Target peer found immediately: {info['name']!r} ({mac}, signal {info['strength']}%)")
                    return list(found.values())
            time.sleep(0.5)

        return list(found.values())

    def stop_scan(self):
        try:
            dev_obj = self.bus.get_object("org.freedesktop.NetworkManager", self.p2p_dev_path)
            p2p = dbus.Interface(dev_obj, "org.freedesktop.NetworkManager.Device.WifiP2P")
            p2p.StopFind()
        except Exception:
            pass

    def connect_peer(self, peer_info: dict, wait_timeout: float = 45.0) -> str:
        """
        Send Wi-Fi Direct WFD invitation to peer (triggers TV 'Allow' popup).
        Waits until P2P link activates and returns the local IPv4 address.
        """
        self.disconnect()

        mac = peer_info["mac"]
        peer_path = peer_info["path"]
        conn_dict = dbus.Dictionary(
            {
                "connection": dbus.Dictionary(
                    {
                        "type": dbus.String("wifi-p2p"),
                        "id": dbus.String("tv-casty-p2p"),
                        "uuid": dbus.String(str(uuid.uuid4())),
                        "autoconnect": dbus.Boolean(False),
                    },
                    signature="sv",
                ),
                "wifi-p2p": dbus.Dictionary(
                    {
                        "peer": dbus.String(mac),
                        "wfd-ies": dbus.ByteArray(DEFAULT_WFD_SOURCE_IE),
                    },
                    signature="sv",
                ),
                "ipv4": dbus.Dictionary(
                    {
                        "method": dbus.String("auto"),
                        "never-default": dbus.Boolean(True),
                    },
                    signature="sv",
                ),
                "ipv6": dbus.Dictionary(
                    {"method": dbus.String("disabled")},
                    signature="sv",
                ),
            },
            signature="sa{sv}",
        )

        options = dbus.Dictionary({"persist": dbus.String("volatile")}, signature="sv")
        self.on_log(f"Sending Wi-Fi Direct WFD invite to {peer_info['name']!r} ({mac})...")
        self.on_log(">>> CHECK YOUR SAMSUNG TV AND PRESS 'ALLOW' ON THE POPUP! <<<")

        _, active_path, _ = self.nm.AddAndActivateConnection2(
            conn_dict,
            dbus.ObjectPath(self.p2p_dev_path),
            dbus.ObjectPath(peer_path),
            options,
        )
        self.active_conn_path = str(active_path)

        # Wait for ActiveConnection to reach State == 2 (ACTIVATED)
        t_end = time.time() + wait_timeout
        last_state = -1
        while time.time() < t_end:
            try:
                ac_obj = self.bus.get_object("org.freedesktop.NetworkManager", self.active_conn_path)
                ac_props = dbus.Interface(ac_obj, "org.freedesktop.DBus.Properties")
                state = int(ac_props.Get("org.freedesktop.NetworkManager.Connection.Active", "State"))
            except dbus.DBusException:
                raise RuntimeError("P2P connection closed/rejected before activating.")

            if state != last_state:
                state_names = {0: "UNKNOWN", 1: "ACTIVATING (waiting for TV Allow...)", 2: "ACTIVATED", 3: "DEACTIVATING", 4: "DEACTIVATED"}
                self.on_log(f"P2P Link State: {state_names.get(state, state)}")
                last_state = state

            if state == 2:
                # Fetch assigned local IPv4 & gateway (TV IP) on the P2P interface
                ip4_path = str(ac_props.Get("org.freedesktop.NetworkManager.Connection.Active", "Ip4Config"))
                local_ip, gw_ip = self._get_ip4_details(ip4_path)
                self.on_log(f"Wi-Fi Direct link UP! Local P2P IP = {local_ip} (TV Gateway = {gw_ip or 'none'})")
                return local_ip
            if state in (3, 4):
                raise RuntimeError("P2P connection deactivated (TV may have timed out or denied).")
            time.sleep(0.4)

        self.disconnect()
        raise TimeoutError(f"Timed out after {wait_timeout}s waiting for TV to accept P2P link.")

    def _get_ip4_details(self, ip4_config_path: str) -> tuple[str, str]:
        if not ip4_config_path or ip4_config_path == "/":
            return "", ""
        try:
            obj = self.bus.get_object("org.freedesktop.NetworkManager", ip4_config_path)
            props = dbus.Interface(obj, "org.freedesktop.DBus.Properties")
            addr_data = props.Get("org.freedesktop.NetworkManager.IP4Config", "AddressData")
            gw = str(props.Get("org.freedesktop.NetworkManager.IP4Config", "Gateway"))
            ip = str(addr_data[0]["address"]) if addr_data else ""
            return ip, gw
        except Exception:
            return "", ""

    def disconnect(self):
        if self.active_conn_path:
            try:
                self.nm.DeactivateConnection(dbus.ObjectPath(self.active_conn_path))
                self.on_log("Deactivated Wi-Fi Direct P2P link.")
            except Exception:
                pass
            self.active_conn_path = None
        # Also clean up any leftover tv-casty-p2p active connections
        try:
            nm_props = dbus.Interface(self.nm_obj, "org.freedesktop.DBus.Properties")
            for ac in nm_props.Get("org.freedesktop.NetworkManager", "ActiveConnections"):
                ac_obj = self.bus.get_object("org.freedesktop.NetworkManager", ac)
                ac_props = dbus.Interface(ac_obj, "org.freedesktop.DBus.Properties")
                cid = str(ac_props.Get("org.freedesktop.NetworkManager.Connection.Active", "Id"))
                if cid == "tv-casty-p2p":
                    self.nm.DeactivateConnection(ac)
        except Exception:
            pass

