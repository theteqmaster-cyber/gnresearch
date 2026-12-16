#!/usr/bin/env python3
"""TV Casty — Spec-Compliant Miracast WFD 1.0 RTSP Server (M1–M7, M13 IDR, M16 Keep-Alive)."""

import asyncio
import random
import re
import time


# Wi-Fi Display Spec Table 5-10 CEA Resolution Mapping:
# key -> (bit_index, width, height, fps, min_h264_level_bit)
CEA_MODES = {
    "720p60":  (6, 1280, 720,  60, 0x02),  # Bit 6 (0x00000040), L3.2
    "720p30":  (5, 1280, 720,  30, 0x01),  # Bit 5 (0x00000020), L3.1
    "1080p30": (7, 1920, 1080, 30, 0x04),  # Bit 7 (0x00000080), L4.0
    "1080p60": (8, 1920, 1080, 60, 0x08),  # Bit 8 (0x00000100), L4.1
    "480p60":  (0, 640,  480,  60, 0x01),  # Bit 0 (0x00000001), L3.1
}

FALLBACK_ORDER = {
    "720p60":  ["720p60", "720p30", "1080p30", "480p60"],
    "720p30":  ["720p30", "720p60", "1080p30", "480p60"],
    "1080p30": ["1080p30", "720p60", "720p30", "480p60"],
    "1080p60": ["1080p60", "1080p30", "720p60", "720p30"],
}


def parse_rtsp_headers(raw_header: bytes) -> tuple[str, dict[str, str]]:
    text = raw_header.decode("utf-8", errors="ignore")
    lines = text.split("\r\n")
    first_line = lines[0].strip()
    headers = {}
    for line in lines[1:]:
        if ":" in line:
            k, v = line.split(":", 1)
            headers[k.strip().lower()] = v.strip()
    return first_line, headers


def parse_wfd_params(body: str) -> dict[str, str]:
    params = {}
    for line in body.splitlines():
        line = line.strip()
        if not line:
            continue
        if ":" in line:
            k, v = line.split(":", 1)
            params[k.strip()] = v.strip()
        else:
            params[line] = ""
    return params


def choose_video_format(m3_video_str: str, preferred_preset: str = "720p60") -> tuple[str, int, int, int]:
    """
    Intersect sink M3 wfd_video_formats with desired preset.
    Returns (m4_wfd_video_formats_value, width, height, fps).
    """
    # Default safe fallback if TV response is unusual
    sink_cea = 0x000000E1  # 480p60 + 720p30 + 720p60 + 1080p30
    sink_profile = 0x01
    sink_level = 0x04

    if m3_video_str and m3_video_str.lower() != "none":
        parts = m3_video_str.split()
        # M3 format: native pref [prof level cea vesa hh lat minslice sliceenc frc maxh maxv] ...
        if len(parts) >= 7:
            try:
                # Could contain multiple comma-separated H.264 profiles; parse first (CBP/CHP)
                p_hex = parts[2].rstrip(",")
                l_hex = parts[3].rstrip(",")
                c_hex = parts[4].rstrip(",")
                sink_profile = int(p_hex, 16)
                sink_level = int(l_hex, 16)
                sink_cea = int(c_hex, 16)
            except ValueError:
                pass

    order = FALLBACK_ORDER.get(preferred_preset, FALLBACK_ORDER["720p60"])
    chosen = None
    for key in order:
        bit_idx, w, h, fps, lvl_bit = CEA_MODES[key]
        if sink_cea & (1 << bit_idx):
            chosen = (bit_idx, w, h, fps, lvl_bit)
            break

    if chosen is None:
        chosen = CEA_MODES["720p30"]

    bit_idx, w, h, fps, lvl_bit = chosen
    native_byte = (bit_idx << 3) & 0xFF
    cea_mask = 1 << bit_idx
    # Use Constrained Baseline (0x01) — matches vah264lpenc profile=constrained-baseline
    chosen_prof = 0x01
    # Cap level to what sink advertised if possible, else minimum required
    chosen_lvl = lvl_bit
    if sink_level > 0 and (sink_level & lvl_bit) == 0:
        # Pick highest bit <= sink_level, or lvl_bit
        for candidate in (0x08, 0x04, 0x02, 0x01):
            if sink_level & candidate:
                chosen_lvl = candidate
                break

    m4_val = (
        f"{native_byte:02x} 00 {chosen_prof:02x} {chosen_lvl:02x} "
        f"{cea_mask:08x} 00000000 00000000 00 0000 0000 00 none none"
    )
    return m4_val, w, h, fps


def choose_audio_codec(m3_audio_str: str, enable_audio: bool = True) -> tuple[str, str]:
    """
    Parse sink M3 wfd_audio_codecs and prefer AAC 48kHz 2ch (0x00000001).
    Returns (m4_wfd_audio_codecs_value, codec_name).
    """
    if not enable_audio or not m3_audio_str or m3_audio_str.lower() == "none":
        return "none", "NONE"

    # Example M3: "LPCM 00000003 00, AAC 00000007 00"
    entries = [e.strip() for e in m3_audio_str.split(",")]
    for e in entries:
        tokens = e.split()
        if len(tokens) >= 2 and tokens[0].upper() == "AAC":
            try:
                modes = int(tokens[1], 16)
                if modes & 0x00000001:  # AAC-LC 48kHz 2ch
                    return "AAC 00000001 00", "AAC"
            except ValueError:
                pass

    return "none", "NONE"


def parse_rtp_port(m3_ports_str: str) -> int:
    """Extract TV's UDP RTP receive port from wfd_client_rtp_ports."""
    # Example: "RTP/AVP/UDP;unicast 19000 0 mode=play" or "RTP/AVP/UDP;unicast 1028 0 mode=play"
    m = re.search(r"unicast\s+(\d+)", m3_ports_str or "", re.IGNORECASE)
    if m:
        port = int(m.group(1))
        if port > 0:
            return port
    return 19000


class MiracastRTSPServer:
    """Async Miracast WFD 1.0 RTSP server accepting connection from Samsung TV."""

    def __init__(
        self,
        port: int = 7236,
        preferred_preset: str = "720p60",
        enable_audio: bool = True,
        on_start_stream=None,
        on_stop_stream=None,
        on_idr_request=None,
        on_state_change=None,
        on_log=None,
    ):
        self.port = port
        self.preferred_preset = preferred_preset
        self.enable_audio = enable_audio
        self.on_start_stream = on_start_stream
        self.on_stop_stream = on_stop_stream
        self.on_idr_request = on_idr_request
        self.on_state_change = on_state_change or (lambda st: None)
        self.on_log = on_log or (lambda msg: print(f"[RTSP] {msg}", flush=True))

        self.server = None
        self._active_writer = None
        self._stop_event = asyncio.Event()

    async def start(self):
        self._stop_event.clear()
        self.server = await asyncio.start_server(self._handle_client, "0.0.0.0", self.port, reuse_address=True)
        self.on_log(f"Listening for Samsung TV Miracast RTSP on 0.0.0.0:{self.port}")

    async def stop(self):
        self._stop_event.set()
        if self._active_writer:
            try:
                self._active_writer.close()
                await self._active_writer.wait_closed()
            except Exception:
                pass
            self._active_writer = None
        if self.server:
            self.server.close()
            await self.server.wait_closed()
            self.server = None
        if self.on_stop_stream:
            self.on_stop_stream()
        self.on_log("RTSP server stopped.")

    async def _read_message(self, reader: asyncio.StreamReader):
        """Read one full RTSP message (headers + optional Content-Length body)."""
        buf = bytearray()
        while b"\r\n\r\n" not in buf:
            chunk = await reader.read(4096)
            if not chunk:
                return None, None, None
            buf.extend(chunk)
            if len(buf) > 65536:
                raise RuntimeError("RTSP header overflow")

        sep = buf.index(b"\r\n\r\n")
        raw_hdr = bytes(buf[:sep])
        rest = bytes(buf[sep + 4 :])
        first_line, headers = parse_rtsp_headers(raw_hdr)
        clen = int(headers.get("content-length", "0") or "0")

        body_bytes = bytearray(rest)
        while len(body_bytes) < clen:
            chunk = await reader.read(clen - len(body_bytes))
            if not chunk:
                break
            body_bytes.extend(chunk)

        return first_line, headers, bytes(body_bytes[:clen]).decode("utf-8", errors="ignore")

    async def _send_raw(self, writer: asyncio.StreamWriter, msg: str):
        writer.write(msg.encode("utf-8"))
        await writer.drain()

    async def _handle_client(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
        peer = writer.get_extra_info("peername")
        sock = writer.get_extra_info("sockname")
        tv_ip = peer[0]
        local_ip = sock[0]
        self._active_writer = writer
        self.on_log(f"TV connected from {tv_ip}:{peer[1]} -> local {local_ip}:{sock[1]}!")
        self.on_state_change("HANDSHAKING")

        session_id = f"{random.randint(10000000, 99999999)}"
        cseq_out = 0
        resp_queue: asyncio.Queue = asyncio.Queue()
        m2_seen = asyncio.Event()
        setup_done = asyncio.Event()
        play_done = asyncio.Event()
        closed = asyncio.Event()

        negotiated = {
            "tv_ip": tv_ip,
            "rtp_port": 19000,
            "width": 1280,
            "height": 720,
            "fps": 30,
            "audio_codec": "AAC",
        }

        async def send_request(method: str, uri: str, extra_headers: dict[str, str] | None = None, body: str = "") -> tuple[str, dict, str]:
            nonlocal cseq_out
            cseq_out += 1
            lines = [f"{method} {uri} RTSP/1.0", f"CSeq: {cseq_out}"]
            if extra_headers:
                for k, v in extra_headers.items():
                    lines.append(f"{k}: {v}")
            if body:
                b = body.encode("utf-8")
                lines.append("Content-Type: text/parameters")
                lines.append(f"Content-Length: {len(b)}")
            msg = "\r\n".join(lines) + "\r\n\r\n" + body
            self.on_log(f"PC -> TV: {method} {uri} (CSeq {cseq_out})")
            await self._send_raw(writer, msg)
            return await asyncio.wait_for(resp_queue.get(), timeout=12.0)

        async def send_response(cseq: str, extra_headers: dict[str, str] | None = None, code: str = "200 OK"):
            lines = [f"RTSP/1.0 {code}", f"CSeq: {cseq}"]
            if extra_headers:
                for k, v in extra_headers.items():
                    lines.append(f"{k}: {v}")
            msg = "\r\n".join(lines) + "\r\n\r\n"
            await self._send_raw(writer, msg)

        async def reader_loop():
            try:
                while not closed.is_set() and not self._stop_event.is_set():
                    first_line, headers, body = await self._read_message(reader)
                    if first_line is None:
                        self.on_log("TV closed RTSP connection.")
                        break

                    if first_line.startswith("RTSP/"):
                        self.on_log(f"TV -> PC: {first_line} (CSeq {headers.get('cseq', '?')})")
                        await resp_queue.put((first_line, headers, body))
                        continue

                    # TV-initiated RTSP request (M2, M6, M7, M8, M13, etc.)
                    parts = first_line.split()
                    method = parts[0].upper() if parts else ""
                    cseq = headers.get("cseq", "1")
                    self.on_log(f"TV -> PC REQ: {first_line} (CSeq {cseq})")

                    if method == "OPTIONS":
                        # M2
                        await send_response(
                            cseq,
                            {"Public": "org.wfa.wfd1.0, SETUP, TEARDOWN, PLAY, PAUSE, GET_PARAMETER, SET_PARAMETER"},
                        )
                        m2_seen.set()

                    elif method == "SETUP":
                        # M6
                        tr = headers.get("transport", "")
                        m_cp = re.search(r"client_port=(\d+)", tr)
                        if m_cp:
                            negotiated["rtp_port"] = int(m_cp.group(1))
                        await send_response(
                            cseq,
                            {
                                "Session": f"{session_id};timeout=60",
                                "Transport": f"RTP/AVP/UDP;unicast;client_port={negotiated['rtp_port']};server_port=15550",
                            },
                        )
                        setup_done.set()

                    elif method == "PLAY":
                        # M7
                        await send_response(cseq, {"Session": session_id})
                        play_done.set()
                        self.on_state_change("STREAMING")
                        if self.on_start_stream:
                            self.on_start_stream(negotiated)

                    elif method == "PAUSE":
                        await send_response(cseq, {"Session": session_id})
                        self.on_log("TV requested PAUSE.")

                    elif method == "TEARDOWN":
                        await send_response(cseq, {"Session": session_id})
                        self.on_log("TV requested TEARDOWN (user closed Screen Mirroring on TV).")
                        break

                    elif method == "SET_PARAMETER":
                        if "wfd_idr_request" in body:
                            await send_response(cseq, {"Session": session_id})
                            if self.on_idr_request:
                                self.on_idr_request()
                        else:
                            self.on_log(f"TV SET_PARAMETER body: {body.strip()!r}")
                            await send_response(cseq, {"Session": session_id})

                    elif method == "GET_PARAMETER":
                        await send_response(cseq, {"Session": session_id})

                    else:
                        await send_response(cseq, code="501 Not Implemented")
            except asyncio.CancelledError:
                pass
            except Exception as e:
                self.on_log(f"Reader loop error: {e}")
            finally:
                closed.set()

        reader_task = asyncio.create_task(reader_loop())

        try:
            # M1: Source -> Sink OPTIONS
            r_line, _, _ = await send_request("OPTIONS", "*", {"Require": "org.wfa.wfd1.0"})
            if "200" not in r_line:
                raise RuntimeError(f"M1 rejected by TV: {r_line}")

            # Wait briefly for TV M2 OPTIONS (most TVs send right after M1)
            try:
                await asyncio.wait_for(m2_seen.wait(), timeout=4.0)
            except asyncio.TimeoutError:
                self.on_log("Note: TV didn't send M2 before M3; proceeding to M3.")

            # M3: Query TV capabilities
            m3_body = (
                "wfd_video_formats\r\n"
                "wfd_audio_codecs\r\n"
                "wfd_client_rtp_ports\r\n"
                "wfd_content_protection\r\n"
            )
            r_line, _, m3_resp = await send_request("GET_PARAMETER", "rtsp://localhost/wfd1.0", body=m3_body)
            if "200" not in r_line:
                raise RuntimeError(f"M3 rejected by TV: {r_line}")

            self.on_log(f"TV M3 Capabilities:\n{m3_resp.strip()}")
            params = parse_wfd_params(m3_resp)

            m4_video, width, height, fps = choose_video_format(
                params.get("wfd_video_formats", ""), self.preferred_preset
            )
            m4_audio, audio_codec = choose_audio_codec(
                params.get("wfd_audio_codecs", ""), self.enable_audio
            )
            rtp_port = parse_rtp_port(params.get("wfd_client_rtp_ports", ""))

            negotiated.update({
                "rtp_port": rtp_port,
                "width": width,
                "height": height,
                "fps": fps,
                "audio_codec": audio_codec,
            })

            self.on_log(
                f"Negotiated -> {width}x{height}@{fps}fps | Audio={audio_codec} | RTP UDP -> {tv_ip}:{rtp_port}"
            )

            # M4: Lock in selected parameters
            m4_body = (
                f"wfd_video_formats: {m4_video}\r\n"
                f"wfd_audio_codecs: {m4_audio}\r\n"
                f"wfd_presentation_URL: rtsp://{local_ip}/wfd1.0/streamid=0 none\r\n"
                f"wfd_client_rtp_ports: RTP/AVP/UDP;unicast {rtp_port} 0 mode=play\r\n"
            )
            r_line, _, _ = await send_request("SET_PARAMETER", "rtsp://localhost/wfd1.0", body=m4_body)
            if "200" not in r_line:
                raise RuntimeError(f"M4 rejected by TV: {r_line}")

            # M5: Trigger SETUP
            r_line, _, _ = await send_request(
                "SET_PARAMETER", "rtsp://localhost/wfd1.0", body="wfd_trigger_method: SETUP\r\n"
            )
            if "200" not in r_line:
                raise RuntimeError(f"M5 rejected by TV: {r_line}")

            # Wait for TV M6 SETUP and M7 PLAY
            await asyncio.wait_for(setup_done.wait(), timeout=10.0)
            await asyncio.wait_for(play_done.wait(), timeout=10.0)
            self.on_log("Miracast session ACTIVE! Entering M16 keep-alive loop (25s interval).")

            # M16 Keep-alive loop
            while not closed.is_set() and not self._stop_event.is_set():
                try:
                    await asyncio.wait_for(closed.wait(), timeout=25.0)
                    break
                except asyncio.TimeoutError:
                    try:
                        await send_request("GET_PARAMETER", "rtsp://localhost/wfd1.0", {"Session": session_id})
                    except Exception as e:
                        self.on_log(f"M16 keep-alive failed ({e}); ending session.")
                        break

        except Exception as e:
            self.on_log(f"Handshake/session ended: {e}")
        finally:
            reader_task.cancel()
            if self.on_stop_stream:
                self.on_stop_stream()
            self.on_state_change("DISCONNECTED")
            try:
                writer.close()
                await writer.wait_closed()
            except Exception:
                pass
            if self._active_writer is writer:
                self._active_writer = None

