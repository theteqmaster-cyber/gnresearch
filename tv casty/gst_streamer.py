#!/usr/bin/env python3
"""TV Casty — Intel Hardware VA-API (vah264lpenc) + PipeWire GStreamer Miracast Streamer."""

import os
import subprocess
import threading
import time
import gi

gi.require_version("Gst", "1.0")
gi.require_version("GstVideo", "1.0")
from gi.repository import Gst, GstVideo, GLib

Gst.init(None)


def get_default_audio_monitor() -> str:
    """Return the default PipeWire/PulseAudio monitor source name."""
    try:
        sink = subprocess.check_output(["pactl", "get-default-sink"], text=True, timeout=2).strip()
        if sink:
            return f"{sink}.monitor"
    except Exception:
        pass
    return ""


class MiracastStreamer:
    """Hardware-accelerated X11 + PipeWire -> WFD-Spec MPEG-TS/RTP/UDP Miracast stream."""

    def __init__(
        self,
        dest_ip: str,
        dest_port: int,
        width: int = 1280,
        height: int = 720,
        fps: int = 60,
        qp_i: int = 24,
        qp_p: int = 26,
        capture_region: tuple[int, int, int, int] | None = None,
        enable_audio: bool = True,
        mute_audio: bool = False,
        audio_source: str | None = None,
        audio_codec: str = "AAC",
        on_log=None,
        on_stats=None,
    ):
        self.dest_ip = dest_ip
        self.dest_port = dest_port
        self.width = width
        self.height = height
        self.fps = fps
        self.qp_i = qp_i
        self.qp_p = qp_p
        # capture_region = (startx, starty, endx, endy) inclusive for ximagesrc
        self.capture_region = capture_region
        self.enable_audio = enable_audio
        self.mute_audio = mute_audio
        self.audio_source = audio_source if audio_source is not None else get_default_audio_monitor()
        self.audio_codec = audio_codec
        self.on_log = on_log or (lambda msg: print(f"[GST] {msg}", flush=True))
        self.on_stats = on_stats

        self.pipeline = None
        self.encoder = None
        self._loop = None
        self._thread = None
        self._running = False
        self._tx_bytes = 0
        self._tx_pkts = 0
        self._last_stat_ts = time.monotonic()
        self.last_packet_ts = 0.0
        self.last_mbps = 0.0
        self.last_pps = 0.0

    def _build_pipeline_str(self) -> str:
        display = os.environ.get("DISPLAY", ":0")
        region_str = ""
        if self.capture_region:
            sx, sy, ex, ey = self.capture_region
            region_str = f" startx={sx} starty={sy} endx={ex} endy={ey}"

        key_int = max(15, self.fps)  # 1-second IDR keyframe interval for quick recovery
        use_audio = self.enable_audio and self.audio_codec == "AAC"

        # WFD Spec Section 4.3 Mandatory MPEG-TS PIDs:
        #   Video PID = 0x1011 (4113)  -> mux.sink_4113
        #   Audio PID = 0x1100 (4352)  -> mux.sink_4352
        video_branch = (
            f"ximagesrc display-name={display} use-damage=false show-pointer=true{region_str} "
            f"! video/x-raw,framerate={self.fps}/1 "
            f"! queue max-size-buffers=2 leaky=downstream "
            f"! videoscale method=bilinear add-borders=false "
            f"! video/x-raw,width={self.width},height={self.height},pixel-aspect-ratio=1/1,framerate={self.fps}/1 "
            f"! videoconvert "
            f"! video/x-raw,format=NV12,pixel-aspect-ratio=1/1 "
            f"! vah264lpenc name=venc qpi={self.qp_i} qpp={self.qp_p} "
            f"  key-int-max={key_int} b-frames=0 ref-frames=1 aud=true "
            f"! video/x-h264,profile=constrained-baseline,stream-format=byte-stream,alignment=au "
            f"! h264parse config-interval=-1 "
            f"! queue max-size-buffers=3 leaky=downstream "
            f"! mux.sink_4113"
        )

        audio_branch = ""
        if use_audio:
            if self.audio_source and not self.mute_audio:
                src = f'pulsesrc device="{self.audio_source}" provide-clock=false'
            else:
                src = "audiotestsrc is-live=true wave=silence"
            audio_branch = (
                f" {src} "
                f"! audio/x-raw,rate=48000,channels=2 "
                f"! queue max-size-time=120000000 leaky=downstream "
                f"! audioconvert ! audioresample "
                f"! avenc_aac bitrate=192000 "
                f"! aacparse "
                f"! queue max-size-time=120000000 leaky=downstream "
                f"! mux.sink_4352"
            )

        # alignment=7 -> 7 * 188 = 1316 bytes (+12B RTP = 1328B UDP, zero fragmentation)
        mux_sink = (
            f" mpegtsmux name=mux alignment=7 pat-interval=9000 pmt-interval=9000 pcr-interval=2700 "
            f"! rtpmp2tpay name=rtp pt=33 mtu=1400 "
            f"! udpsink name=sink host={self.dest_ip} port={self.dest_port} sync=false async=false"
        )

        return video_branch + audio_branch + mux_sink

    def _on_rtp_buffer(self, pad, info):
        buf = info.get_buffer()
        if buf:
            now = time.monotonic()
            self.last_packet_ts = now
            self._tx_bytes += buf.get_size()
            self._tx_pkts += 1
            dt = now - self._last_stat_ts
            if dt >= 1.5:
                mbps = (self._tx_bytes * 8.0) / (dt * 1_000_000.0)
                pps = self._tx_pkts / dt
                self.last_mbps = mbps
                self.last_pps = pps
                if self.on_stats:
                    self.on_stats(mbps, pps)
                else:
                    self.on_log(f"TX Live: {mbps:.2f} Mbps ({pps:.0f} pkt/s)")
                self._tx_bytes = 0
                self._tx_pkts = 0
                self._last_stat_ts = now
        return Gst.PadProbeReturn.OK

    def start(self):
        if self._running:
            return
        desc = self._build_pipeline_str()
        self.on_log(
            f"Starting WFD-Spec VA-API stream -> {self.dest_ip}:{self.dest_port} "
            f"({self.width}x{self.height}@{self.fps}, PIDs: PMT=0x0100 V=0x1011 A=0x1100, "
            f"audio={self.audio_codec if self.enable_audio else 'OFF'})"
        )
        self.pipeline = Gst.parse_launch(desc)
        self.encoder = self.pipeline.get_by_name("venc")

        rtp_el = self.pipeline.get_by_name("rtp")
        if rtp_el:
            src_pad = rtp_el.get_static_pad("src")
            if src_pad:
                src_pad.add_probe(Gst.PadProbeType.BUFFER, self._on_rtp_buffer)

        bus = self.pipeline.get_bus()
        bus.add_signal_watch()
        bus.connect("message", self._on_bus_message)

        self._tx_bytes = 0
        self._tx_pkts = 0
        self._last_stat_ts = time.monotonic()
        self.last_packet_ts = 0.0
        self.last_mbps = 0.0
        self.last_pps = 0.0

        ret = self.pipeline.set_state(Gst.State.PLAYING)
        if ret == Gst.StateChangeReturn.FAILURE:
            raise RuntimeError("Failed to transition GStreamer VA-API pipeline to PLAYING")

        self._running = True
        self._loop = GLib.MainLoop()
        self._thread = threading.Thread(target=self._loop.run, daemon=True)
        self._thread.start()
        self.on_log("Pipeline PLAYING (Intel vah264lpenc hardware encoder active).")

    def _on_bus_message(self, bus, message):
        mtype = message.type
        if mtype == Gst.MessageType.ERROR:
            err, debug = message.parse_error()
            self.on_log(f"ERROR: {err} ({debug})")
            self.stop()
        elif mtype == Gst.MessageType.WARNING:
            warn, debug = message.parse_warning()
            self.on_log(f"WARN: {warn}")
        elif mtype == Gst.MessageType.EOS:
            self.on_log("Stream EOS.")
            self.stop()

    def force_idr(self):
        """Inject an immediate IDR keyframe (triggered on TV M13 wfd_idr_request)."""
        if not self._running or not self.encoder:
            return
        try:
            pad = self.encoder.get_static_pad("sink")
            if pad:
                ev = GstVideo.video_event_new_downstream_force_key_unit(
                    Gst.CLOCK_TIME_NONE,
                    Gst.CLOCK_TIME_NONE,
                    Gst.CLOCK_TIME_NONE,
                    True,
                    0,
                )
                pad.send_event(ev)
                self.on_log("Injected IDR keyframe (TV requested wfd_idr_request).")
        except Exception as e:
            self.on_log(f"IDR force warning: {e}")

    def stop(self):
        self._running = False
        if self.pipeline:
            try:
                self.pipeline.set_state(Gst.State.NULL)
            except Exception:
                pass
            self.pipeline = None
            self.encoder = None
        if self._loop and self._loop.is_running():
            try:
                self._loop.quit()
            except Exception:
                pass
        self.on_log("Pipeline stopped.")
