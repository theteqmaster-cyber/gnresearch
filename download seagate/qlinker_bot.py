#!/usr/bin/env python3
"""
QLinker Bot Engine for Download Seagate.
Conversational link-detection, instant download queuing, natural-language controls,
quick-action chips, and proactive completion / error recovery alerts.
"""

from dataclasses import dataclass, field
from pathlib import Path
import re

from aria2_backend import Aria2Backend, COVERT_MOUNT, DEFAULT_COVERT_DIR, DEFAULT_SSD_DIR, sanitize_filename

URL_RE = re.compile(
    r"""(?i)\b((?:https?|ftp)://[^\s<>"'`]+|magnet:\?xt=urn:[^\s<>"'`]+)"""
)


def fmt_bytes(n: int) -> str:
    if n <= 0:
        return "0 MB"
    gb = n / (1024 ** 3)
    if gb >= 1.0:
        return f"{gb:.2f} GB"
    mb = n / (1024 ** 2)
    if mb >= 1.0:
        return f"{mb:.1f} MB"
    return f"{n / 1024:.0f} KB"


def fmt_speed(bps: int) -> str:
    if bps <= 0:
        return "0.00 MB/s"
    mb = bps / (1024 ** 2)
    if mb >= 1.0:
        return f"{mb:.2f} MB/s"
    return f"{bps / 1024:.0f} KB/s"


def fmt_eta(sec: int) -> str:
    if sec < 0:
        return "—"
    if sec == 0:
        return "Done"
    h, rem = divmod(sec, 3600)
    m, s = divmod(rem, 60)
    if h > 0:
        return f"{h}h {m:02d}m"
    if m > 0:
        return f"{m}m {s:02d}s"
    return f"{s}s"


@dataclass
class BotReply:
    text: str
    chips: list[dict] = field(default_factory=list)
    urls_to_queue: list[tuple[str, str]] = field(default_factory=list)
    ui_action: dict | None = None
    notify: tuple[str, str, str] | None = None  # (title, body, urgency: normal|critical)


def extract_urls_with_names(raw_text: str) -> list[tuple[str, str]]:
    """
    Extract one or more URLs from pasted text.
    Supports optional custom filename syntax: '<url> as my_movie.mp4'
    """
    found: list[tuple[str, str]] = []
    seen = set()

    # Check line-by-line first to support "<url> as <name>" cleanly
    for line in raw_text.splitlines():
        line_s = line.strip()
        if not line_s:
            continue
        m_as = re.match(r"""^((?:https?|ftp)://\S+|magnet:\?xt=urn:\S+)\s+as\s+(.+)$""", line_s, re.IGNORECASE)
        if m_as:
            u = m_as.group(1).rstrip(".,);]")
            custom = sanitize_filename(m_as.group(2))
            if u not in seen:
                seen.add(u)
                found.append((u, custom))
            continue

        for m in URL_RE.finditer(line_s):
            u = m.group(1).rstrip(".,);]")
            if u not in seen:
                seen.add(u)
                found.append((u, ""))
    return found


class QLinkerBot:
    """Conversational download controller inspired by iLearn QLinker."""

    def __init__(self, backend: Aria2Backend):
        self.backend = backend

    def welcome_reply(self) -> BotReply:
        return BotReply(
            text=(
                "QLinker Bot online! Paste any download link (or multiple links) below — "
                "I'll detect it, start downloading with 8x split, and notify you the moment it finishes.\n\n"
                f"Save folder: {self.backend.download_dir}"
            ),
            chips=self.main_menu_chips(),
        )

    def main_menu_chips(self) -> list[dict]:
        return [
            {"label": "📊 Status", "cmd": "status"},
            {"label": "▶ Start All", "cmd": "start all"},
            {"label": "⏸ Pause All", "cmd": "pause all"},
            {"label": "🧹 Clear Done", "cmd": "clear done"},
            {"label": "📁 Folder", "cmd": "folder"},
            {"label": "⚡ Speed Cap", "cmd": "cap"},
        ]

    def _find_matching_rows(self, query: str, rows: list[dict], statuses: tuple[str, ...] | None = None) -> list[dict]:
        q = query.strip().lower()
        pool = [r for r in rows if (statuses is None or r["status"] in statuses)]
        if not q:
            return pool
        exact = [r for r in pool if r["filename"].lower() == q or r["gid"].lower().startswith(q)]
        if exact:
            return exact
        return [r for r in pool if q in r["filename"].lower()]

    def handle_input(self, raw_text: str, snapshot: dict | None = None) -> BotReply:
        text = (raw_text or "").strip()
        if not text:
            return self.welcome_reply()

        snap = snapshot or self.backend.poll_snapshot()
        rows = snap.get("rows", [])
        low = text.lower()

        # 1. Explicit SWAP command (contains a URL, must be checked BEFORE auto-queue URL detection!)
        if low.startswith("swap ") or low.startswith("replace "):
            urls = extract_urls_with_names(text)
            if not urls:
                return BotReply(
                    text="Paste the new URL after `swap`, e.g.: `swap https://fresh-link...`",
                    chips=[{"label": "📊 Status", "cmd": "status"}],
                )
            new_url = urls[0][0]
            # Extract optional filename hint before the URL
            before_url = text.split(new_url, 1)[0]
            target_hint = re.sub(r"^(?:swap|replace)\s+", "", before_url, flags=re.IGNORECASE).strip()
            candidates = self._find_matching_rows(target_hint, rows, ("error", "paused", "active", "waiting"))
            if not candidates:
                candidates = [r for r in rows if r["status"] == "error"] or [r for r in rows if r["status"] != "complete"]
            if not candidates:
                return BotReply(
                    text="No active, paused, or errored download to swap. Starting it as a new download instead!",
                    urls_to_queue=[(new_url, "")],
                )
            target = candidates[0]
            try:
                self.backend.swap_url(target["gid"], target["filename"], new_url, auto_resume=True)
                return BotReply(
                    text=f"🔄 Swapped URL for \"{target['filename']}\" and resumed from saved bytes!",
                    chips=[{"label": "📊 Status", "cmd": "status"}, {"label": "⏸ Pause", "cmd": f"pause {target['gid']}"}],
                )
            except Exception as e:
                return BotReply(text=f"Could not swap URL: {e}")

        # 2. Automatic URL Detection! (Paste 1 or many links -> instant detect & download!)
        urls = extract_urls_with_names(text)
        if urls:
            if len(urls) == 1:
                u, custom = urls[0]
                label = f' as "{custom}"' if custom else ""
                return BotReply(
                    text=f"🔗 Link detected{label} — checking filename & starting download...",
                    urls_to_queue=urls,
                )
            return BotReply(
                text=f"🔗 Detected {len(urls)} links — probing filenames & queuing all of them now!",
                urls_to_queue=urls,
            )

        # 3. Main Menu / Help
        if low in ("menu", "help", "?", "hi", "hello", "commands"):
            return BotReply(
                text=(
                    "Quick guide — just paste any URL to download immediately, or type:\n"
                    "• `status` — live speed, ETA & progress\n"
                    "• `pause` / `resume` (or `pause <name>`)\n"
                    "• `retry` / `safe <name>` (1x stream fix)\n"
                    "• `swap <new_url>` — refresh expired link\n"
                    "• `clear` — clear finished items (keeps files)\n"
                    "• `folder <path>` — switch download folder\n"
                    "• `cap 2M` / `cap 0` — set speed limit"
                ),
                chips=self.main_menu_chips(),
            )

        # 4. Live Status Digest
        if low in ("status", "stat", "list", "queue", "downloads", "ls"):
            c = snap["counts"]
            if not rows:
                return BotReply(
                    text=(
                        f"Queue is empty and ready!\n"
                        f"Folder: {snap['download_dir']} ({snap['disk_free_gb']:.1f} GB free)\n"
                        "Paste any link below to start downloading."
                    ),
                    chips=[
                        {"label": "📁 Change Folder", "cmd": "folder"},
                        {"label": "📂 Open Folder", "cmd": "open folder"},
                    ],
                )
            lines = [
                f"📊 Overall: {snap['overall_pct']:.1f}%  •  {fmt_speed(snap['total_speed'])}  •  ETA {fmt_eta(snap['overall_eta'])}",
                f"Active: {c['active']} | Paused: {c['paused']} | Done: {c['complete']} | Error: {c['error']}",
                f"Disk ({snap['disk_label']}): {snap['disk_free_gb']:.1f} GB free",
                "",
            ]
            chips = []
            for r in rows[:6]:
                icon = {"active": "⬇", "waiting": "⏳", "paused": "⏸", "complete": "✅", "error": "⚠️"}.get(r["status"], "•")
                extra = fmt_speed(r["speed"]) if r["status"] == "active" else r["status"].upper()
                lines.append(f"{icon} {r['filename']} — {r['pct']:.1f}% ({extra})")
                if r["status"] == "error":
                    chips.append({"label": f"🔄 Retry {r['filename'][:18]}", "cmd": f"retry {r['gid']}"})
                    chips.append({"label": f"⚡ Safe 1x {r['filename'][:16]}", "cmd": f"safe {r['gid']}"})
            if len(rows) > 6:
                lines.append(f"…and {len(rows) - 6} more in the queue.")
            if c["active"] > 0:
                chips.append({"label": "⏸ Pause All", "cmd": "pause all"})
            elif c["paused"] > 0:
                chips.append({"label": "▶ Resume All", "cmd": "start all"})
            if c["complete"] > 0:
                chips.append({"label": "🧹 Clear Done", "cmd": "clear done"})
            chips.append({"label": "📂 Open Folder", "cmd": "open folder"})
            return BotReply(text="\n".join(lines), chips=chips[:6])

        # 5. Start / Resume
        if low in ("start", "start all", "resume", "resume all", "go"):
            try:
                self.backend.start_all()
                return BotReply(
                    text="▶ Resumed all queued downloads!",
                    chips=[{"label": "📊 Status", "cmd": "status"}, {"label": "⏸ Pause All", "cmd": "pause all"}],
                )
            except Exception as e:
                return BotReply(text=f"Start error: {e}")

        if low.startswith("start ") or low.startswith("resume "):
            target_q = text.split(None, 1)[1].strip()
            matches = self._find_matching_rows(target_q, rows, ("paused", "waiting"))
            if not matches:
                return BotReply(text=f'No paused download matched "{target_q}".')
            r = matches[0]
            self.backend.resume_one(r["gid"])
            return BotReply(
                text=f"▶ Resumed \"{r['filename']}\".",
                chips=[{"label": "📊 Status", "cmd": "status"}, {"label": "⏸ Pause", "cmd": f"pause {r['gid']}"}],
            )

        # 6. Pause
        if low in ("pause", "pause all", "stop all"):
            try:
                self.backend.pause_all()
                return BotReply(
                    text="⏸ Paused all downloads safely (exact bytes saved).",
                    chips=[{"label": "▶ Resume All", "cmd": "start all"}, {"label": "📊 Status", "cmd": "status"}],
                )
            except Exception as e:
                return BotReply(text=f"Pause error: {e}")

        if low.startswith("pause "):
            target_q = text.split(None, 1)[1].strip()
            matches = self._find_matching_rows(target_q, rows, ("active", "waiting"))
            if not matches:
                return BotReply(text=f'No active download matched "{target_q}".')
            r = matches[0]
            self.backend.pause_one(r["gid"])
            return BotReply(
                text=f"⏸ Paused \"{r['filename']}\".",
                chips=[{"label": "▶ Resume", "cmd": f"resume {r['gid']}"}],
            )

        # 7. Retry / Safe Single-Stream Retry
        if low in ("retry", "retry all") or low.startswith("retry ") or low.startswith("safe "):
            safe_mode = low.startswith("safe ")
            parts = text.split(None, 1)
            q = parts[1].strip() if len(parts) > 1 and parts[1].strip().lower() != "all" else ""
            targets = self._find_matching_rows(q, rows, ("error", "paused", "active") if safe_mode else ("error",))
            if not targets:
                return BotReply(text="No errored downloads to retry right now.")
            retried = []
            for r in (targets[:1] if q else targets):
                try:
                    self.backend.retry_one(r["gid"], r["filename"], r["url"], single_stream=safe_mode)
                    retried.append(r["filename"])
                except Exception:
                    pass
            mode_lbl = "Safe 1x-Stream mode" if safe_mode else "8x-Split mode"
            return BotReply(
                text=f"🔄 Retrying {len(retried)} download(s) in {mode_lbl}: {', '.join(retried)}",
                chips=[{"label": "📊 Status", "cmd": "status"}],
            )

        # 8. Clear Completed
        if low in ("clear", "clear done", "clear completed", "clean"):
            n = self.backend.clear_completed()
            return BotReply(
                text=f"🧹 Cleared {n} completed item(s) from the queue (your downloaded files on disk are untouched).",
                chips=[{"label": "📂 Open Folder", "cmd": "open folder"}, {"label": "📊 Status", "cmd": "status"}],
            )

        # 9. Remove / Cancel Single Item
        if low.startswith("remove ") or low.startswith("cancel ") or low.startswith("delete "):
            q = text.split(None, 1)[1].strip()
            matches = self._find_matching_rows(q, rows)
            if not matches:
                return BotReply(text=f'Could not find "{q}" in the queue.')
            r = matches[0]
            self.backend.remove_one(r["gid"], r["filename"], delete_files=False)
            return BotReply(
                text=f"🗑 Removed \"{r['filename']}\" from queue (finished files on disk kept safe).",
                chips=[{"label": "📊 Status", "cmd": "status"}],
            )

        # 10. Speed Cap
        if low == "cap" or low == "speed" or low == "limit":
            cur = "Unlimited" if self.backend.speed_cap == "0" else f"{self.backend.speed_cap}/s"
            return BotReply(
                text=f"⚡ Current speed cap: {cur}. Pick a preset below or type e.g. `cap 3M`:",
                chips=[
                    {"label": "Unlimited", "cmd": "cap 0"},
                    {"label": "10 MB/s", "cmd": "cap 10M"},
                    {"label": "5 MB/s", "cmd": "cap 5M"},
                    {"label": "2 MB/s", "cmd": "cap 2M"},
                    {"label": "1 MB/s", "cmd": "cap 1M"},
                ],
            )
        if low.startswith("cap ") or low.startswith("limit "):
            val = text.split(None, 1)[1].strip().upper()
            if val in ("0", "OFF", "NONE", "MAX", "UNLIMITED"):
                val = "0"
            elif re.match(r"^\d+[KM]?$", val):
                if val.isdigit():
                    val = val + "M"
            else:
                return BotReply(text="Try `cap 0` (unlimited), `cap 2M`, `cap 5M`, or `cap 500K`.")
            self.backend.set_global_speed_limit(val)
            lbl = "Unlimited" if val == "0" else f"{val}B/s"
            return BotReply(
                text=f"⚡ Global speed cap set to **{lbl}**.",
                ui_action={"type": "sync_speed_cap", "value": val},
                chips=[{"label": "📊 Status", "cmd": "status"}],
            )

        # 11. Folder Management & Open Actions
        if low in ("open", "open folder"):
            return BotReply(
                text=f"📂 Opening {self.backend.download_dir}...",
                ui_action={"type": "open_path", "path": str(self.backend.download_dir)},
            )
        if low.startswith("open_file "):
            fpath = text.split(None, 1)[1].strip()
            return BotReply(
                text=f"▶ Opening {Path(fpath).name}...",
                ui_action={"type": "open_path", "path": fpath},
            )
        if low == "folder" or low == "dir":
            chips = [
                {"label": "💾 SSD 512G (Default)", "cmd": f"folder {DEFAULT_SSD_DIR}"},
                {"label": "📂 Browse...", "cmd": "pick folder"},
            ]
            if COVERT_MOUNT.exists():
                chips.append({"label": "covert/Downloads", "cmd": f"folder {DEFAULT_COVERT_DIR}"})
            chips.append({"label": "Open Current", "cmd": "open folder"})
            return BotReply(
                text=f"📁 Current save folder:\n{self.backend.download_dir}\n\nPick a preset or type `folder /path/to/dir`:",
                chips=chips,
            )
        if low == "pick folder":
            return BotReply(text="Opening folder picker...", ui_action={"type": "pick_folder"})
        if low.startswith("folder ") or low.startswith("dir "):
            target = text.split(None, 1)[1].strip()
            if target.lower() in ("ssd", "ssd512", "default", "home", "downloads"):
                target = str(DEFAULT_SSD_DIR)
            elif target.lower() == "covert" and COVERT_MOUNT.exists():
                target = str(DEFAULT_COVERT_DIR)
            try:
                new_p = self.backend.set_download_dir(target)
                return BotReply(
                    text=f"📁 Save folder switched to:\n{new_p}",
                    ui_action={"type": "sync_folder", "path": str(new_p)},
                    chips=[{"label": "📂 Open Folder", "cmd": "open folder"}, {"label": "📊 Status", "cmd": "status"}],
                )
            except Exception as e:
                return BotReply(text=f"Could not set folder: {e}")

        # 12. Clipboard Watcher Toggle
        if low in ("clipboard on", "autocatch on"):
            return BotReply(
                text="📋 Clipboard link auto-catcher enabled! Copy any direct download link and I'll offer a 1-click download.",
                ui_action={"type": "set_clipboard", "enabled": True},
            )
        if low in ("clipboard off", "autocatch off"):
            return BotReply(
                text="📋 Clipboard auto-catcher turned off.",
                ui_action={"type": "set_clipboard", "enabled": False},
            )

        # Fallback: helpful suggestion
        return BotReply(
            text=(
                f'I didn\'t find a link or command in "{text[:60]}".\n'
                "Paste any `https://...` link to start downloading right away, or pick a quick action:"
            ),
            chips=self.main_menu_chips(),
        )

    def format_event(self, event: dict) -> BotReply | None:
        """Convert backend download transitions into proactive QLinker chat alerts + OS notifications."""
        etype = event.get("type")
        row = event.get("row") or {}
        fname = row.get("filename", "download")
        fpath = row.get("filepath", "")
        tot = int(row.get("total", 0) or row.get("completed", 0) or 0)

        if etype == "completed":
            size_str = f" ({fmt_bytes(tot)})" if tot > 0 else ""
            chips = [{"label": "📂 Open Folder", "cmd": "open folder"}]
            if fpath:
                chips.insert(0, {"label": "▶ Open File", "cmd": f"open_file {fpath}"})
            chips.append({"label": "🧹 Clear Done", "cmd": "clear done"})
            return BotReply(
                text=f"✅ Download Complete!\n\"{fname}\"{size_str} saved cleanly to {row.get('dir', self.backend.download_dir)}.",
                chips=chips,
                notify=("Download Complete — Seagate", f"{fname}{size_str} finished!", "normal"),
            )

        if etype == "all_completed":
            n = event.get("count", 1)
            return BotReply(
                text=f"🎉 All {n} download(s) finished!",
                chips=[{"label": "📂 Open Folder", "cmd": "open folder"}, {"label": "🧹 Clear Done", "cmd": "clear done"}],
                notify=("All Downloads Complete — Seagate", f"All {n} queued file(s) finished cleanly.", "normal"),
            )

        if etype == "range_error":
            return BotReply(
                text=(
                    f"🩹 Host ignored bounded HTTP range on \"{fname}\" (Error 8).\n"
                    "Launching automatic Range Hole Patcher — keeping all saved bytes and finishing the missing gap!"
                ),
                chips=[{"label": "📊 Status", "cmd": "status"}],
                notify=("Auto-Patching Gaps — Seagate", f"{fname}: rescuing remaining bytes seamlessly.", "normal"),
            )

        if etype == "error":
            err = row.get("error_message") or f"Error code {row.get('error_code', '?')}"
            is_expired = any(k in err for k in ("403", "404", "410", "Forbidden", "Gone"))
            hint = (
                "Link may have expired — paste `swap <new_url>` or click Swap URL to resume from exact saved bytes!"
                if is_expired
                else f"Reason: {err[:90]}"
            )
            return BotReply(
                text=f"⚠️ Download error on \"{fname}\"\n{hint}",
                chips=[
                    {"label": "🔄 Retry", "cmd": f"retry {row.get('gid', '')}"},
                    {"label": "⚡ Safe 1x", "cmd": f"safe {row.get('gid', '')}"},
                    {"label": "🔗 Swap URL", "cmd": f"__ui_swap__:{row.get('gid', '')}"},
                ],
                notify=("Download Issue — Seagate", f"{fname}: {err[:80]}", "critical"),
            )

        return None

