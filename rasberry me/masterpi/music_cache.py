#!/usr/bin/env python3
"""
music_cache.py — Master Pi 500-Song Rolling Smart Cache ("Just Like Mobile").

Rules:
  - STRICTLY auto-cache on play (NEVER auto-prefills on its own).
  - Rolling LRU eviction at 500 smart-cached songs (oldest cached_at evicted first).
  - Optional manual permanent Pin tier (local_status = 2, never auto-evicted).
  - Hard 1.5 GB SD free-space safety floor so Pi OS can never run out of disk space.
  - Crash-safe atomic writes (.part -> validate -> fsync -> os.replace) + .bak backups.
  - Local cover-art cache + offline catalog snapshot + offline play/favorite event queue.
"""

from __future__ import annotations

import json
import os
import shutil
import threading
import time
import urllib.request
from pathlib import Path

MAX_SMART_CACHE_DEFAULT = 500
MIN_SD_FREE_BYTES = int(1.5 * 1024 * 1024 * 1024)  # 1.5 GB hard SD safety floor

_WRITE_LOCK = threading.Lock()


def atomic_write_bytes_safe(path: Path, data: bytes, mode: int | None = None, keep_backup: bool = False):
    """Thread-safe, power-cut-safe atomic write with unique temp filenames."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tid = threading.get_ident()
    pid = os.getpid()
    tmp = path.with_name(f"{path.name}.{pid}.{tid}.tmp")
    with _WRITE_LOCK:
        try:
            with open(tmp, "wb") as f:
                f.write(data)
                f.flush()
                os.fsync(f.fileno())
            if mode is not None:
                try:
                    os.chmod(tmp, mode)
                except Exception:
                    pass
            os.replace(tmp, path)
            if keep_backup:
                bak = path.with_name(path.name + ".bak")
                bak_tmp = path.with_name(f"{path.name}.{pid}.{tid}.bak.tmp")
                with open(bak_tmp, "wb") as f:
                    f.write(data)
                    f.flush()
                    os.fsync(f.fileno())
                if mode is not None:
                    try:
                        os.chmod(bak_tmp, mode)
                    except Exception:
                        pass
                os.replace(bak_tmp, bak)
        finally:
            for leftover in (tmp, path.with_name(f"{path.name}.{pid}.{tid}.bak.tmp")):
                if leftover.exists():
                    try:
                        leftover.unlink()
                    except Exception:
                        pass


def load_json_safe(path: Path, default):
    for cand in (path, path.with_name(path.name + ".bak")):
        if cand.is_file() and cand.stat().st_size > 0:
            try:
                return json.loads(cand.read_text(encoding="utf-8"))
            except Exception:
                pass
    return default


class RollingMusicCache:
    """Manages local Pi SD audio cache, art cache, offline catalog snapshot, and offline event queue."""

    def __init__(self, base_dir: Path, max_smart: int = MAX_SMART_CACHE_DEFAULT):
        self.root = base_dir / "music_cache"
        self.smart_dir = self.root / "smart"
        self.pinned_dir = self.root / "pinned"
        self.art_dir = self.root / "art"
        self.index_file = self.root / "index.json"
        self.catalog_file = self.root / "catalog.json"
        self.events_file = self.root / "pending_events.json"

        self.max_smart = max(50, min(1000, int(max_smart)))
        self.lock = threading.RLock()
        self.in_flight: set[str] = set()
        self.entries: dict[str, dict] = {}
        self.pending_events: list[dict] = []

        for d in (self.smart_dir, self.pinned_dir, self.art_dir):
            d.mkdir(parents=True, exist_ok=True)

        self._cleanup_orphans()
        self._load_index()
        self._load_events()

    def _cleanup_orphans(self):
        for d in (self.smart_dir, self.pinned_dir, self.art_dir, self.root):
            try:
                for p in d.iterdir():
                    if p.is_file() and (p.name.endswith(".part") or p.name.endswith(".tmp")):
                        p.unlink(missing_ok=True)
            except Exception:
                pass

    def _load_index(self):
        raw = load_json_safe(self.index_file, {"tracks": {}})
        tracks = raw.get("tracks", {}) if isinstance(raw, dict) else {}
        valid: dict[str, dict] = {}
        changed = False
        for tid, meta in tracks.items():
            if not isinstance(meta, dict):
                changed = True
                continue
            fpath = Path(str(meta.get("path") or ""))
            if fpath.is_file() and fpath.stat().st_size >= 4096:
                meta["size"] = fpath.stat().st_size
                meta["status"] = 2 if int(meta.get("status", 1)) == 2 else 1
                valid[str(tid)] = meta
            else:
                changed = True
        with self.lock:
            self.entries = valid
        if changed:
            self._save_index()

    def _save_index(self):
        with self.lock:
            payload = {"version": 1, "max_smart": self.max_smart, "tracks": self.entries}
        atomic_write_bytes_safe(
            self.index_file,
            (json.dumps(payload, ensure_ascii=False) + "\n").encode("utf-8"),
            keep_backup=True,
        )

    def _load_events(self):
        raw = load_json_safe(self.events_file, [])
        with self.lock:
            self.pending_events = raw if isinstance(raw, list) else []

    def _save_events(self):
        with self.lock:
            data = list(self.pending_events[-500:])
        atomic_write_bytes_safe(
            self.events_file,
            (json.dumps(data, ensure_ascii=False) + "\n").encode("utf-8"),
            keep_backup=True,
        )

    # --- Catalog Snapshot (Instant Boot + Offline Library) ---
    def save_catalog_snapshot(self, tracks: list[dict], latest_update: str = "", smart_profile: dict | None = None):
        payload = {
            "saved_at": time.time(),
            "latest_update": latest_update,
            "tracks": tracks,
            "smart_profile": smart_profile or {},
        }
        atomic_write_bytes_safe(
            self.catalog_file,
            (json.dumps(payload, ensure_ascii=False) + "\n").encode("utf-8"),
            keep_backup=True,
        )

    def load_catalog_snapshot(self) -> dict:
        raw = load_json_safe(self.catalog_file, {})
        if not isinstance(raw, dict):
            return {"tracks": [], "latest_update": "", "smart_profile": {}}
        return {
            "tracks": raw.get("tracks") if isinstance(raw.get("tracks"), list) else [],
            "latest_update": str(raw.get("latest_update") or ""),
            "smart_profile": raw.get("smart_profile") if isinstance(raw.get("smart_profile"), dict) else {},
        }

    # --- Offline Event Queue ---
    def queue_event(self, ev: dict):
        with self.lock:
            self.pending_events.append(ev)
            if len(self.pending_events) > 500:
                self.pending_events = self.pending_events[-500:]
        self._save_events()

    def take_pending_events(self) -> list[dict]:
        with self.lock:
            if not self.pending_events:
                return []
            batch = list(self.pending_events)
            self.pending_events.clear()
        self._save_events()
        return batch

    def restore_pending_events(self, events: list[dict]):
        if not events:
            return
        with self.lock:
            self.pending_events = (events + self.pending_events)[-500:]
        self._save_events()

    # --- Audio & Art Lookups ---
    def get_local_status(self, track_id: str) -> int:
        """0 = remote only, 1 = smart rolling cache, 2 = permanent pinned."""
        tid = str(track_id)
        with self.lock:
            meta = self.entries.get(tid)
            if not meta:
                return 0
            p = Path(str(meta.get("path") or ""))
            if p.is_file():
                return int(meta.get("status", 1))
            self.entries.pop(tid, None)
        return 0

    def get_local_audio_path(self, track_id: str) -> Path | None:
        tid = str(track_id)
        with self.lock:
            meta = self.entries.get(tid)
            if not meta:
                return None
            p = Path(str(meta.get("path") or ""))
            if p.is_file() and p.stat().st_size >= 4096:
                return p
            self.entries.pop(tid, None)
        self._save_index()
        return None

    def get_local_art_path(self, track_id: str) -> Path | None:
        p = self.art_dir / f"{track_id}.img"
        if p.is_file() and p.stat().st_size > 150:
            return p
        return None

    def save_art_bytes(self, track_id: str, raw: bytes) -> Path | None:
        if not raw or len(raw) < 150:
            return None
        dest = self.art_dir / f"{track_id}.img"
        try:
            atomic_write_bytes_safe(dest, raw)
            return dest
        except Exception:
            return None

    def cached_id_set(self) -> set[str]:
        with self.lock:
            return set(self.entries.keys())

    def pinned_id_set(self) -> set[str]:
        with self.lock:
            return {k for k, v in self.entries.items() if int(v.get("status", 1)) == 2}

    def touch_lru(self, track_id: str):
        """Updates cached_at timestamp when an already-cached song is played so favorites stay warm."""
        tid = str(track_id)
        changed = False
        with self.lock:
            meta = self.entries.get(tid)
            if meta:
                meta["cached_at"] = time.time()
                changed = True
        if changed:
            self._save_index()

    # --- Rolling Auto-Cache on Play + Manual Pin/Unpin ---
    def cache_track_async(
        self,
        track: dict,
        stream_url: str,
        art_url: str,
        headers: dict[str, str],
        pin: bool = False,
        on_done=None,
    ) -> bool:
        """Caches a track in the background without blocking playback. Never pre-fills unplayed songs."""
        tid = str(track.get("id") or "")
        if not tid:
            return False

        with self.lock:
            existing = self.entries.get(tid)
            if existing and Path(str(existing.get("path") or "")).is_file():
                # Already cached: bump LRU, or upgrade smart -> pinned if requested
                if pin and int(existing.get("status", 1)) != 2:
                    pass
                else:
                    existing["cached_at"] = time.time()
                    self._save_index()
                    return False
            if tid in self.in_flight:
                return False
            self.in_flight.add(tid)

        def worker():
            ok = False
            try:
                ok = self._download_and_store(track, stream_url, art_url, headers, pin=pin)
            finally:
                with self.lock:
                    self.in_flight.discard(tid)
                if callable(on_done):
                    try:
                        on_done(tid, ok)
                    except Exception:
                        pass

        threading.Thread(target=worker, daemon=True).start()
        return True

    def _download_and_store(
        self,
        track: dict,
        stream_url: str,
        art_url: str,
        headers: dict[str, str],
        pin: bool = False,
    ) -> bool:
        tid = str(track.get("id") or "")
        ext = str(track.get("ext") or "mp3").lower().lstrip(".") or "mp3"
        target_dir = self.pinned_dir if pin else self.smart_dir

        # Fast-path upgrade: smart -> pinned move without re-downloading
        with self.lock:
            existing = self.entries.get(tid)
        if pin and existing and int(existing.get("status", 1)) == 1:
            old_p = Path(str(existing.get("path") or ""))
            if old_p.is_file():
                new_p = self.pinned_dir / old_p.name
                try:
                    shutil.copy2(old_p, new_p)
                    old_p.unlink(missing_ok=True)
                    with self.lock:
                        existing["status"] = 2
                        existing["path"] = str(new_p)
                        existing["cached_at"] = time.time()
                    self._save_index()
                    return True
                except Exception:
                    pass

        # Enforce hard 1.5 GB SD safety floor BEFORE downloading
        if not self._ensure_disk_headroom(needed_bytes=12 * 1024 * 1024, allow_evict=not pin):
            return False

        part_path = target_dir / f"{tid}.{ext}.part"
        try:
            req = urllib.request.Request(stream_url, headers=headers)
            total = 0
            first_bytes = b""
            with urllib.request.urlopen(req, timeout=45.0) as resp:
                if getattr(resp, "status", 200) != 200:
                    return False
                with open(part_path, "wb") as f:
                    while True:
                        chunk = resp.read(65536)
                        if not chunk:
                            break
                        if not first_bytes:
                            first_bytes = chunk[:16]
                        total += len(chunk)
                        if total > 45 * 1024 * 1024:  # Sanity 45 MB cap per song
                            return False
                        f.write(chunk)
                    f.flush()
                    os.fsync(f.fileno())

            # Reject tiny/corrupt files or HTML error responses (just like MSpot Mobile)
            if total < 4096:
                part_path.unlink(missing_ok=True)
                return False
            if len(first_bytes) >= 5 and first_bytes[:1] == b"<" and first_bytes[1:2].lower() in (b"h", b"!", b"?"):
                part_path.unlink(missing_ok=True)
                return False

            # Detect WebM magic bytes cleanly
            final_ext = "webm" if first_bytes.startswith(b"\x1a\x45\xdf\xa3") else ext
            final_path = target_dir / f"{tid}.{final_ext}"
            os.replace(part_path, final_path)

            # Also cache cover art locally so offline UI looks sharp
            art_path = self.get_local_art_path(tid)
            if not art_path and art_url:
                try:
                    art_req = urllib.request.Request(art_url, headers=headers)
                    with urllib.request.urlopen(art_req, timeout=6.0) as aresp:
                        araw = aresp.read(512 * 1024)
                        if len(araw) > 200:
                            art_path = self.save_art_bytes(tid, araw)
                except Exception:
                    pass

            with self.lock:
                self.entries[tid] = {
                    "id": tid,
                    "status": 2 if pin else 1,
                    "path": str(final_path),
                    "art_path": str(art_path) if art_path else "",
                    "ext": final_ext,
                    "size": total,
                    "cached_at": time.time(),
                    "title": track.get("title") or track.get("filename") or "",
                    "artist": track.get("artist") or "Local Music",
                }
            if not pin:
                self._enforce_rolling_cap()
            self._save_index()
            return True
        except Exception:
            part_path.unlink(missing_ok=True)
            return False

    def _ensure_disk_headroom(self, needed_bytes: int = 0, allow_evict: bool = True) -> bool:
        try:
            free = shutil.disk_usage(self.root).free
        except Exception:
            return True
        if free - needed_bytes >= MIN_SD_FREE_BYTES:
            return True
        if not allow_evict:
            return False
        # Evict oldest rolling smart-cached tracks until SD free headroom is restored
        with self.lock:
            smart_items = [
                (tid, m) for tid, m in self.entries.items() if int(m.get("status", 1)) == 1
            ]
        smart_items.sort(key=lambda kv: float(kv[1].get("cached_at", 0.0)))
        for tid, meta in smart_items:
            self._delete_entry_locked(tid, keep_art=False)
            try:
                if shutil.disk_usage(self.root).free - needed_bytes >= MIN_SD_FREE_BYTES:
                    self._save_index()
                    return True
            except Exception:
                break
        self._save_index()
        try:
            return shutil.disk_usage(self.root).free - needed_bytes >= MIN_SD_FREE_BYTES
        except Exception:
            return False

    def _enforce_rolling_cap(self):
        with self.lock:
            smart_items = [
                (tid, m) for tid, m in self.entries.items() if int(m.get("status", 1)) == 1
            ]
            if len(smart_items) <= self.max_smart:
                return
            smart_items.sort(key=lambda kv: float(kv[1].get("cached_at", 0.0)))
            excess = len(smart_items) - self.max_smart
            for tid, _ in smart_items[:excess]:
                self._delete_entry_locked(tid, keep_art=False)

    def _delete_entry_locked(self, tid: str, keep_art: bool = False):
        meta = self.entries.pop(tid, None)
        if not meta:
            return
        p = Path(str(meta.get("path") or ""))
        try:
            p.unlink(missing_ok=True)
        except Exception:
            pass
        if not keep_art:
            art_p = self.art_dir / f"{tid}.img"
            try:
                art_p.unlink(missing_ok=True)
            except Exception:
                pass

    def unpin_track(self, track_id: str) -> dict:
        """Downgrades pinned track back to smart cache (or deletes if file missing)."""
        tid = str(track_id)
        with self.lock:
            meta = self.entries.get(tid)
            if not meta or int(meta.get("status", 1)) != 2:
                return {"ok": False, "error": "Track is not pinned"}
            old_p = Path(str(meta.get("path") or ""))
            if old_p.is_file():
                new_p = self.smart_dir / old_p.name
                try:
                    shutil.copy2(old_p, new_p)
                    old_p.unlink(missing_ok=True)
                    meta["status"] = 1
                    meta["path"] = str(new_p)
                    meta["cached_at"] = time.time()
                    self._enforce_rolling_cap()
                    self._save_index()
                    return {"ok": True, "status": 1, "cache": self.stats()}
                except Exception as e:
                    return {"ok": False, "error": str(e)}
            self._delete_entry_locked(tid)
        self._save_index()
        return {"ok": True, "status": 0, "cache": self.stats()}

    def remove_track(self, track_id: str) -> dict:
        tid = str(track_id)
        with self.lock:
            if tid not in self.entries:
                return {"ok": False, "error": "Track not in Pi cache"}
            self._delete_entry_locked(tid)
        self._save_index()
        return {"ok": True, "cache": self.stats()}

    def clear_smart_cache(self) -> dict:
        removed = 0
        with self.lock:
            smart_ids = [tid for tid, m in self.entries.items() if int(m.get("status", 1)) == 1]
            for tid in smart_ids:
                self._delete_entry_locked(tid)
                removed += 1
        self._save_index()
        return {"ok": True, "removed": removed, "cache": self.stats()}

    def stats(self) -> dict:
        with self.lock:
            smart_count = 0
            pinned_count = 0
            total_bytes = 0
            for m in self.entries.values():
                if int(m.get("status", 1)) == 2:
                    pinned_count += 1
                else:
                    smart_count += 1
                total_bytes += int(m.get("size") or 0)
            downloading = len(self.in_flight)
            pending = len(self.pending_events)
        try:
            du = shutil.disk_usage(self.root)
            sd_free_gb = round(du.free / (1024 ** 3), 2)
        except Exception:
            sd_free_gb = 0.0
        return {
            "smart_count": smart_count,
            "pinned_count": pinned_count,
            "offline_count": smart_count + pinned_count,
            "max_smart": self.max_smart,
            "total_mb": round(total_bytes / (1024 * 1024), 1),
            "downloading": downloading,
            "pending_events": pending,
            "sd_free_gb": sd_free_gb,
            "min_free_gb": round(MIN_SD_FREE_BYTES / (1024 ** 3), 2),
        }
