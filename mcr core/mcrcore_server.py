#!/usr/bin/env python3
"""
mcrcore_server.py — MCR Core Gateway API Daemon (127.0.0.1:8787) + Patient Drip Scheduler.

Serves:
  - Complete REST JSON API for BOTH the Gateway Web Studio (/mcrcore/) and Stage 2 Flutter Mobile App.
  - Background Patient Drip Scheduler that wakes at most 1 due agent at a time in tiny relaxed batches,
    respecting TelOne network speed tiers, hard Groq daily token budgets, and calm pending caps.
"""

from __future__ import annotations

import json
import mimetypes
import os
import re
import threading
import time
import urllib.parse
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict

from mcr_agents import McrAgentRunner
from mcr_db import BASE_DIR, PREVIEW_DIR, McrDatabase
from mcr_llm import BudgetedGroqClient
from mcr_network import NetworkSpeedGate

PORT = int(os.environ.get("MCRCORE_PORT", "8787"))
STATIC_DIR = BASE_DIR / "static"
STATIC_DIR.mkdir(parents=True, exist_ok=True)

db = McrDatabase()
llm = BudgetedGroqClient()
net = NetworkSpeedGate()
runner = McrAgentRunner(db, llm, net)


def _drip_scheduler_loop() -> None:
    """Gentle background scheduler: wakes at most 1 due agent per cycle, strictly non-rushed."""
    time.sleep(15.0)  # Let system settle after boot
    while True:
        try:
            if db.get_setting("drip_enabled", True):
                agents = db.list_agents()
                now_ts = time.time()
                for ag in agents:
                    if not ag.get("enabled"):
                        continue
                    if ag["pending_count"] >= ag["pending_cap"]:
                        continue
                    last_iso = ag.get("last_run_at")
                    due = True
                    if last_iso:
                        try:
                            last_ts = datetime.fromisoformat(last_iso).timestamp()
                            due = (now_ts - last_ts) >= (max(5, int(ag["interval_min"])) * 60)
                        except Exception:
                            due = True
                    if due:
                        runner.run_agent(ag["id"], trigger="drip", ignore_pending_cap=False)
                        break  # Strictly 1 agent per tick — calm, never rushes!
        except Exception as e:
            print(f"[MCRCore Drip] cycle warning: {e}", flush=True)
        time.sleep(60.0)


class McrHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt: str, *args: Any) -> None:
        pass

    def _send_json(self, obj: Dict[str, Any], code: int = 200) -> None:
        raw = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        try:
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization, X-MCR-Action")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def _send_file(self, fpath: Path, ctype: str = "") -> None:
        if not fpath.is_file():
            self._send_json({"ok": False, "error": "Not found"}, code=404)
            return
        raw = fpath.read_bytes()
        mime = ctype or mimetypes.guess_type(str(fpath))[0] or "application/octet-stream"
        try:
            self.send_response(200)
            self.send_header("Content-Type", mime)
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def _read_json(self) -> Dict[str, Any]:
        length = int(self.headers.get("Content-Length") or "0")
        if length <= 0:
            return {}
        if length > 2 * 1024 * 1024:
            raise OverflowError("Payload too large")
        raw = self.rfile.read(length)
        data = json.loads(raw.decode("utf-8", errors="replace"))
        return data if isinstance(data, dict) else {}

    def do_OPTIONS(self) -> None:
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization, X-MCR-Action")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self) -> None:
        try:
            self._handle_get()
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception as e:
            self._send_json({"ok": False, "error": f"Server error: {e}"}, code=500)

    def _handle_get(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path.rstrip("/") or "/"
        qs = urllib.parse.parse_qs(parsed.query)

        if path in ("/", "/index.html"):
            self._send_file(STATIC_DIR / "index.html", "text/html; charset=utf-8")
            return

        if path == "/api/health":
            self._send_json({
                "ok": True,
                "service": "MCR Core",
                "version": "2.0.0",
                "groq_configured": llm.configured,
                "gemini_configured": llm.gemini_configured,
                "providers": llm.providers_status(),
            })
            return

        if path == "/api/overview":
            self._send_json({
                "ok": True,
                "version": "2.0.0",
                "groq_configured": llm.configured,
                "gemini_configured": llm.gemini_configured,
                "providers": llm.providers_status(),
                "drip_enabled": bool(db.get_setting("drip_enabled", True)),
                "network": net.probe(max_age_sec=600),
                "tokens": db.token_summary_today(),
                "flags": db.flag_metrics(),
                "pending_total": db.count_pending(),
                "mailboxes": db.mailbox_summary(),
                "anime_tracked_count": len(db.list_anime_watchlist()),
                "agents": db.list_agents(),
                "ecosystem": runner.ecosystem_snapshot(),
            })
            return

        if path == "/api/mailboxes":
            self._send_json({"ok": True, "mailboxes": db.mailbox_summary()})
            return

        if path == "/api/executive":
            st = qs.get("status", ["unread"])[0]
            self._send_json({
                "ok": True,
                "notices": db.list_executive_notices(status=st, limit=40),
                "health_matrix": db.agent_health_matrix(),
                "flags": db.flag_metrics(),
                "tokens": db.token_summary_today(),
            })
            return

        if path == "/api/mread/focus":
            self._send_json(runner.get_mread_focus())
            return

        if path == "/api/anime/watchlist":
            st = qs.get("status", ["all"])[0]
            disk = runner.get_kiri_anime_disk_state()
            self._send_json({
                "ok": True,
                "items": db.list_anime_watchlist(status=st),
                "kiri_completed": disk["completed"],
                "kiri_partials": disk["partials"],
            })
            return

        if path == "/api/agents":
            self._send_json({"ok": True, "agents": db.list_agents()})
            return

        if path == "/api/proposals":
            status = qs.get("status", ["pending"])[0]
            aid = qs.get("agent_id", [""])[0]
            mb = qs.get("mailbox", [""])[0]
            limit = int(qs.get("limit", ["80"])[0] or 80)
            self._send_json({
                "ok": True,
                "proposals": db.list_proposals(status=status, agent_id=aid, mailbox=mb, limit=limit),
                "pending_total": db.count_pending(),
            })
            return

        if path == "/api/runs":
            aid = qs.get("agent_id", [""])[0]
            limit = int(qs.get("limit", ["40"])[0] or 40)
            self._send_json({"ok": True, "runs": db.list_runs(agent_id=aid, limit=limit), "tokens": db.token_summary_today()})
            return

        if path == "/api/calendar":
            month = qs.get("month", [""])[0]
            self._send_json({"ok": True, "events": db.list_calendar_events(month_prefix=month)})
            return

        if path == "/api/finance":
            self._send_json({"ok": True, **db.get_finance_overview()})
            return

        if path == "/api/wishlists":
            self._send_json(runner.get_unified_wishlists())
            return

        if path == "/api/flags":
            status = qs.get("status", ["open"])[0]
            aid = qs.get("agent_id", [""])[0]
            ftype = qs.get("flag_type", [""])[0]
            limit = int(qs.get("limit", ["120"])[0] or 120)
            self._send_json({
                "ok": True,
                "flags": db.list_flags(status=status, agent_id=aid, flag_type=ftype, limit=limit),
                "metrics": db.flag_metrics(),
            })
            return

        if path == "/api/flags/brief":
            aid = qs.get("agent_id", [""])[0]
            self._send_json({"ok": True, "brief": db.export_flags_brief(agent_id=aid), "metrics": db.flag_metrics()})
            return

        if path == "/api/preview":
            fname = os.path.basename(qs.get("file", [""])[0])
            if not re.match(r"^[a-zA-Z0-9._-]{4,100}$", fname):
                self._send_json({"ok": False, "error": "Invalid preview file"}, code=400)
                return
            self._send_file(PREVIEW_DIR / fname)
            return

        self._send_json({"ok": False, "error": f"Unknown route: {path}"}, code=404)

    def do_POST(self) -> None:
        try:
            self._handle_post()
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception as e:
            self._send_json({"ok": False, "error": f"Server error: {e}"}, code=500)

    def _handle_post(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path.rstrip("/") or "/"
        try:
            body = self._read_json()
        except Exception as e:
            self._send_json({"ok": False, "error": f"Invalid JSON: {e}"}, code=400)
            return

        if path == "/api/agents/run":
            aid = str(body.get("agent_id") or "").strip()
            ignore_cap = bool(body.get("ignore_cap", True))
            res = runner.run_agent(aid, trigger="manual", ignore_pending_cap=ignore_cap)
            self._send_json(res, code=200 if res.get("ok") else 400)
            return

        if path == "/api/agents/update":
            aid = str(body.get("id") or body.get("agent_id") or "").strip()
            upd = db.update_agent(aid, body)
            if not upd:
                self._send_json({"ok": False, "error": "Agent not found"}, code=404)
            else:
                self._send_json({"ok": True, "agent": upd})
            return

        if path == "/api/proposals/approve":
            pid = str(body.get("id") or "").strip()
            res = runner.approve_and_execute(pid, note=str(body.get("note") or ""))
            self._send_json(res, code=200 if res.get("ok") else 400)
            return

        if path == "/api/proposals/reject":
            pid = str(body.get("id") or "").strip()
            if not db.get_proposal(pid):
                self._send_json({"ok": False, "error": "Proposal not found"}, code=404)
                return
            db.mark_proposal(pid, "rejected", decision_note=str(body.get("note") or "Dismissed by user"))
            self._send_json({"ok": True, "id": pid, "status": "rejected"})
            return

        if path == "/api/proposals/rollback":
            pid = str(body.get("id") or "").strip()
            res = runner.rollback_proposal(pid)
            self._send_json(res, code=200 if res.get("ok") else 400)
            return

        if path == "/api/flags/create":
            pid = str(body.get("proposal_id") or body.get("id") or "").strip()
            ftype = str(body.get("flag_type") or "").strip().lower()
            comment = str(body.get("comment") or "").strip()
            action = str(body.get("action") or "dismiss").strip().lower()
            if ftype not in ("green", "yellow", "red"):
                self._send_json({"ok": False, "error": "flag_type must be green, yellow, or red"}, code=400)
                return
            prop = db.get_proposal(pid)
            if not prop:
                self._send_json({"ok": False, "error": "Proposal not found"}, code=404)
                return

            apply_res = None
            outcome = "flagged_only"
            if action == "apply" and prop["status"] in ("pending", "rejected"):
                apply_res = runner.approve_and_execute(
                    pid,
                    note=f"[{ftype.upper()} FLAG] {comment}" if comment else f"Authorized with {ftype} flag",
                )
                if not apply_res.get("ok"):
                    self._send_json(apply_res, code=400)
                    return
                outcome = "flagged_applied"
            elif action == "dismiss" and prop["status"] == "pending":
                db.mark_proposal(
                    pid,
                    "rejected",
                    decision_note=f"[{ftype.upper()} FLAG] {comment}" if comment else f"Dismissed with {ftype} flag",
                )
                outcome = "flagged_dismissed"
            elif prop["status"] != "pending":
                outcome = "retro"

            flg = db.create_flag(proposal_id=pid, flag_type=ftype, comment=comment, outcome=outcome)
            self._send_json({"ok": True, "flag": flg, "applied": apply_res, "metrics": db.flag_metrics()})
            return

        if path == "/api/flags/clear":
            aid = str(body.get("agent_id") or "").strip()
            fid = str(body.get("flag_id") or "").strip()
            note = str(body.get("update_note") or "").strip()
            cleared = db.clear_flags(agent_id=aid, flag_id=fid, update_note=note)
            self._send_json({"ok": True, "cleared": cleared, "metrics": db.flag_metrics()})
            return

        if path == "/api/wishlists/add":
            target = str(body.get("target") or "mflix").lower()
            if target == "mspot":
                res = runner.add_mspot_wishlist(
                    str(body.get("query") or body.get("title") or ""),
                    artist_hint=str(body.get("artist") or ""),
                    title_hint=str(body.get("title") or ""),
                )
            else:
                res = runner.add_mflix_wishlist(
                    str(body.get("title") or ""),
                    media_type=str(body.get("type") or "anime"),
                    year=str(body.get("year") or ""),
                    notes=str(body.get("notes") or ""),
                )
            self._send_json(res, code=200 if res.get("ok") else 400)
            return

        if path == "/api/executive/ack":
            nid = str(body.get("notice_id") or "").strip()
            cnt = db.ack_executive_notice(notice_id=nid)
            self._send_json({"ok": True, "acknowledged": cnt})
            return

        if path == "/api/anime/watchlist/add":
            title = str(body.get("raw_title") or body.get("title") or "").strip()
            if not title:
                self._send_json({"ok": False, "error": "Anime title is required"}, code=400)
                return
            item = db.add_anime_watch(
                title,
                track_status=str(body.get("track_status") or "tracking"),
                notes=str(body.get("notes") or ""),
                watched_episodes=int(body.get("watched_episodes") or 0),
            )
            self._send_json({"ok": True, "item": item})
            return

        if path == "/api/anime/watchlist/update":
            aid = str(body.get("id") or "").strip()
            upd = db.update_anime_watch(aid, body)
            if not upd:
                self._send_json({"ok": False, "error": "Tracked anime not found"}, code=404)
            else:
                self._send_json({"ok": True, "item": upd})
            return

        if path == "/api/anime/watchlist/delete":
            aid = str(body.get("id") or "").strip()
            ok = db.delete_anime_watch(aid)
            self._send_json({"ok": ok, "id": aid}, code=200 if ok else 404)
            return

        if path == "/api/anime/watchlist/import_mflix":
            self._send_json(runner.import_mflix_anime())
            return

        if path == "/api/network/probe":
            self._send_json({"ok": True, "network": net.probe(force=True)})
            return

        if path == "/api/settings":
            if "drip_enabled" in body:
                db.set_setting("drip_enabled", bool(body["drip_enabled"]))
            if "global_daily_token_cap" in body:
                db.set_setting("global_daily_token_cap", max(2000, int(body["global_daily_token_cap"])))
            self._send_json({
                "ok": True,
                "drip_enabled": bool(db.get_setting("drip_enabled", True)),
                "global_daily_token_cap": int(db.get_setting("global_daily_token_cap", 50000)),
            })
            return

        self._send_json({"ok": False, "error": f"Unknown POST route: {path}"}, code=404)


def main() -> None:
    threading.Thread(target=_drip_scheduler_loop, name="mcr-drip-scheduler", daemon=True).start()
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), McrHandler)
    print(f"[MCR Core v2.0] Live on http://127.0.0.1:{PORT} (12 Sleeping Specialists • 5 Departmental Mailboxes)", flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    main()
