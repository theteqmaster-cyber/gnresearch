#!/usr/bin/env python3
"""
Master Pi v5 — Mphathisi-Style Multi-Page Headless Appliance (Port 80 + Optional HTTPS :8443)
Dedicated Standalone Pages:
  /            -> True Landing Dashboard (Greeting, Timio Mirror, Morning Press, Quick Command, Module Cards)
  /qlinker     -> iLearn Read-Only QLinker Chatbot (All 4 Origins + Offline Cache)
  /mread       -> Cannai • mRead Grounded Study AI (Internal Visual Cards, 5Q Quiz, Pinned History)
  /music       -> Okum Music Deck -> BT3401 / Wired 3.5mm (500-Song Rolling Cache, Categories, Smart Flow)
  /voice       -> Groq Voice Assistant (Live Web Search + Orpheus Neural TTS -> Active Pi Speaker)
  /pi-library  -> Offline Pi Library Vault (iLearn-exclusive, 25 MB/file cap, Range streaming)
  /view        -> Full-Screen Document Viewer (MD/Text/PDF/Image)
  /camera      -> On-Demand Sony IMX500 Live Camera & Snapshot (Multi-Viewer Safe)
  /system      -> Pi & QR Connect, Gateway 3-Bridge Pairing, BT3401 Clock, Voice Key & Power
"""

import base64
import hashlib
import io
import json
import math
import mimetypes
import os
import random
import re
import shutil
import socket
import ssl
import subprocess
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from music_cache import RollingMusicCache, atomic_write_bytes_safe, load_json_safe
from voice_assistant import GroqVoiceAssistant
from wakina_write import WakinaWriteEngine

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
ASSETS_DIR = STATIC_DIR / "assets"
CONFIG_FILE = BASE_DIR / "config.json"
CHIME_WAV = BASE_DIR / "boot_chime.wav"
PI_LIB_DIR = BASE_DIR / "pi_library"
PI_LIB_FILES = PI_LIB_DIR / "files"
PI_LIB_INDEX = PI_LIB_DIR / "index.json"
WAKINA_WRITE_DIR = BASE_DIR / "wakina_write"
SNAPSHOTS_DIR = BASE_DIR / "snapshots"
MREAD_HIST_CACHE = BASE_DIR / "mread_history_cache.json"
TIMIO_CACHE = BASE_DIR / "timio_cache.json"
ILEARN_CATALOG_CACHE = BASE_DIR / "ilearn_catalog_cache.json"
MORNING_PRESS_CACHE = BASE_DIR / "morning_press_cache.json"
TLS_CERT = BASE_DIR / "tls_cert.pem"
TLS_KEY = BASE_DIR / "tls_key.pem"
BT_CLOCK_STATE = Path("/tmp/bt_clock_last_sync.json")

BT_MAC = "41:42:49:66:85:B5"
HTTP_PORT = int(os.environ.get("MASTERPI_PORT", "80"))
HTTPS_PORT = int(os.environ.get("MASTERPI_HTTPS_PORT", "8443"))
GATEWAY_UDP_PORT = 45454
MASTERPI_UDP_PORT = 45458
PI_LIB_MAX_BYTES = 25 * 1024 * 1024  # 25 MB cap per imported iLearn file

TEXT_EXTS = {
    "md", "markdown", "txt", "json", "py", "sh", "bash", "sql", "css", "js", "ts",
    "tsx", "jsx", "java", "c", "cpp", "h", "hpp", "dart", "php", "xml", "yaml",
    "yml", "csv", "log", "ini", "toml", "conf", "html", "htm",
}
IMAGE_EXTS = {"png", "jpg", "jpeg", "webp", "gif", "svg", "bmp"}


def classify_viewable_kind(ext: str, is_virtual: bool = False) -> str:
    e = str(ext or "").lower().lstrip(".")
    if is_virtual or e in ("md", "markdown"):
        return "markdown"
    if e in TEXT_EXTS:
        return "text"
    if e == "pdf":
        return "pdf"
    if e in IMAGE_EXTS:
        return "image"
    return "download"


# Ensure PipeWire user runtime is always visible
UID = os.getuid()
RUNTIME_DIR = os.environ.get("XDG_RUNTIME_DIR") or f"/run/user/{UID}"
os.environ["XDG_RUNTIME_DIR"] = RUNTIME_DIR
if not os.environ.get("DBUS_SESSION_BUS_ADDRESS"):
    os.environ["DBUS_SESSION_BUS_ADDRESS"] = f"unix:path={RUNTIME_DIR}/bus"
MPV_SOCK_PATH = f"{RUNTIME_DIR}/masterpi-mpv.sock" if Path(RUNTIME_DIR).is_dir() else "/tmp/masterpi-mpv.sock"

PAGE_ROUTES = {
    "/": "home.html",
    "/index.html": "home.html",
    "/write": "write.html",
    "/qlinker": "qlinker.html",
    "/mread": "mread.html",
    "/music": "music.html",
    "/voice": "voice.html",
    "/pi-library": "pi_library.html",
    "/view": "viewer.html",
    "/camera": "camera.html",
    "/system": "system.html",
}


def atomic_write_bytes(path: Path, data: bytes, mode: int | None = None, keep_backup: bool = False):
    """Thread-safe, power-cut-safe atomic write with unique temp paths so concurrent writers never collide."""
    atomic_write_bytes_safe(path, data, mode=mode, keep_backup=keep_backup)


def atomic_write_text(path: Path, text: str, mode: int | None = None, keep_backup: bool = False):
    atomic_write_bytes_safe(path, text.encode("utf-8"), mode=mode, keep_backup=keep_backup)


def load_json_with_backup(path: Path, default):
    return load_json_safe(path, default)


def normalize_duration_sec(raw) -> float:
    """mSpot stores track durations in milliseconds (e.g. 353005 ms -> 353.0 s)."""
    try:
        v = float(raw or 0)
    except Exception:
        return 0.0
    if v <= 0:
        return 0.0
    if v > 36000:
        return round(v / 1000.0, 2)
    return round(v, 2)


# ==============================================================================
# SYSTEM, PIPEWIRE & BLUETOOTH HELPERS (WITH TTL CACHING TO PREVENT FORK STORMS)
# ==============================================================================

_TTL_LOCK = threading.Lock()
_TTL_STORE: dict[str, tuple[float, object]] = {}


def _ttl_cached(key: str, ttl_sec: float, fn):
    now = time.monotonic()
    with _TTL_LOCK:
        hit = _TTL_STORE.get(key)
        if hit is not None and (now - hit[0]) < ttl_sec:
            return hit[1]
    val = fn()
    with _TTL_LOCK:
        _TTL_STORE[key] = (time.monotonic(), val)
    return val


def _ttl_invalidate(*keys: str):
    with _TTL_LOCK:
        for k in keys:
            _TTL_STORE.pop(k, None)


def _detect_lan_ip_uncached() -> str:
    try:
        out = subprocess.check_output(["ip", "-o", "-4", "addr", "show", "up"], text=True, timeout=2)
        for line in out.splitlines():
            m = re.match(r"^\d+:\s+(\S+)\s+inet\s+([0-9.]+)/", line.strip())
            if not m:
                continue
            iface, addr = m.group(1), m.group(2)
            if iface == "lo" or addr.startswith("127."):
                continue
            if re.match(r"^(wl|wlan|eth|en)", iface):
                return addr
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("192.168.10.1", 80))
            return s.getsockname()[0]
    except Exception:
        return "127.0.0.1"


def get_lan_ip() -> str:
    return str(_ttl_cached("lan_ip", 15.0, _detect_lan_ip_uncached))


def _detect_wifi_ssid_uncached() -> str:
    try:
        out = subprocess.check_output(["iwgetid", "-r"], text=True, timeout=1.5).strip()
        if out:
            return out
    except Exception:
        pass
    try:
        out = subprocess.check_output(
            ["nmcli", "-t", "-f", "active,ssid", "dev", "wifi"], text=True, timeout=2
        )
        for line in out.splitlines():
            if line.startswith("yes:"):
                return line.split(":", 1)[1].strip()
    except Exception:
        pass
    return ""


def get_wifi_ssid() -> str:
    return str(_ttl_cached("wifi_ssid", 15.0, _detect_wifi_ssid_uncached))


def get_cpu_temp() -> float:
    try:
        raw = Path("/sys/class/thermal/thermal_zone0/temp").read_text().strip()
        return round(int(raw) / 1000.0, 1)
    except Exception:
        return 0.0


def _detect_uptime_uncached() -> str:
    try:
        return subprocess.check_output(["uptime", "-p"], text=True, timeout=1.5).strip()
    except Exception:
        return ""


def get_system_metrics() -> dict:
    mem_total = mem_avail = 0
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemTotal:"):
                mem_total = int(line.split()[1])
            elif line.startswith("MemAvailable:"):
                mem_avail = int(line.split()[1])
    except Exception:
        pass
    mem_used_pct = round(((mem_total - mem_avail) / mem_total) * 100.0, 1) if mem_total else 0.0
    du = shutil.disk_usage("/")
    uptime_str = str(_ttl_cached("uptime", 15.0, _detect_uptime_uncached))
    ip = get_lan_ip()
    url = f"http://{ip}" if HTTP_PORT == 80 else f"http://{ip}:{HTTP_PORT}"
    https_url = f"https://{ip}:{HTTPS_PORT}" if (TLS_CERT.is_file() and TLS_KEY.is_file()) else ""
    return {
        "hostname": socket.gethostname(),
        "lan_ip": ip,
        "http_port": HTTP_PORT,
        "https_port": HTTPS_PORT if https_url else 0,
        "url": url,
        "https_url": https_url,
        "wifi_ssid": get_wifi_ssid(),
        "temp_c": get_cpu_temp(),
        "ram_used_pct": mem_used_pct,
        "ram_avail_mb": round(mem_avail / 1024),
        "disk_free_gb": round(du.free / (1024 ** 3), 2),
        "disk_total_gb": round(du.total / (1024 ** 3), 2),
        "uptime": uptime_str,
    }


def _detect_bt_status_uncached() -> dict:
    info = {"mac": BT_MAC, "name": "BT3401", "connected": False, "battery": None, "clock_sync": None}
    try:
        out = subprocess.check_output(["bluetoothctl", "info", BT_MAC], text=True, timeout=2.5)
        for line in out.splitlines():
            s = line.strip()
            if s.startswith("Name:"):
                info["name"] = s.split(":", 1)[1].strip()
            elif s.startswith("Connected:"):
                info["connected"] = "yes" in s.lower()
            elif s.startswith("Battery Percentage:"):
                m = re.search(r"\((\d+)\)", s)
                if m:
                    info["battery"] = int(m.group(1))
    except Exception:
        pass
    if BT_CLOCK_STATE.exists():
        try:
            cs = json.loads(BT_CLOCK_STATE.read_text(encoding="utf-8"))
            if isinstance(cs, dict):
                info["clock_sync"] = cs
        except Exception:
            pass
    return info


def get_bt_status(fresh: bool = False) -> dict:
    if fresh:
        _ttl_invalidate("bt_status")
    return dict(_ttl_cached("bt_status", 4.0, _detect_bt_status_uncached))


def _detect_audio_sinks_uncached() -> dict:
    sinks = []
    active_vol = 80
    muted = False
    active_label = "BT3401"
    try:
        out = subprocess.check_output(["wpctl", "status"], text=True, timeout=2.5)
        in_audio = False
        in_sinks = False
        for line in out.splitlines():
            if line.strip() == "Audio":
                in_audio = True
                continue
            if line.strip() in ("Video", "Settings"):
                in_audio = False
                in_sinks = False
            if not in_audio:
                continue
            if "Sinks:" in line:
                in_sinks = True
                continue
            if in_sinks and ("Sources:" in line or "Filters:" in line or "Streams:" in line):
                in_sinks = False
                continue
            if in_sinks:
                m = re.search(r"(\*)?\s*(\d+)\.\s+(.+?)\s+\[vol:\s*([0-9.]+)(?:\s*(MUTED))?\]", line)
                if m:
                    is_def = bool(m.group(1))
                    sid = int(m.group(2))
                    name = m.group(3).strip()
                    vol = int(round(float(m.group(4)) * 100))
                    is_muted = bool(m.group(5))
                    if "BT3401" in name:
                        label = "BT3401 Bluetooth Speaker"
                    elif "Built-in Audio Stereo" in name:
                        label = "Wired 3.5mm Speakers"
                    elif "HDMI" in name:
                        label = "HDMI Audio"
                    else:
                        label = name
                    sinks.append({
                        "id": sid, "name": name, "label": label,
                        "default": is_def, "volume": vol, "muted": is_muted,
                    })
                    if is_def:
                        active_vol = vol
                        muted = is_muted
                        active_label = "BT3401" if "BT3401" in name else label
    except Exception:
        pass
    return {"sinks": sinks, "volume": active_vol, "muted": muted, "active_label": active_label}


def get_audio_sinks(fresh: bool = False) -> dict:
    if fresh:
        _ttl_invalidate("audio_sinks")
    return dict(_ttl_cached("audio_sinks", 3.0, _detect_audio_sinks_uncached))


def set_audio_volume(pct: int):
    pct = max(0, min(100, int(pct)))
    subprocess.run(["wpctl", "set-volume", "@DEFAULT_AUDIO_SINK@", f"{pct / 100.0:.2f}"],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=3)
    subprocess.run(["wpctl", "set-mute", "@DEFAULT_AUDIO_SINK@", "0"],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=3)
    _ttl_invalidate("audio_sinks")


def set_default_sink(sink_id: int):
    subprocess.run(["wpctl", "set-default", str(int(sink_id))],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=3)
    _ttl_invalidate("audio_sinks")


def play_chime():
    if CHIME_WAV.exists():
        subprocess.Popen(["pw-play", str(CHIME_WAV)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def bt_reconnect(force_cycle: bool = False) -> dict:
    try:
        if force_cycle:
            subprocess.run(["bluetoothctl", "disconnect", BT_MAC], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5)
            time.sleep(1.5)
        subprocess.run(["bluetoothctl", "connect", BT_MAC], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=8)
        time.sleep(1.5)
        _ttl_invalidate("bt_status", "audio_sinks")
        audio = get_audio_sinks(fresh=True)
        for s in audio["sinks"]:
            if "BT3401" in s["name"]:
                set_default_sink(s["id"])
                break
        return {"ok": True, "bt": get_bt_status(fresh=True), "audio": get_audio_sinks(fresh=True)}
    except Exception as e:
        return {"ok": False, "error": str(e)}


# ==============================================================================
# ON-DEMAND SONY IMX500 PICAMERA2 STREAMER
# ==============================================================================

class StreamingOutput(io.BufferedIOBase):
    def __init__(self):
        self.frame: bytes | None = None
        self.frame_seq: int = 0
        self.is_stopped: bool = False
        self.condition = threading.Condition()

    def write(self, buf: bytes) -> int:
        if not buf:
            return 0
        with self.condition:
            if self.is_stopped:
                return len(buf)
            self.frame = bytes(buf)
            self.frame_seq += 1
            self.condition.notify_all()
        return len(buf)

    def mark_stopped(self):
        with self.condition:
            self.is_stopped = True
            self.condition.notify_all()


class CameraManager:
    def __init__(self):
        self.lock = threading.Lock()
        self.picam = None
        self.output: StreamingOutput | None = None
        self.viewers = 0
        self._session_gen = 0
        self.last_used = 0.0
        self.error: str | None = None
        self._stop_timer: threading.Timer | None = None

    def _start_locked(self):
        if self.picam is not None and self.output is not None and not self.output.is_stopped:
            return
        self._stop_locked()
        from picamera2 import Picamera2
        from picamera2.encoders import MJPEGEncoder
        from picamera2.outputs import FileOutput

        self.error = None
        picam = Picamera2()
        self.picam = picam
        cfg = picam.create_video_configuration(main={"size": (1024, 768)}, controls={"FrameRate": 18.0})
        picam.configure(cfg)
        out = StreamingOutput()
        self.output = out
        picam.start_recording(MJPEGEncoder(bitrate=4_000_000), FileOutput(out))
        self.last_used = time.time()

    def _stop_locked(self):
        if self._stop_timer:
            self._stop_timer.cancel()
            self._stop_timer = None
        if self.output is not None:
            try:
                self.output.mark_stopped()
            except Exception:
                pass
        if self.picam is not None:
            try: self.picam.stop_recording()
            except Exception: pass
            try: self.picam.close()
            except Exception: pass
            self.picam = None
        self.output = None

    def _schedule_idle_stop(self, delay_sec: float = 8.0):
        if self._stop_timer:
            self._stop_timer.cancel()
        def check():
            with self.lock:
                if self.viewers <= 0 and (time.time() - self.last_used) >= (delay_sec - 0.5):
                    self._stop_locked()
        self._stop_timer = threading.Timer(delay_sec, check)
        self._stop_timer.daemon = True
        self._stop_timer.start()

    def acquire_stream(self) -> tuple[StreamingOutput, int]:
        with self.lock:
            if self._stop_timer:
                self._stop_timer.cancel()
                self._stop_timer = None
            try:
                self._start_locked()
            except Exception as e:
                self.error = str(e)
                self._stop_locked()
                raise
            self.viewers += 1
            self.last_used = time.time()
            return self.output, self._session_gen

    def release_stream(self, gen: int | None = None):
        with self.lock:
            if gen is not None and gen != self._session_gen:
                return
            self.viewers = max(0, self.viewers - 1)
            self.last_used = time.time()
            if self.viewers == 0:
                self._schedule_idle_stop(8.0)

    def latest_frame(self, timeout_sec: float = 4.0) -> bytes:
        """Grabs a live JPEG frame, keeping the sensor warm for smooth frame-polling & snapshots."""
        out, gen = self.acquire_stream()
        try:
            deadline = time.time() + timeout_sec
            with out.condition:
                while out.frame is None and not out.is_stopped and time.time() < deadline:
                    out.condition.wait(timeout=0.5)
                if out.frame is None:
                    raise RuntimeError("Timed out waiting for IMX500 frame")
                return out.frame
        finally:
            self.release_stream(gen)

    def snapshot(self) -> bytes:
        return self.latest_frame(timeout_sec=4.5)

    def soft_stop(self):
        """Non-destructive stop: lets other active viewers keep streaming; idles sensor quickly if none remain."""
        with self.lock:
            if self.viewers <= 0:
                self._stop_locked()
            else:
                self._schedule_idle_stop(3.0)

    def force_stop(self):
        with self.lock:
            self._session_gen += 1
            self.viewers = 0
            self._stop_locked()

    def status(self) -> dict:
        with self.lock:
            return {
                "active": self.picam is not None,
                "viewers": self.viewers,
                "sensor": "Sony IMX500 (12.3MP AI Camera)",
                "error": self.error,
            }


# ==============================================================================
# OFFLINE PI LIBRARY VAULT (100% LOCAL TO PI SD CARD — EXCLUSIVE TO ILEARN)
# ==============================================================================

class PiLibraryManager:
    def __init__(self):
        self.lock = threading.Lock()
        PI_LIB_FILES.mkdir(parents=True, exist_ok=True)
        if not PI_LIB_INDEX.exists():
            PI_LIB_INDEX.write_text("[]\n", encoding="utf-8")

    def _load(self) -> list[dict]:
        data = load_json_with_backup(PI_LIB_INDEX, [])
        return data if isinstance(data, list) else []

    def _save(self, items: list[dict]):
        atomic_write_text(PI_LIB_INDEX, json.dumps(items, indent=2, ensure_ascii=False) + "\n", keep_backup=True)

    def save_raw_item(self, raw_bytes: bytes, meta: dict) -> dict:
        if len(raw_bytes) > PI_LIB_MAX_BYTES:
            return {"ok": False, "error": "Exceeds 25 MB Pi Library file size cap."}

        doc_id = str(meta.get("id") or "").strip() or hashlib.sha1(raw_bytes[:2048]).hexdigest()[:16]
        ext = re.sub(r"[^a-z0-9]", "", str(meta.get("extension") or "md").lower()) or "md"
        safe_id = hashlib.sha1(doc_id.encode("utf-8")).hexdigest()[:16]
        disk_name = f"{safe_id}.{ext}"
        disk_path = PI_LIB_FILES / disk_name
        atomic_write_bytes(disk_path, raw_bytes)

        vkind = classify_viewable_kind(ext, is_virtual=bool(meta.get("is_virtual")))
        preview = ""
        if ext in TEXT_EXTS:
            preview = raw_bytes[:400].decode("utf-8", errors="ignore").replace("\n", " ").strip()

        entry = {
            "id": doc_id,
            "safe_id": safe_id,
            "title": str(meta.get("title") or meta.get("file_name") or doc_id),
            "course": str(meta.get("course") or "General"),
            "source": str(meta.get("source") or "ilearn"),
            "category": str(meta.get("category") or "Notes"),
            "extension": ext,
            "file_name": str(meta.get("file_name") or f"{str(meta.get('title') or safe_id)[:60]}.{ext}"),
            "disk_name": disk_name,
            "is_text": ext in TEXT_EXTS,
            "viewable_kind": vkind,
            "size": len(raw_bytes),
            "preview": preview,
            "saved_at": time.strftime("%Y-%m-%d %H:%M:%S"),
            "saved_ts": int(time.time()),
        }

        with self.lock:
            items = [it for it in self._load() if it.get("id") != doc_id]
            items.insert(0, entry)
            self._save(items)
        return {"ok": True, "item": entry}

    def import_item(self, payload: dict) -> dict:
        raw_b64 = payload.get("content_b64", "")
        if not raw_b64:
            return {"ok": False, "error": "Missing content_b64 payload."}
        try:
            raw_bytes = base64.b64decode(raw_b64)
        except Exception:
            return {"ok": False, "error": "Invalid base64 payload."}
        return self.save_raw_item(raw_bytes, payload)

    def saved_ids(self) -> set[str]:
        with self.lock:
            out = set()
            for it in self._load():
                if it.get("id"):
                    out.add(str(it["id"]))
                if it.get("safe_id"):
                    out.add(str(it["safe_id"]))
            return out

    def list_items(self, q: str = "") -> list[dict]:
        q_low = q.strip().lower()
        with self.lock:
            items = self._load()
        if not q_low:
            return items
        return [
            it for it in items
            if q_low in (it.get("title") or "").lower()
            or q_low in (it.get("course") or "").lower()
            or q_low in (it.get("category") or "").lower()
            or q_low in (it.get("preview") or "").lower()
            or q_low in (it.get("file_name") or "").lower()
        ]

    def get_item(self, doc_id: str) -> dict | None:
        with self.lock:
            for it in self._load():
                if it.get("id") == doc_id or it.get("safe_id") == doc_id:
                    return it
        return None

    def get_file_path(self, item: dict) -> Path | None:
        p = PI_LIB_FILES / str(item.get("disk_name", ""))
        return p if p.is_file() else None

    def delete_item(self, doc_id: str) -> dict:
        with self.lock:
            items = self._load()
            target = None
            kept = []
            for it in items:
                if it.get("id") == doc_id or it.get("safe_id") == doc_id:
                    target = it
                else:
                    kept.append(it)
            if not target:
                return {"ok": False, "error": "Item not found in Pi Library."}
            p = PI_LIB_FILES / str(target.get("disk_name", ""))
            try:
                if p.is_file():
                    p.unlink()
            except Exception:
                pass
            self._save(kept)
        return {"ok": True, "removed": target.get("title", doc_id)}

    def stats(self) -> dict:
        with self.lock:
            items = self._load()
        total_bytes = sum(int(i.get("size", 0)) for i in items)
        return {"count": len(items), "total_mb": round(total_bytes / (1024 * 1024), 2)}


# ==============================================================================
# UNIFIED 3-BRIDGE GATEWAY HUB (mSpot + iLearn + mRead) — MFlix Permanently Removed
# ==============================================================================

class GatewayHub:
    def __init__(self, pi_lib: PiLibraryManager):
        self.lock = threading.RLock()
        self.pi_lib = pi_lib
        self.music_cache = RollingMusicCache(BASE_DIR, max_smart=500)
        self.config = self._load_config()
        self.gateway_ip: str = self.config.get("gateway_ip", "192.168.10.200")
        self.gateway_port: int = int(self.config.get("gateway_port", 80))
        raw_tokens = dict(self.config.get("tokens") or {})
        raw_tokens.pop("mflix", None)  # Permanently retired
        self.tokens: dict[str, str] = raw_tokens
        if self.config.get("device_token") and not self.tokens.get("mspot"):
            self.tokens["mspot"] = self.config["device_token"]

        self.online: bool = False
        self.wifi_ssid: str = ""
        self.last_check_ts: float = 0.0

        # Pre-indexed mSpot catalog (instant <15ms search + offline boot snapshot)
        self.mspot_tracks: list[dict] = []
        self.mspot_by_id: dict[str, dict] = {}
        self.mspot_index: list[tuple[str, str, dict]] = []
        self.mspot_categories: list[dict] = []
        self.mspot_latest_update: str = ""
        self.mspot_smart_profile: dict = {}
        self.mspot_loaded_at: float = 0.0
        self._mspot_refreshing: bool = False
        self._smart_profile_loaded_at: float = 0.0

        # Pre-indexed iLearn catalog + offline cache + Morning Press
        self.ilearn_items: list[dict] = []
        self.ilearn_courses: list[dict] = []
        self.ilearn_loaded_at: float = 0.0
        self._ilearn_refreshing: bool = False
        self.morning_press: dict = {}
        self.morning_press_loaded_at: float = 0.0

        self.mread_courses: list[dict] = []
        self.mread_loaded_at: float = 0.0

        self.timio_blocks: list[dict] = []
        self.timio_horizon_hours: int = 48
        self.timio_loaded_at: float = 0.0
        self._timio_refreshing: bool = False

        self._load_timio_cache()
        self._seed_offline_snapshots()

        threading.Thread(target=self._watchdog_loop, daemon=True).start()

    def _seed_offline_snapshots(self):
        # Seed mSpot catalog from local SD snapshot so boot & search are instant even if PC is off
        snap = self.music_cache.load_catalog_snapshot()
        if snap.get("tracks"):
            self._rebuild_mspot_index(snap["tracks"], latest_update=snap.get("latest_update", ""))
        if isinstance(snap.get("smart_profile"), dict):
            self.mspot_smart_profile = snap["smart_profile"]

        # Seed iLearn offline snapshot
        il = load_json_with_backup(ILEARN_CATALOG_CACHE, {})
        if isinstance(il, dict) and isinstance(il.get("items"), list):
            self.ilearn_items = il["items"]
            self.ilearn_courses = il.get("courses") if isinstance(il.get("courses"), list) else []

        # Seed Morning Press offline snapshot
        mp = load_json_with_backup(MORNING_PRESS_CACHE, {})
        if isinstance(mp, dict) and mp:
            self.morning_press = mp

    def _rebuild_mspot_index(self, tracks: list[dict], latest_update: str = ""):
        by_id: dict[str, dict] = {}
        index: list[tuple[str, str, dict]] = []
        cat_counts: dict[str, int] = {}
        norm_tracks: list[dict] = []

        for raw in tracks:
            if not isinstance(raw, dict) or not raw.get("id"):
                continue
            nt = dict(raw)
            tid = str(nt["id"])
            nt["id"] = tid
            nt["duration_sec"] = normalize_duration_sec(nt.get("duration_sec") or nt.get("duration"))
            cat = str(nt.get("category") or "other").strip().lower() or "other"
            nt["category"] = cat
            nt["is_favorite"] = 1 if nt.get("is_favorite") else 0
            nt["play_count"] = int(nt.get("play_count") or 0)
            cat_counts[cat] = cat_counts.get(cat, 0) + 1
            hay = " ".join((
                str(nt.get("title") or ""),
                str(nt.get("artist") or ""),
                str(nt.get("album") or ""),
                str(nt.get("filename") or ""),
                cat,
            )).lower()
            norm_tracks.append(nt)
            by_id[tid] = nt
            index.append((tid, hay, nt))

        cat_labels = {
            "pop": "Pop",
            "hiphop": "Hip-Hop",
            "trap": "Trap",
            "gospel": "Gospel",
            "amapiano": "Amapiano",
            "country": "Country",
            "traditional zimbabwe": "Trad. Zim",
            "other": "Other",
        }
        cats = [
            {"key": k, "label": cat_labels.get(k, k.title()), "count": v}
            for k, v in sorted(cat_counts.items(), key=lambda kv: (-kv[1], kv[0]))
        ]
        with self.lock:
            self.mspot_tracks = norm_tracks
            self.mspot_by_id = by_id
            self.mspot_index = index
            self.mspot_categories = cats
            if latest_update:
                self.mspot_latest_update = latest_update

    def _load_config(self) -> dict:
        data = load_json_with_backup(CONFIG_FILE, {})
        return data if isinstance(data, dict) else {}

    def save_config(self):
        with self.lock:
            self.config["gateway_ip"] = self.gateway_ip
            self.config["gateway_port"] = self.gateway_port
            self.config["tokens"] = {k: v for k, v in self.tokens.items() if k in ("mspot", "ilearn", "mread") and v}
            self.config["device_token"] = self.tokens.get("mspot", "")
            self.config.pop("bt_sync_offset_ms", None)
            text = json.dumps(self.config, indent=2) + "\n"
        atomic_write_text(CONFIG_FILE, text, mode=0o600, keep_backup=True)

    def get_groq_key(self) -> str:
        k = str(self.config.get("groq_api_key") or "").strip()
        return k or os.environ.get("GROQ_API_KEY", "").strip()

    def get_voice_name(self) -> str:
        return str(self.config.get("voice_name") or "troy").strip().lower()

    def set_voice_config(self, groq_api_key: str | None = None, voice_name: str | None = None) -> dict:
        with self.lock:
            if groq_api_key is not None and groq_api_key.strip():
                self.config["groq_api_key"] = groq_api_key.strip()
            if voice_name is not None and voice_name.strip():
                self.config["voice_name"] = voice_name.strip().lower()
        self.save_config()
        return {"ok": True, "configured": bool(self.get_groq_key()), "voice": self.get_voice_name()}

    def base_url(self, service_path: str = "") -> str:
        host = self.gateway_ip if self.gateway_port == 80 else f"{self.gateway_ip}:{self.gateway_port}"
        return f"http://{host}/{service_path.lstrip('/')}" if service_path else f"http://{host}"

    def discover_gateway(self) -> str:
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
                sock.settimeout(1.2)
                sock.sendto(b"MSPOT_DISCOVER_V1", ("255.255.255.255", GATEWAY_UDP_PORT))
                data, _ = sock.recvfrom(1024)
            info = json.loads(data.decode("utf-8", errors="ignore"))
            if info.get("ok") and info.get("lan_ip"):
                self.gateway_ip = info["lan_ip"]
                self.gateway_port = int(info.get("http_port", 80))
                self.wifi_ssid = info.get("wifi_ssid", "")
                self.save_config()
        except Exception:
            pass
        return self.gateway_ip

    def ping(self) -> bool:
        for attempt in range(2):
            try:
                headers = {}
                if self.tokens.get("mspot"):
                    headers["X-MSpot-Token"] = self.tokens["mspot"]
                req = urllib.request.Request(self.base_url("mspot/mobile_api.php?action=beacon"), headers=headers)
                with urllib.request.urlopen(req, timeout=2.5) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                if data.get("ok"):
                    self.online = True
                    self.wifi_ssid = data.get("wifi_ssid", "")
                    self.last_check_ts = time.time()
                    return True
            except Exception:
                if attempt == 0:
                    self.discover_gateway()
        self.online = False
        self.last_check_ts = time.time()
        return False

    def pair_all(self, password: str, gateway_ip: str | None = None) -> dict:
        if gateway_ip and gateway_ip.strip():
            self.gateway_ip = gateway_ip.strip()
        else:
            self.discover_gateway()

        payload = json.dumps({
            "password": password,
            "device_id": "master_pi4_headless",
            "device_name": "Master Pi 4",
            "device_model": "Raspberry Pi 4B + BT3401",
        }).encode("utf-8")

        endpoints = {
            "mspot": "mspot/mobile_api.php?action=pair",
            "ilearn": "reader/mobile_api.php?action=pair",
            "mread": "mread/mobile_api.php?action=pair",
        }
        results = {}
        any_ok = False
        last_err = ""
        for name, ep in endpoints.items():
            try:
                req = urllib.request.Request(
                    self.base_url(ep),
                    data=payload,
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urllib.request.urlopen(req, timeout=5.0) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                tok = data.get("device_token") or data.get("token") or ""
                if data.get("ok") and tok:
                    self.tokens[name] = tok
                    results[name] = True
                    any_ok = True
                else:
                    results[name] = False
                    last_err = data.get("error", f"{name} pairing failed")
            except urllib.error.HTTPError as e:
                results[name] = False
                try:
                    j = json.loads(e.read().decode("utf-8"))
                    last_err = j.get("error", f"HTTP {e.code}")
                except Exception:
                    last_err = f"HTTP {e.code}"
            except Exception as e:
                results[name] = False
                last_err = f"Gateway unreachable ({e})"

        if any_ok:
            self.online = True
            self.save_config()
            threading.Thread(target=self.preload_catalogs, daemon=True).start()
            return {"ok": True, "paired": results, "gateway_ip": self.gateway_ip}
        return {"ok": False, "error": last_err or "Pairing failed", "paired": results}

    def preload_catalogs(self):
        self.load_mspot_catalog(force=True, blocking=True)
        self.load_ilearn_catalog(force=True, blocking=True)
        self.load_mread_courses(force=True)
        self.get_morning_press(force=True)
        self.refresh_timio(force=True)
        self.sync_mspot_smart_profile()
        self.flush_pending_music_events()

    def _req_json(self, path: str, token_key: str, header_name: str, method: str = "GET", body: dict | None = None, timeout: float = 8.0) -> dict:
        tok = self.tokens.get(token_key, "")
        if not tok:
            return {"ok": False, "needs_pair": True, "error": f"Link Master Pi with Gateway on Pi & QR to unlock {token_key}."}
        headers = {header_name: tok, "X-Device-Id": "master_pi4_headless"}
        data_bytes = None
        if body is not None:
            headers["Content-Type"] = "application/json"
            data_bytes = json.dumps(body).encode("utf-8")
        try:
            req = urllib.request.Request(self.base_url(path), data=data_bytes, headers=headers, method=method)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                self.online = True
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code == 401:
                return {"ok": False, "needs_pair": True, "error": f"{token_key} session needs re-pairing with Gateway."}
            try:
                j = json.loads(e.read().decode("utf-8"))
                return {"ok": False, "error": j.get("error", f"Gateway HTTP {e.code}")}
            except Exception:
                return {"ok": False, "error": f"Gateway HTTP {e.code}"}
        except Exception:
            self.online = False
            return {"ok": False, "offline": True, "error": "Gateway is currently offline or unreachable on Wi-Fi."}

    # --- mSpot (Non-Blocking Delta Sync + Offline Snapshot + Smart Flow Profile + Wishlist) ---
    def _refresh_mspot_catalog_sync(self, force_full: bool = False) -> dict:
        if self._mspot_refreshing:
            return {"ok": bool(self.mspot_tracks), "tracks": self.mspot_tracks}
        self._mspot_refreshing = True
        try:
            use_delta = (not force_full) and bool(self.mspot_tracks) and bool(self.mspot_latest_update)
            ep = (
                "mspot/mobile_api.php?" + urllib.parse.urlencode({"action": "catalog", "since": self.mspot_latest_update})
                if use_delta
                else "mspot/mobile_api.php?action=catalog"
            )
            res = self._req_json(ep, "mspot", "X-MSpot-Token", timeout=12.0)
            if not res.get("ok"):
                return res

            incoming = res.get("tracks") or []
            latest = str(res.get("latest_update") or self.mspot_latest_update or "")
            if use_delta and res.get("is_delta"):
                active_ids = set(str(i) for i in (res.get("active_ids") or []))
                with self.lock:
                    merged = {k: v for k, v in self.mspot_by_id.items() if (not active_ids or k in active_ids)}
                for t in incoming:
                    if isinstance(t, dict) and t.get("id"):
                        merged[str(t["id"])] = t
                new_list = sorted(
                    merged.values(),
                    key=lambda x: (-int(x.get("play_count") or 0), str(x.get("title") or "").lower()),
                )
            else:
                new_list = incoming

            self._rebuild_mspot_index(new_list, latest_update=latest)
            self.mspot_loaded_at = time.time()
            try:
                self.music_cache.save_catalog_snapshot(self.mspot_tracks, latest_update=latest, smart_profile=self.mspot_smart_profile)
            except Exception:
                pass
            return {"ok": True, "tracks": self.mspot_tracks}
        finally:
            self._mspot_refreshing = False

    def load_mspot_catalog(self, force: bool = False, blocking: bool = False) -> dict:
        # NEVER block interactive search when catalog is already in RAM (seed + async background refresh!)
        if self.mspot_tracks and not blocking:
            stale = force or (time.time() - self.mspot_loaded_at) >= 180
            if stale and self.online and self.tokens.get("mspot") and not self._mspot_refreshing:
                threading.Thread(target=self._refresh_mspot_catalog_sync, args=(force,), daemon=True).start()
            return {"ok": True, "tracks": self.mspot_tracks, "offline": not self.online}
        if self.mspot_tracks and not force and (time.time() - self.mspot_loaded_at) < 180:
            return {"ok": True, "tracks": self.mspot_tracks}
        res = self._refresh_mspot_catalog_sync(force_full=force)
        if not res.get("ok") and self.mspot_tracks:
            return {"ok": True, "tracks": self.mspot_tracks, "offline": True}
        return res

    def sync_mspot_smart_profile(self) -> bool:
        if not self.online or not self.tokens.get("mspot"):
            return False
        if (time.time() - self._smart_profile_loaded_at) < 300 and self.mspot_smart_profile:
            return True
        res = self._req_json("mspot/mobile_api.php?action=qlinker_sync", "mspot", "X-MSpot-Token", method="POST", body={}, timeout=6.0)
        if res.get("ok") and isinstance(res.get("smart_profile"), dict):
            self.mspot_smart_profile = res["smart_profile"]
            self._smart_profile_loaded_at = time.time()
            try:
                self.music_cache.save_catalog_snapshot(self.mspot_tracks, latest_update=self.mspot_latest_update, smart_profile=self.mspot_smart_profile)
            except Exception:
                pass
            return True
        return False

    def flush_pending_music_events(self):
        if not self.online or not self.tokens.get("mspot"):
            return
        batch = self.music_cache.take_pending_events()
        if not batch:
            return
        res = self._req_json(
            "mspot/mobile_api.php?action=sync_events",
            "mspot",
            "X-MSpot-Token",
            method="POST",
            body={"events": batch},
            timeout=6.0,
        )
        if not res.get("ok"):
            self.music_cache.restore_pending_events(batch)

    def mspot_wishlist(self, item_payload: dict | None = None) -> dict:
        if item_payload is not None:
            return self._req_json("mspot/mobile_api.php?action=wishlist", "mspot", "X-MSpot-Token", method="POST", body=item_payload, timeout=6.0)
        return self._req_json("mspot/mobile_api.php?action=wishlist", "mspot", "X-MSpot-Token", timeout=6.0)

    # --- iLearn (Non-Blocking Refresh + Offline Catalog Cache + Morning Press) ---
    def _refresh_ilearn_catalog_sync(self) -> dict:
        if self._ilearn_refreshing:
            return {"ok": bool(self.ilearn_items), "items": self.ilearn_items, "courses": self.ilearn_courses}
        self._ilearn_refreshing = True
        try:
            res = self._req_json("reader/mobile_api.php?action=catalog", "ilearn", "X-ILearn-Token", timeout=10.0)
            if res.get("ok"):
                items = res.get("items", [])
                courses = res.get("courses", [])
                with self.lock:
                    self.ilearn_items = items
                    self.ilearn_courses = courses
                    self.ilearn_loaded_at = time.time()
                try:
                    atomic_write_text(
                        ILEARN_CATALOG_CACHE,
                        json.dumps({"saved_at": time.time(), "courses": courses, "items": items}, ensure_ascii=False) + "\n",
                        keep_backup=True,
                    )
                except Exception:
                    pass
                return {"ok": True, "items": items, "courses": courses}
            return res
        finally:
            self._ilearn_refreshing = False

    def load_ilearn_catalog(self, force: bool = False, blocking: bool = False) -> dict:
        if self.ilearn_items and not blocking:
            stale = force or (time.time() - self.ilearn_loaded_at) >= 120
            if stale and self.online and self.tokens.get("ilearn") and not self._ilearn_refreshing:
                threading.Thread(target=self._refresh_ilearn_catalog_sync, daemon=True).start()
            return {"ok": True, "items": self.ilearn_items, "courses": self.ilearn_courses, "offline": not self.online}
        if not force and self.ilearn_items and (time.time() - self.ilearn_loaded_at) < 120:
            return {"ok": True, "items": self.ilearn_items, "courses": self.ilearn_courses}
        res = self._refresh_ilearn_catalog_sync()
        if not res.get("ok") and self.ilearn_items:
            return {"ok": True, "items": self.ilearn_items, "courses": self.ilearn_courses, "offline": True}
        return res

    def get_morning_press(self, force: bool = False) -> dict:
        if not force and self.morning_press and (time.time() - self.morning_press_loaded_at) < 300:
            return {"ok": True, "edition": self.morning_press, "offline_cache": not self.online}
        if self.online and self.tokens.get("ilearn"):
            res = self._req_json("reader/mobile_api.php?action=morning_press", "ilearn", "X-ILearn-Token", timeout=6.0)
            if isinstance(res, dict) and (res.get("ok") or res.get("cards") or res.get("items")):
                self.morning_press = res
                self.morning_press_loaded_at = time.time()
                try:
                    atomic_write_text(MORNING_PRESS_CACHE, json.dumps(res, ensure_ascii=False) + "\n", keep_backup=True)
                except Exception:
                    pass
                return {"ok": True, "edition": res, "offline_cache": False}
        if self.morning_press:
            return {"ok": True, "edition": self.morning_press, "offline_cache": True}
        return {"ok": False, "offline_cache": True, "error": "Morning Press not cached yet"}

    # --- Timio 48h Timeline Mirror (Read-Only from Zwanane via Gateway) ---
    def _load_timio_cache(self):
        try:
            data = load_json_with_backup(TIMIO_CACHE, {})
            if isinstance(data, dict) and isinstance(data.get("blocks"), list):
                self.timio_blocks = data["blocks"]
                self.timio_horizon_hours = int(data.get("horizon_hours") or 48)
        except Exception:
            pass

    def refresh_timio(self, force: bool = False) -> bool:
        if not force and (time.time() - self.timio_loaded_at) < 40:
            return False
        if self._timio_refreshing:
            return False
        self._timio_refreshing = True
        try:
            res = None
            if self.tokens.get("ilearn"):
                res = self._req_json("reader/mobile_api.php?action=timio", "ilearn", "X-ILearn-Token", timeout=4.0)
            if not (isinstance(res, dict) and res.get("ok")):
                try:
                    req = urllib.request.Request(self.base_url("timio_api.php"))
                    with urllib.request.urlopen(req, timeout=3.5) as resp:
                        res = json.loads(resp.read().decode("utf-8"))
                except Exception:
                    res = None
            if isinstance(res, dict) and res.get("ok") and isinstance(res.get("blocks"), list):
                with self.lock:
                    self.timio_blocks = res["blocks"]
                    self.timio_horizon_hours = int(res.get("horizon_hours") or 48)
                    self.timio_loaded_at = time.time()
                try:
                    atomic_write_text(
                        TIMIO_CACHE,
                        json.dumps({
                            "horizon_hours": self.timio_horizon_hours,
                            "cached_at_ms": int(time.time() * 1000),
                            "blocks": self.timio_blocks,
                        }, indent=2),
                        keep_backup=True,
                    )
                except Exception:
                    pass
                return True
        finally:
            self._timio_refreshing = False
        return False

    def get_timio(self, trigger_async_refresh: bool = True) -> dict:
        if trigger_async_refresh and self.online and not self._timio_refreshing and (time.time() - self.timio_loaded_at) >= 45:
            threading.Thread(target=self.refresh_timio, daemon=True).start()

        now_ms = int(time.time() * 1000)
        cap_ms = now_ms + self.timio_horizon_hours * 3600 * 1000
        cat_meta = {
            "study": ("Study", "#8B5CF6"),
            "coding": ("Build / Code", "#0EA5E9"),
            "class": ("Lecture", "#818CF8"),
            "focus": ("Deep Focus", "#F59E0B"),
            "errand": ("Errand / Task", "#10B981"),
            "rest": ("Rest / Reset", "#F472B6"),
        }
        with self.lock:
            raw_blocks = list(self.timio_blocks)

        blocks = []
        active = None
        nxt = None
        upcoming_count = 0
        for b in raw_blocks:
            st = int(b.get("start_time") or 0)
            en = int(b.get("end_time") or 0)
            status = str(b.get("status") or "scheduled")
            cat = str(b.get("category") or "study").lower()
            clabel, ccolor = cat_meta.get(cat, cat_meta["study"])
            is_sched = status == "scheduled"
            is_active = is_sched and st <= now_ms < en
            is_upcoming = is_sched and st > now_ms and st <= cap_ms
            if is_active or is_upcoming:
                upcoming_count += 1
            total = max(1, en - st)
            progress = max(0.0, min(1.0, (now_ms - st) / total))
            rem_min = max(0, int((en - now_ms + 59999) // 60000))
            entry = {
                "id": str(b.get("id") or ""),
                "title": str(b.get("title") or "Focus Block"),
                "category": cat,
                "category_label": b.get("category_label") or clabel,
                "color": b.get("color") or ccolor,
                "notes": str(b.get("notes") or ""),
                "start_time": st,
                "end_time": en,
                "status": status,
                "is_active": is_active,
                "is_upcoming": is_upcoming,
                "progress": round(progress, 4),
                "remaining_min": rem_min,
                "duration_min": max(1, int(round(total / 60000.0))),
            }
            blocks.append(entry)
            if is_active and active is None:
                active = entry
            elif is_upcoming and nxt is None:
                nxt = entry

        return {
            "ok": True,
            "source": "masterpi_timio_mirror",
            "horizon_hours": self.timio_horizon_hours,
            "server_time_ms": now_ms,
            "active": active,
            "next": nxt,
            "upcoming_count": upcoming_count,
            "is_empty": upcoming_count == 0,
            "is_running_low": upcoming_count == 1,
            "blocks": blocks,
        }

    def fetch_ilearn_note(self, doc_id: str, source: str = "") -> dict:
        qs = urllib.parse.urlencode({"action": "note_content", "id": doc_id, "source": source})
        return self._req_json(f"reader/mobile_api.php?{qs}", "ilearn", "X-ILearn-Token", timeout=8.0)

    def qlinker_query(self, raw_cmd: str) -> dict:
        """Zwanane QLinker-style strictly Read-Only knowledgebase chatbot router."""
        cmd = raw_cmd.strip()
        low = cmd.lower()

        pi_items = self.pi_lib.list_items()
        cat_res = self.load_ilearn_catalog(force=False)
        gw_ok = bool(cat_res.get("ok"))
        items = self.ilearn_items if gw_ok else []
        courses = self.ilearn_courses if gw_ok else []

        root_chips = [
            {"cmd": "cmd:courses", "label": "📚 Browse Courses"},
            {"cmd": "cmd:origin:zwanane", "label": "⚡ Zwanane"},
            {"cmd": "cmd:origin:notak", "label": "📓 NoTak"},
            {"cmd": "cmd:gnresearch", "label": "🧪 gnresearch"},
            {"cmd": "cmd:origin:okum", "label": "🎵 Okum Notes"},
            {"cmd": "cmd:recent", "label": "🕒 Recent"},
            {"cmd": "cmd:pi_library", "label": f"🍓 Pi Library ({len(pi_items)})"},
        ]

        if not cmd or low in ("menu", "menu:root", "help", "start"):
            if gw_ok:
                msg = (
                    f"QLinker ready (Read-Only). Connected to iLearn knowledgebase "
                    f"({len(items)} items across {len(courses)} courses) + {len(pi_items)} offline Pi Library docs. "
                    f"Pick a quick action or type any topic, course code, or keyword:"
                )
            elif cat_res.get("needs_pair"):
                msg = (
                    f"Gateway is online! Link Master Pi once on the Pi & QR page to unlock the full read-only iLearn knowledgebase. "
                    f"Meanwhile, your local Pi Library ({len(pi_items)} saved docs) works 100% offline:"
                )
            else:
                msg = (
                    f"Gateway is currently offline — QLinker is running in Offline Pi Library mode "
                    f"({len(pi_items)} saved notes available on your Pi). Type any keyword or browse Pi Library:"
                )
            return {
                "ok": True,
                "offline": not gw_ok and not cat_res.get("needs_pair"),
                "needs_pair": bool(cat_res.get("needs_pair")),
                "text": msg,
                "chips": root_chips,
                "cards": [],
            }

        if low == "cmd:pi_library":
            cards = [{
                "id": it["id"], "safe_id": it.get("safe_id", it["id"]), "title": it["title"], "course": it["course"],
                "category": it["category"], "extension": it["extension"], "file_name": it.get("file_name", it["title"]),
                "size": it["size"], "source": "pi_library", "offline_local": True,
                "is_text": it.get("is_text", True),
                "viewable_kind": it.get("viewable_kind") or classify_viewable_kind(it.get("extension", "md")),
                "in_pi_library": True,
            } for it in pi_items[:25]]
            txt = f"Offline Pi Library ({len(pi_items)} saved docs — always available even without Gateway):" if cards else "Pi Library is empty. Use 🍓 Add to Pi Library on any QLinker result or inside Gateway iLearn!"
            return {"ok": True, "offline": not gw_ok, "text": txt, "chips": root_chips, "cards": cards}

        if not gw_ok:
            matches = self.pi_lib.list_items(cmd)
            cards = [{
                "id": it["id"], "safe_id": it.get("safe_id", it["id"]), "title": it["title"], "course": it["course"],
                "category": it["category"], "extension": it["extension"], "file_name": it.get("file_name", it["title"]),
                "size": it["size"], "source": "pi_library", "offline_local": True,
                "is_text": it.get("is_text", True),
                "viewable_kind": it.get("viewable_kind") or classify_viewable_kind(it.get("extension", "md")),
                "in_pi_library": True,
            } for it in matches[:20]]
            txt = f"Gateway unavailable — searched local Pi Library for \"{cmd}\" ({len(cards)} match{'es' if len(cards)!=1 else ''}):"
            return {"ok": True, "offline": True, "text": txt, "chips": root_chips, "cards": cards}

        if low == "cmd:courses":
            chips = [{"cmd": f"course:{c['name']}", "label": f"{c['name']} ({c['count']})"} for c in courses[:18]]
            chips.append({"cmd": "menu:root", "label": "↩ Main Menu"})
            return {"ok": True, "text": f"Select a course to browse ({len(courses)} indexed in iLearn):", "chips": chips, "cards": []}

        if low.startswith("course:"):
            cname = cmd.split(":", 1)[1].strip()
            clow = cname.lower()
            matched = [it for it in items if (it.get("course") or "").lower() == clow]
            cards = self._format_qlinker_cards(matched[:24])
            return {
                "ok": True,
                "text": f"{cname} — showing {len(cards)} of {len(matched)} read-only documents:",
                "chips": [{"cmd": "cmd:courses", "label": "📚 All Courses"}, {"cmd": "menu:root", "label": "↩ Main Menu"}],
                "cards": cards,
            }

        if low == "cmd:gnresearch" or low.startswith("cmd:origin:"):
            orig = "gnresearch" if low == "cmd:gnresearch" else low.split(":", 2)[2].strip()
            orig_labels = {
                "zwanane": "Zwanane (Ulwazi, Notes, Lectures, Focus & Tasks)",
                "notak": "NoTak Study Vault",
                "okum": "Okum Notes",
                "gnresearch": "gnresearch Workspace Mirror",
            }
            matched = [
                it for it in items
                if (it.get("source") or "").lower() == orig
                or orig in (it.get("origin") or "").lower()
                or orig in (it.get("source_label") or "").lower()
            ]
            cards = self._format_qlinker_cards(matched[:24])
            lbl = orig_labels.get(orig, orig.title())
            return {"ok": True, "text": f"{lbl} ({len(matched)} read-only items):", "chips": root_chips, "cards": cards}

        if low == "cmd:recent":
            sorted_it = sorted(items, key=lambda x: x.get("updated_at") or 0, reverse=True)
            cards = self._format_qlinker_cards(sorted_it[:18])
            return {"ok": True, "text": "Most recently updated iLearn documents (Read-Only):", "chips": root_chips, "cards": cards}

        tokens = [t for t in re.split(r"\s+", low) if len(t) >= 2]
        scored = []
        for it in items:
            title = (it.get("title") or "").lower()
            course = (it.get("course") or "").lower()
            cat = (it.get("category") or "").lower()
            fname = (it.get("file_name") or "").lower()
            hay = f"{title} {course} {cat} {fname}"
            score = 0
            if low in title:
                score += 12
            if low in course:
                score += 8
            for tok in tokens:
                if tok in title:
                    score += 5
                elif tok in course:
                    score += 3
                elif tok in hay:
                    score += 1
            if score > 0:
                scored.append((score, it))
        scored.sort(key=lambda x: (-x[0], -(x[1].get("updated_at") or 0)))
        top_cards = self._format_qlinker_cards([x[1] for x in scored[:20]])
        txt = f"Found {len(scored)} iLearn match{'es' if len(scored)!=1 else ''} for \"{cmd}\" (showing top {len(top_cards)}, Read-Only):" if scored else f"No matches in iLearn for \"{cmd}\". Try a course code (e.g. SCS 2211), topic, or browse courses:"
        return {"ok": True, "text": txt, "chips": root_chips, "cards": top_cards}

    def _format_qlinker_cards(self, items: list[dict]) -> list[dict]:
        saved = self.pi_lib.saved_ids()
        cards = []
        for it in items:
            ext = str(it.get("extension") or "").lower().lstrip(".")
            if not ext and it.get("file_name") and "." in it["file_name"]:
                ext = it["file_name"].rsplit(".", 1)[-1].lower()
            is_virtual = bool(it.get("is_virtual"))
            is_note = is_virtual or ext in TEXT_EXTS or (it.get("category") == "Notes" and ext in ("", "md", "txt"))
            eff_ext = ext or ("md" if is_note else "bin")
            doc_id = str(it.get("id", ""))
            cards.append({
                "id": doc_id,
                "title": it.get("title") or it.get("file_name") or "Untitled",
                "file_name": it.get("file_name") or f"{(it.get('title') or 'document')[:60]}.{eff_ext}",
                "course": it.get("course") or "General",
                "category": it.get("category") or "Material",
                "source": it.get("source") or "ilearn",
                "extension": eff_ext,
                "size": int(it.get("size") or 0),
                "is_text": is_note,
                "is_virtual": is_virtual,
                "viewable_kind": classify_viewable_kind(eff_ext, is_virtual=is_virtual),
                "in_pi_library": doc_id in saved,
                "offline_local": False,
            })
        return cards

    def get_ilearn_meta(self, doc_id: str, source: str = "") -> dict | None:
        if not self.ilearn_items:
            self.load_ilearn_catalog(force=False)
        src_low = str(source or "").strip().lower()
        fallback = None
        for it in self.ilearn_items:
            if str(it.get("id", "")) == str(doc_id):
                if not src_low or str(it.get("source") or "").strip().lower() == src_low:
                    return self._format_qlinker_cards([it])[0]
                if fallback is None:
                    fallback = it
        return self._format_qlinker_cards([fallback])[0] if fallback else None

    def import_ilearn_to_pi_library(self, doc_id: str, source: str = "", meta_hint: dict | None = None) -> dict:
        tok = self.tokens.get("ilearn", "")
        if not tok:
            return {"ok": False, "needs_pair": True, "error": "Pair Master Pi with Gateway first."}
        meta = self.get_ilearn_meta(doc_id, source) or {}
        if isinstance(meta_hint, dict):
            for k in ("title", "course", "category", "extension", "file_name", "source", "is_text", "is_virtual"):
                if not meta.get(k) and meta_hint.get(k) is not None:
                    meta[k] = meta_hint[k]
        meta["id"] = doc_id
        src = str(source or meta.get("source") or "ilearn")
        meta["source"] = src

        # Prefer note_content for virtual/markdown notes; binary download_file otherwise
        if meta.get("is_virtual") or (meta.get("is_text") and meta.get("extension") in ("md", "markdown", "")):
            note_res = self.fetch_ilearn_note(doc_id, src)
            if note_res.get("ok") or note_res.get("success"):
                content = str(note_res.get("content") or "")
                meta["extension"] = meta.get("extension") or "md"
                meta["file_name"] = meta.get("file_name") or f"{meta.get('title', 'note')[:60]}.{meta['extension']}"
                return self.pi_lib.save_raw_item(content.encode("utf-8"), meta)

        # Fetch raw binary from Gateway with strict 25 MB cap
        qs = urllib.parse.urlencode({"action": "download_file", "id": doc_id, "source": src})
        req = urllib.request.Request(
            self.base_url(f"reader/mobile_api.php?{qs}"),
            headers={"X-ILearn-Token": tok, "X-Device-Id": "master_pi4_headless"},
        )
        try:
            with urllib.request.urlopen(req, timeout=25.0) as resp:
                chunks = []
                total = 0
                while True:
                    chunk = resp.read(65536)
                    if not chunk:
                        break
                    total += len(chunk)
                    if total > PI_LIB_MAX_BYTES:
                        return {"ok": False, "error": "File exceeds 25 MB Pi Library cap."}
                    chunks.append(chunk)
                raw_bytes = b"".join(chunks)
                cd = resp.headers.get("Content-Disposition") or ""
                m = re.search(r'filename="?([^";]+)"?', cd)
                if m and not meta.get("file_name"):
                    meta["file_name"] = m.group(1).strip()
                if not meta.get("extension") and meta.get("file_name") and "." in meta["file_name"]:
                    meta["extension"] = meta["file_name"].rsplit(".", 1)[-1].lower()
                return self.pi_lib.save_raw_item(raw_bytes, meta)
        except urllib.error.HTTPError as e:
            # Fallback to note_content if stream returned 404/400 on a virtual note
            note_res = self.fetch_ilearn_note(doc_id, src)
            if note_res.get("ok") or note_res.get("success"):
                content = str(note_res.get("content") or "")
                meta["extension"] = meta.get("extension") or "md"
                return self.pi_lib.save_raw_item(content.encode("utf-8"), meta)
            return {"ok": False, "error": f"Gateway returned HTTP {e.code} while importing file."}
        except Exception as e:
            return {"ok": False, "offline": True, "error": f"Gateway unreachable while saving to Pi Library ({e})."}

    # --- Cannai's mRead (Named Courses + Cross-Device Persistent History + Local Offline Mirror) ---
    def _load_mread_cache(self) -> dict:
        data = load_json_with_backup(MREAD_HIST_CACHE, {"sessions": [], "threads": {}})
        if not isinstance(data, dict):
            return {"sessions": [], "threads": {}}
        data.setdefault("sessions", [])
        data.setdefault("threads", {})
        return data

    def _save_mread_cache(self, cache: dict):
        # Cap cached threads to latest 40 to keep SD writes light
        threads = cache.get("threads", {})
        if len(threads) > 40:
            keep = {s.get("id") for s in (cache.get("sessions") or [])[:40]}
            cache["threads"] = {k: v for k, v in threads.items() if k in keep}
        atomic_write_text(MREAD_HIST_CACHE, json.dumps(cache, ensure_ascii=False) + "\n", keep_backup=True)

    def load_mread_courses(self, force: bool = False) -> dict:
        if not force and self.mread_courses and (time.time() - self.mread_loaded_at) < 180:
            total = sum(int(c.get("doc_count", 0)) for c in self.mread_courses)
            return {"ok": True, "courses": self.mread_courses, "total_docs": total}
        res = self._req_json("mread/mobile_api.php?action=courses", "mread", "X-MRead-Token", timeout=8.0)
        if res.get("ok"):
            fixed = []
            for c in res.get("courses", []):
                slug = str(c.get("slug") or "")
                lbl = str(c.get("label") or c.get("course") or c.get("name") or "").strip()
                if not lbl and slug:
                    lbl = slug.replace("_", " ").title()
                fixed.append({
                    "slug": slug,
                    "label": lbl,
                    "course": lbl,
                    "course_code": str(c.get("course_code") or ""),
                    "doc_count": int(c.get("doc_count") or 0),
                })
            self.mread_courses = fixed
            self.mread_loaded_at = time.time()
            return {"ok": True, "courses": fixed, "total_docs": int(res.get("total_docs") or sum(x["doc_count"] for x in fixed))}
        return res

    def mread_list_sessions(self) -> dict:
        res = self._req_json("mread/mobile_api.php?action=sessions", "mread", "X-MRead-Token", timeout=8.0)
        if res.get("ok"):
            cache = self._load_mread_cache()
            cache["sessions"] = res.get("sessions", [])
            self._save_mread_cache(cache)
            return {"ok": True, "sessions": cache["sessions"], "offline_cache": False}
        cache = self._load_mread_cache()
        if cache.get("sessions"):
            return {"ok": True, "sessions": cache["sessions"], "offline_cache": True}
        return res

    def mread_get_session(self, session_id: str) -> dict:
        qs = urllib.parse.urlencode({"action": "session", "id": session_id})
        res = self._req_json(f"mread/mobile_api.php?{qs}", "mread", "X-MRead-Token", timeout=8.0)
        if res.get("ok"):
            cache = self._load_mread_cache()
            cache["threads"][session_id] = {"session": res.get("session"), "messages": res.get("messages", [])}
            self._save_mread_cache(cache)
            return {"ok": True, "session": res.get("session"), "messages": res.get("messages", []), "offline_cache": False}
        cache = self._load_mread_cache()
        cached = cache.get("threads", {}).get(session_id)
        if cached:
            return {"ok": True, "session": cached.get("session"), "messages": cached.get("messages", []), "offline_cache": True}
        return res

    def mread_new_session(self, course_filter: str = "__ALL__", title: str = "") -> dict:
        res = self._req_json(
            "mread/mobile_api.php?action=new_session",
            "mread",
            "X-MRead-Token",
            method="POST",
            body={"course_filter": course_filter, "title": title},
            timeout=8.0,
        )
        if res.get("ok"):
            cache = self._load_mread_cache()
            cache["sessions"] = res.get("sessions", cache["sessions"])
            sess = res.get("session") or {}
            if sess.get("id"):
                cache["threads"][sess["id"]] = {"session": sess, "messages": []}
            self._save_mread_cache(cache)
        return res

    def mread_delete_session(self, session_id: str) -> dict:
        res = self._req_json(
            "mread/mobile_api.php?action=delete_session",
            "mread",
            "X-MRead-Token",
            method="POST",
            body={"id": session_id},
            timeout=8.0,
        )
        if res.get("ok"):
            cache = self._load_mread_cache()
            cache["sessions"] = res.get("sessions", [s for s in cache["sessions"] if s.get("id") != session_id])
            cache["threads"].pop(session_id, None)
            self._save_mread_cache(cache)
        return res

    def mread_update_session(self, session_id: str, title: str | None = None, pinned: int | None = None) -> dict:
        payload: dict = {"id": session_id}
        if title is not None:
            payload["title"] = title
        if pinned is not None:
            payload["pinned"] = 1 if pinned else 0
        res = self._req_json(
            "mread/mobile_api.php?action=update_session",
            "mread",
            "X-MRead-Token",
            method="POST",
            body=payload,
            timeout=8.0,
        )
        if res.get("ok") and isinstance(res.get("sessions"), list):
            cache = self._load_mread_cache()
            cache["sessions"] = res["sessions"]
            self._save_mread_cache(cache)
        return res

    def mread_pic_get(self, prompt: str = "", course_filter: str = "__ALL__", mode: str = "auto", message_id: int = 0, citations: list | None = None) -> dict:
        return self._req_json(
            "mread/mobile_api.php?action=pic_get",
            "mread",
            "X-MRead-Token",
            method="POST",
            body={
                "prompt": prompt,
                "course_filter": course_filter,
                "mode": mode,
                "message_id": int(message_id or 0),
                "citations": citations or [],
            },
            timeout=15.0,
        )

    def mread_quiz(self, course_filter: str = "__ALL__", session_id: str = "", topic: str = "") -> dict:
        res = self._req_json(
            "mread/mobile_api.php?action=quiz",
            "mread",
            "X-MRead-Token",
            method="POST",
            body={"course_filter": course_filter, "session_id": session_id, "topic": topic},
            timeout=55.0,
        )
        if res.get("ok"):
            cache = self._load_mread_cache()
            if isinstance(res.get("sessions"), list):
                cache["sessions"] = res["sessions"]
            sid = str(res.get("session_id") or session_id or "")
            if sid and res.get("quiz"):
                th = cache["threads"].get(sid) or {"session": res.get("session") or {"id": sid}, "messages": []}
                th["session"] = res.get("session") or th["session"]
                now_iso = time.strftime("%Y-%m-%dT%H:%M:%S")
                th["messages"].append({
                    "id": res.get("message_id", 0),
                    "role": "assistant",
                    "msg_type": "quiz",
                    "content": res["quiz"].get("quiz_title", "5Q Quiz"),
                    "quiz": res["quiz"],
                    "citations": res.get("citations", []),
                    "created_at": now_iso,
                })
                cache["threads"][sid] = th
            self._save_mread_cache(cache)
        return res

    def mread_submit_quiz(self, attempt_id: int, answers: list) -> dict:
        res = self._req_json(
            "mread/mobile_api.php?action=submit_quiz",
            "mread",
            "X-MRead-Token",
            method="POST",
            body={"attempt_id": int(attempt_id), "answers": answers},
            timeout=12.0,
        )
        if res.get("ok") and isinstance(res.get("sessions"), list):
            cache = self._load_mread_cache()
            cache["sessions"] = res["sessions"]
            self._save_mread_cache(cache)
        return res

    def ask_mread(self, prompt: str, course_filter: str = "__ALL__", history: list | None = None, session_id: str = "", pics_mode: str = "auto") -> dict:
        res = self._req_json(
            "mread/mobile_api.php?action=ask",
            "mread",
            "X-MRead-Token",
            method="POST",
            body={
                "prompt": prompt,
                "course_filter": course_filter,
                "session_id": session_id,
                "history": history or [],
                "pics_mode": pics_mode or "auto",
            },
            timeout=55.0,
        )
        if res.get("ok"):
            cache = self._load_mread_cache()
            if isinstance(res.get("sessions"), list):
                cache["sessions"] = res["sessions"]
            sid = str(res.get("session_id") or session_id or "")
            if sid:
                th = cache["threads"].get(sid) or {"session": res.get("session") or {"id": sid}, "messages": []}
                th["session"] = res.get("session") or th["session"]
                now_iso = time.strftime("%Y-%m-%dT%H:%M:%S")
                th["messages"].append({"role": "user", "content": prompt, "citations": [], "images": [], "created_at": now_iso})
                th["messages"].append({
                    "id": res.get("message_id", 0),
                    "role": "assistant",
                    "content": res.get("answer", ""),
                    "citations": res.get("citations", []),
                    "images": res.get("images", []),
                    "model": res.get("model", ""),
                    "created_at": now_iso,
                })
                cache["threads"][sid] = th
            self._save_mread_cache(cache)
        return res

    def _watchdog_loop(self):
        time.sleep(0.8)
        self.discover_gateway()
        while True:
            if self.ping() and self.tokens:
                if self.tokens.get("mspot"):
                    if not self.mspot_tracks or (time.time() - self.mspot_loaded_at) >= 180:
                        self.load_mspot_catalog(force=False, blocking=False)
                    self.flush_pending_music_events()
                    self.sync_mspot_smart_profile()
                if self.tokens.get("ilearn"):
                    if not self.ilearn_items or (time.time() - self.ilearn_loaded_at) >= 180:
                        self.load_ilearn_catalog(force=False, blocking=False)
                    if (time.time() - self.morning_press_loaded_at) >= 600:
                        self.get_morning_press(force=False)
                if self.tokens.get("mread") and not self.mread_courses:
                    self.load_mread_courses()
            time.sleep(35.0)

    def status(self) -> dict:
        mread_docs = sum(int(c.get("doc_count", 0)) for c in self.mread_courses)
        return {
            "online": self.online,
            "gateway_ip": self.gateway_ip,
            "gateway_url": self.base_url(),
            "wifi_ssid": self.wifi_ssid,
            "paired_any": bool(self.tokens),
            "paired": {k: bool(self.tokens.get(k)) for k in ("mspot", "ilearn", "mread")},
            "counts": {
                "mspot": len(self.mspot_tracks),
                "ilearn": len(self.ilearn_items),
                "ilearn_courses": len(self.ilearn_courses),
                "mread_courses": len(self.mread_courses),
                "mread_docs": mread_docs,
            },
            "music_cache": self.music_cache.stats(),
        }


# ==============================================================================
# RESILIENT OKUM MUSIC ENGINE OVER MPV JSON IPC (TRUE PROGRESS + INSTANT EOF)
# ==============================================================================

class OkumMpvEngine:
    """
    Event-driven headless mpv engine using Unix JSON IPC:
      - Instant (<50ms) EOF auto-advance via real `end-file` events (reason == "eof")
      - True decoder-driven `time-pos`, `duration`, `pause`, `paused-for-cache`
      - Auto-retry once on transient stream errors, then skip cleanly without hanging
      - Auto-respawns mpv daemon if killed, preserving full Okum queue/history/shuffle
      - Full Okum player semantics: Up Next priority queue, Cosmic Shuffle (artist
        diversification), 50-track history, Prev >3s restart, Loop All/One/Off, Scrub
    """

    def __init__(self, gw: GatewayHub):
        self.gw = gw
        self.cache = gw.music_cache
        self.lock = threading.RLock()
        self.ipc_write_lock = threading.Lock()
        self.sock_path = MPV_SOCK_PATH

        # Okum Music State (persisted across reboots in config.json)
        saved_state = gw.config.get("music_state") if isinstance(gw.config.get("music_state"), dict) else {}
        self.play_state: str = "stopped"  # stopped | playing | paused
        self.current_playlist: list[str] = []
        self.current_index: int = -1
        self.up_next_queue: list[str] = [str(i) for i in (saved_state.get("up_next_queue") or [])[:50]]
        self.history_stack: list[str] = [str(i) for i in (saved_state.get("history_stack") or [])[-50:]]
        self.current_track: dict | None = None
        last_tid = str(saved_state.get("last_track_id") or "")
        if last_tid and last_tid in gw.mspot_by_id:
            self.current_track = gw.mspot_by_id[last_tid]
        self.is_shuffle: bool = bool(saved_state.get("shuffle", False))
        self.is_smart_flow: bool = bool(saved_state.get("smart_flow", False)) and not self.is_shuffle
        self.loop_mode: str = str(saved_state.get("loop_mode") or "all")
        if self.loop_mode not in ("all", "one", "off"):
            self.loop_mode = "all"
        self.active_category: str = str(saved_state.get("active_category") or "").strip().lower()
        self.category_played: set[str] = set(str(i) for i in (saved_state.get("category_played") or [])[:500])
        self.playing_from_cache: bool = False
        self.status_notice: str = ""

        # True Real-Time Decoder Telemetry (updated by mpv JSON IPC observer)
        self.mpv_time_pos: float = 0.0
        self.mpv_duration: float = 0.0
        self.mpv_paused: bool = False
        self.mpv_buffering: bool = False
        self.mpv_core_idle: bool = True
        self.last_pos_wall: float = 0.0
        self.load_gen: int = 0
        self._recovery_gen: int = -1
        self.retry_count: int = 0
        self.last_error: str = ""

        self.mpv_proc: subprocess.Popen | None = None
        self.ipc_sock: socket.socket | None = None
        self._req_id = 100

        threading.Thread(target=self._ipc_supervisor_loop, daemon=True).start()
        threading.Thread(target=self._stall_watchdog_loop, daemon=True).start()

    def _persist_music_state(self):
        with self.lock:
            self.gw.config["music_state"] = {
                "up_next_queue": self.up_next_queue[:50],
                "history_stack": self.history_stack[-50:],
                "last_track_id": str(self.current_track["id"]) if self.current_track else "",
                "shuffle": self.is_shuffle,
                "smart_flow": self.is_smart_flow,
                "loop_mode": self.loop_mode,
                "active_category": self.active_category,
                "category_played": list(self.category_played)[-400:],
            }
        threading.Thread(target=self.gw.save_config, daemon=True).start()

    def _spawn_mpv(self):
        # Clean up any legacy cvlc or dead mpv socket
        try:
            subprocess.run(["pkill", "-x", "vlc"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=2)
        except Exception:
            pass
        if self.mpv_proc is not None and self.mpv_proc.poll() is None:
            return
        try:
            if os.path.exists(self.sock_path):
                os.unlink(self.sock_path)
        except Exception:
            pass

        self.mpv_proc = subprocess.Popen(
            [
                "mpv",
                "--no-video",
                "--idle=yes",
                "--ao=pulse",
                "--audio-display=no",
                "--cache=yes",
                "--demuxer-max-bytes=16MiB",
                "--demuxer-readahead-secs=20",
                "--force-seekable=yes",
                "--network-timeout=15",
                f"--input-ipc-server={self.sock_path}",
                "--really-quiet",
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            env=os.environ.copy(),
        )
        for _ in range(40):
            if os.path.exists(self.sock_path):
                return
            time.sleep(0.1)

    def _send_ipc(self, cmd: list) -> bool:
        with self.ipc_write_lock:
            sock = self.ipc_sock
            if sock is None:
                return False
            self._req_id += 1
            msg = json.dumps({"command": cmd, "request_id": self._req_id}) + "\n"
            try:
                sock.sendall(msg.encode("utf-8"))
                return True
            except Exception:
                return False

    def _ipc_supervisor_loop(self):
        while True:
            try:
                self._spawn_mpv()
                s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
                s.settimeout(3.0)
                s.connect(self.sock_path)
                s.settimeout(None)
                with self.ipc_write_lock:
                    self.ipc_sock = s

                # Subscribe to real-time decoder properties
                for obs_id, prop in (
                    (1, "time-pos"),
                    (2, "duration"),
                    (3, "pause"),
                    (4, "paused-for-cache"),
                    (5, "core-idle"),
                ):
                    self._send_ipc(["observe_property", obs_id, prop])

                buf = b""
                while True:
                    chunk = s.recv(4096)
                    if not chunk:
                        break
                    buf += chunk
                    while b"\n" in buf:
                        line, buf = buf.split(b"\n", 1)
                        line = line.strip()
                        if not line:
                            continue
                        try:
                            ev = json.loads(line.decode("utf-8", errors="ignore"))
                            self._handle_mpv_event(ev)
                        except Exception:
                            pass
            except Exception:
                pass
            finally:
                with self.ipc_write_lock:
                    if self.ipc_sock:
                        try: self.ipc_sock.close()
                        except Exception: pass
                        self.ipc_sock = None
                time.sleep(0.6)

    def _handle_mpv_event(self, ev: dict):
        event = ev.get("event")
        if event == "property-change":
            name = ev.get("name")
            val = ev.get("data")
            with self.lock:
                if name == "time-pos":
                    if isinstance(val, (int, float)) and val >= 0:
                        self.mpv_time_pos = float(val)
                        self.last_pos_wall = time.monotonic()
                elif name == "duration":
                    if isinstance(val, (int, float)) and val > 0:
                        self.mpv_duration = float(val)
                        if self.current_track:
                            self.current_track["duration_sec"] = round(float(val), 2)
                elif name == "pause":
                    self.mpv_paused = bool(val)
                    if self.play_state != "stopped":
                        self.play_state = "paused" if self.mpv_paused else "playing"
                        self.last_pos_wall = time.monotonic()
                elif name == "paused-for-cache":
                    self.mpv_buffering = bool(val)
                elif name == "core-idle":
                    self.mpv_core_idle = bool(val)
            return

        if event == "file-loaded":
            with self.lock:
                self.retry_count = 0
                self.last_error = ""
                self.mpv_buffering = False
                self.last_pos_wall = time.monotonic()
            return

        if event == "end-file":
            reason = str(ev.get("reason") or "")
            with self.lock:
                gen = self.load_gen
                active = (self.play_state != "stopped" and self.current_track is not None)
                curr_id = str(self.current_track["id"]) if self.current_track else ""
            if not active:
                return
            if reason == "eof":
                threading.Thread(target=self._handle_eof_advance, args=(gen,), daemon=True).start()
            elif reason == "error":
                threading.Thread(target=self._handle_stream_error, args=(gen, curr_id), daemon=True).start()

    def _handle_eof_advance(self, expected_gen: int):
        with self.lock:
            if expected_gen != self.load_gen or self.play_state == "stopped" or not self.current_track:
                return
            if self.loop_mode == "one":
                tid = str(self.current_track["id"])
                self.play_music(tid, push_history=False)
                return
        self.music_control("next")

    def _handle_stream_error(self, expected_gen: int, failed_id: str):
        time.sleep(1.0)
        with self.lock:
            if expected_gen != self.load_gen or self.play_state == "stopped":
                return
            if self.retry_count < 1 and failed_id:
                self.retry_count += 1
                self.last_error = "Stream hiccup — retrying track..."
                self.play_music(failed_id, push_history=False, keep_retry=True)
                return
            self.retry_count = 0
            self.last_error = "Skipped unplayable stream"
        self.music_control("next")

    def _stall_watchdog_loop(self):
        """Safety net if an HTTP stream silently hangs without sending TCP FIN/EOF (fires at most once per load_gen)."""
        while True:
            time.sleep(3.0)
            with self.lock:
                if self.play_state != "playing" or not self.current_track:
                    continue
                if self.mpv_paused:
                    continue
                gen = self.load_gen
                if gen == self._recovery_gen:
                    continue
                stalled_for = time.monotonic() - self.last_pos_wall if self.last_pos_wall else 0.0
                dur = self.effective_duration_sec()
                pos = self.mpv_time_pos
                # If near end of track and mpv went idle, advance cleanly
                if self.mpv_core_idle and dur > 5 and pos >= (dur - 2.0) and stalled_for > 4.0:
                    self._recovery_gen = gen
                    threading.Thread(target=self._handle_eof_advance, args=(gen,), daemon=True).start()
                # If buffering/stuck completely for > 20s, trigger error recovery once
                elif stalled_for > 20.0 and (self.mpv_buffering or self.mpv_core_idle):
                    self._recovery_gen = gen
                    tid = str(self.current_track["id"])
                    threading.Thread(target=self._handle_stream_error, args=(gen, tid), daemon=True).start()

    def effective_duration_sec(self) -> float:
        if self.mpv_duration > 0:
            return round(self.mpv_duration, 2)
        if self.current_track:
            return normalize_duration_sec(self.current_track.get("duration_sec") or self.current_track.get("duration"))
        return 0.0

    def query_tracks(self, q: str = "", filt: str = "all", category: str = "", limit: int = 50, offset: int = 0) -> dict:
        """Ultra-fast (<15ms) pre-indexed music search across all 5,300+ tracks + 500-song Pi rolling cache."""
        res = self.gw.load_mspot_catalog(force=False, blocking=False)
        if not res.get("ok") and not self.gw.mspot_tracks:
            return res

        q_low = q.strip().lower()
        q_tokens = [tok for tok in q_low.split() if tok]
        cat_low = category.strip().lower()

        with self.gw.lock:
            index_snap = list(self.gw.mspot_index)
            cats_snap = list(self.gw.mspot_categories)

        cached_ids = self.cache.cached_id_set()
        pinned_ids = self.cache.pinned_id_set()
        smart_only_count = max(0, len(cached_ids) - len(pinned_ids))

        counts = {
            "all": len(index_snap),
            "offline": len(cached_ids),
            "cached": smart_only_count,
            "pinned": len(pinned_ids),
            "favorites": 0,
            "most_played": 0,
            "recent": 0,
        }

        matched: list[dict] = []
        for tid, hay, tr in index_snap:
            is_fav = bool(tr.get("is_favorite"))
            plays = int(tr.get("play_count") or 0)
            has_rec = bool(tr.get("last_played_at"))
            if is_fav:
                counts["favorites"] += 1
            if plays > 0:
                counts["most_played"] += 1
            if has_rec:
                counts["recent"] += 1

            # Category filter
            if cat_low and cat_low != "all" and tr.get("category", "other") != cat_low:
                continue

            # Tab filter
            if filt == "offline":
                if tid not in cached_ids:
                    continue
            elif filt == "cached":
                if tid not in cached_ids or tid in pinned_ids:
                    continue
            elif filt == "pinned":
                if tid not in pinned_ids:
                    continue
            elif filt == "favorites":
                if not is_fav:
                    continue
            elif filt == "most_played":
                if plays <= 0:
                    continue
            elif filt == "recent":
                if not has_rec:
                    continue

            # Fast pre-lowercased multi-token substring match
            if q_tokens:
                ok_match = True
                for tok in q_tokens:
                    if tok not in hay:
                        ok_match = False
                        break
                if not ok_match:
                    continue

            matched.append(tr)

        if filt == "most_played":
            matched.sort(key=lambda t: (-int(t.get("play_count") or 0), str(t.get("title") or "").lower()))
        elif filt == "recent":
            matched.sort(key=lambda t: str(t.get("last_played_at") or ""), reverse=True)
        elif filt in ("offline", "cached", "pinned"):
            with self.cache.lock:
                entries = dict(self.cache.entries)
            matched.sort(key=lambda t: float((entries.get(str(t["id"])) or {}).get("cached_at", 0.0)), reverse=True)

        page_slice = []
        for tr in matched[offset : offset + limit]:
            tid = str(tr["id"])
            item = dict(tr)
            item["local_status"] = 2 if tid in pinned_ids else (1 if tid in cached_ids else 0)
            page_slice.append(item)

        return {
            "ok": True,
            "offline": not self.gw.online,
            "total": len(matched),
            "offset": offset,
            "limit": limit,
            "counts": counts,
            "categories": cats_snap,
            "cache": self.cache.stats(),
            "tracks": page_slice,
        }

    def _record_gateway_event(self, ev: dict):
        if not self.gw.online or not self.gw.tokens.get("mspot"):
            self.cache.queue_event(ev)
            return
        res = self.gw._req_json(
            "mspot/mobile_api.php?action=sync_events",
            "mspot",
            "X-MSpot-Token",
            method="POST",
            body={"events": [ev]},
            timeout=4.0,
        )
        if not res.get("ok"):
            self.cache.queue_event(ev)

    def _playable_ids(self, base_ids: list[str] | None = None) -> list[str]:
        """Returns playable track IDs; automatically pivots to local cached/pinned songs when PC/Gateway is offline."""
        if base_ids is not None:
            pool = list(base_ids)
        else:
            with self.gw.lock:
                pool = [str(t["id"]) for t in self.gw.mspot_tracks]
        if not self.gw.online:
            cached = self.cache.cached_id_set()
            return [tid for tid in pool if tid in cached]
        return pool

    def play_music(
        self,
        track_id: str,
        playlist_ids: list[str] | None = None,
        push_history: bool = True,
        keep_retry: bool = False,
        category: str | None = None,
    ) -> dict:
        if not self.gw.mspot_tracks:
            r = self.gw.load_mspot_catalog(blocking=True)
            if not r.get("ok") and not self.gw.mspot_tracks:
                return r

        tid = str(track_id)
        with self.gw.lock:
            track = self.gw.mspot_by_id.get(tid)
        if not track:
            return {"ok": False, "error": "Track not found."}

        # 1. Local-First Resolution (500-Song Rolling Pi Cache -> works 100% offline with PC OFF!)
        local_audio = self.cache.get_local_audio_path(tid)
        stream_target = ""
        from_cache = False

        if local_audio is not None:
            stream_target = str(local_audio)
            from_cache = True
            self.cache.touch_lru(tid)
        else:
            tok = self.gw.tokens.get("mspot", "")
            if not tok:
                return {"ok": False, "needs_pair": True, "error": "Link Master Pi with Gateway on Pi & QR first."}
            if not self.gw.online:
                return {"ok": False, "offline": True, "error": "PC is offline and this song isn't in your Pi 500-song cache yet. Switch to Offline tab!"}
            qs = urllib.parse.urlencode({"action": "stream", "id": tid, "token": tok})
            stream_target = self.gw.base_url(f"mspot/mobile_api.php?{qs}")
            # Strictly auto-cache ON PLAY (rolling 500 cap, never pre-fills unplayed tracks!)
            art_qs = urllib.parse.urlencode({"id": tid})
            art_url = self.gw.base_url(f"mspot/art.php?{art_qs}")
            self.cache.cache_track_async(
                track=track,
                stream_url=stream_target,
                art_url=art_url,
                headers={"X-MSpot-Token": tok, "X-Device-Id": "master_pi4_headless"},
                pin=False,
            )

        # Ensure mpv IPC socket is live BEFORE mutating playback state (fixes play_state desync bug!)
        for _ in range(15):
            if self.ipc_sock is not None:
                break
            time.sleep(0.1)

        self._send_ipc(["set_property", "pause", False])
        ok = self._send_ipc(["loadfile", stream_target, "replace"])
        if not ok:
            with self.lock:
                self.last_error = "mpv audio engine starting up — please tap play again."
            return {"ok": False, "error": "mpv audio engine starting up — please tap play again."}

        with self.lock:
            if push_history and self.current_track and str(self.current_track.get("id")) != tid:
                self.history_stack.append(str(self.current_track["id"]))
                if len(self.history_stack) > 50:
                    self.history_stack.pop(0)

            # Explicit Category-First Scope handling (just like MSpot Mobile v1.5)
            if category is not None:
                cat_norm = str(category).strip().lower()
                if cat_norm and cat_norm != "all":
                    if cat_norm != self.active_category:
                        self.active_category = cat_norm
                        self.category_played = {tid}
                    else:
                        self.category_played.add(tid)
                else:
                    self.active_category = ""
                    self.category_played.clear()
            elif self.active_category:
                if str(track.get("category") or "other").lower() == self.active_category:
                    self.category_played.add(tid)

            if playlist_ids:
                self.current_playlist = [str(i) for i in playlist_ids if str(i) in self.gw.mspot_by_id]
            elif not self.current_playlist:
                self.current_playlist = [str(t["id"]) for t in self.gw.mspot_tracks]
            try:
                self.current_index = self.current_playlist.index(tid)
            except ValueError:
                self.current_index = 0

            self.load_gen += 1
            self._recovery_gen = -1
            if not keep_retry:
                self.retry_count = 0
                self.last_error = ""
            self.status_notice = ""
            self.playing_from_cache = from_cache
            tr_copy = dict(track)
            tr_copy["local_status"] = self.cache.get_local_status(tid)
            self.current_track = tr_copy
            self.play_state = "playing"
            self.mpv_paused = False
            self.mpv_buffering = not from_cache
            self.mpv_time_pos = 0.0
            self.mpv_duration = normalize_duration_sec(track.get("duration_sec") or track.get("duration"))
            self.last_pos_wall = time.monotonic()

        self._persist_music_state()
        ev = {"type": "play", "track_id": tid, "played_at": time.strftime("%Y-%m-%dT%H:%M:%S")}
        threading.Thread(target=self._record_gateway_event, args=(ev,), daemon=True).start()
        return {"ok": True, "track": tr_copy, "from_cache": from_cache, "status": self.music_status()}

    def pin_track(self, track_id: str) -> dict:
        tid = str(track_id)
        with self.gw.lock:
            track = self.gw.mspot_by_id.get(tid)
        if not track:
            return {"ok": False, "error": "Track not found"}
        if self.cache.get_local_status(tid) == 2:
            return {"ok": True, "status": 2, "cache": self.cache.stats()}
        tok = self.gw.tokens.get("mspot", "")
        if not self.cache.get_local_audio_path(tid) and (not tok or not self.gw.online):
            return {"ok": False, "error": "Gateway must be online to pin an uncached track"}
        qs = urllib.parse.urlencode({"action": "stream", "id": tid, "token": tok})
        stream_url = self.gw.base_url(f"mspot/mobile_api.php?{qs}")
        art_url = self.gw.base_url(f"mspot/art.php?{urllib.parse.urlencode({'id': tid})}")
        self.cache.cache_track_async(
            track=track,
            stream_url=stream_url,
            art_url=art_url,
            headers={"X-MSpot-Token": tok, "X-Device-Id": "master_pi4_headless"},
            pin=True,
        )
        return {"ok": True, "pinning": True, "cache": self.cache.stats()}

    def add_up_next(self, track_id: str) -> dict:
        if str(track_id) not in self.gw.mspot_by_id:
            return {"ok": False, "error": "Track not found"}
        with self.lock:
            self.up_next_queue.append(str(track_id))
            count = len(self.up_next_queue)
        self._persist_music_state()
        return {"ok": True, "up_next_count": count}

    def clear_up_next(self) -> dict:
        with self.lock:
            self.up_next_queue.clear()
        self._persist_music_state()
        return {"ok": True, "up_next_count": 0}

    def clear_category_scope(self) -> dict:
        with self.lock:
            self.active_category = ""
            self.category_played.clear()
        self._persist_music_state()
        return {"ok": True, "status": self.music_status()}

    def toggle_favorite(self, track_id: str | None = None) -> dict:
        with self.lock:
            tid = str(track_id or (self.current_track.get("id") if self.current_track else ""))
        with self.gw.lock:
            tr = self.gw.mspot_by_id.get(tid)
            if not tid or not tr:
                return {"ok": False, "error": "No track selected"}
            new_val = 0 if tr.get("is_favorite") else 1
            tr["is_favorite"] = new_val
        with self.lock:
            if self.current_track and str(self.current_track.get("id")) == tid:
                self.current_track["is_favorite"] = new_val
        threading.Thread(
            target=self._record_gateway_event,
            args=({"type": "favorite", "track_id": tid, "is_favorite": new_val},),
            daemon=True,
        ).start()
        return {"ok": True, "id": tid, "is_favorite": new_val}

    def seek_music(self, sec: float) -> dict:
        with self.lock:
            dur = self.effective_duration_sec()
            target = max(0.0, float(sec))
            if dur > 0:
                target = min(target, max(0.0, dur - 0.5))
            self.mpv_time_pos = target
            self.last_pos_wall = time.monotonic()
        self._send_ipc(["seek", target, "absolute+exact"])
        return {"ok": True, "position_sec": round(target, 2)}

    def _pick_smart_flow_next(self, candidates: list[str], curr_id: str, curr_art: str, curr_cat: str) -> str:
        """Offline-capable Smart Flow selector using synced smart_profile + Markov/affinity + anti-repeat."""
        if not candidates:
            return curr_id
        recent_set = set(self.history_stack[-12:]) | ({curr_id} if curr_id else set())
        profile = self.gw.mspot_smart_profile or {}
        transitions = profile.get("transitions") if isinstance(profile.get("transitions"), dict) else {}
        next_map = transitions.get(curr_id) if isinstance(transitions.get(curr_id), dict) else {}
        artist_aff = profile.get("artist_affinity") if isinstance(profile.get("artist_affinity"), dict) else {}
        cat_aff = profile.get("category_affinity") if isinstance(profile.get("category_affinity"), dict) else {}

        sample_pool = candidates if len(candidates) <= 180 else random.sample(candidates, 180)
        scored: list[tuple[float, str]] = []
        with self.gw.lock:
            by_id = self.gw.mspot_by_id
            for tid in sample_pool:
                tr = by_id.get(tid)
                if not tr:
                    continue
                score = 1.0
                if tid in next_map:
                    score += min(6.0, float(next_map[tid]) * 2.2)
                art = str(tr.get("artist") or "").strip().lower()
                cat = str(tr.get("category") or "other").strip().lower()
                if art and art in artist_aff:
                    score += min(2.5, math.sqrt(max(0.0, float(artist_aff[art]))))
                if cat and cat in cat_aff:
                    score += min(1.8, float(cat_aff[cat]) * 0.5)
                if curr_cat and cat == curr_cat:
                    score += 1.4
                if tr.get("is_favorite"):
                    score += 1.5
                plays = int(tr.get("play_count") or 0)
                if plays > 0:
                    score += min(2.2, math.log1p(plays) * 0.65)
                if curr_art and art == curr_art:
                    score *= 0.45  # Avoid single-artist loops
                if tid in recent_set:
                    score *= 0.12
                scored.append((max(0.05, score), tid))

        if not scored:
            return random.choice(candidates)
        scored.sort(key=lambda x: x[0], reverse=True)
        top = scored[:12]
        weights = [math.exp(min(8.0, s * 0.65)) for s, _ in top]
        return random.choices([tid for _, tid in top], weights=weights, k=1)[0]

    def music_control(self, cmd: str) -> dict:
        if cmd == "toggle":
            if self.play_state == "playing":
                self._send_ipc(["set_property", "pause", True])
                with self.lock:
                    self.mpv_paused = True
                    self.play_state = "paused"
            elif self.play_state == "paused":
                self._send_ipc(["set_property", "pause", False])
                with self.lock:
                    self.mpv_paused = False
                    self.play_state = "playing"
                    self.last_pos_wall = time.monotonic()
            else:
                playable = self._playable_ids()
                if playable:
                    pick = random.choice(playable) if (self.is_shuffle or self.is_smart_flow) else playable[0]
                    return self.play_music(pick)
        elif cmd == "stop":
            with self.lock:
                self.load_gen += 1
                self.play_state = "stopped"
                self.mpv_paused = False
                self.mpv_buffering = False
                self.mpv_time_pos = 0.0
            self._send_ipc(["stop"])
        elif cmd == "shuffle":
            with self.lock:
                self.is_shuffle = not self.is_shuffle
                if self.is_shuffle:
                    self.is_smart_flow = False
            self._persist_music_state()
        elif cmd == "smart_flow":
            with self.lock:
                self.is_smart_flow = not self.is_smart_flow
                if self.is_smart_flow:
                    self.is_shuffle = False
            self._persist_music_state()
        elif cmd == "loop":
            with self.lock:
                order = ["all", "one", "off"]
                self.loop_mode = order[(order.index(self.loop_mode) + 1) % len(order)]
            self._persist_music_state()
        elif cmd == "next":
            nxt_id = None
            with self.lock:
                # 1. Manual Up Next queue always plays first (skip uncached if offline)
                while self.up_next_queue:
                    cand = self.up_next_queue.pop(0)
                    if self.gw.online or self.cache.get_local_status(cand) > 0:
                        nxt_id = cand
                        break

                if not nxt_id:
                    curr_id = str(self.current_track.get("id")) if self.current_track else ""
                    curr_art = (self.current_track.get("artist") or "").strip().lower() if self.current_track else ""
                    curr_cat = (self.current_track.get("category") or "other").strip().lower() if self.current_track else ""

                    # 2. Category-First Scope: stay strictly inside active_category until exhausted!
                    cat_pool: list[str] = []
                    if self.active_category:
                        all_playable = self._playable_ids()
                        with self.gw.lock:
                            cat_pool = [
                                tid for tid in all_playable
                                if str((self.gw.mspot_by_id.get(tid) or {}).get("category", "other")).lower() == self.active_category
                                and tid not in self.category_played
                                and tid != curr_id
                            ]
                        if not cat_pool:
                            finished_cat = self.active_category.title()
                            self.active_category = ""
                            self.category_played.clear()
                            self.status_notice = f"Finished all {finished_cat} tracks — flowing into main library"

                    pl = cat_pool if cat_pool else self._playable_ids(self.current_playlist or None)
                    if not pl:
                        pl = self._playable_ids()
                    if not pl:
                        return {"ok": False, "error": "No playable tracks available offline"}

                    if self.is_smart_flow:
                        cands = [i for i in pl if i != curr_id] or pl
                        nxt_id = self._pick_smart_flow_next(cands, curr_id, curr_art, self.active_category or curr_cat)
                    elif self.is_shuffle:
                        cands = [i for i in pl if i != curr_id] or pl
                        if len(cands) > 10 and curr_art:
                            diff = [i for i in cands if (self.gw.mspot_by_id.get(i, {}).get("artist") or "").strip().lower() != curr_art]
                            if diff:
                                cands = diff
                        nxt_id = random.choice(cands)
                    else:
                        if cat_pool:
                            nxt_id = cat_pool[0]
                        else:
                            try:
                                cur_pos = pl.index(curr_id) if curr_id in pl else self.current_index
                            except ValueError:
                                cur_pos = -1
                            nxt_idx = cur_pos + 1
                            if nxt_idx >= len(pl):
                                if self.loop_mode in ("all", "one"):
                                    nxt_idx = 0
                                else:
                                    self.load_gen += 1
                                    self.play_state = "stopped"
                                    self.mpv_time_pos = 0.0
                                    self._send_ipc(["stop"])
                                    return {"ok": True, "status": self.music_status()}
                            nxt_id = pl[nxt_idx]
            return self.play_music(nxt_id)
        elif cmd == "prev":
            with self.lock:
                pos = self.mpv_time_pos
            if self.play_state != "stopped" and pos > 3.0:
                return self.seek_music(0.0)
            prev_id = None
            with self.lock:
                if (self.is_shuffle or self.is_smart_flow) and self.history_stack:
                    prev_id = self.history_stack.pop()
                else:
                    pl = self._playable_ids(self.current_playlist or None)
                    if not pl:
                        return {"ok": False}
                    prev_idx = (self.current_index - 1) % len(pl)
                    prev_id = pl[prev_idx]
            return self.play_music(prev_id, push_history=False)
        return {"ok": True, "status": self.music_status()}

    def _compact_track(self, tr: dict) -> dict:
        tid = str(tr["id"])
        return {
            "id": tid,
            "title": tr.get("title") or tr.get("filename") or "Unknown",
            "artist": tr.get("artist") or "Local Music",
            "category": tr.get("category") or "other",
            "play_count": int(tr.get("play_count") or 0),
            "duration_sec": normalize_duration_sec(tr.get("duration_sec") or tr.get("duration")),
            "is_favorite": int(tr.get("is_favorite") or 0),
            "ext": tr.get("ext") or "mp3",
            "source": tr.get("source") or "local",
            "local_status": self.cache.get_local_status(tid),
        }

    def music_status(self) -> dict:
        with self.lock:
            dur = self.effective_duration_sec()
            pos = self.mpv_time_pos
            if dur > 0:
                pos = max(0.0, min(pos, dur))

            up_next_preview = []
            for tid in self.up_next_queue[:15]:
                tr = self.gw.mspot_by_id.get(tid)
                if tr:
                    up_next_preview.append(self._compact_track(tr))

            # Build MSpot-style "Upcoming in Pool" preview
            upcoming_pool = []
            pl = self._playable_ids(self.current_playlist[:80] if self.current_playlist else None)
            if pl:
                start_i = (self.current_index + 1) if 0 <= self.current_index < len(pl) else 0
                seen = {str(self.current_track["id"])} if self.current_track else set()
                for offset in range(min(24, len(pl))):
                    idx = (start_i + offset) % len(pl)
                    tid = pl[idx]
                    if tid in seen:
                        continue
                    tr = self.gw.mspot_by_id.get(tid)
                    if tr:
                        seen.add(tid)
                        upcoming_pool.append(self._compact_track(tr))
                    if len(upcoming_pool) >= 14:
                        break

            # Build MSpot-style Recent tracks (session history_stack + Gateway last_played_at)
            recent_tracks = []
            seen_r = set()
            for tid in reversed(self.history_stack[-15:]):
                if tid in seen_r:
                    continue
                tr = self.gw.mspot_by_id.get(tid)
                if tr:
                    seen_r.add(tid)
                    recent_tracks.append(self._compact_track(tr))
            if len(recent_tracks) < 16 and self.gw.mspot_tracks:
                gw_rec = [t for t in self.gw.mspot_tracks if t.get("last_played_at")]
                gw_rec.sort(key=lambda t: (t.get("last_played_at") or ""), reverse=True)
                for tr in gw_rec[:20]:
                    tid = str(tr["id"])
                    if tid in seen_r:
                        continue
                    seen_r.add(tid)
                    recent_tracks.append(self._compact_track(tr))
                    if len(recent_tracks) >= 16:
                        break

            cat_remaining = 0
            if self.active_category:
                all_p = self._playable_ids()
                with self.gw.lock:
                    cat_remaining = sum(
                        1 for tid in all_p
                        if str((self.gw.mspot_by_id.get(tid) or {}).get("category", "other")).lower() == self.active_category
                        and tid not in self.category_played
                    )

            cur_out = dict(self.current_track) if self.current_track else None
            if cur_out:
                cur_out["local_status"] = self.cache.get_local_status(str(cur_out["id"]))

            return {
                "engine": "mpv-ipc",
                "play_state": self.play_state,
                "buffering": self.mpv_buffering and self.play_state == "playing",
                "from_cache": self.playing_from_cache,
                "current_track": cur_out,
                "elapsed_sec": round(pos, 2),
                "duration_sec": round(dur, 2),
                "server_ts": round(time.time(), 3),
                "shuffle": self.is_shuffle,
                "smart_flow": self.is_smart_flow,
                "loop_mode": self.loop_mode,
                "active_category": self.active_category,
                "category_remaining": cat_remaining,
                "status_notice": self.status_notice,
                "up_next_count": len(self.up_next_queue),
                "up_next_tracks": up_next_preview,
                "upcoming_pool": upcoming_pool,
                "recent_tracks": recent_tracks,
                "cache": self.cache.stats(),
                "last_error": self.last_error,
            }


# ==============================================================================
# MASTER PI UDP 45458 DISCOVERY BEACON
# ==============================================================================

def start_udp_beacon(audio_eng: OkumMpvEngine):
    def run():
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try: sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        except Exception: pass
        sock.bind(("0.0.0.0", MASTERPI_UDP_PORT))
        while True:
            try:
                data, addr = sock.recvfrom(512)
                if data.decode("utf-8", errors="ignore").strip().startswith("MASTERPI_DISCOVER"):
                    sys_info = get_system_metrics()
                    bt = get_bt_status()
                    now_pl = ""
                    if audio_eng.play_state == "playing" and audio_eng.current_track:
                        now_pl = audio_eng.current_track.get("title", "")
                    reply = json.dumps({
                        "ok": True, "service": "MASTERPI_V1",
                        "hostname": sys_info["hostname"], "lan_ip": sys_info["lan_ip"],
                        "http_port": HTTP_PORT, "url": sys_info["url"],
                        "wifi_ssid": sys_info["wifi_ssid"], "temp_c": sys_info["temp_c"],
                        "bt_connected": bt["connected"], "bt_battery": bt["battery"],
                        "now_playing": now_pl, "timestamp": int(time.time()),
                    }).encode("utf-8")
                    sock.sendto(reply, addr)
            except Exception:
                time.sleep(0.2)
    threading.Thread(target=run, daemon=True).start()


# ==============================================================================
# HTTP REQUEST HANDLER (DEDICATED MULTI-PAGE ROUTES + JSON API + VOICE + HTTPS)
# ==============================================================================

camera_mgr = CameraManager()
pi_lib_mgr = PiLibraryManager()
gw_hub = GatewayHub(pi_lib_mgr)
audio_eng = OkumMpvEngine(gw_hub)
voice_asst = GroqVoiceAssistant(gw_hub.get_groq_key, gw_hub.get_voice_name, audio_eng=audio_eng)
wakina_write = WakinaWriteEngine(
    WAKINA_WRITE_DIR,
    lambda: {
        "gateway_ip": gw_hub.gateway_ip,
        "online": gw_hub.online,
        "gateway_token": gw_hub.tokens.get("ilearn", ""),
    },
)
SNAPSHOTS_DIR.mkdir(parents=True, exist_ok=True)


def _list_camera_snapshots() -> list[dict]:
    items = []
    try:
        for p in sorted(SNAPSHOTS_DIR.glob("wakina_snap_*.jpg"), key=lambda x: x.stat().st_mtime, reverse=True)[:60]:
            st = p.stat()
            items.append({
                "name": p.name,
                "size": st.st_size,
                "ts": int(st.st_mtime),
                "url": f"/api/camera/snapshot_file?name={urllib.parse.quote(p.name)}",
            })
    except Exception:
        pass
    return items


def _save_camera_snapshot(jpg: bytes) -> dict:
    name = f"wakina_snap_{time.strftime('%Y%m%d_%H%M%S')}.jpg"
    target = SNAPSHOTS_DIR / name
    atomic_write_bytes(target, jpg)
    # Keep at most 60 newest snapshots to protect SD space
    try:
        snaps = sorted(SNAPSHOTS_DIR.glob("wakina_snap_*.jpg"), key=lambda x: x.stat().st_mtime, reverse=True)
        for old in snaps[60:]:
            old.unlink(missing_ok=True)
    except Exception:
        pass
    return {
        "ok": True,
        "name": name,
        "size": len(jpg),
        "ts": int(time.time()),
        "url": f"/api/camera/snapshot_file?name={urllib.parse.quote(name)}",
    }

_LAN_ORIGIN_RE = re.compile(
    r"^https?://(localhost|127\.0\.0\.1|10\.\d+\.\d+\.\d+|192\.168\.\d+\.\d+|172\.(?:1[6-9]|2\d|3[01])\.\d+\.\d+|[a-zA-Z0-9-]+\.local)(:\d+)?$"
)
_PROTECTED_POST_PATHS = {
    "/api/system/power",
    "/api/pi_library/delete",
    "/api/mread/delete_session",
    "/api/music/cache/clear_smart",
    "/api/music/cache/remove",
    "/api/gateway/pair",
    "/api/music/pair",
    "/api/voice/config",
    "/api/write/delete",
    "/api/camera/snapshot_delete",
}


def _safe_int(val, default: int = 0) -> int | None:
    if val is None or val == "":
        return default
    try:
        return int(val)
    except Exception:
        return None


def _safe_float(val, default: float = 0.0) -> float | None:
    if val is None or val == "":
        return default
    try:
        return float(val)
    except Exception:
        return None


class MasterPiHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        pass

    def _cors_origin(self) -> str | None:
        origin = (self.headers.get("Origin") or "").strip()
        if origin and _LAN_ORIGIN_RE.match(origin):
            return origin
        return None

    def _send_cors_headers(self):
        origin = self._cors_origin()
        if origin:
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Vary", "Origin")

    def _check_origin_guard(self, path: str) -> bool:
        """Blocks cross-origin drive-by POSTs from external websites while allowing LAN browsers & native apps."""
        if path not in _PROTECTED_POST_PATHS:
            return True
        origin = (self.headers.get("Origin") or "").strip()
        if origin and not _LAN_ORIGIN_RE.match(origin):
            self._send_json({"ok": False, "error": "Blocked external cross-origin request"}, code=403)
            return False
        return True

    def _send_json(self, obj: dict, code: int = 200):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        try:
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self._send_cors_headers()
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError, OSError):
            pass

    def _send_file(self, fpath: Path, content_type: str, cache_ctrl: str = "no-cache"):
        if not fpath.is_file():
            self._send_json({"ok": False, "error": "Page not found"}, code=404)
            return
        raw = fpath.read_bytes()
        try:
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Cache-Control", cache_ctrl)
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
        except (BrokenPipeError, ConnectionResetError, OSError):
            pass

    def _send_file_range_chunked(self, fpath: Path, content_type: str, disposition: str):
        """Streams files in 64KB chunks with full HTTP 206 Range support (no 25MB RAM spikes, smooth PDF seeking)."""
        file_size = fpath.stat().st_size
        start = 0
        end = file_size - 1
        status = 200
        rng = (self.headers.get("Range") or "").strip()
        if rng.startswith("bytes=") and file_size > 0:
            spec = rng[6:].split(",")[0].strip()
            if "-" in spec:
                s_str, e_str = spec.split("-", 1)
                try:
                    if s_str == "":
                        suffix = int(e_str)
                        start = max(0, file_size - suffix)
                    else:
                        start = int(s_str)
                        end = int(e_str) if e_str else (file_size - 1)
                    end = min(end, file_size - 1)
                    if start > end or start < 0 or start >= file_size:
                        self.send_response(416)
                        self.send_header("Content-Range", f"bytes */{file_size}")
                        self.send_header("Content-Length", "0")
                        self.end_headers()
                        return
                    status = 206
                except Exception:
                    start, end, status = 0, file_size - 1, 200

        length = max(0, (end - start + 1)) if file_size > 0 else 0
        try:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Disposition", disposition)
            self.send_header("Accept-Ranges", "bytes")
            self._send_cors_headers()
            if status == 206:
                self.send_header("Content-Range", f"bytes {start}-{end}/{file_size}")
            self.send_header("Content-Length", str(length))
            self.end_headers()
            if length == 0:
                return
            with open(fpath, "rb") as f:
                f.seek(start)
                rem = length
                while rem > 0:
                    chunk = f.read(min(65536, rem))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    rem -= len(chunk)
        except (BrokenPipeError, ConnectionResetError, OSError):
            pass

    def _read_raw(self, max_bytes: int = 128 * 1024) -> bytes:
        try:
            length = int(self.headers.get("Content-Length", "0") or 0)
        except Exception:
            raise ValueError("Invalid Content-Length")
        if length <= 0:
            return b""
        if length > max_bytes:
            raise OverflowError("Payload too large")
        return self.rfile.read(length)

    def _read_json(self, max_bytes: int = 128 * 1024) -> dict:
        raw = self._read_raw(max_bytes=max_bytes)
        return json.loads(raw.decode("utf-8")) if raw else {}

    def _proxy_gateway_stream(self, gw_path: str, token_key: str, header_name: str):
        tok = gw_hub.tokens.get(token_key, "")
        if not tok:
            self._send_json({"ok": False, "needs_pair": True, "error": "Gateway not paired"}, code=401)
            return
        headers = {header_name: tok, "X-Device-Id": "master_pi4_headless"}
        if self.headers.get("Range"):
            headers["Range"] = self.headers["Range"]
        try:
            req = urllib.request.Request(gw_hub.base_url(gw_path), headers=headers)
            with urllib.request.urlopen(req, timeout=15.0) as resp:
                has_len = bool(resp.headers.get("Content-Length"))
                if not has_len:
                    self.close_connection = True
                self.send_response(resp.status)
                for h in ("Content-Type", "Content-Length", "Content-Range", "Accept-Ranges", "Content-Disposition"):
                    v = resp.headers.get(h)
                    if v:
                        self.send_header(h, v)
                if not has_len:
                    self.send_header("Connection", "close")
                self._send_cors_headers()
                self.end_headers()
                while True:
                    chunk = resp.read(65536)
                    if not chunk:
                        break
                    self.wfile.write(chunk)
        except urllib.error.HTTPError as e:
            try:
                self.send_response(e.code)
                self.send_header("Content-Length", "0")
                self.end_headers()
            except Exception:
                pass
        except (BrokenPipeError, ConnectionResetError, OSError):
            pass
        except Exception as e:
            self._send_json({"ok": False, "offline": True, "error": f"Gateway stream unreachable ({e})"}, code=503)

    def do_OPTIONS(self):
        self.send_response(204)
        self._send_cors_headers()
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Range, X-MasterPi-Action")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path.rstrip("/") or "/"
        qs = urllib.parse.parse_qs(parsed.query)

        # --- Dedicated Standalone HTML Pages ---
        if path in PAGE_ROUTES:
            self._send_file(STATIC_DIR / PAGE_ROUTES[path], "text/html; charset=utf-8", "no-cache")
            return

        # --- Shared Static Assets (/assets/app.css, /assets/shell.js, /assets/timio_strip.js) ---
        if path.startswith("/assets/"):
            rel = path[len("/assets/"):]
            if ".." in rel or "/" in rel:
                self._send_json({"ok": False, "error": "Invalid asset path"}, code=400)
                return
            fpath = ASSETS_DIR / rel
            ctype = "text/css; charset=utf-8" if rel.endswith(".css") else (
                "application/javascript; charset=utf-8" if rel.endswith(".js") else
                (mimetypes.guess_type(rel)[0] or "application/octet-stream")
            )
            self._send_file(fpath, ctype, "no-cache")
            return

        # --- System & Live Heartbeat Status ---
        if path == "/api/status":
            self._send_json({
                "ok": True,
                "brand": "Wakina",
                "version": "6.0",
                "system": get_system_metrics(),
                "bt": get_bt_status(),
                "audio": get_audio_sinks(),
                "camera": camera_mgr.status(),
                "gateway": gw_hub.status(),
                "music": audio_eng.music_status(),
                "voice": voice_asst.status(),
                "write": wakina_write.get_stats(),
                "pi_library": pi_lib_mgr.stats(),
                "timio": gw_hub.get_timio(),
                "apk_url": gw_hub.base_url("wakina/download_apk.php"),
            })
            return

        # --- Wakina Write (Pi-First Low-Latency Notes + iLearn Sync) ---
        if path == "/api/write/notes":
            res = wakina_write.list_notes(
                q=qs.get("q", [""])[0],
                folder=qs.get("folder", [""])[0],
                pinned_only=qs.get("pinned", ["0"])[0] in ("1", "true"),
                include_content=qs.get("full", ["0"])[0] in ("1", "true"),
                limit=_safe_int(qs.get("limit", ["200"])[0], 200) or 200,
            )
            self._send_json(res)
            return

        if path == "/api/write/note":
            nid = qs.get("id", [""])[0]
            note = wakina_write.get_note(nid)
            if not note:
                self._send_json({"ok": False, "error": "Note not found"}, code=404)
            else:
                self._send_json({"ok": True, "note": note, "stats": wakina_write.get_stats()})
            return

        if path == "/api/write/stats":
            self._send_json({"ok": True, "stats": wakina_write.get_stats()})
            return

        if path == "/api/camera/snapshots":
            self._send_json({"ok": True, "snapshots": _list_camera_snapshots()})
            return

        if path == "/api/camera/snapshot_file":
            fname = os.path.basename(qs.get("name", [""])[0])
            if not re.match(r"^wakina_snap_[0-9_]{8,24}\.jpg$", fname):
                self._send_json({"ok": False, "error": "Invalid snapshot name"}, code=400)
                return
            fpath = SNAPSHOTS_DIR / fname
            if not fpath.is_file():
                self._send_json({"ok": False, "error": "Snapshot not found"}, code=404)
                return
            self._send_file(fpath, "image/jpeg", "public, max-age=3600")
            return

        if path == "/api/timio":
            if qs.get("force", ["0"])[0] == "1":
                gw_hub.refresh_timio(force=True)
            self._send_json(gw_hub.get_timio())
            return

        # --- Okum Music Tracks, Cache Stats, Wishlist & Local-First Cover Art ---
        if path == "/api/music/tracks":
            limit = _safe_int(qs.get("limit", ["50"])[0], 50)
            offset = _safe_int(qs.get("offset", ["0"])[0], 0)
            if limit is None or offset is None:
                self._send_json({"ok": False, "error": "Invalid limit/offset"}, code=400)
                return
            self._send_json(audio_eng.query_tracks(
                q=qs.get("q", [""])[0],
                filt=qs.get("filter", ["all"])[0],
                category=qs.get("category", [""])[0],
                limit=max(1, min(250, limit)),
                offset=max(0, offset),
            ))
            return

        if path == "/api/music/cache":
            self._send_json({"ok": True, "cache": gw_hub.music_cache.stats()})
            return

        if path == "/api/music/wishlist":
            res = gw_hub.mspot_wishlist()
            self._send_json(res, code=200 if res.get("ok") else (503 if res.get("offline") else 400))
            return

        if path == "/api/music/art":
            tid = qs.get("id", [""])[0]
            if not tid:
                self.send_response(400)
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            # 1. Local Pi art cache first (0ms & works 100% when PC is OFF!)
            local_art = gw_hub.music_cache.get_local_art_path(tid)
            if local_art is not None:
                try:
                    raw = local_art.read_bytes()
                    ctype = "image/png" if raw.startswith(b"\x89PNG") else (
                        "image/webp" if raw[:4] == b"RIFF" else "image/jpeg"
                    )
                    self.send_response(200)
                    self.send_header("Content-Type", ctype)
                    self.send_header("Cache-Control", "public, max-age=86400")
                    self._send_cors_headers()
                    self.send_header("Content-Length", str(len(raw)))
                    self.end_headers()
                    self.wfile.write(raw)
                    return
                except Exception:
                    pass
            # 2. Fetch from Gateway & cache art locally if track is in our 500-song cache
            qstr = urllib.parse.urlencode({"id": tid})
            try:
                req = urllib.request.Request(gw_hub.base_url(f"mspot/art.php?{qstr}"))
                with urllib.request.urlopen(req, timeout=4.0) as resp:
                    raw = resp.read()
                    ctype = resp.headers.get("Content-Type") or "image/jpeg"
                    if gw_hub.music_cache.get_local_status(tid) > 0 and len(raw) > 200:
                        gw_hub.music_cache.save_art_bytes(tid, raw)
                    self.send_response(200)
                    self.send_header("Content-Type", ctype)
                    self.send_header("Cache-Control", "public, max-age=86400")
                    self._send_cors_headers()
                    self.send_header("Content-Length", str(len(raw)))
                    self.end_headers()
                    self.wfile.write(raw)
            except Exception:
                svg = b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 120"><defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="#4f46e5"/><stop offset="100%" stop-color="#06b6d4"/></linearGradient></defs><rect width="120" height="120" rx="18" fill="url(#g)"/><text x="60" y="74" font-size="48" text-anchor="middle" fill="#fff">&#9835;</text></svg>'
                try:
                    self.send_response(200)
                    self.send_header("Content-Type", "image/svg+xml")
                    self.send_header("Cache-Control", "public, max-age=300")
                    self.send_header("Content-Length", str(len(svg)))
                    self.end_headers()
                    self.wfile.write(svg)
                except Exception:
                    pass
            return

        # --- Groq Voice Assistant Status & History ---
        if path == "/api/voice/status":
            self._send_json({"ok": True, "voice": voice_asst.status(), "audio": get_audio_sinks()})
            return

        if path == "/api/voice/history":
            self._send_json({"ok": True, "history": voice_asst.get_history(), "voice": voice_asst.status()})
            return

        # --- iLearn Read-Only Bridge + Morning Press ---
        if path == "/api/ilearn/morning_press":
            force = qs.get("force", ["0"])[0] == "1"
            res = gw_hub.get_morning_press(force=force)
            self._send_json(res, code=200 if res.get("ok") else 503)
            return

        if path == "/api/ilearn/meta":
            doc_id = qs.get("id", [""])[0]
            src = qs.get("source", [""])[0]
            meta = gw_hub.get_ilearn_meta(doc_id, src)
            if meta:
                self._send_json({"ok": True, "item": meta})
            else:
                self._send_json({"ok": False, "error": "Document metadata not found"}, code=404)
            return

        if path == "/api/ilearn/note":
            doc_id = qs.get("id", [""])[0]
            src = qs.get("source", [""])[0]
            res = gw_hub.fetch_ilearn_note(doc_id, src)
            self._send_json(res, code=200 if res.get("ok") else (503 if res.get("offline") else 400))
            return

        if path == "/api/ilearn/stream":
            doc_id = qs.get("id", [""])[0]
            src = qs.get("source", [""])[0]
            qstr = urllib.parse.urlencode({"action": "stream", "id": doc_id, "source": src})
            self._proxy_gateway_stream(f"reader/mobile_api.php?{qstr}", "ilearn", "X-ILearn-Token")
            return

        if path == "/api/ilearn/download":
            doc_id = qs.get("id", [""])[0]
            src = qs.get("source", [""])[0]
            meta = gw_hub.get_ilearn_meta(doc_id, src)
            if meta and meta.get("is_virtual"):
                note_res = gw_hub.fetch_ilearn_note(doc_id, src)
                if note_res.get("ok") or note_res.get("success"):
                    data = str(note_res.get("content") or "").encode("utf-8")
                    fname = re.sub(r'[^a-zA-Z0-9._ -]', '_', str(meta.get("title") or "note"))[:80].strip() or "note"
                    if not fname.lower().endswith(".md"):
                        fname += ".md"
                    self.send_response(200)
                    self.send_header("Content-Type", "text/markdown; charset=utf-8")
                    self.send_header("Content-Disposition", f'attachment; filename="{fname}"')
                    self.send_header("Content-Length", str(len(data)))
                    self.end_headers()
                    self.wfile.write(data)
                    return
            qstr = urllib.parse.urlencode({"action": "download_file", "download": "1", "id": doc_id, "source": src})
            self._proxy_gateway_stream(f"reader/mobile_api.php?{qstr}", "ilearn", "X-ILearn-Token")
            return

        # --- Cannai's mRead Courses, Persistent History & Internal Visual Cards Proxy ---
        if path == "/api/mread/courses":
            res = gw_hub.load_mread_courses(force=False)
            self._send_json(res, code=200 if res.get("ok") else (503 if res.get("offline") else 400))
            return

        if path == "/api/mread/sessions":
            res = gw_hub.mread_list_sessions()
            self._send_json(res, code=200 if res.get("ok") else (503 if res.get("offline") else 400))
            return

        if path == "/api/mread/session":
            sid = qs.get("id", [""])[0]
            res = gw_hub.mread_get_session(sid)
            self._send_json(res, code=200 if res.get("ok") else (503 if res.get("offline") else 404))
            return

        if path == "/api/mread/pic":
            fname = os.path.basename(qs.get("f", [""])[0])
            if not fname or not re.match(r"^[a-zA-Z0-9._-]{6,120}$", fname):
                self._send_json({"ok": False, "error": "Invalid pic key"}, code=400)
                return
            qstr = urllib.parse.urlencode({"f": fname})
            try:
                req = urllib.request.Request(gw_hub.base_url(f"mread/pic_serve.php?{qstr}"))
                with urllib.request.urlopen(req, timeout=8.0) as resp:
                    raw = resp.read()
                    ctype = resp.headers.get("Content-Type") or "image/png"
                    self.send_response(200)
                    self.send_header("Content-Type", ctype)
                    self.send_header("Cache-Control", "public, max-age=86400")
                    self._send_cors_headers()
                    self.send_header("Content-Length", str(len(raw)))
                    self.end_headers()
                    self.wfile.write(raw)
            except Exception:
                self._send_json({"ok": False, "error": "Visual card unavailable"}, code=404)
            return

        # --- Offline Pi Library Vault (100% Local, Chunked Range Streaming) ---
        if path == "/api/pi_library/list":
            q = qs.get("q", [""])[0]
            items = pi_lib_mgr.list_items(q)
            for it in items:
                if "viewable_kind" not in it:
                    it["viewable_kind"] = classify_viewable_kind(it.get("extension", "md"))
            self._send_json({"ok": True, "items": items, "stats": pi_lib_mgr.stats()})
            return

        if path == "/api/pi_library/item":
            doc_id = qs.get("id", [""])[0]
            it = pi_lib_mgr.get_item(doc_id)
            if not it:
                self._send_json({"ok": False, "error": "Not found in Pi Library"}, code=404)
                return
            fpath = pi_lib_mgr.get_file_path(it)
            if not fpath:
                self._send_json({"ok": False, "error": "Local file missing on Pi"}, code=404)
                return
            it = dict(it)
            it["viewable_kind"] = it.get("viewable_kind") or classify_viewable_kind(it.get("extension", "md"))
            f_url = f"/api/pi_library/file?id={urllib.parse.quote(it['safe_id'])}"
            dl_url = f"{f_url}&download=1"
            if it.get("is_text"):
                content = fpath.read_text(encoding="utf-8", errors="ignore")
                self._send_json({"ok": True, "item": it, "content": content, "file_url": f_url, "download_url": dl_url})
            else:
                self._send_json({"ok": True, "item": it, "file_url": f_url, "download_url": dl_url})
            return

        if path == "/api/pi_library/file":
            doc_id = qs.get("id", [""])[0]
            is_dl = qs.get("download", ["0"])[0] in ("1", "true", "yes")
            it = pi_lib_mgr.get_item(doc_id)
            fpath = pi_lib_mgr.get_file_path(it) if it else None
            if not it or not fpath:
                self._send_json({"ok": False, "error": "File not found"}, code=404)
                return
            fname = str(it.get("file_name") or it.get("disk_name") or "document").replace('"', "")
            ctype, _ = mimetypes.guess_type(fname)
            disp = f'{"attachment" if is_dl else "inline"}; filename="{fname}"'
            self._send_file_range_chunked(fpath, ctype or "application/octet-stream", disp)
            return

        # --- Sony IMX500 Camera (Multi-Viewer Safe MJPEG Stream + Warm Live Frame + Snapshot) ---
        if path in ("/api/camera/snapshot", "/api/camera/frame"):
            try:
                jpg = camera_mgr.latest_frame(timeout_sec=4.5)
                self.send_response(200)
                self.send_header("Content-Type", "image/jpeg")
                self.send_header("Cache-Control", "no-store, no-cache, must-revalidate, max-age=0")
                self.send_header("Pragma", "no-cache")
                self._send_cors_headers()
                if path == "/api/camera/snapshot":
                    self.send_header("Content-Disposition", 'inline; filename="masterpi_snapshot.jpg"')
                self.send_header("Content-Length", str(len(jpg)))
                self.end_headers()
                self.wfile.write(jpg)
            except (BrokenPipeError, ConnectionResetError, OSError):
                pass
            except Exception as e:
                self._send_json({"ok": False, "error": str(e)}, code=500)
            return

        if path == "/api/camera/stream":
            try:
                out, cam_gen = camera_mgr.acquire_stream()
            except Exception as e:
                self._send_json({"ok": False, "error": str(e)}, code=500)
                return
            first_frame = None
            last_seq = 0
            deadline = time.time() + 4.5
            with out.condition:
                while out.frame is None and not out.is_stopped and time.time() < deadline:
                    out.condition.wait(timeout=0.5)
                if out.frame is not None and not out.is_stopped:
                    first_frame = out.frame
                    last_seq = out.frame_seq
            if first_frame is None:
                camera_mgr.release_stream(cam_gen)
                self._send_json({"ok": False, "error": "IMX500 did not deliver initial frame"}, code=503)
                return

            self.close_connection = True
            self.send_response(200)
            self.send_header("Connection", "close")
            self.send_header("Cache-Control", "no-store, no-cache, must-revalidate, max-age=0")
            self.send_header("Pragma", "no-cache")
            self.send_header("X-Accel-Buffering", "no")
            self._send_cors_headers()
            self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=FRAME")
            self.end_headers()
            try:
                self.wfile.write(
                    b"--FRAME\r\nContent-Type: image/jpeg\r\n"
                    + f"Content-Length: {len(first_frame)}\r\n\r\n".encode("ascii")
                    + first_frame
                    + b"\r\n"
                )
                self.wfile.flush()
                while not out.is_stopped:
                    with out.condition:
                        if out.frame_seq == last_seq and not out.is_stopped:
                            out.condition.wait(timeout=1.5)
                        if out.is_stopped:
                            break
                        if out.frame is None or out.frame_seq == last_seq:
                            continue
                        frame = out.frame
                        last_seq = out.frame_seq
                    self.wfile.write(
                        b"--FRAME\r\nContent-Type: image/jpeg\r\n"
                        + f"Content-Length: {len(frame)}\r\n\r\n".encode("ascii")
                        + frame
                        + b"\r\n"
                    )
                    self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError, OSError):
                pass
            finally:
                camera_mgr.release_stream(cam_gen)
            return

        self._send_json({"ok": False, "error": "Not found"}, code=404)

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path.rstrip("/")
        qs = urllib.parse.parse_qs(parsed.query)

        if not self._check_origin_guard(path):
            return

        # Special binary audio upload path for Voice Assistant (/api/voice/ask with audio/* or application/octet-stream)
        ctype = (self.headers.get("Content-Type") or "").lower()
        if path == "/api/voice/ask" and (ctype.startswith("audio/") or ctype.startswith("application/octet-stream")):
            try:
                raw_audio = self._read_raw(max_bytes=12 * 1024 * 1024)
            except OverflowError:
                self._send_json({"ok": False, "error": "Voice recording exceeds 12 MB cap."}, code=413)
                return
            except Exception:
                self._send_json({"ok": False, "error": "Invalid audio upload."}, code=400)
                return
            fname = qs.get("filename", ["voice.webm" if "webm" in ctype else "voice.m4a"])[0]
            speak = qs.get("speak", ["1"])[0] not in ("0", "false")
            voice = qs.get("voice", [""])[0] or None
            res = voice_asst.handle_ask(
                audio_bytes=raw_audio,
                audio_filename=fname,
                audio_mime=ctype.split(";")[0].strip() or "audio/mp4",
                speak=speak,
                voice=voice,
            )
            self._send_json(res, code=200 if res.get("ok") else 400)
            return

        max_body = 36 * 1024 * 1024 if path == "/api/pi_library/import" else (
            16 * 1024 * 1024 if path == "/api/voice/ask" else (
                4 * 1024 * 1024 if path == "/api/write/save" else 256 * 1024
            )
        )
        try:
            body = self._read_json(max_bytes=max_body)
        except OverflowError:
            self._send_json({"ok": False, "error": "Payload exceeds maximum allowed size."}, code=413)
            return
        except ValueError:
            self._send_json({"ok": False, "error": "Invalid request payload."}, code=400)
            return
        except Exception:
            body = {}

        if not isinstance(body, dict):
            self._send_json({"ok": False, "error": "Expected JSON object"}, code=400)
            return

        if path in ("/api/gateway/pair", "/api/music/pair"):
            res = gw_hub.pair_all(password=str(body.get("password", "")), gateway_ip=body.get("gateway_ip"))
            self._send_json(res, code=200 if res.get("ok") else 400)
            return

        if path == "/api/gateway/refresh":
            gw_hub.discover_gateway()
            online = gw_hub.ping()
            if online:
                threading.Thread(target=gw_hub.preload_catalogs, daemon=True).start()
            self._send_json({"ok": online, "gateway": gw_hub.status()})
            return

        # --- Okum Music Controls, Rolling 500-Song Cache & Wishlist ---
        if path == "/api/music/play":
            res = audio_eng.play_music(
                str(body.get("id", "")),
                playlist_ids=body.get("queue_ids"),
                category=body.get("category"),
            )
            self._send_json(res, code=200 if res.get("ok") else 400)
            return

        if path == "/api/music/control":
            self._send_json(audio_eng.music_control(str(body.get("cmd", ""))))
            return

        if path == "/api/music/seek":
            sec = _safe_float(body.get("seconds"), None)
            if sec is None:
                self._send_json({"ok": False, "error": "Invalid seconds value"}, code=400)
                return
            self._send_json(audio_eng.seek_music(sec))
            return

        if path == "/api/music/up_next":
            if body.get("clear"):
                self._send_json(audio_eng.clear_up_next())
            else:
                self._send_json(audio_eng.add_up_next(str(body.get("id", ""))))
            return

        if path == "/api/music/category_clear":
            self._send_json(audio_eng.clear_category_scope())
            return

        if path == "/api/music/favorite":
            self._send_json(audio_eng.toggle_favorite(body.get("id")))
            return

        if path == "/api/music/cache/pin":
            res = audio_eng.pin_track(str(body.get("id", "")))
            self._send_json(res, code=200 if res.get("ok") else 400)
            return

        if path == "/api/music/cache/unpin":
            res = gw_hub.music_cache.unpin_track(str(body.get("id", "")))
            self._send_json(res, code=200 if res.get("ok") else 400)
            return

        if path == "/api/music/cache/remove":
            res = gw_hub.music_cache.remove_track(str(body.get("id", "")))
            self._send_json(res, code=200 if res.get("ok") else 404)
            return

        if path == "/api/music/cache/clear_smart":
            self._send_json(gw_hub.music_cache.clear_smart_cache())
            return

        if path == "/api/music/wishlist":
            res = gw_hub.mspot_wishlist(body)
            self._send_json(res, code=200 if res.get("ok") else (503 if res.get("offline") else 400))
            return

        if path == "/api/music/refresh":
            gw_hub.discover_gateway()
            gw_hub.ping()
            res = gw_hub.load_mspot_catalog(force=True, blocking=True)
            threading.Thread(target=gw_hub.sync_mspot_smart_profile, daemon=True).start()
            threading.Thread(target=gw_hub.flush_pending_music_events, daemon=True).start()
            self._send_json({"ok": bool(res.get("ok")), "gateway": gw_hub.status()})
            return

        # --- Groq Voice Assistant (Audio B64 / Text -> Groq + Live Web Search -> Active Pi Speaker) ---
        if path == "/api/voice/ask":
            audio_bytes = None
            if body.get("audio_b64"):
                try:
                    audio_bytes = base64.b64decode(str(body["audio_b64"]))
                except Exception:
                    self._send_json({"ok": False, "error": "Invalid audio_b64 data"}, code=400)
                    return
            res = voice_asst.handle_ask(
                text=str(body.get("text", "")),
                audio_bytes=audio_bytes,
                audio_filename=str(body.get("filename") or "voice.m4a"),
                audio_mime=str(body.get("mime") or "audio/mp4"),
                speak=bool(body.get("speak", True)),
                voice=body.get("voice"),
            )
            self._send_json(res, code=200 if res.get("ok") else 400)
            return

        if path == "/api/voice/stop":
            voice_asst.stop_speaking()
            self._send_json({"ok": True, "voice": voice_asst.status()})
            return

        if path == "/api/voice/clear":
            voice_asst.clear_history()
            self._send_json({"ok": True, "voice": voice_asst.status()})
            return

        if path == "/api/voice/config":
            res = gw_hub.set_voice_config(
                groq_api_key=body.get("groq_api_key"),
                voice_name=body.get("voice"),
            )
            self._send_json(res)
            return

        # --- iLearn QLinker Bot ---
        if path == "/api/ilearn/qlinker":
            self._send_json(gw_hub.qlinker_query(str(body.get("input", ""))))
            return

        # --- Cannai's mRead Grounded AI, Internal Visual Cards, 5Q Quiz & Persistent History ---
        if path == "/api/mread/ask":
            res = gw_hub.ask_mread(
                prompt=str(body.get("prompt", "")),
                course_filter=str(body.get("course_filter", "__ALL__")),
                history=body.get("history") if isinstance(body.get("history"), list) else [],
                session_id=str(body.get("session_id", "")),
                pics_mode=str(body.get("pics_mode", "auto")),
            )
            self._send_json(res, code=200 if res.get("ok") else (503 if res.get("offline") else 400))
            return

        if path == "/api/mread/pic_get":
            mid = _safe_int(body.get("message_id"), 0) or 0
            res = gw_hub.mread_pic_get(
                prompt=str(body.get("prompt", "")),
                course_filter=str(body.get("course_filter", "__ALL__")),
                mode=str(body.get("mode", "auto")),
                message_id=mid,
                citations=body.get("citations") if isinstance(body.get("citations"), list) else [],
            )
            self._send_json(res, code=200 if res.get("ok") else (503 if res.get("offline") else 400))
            return

        if path == "/api/mread/quiz":
            res = gw_hub.mread_quiz(
                course_filter=str(body.get("course_filter", "__ALL__")),
                session_id=str(body.get("session_id", "")),
                topic=str(body.get("topic", "")),
            )
            self._send_json(res, code=200 if res.get("ok") else (503 if res.get("offline") else 400))
            return

        if path == "/api/mread/submit_quiz":
            aid = _safe_int(body.get("attempt_id"), None)
            if aid is None or aid <= 0:
                self._send_json({"ok": False, "error": "Invalid attempt_id"}, code=400)
                return
            ans = body.get("answers") if isinstance(body.get("answers"), list) else []
            res = gw_hub.mread_submit_quiz(aid, ans)
            self._send_json(res, code=200 if res.get("ok") else (503 if res.get("offline") else 400))
            return

        if path == "/api/mread/update_session":
            res = gw_hub.mread_update_session(
                session_id=str(body.get("id", "")),
                title=body.get("title"),
                pinned=body.get("pinned"),
            )
            self._send_json(res, code=200 if res.get("ok") else (503 if res.get("offline") else 400))
            return

        if path == "/api/mread/new_session":
            res = gw_hub.mread_new_session(
                course_filter=str(body.get("course_filter", "__ALL__")),
                title=str(body.get("title", "")),
            )
            self._send_json(res, code=200 if res.get("ok") else (503 if res.get("offline") else 400))
            return

        if path == "/api/mread/delete_session":
            res = gw_hub.mread_delete_session(str(body.get("id", "")))
            self._send_json(res, code=200 if res.get("ok") else (503 if res.get("offline") else 400))
            return

        # --- Offline Pi Library ---
        if path == "/api/pi_library/import":
            res = pi_lib_mgr.import_item(body)
            self._send_json(res, code=200 if res.get("ok") else 400)
            return

        if path == "/api/pi_library/import_from_gateway":
            res = gw_hub.import_ilearn_to_pi_library(
                doc_id=str(body.get("id", "")),
                source=str(body.get("source", "")),
                meta_hint=body,
            )
            self._send_json(res, code=200 if res.get("ok") else (503 if res.get("offline") else 400))
            return

        if path == "/api/pi_library/delete":
            res = pi_lib_mgr.delete_item(str(body.get("id", "")))
            self._send_json(res, code=200 if res.get("ok") else 404)
            return

        # --- Audio / BT / Camera / Power ---
        if path == "/api/audio/volume":
            vol = _safe_int(body.get("volume"), None)
            if vol is None:
                self._send_json({"ok": False, "error": "Invalid volume"}, code=400)
                return
            set_audio_volume(vol)
            self._send_json({"ok": True, "audio": get_audio_sinks(fresh=True)})
            return

        if path == "/api/audio/sink":
            sid = _safe_int(body.get("sink_id"), None)
            if sid is None:
                self._send_json({"ok": False, "error": "Invalid sink_id"}, code=400)
                return
            set_default_sink(sid)
            self._send_json({"ok": True, "audio": get_audio_sinks(fresh=True)})
            return

        if path == "/api/bt/reconnect":
            self._send_json(bt_reconnect(force_cycle=False))
            return

        if path == "/api/bt/sync_clock":
            self._send_json(bt_reconnect(force_cycle=True))
            return

        if path == "/api/camera/stop":
            if body.get("force"):
                camera_mgr.force_stop()
            else:
                camera_mgr.soft_stop()
            self._send_json({"ok": True, "camera": camera_mgr.status()})
            return

        if path == "/api/camera/snapshot_save":
            try:
                jpg = camera_mgr.latest_frame(timeout_sec=4.5)
                res = _save_camera_snapshot(jpg)
                self._send_json(res)
            except Exception as e:
                self._send_json({"ok": False, "error": str(e)}, code=500)
            return

        if path == "/api/camera/snapshot_delete":
            fname = os.path.basename(str(body.get("name", "")))
            if not re.match(r"^wakina_snap_[0-9_]{8,24}\.jpg$", fname):
                self._send_json({"ok": False, "error": "Invalid snapshot name"}, code=400)
                return
            try:
                (SNAPSHOTS_DIR / fname).unlink(missing_ok=True)
                self._send_json({"ok": True, "snapshots": _list_camera_snapshots()})
            except Exception as e:
                self._send_json({"ok": False, "error": str(e)}, code=500)
            return

        # --- Wakina Write CRUD & Sync ---
        if path == "/api/write/save":
            res = wakina_write.save_note(body)
            self._send_json(res, code=200 if res.get("ok") else 400)
            return

        if path == "/api/write/pin":
            res = wakina_write.toggle_pin(str(body.get("id", "")))
            self._send_json(res, code=200 if res.get("ok") else 404)
            return

        if path == "/api/write/delete":
            res = wakina_write.delete_note(str(body.get("id", "")))
            self._send_json(res, code=200 if res.get("ok") else 404)
            return

        if path == "/api/write/sync":
            res = wakina_write.sync_now(force_all=bool(body.get("force_all", False)))
            self._send_json(res, code=200 if res.get("ok") else 503)
            return

        if path == "/api/system/chime":
            play_chime()
            self._send_json({"ok": True})
            return

        if path == "/api/system/power":
            action = str(body.get("action", ""))
            if action not in ("reboot", "shutdown"):
                self._send_json({"ok": False, "error": "Invalid power action"}, code=400)
                return
            self._send_json({"ok": True, "action": action})
            def do_power():
                time.sleep(0.8)
                subprocess.Popen(["sudo", "systemctl", "reboot" if action == "reboot" else "poweroff"])
            threading.Thread(target=do_power, daemon=True).start()
            return

        self._send_json({"ok": False, "error": "Not found"}, code=404)


def _start_optional_https_server():
    """Starts an optional HTTPS listener on :8443 when self-signed TLS cert exists so LAN browsers can use mic."""
    if not (TLS_CERT.is_file() and TLS_KEY.is_file()):
        return
    try:
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.load_cert_chain(certfile=str(TLS_CERT), keyfile=str(TLS_KEY))
        https_srv = ThreadingHTTPServer(("0.0.0.0", HTTPS_PORT), MasterPiHandler)
        https_srv.socket = ctx.wrap_socket(https_srv.socket, server_side=True)
        threading.Thread(target=https_srv.serve_forever, daemon=True).start()
        print(f"[MASTERPI v5] HTTPS Mic Bridge live at https://{get_lan_ip()}:{HTTPS_PORT}/voice", flush=True)
    except Exception as e:
        print(f"[MASTERPI v5] HTTPS listener skipped ({e})", flush=True)


def main():
    start_udp_beacon(audio_eng)
    _start_optional_https_server()
    server = ThreadingHTTPServer(("0.0.0.0", HTTP_PORT), MasterPiHandler)
    print(f"[MASTERPI v5] Live at http://{get_lan_ip()}:{HTTP_PORT} (mpv IPC + 500-song cache + Groq Voice + UDP :{MASTERPI_UDP_PORT})", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
