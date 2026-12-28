#!/usr/bin/env python3
"""
mcr_agents.py — The 5 Founding Sleeping Specialists + Read-Only Adapters + Authorized Write-Back & Rollback.

Agents:
  1. reserve  — Federal Reserve spending reality + Debtors/Creditors extracted from Okum & Zwanane notes/lists/receipts
  2. chronos  — Unified Calendar + hidden dated events extracted from Zwanane tasks, notes, Timio & Okum notes
  3. sleeve   — MSpot missing cover art hunter (5/batch, 0 LLM tokens) + category/title verifier (Groq 8B micro-batches)
  4. hunter   — Unified MSpot + dedicated MFlix Wishlist tracker, local-download auto-resolver & Kiri engine handoff
  5. atlas    — Cannai mRead visual diagram hunter (Wikimedia Commons educational diagrams -> NServer media_bucket.db)

Safety Law:
  - Agents NEVER mutate external app DBs during a run. They read strictly via `?mode=ro` SQLite connections
    and stage Before/After Proposals inside MCR Core.
  - External writes ONLY happen inside `execute_proposal()` after explicit user approval (or opt-in Tier 2),
    and every applied write stores a deterministic rollback record for 1-click Undo.
"""

from __future__ import annotations

import difflib
import hashlib
import io
import json
import os
import re
import shutil
import sqlite3
import sys
import threading
import time
import urllib.parse
import urllib.request
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from PIL import Image

from mcr_db import McrDatabase, PREVIEW_DIR, ROLLBACK_DIR, now_iso
from mcr_llm import BudgetedGroqClient
from mcr_network import NetworkSpeedGate

# External Gateway Database & Media Paths (Main Linux PC)
ZWANANE_DB = Path("/home/mphatic/Zwanane/zwanane.db")
OKUM_DB = Path("/home/mphatic/.local/share/okum/okum.db")
MSPOT_DB = Path("/var/www/html/mspot/data/mspot.db")
MSPOT_QLINKER_DB = Path("/var/www/html/mspot/data/mspot_qlinker.db")
MSPOT_ART_CACHE = Path("/var/www/html/mspot/cache/art")
MFLIX_DB = Path("/var/www/html/mflix/mflix.db")
MREAD_DATA_DIR = Path("/var/www/html/mread/data")
NSERVER_BUCKET_DB = Path("/home/mphatic/StudyVault/.metadata/media_bucket.db")
NSERVER_IMAGES_DIR = Path("/home/mphatic/StudyVault/mread_media/Images")
KIRI_ROOT = Path("/home/mphatic/Desktop/kiri")
DOWNLOADS_SCAN_DIRS = [
    Path("/home/mphatic/Downloads/Kiri/Music"),
    Path("/home/mphatic/Downloads/Kiri/Anime"),
    Path("/home/mphatic/Downloads/Seagate"),
    Path("/home/mphatic/Downloads"),
]

MSPOT_VALID_CATEGORIES = [
    "amapiano",
    "traditional zimbabwe",
    "hiphop",
    "pop",
    "gospel",
    "trap",
    "country",
    "afrobeats",
    "rnb",
    "electronic",
    "rock",
    "reggae",
    "other",
]

MONEY_SIGNAL_RE = re.compile(
    r"(\$\s?\d|\b(?:usd|zwl|zig|rand|zar)\s?\d|\b\d+(?:\.\d{1,2})?\s?(?:usd|dollars?|bucks|zig|zwl)\b|"
    r"\b(?:owes?|owed|lent|borrow(?:ed)?|debt(?:or)?|creditor|paid|spent|expense|receipt|grocer(?:y|ies)|"
    r"budget|inflow|salary|allowance|print\s?job|balance|rent|fee|bought|cost|price|total)\b)",
    re.IGNORECASE,
)

DATE_SIGNAL_RE = re.compile(
    r"(\b202[5-9]-\d{2}-\d{2}\b|\b\d{1,2}[/-]\d{1,2}[/-]202[5-9]\b|"
    r"\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\s+\d{1,2}(?:st|nd|rd|th)?\b|"
    r"\b\d{1,2}(?:st|nd|rd|th)?\s+(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\b|"
    r"\b(?:exam|test|deadline|due|submission|presentation|hackathon|meeting|burial|interview|birthday|appointment|class|lecture)\b)",
    re.IGNORECASE,
)

YT_ID_RE = re.compile(r"\s*\[[A-Za-z0-9_-]{8,15}\]\s*")
JUNK_TITLE_RE = re.compile(
    r"(\((?:official\s*(?:music\s*)?video|official\s*audio|lyric\s*video|lyrics|hd|hq|audio|video)\)|"
    r"\[(?:official\s*(?:music\s*)?video|audio|lyrics|hd)\]|"
    r"^\d{1,3}[\.\-\s_]+(?=[A-Za-z]))",
    re.IGNORECASE,
)

MONTH_MAP = {
    "jan": 1, "january": 1, "feb": 2, "february": 2, "mar": 3, "march": 3,
    "apr": 4, "april": 4, "may": 5, "jun": 6, "june": 6, "jul": 7, "july": 7,
    "aug": 8, "august": 8, "sep": 9, "sept": 9, "september": 9,
    "oct": 10, "october": 10, "nov": 11, "november": 11, "dec": 12, "december": 12,
}


def _ro_conn(path: Path) -> Optional[sqlite3.Connection]:
    if not path.is_file():
        return None
    try:
        conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True, timeout=6.0)
        conn.row_factory = sqlite3.Row
        return conn
    except Exception:
        return None


def _rw_conn(path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(path), timeout=10.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA busy_timeout = 6000")
    return conn


def _http_json(url: str, timeout: float = 9.0) -> Optional[Any]:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "MCRCore/1.0 (Personal Local Gateway Agent; +https://idevmight29k.vercel.app)",
            "Accept": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8", errors="replace"))
    except Exception:
        return None


def _http_bytes(url: str, timeout: float = 12.0, max_bytes: int = 8 * 1024 * 1024) -> Optional[bytes]:
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "MCRCore/1.0 (Personal Local Gateway Agent)"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = resp.read(max_bytes + 1)
            if len(data) > max_bytes:
                return None
            return data
    except Exception:
        return None


def _clean_song_title(raw: str, strip_feat: bool = False) -> str:
    s = YT_ID_RE.sub(" ", raw or "")
    s = re.sub(r"(?:\.(?:mp3|m4a|flac|wav|ogg|opus))+$", "", s, flags=re.IGNORECASE)
    s = re.sub(r"\(\s*(?:128k|192k|256k|320k|mp3|audio|video|hd|hq|\d{1,2})\s*\)", " ", s, flags=re.IGNORECASE)
    s = re.sub(r"[\(\[]\s*(?:official\s*(?:music\s*)?video|official\s*audio|lyric\s*video|lyrics|visualizer|hd|hq|audio|video|prod\.?[^\)\]]*|[^\)\]]*riddim[^\)\]]*|[^\)\]]*tribute[^\)\]]*)\s*[\)\]]", " ", s, flags=re.IGNORECASE)
    s = re.sub(r"\b(?:official\s*(?:music\s*)?video|official\s*audio|lyric\s*video|zimdancehall\s*android\s*app|mp3\s*download)\b", " ", s, flags=re.IGNORECASE)
    s = re.sub(r"\b(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\s+20\d{2}\b", " ", s, flags=re.IGNORECASE)
    s = re.sub(r"^\s*\d{1,3}[\.\-\s_]+(?=[A-Za-z])", "", s)
    if strip_feat:
        s = re.sub(r"\b(?:ft\.?|feat\.?|featuring)\s+.*$", "", s, flags=re.IGNORECASE)
    s = JUNK_TITLE_RE.sub(" ", s)
    s = re.sub(r"[_]+", " ", s)
    s = re.sub(r"\s{2,}", " ", s).strip(" -_|")
    return s or (raw or "Untitled")


def _sim(a: str, b: str) -> float:
    na = re.sub(r"[^a-z0-9]+", " ", (a or "").lower()).strip()
    nb = re.sub(r"[^a-z0-9]+", " ", (b or "").lower()).strip()
    if not na or not nb:
        return 0.0
    if na in nb or nb in na:
        return 0.92
    return difflib.SequenceMatcher(None, na, nb).ratio()


def _parse_iso_or_ms_date(val: Any) -> str:
    if val is None or val == "":
        return ""
    if isinstance(val, (int, float)) or (isinstance(val, str) and val.isdigit()):
        iv = int(float(val))
        if iv > 10_000_000_000:
            iv = iv // 1000
        if iv > 946_684_800:
            return datetime.fromtimestamp(iv).strftime("%Y-%m-%d")
    s = str(val).strip()
    m = re.search(r"(202[0-9]-\d{2}-\d{2})", s)
    if m:
        return m.group(1)
    return ""


def _extract_dates_regex(text: str) -> List[str]:
    found: List[str] = []
    cur_year = datetime.now().year
    for m in re.finditer(r"\b(202[4-9]-\d{2}-\d{2})\b", text):
        found.append(m.group(1))
    for m in re.finditer(
        r"\b(jan|january|feb|february|mar|march|apr|april|may|jun|june|jul|july|aug|august|sep|sept|september|oct|october|nov|november|dec|december)\s+(\d{1,2})(?:st|nd|rd|th)?(?:,?\s*(202[4-9]))?\b",
        text,
        re.IGNORECASE,
    ):
        mon = MONTH_MAP[m.group(1).lower()]
        day = int(m.group(2))
        yr = int(m.group(3)) if m.group(3) else cur_year
        if 1 <= day <= 31:
            found.append(f"{yr:04d}-{mon:02d}-{day:02d}")
    for m in re.finditer(
        r"\b(\d{1,2})(?:st|nd|rd|th)?\s+(jan|january|feb|february|mar|march|apr|april|may|jun|june|jul|july|aug|august|sep|sept|september|oct|october|nov|november|dec|december)(?:,?\s*(202[4-9]))?\b",
        text,
        re.IGNORECASE,
    ):
        day = int(m.group(1))
        mon = MONTH_MAP[m.group(2).lower()]
        yr = int(m.group(3)) if m.group(3) else cur_year
        if 1 <= day <= 31:
            found.append(f"{yr:04d}-{mon:02d}-{day:02d}")
    # Deduplicate while preserving order
    seen = set()
    out = []
    for d in found:
        if d not in seen:
            seen.add(d)
            out.append(d)
    return out


class McrAgentRunner:
    def __init__(self, db: McrDatabase, llm: BudgetedGroqClient, net: NetworkSpeedGate) -> None:
        self.db = db
        self.llm = llm
        self.net = net
        self._agent_locks: Dict[str, threading.Lock] = {}

    def _lock_for(self, agent_id: str) -> threading.Lock:
        if agent_id not in self._agent_locks:
            self._agent_locks[agent_id] = threading.Lock()
        return self._agent_locks[agent_id]

    def _remaining_budget(self, agent: Dict[str, Any]) -> int:
        tok_sum = self.db.token_summary_today()
        global_rem = max(0, tok_sum["global_daily_cap"] - tok_sum["tokens_today"])
        agent_rem = max(0, agent["daily_token_cap"] - agent["tokens_today"])
        return min(global_rem, agent_rem)

    def run_agent(self, agent_id: str, trigger: str = "manual", ignore_pending_cap: bool = False) -> Dict[str, Any]:
        agent = self.db.get_agent(agent_id)
        if not agent:
            return {"ok": False, "error": f"Unknown agent '{agent_id}'"}

        lock = self._lock_for(agent_id)
        if not lock.acquire(blocking=False):
            return {"ok": False, "error": f"Agent '{agent['name']}' is already running"}

        t0 = time.perf_counter()
        net_snap = self.net.probe(max_age_sec=600)
        net_tier = net_snap.get("tier", "offline")
        run_id = self.db.start_run(agent_id, trigger, net_tier)
        self.db.update_agent_runtime(agent_id, "running")

        try:
            # Calm Inbox Cap check (for background drip runs, pause politely if user has unreviewed cards)
            pending_now = self.db.count_pending(agent_id)
            if not ignore_pending_cap and pending_now >= agent["pending_cap"]:
                msg = f"Paused politely — {pending_now}/{agent['pending_cap']} proposals already waiting for your review."
                self.db.finish_run(
                    run_id, "paused_cap", agent["apps"], 0, 0, "", 0, 0, 0.0,
                    int((time.perf_counter() - t0) * 1000), msg, [{"step": "cap_check", "pending": pending_now}],
                )
                self.db.update_agent_runtime(agent_id, "waiting_review")
                return {"ok": True, "run_id": run_id, "status": "paused_cap", "summary": msg}

            # Network tier gate
            if not self.net.tier_meets(agent["min_network"]):
                msg = f"Waiting for '{agent['min_network']}' network (currently '{net_tier}' @ {net_snap.get('mbps', 0)} Mbps)."
                self.db.finish_run(
                    run_id, "deferred_net", agent["apps"], 0, 0, "", 0, 0, 0.0,
                    int((time.perf_counter() - t0) * 1000), msg, [{"step": "net_gate", "net": net_snap}],
                )
                self.db.update_agent_runtime(agent_id, "waiting_net")
                return {"ok": True, "run_id": run_id, "status": "deferred_net", "summary": msg}

            dispatch = {
                "reserve": self._run_reserve,
                "chronos": self._run_chronos,
                "sleeve": self._run_sleeve,
                "hunter": self._run_hunter,
                "atlas": self._run_atlas,
            }
            fn = dispatch.get(agent_id)
            if not fn:
                raise ValueError(f"No worker implemented for agent '{agent_id}'")

            res = fn(agent, run_id, net_snap)
            elapsed = int((time.perf_counter() - t0) * 1000)
            self.db.finish_run(
                run_id,
                "completed",
                res.get("apps_read", agent["apps"]),
                res.get("items_scanned", 0),
                res.get("proposals_created", 0),
                res.get("model", ""),
                res.get("prompt_tokens", 0),
                res.get("completion_tokens", 0),
                res.get("est_cost_usd", 0.0),
                elapsed,
                res.get("summary", "Completed cleanly"),
                res.get("trace", []),
            )
            self.db.update_agent_runtime(agent_id, "sleeping", cursor=res.get("cursor"))
            return {
                "ok": True,
                "run_id": run_id,
                "agent_id": agent_id,
                "status": "completed",
                "summary": res.get("summary", ""),
                "proposals_created": res.get("proposals_created", 0),
                "items_scanned": res.get("items_scanned", 0),
                "tokens": res.get("prompt_tokens", 0) + res.get("completion_tokens", 0),
                "latency_ms": elapsed,
            }
        except Exception as exc:
            elapsed = int((time.perf_counter() - t0) * 1000)
            self.db.finish_run(
                run_id, "error", agent["apps"], 0, 0, "", 0, 0, 0.0,
                elapsed, f"Error: {exc}", [{"step": "exception", "detail": str(exc)}], str(exc),
            )
            self.db.update_agent_runtime(agent_id, "error")
            return {"ok": False, "run_id": run_id, "error": str(exc)}
        finally:
            lock.release()

    # =========================================================================
    # AGENT 1: RESERVE (Federal Reserve Reality, Receipts, Debtors & Creditors)
    # =========================================================================
    def _run_reserve(self, agent: Dict[str, Any], run_id: str, net_snap: Dict[str, Any]) -> Dict[str, Any]:
        trace: List[Dict[str, Any]] = []
        fin_records: List[Dict[str, Any]] = []
        existing_debtor_names = set()
        existing_creditor_names = set()
        scanned = 0
        created = 0
        pt = ct = 0
        cost = 0.0
        model_used = ""

        # 1. Read structured Zwanane financial baseline (0 tokens)
        zconn = _ro_conn(ZWANANE_DB)
        money_notes: List[Dict[str, Any]] = []
        if zconn:
            try:
                for r in zconn.execute("SELECT id, title, merchant, total_amount, currency, purchased_at, notes FROM receipts WHERE is_deleted = 0").fetchall():
                    scanned += 1
                    amt = float(r["total_amount"] or 0.0)
                    fin_records.append({
                        "id": f"zw_rec_{r['id']}",
                        "source_app": "zwanane_receipts",
                        "source_id": str(r["id"]),
                        "source_title": r["title"] or r["merchant"] or "Receipt",
                        "record_type": "receipt",
                        "counterparty": r["merchant"] or "",
                        "description": r["title"] or r["notes"] or "Receipt",
                        "amount": amt,
                        "currency": r["currency"] or "USD",
                        "event_date": _parse_iso_or_ms_date(r["purchased_at"]),
                        "synced_to_zwanane": 1,
                    })
                for r in zconn.execute("SELECT id, name, total_lent, date_lent, status, notes FROM debtors WHERE is_deleted = 0").fetchall():
                    scanned += 1
                    existing_debtor_names.add((r["name"] or "").strip().lower())
                    fin_records.append({
                        "id": f"zw_deb_{r['id']}",
                        "source_app": "zwanane_debtors",
                        "source_id": str(r["id"]),
                        "source_title": r["name"] or "Debtor",
                        "record_type": "debtor_owed_to_me",
                        "counterparty": r["name"] or "",
                        "description": f"{r['status'] or 'open'} — {r['notes'] or ''}".strip(" —"),
                        "amount": float(r["total_lent"] or 0.0),
                        "currency": "USD",
                        "event_date": _parse_iso_or_ms_date(r["date_lent"]),
                        "synced_to_zwanane": 1,
                    })
                for r in zconn.execute("SELECT id, creditor_name, total_borrowed, borrow_date, status, notes FROM debts WHERE is_deleted = 0").fetchall():
                    scanned += 1
                    existing_creditor_names.add((r["creditor_name"] or "").strip().lower())
                    fin_records.append({
                        "id": f"zw_crd_{r['id']}",
                        "source_app": "zwanane_debts",
                        "source_id": str(r["id"]),
                        "source_title": r["creditor_name"] or "Creditor",
                        "record_type": "creditor_i_owe",
                        "counterparty": r["creditor_name"] or "",
                        "description": f"{r['status'] or 'open'} — {r['notes'] or ''}".strip(" —"),
                        "amount": float(r["total_borrowed"] or 0.0),
                        "currency": "USD",
                        "event_date": _parse_iso_or_ms_date(r["borrow_date"]),
                        "synced_to_zwanane": 1,
                    })
                for r in zconn.execute("SELECT id, description, category, amount, date FROM season_expenses WHERE is_deleted = 0").fetchall():
                    scanned += 1
                    fin_records.append({
                        "id": f"zw_exp_{r['id']}",
                        "source_app": "zwanane_expenses",
                        "source_id": str(r["id"]),
                        "source_title": r["category"] or "Expense",
                        "record_type": "expense",
                        "counterparty": r["category"] or "",
                        "description": r["description"] or "",
                        "amount": float(r["amount"] or 0.0),
                        "currency": "USD",
                        "event_date": _parse_iso_or_ms_date(r["date"]),
                        "synced_to_zwanane": 1,
                    })
                for r in zconn.execute("SELECT id, title, amount, source, date FROM inflows WHERE is_deleted = 0").fetchall():
                    scanned += 1
                    fin_records.append({
                        "id": f"zw_inf_{r['id']}",
                        "source_app": "zwanane_inflows",
                        "source_id": str(r["id"]),
                        "source_title": r["title"] or "Inflow",
                        "record_type": "inflow",
                        "counterparty": r["source"] or "",
                        "description": r["title"] or "",
                        "amount": float(r["amount"] or 0.0),
                        "currency": "USD",
                        "event_date": _parse_iso_or_ms_date(r["date"]),
                        "synced_to_zwanane": 1,
                    })

                # Pre-filter Zwanane notes & tasks/quick-notes containing money signals (0 tokens)
                for r in zconn.execute("SELECT id, title, content, updated_at FROM notes WHERE is_deleted = 0 ORDER BY updated_at DESC LIMIT 80").fetchall():
                    scanned += 1
                    blob = f"{r['title'] or ''}\n{r['content'] or ''}"
                    if MONEY_SIGNAL_RE.search(blob):
                        money_notes.append({
                            "source_app": "zwanane_notes",
                            "source_id": str(r["id"]),
                            "title": r["title"] or "Zwanane Note",
                            "text": blob[:900],
                            "updated": _parse_iso_or_ms_date(r["updated_at"]),
                        })
                for r in zconn.execute("SELECT id, title, description, doc_content, updated_at FROM tasks WHERE is_deleted = 0 ORDER BY updated_at DESC LIMIT 120").fetchall():
                    scanned += 1
                    blob = f"{r['title'] or ''}\n{r['description'] or ''}\n{r['doc_content'] or ''}"
                    if MONEY_SIGNAL_RE.search(blob):
                        money_notes.append({
                            "source_app": "zwanane_tasks",
                            "source_id": str(r["id"]),
                            "title": r["title"] or "Zwanane List/Task",
                            "text": blob[:900],
                            "updated": _parse_iso_or_ms_date(r["updated_at"]),
                        })
            finally:
                zconn.close()

        # 2. Pre-filter Okum Notes containing money signals (0 tokens)
        oconn = _ro_conn(OKUM_DB)
        if oconn:
            try:
                for r in oconn.execute("SELECT id, title, category, content, updated_at FROM notes ORDER BY updated_at DESC LIMIT 120").fetchall():
                    scanned += 1
                    blob = f"{r['title'] or ''}\n{r['content'] or ''}"
                    if MONEY_SIGNAL_RE.search(blob):
                        money_notes.append({
                            "source_app": "okum_notes",
                            "source_id": str(r["id"]),
                            "title": r["title"] or "Okum Note",
                            "text": blob[:900],
                            "updated": _parse_iso_or_ms_date(r["updated_at"]),
                        })
            finally:
                oconn.close()

        trace.append({"step": "prefilter", "structured_records": len(fin_records), "money_notes_candidates": len(money_notes)})

        # Pick relaxed micro-batch of unexamined notes using cursor
        cursor = dict(agent.get("cursor") or {})
        seen_hashes = set(cursor.get("seen_hashes") or [])
        batch: List[Dict[str, Any]] = []
        for mn in money_notes:
            sig = hashlib.sha1(f"{mn['source_app']}:{mn['source_id']}:{mn['text'][:200]}".encode("utf-8", errors="ignore")).hexdigest()[:12]
            mn["sig"] = sig
            if sig not in seen_hashes:
                batch.append(mn)
            if len(batch) >= agent["batch_size"]:
                break

        extracted_items: List[Dict[str, Any]] = []
        if batch:
            budget_rem = self._remaining_budget(agent)
            if self.llm.configured and budget_rem >= 600:
                compact_in = [
                    {"ref": f"{b['source_app']}:{b['source_id']}", "title": b["title"], "date": b["updated"], "text": b["text"][:420]}
                    for b in batch
                ]
                llm_res = self.llm.complete_json(
                    model=agent["model"],
                    budget_remaining=budget_rem,
                    max_tokens=900,
                    system_prompt=(
                        "You are Reserve, a careful personal finance extractor. Given short note/list excerpts, "
                        "extract ONLY concrete monetary entries (real spending, groceries, money lent to a debtor, "
                        "money borrowed from a creditor, or income inflow). Ignore code snippets, abstract examples, "
                        "or prices in tutorials. Return JSON: "
                        '{"items":[{"ref":"...","record_type":"expense|inflow|debtor_owed_to_me|creditor_i_owe|grocery",'
                        '"counterparty":"person/store/category","description":"short clean label","amount":12.5,'
                        '"currency":"USD","event_date":"YYYY-MM-DD","confidence":0.85,"verify_note":"brief reason"}]}'
                    ),
                    user_prompt=json.dumps(compact_in, ensure_ascii=False),
                )
                pt += llm_res.get("prompt_tokens", 0)
                ct += llm_res.get("completion_tokens", 0)
                cost += llm_res.get("est_cost_usd", 0.0)
                model_used = llm_res.get("model", agent["model"])
                trace.append({"step": "groq_extract", "ok": llm_res.get("ok"), "tokens": pt + ct, "error": llm_res.get("error", "")})
                if llm_res.get("ok") and isinstance(llm_res.get("data"), dict):
                    raw_items = llm_res["data"].get("items") or []
                    if isinstance(raw_items, list):
                        extracted_items = [x for x in raw_items if isinstance(x, dict)]
                    for b in batch:
                        seen_hashes.add(b["sig"])
                    cursor["seen_hashes"] = list(seen_hashes)[-400:]
            else:
                # Deterministic offline regex fallback (0 tokens) — hardened against bash/code $1 false positives!
                code_note_re = re.compile(
                    r"\b(?:ssh|sudo|chmod|systemctl|apt\s+install|bash|awk\s|grep\s|curl\s|git\s|docker|iptables|#!/bin|def\s+\w+\(|import\s+\w+|function\s+\w+)\b",
                    re.IGNORECASE,
                )
                real_money_ctx_re = re.compile(
                    r"\b(?:paid|spent|bought|cost|price|owes?|owed|lent|borrow(?:ed)?|debt(?:or)?|creditor|receipt|grocer(?:y|ies)|rent|fee|salary|allowance|usd|dollars?|bucks|change|balance|bill|airtime|data|transport|fare|food|lunch|light|bulb)\b",
                    re.IGNORECASE,
                )
                for b in batch:
                    if code_note_re.search(b["text"]):
                        continue
                    if not real_money_ctx_re.search(b["text"]):
                        continue
                    for m in re.finditer(r"(?:USD\s*\$?|US\$|\$)\s*(\d+(?:\.\d{1,2})?)(?!\w)", b["text"], re.IGNORECASE):
                        amt = float(m.group(1))
                        if amt <= 0 or amt > 50000:
                            continue
                        low = b["text"].lower()
                        rtype = "debtor_owed_to_me" if ("owes" in low or "lent" in low) else (
                            "creditor_i_owe" if ("owe " in low or "borrowed" in low) else "expense"
                        )
                        extracted_items.append({
                            "ref": f"{b['source_app']}:{b['source_id']}",
                            "record_type": rtype,
                            "counterparty": b["title"][:40],
                            "description": b["title"][:80],
                            "amount": amt,
                            "currency": "USD",
                            "event_date": b["updated"],
                            "confidence": 0.68,
                            "verify_note": "Extracted offline via hardened regex — verify exact amount & category",
                        })
                        break
                for b in batch:
                    seen_hashes.add(b["sig"])
                cursor["seen_hashes"] = list(seen_hashes)[-400:]

        batch_by_ref = {f"{b['source_app']}:{b['source_id']}": b for b in batch}
        for idx, it in enumerate(extracted_items):
            amt = float(it.get("amount") or 0.0)
            if amt <= 0:
                continue
            ref = str(it.get("ref") or "")
            src_meta = batch_by_ref.get(ref, {"source_app": "okum_notes", "source_id": str(idx), "title": ref})
            rtype = str(it.get("record_type") or "expense")
            if rtype not in ("expense", "inflow", "debtor_owed_to_me", "creditor_i_owe", "grocery"):
                rtype = "expense"
            cp = str(it.get("counterparty") or "General").strip()
            desc = str(it.get("description") or src_meta["title"]).strip()
            cur = str(it.get("currency") or "USD").strip().upper()[:8]
            ev_date = _parse_iso_or_ms_date(it.get("event_date")) or src_meta.get("updated") or datetime.now().strftime("%Y-%m-%d")
            conf = float(it.get("confidence") or 0.78)
            vnote = str(it.get("verify_note") or "Extracted from freeform note — verify before syncing to Zwanane")

            fid = "mcr_fin_" + hashlib.sha1(f"{ref}:{rtype}:{cp}:{amt}".encode()).hexdigest()[:12]
            fin_records.append({
                "id": fid,
                "source_app": src_meta["source_app"],
                "source_id": src_meta["source_id"],
                "source_title": src_meta["title"],
                "record_type": "expense" if rtype == "grocery" else rtype,
                "counterparty": cp,
                "description": desc,
                "amount": amt,
                "currency": cur,
                "event_date": ev_date,
                "synced_to_zwanane": 0,
            })

            # Stage clean Tier 1 proposal for Zwanane Federal Reserve / Debtors / Debts
            action_map = {
                "debtor_owed_to_me": ("zwanane_add_debtor", "debtors"),
                "creditor_i_owe": ("zwanane_add_debt", "debts"),
                "grocery": ("zwanane_add_grocery", "grocery_items"),
                "inflow": ("zwanane_add_inflow", "inflows"),
                "expense": ("zwanane_add_expense", "season_expenses"),
            }
            act_type, tbl = action_map[rtype]
            if rtype == "debtor_owed_to_me" and cp.lower() in existing_debtor_names:
                vnote += " (Note: debtor name already exists in Zwanane — check for duplicate)"
                conf = min(conf, 0.72)
            if rtype == "creditor_i_owe" and cp.lower() in existing_creditor_names:
                vnote += " (Note: creditor already exists in Zwanane — check for duplicate)"
                conf = min(conf, 0.72)

            pid = self.db.create_proposal(
                dedup_key=f"reserve:{fid}",
                run_id=run_id,
                agent_id="reserve",
                target_app="zwanane",
                action_type=act_type,
                title=f"Log {cur} {amt:.2f} ({rtype.replace('_', ' ')}) — {cp}",
                summary=f"Found in {src_meta['source_app']} '{src_meta['title']}': {desc}",
                confidence=conf,
                verify_note=vnote,
                risk_level="medium" if rtype in ("debtor_owed_to_me", "creditor_i_owe") else "low",
                before={"zwanane_table": tbl, "status": "Only in freeform note/list"},
                after={"zwanane_table": tbl, "counterparty": cp, "description": desc, "amount": amt, "currency": cur, "date": ev_date},
                payload={"counterparty": cp, "description": desc, "amount": amt, "currency": cur, "date": ev_date, "source_note": src_meta["title"], "fin_id": fid},
            )
            if pid:
                created += 1

        self.db.upsert_finance_records(fin_records)
        summary = (
            f"Synced {len(fin_records)} spending/debt/receipt records into Federal Reserve view; "
            f"analyzed {len(batch)} note(s) and staged {created} new Zwanane proposal(s)."
        )
        return {
            "apps_read": ["zwanane", "okum"],
            "items_scanned": scanned,
            "proposals_created": created,
            "model": model_used,
            "prompt_tokens": pt,
            "completion_tokens": ct,
            "est_cost_usd": cost,
            "summary": summary,
            "trace": trace,
            "cursor": cursor,
        }

    # =========================================================================
    # AGENT 2: CHRONOS (Unified Calendar & Buried Event-Task Extractor)
    # =========================================================================
    def _run_chronos(self, agent: Dict[str, Any], run_id: str, net_snap: Dict[str, Any]) -> Dict[str, Any]:
        trace: List[Dict[str, Any]] = []
        cal_events: List[Dict[str, Any]] = []
        undated_candidates: List[Dict[str, Any]] = []
        scanned = 0
        created = 0
        pt = ct = 0
        cost = 0.0
        model_used = ""

        zconn = _ro_conn(ZWANANE_DB)
        if zconn:
            try:
                # 1. Timio Blocks (0 tokens)
                for r in zconn.execute("SELECT id, title, category, notes, start_time, status FROM timio_blocks WHERE is_deleted = 0").fetchall():
                    scanned += 1
                    d_str = _parse_iso_or_ms_date(r["start_time"])
                    if not d_str:
                        continue
                    t_str = ""
                    try:
                        st = int(r["start_time"])
                        if st > 10_000_000_000:
                            st //= 1000
                        t_str = datetime.fromtimestamp(st).strftime("%H:%M")
                    except Exception:
                        pass
                    cal_events.append({
                        "id": f"cal_timio_{r['id']}",
                        "source_app": "zwanane_timio",
                        "source_id": str(r["id"]),
                        "title": r["title"] or "Timio Block",
                        "event_date": d_str,
                        "event_time": t_str,
                        "kind": "timio",
                        "category": r["category"] or "Schedule",
                        "notes": r["notes"] or "",
                        "confidence": 1.0,
                    })

                # 2. Zwanane Tasks (explicit due_date vs buried dates in text!)
                for r in zconn.execute("SELECT id, title, description, doc_content, due_date, is_completed, priority FROM tasks WHERE is_deleted = 0").fetchall():
                    scanned += 1
                    d_str = _parse_iso_or_ms_date(r["due_date"])
                    if d_str:
                        cal_events.append({
                            "id": f"cal_task_{r['id']}",
                            "source_app": "zwanane_tasks",
                            "source_id": str(r["id"]),
                            "title": ("✓ " if r["is_completed"] else "") + (r["title"] or "Task"),
                            "event_date": d_str,
                            "event_time": "",
                            "kind": "deadline",
                            "category": f"Priority {r['priority'] or 0}",
                            "notes": (r["description"] or "")[:200],
                            "confidence": 1.0,
                        })
                    elif not r["is_completed"]:
                        blob = f"{r['title'] or ''} {r['description'] or ''} {(r['doc_content'] or '')[:300]}"
                        if DATE_SIGNAL_RE.search(blob):
                            undated_candidates.append({
                                "source_app": "zwanane_tasks",
                                "source_id": str(r["id"]),
                                "title": r["title"] or "Task",
                                "text": blob[:450],
                                "regex_dates": _extract_dates_regex(blob),
                            })

                # 3. Debtors & Debts Due Dates (0 tokens)
                for r in zconn.execute("SELECT id, name, total_lent, expected_due_date, status FROM debtors WHERE is_deleted = 0 AND status != 'paid'").fetchall():
                    d_str = _parse_iso_or_ms_date(r["expected_due_date"])
                    if d_str:
                        cal_events.append({
                            "id": f"cal_debtor_{r['id']}",
                            "source_app": "zwanane_debtors",
                            "source_id": str(r["id"]),
                            "title": f"Collect ${float(r['total_lent'] or 0):.2f} from {r['name']}",
                            "event_date": d_str,
                            "event_time": "",
                            "kind": "money_due",
                            "category": "Federal Reserve",
                            "notes": f"Status: {r['status']}",
                            "confidence": 1.0,
                        })
                for r in zconn.execute("SELECT id, creditor_name, total_borrowed, due_date, status FROM debts WHERE is_deleted = 0 AND status != 'paid'").fetchall():
                    d_str = _parse_iso_or_ms_date(r["due_date"])
                    if d_str:
                        cal_events.append({
                            "id": f"cal_debt_{r['id']}",
                            "source_app": "zwanane_debts",
                            "source_id": str(r["id"]),
                            "title": f"Repay ${float(r['total_borrowed'] or 0):.2f} to {r['creditor_name']}",
                            "event_date": d_str,
                            "event_time": "",
                            "kind": "money_due",
                            "category": "Federal Reserve",
                            "notes": f"Status: {r['status']}",
                            "confidence": 1.0,
                        })
            finally:
                zconn.close()

        # 4. Scan Okum Notes for dated events (0-token regex first)
        oconn = _ro_conn(OKUM_DB)
        if oconn:
            try:
                for r in oconn.execute("SELECT id, title, content, updated_at FROM notes ORDER BY updated_at DESC LIMIT 80").fetchall():
                    scanned += 1
                    blob = f"{r['title'] or ''}\n{(r['content'] or '')[:500]}"
                    rdates = _extract_dates_regex(blob)
                    if rdates:
                        cal_events.append({
                            "id": f"cal_okum_{r['id']}",
                            "source_app": "okum_notes",
                            "source_id": str(r["id"]),
                            "title": r["title"] or "Okum Event",
                            "event_date": rdates[0],
                            "event_time": "",
                            "kind": "note_event",
                            "category": "Okum Notes",
                            "notes": (r["content"] or "")[:180],
                            "confidence": 0.82,
                        })
            finally:
                oconn.close()

        # 5. Promote buried event-tasks in Zwanane that lack due_date (relaxed batch!)
        cursor = dict(agent.get("cursor") or {})
        checked_ids = set(cursor.get("checked_task_ids") or [])
        batch = [c for c in undated_candidates if c["source_id"] not in checked_ids][: agent["batch_size"]]
        trace.append({"step": "scan", "explicit_events": len(cal_events), "buried_task_candidates": len(batch)})

        if batch:
            extracted: List[Dict[str, Any]] = []
            budget_rem = self._remaining_budget(agent)
            if self.llm.configured and budget_rem >= 500:
                llm_res = self.llm.complete_json(
                    model=agent["model"],
                    budget_remaining=budget_rem,
                    max_tokens=750,
                    system_prompt=(
                        f"You are Chronos, a calendar event detector. Today is {datetime.now().strftime('%Y-%m-%d')}. "
                        "Given undated tasks, identify ONLY items that are genuinely dated events, exams, meetings, "
                        "or deadlines with an identifiable date. Return JSON: "
                        '{"events":[{"source_id":"...","event_title":"clean title","event_date":"YYYY-MM-DD",'
                        '"kind":"event|exam|meeting|deadline","confidence":0.85,"verify_note":"why"}]}'
                    ),
                    user_prompt=json.dumps([{"source_id": b["source_id"], "title": b["title"], "text": b["text"]} for b in batch]),
                )
                pt += llm_res.get("prompt_tokens", 0)
                ct += llm_res.get("completion_tokens", 0)
                cost += llm_res.get("est_cost_usd", 0.0)
                model_used = llm_res.get("model", agent["model"])
                trace.append({"step": "groq_extract", "ok": llm_res.get("ok"), "tokens": pt + ct, "error": llm_res.get("error", "")})
                if llm_res.get("ok") and isinstance(llm_res.get("data"), dict):
                    extracted = [x for x in (llm_res["data"].get("events") or []) if isinstance(x, dict)]
                    for b in batch:
                        checked_ids.add(b["source_id"])
                    cursor["checked_task_ids"] = list(checked_ids)[-500:]
            else:
                for b in batch:
                    if b["regex_dates"]:
                        extracted.append({
                            "source_id": b["source_id"],
                            "event_title": b["title"],
                            "event_date": b["regex_dates"][0],
                            "kind": "event",
                            "confidence": 0.78,
                            "verify_note": "Date found in task text via offline parser",
                        })
                for b in batch:
                    checked_ids.add(b["source_id"])
                cursor["checked_task_ids"] = list(checked_ids)[-500:]

            bmap = {b["source_id"]: b for b in batch}
            for ev in extracted:
                sid = str(ev.get("source_id") or "")
                edate = _parse_iso_or_ms_date(ev.get("event_date"))
                if not sid or not edate or sid not in bmap:
                    continue
                etitle = str(ev.get("event_title") or bmap[sid]["title"]).strip()
                cal_events.append({
                    "id": f"cal_ext_{sid}",
                    "source_app": "zwanane_tasks",
                    "source_id": sid,
                    "title": etitle,
                    "event_date": edate,
                    "event_time": "",
                    "kind": str(ev.get("kind") or "event"),
                    "category": "Detected Event",
                    "notes": bmap[sid]["text"][:160],
                    "confidence": float(ev.get("confidence") or 0.8),
                })
                pid = self.db.create_proposal(
                    dedup_key=f"chronos:task_due:{sid}:{edate}",
                    run_id=run_id,
                    agent_id="chronos",
                    target_app="zwanane",
                    action_type="zwanane_set_task_due_date",
                    title=f"Calendarize Task → {edate}: {etitle[:60]}",
                    summary=f"Task '{bmap[sid]['title']}' has no due_date in Zwanane but looks like a dated event ({edate}).",
                    confidence=float(ev.get("confidence") or 0.8),
                    verify_note=str(ev.get("verify_note") or "Verify date before writing due_date into Zwanane"),
                    risk_level="low",
                    before={"task_id": sid, "title": bmap[sid]["title"], "due_date": None},
                    after={"task_id": sid, "title": bmap[sid]["title"], "due_date": edate},
                    payload={"task_id": sid, "due_date": edate},
                )
                if pid:
                    created += 1

        saved_cal = self.db.upsert_calendar_events(cal_events)
        summary = f"Indexed {saved_cal} calendar events across Timio, tasks, debts & notes; staged {created} task-to-calendar promotion(s)."
        return {
            "apps_read": ["zwanane", "okum"],
            "items_scanned": scanned,
            "proposals_created": created,
            "model": model_used,
            "prompt_tokens": pt,
            "completion_tokens": ct,
            "est_cost_usd": cost,
            "summary": summary,
            "trace": trace,
            "cursor": cursor,
        }

    # =========================================================================
    # AGENT 3: SLEEVE (MSpot Cover Art Hunter + Category/Title Verifier)
    # =========================================================================
    def _run_sleeve(self, agent: Dict[str, Any], run_id: str, net_snap: Dict[str, Any]) -> Dict[str, Any]:
        trace: List[Dict[str, Any]] = []
        scanned = 0
        created = 0
        pt = ct = 0
        cost = 0.0
        model_used = ""

        mconn = _ro_conn(MSPOT_DB)
        if not mconn:
            return {"apps_read": ["mspot"], "items_scanned": 0, "proposals_created": 0, "summary": "MSpot database unavailable", "trace": trace}

        cursor = dict(agent.get("cursor") or {})
        tried_art_ids = set(cursor.get("tried_art_ids") or [])
        tried_cat_ids = set(cursor.get("tried_cat_ids") or [])
        cover_limit = max(1, min(8, int(agent["batch_size"])))  # Strictly small relaxed drip (default 5!)
        cat_limit = min(12, cover_limit * 2)

        missing_art_tracks: List[Dict[str, Any]] = []
        uncat_tracks: List[Dict[str, Any]] = []

        try:
            # 1. Identify tracks missing cover art via `.none` marker in mspot/cache/art/
            none_hashes = {p.stem for p in MSPOT_ART_CACHE.glob("*.none")} if MSPOT_ART_CACHE.is_dir() else set()
            all_rows = mconn.execute(
                "SELECT id, filepath, filename, title, artist, album, category, play_count FROM music_tracks ORDER BY play_count DESC, updated_at DESC"
            ).fetchall()
            for r in all_rows:
                scanned += 1
                tid = str(r["id"])
                fp = str(r["filepath"] or "")
                real_fp = os.path.realpath(fp) if fp and os.path.isfile(fp) else fp
                h = hashlib.md5(real_fp.encode("utf-8", errors="ignore")).hexdigest()
                if len(missing_art_tracks) < cover_limit and tid not in tried_art_ids:
                    has_jpg = (MSPOT_ART_CACHE / f"{h}.jpg").is_file() or (MSPOT_ART_CACHE / f"{h}.png").is_file()
                    if (h in none_hashes or not has_jpg) and fp and os.path.isfile(fp):
                        missing_art_tracks.append({
                            "id": tid,
                            "filepath": real_fp,
                            "art_hash": h,
                            "title": r["title"] or r["filename"] or "",
                            "artist": r["artist"] or "",
                            "album": r["album"] or "",
                        })
                cat_low = (r["category"] or "other").strip().lower()
                is_messy = bool(YT_ID_RE.search(r["title"] or "") or JUNK_TITLE_RE.search(r["title"] or ""))
                if len(uncat_tracks) < cat_limit and tid not in tried_cat_ids and (cat_low == "other" or is_messy):
                    uncat_tracks.append({
                        "id": tid,
                        "title": r["title"] or r["filename"] or "",
                        "artist": r["artist"] or "",
                        "album": r["album"] or "",
                        "category": cat_low,
                    })
                if len(missing_art_tracks) >= cover_limit and len(uncat_tracks) >= cat_limit:
                    break
        finally:
            mconn.close()

        trace.append({"step": "discover_batch", "missing_art_picked": len(missing_art_tracks), "cat_cleanup_picked": len(uncat_tracks)})

        # 2. Part A: Patient Cover Art Hunt (0 LLM tokens — Deezer/iTunes public API + similarity verifier!)
        art_found = 0
        for tr in missing_art_tracks:
            tried_art_ids.add(tr["id"])
            clean_t = _clean_song_title(tr["title"], strip_feat=True)
            clean_a = _clean_song_title(tr["artist"], strip_feat=True)
            if clean_a.lower() in ("unknown", "unknown artist", "local music", "downloads", "various artists"):
                clean_a = ""
            # Primary artist before commas/ampersands often matches Deezer cleaner on collab tracks
            primary_a = re.split(r"[,&/]", clean_a)[0].strip() if clean_a else ""
            query = f"{primary_a} {clean_t}".strip()
            if len(query) < 3:
                continue

            best = None
            # Try Deezer first (great African/Zim/Amapiano & global cover coverage), then iTunes fallback
            dz = _http_json(f"https://api.deezer.com/search?limit=3&q={urllib.parse.quote(query)}", timeout=8.0)
            if isinstance(dz, dict) and isinstance(dz.get("data"), list):
                for item in dz["data"]:
                    cand_t = str(item.get("title") or "")
                    cand_a = str((item.get("artist") or {}).get("name") or "")
                    art_url = str((item.get("album") or {}).get("cover_big") or (item.get("album") or {}).get("cover_medium") or "")
                    if not art_url:
                        continue
                    score = max(_sim(clean_t, _clean_song_title(cand_t, strip_feat=True)), _sim(query, f"{cand_a} {cand_t}"))
                    if best is None or score > best["score"]:
                        best = {"source": "Deezer", "title": cand_t, "artist": cand_a, "album": (item.get("album") or {}).get("title", ""), "art_url": art_url, "score": score}

            if best is None or best["score"] < 0.62:
                it = _http_json(f"https://itunes.apple.com/search?media=music&limit=3&term={urllib.parse.quote(query)}", timeout=8.0)
                if isinstance(it, dict) and isinstance(it.get("results"), list):
                    for item in it["results"]:
                        cand_t = str(item.get("trackName") or "")
                        cand_a = str(item.get("artistName") or "")
                        art_url = str(item.get("artworkUrl100") or "").replace("100x100bb", "500x500bb")
                        if not art_url:
                            continue
                        score = max(_sim(clean_t, _clean_song_title(cand_t, strip_feat=True)), _sim(query, f"{cand_a} {cand_t}"))
                        if best is None or score > best["score"]:
                            best = {"source": "iTunes", "title": cand_t, "artist": cand_a, "album": item.get("collectionName", ""), "art_url": art_url, "score": score}

            time.sleep(0.35)  # Polite pacing!
            if not best or best["score"] < 0.48:
                continue

            img_bytes = _http_bytes(best["art_url"], timeout=10.0)
            if not img_bytes or len(img_bytes) < 1500:
                continue

            prev_name = f"sleeve_{tr['art_hash']}.jpg"
            prev_path = PREVIEW_DIR / prev_name
            try:
                with Image.open(io.BytesIO(img_bytes)) as im:
                    im.convert("RGB").save(prev_path, format="JPEG", quality=88, optimize=True)
            except Exception:
                continue

            conf = round(min(0.98, best["score"]), 2)
            vnote = (
                f"Matched via {best['source']}: \"{best['artist']} — {best['title']}\" ({int(conf*100)}% title similarity)."
                + (" Verify carefully before approving!" if conf < 0.72 else " High-confidence cover match.")
            )
            pid = self.db.create_proposal(
                dedup_key=f"sleeve:art:{tr['art_hash']}",
                run_id=run_id,
                agent_id="sleeve",
                target_app="mspot",
                action_type="mspot_set_cover_art",
                title=f"Cover Art → {clean_t[:54]}",
                summary=f"Replace generic vinyl sleeve with {best['source']} artwork ({best['artist']} — {best['album'] or best['title']}).",
                confidence=conf,
                verify_note=vnote,
                risk_level="low",
                preview_image=f"/api/preview?file={prev_name}",
                before={"track_id": tr["id"], "title": tr["title"], "artist": tr["artist"], "cover": "Missing (generic vinyl SVG)"},
                after={"track_id": tr["id"], "cover_source": best["source"], "matched_artist": best["artist"], "matched_title": best["title"]},
                payload={"track_id": tr["id"], "art_hash": tr["art_hash"], "preview_file": prev_name},
            )
            if pid:
                created += 1
                art_found += 1

        # 3. Part B: Patient Genre & Messy Title Verification (1 tiny Groq batch call!)
        cat_proposed = 0
        if uncat_tracks:
            budget_rem = self._remaining_budget(agent)
            if self.llm.configured and budget_rem >= 500:
                llm_res = self.llm.complete_json(
                    model=agent["model"],
                    budget_remaining=budget_rem,
                    max_tokens=850,
                    system_prompt=(
                        "You are Sleeve, a careful African & global music librarian for MSpot (Zimbabwe user: knows Amapiano, "
                        "Zimdancehall/Traditional Zimbabwe, Sungura, Afrobeats, Gospel, HipHop, Pop, Trap, Country, RnB). "
                        f"Allowed categories ONLY: {MSPOT_VALID_CATEGORIES}. "
                        "For each track, suggest clean_title (strip YouTube [IDs] and junk tags), clean_artist if obvious, "
                        "and best category. Only include tracks where you have a real improvement (category != 'other' OR messy title fixed). "
                        'Return JSON: {"updates":[{"id":"...","clean_title":"...","clean_artist":"...","category":"...","confidence":0.85,"verify_note":"short reason"}]}'
                    ),
                    user_prompt=json.dumps(uncat_tracks, ensure_ascii=False),
                )
                pt += llm_res.get("prompt_tokens", 0)
                ct += llm_res.get("completion_tokens", 0)
                cost += llm_res.get("est_cost_usd", 0.0)
                model_used = llm_res.get("model", agent["model"])
                trace.append({"step": "groq_categorize", "ok": llm_res.get("ok"), "tokens": pt + ct, "error": llm_res.get("error", "")})
                if llm_res.get("ok") and isinstance(llm_res.get("data"), dict):
                    for tr in uncat_tracks:
                        tried_cat_ids.add(tr["id"])
                    tmap = {t["id"]: t for t in uncat_tracks}
                    for upd in (llm_res["data"].get("updates") or []):
                        if not isinstance(upd, dict):
                            continue
                        tid = str(upd.get("id") or "")
                        if tid not in tmap:
                            continue
                        orig = tmap[tid]
                        new_cat = str(upd.get("category") or orig["category"]).strip().lower()
                        if new_cat not in MSPOT_VALID_CATEGORIES:
                            new_cat = orig["category"]
                        new_title = str(upd.get("clean_title") or orig["title"]).strip()
                        new_artist = str(upd.get("clean_artist") or orig["artist"]).strip()
                        if new_cat == orig["category"] and new_title == orig["title"] and new_artist == orig["artist"]:
                            continue
                        pid = self.db.create_proposal(
                            dedup_key=f"sleeve:meta:{tid}:{new_cat}:{hashlib.md5(new_title.encode()).hexdigest()[:6]}",
                            run_id=run_id,
                            agent_id="sleeve",
                            target_app="mspot",
                            action_type="mspot_update_track_meta",
                            title=f"Tag/Clean → {new_title[:48]} ({new_cat})",
                            summary=f"Category: {orig['category']} → {new_cat}" + (f" • Title cleaned" if new_title != orig["title"] else ""),
                            confidence=float(upd.get("confidence") or 0.8),
                            verify_note=str(upd.get("verify_note") or "Audio file untouched — SQLite metadata only"),
                            risk_level="low",
                            before={"id": tid, "title": orig["title"], "artist": orig["artist"], "category": orig["category"]},
                            after={"id": tid, "title": new_title, "artist": new_artist, "category": new_cat},
                            payload={"track_id": tid, "title": new_title, "artist": new_artist, "category": new_cat},
                        )
                        if pid:
                            created += 1
                            cat_proposed += 1

        cursor["tried_art_ids"] = list(tried_art_ids)[-1200:]
        cursor["tried_cat_ids"] = list(tried_cat_ids)[-1500:]
        trace.append({"step": "results", "art_proposed": art_found, "cat_proposed": cat_proposed})
        summary = f"Patient MSpot drip: staged {art_found} verified cover art(s) and {cat_proposed} category/title fix(es)."
        return {
            "apps_read": ["mspot"],
            "items_scanned": scanned,
            "proposals_created": created,
            "model": model_used,
            "prompt_tokens": pt,
            "completion_tokens": ct,
            "est_cost_usd": cost,
            "summary": summary,
            "trace": trace,
            "cursor": cursor,
        }

    # =========================================================================
    # AGENT 4: HUNTER (Unified MSpot + MFlix Wishlist & Kiri Resolver)
    # =========================================================================
    def _run_hunter(self, agent: Dict[str, Any], run_id: str, net_snap: Dict[str, Any]) -> Dict[str, Any]:
        trace: List[Dict[str, Any]] = []
        scanned = 0
        created = 0
        net_tier = net_snap.get("tier", "offline")

        # 1. Inventory local MSpot titles, MFlix titles & Downloads/Kiri filenames (0 tokens)
        mspot_titles: List[str] = []
        mc = _ro_conn(MSPOT_DB)
        if mc:
            try:
                mspot_titles = [f"{r['artist'] or ''} {r['title'] or ''} {r['filename'] or ''}".lower() for r in mc.execute("SELECT artist, title, filename FROM music_tracks").fetchall()]
            finally:
                mc.close()

        mflix_titles: List[str] = []
        fc = _ro_conn(MFLIX_DB)
        mflix_wishes: List[Dict[str, Any]] = []
        if fc:
            try:
                mflix_titles = [f"{r['title'] or ''} {r['series_name'] or ''}".lower() for r in fc.execute("SELECT title, series_name FROM movies").fetchall()]
                mflix_wishes = [dict(r) for r in fc.execute("SELECT * FROM wishlist WHERE status != 'available' ORDER BY added_at DESC").fetchall()]
            finally:
                fc.close()

        disk_files: List[str] = []
        for d in DOWNLOADS_SCAN_DIRS:
            if d.is_dir():
                for p in d.iterdir():
                    if p.is_file() and not p.name.endswith(".aria2"):
                        disk_files.append(p.name.lower())

        # 2. Check MSpot Wishlist (`mspot_qlinker.music_wishlist`)
        mspot_wishes: List[Dict[str, Any]] = []
        qc = _ro_conn(MSPOT_QLINKER_DB)
        if qc:
            try:
                mspot_wishes = [dict(r) for r in qc.execute("SELECT * FROM music_wishlist WHERE status != 'resolved' ORDER BY requested_count DESC, updated_at DESC").fetchall()]
            finally:
                qc.close()

        trace.append({"step": "load_wishlists", "mspot_open": len(mspot_wishes), "mflix_open": len(mflix_wishes), "net_tier": net_tier})

        # Load Kiri engines lazily if present
        kiri_music = None
        kiri_anime = None
        if KIRI_ROOT.is_dir():
            if str(KIRI_ROOT) not in sys.path:
                sys.path.insert(0, str(KIRI_ROOT))
            try:
                from engines import mspot_engine as kiri_music  # type: ignore
            except Exception as e:
                trace.append({"step": "kiri_music_import_warn", "err": str(e)})
            try:
                from engines import anime_engine as kiri_anime  # type: ignore
            except Exception as e:
                trace.append({"step": "kiri_anime_import_warn", "err": str(e)})

        # Process relaxed micro-batch of MSpot wishlist items
        resolved_local = 0
        kiri_staged = 0
        for w in mspot_wishes[: max(2, agent["batch_size"])]:
            scanned += 1
            q = (w.get("query_text") or f"{w.get('artist_hint', '')} {w.get('title_hint', '')}").strip()
            if not q:
                continue
            q_low = re.sub(r"[^a-z0-9]+", " ", q.lower()).strip()
            tokens = [t for t in q_low.split() if len(t) >= 3]

            # Already in MSpot library or already downloaded in ~/Downloads/Kiri/Music?
            already = next((mt for mt in mspot_titles if tokens and all(tok in mt for tok in tokens[:3])), None)
            if not already:
                already = next((df for df in disk_files if tokens and all(tok in df for tok in tokens[:3])), None)
            if already:
                pid = self.db.create_proposal(
                    dedup_key=f"hunter:mspot_already:{w['id']}",
                    run_id=run_id,
                    agent_id="hunter",
                    target_app="mspot",
                    action_type="mspot_wishlist_resolve",
                    title=f"Already Owned! Resolve MSpot Wish: {q[:52]}",
                    summary=f"Found matching track already in MSpot library ({already[:70]}).",
                    confidence=0.92,
                    verify_note="Verified locally in mspot.db (0 network, 0 tokens).",
                    risk_level="low",
                    before={"wishlist_id": w["id"], "query": q, "status": w.get("status", "pending")},
                    after={"wishlist_id": w["id"], "status": "resolved"},
                    payload={"wishlist_id": w["id"], "status": "resolved"},
                )
                if pid:
                    created += 1
                    resolved_local += 1
                continue

            # Resolve candidate via Kiri's Deezer/iTunes curator when network >= normal
            if net_tier in ("normal", "fast") and kiri_music is not None and kiri_staged < 2:
                try:
                    cands = kiri_music.resolve_candidate_tracks(q, hide_clones=True, max_results=3) or []
                    if cands:
                        top = cands[0]
                        cand_title = str(top.get("track_title") or top.get("title") or q).strip()
                        cand_artist = str(top.get("artist_name") or top.get("artist") or "").strip()
                        dur_s = top.get("duration_str") or top.get("duration_seconds") or top.get("duration") or "?"
                        label = f"{cand_artist} — {cand_title}" if cand_artist else cand_title
                        sim_score = max(_sim(q, f"{cand_artist} {cand_title}"), _sim(q, cand_title))
                        prev_url = ""
                        art_u = str(top.get("artwork_url") or top.get("cover") or top.get("cover_url") or top.get("artwork") or "")
                        if art_u:
                            ab = _http_bytes(art_u, timeout=8.0)
                            if ab and len(ab) > 1200:
                                pname = f"hunter_song_{w['id']}.jpg"
                                try:
                                    with Image.open(io.BytesIO(ab)) as im:
                                        im.convert("RGB").save(PREVIEW_DIR / pname, format="JPEG", quality=86)
                                    prev_url = f"/api/preview?file={pname}"
                                except Exception:
                                    pass
                        pid = self.db.create_proposal(
                            dedup_key=f"hunter:kiri_song:{w['id']}:{hashlib.md5((cand_artist+cand_title).encode()).hexdigest()[:6]}",
                            run_id=run_id,
                            agent_id="hunter",
                            target_app="kiri",
                            action_type="kiri_harvest_song",
                            title=f"Kiri Song Match → {label}"[:78],
                            summary=f"Wishlist query '{q}' matched via Kiri Curator ({dur_s}s). Approve to harvest into MSpot.",
                            confidence=round(min(0.97, max(0.55, sim_score)), 2),
                            verify_note=(
                                f"Title match {int(sim_score*100)}% via Kiri MSpot Engine. "
                                + ("Check spelling/artist closely!" if sim_score < 0.72 else "Verified match — saves to ~/Downloads/Kiri/Music & syncs MSpot.")
                            ),
                            risk_level="low",
                            preview_image=prev_url,
                            before={"wishlist_id": w["id"], "query": q, "status": "unresolved"},
                            after={"download_to": "~/Downloads/Kiri/Music", "artist": cand_artist, "title": cand_title, "wishlist_status": "resolved"},
                            payload={"wishlist_id": w["id"], "track": top},
                        )
                        if pid:
                            created += 1
                            kiri_staged += 1
                except Exception as e:
                    trace.append({"step": "kiri_song_err", "query": q, "err": str(e)})

        # 3. Check MFlix Wishlist (strictly gate heavy Kiri anime resolution on 'fast' network!)
        anime_deferred = 0
        for mw in mflix_wishes[: max(2, agent["batch_size"])]:
            scanned += 1
            title = str(mw.get("title") or "").strip()
            if not title:
                continue
            tokens = [t for t in re.sub(r"[^a-z0-9]+", " ", title.lower()).split() if len(t) >= 3]
            found_mflix = next((mt for mt in mflix_titles if tokens and all(tok in mt for tok in tokens[:3])), None)
            found_disk = next((df for df in disk_files if tokens and all(tok in df for tok in tokens[:3])), None)
            if found_mflix or found_disk:
                pid = self.db.create_proposal(
                    dedup_key=f"hunter:mflix_owned:{mw['id']}",
                    run_id=run_id,
                    agent_id="hunter",
                    target_app="mflix",
                    action_type="mflix_wishlist_resolve",
                    title=f"Already On Disk! Mark MFlix Wish Available: {title[:48]}",
                    summary=f"Matched locally: {(found_mflix or found_disk or '')[:80]}",
                    confidence=0.92,
                    verify_note="Verified locally in MFlix / Downloads.",
                    risk_level="low",
                    before={"wishlist_id": mw["id"], "title": title, "status": mw.get("status", "wanted")},
                    after={"wishlist_id": mw["id"], "status": "available"},
                    payload={"wishlist_id": mw["id"], "status": "available"},
                )
                if pid:
                    created += 1
                continue

            # If it's an anime item, check title via Kiri spell guard; ONLY propose heavy resolve on 'fast' internet!
            if (mw.get("type") or "").lower() == "anime":
                if net_tier != "fast":
                    anime_deferred += 1
                    continue
                if kiri_anime is not None:
                    try:
                        chk = kiri_anime.spell_check_title(title) if hasattr(kiri_anime, "spell_check_title") else {"corrected": title}
                        verified_title = str((chk or {}).get("corrected") or title)
                        pid = self.db.create_proposal(
                            dedup_key=f"hunter:kiri_anime:{mw['id']}:{verified_title.lower()}",
                            run_id=run_id,
                            agent_id="hunter",
                            target_app="kiri",
                            action_type="kiri_resolve_anime",
                            title=f"Fast Window Ready! Kiri Anime → {verified_title[:52]}",
                            summary=f"Fast network detected ({net_snap.get('mbps')} Mbps). Ready to resolve & verify '{verified_title}' via Kiri Anime Engine.",
                            confidence=0.88 if verified_title.lower() == title.lower() else 0.78,
                            verify_note=f"Title Guard checked: '{title}' → '{verified_title}'. Runs 1 item gently via Kiri.",
                            risk_level="medium",
                            before={"wishlist_id": mw["id"], "title": title, "status": mw.get("status", "wanted")},
                            after={"verified_title": verified_title, "engine": "Kiri Anime Tri-Agent", "dest": "~/Downloads/Kiri/Anime"},
                            payload={"wishlist_id": mw["id"], "query": verified_title},
                        )
                        if pid:
                            created += 1
                    except Exception as e:
                        trace.append({"step": "kiri_anime_err", "title": title, "err": str(e)})

        summary = (
            f"Checked {len(mspot_wishes)} MSpot + {len(mflix_wishes)} MFlix wishes: "
            f"{resolved_local} already owned, {kiri_staged} Kiri song match(es) staged"
            + (f", {anime_deferred} anime item(s) patiently waiting for Fast network window." if anime_deferred else ".")
        )
        return {
            "apps_read": ["mspot", "mflix", "kiri"],
            "items_scanned": scanned,
            "proposals_created": created,
            "model": "",
            "prompt_tokens": 0,
            "completion_tokens": 0,
            "est_cost_usd": 0.0,
            "summary": summary,
            "trace": trace,
        }

    # =========================================================================
    # AGENT 5: ATLAS (Cannai's mRead Educational Diagram Hunter -> NServer Bucket)
    # =========================================================================
    def _run_atlas(self, agent: Dict[str, Any], run_id: str, net_snap: Dict[str, Any]) -> Dict[str, Any]:
        trace: List[Dict[str, Any]] = []
        scanned = 0
        created = 0

        # 1. Inspect mRead courses + existing NServer bucket counts per course
        courses: List[Dict[str, Any]] = []
        sum_file = MREAD_DATA_DIR / "summary.json"
        if sum_file.is_file():
            try:
                sdata = json.loads(sum_file.read_text(encoding="utf-8", errors="ignore"))
                raw_c = sdata.get("courses") or []
                if isinstance(raw_c, list):
                    courses = [c for c in raw_c if isinstance(c, dict)]
                elif isinstance(raw_c, dict):
                    courses = [{"name": k, **(v if isinstance(v, dict) else {"count": v})} for k, v in raw_c.items()]
            except Exception:
                pass

        # Curated CS/NUST study topics mapped to reliable English Wikipedia REST media-list pages (0 search throttle!)
        study_topics = [
            ("Data Communications", "OSI Model 7 Layers Networking", "OSI_model", "osi,networking,tcp,layers"),
            ("Data Communications", "TCP Three-Way Handshake & State Machine", "Transmission_Control_Protocol", "tcp,handshake,networking,protocol"),
            ("Data Communications", "IPv4 Packet & Subnetting Architecture", "IPv4", "ipv4,subnet,routing,network"),
            ("Artificial Intelligence", "Artificial Neural Network Layers", "Neural_network_(machine_learning)", "ai,neural,network,deep learning"),
            ("Artificial Intelligence", "Breadth-First & Tree Search", "Breadth-first_search", "ai,bfs,dfs,search,graph"),
            ("Operating Systems", "Process State Transition Diagram", "Process_state", "os,process,states,scheduling"),
            ("Database Systems", "Entity Relationship & SQL Architecture", "Entity%E2%80%93relationship_model", "database,erd,sql,normalization"),
            ("Object Oriented", "UML Class Diagram Relationships", "Class_diagram", "oop,uml,class,inheritance"),
            ("Computer Architecture", "Von Neumann CPU Architecture", "Von_Neumann_architecture", "cpu,architecture,alu,memory"),
            ("SCS 2211", "Software Development Lifecycle (SDLC)", "Systems_development_life_cycle", "sdlc,software,project,management"),
            ("SCS 2210", "Android / Mobile Application Architecture", "Android_(operating_system)", "mobile,android,flutter,architecture"),
            ("Web Development", "HTTP Client-Server & REST Architecture", "HTTP", "http,rest,web,api"),
        ]

        existing_counts: Dict[str, int] = {}
        existing_urls = set()
        bconn = _ro_conn(NSERVER_BUCKET_DB)
        if bconn:
            try:
                for r in bconn.execute("SELECT course_code, source_url FROM bucket_assets WHERE deleted_at IS NULL").fetchall():
                    cc = (r["course_code"] or "").strip().lower()
                    existing_counts[cc] = existing_counts.get(cc, 0) + 1
                    if r["source_url"]:
                        existing_urls.add(r["source_url"])
            finally:
                bconn.close()

        cursor = dict(agent.get("cursor") or {})
        topic_idx = int(cursor.get("topic_idx") or 0)
        limit = max(1, min(6, int(agent["batch_size"])))  # Tiny relaxed batch (default 4 diagrams!)
        trace.append({"step": "bucket_audit", "mread_courses": len(courses), "existing_bucket_courses": existing_counts})

        picked = 0
        for offset in range(len(study_topics)):
            if picked >= limit:
                break
            idx = (topic_idx + offset) % len(study_topics)
            course_code, topic_title, wiki_slug, tags = study_topics[idx]
            scanned += 1

            # Query English Wikipedia REST media-list (crisp educational SVG/PNG diagrams, 0 LLM tokens, no search throttle!)
            wm_url = f"https://en.wikipedia.org/api/rest_v1/page/media-list/{wiki_slug}"
            data = _http_json(wm_url, timeout=10.0)
            items = (data or {}).get("items") or []
            best_img = None
            for it in items:
                if it.get("type") != "image":
                    continue
                title_f = str(it.get("title") or "")
                low_t = title_f.lower()
                # Skip tiny wiki icons, logos, flags, portraits
                if any(bad in low_t for bad in ("icon", "logo", "flag_", "commons-logo", "wiki", "question_book", "ambox", "edit-clear")):
                    continue
                srcset = it.get("srcset") or []
                src = str((srcset[-1] if srcset else {}).get("src") or "")
                if not src:
                    continue
                if src.startswith("//"):
                    src = "https:" + src
                if src in existing_urls:
                    continue
                best_img = {"title": title_f or topic_title, "url": src}
                # Prefer SVG/PNG technical diagrams over photos
                if any(ext in low_t for ext in (".svg", ".png")):
                    break

            time.sleep(0.35)
            if not best_img:
                continue

            raw = _http_bytes(best_img["url"], timeout=12.0)
            if not raw or len(raw) < 2000:
                continue

            slug = hashlib.sha1(best_img["url"].encode()).hexdigest()[:10]
            prev_name = f"atlas_{slug}.png"
            prev_path = PREVIEW_DIR / prev_name
            try:
                with Image.open(io.BytesIO(raw)) as im:
                    if im.width < 220 or im.height < 140:
                        continue
                    # Composite transparent educational SVG/PNG diagrams onto crisp white paper
                    # so black diagram lines/labels stay 100% legible in both MCR Core & mRead dark UI!
                    if im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info):
                        rgba = im.convert("RGBA")
                        canvas = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
                        canvas.alpha_composite(rgba)
                        out_img = canvas.convert("RGB")
                    else:
                        out_img = im.convert("RGB")
                    out_img.save(prev_path, format="PNG", optimize=True)
                    w_out, h_out = out_img.size
            except Exception:
                continue

            pid = self.db.create_proposal(
                dedup_key=f"atlas:wm:{slug}",
                run_id=run_id,
                agent_id="atlas",
                target_app="nserver",
                action_type="nserver_add_diagram",
                title=f"mRead Diagram ({course_code}) → {topic_title}",
                summary=f"Open educational diagram ({w_out}×{h_out}px) from Wikimedia Commons for Cannai's mRead StudyVault bucket.",
                confidence=0.88,
                verify_note=f"Source: {best_img['title']} — check diagram clarity before filing into StudyVault/mread_media.",
                risk_level="low",
                preview_image=f"/api/preview?file={prev_name}",
                before={"bucket": "mread_diagrams", "course": course_code, "current_count": existing_counts.get(course_code.lower(), 0)},
                after={"bucket": "mread_diagrams", "course": course_code, "title": topic_title, "tags": tags},
                payload={
                    "course_code": course_code,
                    "title": topic_title,
                    "tags": tags,
                    "preview_file": prev_name,
                    "source_url": best_img["url"],
                },
            )
            if pid:
                created += 1
                picked += 1

        cursor["topic_idx"] = (topic_idx + limit) % len(study_topics)
        summary = f"Patient diagram hunt: fetched & verified {created} clean educational diagram(s) for Cannai's mRead bucket."
        return {
            "apps_read": ["mread", "nserver"],
            "items_scanned": scanned,
            "proposals_created": created,
            "model": "",
            "prompt_tokens": 0,
            "completion_tokens": 0,
            "est_cost_usd": 0.0,
            "summary": summary,
            "trace": trace,
            "cursor": cursor,
        }

    # =========================================================================
    # AUTHORIZED WRITE-BACK EXECUTOR + 1-CLICK ROLLBACK ENGINE
    # =========================================================================
    def approve_and_execute(self, prop_id: str, note: str = "") -> Dict[str, Any]:
        prop = self.db.get_proposal(prop_id)
        if not prop:
            return {"ok": False, "error": "Proposal not found"}
        if prop["status"] not in ("pending", "rejected"):
            return {"ok": False, "error": f"Proposal already '{prop['status']}'"}

        act = prop["action_type"]
        payload = prop["payload"]
        rollback: Dict[str, Any] = {}

        try:
            # --- ZWANANE WRITE-BACKS ---
            if act == "zwanane_add_debtor":
                conn = _rw_conn(ZWANANE_DB)
                try:
                    rid = f"mcr_deb_{uuid.uuid4().hex[:10]}"
                    now_ms = int(time.time() * 1000)
                    conn.execute(
                        """
                        INSERT INTO debtors (id, name, phone, total_lent, date_lent, expected_due_date, notes, status, created_at, updated_at, is_deleted)
                        VALUES (?, ?, '', ?, ?, '', ?, 'pending', ?, ?, 0)
                        """,
                        (rid, payload["counterparty"], float(payload["amount"]), payload.get("date", ""), f"[MCR Reserve] {payload.get('description', '')}", now_ms, now_ms),
                    )
                    conn.commit()
                    rollback = {"type": "sqlite_delete", "db": str(ZWANANE_DB), "table": "debtors", "id": rid}
                finally:
                    conn.close()

            elif act == "zwanane_add_debt":
                conn = _rw_conn(ZWANANE_DB)
                try:
                    rid = f"mcr_crd_{uuid.uuid4().hex[:10]}"
                    now_ms = int(time.time() * 1000)
                    conn.execute(
                        """
                        INSERT INTO debts (id, creditor_name, total_borrowed, borrow_date, due_date, priority, notes, status, created_at, updated_at, is_deleted)
                        VALUES (?, ?, ?, ?, '', 1, ?, 'pending', ?, ?, 0)
                        """,
                        (rid, payload["counterparty"], float(payload["amount"]), payload.get("date", ""), f"[MCR Reserve] {payload.get('description', '')}", now_ms, now_ms),
                    )
                    conn.commit()
                    rollback = {"type": "sqlite_delete", "db": str(ZWANANE_DB), "table": "debts", "id": rid}
                finally:
                    conn.close()

            elif act == "zwanane_add_expense":
                conn = _rw_conn(ZWANANE_DB)
                try:
                    rid = f"mcr_exp_{uuid.uuid4().hex[:10]}"
                    now_ms = int(time.time() * 1000)
                    row = conn.execute("SELECT id FROM income_seasons WHERE is_deleted = 0 ORDER BY is_active DESC, created_at DESC LIMIT 1").fetchone()
                    season_id = str(row["id"]) if row else "default"
                    conn.execute(
                        """
                        INSERT INTO season_expenses (id, season_id, category, amount, description, date, created_at, updated_at, is_deleted)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0)
                        """,
                        (rid, season_id, payload.get("counterparty", "General"), float(payload["amount"]), f"[MCR] {payload.get('description', '')}", payload.get("date", ""), now_ms, now_ms),
                    )
                    conn.commit()
                    rollback = {"type": "sqlite_delete", "db": str(ZWANANE_DB), "table": "season_expenses", "id": rid}
                finally:
                    conn.close()

            elif act == "zwanane_add_inflow":
                conn = _rw_conn(ZWANANE_DB)
                try:
                    rid = f"mcr_inf_{uuid.uuid4().hex[:10]}"
                    now_ms = int(time.time() * 1000)
                    conn.execute(
                        """
                        INSERT INTO inflows (id, title, amount, category, source, payment_method, notes, date, created_at, updated_at, is_deleted)
                        VALUES (?, ?, ?, 'General', ?, 'Cash', ?, ?, ?, ?, 0)
                        """,
                        (rid, payload.get("description", "Inflow"), float(payload["amount"]), payload.get("counterparty", "Note"), f"[MCR Reserve] from {payload.get('source_note', '')}", payload.get("date", ""), now_ms, now_ms),
                    )
                    conn.commit()
                    rollback = {"type": "sqlite_delete", "db": str(ZWANANE_DB), "table": "inflows", "id": rid}
                finally:
                    conn.close()

            elif act == "zwanane_add_grocery":
                conn = _rw_conn(ZWANANE_DB)
                try:
                    rid = f"mcr_grc_{uuid.uuid4().hex[:10]}"
                    now_ms = int(time.time() * 1000)
                    conn.execute(
                        """
                        INSERT INTO grocery_items (id, name, category, quantity, unit, estimated_price, actual_price, is_bought, store_tag, notes, created_at, updated_at, is_deleted)
                        VALUES (?, ?, 'General', 1, 'pcs', ?, ?, 1, ?, ?, ?, ?, 0)
                        """,
                        (rid, payload.get("description", "Item"), float(payload["amount"]), float(payload["amount"]), payload.get("counterparty", ""), "[MCR Reserve]", now_ms, now_ms),
                    )
                    conn.commit()
                    rollback = {"type": "sqlite_delete", "db": str(ZWANANE_DB), "table": "grocery_items", "id": rid}
                finally:
                    conn.close()

            elif act == "zwanane_set_task_due_date":
                conn = _rw_conn(ZWANANE_DB)
                try:
                    tid = str(payload["task_id"])
                    prev = conn.execute("SELECT due_date FROM tasks WHERE id = ?", (tid,)).fetchone()
                    old_due = prev["due_date"] if prev else None
                    conn.execute("UPDATE tasks SET due_date = ?, updated_at = ? WHERE id = ?", (payload["due_date"], int(time.time() * 1000), tid))
                    conn.commit()
                    rollback = {"type": "sqlite_update", "db": str(ZWANANE_DB), "table": "tasks", "id": tid, "fields": {"due_date": old_due}}
                finally:
                    conn.close()

            # --- MSPOT WRITE-BACKS ---
            elif act == "mspot_set_cover_art":
                art_hash = re.sub(r"[^a-f0-9]", "", str(payload["art_hash"]))
                prev_file = PREVIEW_DIR / os.path.basename(str(payload["preview_file"]))
                if not prev_file.is_file():
                    return {"ok": False, "error": "Preview image missing"}
                MSPOT_ART_CACHE.mkdir(parents=True, exist_ok=True)
                dest = MSPOT_ART_CACHE / f"{art_hash}.jpg"
                none_marker = MSPOT_ART_CACHE / f"{art_hash}.none"
                had_none = none_marker.is_file()
                shutil.copy2(prev_file, dest)
                try:
                    os.chmod(dest, 0o664)
                except Exception:
                    pass
                none_marker.unlink(missing_ok=True)
                rollback = {"type": "mspot_art", "dest": str(dest), "none_marker": str(none_marker), "had_none": had_none}

            elif act == "mspot_update_track_meta":
                conn = _rw_conn(MSPOT_DB)
                try:
                    tid = str(payload["track_id"])
                    prev = conn.execute("SELECT title, artist, category FROM music_tracks WHERE id = ?", (tid,)).fetchone()
                    if not prev:
                        return {"ok": False, "error": "MSpot track not found"}
                    conn.execute(
                        "UPDATE music_tracks SET title = ?, artist = ?, category = ? WHERE id = ?",
                        (payload["title"], payload["artist"], payload["category"], tid),
                    )
                    conn.commit()
                    rollback = {
                        "type": "sqlite_update",
                        "db": str(MSPOT_DB),
                        "table": "music_tracks",
                        "id": tid,
                        "fields": {"title": prev["title"], "artist": prev["artist"], "category": prev["category"]},
                    }
                finally:
                    conn.close()

            elif act == "mspot_wishlist_resolve":
                conn = _rw_conn(MSPOT_QLINKER_DB)
                try:
                    wid = str(payload["wishlist_id"])
                    prev = conn.execute("SELECT status FROM music_wishlist WHERE id = ?", (wid,)).fetchone()
                    conn.execute("UPDATE music_wishlist SET status = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?", (payload.get("status", "resolved"), wid))
                    conn.commit()
                    rollback = {"type": "sqlite_update", "db": str(MSPOT_QLINKER_DB), "table": "music_wishlist", "id": wid, "fields": {"status": prev["status"] if prev else "pending"}}
                finally:
                    conn.close()

            # --- MFLIX WISHLIST WRITE-BACK ---
            elif act == "mflix_wishlist_resolve":
                conn = _rw_conn(MFLIX_DB)
                try:
                    wid = int(payload["wishlist_id"])
                    prev = conn.execute("SELECT status FROM wishlist WHERE id = ?", (wid,)).fetchone()
                    conn.execute("UPDATE wishlist SET status = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?", (payload.get("status", "available"), wid))
                    conn.commit()
                    rollback = {"type": "sqlite_update", "db": str(MFLIX_DB), "table": "wishlist", "id": wid, "fields": {"status": prev["status"] if prev else "wanted"}}
                finally:
                    conn.close()

            # --- NSERVER / MREAD DIAGRAM BUCKET WRITE-BACK ---
            elif act == "nserver_add_diagram":
                prev_file = PREVIEW_DIR / os.path.basename(str(payload["preview_file"]))
                if not prev_file.is_file():
                    return {"ok": False, "error": "Diagram preview file missing"}
                course_slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", str(payload.get("course_code") or "General")).strip("_") or "General"
                title_slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", str(payload.get("title") or "diagram")).strip("_")[:48] or "diagram"
                dest_dir = NSERVER_IMAGES_DIR / course_slug
                dest_dir.mkdir(parents=True, exist_ok=True)
                dest = dest_dir / f"{title_slug}_{uuid.uuid4().hex[:6]}.png"
                shutil.copy2(prev_file, dest)
                try:
                    os.chmod(dest, 0o664)
                except Exception:
                    pass

                rel_path = f"{course_slug}/{dest.name}"
                sha = hashlib.sha256(dest.read_bytes()).hexdigest()
                w = h = 0
                try:
                    with Image.open(dest) as im:
                        w, h = im.size
                except Exception:
                    pass
                aid = "ast_" + hashlib.sha1(rel_path.encode()).hexdigest()[:16]
                now_ts = int(time.time())
                conn = _rw_conn(NSERVER_BUCKET_DB)
                try:
                    conn.execute(
                        """
                        INSERT INTO bucket_assets (id, bucket, course_code, title, tags, rel_path, sha256, mime, width, height, quality_score, is_blocked, source, source_url, created_at, updated_at, deleted_at)
                        VALUES (?, 'mread_diagrams', ?, ?, ?, ?, ?, 'image/png', ?, ?, 90, 0, 'mcr_atlas', ?, ?, ?, NULL)
                        ON CONFLICT(rel_path) DO UPDATE SET updated_at = excluded.updated_at, deleted_at = NULL
                        """,
                        (aid, payload.get("course_code", ""), payload.get("title", ""), payload.get("tags", ""), rel_path, sha, w, h, payload.get("source_url", ""), now_ts, now_ts),
                    )
                    conn.commit()
                finally:
                    conn.close()
                rollback = {"type": "nserver_diagram", "dest": str(dest), "asset_id": aid}

            # --- KIRI AUTHORIZED EXECUTION (Song Harvest / Fast-Network Anime) ---
            elif act == "kiri_harvest_song":
                if str(KIRI_ROOT) not in sys.path:
                    sys.path.insert(0, str(KIRI_ROOT))
                from engines import mspot_engine as kiri_music  # type: ignore

                track = payload.get("track") or {}
                res_dl = kiri_music.harvest_and_save_track(track)
                if isinstance(res_dl, dict):
                    ok_dl = bool(res_dl.get("success") or res_dl.get("ok"))
                    msg_dl = str(res_dl.get("filepath") or res_dl.get("filename") or res_dl.get("error") or res_dl.get("message") or "")
                elif isinstance(res_dl, tuple) and len(res_dl) >= 2:
                    ok_dl, msg_dl = bool(res_dl[0]), str(res_dl[1])
                else:
                    ok_dl, msg_dl = bool(res_dl), str(res_dl)
                if not ok_dl:
                    return {"ok": False, "error": f"Kiri harvest failed: {msg_dl or 'Unknown Kiri error'}"}
                wid = payload.get("wishlist_id")
                prev_status = "pending"
                if wid is not None and str(wid).strip():
                    wid_s = str(wid).strip()
                    conn = _rw_conn(MSPOT_QLINKER_DB)
                    try:
                        prev_row = conn.execute("SELECT status FROM music_wishlist WHERE id = ?", (wid_s,)).fetchone()
                        if prev_row:
                            prev_status = prev_row["status"]
                        conn.execute("UPDATE music_wishlist SET status = 'resolved', updated_at = CURRENT_TIMESTAMP WHERE id = ?", (wid_s,))
                        conn.commit()
                    finally:
                        conn.close()
                rollback = {"type": "note_only", "info": f"Saved via Kiri: {msg_dl} (wishlist prev={prev_status})"}

            elif act == "kiri_resolve_anime":
                net_now = self.net.probe(max_age_sec=120)
                if net_now.get("tier") != "fast":
                    return {"ok": False, "error": f"Deferred — current network is '{net_now.get('tier')}' ({net_now.get('mbps')} Mbps). Anime resolution waits for Fast window."}
                if str(KIRI_ROOT) not in sys.path:
                    sys.path.insert(0, str(KIRI_ROOT))
                from engines import anime_engine as kiri_anime  # type: ignore

                res_a = kiri_anime.resolve_anime(str(payload.get("query") or ""))
                if not res_a:
                    return {"ok": False, "error": "Kiri Anime Engine could not find a clean stream right now"}
                rollback = {"type": "note_only", "info": f"Resolved via Kiri Anime: {res_a.get('title', '')}"}

            else:
                return {"ok": False, "error": f"Unsupported action_type '{act}'"}

            self.db.mark_proposal(prop_id, "applied", decision_note=note or "Authorized by user", rollback=rollback, applied=True)
            return {"ok": True, "id": prop_id, "status": "applied", "rollback_ready": bool(rollback)}
        except Exception as exc:
            return {"ok": False, "error": f"Write-back failed cleanly (untouched): {exc}"}

    def rollback_proposal(self, prop_id: str) -> Dict[str, Any]:
        prop = self.db.get_proposal(prop_id)
        if not prop or prop["status"] != "applied":
            return {"ok": False, "error": "Only applied proposals can be rolled back"}
        rb = prop.get("rollback") or {}
        if not rb:
            return {"ok": False, "error": "No rollback snapshot recorded"}

        try:
            rtype = rb.get("type")
            if rtype == "sqlite_delete":
                conn = _rw_conn(Path(rb["db"]))
                try:
                    conn.execute(f"DELETE FROM {rb['table']} WHERE id = ?", (rb["id"],))
                    conn.commit()
                finally:
                    conn.close()
            elif rtype == "sqlite_update":
                conn = _rw_conn(Path(rb["db"]))
                try:
                    fields = rb["fields"]
                    sets = ", ".join(f"{k} = ?" for k in fields.keys())
                    vals = list(fields.values()) + [rb["id"]]
                    conn.execute(f"UPDATE {rb['table']} SET {sets} WHERE id = ?", vals)
                    conn.commit()
                finally:
                    conn.close()
            elif rtype == "mspot_art":
                Path(rb["dest"]).unlink(missing_ok=True)
                if rb.get("had_none"):
                    Path(rb["none_marker"]).touch()
            elif rtype == "nserver_diagram":
                Path(rb["dest"]).unlink(missing_ok=True)
                conn = _rw_conn(NSERVER_BUCKET_DB)
                try:
                    conn.execute("DELETE FROM bucket_assets WHERE id = ?", (rb["asset_id"],))
                    conn.commit()
                finally:
                    conn.close()
            else:
                return {"ok": False, "error": rb.get("info") or "External media download cannot be auto-reverted"}

            self.db.mark_proposal(prop_id, "rolled_back", decision_note="Rolled back by user")
            return {"ok": True, "id": prop_id, "status": "rolled_back"}
        except Exception as exc:
            return {"ok": False, "error": f"Rollback failed: {exc}"}

    # =========================================================================
    # DEDICATED UNIFIED WISHLIST HELPERS (MSpot + Dedicated MFlix Wishlist!)
    # =========================================================================
    def get_unified_wishlists(self) -> Dict[str, Any]:
        mspot_list: List[Dict[str, Any]] = []
        mflix_list: List[Dict[str, Any]] = []
        qc = _ro_conn(MSPOT_QLINKER_DB)
        if qc:
            try:
                mspot_list = [dict(r) for r in qc.execute("SELECT * FROM music_wishlist ORDER BY CASE WHEN status='resolved' THEN 1 ELSE 0 END, updated_at DESC LIMIT 80").fetchall()]
            finally:
                qc.close()
        fc = _ro_conn(MFLIX_DB)
        if fc:
            try:
                mflix_list = [dict(r) for r in fc.execute("SELECT * FROM wishlist ORDER BY CASE WHEN status='available' THEN 1 ELSE 0 END, added_at DESC LIMIT 80").fetchall()]
            finally:
                fc.close()
        return {"ok": True, "mspot": mspot_list, "mflix": mflix_list}

    def add_mflix_wishlist(self, title: str, media_type: str = "anime", year: str = "", notes: str = "") -> Dict[str, Any]:
        clean = (title or "").strip()
        if not clean:
            return {"ok": False, "error": "Title is required"}
        mtype = media_type if media_type in ("anime", "movie", "series") else "anime"
        conn = _rw_conn(MFLIX_DB)
        try:
            conn.execute(
                """
                INSERT INTO wishlist (title, type, year, overview, status, added_at, updated_at)
                VALUES (?, ?, ?, ?, 'wanted', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
                """,
                (clean, mtype, year, notes),
            )
            conn.commit()
            return {"ok": True, "title": clean, "type": mtype}
        finally:
            conn.close()

    def add_mspot_wishlist(self, query_text: str, artist_hint: str = "", title_hint: str = "") -> Dict[str, Any]:
        clean = (query_text or "").strip()
        if not clean:
            return {"ok": False, "error": "Song query is required"}
        norm = re.sub(r"[^a-z0-9]+", " ", clean.lower()).strip()
        wid = f"wl_mcr_{uuid.uuid4().hex[:10]}"
        conn = _rw_conn(MSPOT_QLINKER_DB)
        try:
            conn.execute(
                """
                INSERT INTO music_wishlist (id, query_text, normalized_query, artist_hint, title_hint, status, source_device, requested_count, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, 'pending', 'MCR Core', 1, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
                """,
                (wid, clean, norm, artist_hint, title_hint),
            )
            conn.commit()
            return {"ok": True, "id": wid, "query": clean}
        finally:
            conn.close()

    def ecosystem_snapshot(self) -> Dict[str, Any]:
        """Fast 0-token read-only telemetry across all connected Gateway apps."""
        def _cnt(dbp: Path, sql: str) -> int:
            c = _ro_conn(dbp)
            if not c:
                return 0
            try:
                return int(c.execute(sql).fetchone()[0])
            except Exception:
                return 0
            finally:
                c.close()

        none_art = len(list(MSPOT_ART_CACHE.glob("*.none"))) if MSPOT_ART_CACHE.is_dir() else 0
        return {
            "zwanane_notes": _cnt(ZWANANE_DB, "SELECT COUNT(*) FROM notes WHERE is_deleted=0"),
            "zwanane_tasks": _cnt(ZWANANE_DB, "SELECT COUNT(*) FROM tasks WHERE is_deleted=0"),
            "zwanane_receipts": _cnt(ZWANANE_DB, "SELECT COUNT(*) FROM receipts WHERE is_deleted=0"),
            "zwanane_debtors": _cnt(ZWANANE_DB, "SELECT COUNT(*) FROM debtors WHERE is_deleted=0"),
            "zwanane_debts": _cnt(ZWANANE_DB, "SELECT COUNT(*) FROM debts WHERE is_deleted=0"),
            "okum_notes": _cnt(OKUM_DB, "SELECT COUNT(*) FROM notes"),
            "mspot_tracks": _cnt(MSPOT_DB, "SELECT COUNT(*) FROM music_tracks"),
            "mspot_other_cat": _cnt(MSPOT_DB, "SELECT COUNT(*) FROM music_tracks WHERE LOWER(COALESCE(category,'other'))='other'"),
            "mspot_missing_art": none_art,
            "mspot_wishlist_open": _cnt(MSPOT_QLINKER_DB, "SELECT COUNT(*) FROM music_wishlist WHERE status!='resolved'"),
            "mflix_movies": _cnt(MFLIX_DB, "SELECT COUNT(*) FROM movies"),
            "mflix_wishlist_open": _cnt(MFLIX_DB, "SELECT COUNT(*) FROM wishlist WHERE status!='available'"),
            "nserver_diagrams": _cnt(NSERVER_BUCKET_DB, "SELECT COUNT(*) FROM bucket_assets WHERE deleted_at IS NULL"),
        }
