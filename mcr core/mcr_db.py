#!/usr/bin/env python3
"""
mcr_db.py — MCR Core SQLite Ledger (Agent Registry, Immutable Traces, Authority Proposals & Rollbacks).

Architected as "Sleeping Specialists":
  - Every agent at rest is a lightweight DB row (0 RAM, 0 tokens) — scales cleanly from 5 to 3,000+.
  - Every agent run records exact tables read, model used, prompt/completion tokens, latency, and summary.
  - Every proposed mutation stores exact Before/After JSON diffs, confidence score, verification notes,
    and an automatic Rollback snapshot before any authorized write-back touches external apps.
"""

from __future__ import annotations

import json
import os
import sqlite3
import threading
import time
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
PREVIEW_DIR = DATA_DIR / "previews"
ROLLBACK_DIR = DATA_DIR / "rollbacks"
DB_PATH = DATA_DIR / "mcrcore.db"

for _d in (DATA_DIR, PREVIEW_DIR, ROLLBACK_DIR):
    _d.mkdir(parents=True, exist_ok=True)


def now_iso() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def today_key() -> str:
    return datetime.now().astimezone().strftime("%Y-%m-%d")


FOUNDING_AGENTS: List[Dict[str, Any]] = [
    # --- EXECUTIVE MAILBOX (Fleet Managers watching Worker Agents) ---
    {
        "id": "overseer",
        "name": "Overseer",
        "title": "Fleet Operations & Watchdog Manager",
        "mailbox": "executive",
        "department": "Executive Ops",
        "accent": "#fbbf24",
        "apps": ["mcrcore", "kiri", "mflix", "zwanane"],
        "authority_tier": 1,
        "model": "qwen/qwen3.8-27b",
        "batch_size": 12,
        "pending_cap": 8,
        "daily_token_cap": 4000,
        "min_network": "offline",
        "interval_min": 30,
        "enabled": 1,
        "mission": (
            "Run routine operational checkups across all worker agents, detect stalled downloads, "
            "errors, idle cursors, or Fast TelOne windows, and deliver executive briefings with 1-click actions."
        ),
    },
    {
        "id": "auditor",
        "name": "Auditor",
        "title": "Quality, Flags & Policy Director",
        "mailbox": "executive",
        "department": "Executive Quality",
        "accent": "#f97316",
        "apps": ["mcrcore"],
        "authority_tier": 1,
        "model": "qwen/qwen3.8-27b",
        "batch_size": 12,
        "pending_cap": 8,
        "daily_token_cap": 4000,
        "min_network": "offline",
        "interval_min": 60,
        "enabled": 1,
        "mission": (
            "Audit agent approval ratios, Green/Yellow/Red Flag Notes, and daily Groq token spend, "
            "recommending concrete policy tunes (batch size, pause, or cap adjustments) in the Executive Mailbox."
        ),
    },
    # --- LIFE & OPS MAILBOX (Zwanane & Okum) ---
    {
        "id": "reserve",
        "name": "Reserve",
        "title": "Federal Reserve & Debt Intelligence",
        "mailbox": "life",
        "department": "Finance & Notes",
        "accent": "#10b981",
        "apps": ["okum", "zwanane"],
        "authority_tier": 1,
        "model": "qwen/qwen3.8-27b",
        "batch_size": 8,
        "pending_cap": 12,
        "daily_token_cap": 12000,
        "min_network": "offline",
        "interval_min": 45,
        "enabled": 1,
        "mission": (
            "Scan freeform Okum notes, Zwanane notes/lists, and receipts to reveal true spending reality "
            "and stage clean debtors, creditors, expenses, and grocery entries for Federal Reserve."
        ),
    },
    {
        "id": "chronos",
        "name": "Chronos",
        "title": "Unified Calendar & Event Extractor",
        "mailbox": "life",
        "department": "Time & Scheduling",
        "accent": "#38bdf8",
        "apps": ["zwanane", "okum"],
        "authority_tier": 1,
        "model": "qwen/qwen3.8-27b",
        "batch_size": 12,
        "pending_cap": 12,
        "daily_token_cap": 10000,
        "min_network": "offline",
        "interval_min": 30,
        "enabled": 1,
        "mission": (
            "Extract explicit and natural-language dates/events buried across Zwanane tasks, notes, "
            "Timio blocks, debt due dates, and Okum notes into one living Calendar with promotion proposals."
        ),
    },
    # --- MSPOT MAILBOX (Music Art, Genres & Song Wishlist) ---
    {
        "id": "sleeve",
        "name": "Sleeve",
        "title": "MSpot Cover Art & Category Steward",
        "mailbox": "mspot",
        "department": "Audio & Metadata",
        "accent": "#a855f7",
        "apps": ["mspot", "kiri"],
        "authority_tier": 1,
        "model": "openai/gpt-oss-20b",
        "batch_size": 5,
        "pending_cap": 12,
        "daily_token_cap": 12000,
        "min_network": "normal",
        "interval_min": 25,
        "enabled": 1,
        "mission": (
            "Patiently hunt missing MSpot album covers in tiny batches (5/cycle), verify messy/incorrect "
            "song titles, and classify 'other' or miscategorized tracks into clean MSpot genres."
        ),
    },
    {
        "id": "hunter",
        "name": "Hunter",
        "title": "MSpot Music Wishlist & Kiri Song Resolver",
        "mailbox": "mspot",
        "department": "Audio Wishlists",
        "accent": "#f59e0b",
        "apps": ["mspot", "kiri"],
        "authority_tier": 1,
        "model": "qwen/qwen3.8-27b",
        "batch_size": 3,
        "pending_cap": 10,
        "daily_token_cap": 10000,
        "min_network": "offline",
        "interval_min": 35,
        "enabled": 1,
        "mission": (
            "Resolve MSpot music wishlist items against local library & downloads, and curate verified "
            "song matches via Kiri's MSpot Engine."
        ),
    },
    # --- MREAD MAILBOX (Strictly Zwanane Focus-Room Guided Multi-Source Visuals) ---
    {
        "id": "atlas",
        "name": "Atlas",
        "title": "Zwanane Focus-Guided Multi-Source Visual Curator",
        "mailbox": "mread",
        "department": "Study & Knowledge",
        "accent": "#ec4899",
        "apps": ["zwanane", "nserver", "mread"],
        "authority_tier": 1,
        "model": "qwen/qwen3.8-27b",
        "batch_size": 4,
        "pending_cap": 12,
        "daily_token_cap": 10000,
        "min_network": "offline",
        "interval_min": 40,
        "enabled": 1,
        "mission": (
            "Read ONLY active courses set in Zwanane Focus Room, discover concepts from their docs, "
            "and fetch relevant visuals across Wikipedia, Openverse, Web Diagrams, and Local Schematics into StudyVault."
        ),
    },
    # --- ANIME MAILBOX (5-Agent Purpose-Built Anime Pipeline) ---
    {
        "id": "aniradar",
        "name": "AniRadar",
        "title": "Tracked Anime Airing & Episode Radar",
        "mailbox": "anime",
        "department": "Anime Airing",
        "accent": "#fb7185",
        "apps": ["anilist", "mflix"],
        "authority_tier": 1,
        "model": "qwen/qwen3.8-27b",
        "batch_size": 6,
        "pending_cap": 10,
        "daily_token_cap": 4000,
        "min_network": "normal",
        "interval_min": 40,
        "enabled": 1,
        "mission": (
            "Monitor every anime on your active Tracked Anime list via AniList GraphQL — tracking aired episode counts, "
            "next-episode countdowns, and alerting when new episodes drop."
        ),
    },
    {
        "id": "aniscout",
        "name": "AniScout",
        "title": "Anime Name Sanitizer & MFlix Cross-Checker",
        "mailbox": "anime",
        "department": "Anime Verification",
        "accent": "#22d3ee",
        "apps": ["kiri", "anilist", "mflix"],
        "authority_tier": 1,
        "model": "qwen/qwen3.8-27b",
        "batch_size": 5,
        "pending_cap": 10,
        "daily_token_cap": 6000,
        "min_network": "normal",
        "interval_min": 30,
        "enabled": 1,
        "mission": (
            "Sanitize spelling mismatches & aliases for every anime you add to AniRadar, resolve exact canonical titles "
            "& posters, cross-check MFlix ownership per episode, and fix messy MFlix anime metadata."
        ),
    },
    {
        "id": "anidispatch",
        "name": "AniDispatch",
        "title": "Kiri Anime Stream Verifier & Fast-Net Fetcher",
        "mailbox": "anime",
        "department": "Anime Acquisition",
        "accent": "#818cf8",
        "apps": ["kiri", "mflix"],
        "authority_tier": 1,
        "model": "qwen/qwen3.8-27b",
        "batch_size": 3,
        "pending_cap": 8,
        "daily_token_cap": 4000,
        "min_network": "normal",
        "interval_min": 35,
        "enabled": 1,
        "mission": (
            "Take sanitized missing episodes from AniScout, verify live stream health via Kiri Anime Engine, "
            "detect stalled .aria2 partials, and dispatch downloads cleanly during Fast network windows."
        ),
    },
    {
        "id": "aniarchivist",
        "name": "AniArchivist",
        "title": "Episode Organizer & Filename Cleaner",
        "mailbox": "anime",
        "department": "Anime Library Ops",
        "accent": "#34d399",
        "apps": ["mflix", "kiri"],
        "authority_tier": 1,
        "model": "qwen/qwen3.8-27b",
        "batch_size": 8,
        "pending_cap": 12,
        "daily_token_cap": 4000,
        "min_network": "offline",
        "interval_min": 35,
        "enabled": 1,
        "mission": (
            "Organize downloaded anime episodes into clean Series/Season filenames inside MFlix SSD storage, "
            "clean messy release tags like [AH2]/v0.mkv.mp4, and flag missing season gaps with 1-click Rollback."
        ),
    },
    {
        "id": "anicurator",
        "name": "AniCurator",
        "title": "Watchlist & Watch Progress Keeper",
        "mailbox": "anime",
        "department": "Anime Progress",
        "accent": "#c084fc",
        "apps": ["mflix", "okum", "zwanane"],
        "authority_tier": 1,
        "model": "qwen/qwen3.8-27b",
        "batch_size": 8,
        "pending_cap": 10,
        "daily_token_cap": 4000,
        "min_network": "offline",
        "interval_min": 35,
        "enabled": 1,
        "mission": (
            "Sync MFlix watch_progress onto your Tracked Anime list, track how many episodes you watched vs own, "
            "and surface smart continuation prompts when your next episode is ready."
        ),
    },
]

MAILBOX_META: List[Dict[str, Any]] = [
    {"id": "executive", "name": "Executive", "icon": "👑", "accent": "#fbbf24", "desc": "Fleet Managers (Overseer & Auditor) — checkups, alerts & policy recommendations"},
    {"id": "anime", "name": "Anime", "icon": "⛩️", "accent": "#fb7185", "desc": "5-Agent Anime Pipeline — Tracked Airing Radar, Name Sanitizer, Kiri Fetch, Organizer & Progress"},
    {"id": "mspot", "name": "MSpot", "icon": "🎵", "accent": "#a855f7", "desc": "Music Art, Genre Cleanup & Kiri Song Wishlist"},
    {"id": "mread", "name": "mRead", "icon": "📚", "accent": "#ec4899", "desc": "Zwanane Focus-Guided Multi-Source Educational Visuals"},
    {"id": "life", "name": "Life & Ops", "icon": "🏛️", "accent": "#10b981", "desc": "Federal Reserve Spending/Debts & Unified Calendar"},
]


class McrDatabase:
    def __init__(self, db_path: Path = DB_PATH) -> None:
        self.db_path = Path(db_path)
        self._lock = threading.RLock()
        self._init_schema()
        self._seed_agents()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=15.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA synchronous=NORMAL")
        return conn

    def _init_schema(self) -> None:
        with self._lock:
            conn = self._connect()
            try:
                conn.executescript(
                    """
                    CREATE TABLE IF NOT EXISTS agents (
                        id TEXT PRIMARY KEY,
                        name TEXT NOT NULL,
                        title TEXT NOT NULL,
                        mailbox TEXT NOT NULL DEFAULT 'life',
                        department TEXT NOT NULL DEFAULT 'General',
                        accent TEXT NOT NULL DEFAULT '#38bdf8',
                        apps_json TEXT NOT NULL DEFAULT '[]',
                        authority_tier INTEGER NOT NULL DEFAULT 1,
                        model TEXT NOT NULL DEFAULT 'qwen/qwen3.8-27b',
                        batch_size INTEGER NOT NULL DEFAULT 5,
                        pending_cap INTEGER NOT NULL DEFAULT 12,
                        daily_token_cap INTEGER NOT NULL DEFAULT 12000,
                        min_network TEXT NOT NULL DEFAULT 'offline',
                        interval_min INTEGER NOT NULL DEFAULT 30,
                        enabled INTEGER NOT NULL DEFAULT 1,
                        mission TEXT NOT NULL DEFAULT '',
                        last_run_at TEXT DEFAULT NULL,
                        last_status TEXT NOT NULL DEFAULT 'sleeping',
                        cursor_json TEXT NOT NULL DEFAULT '{}',
                        created_at TEXT NOT NULL,
                        updated_at TEXT NOT NULL
                    );

                    CREATE TABLE IF NOT EXISTS runs (
                        id TEXT PRIMARY KEY,
                        agent_id TEXT NOT NULL,
                        trigger_type TEXT NOT NULL DEFAULT 'manual',
                        status TEXT NOT NULL DEFAULT 'running',
                        network_tier TEXT NOT NULL DEFAULT 'unknown',
                        apps_read_json TEXT NOT NULL DEFAULT '[]',
                        items_scanned INTEGER NOT NULL DEFAULT 0,
                        proposals_created INTEGER NOT NULL DEFAULT 0,
                        model TEXT NOT NULL DEFAULT '',
                        prompt_tokens INTEGER NOT NULL DEFAULT 0,
                        completion_tokens INTEGER NOT NULL DEFAULT 0,
                        est_cost_usd REAL NOT NULL DEFAULT 0.0,
                        latency_ms INTEGER NOT NULL DEFAULT 0,
                        summary TEXT NOT NULL DEFAULT '',
                        trace_json TEXT NOT NULL DEFAULT '[]',
                        error TEXT NOT NULL DEFAULT '',
                        day_key TEXT NOT NULL,
                        started_at TEXT NOT NULL,
                        finished_at TEXT DEFAULT NULL
                    );
                    CREATE INDEX IF NOT EXISTS idx_runs_agent_day ON runs(agent_id, day_key);
                    CREATE INDEX IF NOT EXISTS idx_runs_started ON runs(started_at DESC);

                    CREATE TABLE IF NOT EXISTS proposals (
                        id TEXT PRIMARY KEY,
                        dedup_key TEXT UNIQUE,
                        run_id TEXT NOT NULL,
                        agent_id TEXT NOT NULL,
                        target_app TEXT NOT NULL,
                        action_type TEXT NOT NULL,
                        title TEXT NOT NULL,
                        summary TEXT NOT NULL DEFAULT '',
                        confidence REAL NOT NULL DEFAULT 0.85,
                        verify_note TEXT NOT NULL DEFAULT '',
                        risk_level TEXT NOT NULL DEFAULT 'low',
                        preview_image TEXT NOT NULL DEFAULT '',
                        before_json TEXT NOT NULL DEFAULT '{}',
                        after_json TEXT NOT NULL DEFAULT '{}',
                        payload_json TEXT NOT NULL DEFAULT '{}',
                        status TEXT NOT NULL DEFAULT 'pending',
                        decision_note TEXT NOT NULL DEFAULT '',
                        rollback_json TEXT NOT NULL DEFAULT '{}',
                        created_at TEXT NOT NULL,
                        decided_at TEXT DEFAULT NULL,
                        applied_at TEXT DEFAULT NULL
                    );
                    CREATE INDEX IF NOT EXISTS idx_prop_status ON proposals(status, created_at DESC);
                    CREATE INDEX IF NOT EXISTS idx_prop_agent ON proposals(agent_id, status);

                    CREATE TABLE IF NOT EXISTS calendar_events (
                        id TEXT PRIMARY KEY,
                        source_app TEXT NOT NULL,
                        source_id TEXT NOT NULL,
                        title TEXT NOT NULL,
                        event_date TEXT NOT NULL,
                        event_time TEXT NOT NULL DEFAULT '',
                        kind TEXT NOT NULL DEFAULT 'event',
                        category TEXT NOT NULL DEFAULT 'General',
                        notes TEXT NOT NULL DEFAULT '',
                        confidence REAL NOT NULL DEFAULT 1.0,
                        updated_at TEXT NOT NULL
                    );
                    CREATE INDEX IF NOT EXISTS idx_cal_date ON calendar_events(event_date ASC);

                    CREATE TABLE IF NOT EXISTS finance_records (
                        id TEXT PRIMARY KEY,
                        source_app TEXT NOT NULL,
                        source_id TEXT NOT NULL,
                        source_title TEXT NOT NULL DEFAULT '',
                        record_type TEXT NOT NULL,
                        counterparty TEXT NOT NULL DEFAULT '',
                        description TEXT NOT NULL DEFAULT '',
                        amount REAL NOT NULL DEFAULT 0.0,
                        currency TEXT NOT NULL DEFAULT 'USD',
                        event_date TEXT NOT NULL DEFAULT '',
                        synced_to_zwanane INTEGER NOT NULL DEFAULT 0,
                        updated_at TEXT NOT NULL
                    );
                    CREATE INDEX IF NOT EXISTS idx_fin_type ON finance_records(record_type, event_date DESC);

                    CREATE TABLE IF NOT EXISTS settings (
                        key TEXT PRIMARY KEY,
                        val_json TEXT NOT NULL,
                        updated_at TEXT NOT NULL
                    );

                    CREATE TABLE IF NOT EXISTS flags (
                        id TEXT PRIMARY KEY,
                        proposal_id TEXT NOT NULL,
                        agent_id TEXT NOT NULL,
                        target_app TEXT NOT NULL DEFAULT '',
                        action_type TEXT NOT NULL DEFAULT '',
                        flag_type TEXT NOT NULL,
                        comment TEXT NOT NULL DEFAULT '',
                        outcome TEXT NOT NULL DEFAULT 'flagged_only',
                        proposal_title TEXT NOT NULL DEFAULT '',
                        proposal_snapshot_json TEXT NOT NULL DEFAULT '{}',
                        status TEXT NOT NULL DEFAULT 'open',
                        resolved_in_update TEXT NOT NULL DEFAULT '',
                        created_at TEXT NOT NULL,
                        resolved_at TEXT DEFAULT NULL
                    );
                    CREATE INDEX IF NOT EXISTS idx_flags_status_agent ON flags(status, agent_id, created_at DESC);
                    CREATE INDEX IF NOT EXISTS idx_flags_proposal ON flags(proposal_id);

                    CREATE TABLE IF NOT EXISTS anime_watchlist (
                        id TEXT PRIMARY KEY,
                        raw_title TEXT NOT NULL,
                        canonical_title TEXT NOT NULL DEFAULT '',
                        anilist_id INTEGER DEFAULT NULL,
                        poster_url TEXT NOT NULL DEFAULT '',
                        poster_file TEXT NOT NULL DEFAULT '',
                        track_status TEXT NOT NULL DEFAULT 'tracking',
                        airing_status TEXT NOT NULL DEFAULT 'unknown',
                        total_episodes INTEGER DEFAULT NULL,
                        aired_episodes INTEGER NOT NULL DEFAULT 0,
                        next_airing_ep INTEGER DEFAULT NULL,
                        next_airing_at INTEGER DEFAULT NULL,
                        season_label TEXT NOT NULL DEFAULT '',
                        owned_episodes_json TEXT NOT NULL DEFAULT '[]',
                        partial_episodes_json TEXT NOT NULL DEFAULT '[]',
                        watched_episodes INTEGER NOT NULL DEFAULT 0,
                        sanitized INTEGER NOT NULL DEFAULT 0,
                        notes TEXT NOT NULL DEFAULT '',
                        created_at TEXT NOT NULL,
                        updated_at TEXT NOT NULL
                    );
                    CREATE INDEX IF NOT EXISTS idx_anime_status ON anime_watchlist(track_status, updated_at DESC);

                    CREATE TABLE IF NOT EXISTS executive_notices (
                        id TEXT PRIMARY KEY,
                        dedup_key TEXT UNIQUE,
                        agent_id TEXT NOT NULL,
                        severity TEXT NOT NULL DEFAULT 'info',
                        title TEXT NOT NULL,
                        body TEXT NOT NULL,
                        related_agent TEXT NOT NULL DEFAULT '',
                        proposal_id TEXT NOT NULL DEFAULT '',
                        status TEXT NOT NULL DEFAULT 'unread',
                        created_at TEXT NOT NULL
                    );
                    CREATE INDEX IF NOT EXISTS idx_exec_status ON executive_notices(status, created_at DESC);
                    """
                )
                # Safe column migration for existing mcrcore.db files (preserves all 100+ applied records!)
                cols = {r["name"] for r in conn.execute("PRAGMA table_info(agents)").fetchall()}
                if "mailbox" not in cols:
                    conn.execute("ALTER TABLE agents ADD COLUMN mailbox TEXT NOT NULL DEFAULT 'life'")
                conn.commit()
            finally:
                conn.close()

    def _seed_agents(self) -> None:
        now = now_iso()
        with self._lock:
            conn = self._connect()
            try:
                for ag in FOUNDING_AGENTS:
                    exists = conn.execute("SELECT 1 FROM agents WHERE id = ?", (ag["id"],)).fetchone()
                    if not exists:
                        conn.execute(
                            """
                            INSERT INTO agents (
                                id, name, title, mailbox, department, accent, apps_json, authority_tier,
                                model, batch_size, pending_cap, daily_token_cap, min_network,
                                interval_min, enabled, mission, created_at, updated_at
                            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                            """,
                            (
                                ag["id"], ag["name"], ag["title"], ag.get("mailbox", "life"),
                                ag["department"], ag["accent"],
                                json.dumps(ag["apps"]), ag["authority_tier"], ag["model"],
                                ag["batch_size"], ag["pending_cap"], ag["daily_token_cap"],
                                ag["min_network"], ag["interval_min"], ag["enabled"],
                                ag["mission"], now, now,
                            ),
                        )
                    else:
                        # Keep mailbox & updated mission/apps aligned cleanly without overwriting user custom batch/caps!
                        conn.execute(
                            "UPDATE agents SET mailbox = ?, title = ?, apps_json = ?, mission = ? WHERE id = ?",
                            (ag.get("mailbox", "life"), ag["title"], json.dumps(ag["apps"]), ag["mission"], ag["id"]),
                        )
                # Migrate deprecated Groq model ids cleanly & ensure hunter/atlas offline-safe defaults
                conn.execute(
                    "UPDATE agents SET model = 'qwen/qwen3.8-27b', updated_at = ? WHERE model = 'llama-3.1-8b-instant'",
                    (now,),
                )
                conn.execute(
                    "UPDATE agents SET min_network = 'offline', updated_at = ? WHERE id IN ('hunter', 'atlas') AND min_network = 'normal'",
                    (now,),
                )
                # Default scheduler setting: gentle patient drip ON
                if not conn.execute("SELECT 1 FROM settings WHERE key = 'drip_enabled'").fetchone():
                    conn.execute(
                        "INSERT INTO settings (key, val_json, updated_at) VALUES ('drip_enabled', 'true', ?)",
                        (now,),
                    )
                if not conn.execute("SELECT 1 FROM settings WHERE key = 'global_daily_token_cap'").fetchone():
                    conn.execute(
                        "INSERT INTO settings (key, val_json, updated_at) VALUES ('global_daily_token_cap', '50000', ?)",
                        (now,),
                    )
                conn.commit()
            finally:
                conn.close()

    # ---- Settings ----
    def get_setting(self, key: str, default: Any = None) -> Any:
        with self._lock:
            conn = self._connect()
            try:
                row = conn.execute("SELECT val_json FROM settings WHERE key = ?", (key,)).fetchone()
                return json.loads(row["val_json"]) if row else default
            except Exception:
                return default
            finally:
                conn.close()

    def set_setting(self, key: str, val: Any) -> None:
        with self._lock:
            conn = self._connect()
            try:
                conn.execute(
                    "INSERT OR REPLACE INTO settings (key, val_json, updated_at) VALUES (?, ?, ?)",
                    (key, json.dumps(val), now_iso()),
                )
                conn.commit()
            finally:
                conn.close()

    # ---- Agents Registry (5 -> 3,000 Sleeping Specialists) ----
    def _agent_row_to_dict(
        self,
        r: sqlite3.Row,
        pending_counts: Dict[str, int],
        day_tokens: Dict[str, int],
        flag_counts: Optional[Dict[str, Dict[str, int]]] = None,
    ) -> Dict[str, Any]:
        aid = r["id"]
        fc = (flag_counts or {}).get(aid) or {"green": 0, "yellow": 0, "red": 0, "total": 0}
        return {
            "id": aid,
            "name": r["name"],
            "title": r["title"],
            "mailbox": r["mailbox"] if "mailbox" in r.keys() else "life",
            "department": r["department"],
            "accent": r["accent"],
            "apps": json.loads(r["apps_json"] or "[]"),
            "authority_tier": int(r["authority_tier"]),
            "model": r["model"],
            "batch_size": int(r["batch_size"]),
            "pending_cap": int(r["pending_cap"]),
            "daily_token_cap": int(r["daily_token_cap"]),
            "min_network": r["min_network"],
            "interval_min": int(r["interval_min"]),
            "enabled": bool(r["enabled"]),
            "mission": r["mission"],
            "last_run_at": r["last_run_at"],
            "last_status": r["last_status"],
            "cursor": json.loads(r["cursor_json"] or "{}"),
            "pending_count": pending_counts.get(aid, 0),
            "tokens_today": day_tokens.get(aid, 0),
            "flags": fc,
        }

    def list_agents(self) -> List[Dict[str, Any]]:
        day = today_key()
        with self._lock:
            conn = self._connect()
            try:
                rows = conn.execute("SELECT * FROM agents ORDER BY created_at ASC").fetchall()
                p_rows = conn.execute(
                    "SELECT agent_id, COUNT(*) AS c FROM proposals WHERE status = 'pending' GROUP BY agent_id"
                ).fetchall()
                t_rows = conn.execute(
                    "SELECT agent_id, SUM(prompt_tokens + completion_tokens) AS t FROM runs WHERE day_key = ? GROUP BY agent_id",
                    (day,),
                ).fetchall()
                f_rows = conn.execute(
                    "SELECT agent_id, flag_type, COUNT(*) AS c FROM flags WHERE status = 'open' GROUP BY agent_id, flag_type"
                ).fetchall()
                p_map = {x["agent_id"]: int(x["c"]) for x in p_rows}
                t_map = {x["agent_id"]: int(x["t"] or 0) for x in t_rows}
                f_map: Dict[str, Dict[str, int]] = {}
                for fr in f_rows:
                    ag_id = fr["agent_id"]
                    ft = fr["flag_type"]
                    cnt = int(fr["c"] or 0)
                    slot = f_map.setdefault(ag_id, {"green": 0, "yellow": 0, "red": 0, "total": 0})
                    if ft in ("green", "yellow", "red"):
                        slot[ft] += cnt
                        slot["total"] += cnt
                return [self._agent_row_to_dict(r, p_map, t_map, f_map) for r in rows]
            finally:
                conn.close()

    def get_agent(self, agent_id: str) -> Optional[Dict[str, Any]]:
        for a in self.list_agents():
            if a["id"] == agent_id:
                return a
        return None

    def update_agent(self, agent_id: str, patch: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        allowed = {
            "enabled", "authority_tier", "batch_size", "pending_cap",
            "daily_token_cap", "interval_min", "min_network", "model", "mission",
        }
        sets = []
        vals: List[Any] = []
        for k, v in patch.items():
            if k not in allowed:
                continue
            if k == "enabled":
                v = 1 if bool(v) else 0
            elif k in ("authority_tier", "batch_size", "pending_cap", "daily_token_cap", "interval_min"):
                v = int(v)
            sets.append(f"{k} = ?")
            vals.append(v)
        if not sets:
            return self.get_agent(agent_id)
        sets.append("updated_at = ?")
        vals.append(now_iso())
        vals.append(agent_id)
        with self._lock:
            conn = self._connect()
            try:
                conn.execute(f"UPDATE agents SET {', '.join(sets)} WHERE id = ?", vals)
                conn.commit()
            finally:
                conn.close()
        return self.get_agent(agent_id)

    def update_agent_runtime(self, agent_id: str, status: str, cursor: Optional[Dict[str, Any]] = None) -> None:
        with self._lock:
            conn = self._connect()
            try:
                if cursor is not None:
                    conn.execute(
                        "UPDATE agents SET last_run_at = ?, last_status = ?, cursor_json = ?, updated_at = ? WHERE id = ?",
                        (now_iso(), status, json.dumps(cursor), now_iso(), agent_id),
                    )
                else:
                    conn.execute(
                        "UPDATE agents SET last_run_at = ?, last_status = ?, updated_at = ? WHERE id = ?",
                        (now_iso(), status, now_iso(), agent_id),
                    )
                conn.commit()
            finally:
                conn.close()

    # ---- Immutable Runs / Trace Ledger ----
    def start_run(self, agent_id: str, trigger_type: str, network_tier: str) -> str:
        rid = f"run_{uuid.uuid4().hex[:12]}"
        with self._lock:
            conn = self._connect()
            try:
                conn.execute(
                    """
                    INSERT INTO runs (id, agent_id, trigger_type, status, network_tier, day_key, started_at)
                    VALUES (?, ?, ?, 'running', ?, ?, ?)
                    """,
                    (rid, agent_id, trigger_type, network_tier, today_key(), now_iso()),
                )
                conn.commit()
            finally:
                conn.close()
        return rid

    def finish_run(
        self,
        run_id: str,
        status: str,
        apps_read: List[str],
        items_scanned: int,
        proposals_created: int,
        model: str,
        prompt_tokens: int,
        completion_tokens: int,
        est_cost_usd: float,
        latency_ms: int,
        summary: str,
        trace: List[Dict[str, Any]],
        error: str = "",
    ) -> None:
        with self._lock:
            conn = self._connect()
            try:
                conn.execute(
                    """
                    UPDATE runs SET
                        status = ?, apps_read_json = ?, items_scanned = ?, proposals_created = ?,
                        model = ?, prompt_tokens = ?, completion_tokens = ?, est_cost_usd = ?,
                        latency_ms = ?, summary = ?, trace_json = ?, error = ?, finished_at = ?
                    WHERE id = ?
                    """,
                    (
                        status, json.dumps(apps_read), int(items_scanned), int(proposals_created),
                        model, int(prompt_tokens), int(completion_tokens), float(est_cost_usd),
                        int(latency_ms), summary, json.dumps(trace, ensure_ascii=False), error,
                        now_iso(), run_id,
                    ),
                )
                conn.commit()
            finally:
                conn.close()

    def list_runs(self, agent_id: str = "", limit: int = 50) -> List[Dict[str, Any]]:
        sql = "SELECT * FROM runs"
        params: List[Any] = []
        if agent_id:
            sql += " WHERE agent_id = ?"
            params.append(agent_id)
        sql += " ORDER BY started_at DESC LIMIT ?"
        params.append(max(1, min(200, int(limit))))
        with self._lock:
            conn = self._connect()
            try:
                rows = conn.execute(sql, params).fetchall()
            finally:
                conn.close()
        out = []
        for r in rows:
            out.append({
                "id": r["id"],
                "agent_id": r["agent_id"],
                "trigger_type": r["trigger_type"],
                "status": r["status"],
                "network_tier": r["network_tier"],
                "apps_read": json.loads(r["apps_read_json"] or "[]"),
                "items_scanned": int(r["items_scanned"]),
                "proposals_created": int(r["proposals_created"]),
                "model": r["model"],
                "prompt_tokens": int(r["prompt_tokens"]),
                "completion_tokens": int(r["completion_tokens"]),
                "total_tokens": int(r["prompt_tokens"]) + int(r["completion_tokens"]),
                "est_cost_usd": round(float(r["est_cost_usd"]), 6),
                "latency_ms": int(r["latency_ms"]),
                "summary": r["summary"],
                "trace": json.loads(r["trace_json"] or "[]"),
                "error": r["error"],
                "started_at": r["started_at"],
                "finished_at": r["finished_at"],
            })
        return out

    def token_summary_today(self) -> Dict[str, Any]:
        day = today_key()
        with self._lock:
            conn = self._connect()
            try:
                row = conn.execute(
                    """
                    SELECT COUNT(*) AS runs,
                           COALESCE(SUM(prompt_tokens), 0) AS pt,
                           COALESCE(SUM(completion_tokens), 0) AS ct,
                           COALESCE(SUM(est_cost_usd), 0.0) AS cost
                    FROM runs WHERE day_key = ?
                    """,
                    (day,),
                ).fetchone()
                total_all = conn.execute(
                    "SELECT COALESCE(SUM(prompt_tokens + completion_tokens), 0) AS tok, COALESCE(SUM(est_cost_usd), 0.0) AS cost FROM runs"
                ).fetchone()
            finally:
                conn.close()
        pt = int(row["pt"] or 0)
        ct = int(row["ct"] or 0)
        cap = int(self.get_setting("global_daily_token_cap", 50000) or 50000)
        return {
            "day": day,
            "runs_today": int(row["runs"] or 0),
            "tokens_today": pt + ct,
            "prompt_tokens_today": pt,
            "completion_tokens_today": ct,
            "est_cost_today_usd": round(float(row["cost"] or 0.0), 6),
            "global_daily_cap": cap,
            "tokens_all_time": int(total_all["tok"] or 0),
            "est_cost_all_time_usd": round(float(total_all["cost"] or 0.0), 6),
        }

    # ---- Authority Proposals & Rollback Ledger ----
    def create_proposal(
        self,
        *,
        dedup_key: str,
        run_id: str,
        agent_id: str,
        target_app: str,
        action_type: str,
        title: str,
        summary: str,
        confidence: float,
        verify_note: str,
        risk_level: str,
        before: Dict[str, Any],
        after: Dict[str, Any],
        payload: Dict[str, Any],
        preview_image: str = "",
    ) -> Optional[str]:
        pid = f"prop_{uuid.uuid4().hex[:12]}"
        with self._lock:
            conn = self._connect()
            try:
                exists = conn.execute("SELECT id FROM proposals WHERE dedup_key = ?", (dedup_key,)).fetchone()
                if exists:
                    return None
                conn.execute(
                    """
                    INSERT INTO proposals (
                        id, dedup_key, run_id, agent_id, target_app, action_type, title, summary,
                        confidence, verify_note, risk_level, preview_image, before_json, after_json,
                        payload_json, status, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?)
                    """,
                    (
                        pid, dedup_key, run_id, agent_id, target_app, action_type, title, summary,
                        float(confidence), verify_note, risk_level, preview_image,
                        json.dumps(before, ensure_ascii=False),
                        json.dumps(after, ensure_ascii=False),
                        json.dumps(payload, ensure_ascii=False),
                        now_iso(),
                    ),
                )
                conn.commit()
                return pid
            finally:
                conn.close()

    def _prop_to_dict(self, r: sqlite3.Row) -> Dict[str, Any]:
        return {
            "id": r["id"],
            "dedup_key": r["dedup_key"],
            "run_id": r["run_id"],
            "agent_id": r["agent_id"],
            "target_app": r["target_app"],
            "action_type": r["action_type"],
            "title": r["title"],
            "summary": r["summary"],
            "confidence": round(float(r["confidence"]), 2),
            "verify_note": r["verify_note"],
            "risk_level": r["risk_level"],
            "preview_image": r["preview_image"],
            "before": json.loads(r["before_json"] or "{}"),
            "after": json.loads(r["after_json"] or "{}"),
            "payload": json.loads(r["payload_json"] or "{}"),
            "status": r["status"],
            "decision_note": r["decision_note"],
            "has_rollback": bool(json.loads(r["rollback_json"] or "{}")),
            "created_at": r["created_at"],
            "decided_at": r["decided_at"],
            "applied_at": r["applied_at"],
        }

    def list_proposals(
        self,
        status: str = "pending",
        agent_id: str = "",
        mailbox: str = "",
        limit: int = 80,
    ) -> List[Dict[str, Any]]:
        clauses = []
        params: List[Any] = []
        if status and status != "all":
            clauses.append("p.status = ?")
            params.append(status)
        if agent_id:
            clauses.append("p.agent_id = ?")
            params.append(agent_id)
        if mailbox and mailbox != "all":
            clauses.append("a.mailbox = ?")
            params.append(mailbox)
        where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
        sql = (
            f"SELECT p.* FROM proposals p LEFT JOIN agents a ON a.id = p.agent_id"
            f"{where} ORDER BY p.created_at DESC LIMIT ?"
        )
        params.append(max(1, min(300, int(limit))))
        with self._lock:
            conn = self._connect()
            try:
                rows = conn.execute(sql, params).fetchall()
            finally:
                conn.close()
        return [self._prop_to_dict(r) for r in rows]

    def get_proposal(self, prop_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            conn = self._connect()
            try:
                r = conn.execute("SELECT * FROM proposals WHERE id = ?", (prop_id,)).fetchone()
                if not r:
                    return None
                d = self._prop_to_dict(r)
                d["rollback"] = json.loads(r["rollback_json"] or "{}")
                return d
            finally:
                conn.close()

    def mark_proposal(
        self,
        prop_id: str,
        status: str,
        decision_note: str = "",
        rollback: Optional[Dict[str, Any]] = None,
        applied: bool = False,
    ) -> None:
        now = now_iso()
        with self._lock:
            conn = self._connect()
            try:
                if rollback is not None:
                    conn.execute(
                        """
                        UPDATE proposals SET status = ?, decision_note = ?, rollback_json = ?,
                            decided_at = COALESCE(decided_at, ?),
                            applied_at = CASE WHEN ? THEN ? ELSE applied_at END
                        WHERE id = ?
                        """,
                        (status, decision_note, json.dumps(rollback, ensure_ascii=False), now, 1 if applied else 0, now, prop_id),
                    )
                else:
                    conn.execute(
                        """
                        UPDATE proposals SET status = ?, decision_note = ?,
                            decided_at = COALESCE(decided_at, ?),
                            applied_at = CASE WHEN ? THEN ? ELSE applied_at END
                        WHERE id = ?
                        """,
                        (status, decision_note, now, 1 if applied else 0, now, prop_id),
                    )
                conn.commit()
            finally:
                conn.close()

    def count_pending(self, agent_id: Optional[str] = None) -> int:
        with self._lock:
            conn = self._connect()
            try:
                if agent_id:
                    return int(conn.execute("SELECT COUNT(*) FROM proposals WHERE status = 'pending' AND agent_id = ?", (agent_id,)).fetchone()[0])
                return int(conn.execute("SELECT COUNT(*) FROM proposals WHERE status = 'pending'").fetchone()[0])
            finally:
                conn.close()

    # ---- Unified Calendar Storage (Chronos) ----
    def upsert_calendar_events(self, events: List[Dict[str, Any]]) -> int:
        now = now_iso()
        n = 0
        with self._lock:
            conn = self._connect()
            try:
                for ev in events:
                    conn.execute(
                        """
                        INSERT OR REPLACE INTO calendar_events
                            (id, source_app, source_id, title, event_date, event_time, kind, category, notes, confidence, updated_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            ev["id"], ev["source_app"], str(ev["source_id"]), ev["title"][:160],
                            ev["event_date"][:10], ev.get("event_time", "")[:16],
                            ev.get("kind", "event"), ev.get("category", "General"),
                            ev.get("notes", "")[:400], float(ev.get("confidence", 1.0)), now,
                        ),
                    )
                    n += 1
                conn.commit()
            finally:
                conn.close()
        return n

    def list_calendar_events(self, month_prefix: str = "") -> List[Dict[str, Any]]:
        with self._lock:
            conn = self._connect()
            try:
                if month_prefix:
                    rows = conn.execute(
                        "SELECT * FROM calendar_events WHERE event_date LIKE ? ORDER BY event_date ASC, event_time ASC",
                        (f"{month_prefix}%",),
                    ).fetchall()
                else:
                    rows = conn.execute(
                        "SELECT * FROM calendar_events ORDER BY event_date ASC, event_time ASC LIMIT 300"
                    ).fetchall()
            finally:
                conn.close()
        return [dict(r) for r in rows]

    # ---- Federal Reserve Reality Ledger (Reserve) ----
    def upsert_finance_records(self, records: List[Dict[str, Any]]) -> int:
        now = now_iso()
        n = 0
        with self._lock:
            conn = self._connect()
            try:
                for rec in records:
                    conn.execute(
                        """
                        INSERT OR REPLACE INTO finance_records
                            (id, source_app, source_id, source_title, record_type, counterparty,
                             description, amount, currency, event_date, synced_to_zwanane, updated_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            rec["id"], rec["source_app"], str(rec["source_id"]), rec.get("source_title", "")[:120],
                            rec["record_type"], rec.get("counterparty", "")[:80],
                            rec.get("description", "")[:240], float(rec.get("amount", 0.0)),
                            rec.get("currency", "USD")[:8], rec.get("event_date", "")[:10],
                            int(rec.get("synced_to_zwanane", 0)), now,
                        ),
                    )
                    n += 1
                conn.commit()
            finally:
                conn.close()
        return n

    def get_finance_overview(self) -> Dict[str, Any]:
        with self._lock:
            conn = self._connect()
            try:
                rows = conn.execute("SELECT * FROM finance_records ORDER BY event_date DESC, updated_at DESC LIMIT 200").fetchall()
            finally:
                conn.close()
        items = [dict(r) for r in rows]
        totals = {"expense": 0.0, "inflow": 0.0, "debtor_owed_to_me": 0.0, "creditor_i_owe": 0.0, "receipt": 0.0}
        by_source: Dict[str, int] = {}
        for it in items:
            rt = it["record_type"]
            if rt in totals:
                totals[rt] += float(it["amount"] or 0.0)
            by_source[it["source_app"]] = by_source.get(it["source_app"], 0) + 1
        return {
            "totals": {k: round(v, 2) for k, v in totals.items()},
            "by_source": by_source,
            "count": len(items),
            "records": items[:80],
        }

    # ---- Update & Maintenance Flag Notes (Green / Yellow / Red) ----
    def _flag_row_to_dict(self, r: sqlite3.Row) -> Dict[str, Any]:
        return {
            "id": r["id"],
            "proposal_id": r["proposal_id"],
            "agent_id": r["agent_id"],
            "target_app": r["target_app"],
            "action_type": r["action_type"],
            "flag_type": r["flag_type"],
            "comment": r["comment"],
            "outcome": r["outcome"],
            "proposal_title": r["proposal_title"],
            "snapshot": json.loads(r["proposal_snapshot_json"] or "{}"),
            "status": r["status"],
            "resolved_in_update": r["resolved_in_update"],
            "created_at": r["created_at"],
            "resolved_at": r["resolved_at"],
        }

    def create_flag(
        self,
        *,
        proposal_id: str,
        flag_type: str,
        comment: str = "",
        outcome: str = "flagged_only",
    ) -> Optional[Dict[str, Any]]:
        ft = (flag_type or "").strip().lower()
        if ft not in ("green", "yellow", "red"):
            raise ValueError("flag_type must be 'green', 'yellow', or 'red'")
        prop = self.get_proposal(proposal_id)
        if not prop:
            return None
        fid = f"flg_{uuid.uuid4().hex[:12]}"
        now = now_iso()
        snap = {
            "title": prop["title"],
            "summary": prop["summary"],
            "confidence": prop["confidence"],
            "verify_note": prop["verify_note"],
            "before": prop["before"],
            "after": prop["after"],
            "status_at_flag": prop["status"],
        }
        clean_comment = (comment or "").strip()[:1000]
        clean_outcome = (outcome or "flagged_only").strip()[:32]
        with self._lock:
            conn = self._connect()
            try:
                conn.execute(
                    """
                    INSERT INTO flags (
                        id, proposal_id, agent_id, target_app, action_type, flag_type,
                        comment, outcome, proposal_title, proposal_snapshot_json,
                        status, resolved_in_update, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'open', '', ?)
                    """,
                    (
                        fid, proposal_id, prop["agent_id"], prop["target_app"],
                        prop["action_type"], ft, clean_comment, clean_outcome,
                        prop["title"], json.dumps(snap, ensure_ascii=False), now,
                    ),
                )
                conn.commit()
                row = conn.execute("SELECT * FROM flags WHERE id = ?", (fid,)).fetchone()
                return self._flag_row_to_dict(row) if row else None
            finally:
                conn.close()

    def list_flags(
        self,
        status: str = "open",
        agent_id: str = "",
        flag_type: str = "",
        limit: int = 120,
    ) -> List[Dict[str, Any]]:
        clauses = []
        params: List[Any] = []
        if status and status != "all":
            clauses.append("status = ?")
            params.append(status)
        if agent_id:
            clauses.append("agent_id = ?")
            params.append(agent_id)
        if flag_type in ("green", "yellow", "red"):
            clauses.append("flag_type = ?")
            params.append(flag_type)
        where = ("WHERE " + " AND ".join(clauses)) if clauses else ""
        params.append(limit)
        with self._lock:
            conn = self._connect()
            try:
                rows = conn.execute(
                    f"SELECT * FROM flags {where} ORDER BY created_at DESC LIMIT ?",
                    params,
                ).fetchall()
            finally:
                conn.close()
        return [self._flag_row_to_dict(r) for r in rows]

    def flag_metrics(self) -> Dict[str, Any]:
        with self._lock:
            conn = self._connect()
            try:
                ag_rows = conn.execute("SELECT id, name, accent FROM agents ORDER BY created_at ASC").fetchall()
                open_rows = conn.execute(
                    "SELECT agent_id, flag_type, COUNT(*) AS c FROM flags WHERE status = 'open' GROUP BY agent_id, flag_type"
                ).fetchall()
                res_total = int(conn.execute("SELECT COUNT(*) FROM flags WHERE status = 'resolved'").fetchone()[0])
                wave_rows = conn.execute(
                    """
                    SELECT resolved_in_update, COUNT(*) AS c, MAX(resolved_at) AS last_at
                    FROM flags WHERE status = 'resolved'
                    GROUP BY resolved_in_update
                    ORDER BY last_at DESC LIMIT 8
                    """
                ).fetchall()
            finally:
                conn.close()

        totals = {"green": 0, "yellow": 0, "red": 0, "total": 0}
        by_agent: Dict[str, Dict[str, Any]] = {}
        for ag in ag_rows:
            by_agent[ag["id"]] = {
                "id": ag["id"],
                "name": ag["name"],
                "accent": ag["accent"],
                "green": 0,
                "yellow": 0,
                "red": 0,
                "total": 0,
                "needs_tuning": False,
            }

        for r in open_rows:
            aid = r["agent_id"]
            ft = r["flag_type"]
            cnt = int(r["c"] or 0)
            if ft not in ("green", "yellow", "red"):
                continue
            totals[ft] += cnt
            totals["total"] += cnt
            if aid not in by_agent:
                by_agent[aid] = {"id": aid, "name": aid, "accent": "#94a3b8", "green": 0, "yellow": 0, "red": 0, "total": 0, "needs_tuning": False}
            by_agent[aid][ft] += cnt
            by_agent[aid]["total"] += cnt

        for slot in by_agent.values():
            slot["needs_tuning"] = (slot["red"] >= 2) or ((slot["red"] + slot["yellow"]) >= 4)

        t = totals["total"]
        quality_pct = round(((totals["green"] * 100.0) + (totals["yellow"] * 55.0)) / t, 1) if t > 0 else 100.0
        red_c = totals["red"]
        yel_c = totals["yellow"]
        needs_attention = (red_c >= 3) or ((red_c + yel_c) >= 6)
        if needs_attention:
            alert_level = "alert"
            alert_msg = f"{red_c} Red / {yel_c} Yellow open flag notes — review before next update!"
        elif red_c >= 1 or yel_c >= 3:
            alert_level = "watch"
            alert_msg = f"{red_c} Red / {yel_c} Yellow field note(s) logged for your next update."
        elif t > 0:
            alert_level = "ok"
            alert_msg = f"{totals['green']} Green flag(s) logged — fleet running smoothly."
        else:
            alert_level = "ok"
            alert_msg = "All clear — 0 open flag notes."

        return {
            "open_totals": totals,
            "resolved_total": res_total,
            "quality_score_pct": quality_pct,
            "needs_attention": needs_attention,
            "alert_level": alert_level,
            "alert_message": alert_msg,
            "by_agent": list(by_agent.values()),
            "recent_updates": [
                {"update_note": w["resolved_in_update"] or "Maintenance update", "count": int(w["c"]), "resolved_at": w["last_at"]}
                for w in wave_rows
            ],
        }

    def clear_flags(
        self,
        *,
        agent_id: str = "",
        flag_id: str = "",
        update_note: str = "",
    ) -> int:
        note = (update_note or "").strip()[:240] or f"Dealt with in update ({today_key()})"
        now = now_iso()
        clauses = ["status = 'open'"]
        params: List[Any] = [note, now]
        if flag_id:
            clauses.append("id = ?")
            params.append(flag_id)
        if agent_id:
            clauses.append("agent_id = ?")
            params.append(agent_id)
        where = " AND ".join(clauses)
        with self._lock:
            conn = self._connect()
            try:
                cur = conn.execute(
                    f"UPDATE flags SET status = 'resolved', resolved_in_update = ?, resolved_at = ? WHERE {where}",
                    params,
                )
                conn.commit()
                return int(cur.rowcount or 0)
            finally:
                conn.close()

    def export_flags_brief(self, agent_id: str = "") -> str:
        items = self.list_flags(status="open", agent_id=agent_id, limit=200)
        metrics = self.flag_metrics()
        ot = metrics["open_totals"]
        lines = [
            f"# MCR Core — Open Update & Maintenance Flag Notes ({today_key()})",
            f"Totals: {ot['red']} Red (Poor) • {ot['yellow']} Yellow (Average) • {ot['green']} Green (Good) • Fleet Quality: {metrics['quality_score_pct']}%",
            "",
        ]
        if not items:
            lines.append("_No open flags logged._")
            return "\n".join(lines)
        for grp_key, grp_lbl in [("red", "🔴 RED FLAGS (Poor — Fix First)"), ("yellow", "🟡 YELLOW FLAGS (Average — Polish/Tune)"), ("green", "🟢 GREEN FLAGS (Good — Keep Patterns)")]:
            sub = [x for x in items if x["flag_type"] == grp_key]
            if not sub:
                continue
            lines.append(f"## {grp_lbl} ({len(sub)})")
            for f in sub:
                c = f["comment"] or "(no comment)"
                lines.append(f"- **[{f['agent_id']} / {f['action_type']}]** {f['proposal_title']}")
                lines.append(f"  - Note: {c}")
                after = (f.get("snapshot") or {}).get("after")
                if after:
                    lines.append(f"  - Snapshot After: `{json.dumps(after, ensure_ascii=False)[:180]}`")
            lines.append("")
        return "\n".join(lines)

    # ---- Departmental Mailboxes Summary ----
    def mailbox_summary(self) -> List[Dict[str, Any]]:
        with self._lock:
            conn = self._connect()
            try:
                p_rows = conn.execute(
                    """
                    SELECT COALESCE(a.mailbox, 'life') AS mb, COUNT(*) AS c
                    FROM proposals p LEFT JOIN agents a ON a.id = p.agent_id
                    WHERE p.status = 'pending'
                    GROUP BY mb
                    """
                ).fetchall()
                a_rows = conn.execute(
                    "SELECT mailbox, COUNT(*) AS c FROM agents GROUP BY mailbox"
                ).fetchall()
                exec_unread = int(
                    conn.execute("SELECT COUNT(*) FROM executive_notices WHERE status = 'unread'").fetchone()[0]
                )
            finally:
                conn.close()
        p_map = {r["mb"]: int(r["c"]) for r in p_rows}
        a_map = {r["mailbox"]: int(r["c"]) for r in a_rows}
        out = []
        for meta in MAILBOX_META:
            mid = meta["id"]
            pending = p_map.get(mid, 0)
            out.append({
                **meta,
                "agent_count": a_map.get(mid, 0),
                "pending_count": pending,
                "unread_notices": exec_unread if mid == "executive" else 0,
                "badge_total": pending + (exec_unread if mid == "executive" else 0),
            })
        return out

    # ---- Tracked Anime Watchlist (AniRadar Control List) ----
    def _anime_row_to_dict(self, r: sqlite3.Row) -> Dict[str, Any]:
        owned = json.loads(r["owned_episodes_json"] or "[]")
        partial = json.loads(r["partial_episodes_json"] or "[]")
        aired = int(r["aired_episodes"] or 0)
        total = r["total_episodes"]
        # Calculate missing aired episodes cleanly
        owned_set = {int(x) for x in owned if isinstance(x, (int, float)) or str(x).isdigit()}
        partial_set = {int(x) for x in partial if isinstance(x, (int, float)) or str(x).isdigit()}
        upper = aired if aired > 0 else (int(total) if total else 0)
        missing = [ep for ep in range(1, upper + 1) if ep not in owned_set] if upper > 0 else []
        return {
            "id": r["id"],
            "raw_title": r["raw_title"],
            "canonical_title": r["canonical_title"] or r["raw_title"],
            "anilist_id": r["anilist_id"],
            "poster_url": r["poster_url"],
            "poster_file": r["poster_file"],
            "poster_preview": f"/api/preview?file={r['poster_file']}" if r["poster_file"] else "",
            "track_status": r["track_status"],
            "airing_status": r["airing_status"],
            "total_episodes": total,
            "aired_episodes": aired,
            "next_airing_ep": r["next_airing_ep"],
            "next_airing_at": r["next_airing_at"],
            "season_label": r["season_label"],
            "owned_episodes": sorted(owned_set),
            "partial_episodes": sorted(partial_set),
            "missing_episodes": missing,
            "watched_episodes": int(r["watched_episodes"] or 0),
            "sanitized": bool(r["sanitized"]),
            "notes": r["notes"],
            "created_at": r["created_at"],
            "updated_at": r["updated_at"],
        }

    def list_anime_watchlist(self, status: str = "all") -> List[Dict[str, Any]]:
        with self._lock:
            conn = self._connect()
            try:
                if status and status != "all":
                    rows = conn.execute(
                        "SELECT * FROM anime_watchlist WHERE track_status = ? ORDER BY updated_at DESC",
                        (status,),
                    ).fetchall()
                else:
                    rows = conn.execute(
                        """
                        SELECT * FROM anime_watchlist
                        ORDER BY CASE track_status
                            WHEN 'tracking' THEN 0
                            WHEN 'watching' THEN 1
                            WHEN 'paused' THEN 2
                            ELSE 3 END, updated_at DESC
                        """
                    ).fetchall()
            finally:
                conn.close()
        return [self._anime_row_to_dict(r) for r in rows]

    def get_anime_watch(self, aid: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            conn = self._connect()
            try:
                r = conn.execute("SELECT * FROM anime_watchlist WHERE id = ?", (aid,)).fetchone()
                return self._anime_row_to_dict(r) if r else None
            finally:
                conn.close()

    def add_anime_watch(
        self,
        raw_title: str,
        *,
        track_status: str = "tracking",
        notes: str = "",
        watched_episodes: int = 0,
    ) -> Dict[str, Any]:
        clean = (raw_title or "").strip()
        if not clean:
            raise ValueError("Anime title is required")
        st = track_status if track_status in ("tracking", "watching", "paused", "completed") else "tracking"
        now = now_iso()
        with self._lock:
            conn = self._connect()
            try:
                dup = conn.execute(
                    "SELECT * FROM anime_watchlist WHERE LOWER(raw_title) = LOWER(?) OR LOWER(canonical_title) = LOWER(?)",
                    (clean, clean),
                ).fetchone()
                if dup:
                    return self._anime_row_to_dict(dup)
                aid = f"ani_{uuid.uuid4().hex[:10]}"
                conn.execute(
                    """
                    INSERT INTO anime_watchlist (
                        id, raw_title, canonical_title, track_status, watched_episodes,
                        notes, created_at, updated_at
                    ) VALUES (?, ?, '', ?, ?, ?, ?, ?)
                    """,
                    (aid, clean, st, max(0, int(watched_episodes)), (notes or "").strip()[:300], now, now),
                )
                conn.commit()
                r = conn.execute("SELECT * FROM anime_watchlist WHERE id = ?", (aid,)).fetchone()
                return self._anime_row_to_dict(r)
            finally:
                conn.close()

    def update_anime_watch(self, aid: str, patch: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        allowed = {
            "raw_title", "canonical_title", "anilist_id", "poster_url", "poster_file",
            "track_status", "airing_status", "total_episodes", "aired_episodes",
            "next_airing_ep", "next_airing_at", "season_label",
            "owned_episodes", "partial_episodes", "watched_episodes", "sanitized", "notes",
        }
        sets = []
        vals: List[Any] = []
        for k, v in patch.items():
            if k not in allowed:
                continue
            if k == "owned_episodes":
                sets.append("owned_episodes_json = ?")
                vals.append(json.dumps(sorted({int(x) for x in (v or [])})))
            elif k == "partial_episodes":
                sets.append("partial_episodes_json = ?")
                vals.append(json.dumps(sorted({int(x) for x in (v or [])})))
            elif k == "sanitized":
                sets.append("sanitized = ?")
                vals.append(1 if bool(v) else 0)
            else:
                sets.append(f"{k} = ?")
                vals.append(v)
        if not sets:
            return self.get_anime_watch(aid)
        sets.append("updated_at = ?")
        vals.append(now_iso())
        vals.append(aid)
        with self._lock:
            conn = self._connect()
            try:
                conn.execute(f"UPDATE anime_watchlist SET {', '.join(sets)} WHERE id = ?", vals)
                conn.commit()
            finally:
                conn.close()
        return self.get_anime_watch(aid)

    def delete_anime_watch(self, aid: str) -> bool:
        with self._lock:
            conn = self._connect()
            try:
                cur = conn.execute("DELETE FROM anime_watchlist WHERE id = ?", (aid,))
                conn.commit()
                return bool(cur.rowcount)
            finally:
                conn.close()

    # ---- Executive Manager Notices & Fleet Health Analytics ----
    def create_executive_notice(
        self,
        *,
        dedup_key: str,
        agent_id: str,
        severity: str,
        title: str,
        body: str,
        related_agent: str = "",
        proposal_id: str = "",
    ) -> Optional[str]:
        sev = severity if severity in ("info", "watch", "alert", "opportunity") else "info"
        nid = f"exec_{uuid.uuid4().hex[:10]}"
        with self._lock:
            conn = self._connect()
            try:
                exists = conn.execute(
                    "SELECT id FROM executive_notices WHERE dedup_key = ? AND status = 'unread'",
                    (dedup_key,),
                ).fetchone()
                if exists:
                    return None
                conn.execute(
                    """
                    INSERT OR REPLACE INTO executive_notices
                        (id, dedup_key, agent_id, severity, title, body, related_agent, proposal_id, status, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'unread', ?)
                    """,
                    (nid, dedup_key, agent_id, sev, title[:140], body[:600], related_agent, proposal_id, now_iso()),
                )
                conn.commit()
                return nid
            finally:
                conn.close()

    def list_executive_notices(self, status: str = "unread", limit: int = 40) -> List[Dict[str, Any]]:
        with self._lock:
            conn = self._connect()
            try:
                if status and status != "all":
                    rows = conn.execute(
                        "SELECT * FROM executive_notices WHERE status = ? ORDER BY created_at DESC LIMIT ?",
                        (status, limit),
                    ).fetchall()
                else:
                    rows = conn.execute(
                        "SELECT * FROM executive_notices ORDER BY created_at DESC LIMIT ?",
                        (limit,),
                    ).fetchall()
            finally:
                conn.close()
        return [dict(r) for r in rows]

    def ack_executive_notice(self, notice_id: str = "") -> int:
        with self._lock:
            conn = self._connect()
            try:
                if notice_id:
                    cur = conn.execute("UPDATE executive_notices SET status = 'ack' WHERE id = ?", (notice_id,))
                else:
                    cur = conn.execute("UPDATE executive_notices SET status = 'ack' WHERE status = 'unread'")
                conn.commit()
                return int(cur.rowcount or 0)
            finally:
                conn.close()

    def agent_health_matrix(self) -> List[Dict[str, Any]]:
        """Fleet-wide performance scorecard used by Overseer, Auditor & the Executive Mailbox UI."""
        agents = self.list_agents()
        with self._lock:
            conn = self._connect()
            try:
                p_stats = conn.execute(
                    "SELECT agent_id, status, COUNT(*) AS c FROM proposals GROUP BY agent_id, status"
                ).fetchall()
                r_stats = conn.execute(
                    """
                    SELECT agent_id,
                           COUNT(*) AS total_runs,
                           SUM(CASE WHEN status='error' THEN 1 ELSE 0 END) AS err_runs,
                           SUM(CASE WHEN status='completed' AND proposals_created=0 THEN 1 ELSE 0 END) AS empty_runs,
                           SUM(prompt_tokens + completion_tokens) AS all_tokens
                    FROM runs GROUP BY agent_id
                    """
                ).fetchall()
            finally:
                conn.close()

        pm: Dict[str, Dict[str, int]] = {}
        for r in p_stats:
            pm.setdefault(r["agent_id"], {})[r["status"]] = int(r["c"])
        rm = {r["agent_id"]: dict(r) for r in r_stats}

        out = []
        for ag in agents:
            aid = ag["id"]
            ps = pm.get(aid, {})
            rs = rm.get(aid, {})
            app = ps.get("applied", 0)
            rej = ps.get("rejected", 0)
            decided = app + rej
            approval_pct = round((app / decided) * 100.0, 1) if decided > 0 else 100.0
            fl = ag.get("flags") or {"green": 0, "yellow": 0, "red": 0, "total": 0}
            health = "healthy"
            if ag["last_status"] == "error" or fl["red"] >= 2 or (decided >= 4 and approval_pct < 55):
                health = "attention"
            elif ag["pending_count"] >= ag["pending_cap"] or fl["red"] >= 1 or (rs.get("err_runs") or 0) > 0:
                health = "watch"
            out.append({
                "id": aid,
                "name": ag["name"],
                "mailbox": ag["mailbox"],
                "accent": ag["accent"],
                "enabled": ag["enabled"],
                "last_status": ag["last_status"],
                "last_run_at": ag["last_run_at"],
                "pending": ag["pending_count"],
                "pending_cap": ag["pending_cap"],
                "applied": app,
                "rejected": rej,
                "approval_pct": approval_pct,
                "total_runs": int(rs.get("total_runs") or 0),
                "err_runs": int(rs.get("err_runs") or 0),
                "tokens_today": ag["tokens_today"],
                "daily_token_cap": ag["daily_token_cap"],
                "flags": fl,
                "health": health,
            })
        return out
