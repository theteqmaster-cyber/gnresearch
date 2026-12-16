#!/usr/bin/env python3
"""TV Casty — Phase 1 CLI Runner (Wi-Fi Direct + Miracast RTSP + Intel VA-API Hardware Stream)."""

import argparse
import asyncio
import signal
import sys

from p2p_manager import WifiP2PManager
from wfd_rtsp import MiracastRTSPServer
from gst_streamer import MiracastStreamer


async def run_session(target_mac: str | None, preset: str, enable_audio: bool, region: tuple[int, int, int, int] | None):
    p2p = WifiP2PManager()
    streamer_holder: list[MiracastStreamer | None] = [None]
    rtsp_connected = asyncio.Event()
    stop_evt = asyncio.Event()

    def on_start_stream(neg: dict):
        rtsp_connected.set()
        if streamer_holder[0]:
            streamer_holder[0].stop()
        st = MiracastStreamer(
            dest_ip=neg["tv_ip"],
            dest_port=neg["rtp_port"],
            width=neg["width"],
            height=neg["height"],
            fps=neg["fps"],
            capture_region=region,
            enable_audio=enable_audio and (neg["audio_codec"] != "NONE"),
            audio_codec=neg["audio_codec"],
        )
        streamer_holder[0] = st
        st.start()

    def on_stop_stream():
        if streamer_holder[0]:
            streamer_holder[0].stop()
            streamer_holder[0] = None

    def on_idr():
        if streamer_holder[0]:
            streamer_holder[0].force_idr()

    def on_state(st: str):
        print(f"[STATE] {st}", flush=True)
        if st == "HANDSHAKING":
            rtsp_connected.set()

    rtsp = MiracastRTSPServer(
        port=7236,
        preferred_preset=preset,
        enable_audio=enable_audio,
        on_start_stream=on_start_stream,
        on_stop_stream=on_stop_stream,
        on_idr_request=on_idr,
        on_state_change=on_state,
    )

    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(sig, stop_evt.set)

    try:
        # 1. Start RTSP listener BEFORE P2P connect so TV never hits connection refused
        await rtsp.start()

        # 2. Scan for Samsung TV
        print("[TV CASTY] Scanning Wi-Fi Direct peers...", flush=True)
        peers = await asyncio.to_thread(p2p.scan_peers, 10.0, target_mac)
        if not peers:
            print("[TV CASTY] ERROR: No Wi-Fi Direct peers found. Is the TV powered on?", flush=True)
            return 1

        chosen = None
        if target_mac:
            for p in peers:
                if p["mac"].upper() == target_mac.upper():
                    chosen = p
                    break
        if not chosen:
            miracast_peers = [p for p in peers if p["is_miracast"]]
            chosen = miracast_peers[0] if miracast_peers else peers[0]

        print(f"[TV CASTY] Selected TV: {chosen['name']!r} ({chosen['mac']}, WFD={chosen['wfd_ies']})", flush=True)

        # 3. Connect Wi-Fi Direct -> triggers native 'Allow' popup on Samsung TV!
        local_ip = await asyncio.to_thread(p2p.connect_peer, chosen, 45.0)
        print(f"[TV CASTY] P2P link active at {local_ip}. Waiting for TV RTSP connection on :7236...", flush=True)

        # Watchdog: warn clearly if UFW firewall is blocking :7236
        async def rtsp_watchdog():
            try:
                await asyncio.wait_for(rtsp_connected.wait(), timeout=14.0)
            except asyncio.TimeoutError:
                if not stop_evt.is_set():
                    print(
                        "\n[TV CASTY WARNING] P2P link is UP, but TV has not reached TCP :7236 after 14s!\n"
                        "Your UFW firewall is active and may be dropping inbound Miracast/DHCP packets on p2p-*.\n"
                        "Run this one-time fix in a terminal, then reconnect:\n"
                        "  sudo ufw allow in on p2p+ to any port 7236 proto tcp\n"
                        "  sudo ufw allow in on p2p+ to any port 67:68 proto udp\n"
                        "  sudo ufw allow in on p2p+ to any port 53 proto udp\n",
                        flush=True,
                    )

        wd_task = asyncio.create_task(rtsp_watchdog())
        await stop_evt.wait()
        wd_task.cancel()

    finally:
        print("\n[TV CASTY] Shutting down cleanly...", flush=True)
        on_stop_stream()
        await rtsp.stop()
        p2p.stop_scan()
        p2p.disconnect()
        print("[TV CASTY] Disconnected cleanly.", flush=True)

    return 0


def main():
    ap = argparse.ArgumentParser(description="TV Casty — Custom Low-Latency Miracast Sender for Samsung TV")
    ap.add_argument("--mac", default="F2:70:4F:86:5C:E0", help="Target TV Wi-Fi Direct P2P MAC")
    ap.add_argument("--preset", choices=["720p60", "720p30", "1080p30", "1080p60"], default="720p60")
    ap.add_argument("--no-audio", action="store_true", help="Disable audio streaming")
    ap.add_argument("--region", default="", help="Optional X11 crop startx,starty,endx,endy")
    args = ap.parse_args()

    region = None
    if args.region:
        parts = [int(x) for x in args.region.split(",")]
        if len(parts) == 4:
            region = tuple(parts)

    sys.exit(asyncio.run(run_session(args.mac, args.preset, not args.no_audio, region)))


if __name__ == "__main__":
    main()

