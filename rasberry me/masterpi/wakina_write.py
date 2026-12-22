#!/usr/bin/env python3
"""
Wakina Write — Pi-First Low-Latency Markdown Notes Engine + iLearn Delta Sync.

Storage architecture:
  - SQLite (WAL mode) for <10ms local CRUD, full-text search, pinning, folders & sync tracking.
  - Plain `.md` files with YAML frontmatter mirrored on Pi SD for durability & portability.
  - Background delta sync pushes created/updated/deleted notes to Gateway `/reader/wakina_sync.php`
    whenever the PC is online, which mirrors them to ~/Documents/WakinaWrite/ so iLearn, QLinker,
    Cannai's mRead, and the Gateway Wakina Write card stay automatically up to date.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import sqlite3
import threading
import time
import urllib.error
import urllib.request
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional


COURSE_CODE_RE = re.compile(r"\b(SCS|SCI|SIA)\s*[-_]?\s*(\d{4})\b", re.IGNORECASE)
DEFAULT_FOLDERS = ["Inbox", "Ideas", "Projects", "Lecture", "Meeting"]


def _now_iso() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def _slugify(text: str, fallback: str = "note") -> str:
    s = re.sub(r"[^a-zA-Z0-9]+", "-", (text or "").strip().lower()).strip("-")
    return (s[:48] or fallback)


def _content_hash(title: str, folder: str, tags: List[str], content: str, pinned: bool, color: str) -> str:
    payload = json.dumps(
        {
            "title": title,
            "folder": folder,
            "tags": sorted(tags),
            "content": content,
            "pinned": bool(pinned),
            "color": color,
        },
        sort_keys=True,
        ensure_ascii=False,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:24]


def detect_course_hint(title: str, content: str = "") -> Optional[str]:
    m = COURSE_CODE_RE.search(f"{title} {(content or '')[:400]}")
    if not m:
        return None
    code = m.group(1).upper()
    num = m.group(2)
    if code in ("SCI", "SIA") and num == "2101":
        return "SCS 2110"
    return f"{code} {num}"


class WakinaWriteEngine:
    def __init__(
        self,
        base_dir: Path,
        gateway_info_fn: Callable[[], Dict[str, Any]],
    ) -> None:
        self.base_dir = Path(base_dir)
        self.notes_dir = self.base_dir / "notes"
        self.db_path = self.base_dir / "wakina_write.db"
        self.gateway_info_fn = gateway_info_fn
        self._lock = threading.RLock()
        self._sync_lock = threading.Lock()
        self._stop_evt = threading.Event()
        self._wake_evt = threading.Event()
        self._last_sync_ok_at: Optional[str] = None
        self._last_sync_error: str = ""
        self._syncing: bool = False

        self.base_dir.mkdir(parents=True, exist_ok=True)
        self.notes_dir.mkdir(parents=True, exist_ok=True)
        self._init_db()
        self._seed_welcome_if_empty()

        self._thread = threading.Thread(target=self._sync_loop, name="wakina-write-sync", daemon=True)
        self._thread.start()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=10.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA synchronous=NORMAL")
        return conn

    def _init_db(self) -> None:
        with self._lock:
            conn = self._connect()
            try:
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS notes (
                        id TEXT PRIMARY KEY,
                        title TEXT NOT NULL DEFAULT 'Untitled Note',
                        folder TEXT NOT NULL DEFAULT 'Inbox',
                        tags_json TEXT NOT NULL DEFAULT '[]',
                        color TEXT NOT NULL DEFAULT 'cyan',
                        content TEXT NOT NULL DEFAULT '',
                        pinned INTEGER NOT NULL DEFAULT 0,
                        version INTEGER NOT NULL DEFAULT 1,
                        content_hash TEXT NOT NULL DEFAULT '',
                        source_device TEXT NOT NULL DEFAULT 'Wakina Web',
                        created_at TEXT NOT NULL,
                        updated_at TEXT NOT NULL,
                        deleted_at TEXT DEFAULT NULL,
                        synced_version INTEGER NOT NULL DEFAULT 0,
                        last_synced_at TEXT DEFAULT NULL
                    )
                    """
                )
                conn.execute("CREATE INDEX IF NOT EXISTS idx_notes_updated ON notes(deleted_at, pinned DESC, updated_at DESC)")
                conn.execute("CREATE INDEX IF NOT EXISTS idx_notes_folder ON notes(deleted_at, folder)")
                conn.commit()
            finally:
                conn.close()

    def _seed_welcome_if_empty(self) -> None:
        with self._lock:
            conn = self._connect()
            try:
                cnt = conn.execute("SELECT COUNT(*) FROM notes").fetchone()[0]
                if cnt == 0:
                    now = _now_iso()
                    nid = "welcome-wakina-write"
                    title = "Welcome to Wakina Write"
                    body = (
                        "# Wakina Write\n\n"
                        "Your **Pi-first, low-latency Markdown studio** — always online even when your laptop is asleep.\n\n"
                        "### How It Works\n"
                        "- **Instant Save (~10 ms):** Every keystroke saves directly to Wakina (SQLite + `.md` files).\n"
                        "- **Automatic iLearn Sync:** Whenever your PC Gateway is awake, Wakina syncs deltas straight into **iLearn** so **QLinker**, **Cannai's mRead**, and the **Gateway Wakina Write Card** stay up to date.\n"
                        "- **Smart Course Routing:** Mention a course code like `SCS 2210` in your title to auto-link it in iLearn.\n\n"
                        "### Quick Checklist\n"
                        "- [x] Rebranded Pi hub to **Wakina**\n"
                        "- [x] Pi-first Markdown storage ready\n"
                        "- [ ] Jot your first real note from Web or Wakina Mobile!\n"
                    )
                    tags = ["wakina", "guide"]
                    ch = _content_hash(title, "Inbox", tags, body, True, "cyan")
                    conn.execute(
                        """
                        INSERT INTO notes (
                            id, title, folder, tags_json, color, content, pinned,
                            version, content_hash, source_device, created_at, updated_at,
                            deleted_at, synced_version, last_synced_at
                        ) VALUES (?, ?, ?, ?, ?, ?, 1, 1, ?, 'Wakina OS', ?, ?, NULL, 0, NULL)
                        """,
                        (nid, title, "Inbox", json.dumps(tags), "cyan", body, ch, now, now),
                    )
                    conn.commit()
                    self._write_md_file(nid, title, "Inbox", tags, "cyan", True, 1, now, now, body)
            finally:
                conn.close()

    def _md_path(self, note_id: str) -> Path:
        safe = re.sub(r"[^a-zA-Z0-9_-]", "", note_id)[:64] or "note"
        return self.notes_dir / f"{safe}.md"

    def _write_md_file(
        self,
        note_id: str,
        title: str,
        folder: str,
        tags: List[str],
        color: str,
        pinned: bool,
        version: int,
        created_at: str,
        updated_at: str,
        content: str,
    ) -> None:
        front = [
            "---",
            f"id: {note_id}",
            f"title: {json.dumps(title, ensure_ascii=False)}",
            f"folder: {json.dumps(folder, ensure_ascii=False)}",
            f"tags: {json.dumps(tags, ensure_ascii=False)}",
            f"color: {color}",
            f"pinned: {'true' if pinned else 'false'}",
            f"version: {version}",
            f"created_at: {created_at}",
            f"updated_at: {updated_at}",
            "---",
            "",
        ]
        target = self._md_path(note_id)
        tmp = target.with_suffix(f".md.tmp.{os.getpid()}.{threading.get_ident()}")
        tmp.write_text("\n".join(front) + (content or ""), encoding="utf-8")
        os.replace(tmp, target)

    def _remove_md_file(self, note_id: str) -> None:
        try:
            self._md_path(note_id).unlink(missing_ok=True)
        except Exception:
            pass

    def _row_to_dict(self, row: sqlite3.Row, include_content: bool = True) -> Dict[str, Any]:
        tags = []
        try:
            tags = json.loads(row["tags_json"] or "[]")
            if not isinstance(tags, list):
                tags = []
        except Exception:
            tags = []
        content = row["content"] or ""
        plain = re.sub(r"[#>*`_\[\]\(\)-]+", " ", content)
        plain = re.sub(r"\s+", " ", plain).strip()
        synced = int(row["synced_version"] or 0) >= int(row["version"] or 1)
        words = len(content.split()) if content.strip() else 0
        out: Dict[str, Any] = {
            "id": row["id"],
            "title": row["title"] or "Untitled Note",
            "folder": row["folder"] or "Inbox",
            "tags": tags,
            "color": row["color"] or "cyan",
            "pinned": bool(row["pinned"]),
            "version": int(row["version"] or 1),
            "content_hash": row["content_hash"] or "",
            "source_device": row["source_device"] or "Wakina",
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
            "deleted_at": row["deleted_at"],
            "synced": synced,
            "last_synced_at": row["last_synced_at"],
            "word_count": words,
            "preview": plain[:160],
            "course_hint": detect_course_hint(row["title"] or "", content),
        }
        if include_content:
            out["content"] = content
        return out

    def get_stats(self) -> Dict[str, Any]:
        with self._lock:
            conn = self._connect()
            try:
                total = conn.execute("SELECT COUNT(*) FROM notes WHERE deleted_at IS NULL").fetchone()[0]
                pinned = conn.execute("SELECT COUNT(*) FROM notes WHERE deleted_at IS NULL AND pinned = 1").fetchone()[0]
                pending = conn.execute("SELECT COUNT(*) FROM notes WHERE synced_version < version").fetchone()[0]
                latest = conn.execute(
                    "SELECT id, title, folder, updated_at FROM notes WHERE deleted_at IS NULL ORDER BY updated_at DESC LIMIT 1"
                ).fetchone()
                folders_rows = conn.execute(
                    "SELECT folder, COUNT(*) AS cnt FROM notes WHERE deleted_at IS NULL GROUP BY folder ORDER BY cnt DESC, folder ASC"
                ).fetchall()
            finally:
                conn.close()
        folder_counts = {r["folder"]: int(r["cnt"]) for r in folders_rows}
        folders = list(folder_counts.keys())
        for df in DEFAULT_FOLDERS:
            if df not in folder_counts:
                folders.append(df)
        return {
            "count": int(total),
            "pinned": int(pinned),
            "pending_sync": int(pending),
            "syncing": self._syncing,
            "last_sync_ok_at": self._last_sync_ok_at,
            "last_sync_error": self._last_sync_error,
            "folders": [{"name": f, "count": folder_counts.get(f, 0)} for f in folders],
            "latest": dict(latest) if latest else None,
        }

    def list_notes(
        self,
        q: str = "",
        folder: str = "",
        pinned_only: bool = False,
        include_content: bool = False,
        limit: int = 200,
    ) -> Dict[str, Any]:
        q_clean = (q or "").strip().lower()
        folder_clean = (folder or "").strip()
        sql = "SELECT * FROM notes WHERE deleted_at IS NULL"
        params: List[Any] = []
        if folder_clean and folder_clean.lower() != "all":
            sql += " AND LOWER(folder) = LOWER(?)"
            params.append(folder_clean)
        if pinned_only:
            sql += " AND pinned = 1"
        if q_clean:
            sql += " AND (LOWER(title) LIKE ? OR LOWER(content) LIKE ? OR LOWER(tags_json) LIKE ? OR LOWER(folder) LIKE ?)"
            pat = f"%{q_clean}%"
            params.extend([pat, pat, pat, pat])
        sql += " ORDER BY pinned DESC, updated_at DESC LIMIT ?"
        params.append(max(1, min(int(limit or 200), 500)))

        with self._lock:
            conn = self._connect()
            try:
                rows = conn.execute(sql, params).fetchall()
            finally:
                conn.close()

        return {
            "ok": True,
            "notes": [self._row_to_dict(r, include_content=include_content) for r in rows],
            "stats": self.get_stats(),
        }

    def get_note(self, note_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            conn = self._connect()
            try:
                row = conn.execute(
                    "SELECT * FROM notes WHERE id = ? AND deleted_at IS NULL",
                    (note_id,),
                ).fetchone()
            finally:
                conn.close()
        return self._row_to_dict(row, include_content=True) if row else None

    def save_note(self, data: Dict[str, Any]) -> Dict[str, Any]:
        t0 = time.perf_counter()
        raw_id = str(data.get("id") or "").strip()
        note_id = re.sub(r"[^a-zA-Z0-9_-]", "", raw_id)[:64] or f"wk-{uuid.uuid4().hex[:12]}"
        title = str(data.get("title") or "").strip() or "Untitled Note"
        content = str(data.get("content") if data.get("content") is not None else "")
        folder = str(data.get("folder") or "").strip() or "Inbox"
        color = str(data.get("color") or "cyan").strip().lower()
        if color not in ("cyan", "purple", "emerald", "amber", "rose", "indigo"):
            color = "cyan"
        pinned = bool(data.get("pinned", False))
        source_device = str(data.get("source_device") or "Wakina Web").strip()[:60]
        raw_tags = data.get("tags")
        if isinstance(raw_tags, str):
            tags = [t.strip() for t in raw_tags.split(",") if t.strip()][:12]
        elif isinstance(raw_tags, list):
            tags = [str(t).strip() for t in raw_tags if str(t).strip()][:12]
        else:
            tags = []

        # Auto-tag course code if detected and not already present
        course_hint = detect_course_hint(title, content)
        if course_hint and folder == "Inbox" and data.get("auto_course_folder"):
            folder = course_hint

        base_version = data.get("base_version")
        now = _now_iso()
        ch = _content_hash(title, folder, tags, content, pinned, color)
        conflict_copy_id: Optional[str] = None

        with self._lock:
            conn = self._connect()
            try:
                existing = conn.execute("SELECT * FROM notes WHERE id = ?", (note_id,)).fetchone()
                if existing and existing["deleted_at"] is None:
                    cur_ver = int(existing["version"] or 1)
                    # Conflict protection: if client edited an older version with different content, preserve old snapshot!
                    if (
                        base_version is not None
                        and int(base_version) < cur_ver
                        and existing["content_hash"] != ch
                    ):
                        conflict_copy_id = f"{note_id[:36]}-conflict-{int(time.time())}"
                        old_tags = json.loads(existing["tags_json"] or "[]")
                        old_title = f"{existing['title']} [Conflict Copy]"
                        old_hash = _content_hash(
                            old_title, existing["folder"], old_tags, existing["content"], False, existing["color"]
                        )
                        conn.execute(
                            """
                            INSERT INTO notes (
                                id, title, folder, tags_json, color, content, pinned,
                                version, content_hash, source_device, created_at, updated_at,
                                deleted_at, synced_version, last_synced_at
                            ) VALUES (?, ?, ?, ?, ?, ?, 0, 1, ?, ?, ?, ?, NULL, 0, NULL)
                            """,
                            (
                                conflict_copy_id, old_title, existing["folder"], existing["tags_json"],
                                existing["color"], existing["content"], old_hash,
                                existing["source_device"], existing["created_at"], now,
                            ),
                        )
                        self._write_md_file(
                            conflict_copy_id, old_title, existing["folder"], old_tags,
                            existing["color"], False, 1, existing["created_at"], now, existing["content"],
                        )

                    # Skip no-op writes if content hash is identical
                    if existing["content_hash"] == ch:
                        row = existing
                    else:
                        new_ver = cur_ver + 1
                        conn.execute(
                            """
                            UPDATE notes
                            SET title = ?, folder = ?, tags_json = ?, color = ?, content = ?,
                                pinned = ?, version = ?, content_hash = ?, source_device = ?,
                                updated_at = ?, deleted_at = NULL
                            WHERE id = ?
                            """,
                            (
                                title, folder, json.dumps(tags), color, content,
                                1 if pinned else 0, new_ver, ch, source_device, now, note_id,
                            ),
                        )
                        conn.commit()
                        self._write_md_file(
                            note_id, title, folder, tags, color, pinned, new_ver,
                            existing["created_at"], now, content,
                        )
                        row = conn.execute("SELECT * FROM notes WHERE id = ?", (note_id,)).fetchone()
                else:
                    new_ver = (int(existing["version"]) + 1) if existing else 1
                    created = existing["created_at"] if existing else now
                    conn.execute(
                        """
                        INSERT OR REPLACE INTO notes (
                            id, title, folder, tags_json, color, content, pinned,
                            version, content_hash, source_device, created_at, updated_at,
                            deleted_at, synced_version, last_synced_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, 0, NULL)
                        """,
                        (
                            note_id, title, folder, json.dumps(tags), color, content,
                            1 if pinned else 0, new_ver, ch, source_device, created, now,
                        ),
                    )
                    conn.commit()
                    self._write_md_file(
                        note_id, title, folder, tags, color, pinned, new_ver, created, now, content
                    )
                    row = conn.execute("SELECT * FROM notes WHERE id = ?", (note_id,)).fetchone()
            finally:
                conn.close()

        self.trigger_sync()
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 1)
        return {
            "ok": True,
            "note": self._row_to_dict(row, include_content=True),
            "save_ms": elapsed_ms,
            "conflict_copy_id": conflict_copy_id,
            "stats": self.get_stats(),
        }

    def toggle_pin(self, note_id: str) -> Dict[str, Any]:
        now = _now_iso()
        with self._lock:
            conn = self._connect()
            try:
                row = conn.execute("SELECT * FROM notes WHERE id = ? AND deleted_at IS NULL", (note_id,)).fetchone()
                if not row:
                    return {"ok": False, "error": "Note not found"}
                new_pin = 0 if row["pinned"] else 1
                new_ver = int(row["version"] or 1) + 1
                tags = json.loads(row["tags_json"] or "[]")
                ch = _content_hash(row["title"], row["folder"], tags, row["content"], bool(new_pin), row["color"])
                conn.execute(
                    "UPDATE notes SET pinned = ?, version = ?, content_hash = ?, updated_at = ? WHERE id = ?",
                    (new_pin, new_ver, ch, now, note_id),
                )
                conn.commit()
                self._write_md_file(
                    note_id, row["title"], row["folder"], tags, row["color"],
                    bool(new_pin), new_ver, row["created_at"], now, row["content"],
                )
                updated = conn.execute("SELECT * FROM notes WHERE id = ?", (note_id,)).fetchone()
            finally:
                conn.close()
        self.trigger_sync()
        return {"ok": True, "note": self._row_to_dict(updated, include_content=True), "stats": self.get_stats()}

    def delete_note(self, note_id: str) -> Dict[str, Any]:
        now = _now_iso()
        with self._lock:
            conn = self._connect()
            try:
                row = conn.execute("SELECT * FROM notes WHERE id = ?", (note_id,)).fetchone()
                if not row:
                    return {"ok": False, "error": "Note not found"}
                new_ver = int(row["version"] or 1) + 1
                conn.execute(
                    "UPDATE notes SET deleted_at = ?, version = ?, updated_at = ? WHERE id = ?",
                    (now, new_ver, now, note_id),
                )
                conn.commit()
                self._remove_md_file(note_id)
            finally:
                conn.close()
        self.trigger_sync()
        return {"ok": True, "deleted_id": note_id, "stats": self.get_stats()}

    def trigger_sync(self) -> None:
        self._wake_evt.set()

    def sync_now(self, force_all: bool = False) -> Dict[str, Any]:
        if not self._sync_lock.acquire(blocking=False):
            return {"ok": True, "skipped": True, "message": "Sync already in progress", "stats": self.get_stats()}
        self._syncing = True
        try:
            gw = self.gateway_info_fn() or {}
            gw_ip = str(gw.get("gateway_ip") or "").strip()
            gw_online = bool(gw.get("online", False))
            if not gw_ip:
                self._last_sync_error = "Gateway not paired yet"
                return {"ok": False, "error": self._last_sync_error, "stats": self.get_stats()}
            if not gw_online and not force_all:
                self._last_sync_error = "Gateway laptop offline — safely queued on Pi"
                return {"ok": False, "error": self._last_sync_error, "stats": self.get_stats()}

            with self._lock:
                conn = self._connect()
                try:
                    if force_all:
                        rows = conn.execute("SELECT * FROM notes ORDER BY updated_at ASC").fetchall()
                    else:
                        rows = conn.execute("SELECT * FROM notes WHERE synced_version < version ORDER BY updated_at ASC").fetchall()
                finally:
                    conn.close()

            if not rows:
                self._last_sync_ok_at = _now_iso()
                self._last_sync_error = ""
                return {"ok": True, "synced_count": 0, "stats": self.get_stats()}

            payload_notes = []
            for r in rows:
                tags = []
                try:
                    tags = json.loads(r["tags_json"] or "[]")
                except Exception:
                    tags = []
                payload_notes.append(
                    {
                        "id": r["id"],
                        "title": r["title"],
                        "folder": r["folder"],
                        "tags": tags,
                        "color": r["color"],
                        "content": r["content"],
                        "pinned": bool(r["pinned"]),
                        "version": int(r["version"] or 1),
                        "content_hash": r["content_hash"],
                        "source_device": r["source_device"],
                        "created_at": r["created_at"],
                        "updated_at": r["updated_at"],
                        "deleted_at": r["deleted_at"],
                    }
                )

            url = f"http://{gw_ip}/reader/wakina_sync.php"
            body = json.dumps(
                {
                    "action": "push_deltas",
                    "source": "wakina_pi",
                    "pushed_at": _now_iso(),
                    "notes": payload_notes,
                },
                ensure_ascii=False,
            ).encode("utf-8")
            headers = {
                "Content-Type": "application/json",
                "User-Agent": "WakinaOS/6.0",
                "X-Wakina-Sync": "1",
            }
            gw_token = str(gw.get("gateway_token") or "").strip()
            if gw_token:
                headers["Authorization"] = f"Bearer {gw_token}"

            req = urllib.request.Request(url, data=body, headers=headers, method="POST")
            with urllib.request.urlopen(req, timeout=8) as resp:
                res = json.loads(resp.read().decode("utf-8", errors="replace"))

            if not res.get("ok"):
                self._last_sync_error = str(res.get("error") or "iLearn rejected sync")
                return {"ok": False, "error": self._last_sync_error, "stats": self.get_stats()}

            now = _now_iso()
            with self._lock:
                conn = self._connect()
                try:
                    for item in payload_notes:
                        conn.execute(
                            "UPDATE notes SET synced_version = MAX(synced_version, ?), last_synced_at = ? WHERE id = ?",
                            (int(item["version"]), now, item["id"]),
                        )
                    conn.commit()
                finally:
                    conn.close()

            self._last_sync_ok_at = now
            self._last_sync_error = ""
            return {
                "ok": True,
                "synced_count": len(payload_notes),
                "ilearn_total": res.get("total_notes"),
                "stats": self.get_stats(),
            }
        except urllib.error.URLError as e:
            self._last_sync_error = f"Gateway unreachable ({e.reason}) — safely stored on Pi"
            return {"ok": False, "error": self._last_sync_error, "stats": self.get_stats()}
        except Exception as e:
            self._last_sync_error = str(e)
            return {"ok": False, "error": self._last_sync_error, "stats": self.get_stats()}
        finally:
            self._syncing = False
            self._sync_lock.release()

    def _sync_loop(self) -> None:
        # Wait briefly on boot before first sync attempt
        self._wake_evt.wait(timeout=8.0)
        while not self._stop_evt.is_set():
            self._wake_evt.clear()
            try:
                stats = self.get_stats()
                if stats["pending_sync"] > 0:
                    self.sync_now(force_all=False)
            except Exception:
                pass
            # Re-check periodically in case PC Gateway comes online later
            self._wake_evt.wait(timeout=30.0)

    def stop(self) -> None:
        self._stop_evt.set()
        self._wake_evt.set()
