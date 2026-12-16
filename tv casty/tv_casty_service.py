#!/usr/bin/env python3
"""TV Casty — Unified Session Controller (P2P + RTSP + Intel VA-API + Virtual Extended Display)."""

import asyncio
import json
import os
import threading
import time
from pathlib import Path

from display_manager import VirtualDisplayManager
from gst_streamer import MiracastStreamer
from p2p_manager import WifiP2PManager
from wfd_rtsp import MiracastRTSPServer

CONFIG_PATH = Path(__file__).resolve().parent / "config.json"

DEFAULT_CONFIG = {
    "tv_name": "[TV] SmartTv",
    "tv_mac": "F2:70:4F:86:5C:E0",
    "display_mode": "extend",   # "extend" or "mirror"
    "extend_side": "right",     # "right" or "left"
    "preset": "720p60",         # "720p60", "1080p30", "720p30"
    "audio_enabled": True,
}


class ProcessStatsReader:
    """Zero-dependency Linux /proc/self CPU% and RSS MB meter."""

    def __init__(self):
        self._clk_tck = os.sysconf(os.sysconf_names["SC_CLK_TCK"])
        self._last_proc_ticks = self._read_proc_ticks()
        self._last_wall = time.monotonic()

    def _read_proc_ticks(self) -> int:
        try:
            parts = Path("/proc/self/stat").read_text().split(")")[-1].split()
            return int(parts[11]) + int(parts[12])  # utime + stime
        except Exception:
            return 0

    def sample(self) -> tuple[float, float]:
        now = time.monotonic()
        ticks = self._read_proc_ticks()
        dt = now - self._last_wall
        if dt < 0.5:
            cpu_pct = 0.0
        else:
            cpu_pct = ((ticks - self._last_proc_ticks) / self._clk_tck) / dt * 100.0
            self._last_proc_ticks = ticks
            self._last_wall = now

        ram_mb = 0.0
        try:
            for line in Path("/proc/self/status").read_text().splitlines():
                if line.startswith("VmRSS:"):
                    ram_mb = int(line.split()[1]) / 1024.0
                    break
        except Exception:
            pass
        return max(0.0, cpu_pct), ram_mb


class TVCastyService:
    """Thread-safe controller bridging the Miracast engine to the PyQt6 GUI."""

    def __init__(self, on_state=None, on_log=None, on_peers=None):
        self.on_state_cb = on_state or (lambda st, detail: None)
        self.on_log_cb = on_log or (lambda line: None)
        self.on_peers_cb = on_peers or (lambda peers: None)

        self.config = self._load_config()
        self._lock = threading.RLock()
        self._proc_stats = ProcessStatsReader()

        self.display_mgr = VirtualDisplayManager(on_log=self._log)
        self.p2p: WifiP2PManager | None = None
        self.rtsp: MiracastRTSPServer | None = None
        self.streamer: MiracastStreamer | None = None

        self.state = "OFFLINE"
        self.state_detail = "Ready to connect"
        self.local_ip = ""
        self.tv_ip = ""
        self.signal_pct = 0
        self.negotiated: dict | None = None
        self.connected_since = 0.0
        self._session_token = 0

        # Background asyncio event loop thread
        self._loop = asyncio.new_event_loop()
        self._loop_thread = threading.Thread(target=self._run_loop, daemon=True)
        self._loop_thread.start()
        self._connect_future = None

    def _run_loop(self):
        asyncio.set_event_loop(self._loop)
        self._loop.run_forever()

    def _load_config(self) -> dict:
        cfg = dict(DEFAULT_CONFIG)
        try:
            if CONFIG_PATH.exists():
                cfg.update(json.loads(CONFIG_PATH.read_text()))
        except Exception:
            pass
        return cfg

    def save_config(self):
        try:
            CONFIG_PATH.write_text(json.dumps(self.config, indent=2))
        except Exception:
            pass

    def _log(self, msg: str):
        ts = time.strftime("%H:%M:%S")
        self.on_log_cb(f"[{ts}] {msg}")

    def _set_state(self, state: str, detail: str = ""):
        with self._lock:
            self.state = state
            self.state_detail = detail
        self.on_state_cb(state, detail)

    def _ensure_p2p(self) -> WifiP2PManager:
        if self.p2p is None:
            self.p2p = WifiP2PManager(on_log=self._log)
        return self.p2p

    # --- Public Controls called by GUI ---

    def scan_tvs(self):
        """Run a background Wi-Fi Direct peer scan."""
        asyncio.run_coroutine_threadsafe(self._async_scan(), self._loop)

    async def _async_scan(self):
        try:
            if self.state == "OFFLINE":
                self._set_state("SCANNING", "Scanning Wi-Fi Direct for TVs...")
            p2p = self._ensure_p2p()
            peers = await asyncio.to_thread(p2p.scan_peers, 6.0, None)
            await asyncio.to_thread(p2p.stop_scan)
            self.on_peers_cb(peers)
            self._log(f"Scan complete: found {len(peers)} Wi-Fi Direct peer(s).")
            if self.state == "SCANNING":
                self._set_state("OFFLINE", f"Found {len(peers)} TV(s) — ready to connect")
        except Exception as e:
            self._log(f"Scan error: {e}")
            if self.state == "SCANNING":
                self._set_state("OFFLINE", "Ready to connect")

    def connect(self, tv_mac: str | None = None, tv_name: str | None = None):
        """Start full Wi-Fi Direct + RTSP + Hardware VA-API Cast session."""
        with self._lock:
            if self.state not in ("OFFLINE", "ERROR"):
                return
            if tv_mac:
                self.config["tv_mac"] = tv_mac.upper()
            if tv_name:
                self.config["tv_name"] = tv_name
            self.save_config()
            self._session_token += 1
            tok = self._session_token

        self._connect_future = asyncio.run_coroutine_threadsafe(self._async_connect(tok), self._loop)

    def disconnect(self):
        """Cleanly stop stream, turn off virtual 2nd monitor, close RTSP & P2P."""
        with self._lock:
            self._session_token += 1
        asyncio.run_coroutine_threadsafe(self._async_disconnect(reason="Disconnected by user"), self._loop)

    def set_display_mode(self, mode: str, side: str | None = None):
        """Switch between 'extend' and 'mirror' (and right/left side) — live without dropping TV!"""
        with self._lock:
            self.config["display_mode"] = mode
            if side in ("right", "left"):
                self.config["extend_side"] = side
            self.save_config()
            is_streaming = self.state in ("LIVE", "STALLED") and self.negotiated is not None

        if is_streaming:
            asyncio.run_coroutine_threadsafe(self._async_apply_live_stream_config(), self._loop)

    def set_audio_enabled(self, enabled: bool):
        """Toggle TV audio live without disconnecting the TV."""
        with self._lock:
            self.config["audio_enabled"] = bool(enabled)
            self.save_config()
            is_streaming = self.state in ("LIVE", "STALLED") and self.negotiated is not None

        if is_streaming:
            asyncio.run_coroutine_threadsafe(self._async_apply_live_stream_config(), self._loop)

    def set_preset(self, preset: str):
        """Update resolution/fps preset ('720p60', '1080p30', '720p30')."""
        with self._lock:
            self.config["preset"] = preset
            self.save_config()
        self._log(f"Quality preset set to {preset} (applies on connect).")

    def shutdown(self):
        """Synchronous safe teardown when quitting app."""
        try:
            fut = asyncio.run_coroutine_threadsafe(self._async_disconnect(reason="App closing"), self._loop)
            fut.result(timeout=4.0)
        except Exception:
            pass
        try:
            self.display_mgr.disable_virtual_display()
        except Exception:
            pass
        try:
            self._loop.call_soon_threadsafe(self._loop.stop)
        except Exception:
            pass

    # --- Internal Async Lifecycle ---

    def _start_or_swap_streamer(self):
        """Configure X11 display (Mirror or Extend HDMI-1) and start Intel VA-API GStreamer."""
        with self._lock:
            neg = dict(self.negotiated) if self.negotiated else None
            mode = self.config["display_mode"]
            side = self.config["extend_side"]
            audio_on = self.config["audio_enabled"]

        if not neg:
            return

        # Stop previous pipeline first
        if self.streamer:
            self.streamer.stop()
            self.streamer = None

        # Configure X11 Display Mode truthfully
        if mode == "extend":
            try:
                region = self.display_mgr.enable_virtual_display(
                    width=neg["width"],
                    height=neg["height"],
                    side=side,
                )
            except Exception as e:
                self._log(f"Extend monitor failed ({e}) — falling back to Mirror.")
                self.display_mgr.disable_virtual_display()
                region = self.display_mgr.get_primary_region()
        else:
            self.display_mgr.disable_virtual_display()
            region = self.display_mgr.get_primary_region()

        st = MiracastStreamer(
            dest_ip=neg["tv_ip"],
            dest_port=neg["rtp_port"],
            width=neg["width"],
            height=neg["height"],
            fps=neg["fps"],
            capture_region=region,
            enable_audio=(neg["audio_codec"] != "NONE"),
            mute_audio=(not audio_on),
            audio_codec=neg["audio_codec"],
            on_log=self._log,
        )
        self.streamer = st
        st.start()
        self.connected_since = self.connected_since or time.monotonic()
        mode_lbl = f"Extend ({side.title()})" if mode == "extend" else "Mirror (Direct)"
        self._set_state("LIVE", f"{mode_lbl} • {neg['width']}×{neg['height']}@{neg['fps']}fps")

    async def _async_apply_live_stream_config(self):
        self._log("Applying display/audio change live (keeping TV connected)...")
        try:
            await asyncio.to_thread(self._start_or_swap_streamer)
        except Exception as e:
            self._log(f"Live switch error: {e}")

    async def _async_connect(self, tok: int):
        target_mac = self.config["tv_mac"]
        preset = self.config["preset"]

        def is_cancelled() -> bool:
            return tok != self._session_token

        try:
            self._set_state("SCANNING", f"Finding {self.config['tv_name']}...")
            p2p = self._ensure_p2p()

            # Start RTSP listener BEFORE P2P connect
            if self.rtsp:
                await self.rtsp.stop()

            def on_start_stream(neg: dict):
                if is_cancelled():
                    return
                with self._lock:
                    self.negotiated = dict(neg)
                    self.tv_ip = neg["tv_ip"]
                self._start_or_swap_streamer()

            def on_stop_stream():
                if self.streamer:
                    self.streamer.stop()
                    self.streamer = None
                self.display_mgr.disable_virtual_display()
                with self._lock:
                    self.negotiated = None
                    self.connected_since = 0.0

            def on_idr():
                if self.streamer:
                    self.streamer.force_idr()

            def on_rtsp_state(st: str):
                if is_cancelled():
                    return
                if st == "HANDSHAKING":
                    self._set_state("HANDSHAKING", "Negotiating Miracast stream...")
                elif st == "DISCONNECTED":
                    # TV ended the session (e.g., user pressed Exit on TV remote)
                    if not is_cancelled():
                        self._log("TV ended Miracast session — cleaning up virtual monitor & P2P.")
                        asyncio.run_coroutine_threadsafe(
                            self._async_disconnect(reason="TV disconnected"), self._loop
                        )

            self.rtsp = MiracastRTSPServer(
                port=7236,
                preferred_preset=preset,
                enable_audio=True,  # Always negotiate AAC so live mute/unmute works seamlessly!
                on_start_stream=on_start_stream,
                on_stop_stream=on_stop_stream,
                on_idr_request=on_idr,
                on_state_change=on_rtsp_state,
                on_log=self._log,
            )
            await self.rtsp.start()

            peers = await asyncio.to_thread(p2p.scan_peers, 10.0, target_mac)
            if is_cancelled():
                return
            self.on_peers_cb(peers)

            chosen = None
            for p in peers:
                if p["mac"].upper() == target_mac.upper():
                    chosen = p
                    break
            if not chosen:
                m_peers = [p for p in peers if p["is_miracast"]]
                chosen = m_peers[0] if m_peers else (peers[0] if peers else None)

            if not chosen:
                raise RuntimeError("TV not found over Wi-Fi Direct. Make sure your Samsung TV is powered on.")

            with self._lock:
                self.signal_pct = chosen.get("strength", 0)
                self.config["tv_name"] = chosen["name"] or self.config["tv_name"]
                self.config["tv_mac"] = chosen["mac"]
                self.save_config()

            self._set_state("WAITING_ALLOW", f"Press 'Allow' on {chosen['name']}...")
            local_ip = await asyncio.to_thread(p2p.connect_peer, chosen, 45.0)
            if is_cancelled():
                await asyncio.to_thread(p2p.disconnect)
                return

            with self._lock:
                self.local_ip = local_ip

            if self.state == "WAITING_ALLOW":
                self._set_state("HANDSHAKING", f"P2P up ({local_ip}) — waiting for TV RTSP...")

        except Exception as e:
            if not is_cancelled():
                self._log(f"Connection error: {e}")
                await self._async_disconnect(reason=str(e), is_error=True)

    async def _async_disconnect(self, reason: str = "", is_error: bool = False):
        if self.streamer:
            try:
                self.streamer.stop()
            except Exception:
                pass
            self.streamer = None

        try:
            self.display_mgr.disable_virtual_display()
        except Exception:
            pass

        if self.rtsp:
            try:
                await self.rtsp.stop()
            except Exception:
                pass
            self.rtsp = None

        if self.p2p:
            try:
                await asyncio.to_thread(self.p2p.stop_scan)
                await asyncio.to_thread(self.p2p.disconnect)
            except Exception:
                pass

        with self._lock:
            self.local_ip = ""
            self.tv_ip = ""
            self.negotiated = None
            self.connected_since = 0.0

        if is_error:
            self._set_state("ERROR", reason)
        else:
            self._set_state("OFFLINE", reason or "Disconnected")

    # --- Live Honest Truth Snapshot (polled by GUI every 1s) ---

    def get_truth_snapshot(self) -> dict:
        with self._lock:
            st = self.state
            detail = self.state_detail
            neg = dict(self.negotiated) if self.negotiated else None
            local_ip = self.local_ip
            tv_ip = self.tv_ip
            sig = self.signal_pct
            since = self.connected_since
            streamer = self.streamer
            cfg = dict(self.config)

        cpu_pct, ram_mb = self._proc_stats.sample()
        now = time.monotonic()

        packets_flowing = False
        tx_mbps = 0.0
        tx_pps = 0.0
        if streamer and streamer._running:
            age = now - streamer.last_packet_ts if streamer.last_packet_ts > 0 else 999.0
            if age < 3.5:
                packets_flowing = True
                tx_mbps = streamer.last_mbps
                tx_pps = streamer.last_pps
            elif st == "LIVE" and (now - since) > 4.0:
                st = "STALLED"
                detail = "No RTP packets flowing (>3.5s)"

        uptime_sec = int(now - since) if (since > 0 and st in ("LIVE", "STALLED")) else 0

        return {
            "state": st,
            "detail": detail,
            "packets_flowing": packets_flowing,
            "tx_mbps": tx_mbps,
            "tx_pps": tx_pps,
            "local_ip": local_ip,
            "tv_ip": tv_ip,
            "signal_pct": sig,
            "tv_name": cfg["tv_name"],
            "tv_mac": cfg["tv_mac"],
            "display_mode": cfg["display_mode"],
            "extend_side": cfg["extend_side"],
            "preset": cfg["preset"],
            "audio_enabled": cfg["audio_enabled"],
            "stream_res": f"{neg['width']}×{neg['height']} @ {neg['fps']}fps" if neg else "—",
            "encoder": "Intel VA-API HW" if (streamer and streamer._running) else "Idle",
            "display_truth": self.display_mgr.get_summary(),
            "uptime_sec": uptime_sec,
            "cpu_pct": cpu_pct,
            "ram_mb": ram_mb,
        }
