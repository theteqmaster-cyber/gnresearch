#!/usr/bin/env python3
"""Download Seagate — Managed aria2c JSON-RPC Backend (Multi-Stream, Self-Healing, QLinker-Ready)."""

import atexit
import json
import os
import re
import secrets
import shutil
import socket
import subprocess
import time
import urllib.parse
import urllib.request
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent
QUEUE_FILE = APP_DIR / "links_queue.json"
SESSION_FILE = APP_DIR / ".seagate_aria2.session"
LOG_FILE = APP_DIR / "aria2_engine.log"

COVERT_MOUNT = Path("/media/mphatic/covert")
DEFAULT_SSD_DIR = Path.home() / "Downloads" / "Seagate"
DEFAULT_COVERT_DIR = COVERT_MOUNT / "Downloads"
FALLBACK_HOME_DIR = DEFAULT_SSD_DIR

BROWSER_UA = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)


def _find_free_port(preferred: int = 6899) -> int:
    for port in (preferred, 6900, 6901, 6902, 0):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("127.0.0.1", port))
                return s.getsockname()[1]
            except OSError:
                continue
    return preferred


def sanitize_filename(name: str) -> str:
    name = (name or "").strip().strip('"').strip("'")
    name = os.path.basename(name)
    name = re.sub(r"[\x00-\x1f<>:\\|?*]+", "_", name).strip(". ")
    if len(name) > 140:
        stem, dot, ext = name.rpartition(".")
        if dot and len(ext) <= 10:
            name = stem[:125] + "." + ext
        else:
            name = name[:140]
    return name


def infer_filename_from_url(url: str) -> str:
    u = url.strip()
    if u.lower().startswith("magnet:"):
        m = re.search(r"[?&]dn=([^&]+)", u, re.IGNORECASE)
        if m:
            return sanitize_filename(urllib.parse.unquote_plus(m.group(1))) or "magnet_download"
        return f"magnet_{int(time.time())}"
    parsed = urllib.parse.urlparse(u)
    raw_name = Path(urllib.parse.unquote(parsed.path)).name
    clean = sanitize_filename(raw_name)
    # Avoid ugly long opaque token strings with no file extension
    if not clean or (len(clean) > 48 and "." not in clean):
        return ""
    return clean


def _parse_content_disposition(header_val: str) -> str:
    if not header_val:
        return ""
    # RFC 5987 filename*=UTF-8''...
    m_star = re.search(r"filename\*\s*=\s*(?:UTF-8''|utf-8'')?([^;\r\n]+)", header_val, re.IGNORECASE)
    if m_star:
        return sanitize_filename(urllib.parse.unquote(m_star.group(1).strip().strip('"')))
    m_plain = re.search(r'filename\s*=\s*"([^"]+)"|filename\s*=\s*([^;\r\n]+)', header_val, re.IGNORECASE)
    if m_plain:
        raw = m_plain.group(1) or m_plain.group(2) or ""
        return sanitize_filename(urllib.parse.unquote(raw.strip()))
    return ""


def probe_url_metadata(url: str, timeout: float = 4.5) -> dict:
    """
    Lightweight probe to discover real Content-Disposition filename and Content-Length
    without downloading the file. Safe to run in a background worker thread.
    """
    url = url.strip()
    result = {
        "url": url,
        "filename": infer_filename_from_url(url),
        "size": 0,
        "accept_ranges": True,
        "supports_bounded_range": True,
        "content_type": "",
    }
    if url.lower().startswith("magnet:"):
        return result

    headers = {"User-Agent": BROWSER_UA, "Accept": "*/*"}

    def _inspect_resp(resp, expected_end: int | None = None):
        cd = resp.headers.get("Content-Disposition", "")
        cd_name = _parse_content_disposition(cd)
        if cd_name:
            result["filename"] = cd_name
        else:
            final_url = getattr(resp, "url", "") or url
            inferred = infer_filename_from_url(final_url)
            if inferred:
                result["filename"] = inferred

        cl = resp.headers.get("Content-Length", "")
        cr = resp.headers.get("Content-Range", "")
        if cr and "/" in cr:
            m_cr = re.match(r"bytes\s+(\d+)-(\d+)/(\d+)", cr.strip(), re.IGNORECASE)
            if m_cr:
                r_end = int(m_cr.group(2))
                r_tot = int(m_cr.group(3))
                result["size"] = r_tot
                # Detect hosts (like dl.fuckingfast.co) that ignore END byte in Range: bytes=0-1023
                if expected_end is not None and r_end > expected_end:
                    result["supports_bounded_range"] = False
            else:
                tot = cr.rsplit("/", 1)[-1].strip()
                if tot.isdigit():
                    result["size"] = int(tot)
        elif cl.isdigit():
            result["size"] = int(cl)
            if expected_end is not None and int(cl) > (expected_end + 1) and resp.status == 200:
                result["accept_ranges"] = False
                result["supports_bounded_range"] = False

        ar = (resp.headers.get("Accept-Ranges", "") or "").lower()
        if ar == "none":
            result["accept_ranges"] = False
            result["supports_bounded_range"] = False
        result["content_type"] = resp.headers.get("Content-Type", "")

    # Probe with bounded 1 KB GET first (detects Content-Disposition, real size, AND broken END-byte Range servers!)
    got_range_probe = False
    try:
        req = urllib.request.Request(url, headers={**headers, "Range": "bytes=0-1023"}, method="GET")
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            _inspect_resp(resp, expected_end=1023)
            got_range_probe = True
    except Exception:
        pass

    if not got_range_probe:
        try:
            req = urllib.request.Request(url, headers=headers, method="HEAD")
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                _inspect_resp(resp, expected_end=None)
        except Exception:
            pass

    if not result["filename"]:
        # Graceful fallback name with extension guess from Content-Type
        ct = result["content_type"].lower()
        ext = ".bin"
        if "mp4" in ct:
            ext = ".mp4"
        elif "zip" in ct:
            ext = ".zip"
        elif "pdf" in ct:
            ext = ".pdf"
        elif "x-rar" in ct:
            ext = ".rar"
        elif "iso" in ct:
            ext = ".iso"
        elif "mpeg" in ct or "mp3" in ct:
            ext = ".mp3"
        result["filename"] = f"download_{time.strftime('%Y%m%d_%H%M%S')}{ext}"
    return result


class Aria2Backend:
    """Starts and controls a private local aria2c JSON-RPC daemon."""

    def __init__(self):
        self.config = self._load_queue_config()
        self.download_dir = self._resolve_initial_dir()
        self.max_concurrent = int(self.config.get("max_concurrent", 4))
        self.conn_per_file = int(self.config.get("connections_per_file", 8))
        self.speed_cap = str(self.config.get("speed_cap", "0"))

        self.rpc_port = _find_free_port(6899)
        self.rpc_secret = secrets.token_hex(12)
        self.rpc_url = f"http://127.0.0.1:{self.rpc_port}/jsonrpc"

        self.proc: subprocess.Popen | None = None
        self.session_file = SESSION_FILE
        self.log_file = LOG_FILE
        self._req_id = 0

        # Track status transitions for once-only completion/error events
        self._last_statuses: dict[str, str] = {}
        self._was_any_active = False
        self._single_stream_gids: set[str] = set()
        self._auto_retried_urls: set[str] = set()
        self._single_stream_hosts: set[str] = set(self.config.get("single_stream_hosts", []))

        atexit.register(self.shutdown)

    def _resolve_initial_dir(self) -> Path:
        configured = self.config.get("download_dir", "").strip()
        if configured:
            p = Path(configured).expanduser()
            if str(p).startswith(str(COVERT_MOUNT)):
                if COVERT_MOUNT.exists():
                    return p
            else:
                return p
        return DEFAULT_SSD_DIR

    def _load_queue_config(self) -> dict:
        if QUEUE_FILE.exists():
            try:
                data = json.loads(QUEUE_FILE.read_text(encoding="utf-8"))
                if isinstance(data, dict):
                    return data
            except Exception:
                pass
        return {
            "download_dir": str(DEFAULT_SSD_DIR),
            "max_concurrent": 4,
            "connections_per_file": 8,
            "speed_cap": "0",
            "auto_catch_clipboard": False,
            "items": [],
        }

    def save_queue_config(self):
        self.config["download_dir"] = str(self.download_dir)
        self.config["max_concurrent"] = self.max_concurrent
        self.config["connections_per_file"] = self.conn_per_file
        self.config["speed_cap"] = self.speed_cap
        self.config["single_stream_hosts"] = sorted(self._single_stream_hosts)
        try:
            QUEUE_FILE.write_text(json.dumps(self.config, indent=2) + "\n", encoding="utf-8")
        except Exception:
            pass

    def start(self):
        """Launch private aria2c RPC daemon and restore any unfinished session items."""
        self.download_dir.mkdir(parents=True, exist_ok=True)
        if not self.session_file.exists():
            self.session_file.touch()

        # Keep engine log tidy on startup (> 1 MB -> rotate/truncate)
        try:
            if self.log_file.exists() and self.log_file.stat().st_size > 1_048_576:
                self.log_file.write_text("", encoding="utf-8")
        except Exception:
            pass

        cmd = [
            "aria2c",
            "--enable-rpc=true",
            "--rpc-listen-all=false",
            f"--rpc-listen-port={self.rpc_port}",
            f"--rpc-secret={self.rpc_secret}",
            f"--dir={self.download_dir}",
            f"--max-concurrent-downloads={self.max_concurrent}",
            f"--max-connection-per-server={self.conn_per_file}",
            f"--split={self.conn_per_file}",
            "--min-split-size=2M",
            "--continue=true",
            "--content-disposition-default-utf8=true",
            "--auto-file-renaming=true",
            "--allow-overwrite=false",
            "--file-allocation=falloc",
            "--max-tries=0",
            "--retry-wait=4",
            "--timeout=30",
            "--connect-timeout=15",
            f"--max-overall-download-limit={self.speed_cap}",
            "--summary-interval=0",
            "--console-log-level=warn",
            f"--log={self.log_file}",
            "--log-level=notice",
            f"--user-agent={BROWSER_UA}",
            f"--input-file={self.session_file}",
            f"--save-session={self.session_file}",
            "--save-session-interval=15",
            "--force-save=true",
            "--pause=true",
            "--auto-save-interval=20",
        ]

        self.proc = subprocess.Popen(
            cmd,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

        deadline = time.monotonic() + 6.0
        while time.monotonic() < deadline:
            if self.proc.poll() is not None:
                raise RuntimeError(
                    f"aria2c exited early (code {self.proc.returncode}). Check {self.log_file}."
                )
            try:
                self.call("aria2.getVersion")
                break
            except Exception:
                time.sleep(0.15)
        else:
            raise RuntimeError("Timed out waiting for aria2c JSON-RPC to start.")

        self._reconcile_initial_queue()
        # Seed initial status map so restored tasks don't trigger stale notifications on boot
        for item in self._fetch_all_raw_tasks():
            gid = item.get("gid", "")
            if gid:
                self._last_statuses[gid] = item.get("status", "paused")

    def _reconcile_initial_queue(self):
        existing_urls = set()
        existing_names = set()
        for item in self._fetch_all_raw_tasks():
            fname = self._extract_filename(item)
            url = self._extract_url(item)
            if fname:
                existing_names.add(fname)
            if url:
                existing_urls.add(url)

        for entry in list(self.config.get("items", [])):
            url = (entry.get("url") or "").strip()
            fname = (entry.get("filename") or "").strip() or infer_filename_from_url(url)
            target_dir = Path(entry.get("dir") or str(self.download_dir))
            if not url or url in existing_urls or (fname and fname in existing_names):
                continue
            if fname:
                disk_path = target_dir / fname
                ctrl_path = target_dir / f"{fname}.aria2"
                if disk_path.exists() and disk_path.stat().st_size > 0 and not ctrl_path.exists():
                    continue
            try:
                self.add_download(
                    url,
                    filename=fname or None,
                    start_paused=True,
                    persist=False,
                    save_dir=target_dir if target_dir.exists() else self.download_dir,
                )
            except Exception:
                pass
        self.save_session()

    def call(self, method: str, params: list | None = None):
        self._req_id += 1
        full_params = [f"token:{self.rpc_secret}"] + (params or [])
        payload = json.dumps({
            "jsonrpc": "2.0",
            "id": str(self._req_id),
            "method": method,
            "params": full_params,
        }).encode("utf-8")

        req = urllib.request.Request(
            self.rpc_url,
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=4.0) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        if "error" in body:
            raise RuntimeError(body["error"].get("message", str(body["error"])))
        return body.get("result")

    def set_download_dir(self, new_dir: str | Path) -> Path:
        p = Path(new_dir).expanduser().resolve()
        p.mkdir(parents=True, exist_ok=True)
        self.download_dir = p
        self.call("aria2.changeGlobalOption", [{"dir": str(p)}])
        self.save_queue_config()
        return p

    def add_download(
        self,
        url: str,
        filename: str | None = None,
        start_paused: bool = False,
        persist: bool = True,
        single_stream: bool = False,
        save_dir: Path | None = None,
    ) -> str:
        url = url.strip()
        if not url:
            raise ValueError("Download URL cannot be empty.")

        target_dir = save_dir or self.download_dir
        target_dir.mkdir(parents=True, exist_ok=True)

        clean_name = sanitize_filename(filename or "") if filename else ""
        host = (urllib.parse.urlparse(url).hostname or "").lower()
        if host and host in self._single_stream_hosts:
            single_stream = True
        conns = 1 if single_stream else self.conn_per_file

        opts = {
            "dir": str(target_dir),
            "continue": "true",
            "max-connection-per-server": str(conns),
            "split": str(conns),
            "min-split-size": "2M",
            "pause": "true" if start_paused else "false",
        }
        if clean_name:
            opts["out"] = clean_name

        gid = str(self.call("aria2.addUri", [[url], opts]))
        if single_stream:
            self._single_stream_gids.add(gid)
        self._last_statuses[gid] = "paused" if start_paused else "active"

        if persist:
            items = self.config.setdefault("items", [])
            stored_name = clean_name or infer_filename_from_url(url) or gid
            updated = False
            for it in items:
                if (clean_name and it.get("filename") == clean_name) or it.get("url") == url:
                    it["url"] = url
                    it["filename"] = stored_name
                    it["dir"] = str(target_dir)
                    updated = True
                    break
            if not updated:
                items.append({"filename": stored_name, "url": url, "dir": str(target_dir)})
            self.save_queue_config()

        self.save_session()
        return gid

    def start_all(self):
        self.call("aria2.unpauseAll")
        self.save_session()

    def remember_single_stream_host(self, url: str):
        host = (urllib.parse.urlparse(url).hostname or "").lower()
        if host and host not in self._single_stream_hosts:
            self._single_stream_hosts.add(host)
            self.save_queue_config()

    def pause_all(self):
        self.call("aria2.pauseAll")
        self.save_session()

    def pause_one(self, gid: str):
        self.call("aria2.pause", [gid])
        self.save_session()

    def resume_one(self, gid: str):
        self.call("aria2.unpause", [gid])
        self.save_session()

    def retry_one(self, gid: str, filename: str = "", url: str = "", single_stream: bool = False) -> str:
        """Re-queue an errored or stopped download, optionally in Safe Single-Stream mode."""
        target_dir = self.download_dir
        if gid:
            try:
                info = self.call("aria2.tellStatus", [gid])
                if not url:
                    url = self._extract_url(info)
                if not filename:
                    filename = self._extract_filename(info)
                d = info.get("dir", "")
                if d:
                    target_dir = Path(d)
                st = info.get("status", "")
                if st in ("active", "waiting", "paused"):
                    self.call("aria2.forceRemove", [gid])
                self.call("aria2.removeDownloadResult", [gid])
            except Exception:
                pass
            self._last_statuses.pop(gid, None)

        if not url:
            raise ValueError("No URL available to retry this download.")
        if single_stream:
            self._auto_retried_urls.add(url)
        return self.add_download(
            url,
            filename=filename or None,
            start_paused=False,
            persist=True,
            single_stream=single_stream,
            save_dir=target_dir,
        )

    def remove_one(self, gid: str, filename: str = "", delete_files: bool = False):
        """Remove a task from aria2c and queue config (keeps finished files safe unless delete_files=True)."""
        filepath = None
        if gid:
            try:
                info = self.call("aria2.tellStatus", [gid])
                st = info.get("status", "")
                files = info.get("files") or []
                if files and files[0].get("path"):
                    filepath = Path(files[0]["path"])
                if not filename:
                    filename = self._extract_filename(info)
                if st in ("active", "waiting", "paused"):
                    self.call("aria2.forceRemove", [gid])
                try:
                    self.call("aria2.removeDownloadResult", [gid])
                except Exception:
                    pass
            except Exception:
                pass
            self._last_statuses.pop(gid, None)
            self._single_stream_gids.discard(gid)

        if filename:
            items = self.config.get("items", [])
            self.config["items"] = [it for it in items if it.get("filename") != filename]
            self.save_queue_config()

        if delete_files and filepath and filepath.exists():
            try:
                filepath.unlink()
                ctrl = Path(str(filepath) + ".aria2")
                if ctrl.exists():
                    ctrl.unlink()
            except Exception:
                pass
        self.save_session()

    def clear_completed(self) -> int:
        """Clear finished & removed rows from UI/queue without deleting downloaded files on disk."""
        cleared = 0
        try:
            stopped = self.call("aria2.tellStopped", [0, 200, ["gid", "status", "files"]]) or []
            completed_names = set()
            for item in stopped:
                st = item.get("status", "")
                gid = item.get("gid", "")
                if st in ("complete", "removed"):
                    fname = self._extract_filename(item)
                    if fname:
                        completed_names.add(fname)
                    try:
                        self.call("aria2.removeDownloadResult", [gid])
                        cleared += 1
                    except Exception:
                        pass
                    self._last_statuses.pop(gid, None)

            # Also prune completed items from links_queue.json
            kept = []
            for it in self.config.get("items", []):
                fname = it.get("filename", "")
                d = Path(it.get("dir") or str(self.download_dir))
                disk_path = d / fname if fname else None
                ctrl_path = d / f"{fname}.aria2" if fname else None
                is_done_on_disk = bool(
                    disk_path and disk_path.exists() and disk_path.stat().st_size > 0 and not ctrl_path.exists()
                )
                if fname in completed_names or is_done_on_disk:
                    if fname not in completed_names:
                        cleared += 1
                    continue
                kept.append(it)
            self.config["items"] = kept
            self.save_queue_config()
        except Exception:
            pass
        self.save_session()
        return cleared

    def set_global_speed_limit(self, limit_str: str):
        """e.g. '0' (unlimited), '10M', '5M', '2M', '1M'."""
        self.speed_cap = str(limit_str)
        self.call("aria2.changeGlobalOption", [{"max-overall-download-limit": self.speed_cap}])
        self.save_queue_config()

    def swap_url(self, gid: str, filename: str, new_url: str, auto_resume: bool = True) -> str:
        """Hot-swap an expired download URL while preserving every downloaded byte on disk."""
        new_url = new_url.strip()
        if not new_url:
            raise ValueError("New URL cannot be empty.")

        for it in self.config.setdefault("items", []):
            if it.get("filename") == filename:
                it["url"] = new_url
                break
        self.save_queue_config()

        if not gid:
            return self.add_download(new_url, filename=filename, start_paused=(not auto_resume), persist=False)

        status_info = self.call("aria2.tellStatus", [gid])
        st = status_info.get("status", "")
        target_dir = Path(status_info.get("dir") or str(self.download_dir))

        if st in ("error", "removed"):
            try:
                self.call("aria2.removeDownloadResult", [gid])
            except Exception:
                pass
            self._last_statuses.pop(gid, None)
            return self.add_download(
                new_url,
                filename=filename,
                start_paused=(not auto_resume),
                persist=False,
                save_dir=target_dir,
            )

        was_active = st == "active"
        if was_active:
            try:
                self.call("aria2.pause", [gid])
                time.sleep(0.25)
            except Exception:
                pass

        old_uris = []
        for f in status_info.get("files", []):
            for u in f.get("uris", []):
                uri_str = u.get("uri")
                if uri_str and uri_str not in old_uris:
                    old_uris.append(uri_str)

        self.call("aria2.changeUri", [gid, 1, old_uris, [new_url]])
        if auto_resume or was_active:
            self.call("aria2.unpause", [gid])
        self.save_session()
        return gid

    def save_session(self):
        try:
            self.call("aria2.saveSession")
        except Exception:
            pass

    def _fetch_all_raw_tasks(self) -> list[dict]:
        fields = [
            "gid",
            "status",
            "dir",
            "totalLength",
            "completedLength",
            "downloadSpeed",
            "connections",
            "errorCode",
            "errorMessage",
            "files",
        ]
        active = self.call("aria2.tellActive", [fields]) or []
        waiting = self.call("aria2.tellWaiting", [0, 200, fields]) or []
        stopped = self.call("aria2.tellStopped", [0, 200, fields]) or []
        return active + waiting + stopped

    def _extract_filepath(self, item: dict) -> str:
        files = item.get("files") or []
        if files and files[0].get("path"):
            return str(files[0]["path"])
        return ""

    def _extract_filename(self, item: dict) -> str:
        fp = self._extract_filepath(item)
        if fp:
            return Path(fp).name
        url = self._extract_url(item)
        if url:
            inferred = infer_filename_from_url(url)
            if inferred:
                return inferred
        return f"task_{item.get('gid', 'unknown')[:8]}"

    def _extract_url(self, item: dict) -> str:
        files = item.get("files") or []
        if files:
            uris = files[0].get("uris") or []
            if uris:
                return uris[0].get("uri", "")
        return ""

    def poll_snapshot(self) -> dict:
        """Return live ground-truth progress, speeds, ETA, disk free space, and state-change events."""
        raw_tasks = self._fetch_all_raw_tasks()
        gstat = self.call("aria2.getGlobalStat") or {}

        rows = []
        events = []
        seen_names = set()
        total_done = 0
        total_size = 0
        total_speed = int(gstat.get("downloadSpeed", 0) or 0)
        counts = {"active": 0, "waiting": 0, "paused": 0, "complete": 0, "error": 0}

        for item in raw_tasks:
            st = item.get("status", "waiting")
            if st == "removed":
                continue

            gid = item.get("gid", "")
            fname = self._extract_filename(item)
            fpath = self._extract_filepath(item)
            url = self._extract_url(item)
            d_dir = item.get("dir", str(self.download_dir))
            seen_names.add(fname)

            if st in counts:
                counts[st] += 1

            comp = int(item.get("completedLength", 0) or 0)
            tot = int(item.get("totalLength", 0) or 0)
            spd = int(item.get("downloadSpeed", 0) or 0)
            conns = int(item.get("connections", 0) or 0)
            err_code = str(item.get("errorCode", "") or "")
            err_msg = str(item.get("errorMessage", "") or "")

            total_done += comp
            total_size += tot

            pct = (comp / tot * 100.0) if tot > 0 else (100.0 if st == "complete" else 0.0)
            eta_sec = int((tot - comp) / spd) if (spd > 0 and tot > comp) else -1

            row = {
                "gid": gid,
                "filename": fname,
                "filepath": fpath or str(Path(d_dir) / fname),
                "dir": d_dir,
                "url": url,
                "status": st,
                "completed": comp,
                "total": tot,
                "pct": pct,
                "speed": spd,
                "connections": conns,
                "eta_sec": eta_sec,
                "error_code": err_code,
                "error_message": err_msg,
                "single_stream": gid in self._single_stream_gids,
            }
            rows.append(row)

            # Detect clean one-shot status transitions
            prev = self._last_statuses.get(gid)
            if prev != st:
                self._last_statuses[gid] = st
                if st == "complete" and prev in ("active", "waiting"):
                    events.append({"type": "completed", "row": row})
                elif st == "error" and prev in ("active", "waiting", "paused", None):
                    if err_code == "8" and url and url not in self._auto_retried_urls:
                        events.append({"type": "range_error", "row": row})
                    else:
                        events.append({"type": "error", "row": row})

        # Sort cleanly: active first, then waiting, paused, error, complete
        order = {"active": 0, "waiting": 1, "paused": 2, "error": 3, "complete": 4}
        rows.sort(key=lambda r: (order.get(r["status"], 9), r["filename"].lower()))

        # Detect "all downloads finished!"
        any_active_now = (counts["active"] + counts["waiting"]) > 0
        if self._was_any_active and not any_active_now and counts["complete"] > 0 and counts["error"] == 0:
            if any(e["type"] == "completed" for e in events):
                events.append({"type": "all_completed", "count": counts["complete"]})
        self._was_any_active = any_active_now

        overall_pct = (total_done / total_size * 100.0) if total_size > 0 else 0.0
        overall_eta = (
            int((total_size - total_done) / total_speed)
            if (total_speed > 0 and total_size > total_done)
            else -1
        )

        disk_free_gb = 0.0
        disk_total_gb = 0.0
        try:
            du = shutil.disk_usage(self.download_dir)
            disk_free_gb = du.free / (1024 ** 3)
            disk_total_gb = du.total / (1024 ** 3)
        except Exception:
            pass

        if str(self.download_dir).startswith(str(COVERT_MOUNT)):
            disk_label = "covert"
        elif str(self.download_dir).startswith("/mnt/ssd_e"):
            disk_label = "SSD_E"
        else:
            disk_label = "SSD 512G"

        return {
            "download_dir": str(self.download_dir),
            "disk_label": disk_label,
            "total_done": total_done,
            "total_size": total_size,
            "overall_pct": overall_pct,
            "total_speed": total_speed,
            "overall_eta": overall_eta,
            "counts": counts,
            "disk_free_gb": disk_free_gb,
            "disk_total_gb": disk_total_gb,
            "rows": rows,
            "events": events,
        }

    def shutdown(self):
        if self.proc is None:
            return
        try:
            self.save_session()
            self.call("aria2.shutdown")
            self.proc.wait(timeout=3.0)
        except Exception:
            try:
                self.proc.terminate()
                self.proc.wait(timeout=2.0)
            except Exception:
                try:
                    self.proc.kill()
                except Exception:
                    pass
        self.proc = None
