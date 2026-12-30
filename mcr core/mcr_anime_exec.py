#!/usr/bin/env python3
"""
mcr_anime_exec.py — The 5 Anime Pipeline Agents + 2 Executive Fleet Managers + Authorized Actions.

Anime Mailbox Specialists (strictly guided by the user's editable `anime_watchlist`):
  1. aniradar     — AniList GraphQL airing tracker (aired episodes, next ep countdown, new drop detection)
  2. aniscout     — Spelling/alias sanitizer (Kiri + AniList) + MFlix ownership & missing poster/typo fixer
  3. anidispatch  — Kiri AnimeHeaven stream verifier + stalled .aria2 detector + Fast-net aria2c dispatcher
  4. aniarchivist — Episode organizer & release-tag filename cleaner (offline, 0 LLM tokens, 1-click rollback)
  5. anicurator   — MFlix watch_progress syncer & watchlist milestone tracker (offline, 0 LLM tokens)

Executive Mailbox Managers (Tier 1 Proposers monitoring the whole 12-agent fleet):
  6. overseer     — Operational checkups: errors, stalled .aria2 downloads, Focus course gaps, Fast-net windows
  7. auditor      — Quality & policy director: approval ratios, Red/Yellow Flag Notes, Groq spend, batch tuning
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
import subprocess
import sys
import time
import urllib.request
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from PIL import Image

from mcr_db import PREVIEW_DIR, now_iso
from mcr_mread_atlas import get_mread_focus_dashboard

MFLIX_DB = Path("/var/www/html/mflix/mflix.db")
MFLIX_SSD_DIR = Path("/mnt/ssd_e/mflix")
KIRI_ROOT = Path("/home/mphatic/Desktop/kiri")
KIRI_ANIME_DIR = Path("/home/mphatic/Downloads/Kiri/Anime")

ANILIST_URL = "https://graphql.anilist.co"
BROWSER_UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36"

VIDEO_EXTS = {".mp4", ".mkv", ".webm", ".avi", ".m4v"}

MESSY_FILENAME_RE = re.compile(
    r"(\[[^\]]+\]|AnimePahe_|_BD_|1080p|720p|\.mkv\.mp4$|v0\.mkv|Multiple Subtitle|BlurayDesuYo|Erai-raws|THENKIRI)",
    re.IGNORECASE,
)

ANILIST_QUERY = """
query ($search: String) {
  Page(page: 1, perPage: 6) {
    media(search: $search, type: ANIME, sort: [SEARCH_MATCH, POPULARITY_DESC]) {
      id
      format
      popularity
      title {
        romaji
        english
        native
      }
      status
      episodes
      season
      seasonYear
      averageScore
      genres
      coverImage {
        large
        medium
      }
      nextAiringEpisode {
        episode
        airingAt
      }
    }
  }
}
"""


def _norm_title(s: str) -> str:
    t = (s or "").lower()
    t = t.replace("½", " 1 2 ").replace("’", "'").replace("_", " ")
    t = re.sub(r"[^a-z0-9]+", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def _title_sim(a: str, b: str) -> float:
    na, nb = _norm_title(a), _norm_title(b)
    if not na or not nb:
        return 0.0
    if na == nb:
        return 1.0
    if na in nb or nb in na:
        return max(0.84, difflib.SequenceMatcher(None, na, nb).ratio())
    return difflib.SequenceMatcher(None, na, nb).ratio()


def _ro_mflix() -> Optional[sqlite3.Connection]:
    if not MFLIX_DB.is_file():
        return None
    try:
        c = sqlite3.connect(f"file:{MFLIX_DB}?mode=ro", uri=True, timeout=6.0)
        c.row_factory = sqlite3.Row
        return c
    except Exception:
        return None


def _rw_mflix() -> sqlite3.Connection:
    c = sqlite3.connect(str(MFLIX_DB), timeout=10.0)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA busy_timeout = 6000")
    return c


def _load_kiri_anime() -> Any:
    if KIRI_ROOT.is_dir():
        if str(KIRI_ROOT) not in sys.path:
            sys.path.insert(0, str(KIRI_ROOT))
        try:
            from engines import anime_engine  # type: ignore
            return anime_engine
        except Exception:
            return None
    return None


def _anilist_page_search(query: str) -> List[Dict[str, Any]]:
    payload = json.dumps({"query": ANILIST_QUERY, "variables": {"search": query}}).encode("utf-8")
    req = urllib.request.Request(
        ANILIST_URL,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "MCRCore-Anime/2.0",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=9.0) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="replace"))
        items = (((data or {}).get("data") or {}).get("Page") or {}).get("media") or []
        return [x for x in items if isinstance(x, dict)]
    except Exception:
        return []


def _anilist_lookup(query: str) -> Optional[Dict[str, Any]]:
    q = (query or "").strip()
    if len(q) < 2:
        return None
    items = _anilist_page_search(q)
    # Typo recovery: if exact search returned nothing (e.g. "Hokaido Gals Are Super Adorable"),
    # retry with trailing clean words or without the misspelled leading token!
    if not items:
        words = [w for w in re.split(r"\s+", q) if len(w) >= 2]
        retries = []
        if len(words) >= 3:
            retries.append(" ".join(words[1:]))
            retries.append(" ".join(words[:-1]))
        elif len(words) == 2:
            retries.append(words[1])
            retries.append(words[0])
        for rq in retries:
            items = _anilist_page_search(rq)
            if items:
                break
    if not items:
        return None

    # Score candidates by title similarity + format preference (TV/MOVIE > OVA/SPECIAL/CM) + popularity
    def _rank(m: Dict[str, Any]) -> float:
        ts = m.get("title") or {}
        sim = max((_title_sim(q, t) for t in (ts.get("english"), ts.get("romaji"), ts.get("native")) if t), default=0.0)
        fmt = str(m.get("format") or "").upper()
        fmt_bonus = 0.22 if fmt in ("TV", "MOVIE") else (0.08 if fmt in ("ONA", "TV_SHORT") else -0.25)
        pop = int(m.get("popularity") or 0)
        pop_bonus = min(0.28, (pop / 250000.0) * 0.28)
        return sim + fmt_bonus + pop_bonus

    media = max(items, key=_rank)
    titles = media.get("title") or {}
    eng = (titles.get("english") or "").strip()
    rom = (titles.get("romaji") or "").strip()
    canonical = eng or rom or q
    status = str(media.get("status") or "UNKNOWN").upper()
    total_eps = media.get("episodes")
    nxt = media.get("nextAiringEpisode") or {}
    nxt_ep = nxt.get("episode")
    nxt_at = nxt.get("airingAt")
    if nxt_ep and int(nxt_ep) > 1:
        aired = int(nxt_ep) - 1
    elif status == "FINISHED" and total_eps:
        aired = int(total_eps)
    elif status == "NOT_YET_RELEASED":
        aired = 0
    else:
        aired = int(total_eps or 0)
    season = media.get("season") or ""
    year = media.get("seasonYear") or ""
    season_lbl = f"{season.title()} {year}".strip() if (season or year) else ""
    cover = media.get("coverImage") or {}
    poster_url = str(cover.get("large") or cover.get("medium") or "")
    return {
        "anilist_id": int(media["id"]) if media.get("id") else None,
        "canonical_title": canonical,
        "romaji": rom,
        "english": eng,
        "airing_status": status.lower(),
        "total_episodes": int(total_eps) if total_eps else None,
        "aired_episodes": aired,
        "next_airing_ep": int(nxt_ep) if nxt_ep else None,
        "next_airing_at": int(nxt_at) if nxt_at else None,
        "season_label": season_lbl,
        "poster_url": poster_url,
        "score": media.get("averageScore"),
        "genres": media.get("genres") or [],
    }


def _cache_poster(url: str, slug_key: str) -> str:
    """Download poster once to PREVIEW_DIR so UI cards render instantaneously offline."""
    if not url:
        return ""
    slug = hashlib.sha1(slug_key.encode("utf-8", errors="ignore")).hexdigest()[:10]
    fname = f"ani_{slug}.jpg"
    fpath = PREVIEW_DIR / fname
    if fpath.is_file() and fpath.stat().st_size > 1500:
        return fname
    try:
        req = urllib.request.Request(url, headers={"User-Agent": BROWSER_UA})
        with urllib.request.urlopen(req, timeout=10.0) as r:
            raw = r.read(4 * 1024 * 1024)
        if len(raw) < 1200:
            return ""
        with Image.open(io.BytesIO(raw)) as im:
            im.convert("RGB").save(fpath, format="JPEG", quality=86, optimize=True)
        return fname
    except Exception:
        return ""


def _parse_episode_from_filename(name: str) -> Optional[int]:
    stem = Path(name).stem
    for pat in (
        r"[Ss]\d{1,2}[Ee](\d{1,3})(?![0-9])",
        r"(?:EP|Ep|Episode)[\s._-]*(\d{1,3})(?![0-9])",
        r"\s-\s*(\d{1,3})(?:\s|\[|\(|v\d|_|$)",
        r"_-\s*(\d{1,3})_",
        r"-(\d{2,3})\s*[\[\(]",
    ):
        m = re.search(pat, stem)
        if m:
            ep = int(m.group(1))
            if 0 < ep < 2000:
                return ep
    return None


def _extract_series_from_kiri_filename(name: str) -> Tuple[str, Optional[int]]:
    ep = _parse_episode_from_filename(name)
    stem = Path(name).stem
    stem = re.sub(r"[\s._-]*(?:EP|Ep|Episode|S\d{1,2}E)\s*\d{1,3}.*$", "", stem, flags=re.IGNORECASE)
    stem = re.sub(r"\[[^\]]+\]", " ", stem)
    stem = re.sub(r"\b(?:1080p|720p|480p|BD|WEB-DL|WEBRip|x264|x265|HEVC|10bit)\b.*$", "", stem, flags=re.IGNORECASE)
    stem = stem.replace("_", " ")
    stem = re.sub(r"\s{2,}", " ", stem).strip(" -._")
    return (stem or Path(name).stem), ep


def _scan_kiri_anime_dir() -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Returns (completed_files, partial_aria2_files) inside ~/Downloads/Kiri/Anime."""
    completed: List[Dict[str, Any]] = []
    partials: List[Dict[str, Any]] = []
    if not KIRI_ANIME_DIR.is_dir():
        return completed, partials
    for p in sorted(KIRI_ANIME_DIR.iterdir()):
        if not p.is_file() or p.name.endswith(".aria2"):
            continue
        if p.suffix.lower() not in VIDEO_EXTS:
            continue
        aria_marker = Path(str(p) + ".aria2")
        series_guess, ep = _extract_series_from_kiri_filename(p.name)
        st = p.stat()
        rec = {
            "path": str(p),
            "name": p.name,
            "size_mb": round(st.st_size / 1_048_576, 1),
            "mtime": int(st.st_mtime),
            "age_hours": round((time.time() - st.st_mtime) / 3600.0, 1),
            "series_guess": series_guess,
            "episode": ep,
            "has_aria2": aria_marker.is_file(),
        }
        if aria_marker.is_file():
            partials.append(rec)
        else:
            completed.append(rec)
    return completed, partials


def _match_mflix_and_kiri_for_watch(
    item: Dict[str, Any],
    mflix_rows: List[Dict[str, Any]],
    kiri_done: List[Dict[str, Any]],
    kiri_part: List[Dict[str, Any]],
    watch_map: Dict[int, float],
) -> Dict[str, Any]:
    """Cross-check one tracked anime against MFlix DB rows, watch progress, and Kiri downloads."""
    aliases = [item.get("raw_title") or "", item.get("canonical_title") or ""]
    aliases = [a for a in aliases if a]

    def _matches(candidate: str) -> bool:
        if not candidate:
            return False
        for al in aliases:
            if _title_sim(al, candidate) >= 0.72:
                return True
        return False

    owned_eps = set()
    partial_eps = set()
    watched_eps = set()
    matched_rows: List[Dict[str, Any]] = []

    for r in mflix_rows:
        sname = str(r.get("series_name") or r.get("title") or "")
        if _matches(sname):
            matched_rows.append(r)
            ep = r.get("episode")
            if ep is None:
                ep = _parse_episode_from_filename(str(r.get("file_path") or r.get("title") or ""))
            if ep is not None and int(ep) > 0:
                owned_eps.add(int(ep))
                pct = watch_map.get(int(r["id"]), 0.0)
                if pct >= 0.75:
                    watched_eps.add(int(ep))
            else:
                # Single-episode movie anime (e.g. Kimi no Na Wa)
                owned_eps.add(1)
                if watch_map.get(int(r["id"]), 0.0) >= 0.75:
                    watched_eps.add(1)

    for kf in kiri_done:
        if _matches(kf["series_guess"]) and kf.get("episode"):
            owned_eps.add(int(kf["episode"]))

    for kp in kiri_part:
        if _matches(kp["series_guess"]) and kp.get("episode"):
            partial_eps.add(int(kp["episode"]))

    return {
        "owned_episodes": sorted(owned_eps),
        "partial_episodes": sorted(partial_eps),
        "watched_count": len(watched_eps),
        "matched_mflix_rows": matched_rows,
    }


def _load_mflix_anime_snapshot() -> Tuple[List[Dict[str, Any]], Dict[int, float]]:
    """Returns (anime_movie_rows, {movie_id: max_completion_ratio})."""
    rows: List[Dict[str, Any]] = []
    wmap: Dict[int, float] = {}
    conn = _ro_mflix()
    if not conn:
        return rows, wmap
    try:
        rows = [
            dict(r)
            for r in conn.execute(
                """
                SELECT id, title, series_name, season, episode, poster_path, anilist_id, file_path, file_size, type
                FROM movies
                WHERE LOWER(COALESCE(type,'')) = 'anime'
                   OR (series_name IS NOT NULL AND TRIM(series_name) != '')
                ORDER BY series_name, season, episode
                """
            ).fetchall()
        ]
        for wp in conn.execute("SELECT movie_id, position, duration FROM watch_progress").fetchall():
            mid = int(wp["movie_id"])
            pos = float(wp["position"] or 0.0)
            dur = float(wp["duration"] or 0.0)
            ratio = (pos / dur) if dur > 0 else (1.0 if pos >= 1200 else 0.0)
            if ratio > wmap.get(mid, 0.0):
                wmap[mid] = min(1.0, ratio)
    finally:
        conn.close()
    return rows, wmap


def import_mflix_series_to_watchlist(db: Any) -> Dict[str, Any]:
    """1-click importer that loads all existing MFlix anime series + Kiri Anime partials into AniRadar."""
    mflix_rows, wmap = _load_mflix_anime_snapshot()
    kiri_done, kiri_part = _scan_kiri_anime_dir()

    series_names: List[str] = []
    seen_norm = set()
    for r in mflix_rows:
        sn = str(r.get("series_name") or "").strip()
        if not sn:
            continue
        ns = _norm_title(sn)
        if ns not in seen_norm:
            seen_norm.add(ns)
            series_names.append(sn)

    for kf in kiri_done + kiri_part:
        sg = str(kf.get("series_guess") or "").strip()
        if sg and _norm_title(sg) not in seen_norm:
            seen_norm.add(_norm_title(sg))
            series_names.append(sg)

    imported = 0
    existing = { _norm_title(x["raw_title"]) for x in db.list_anime_watchlist() }
    existing |= { _norm_title(x["canonical_title"]) for x in db.list_anime_watchlist() }

    for name in series_names:
        is_new = _norm_title(name) not in existing
        entry = db.add_anime_watch(name, track_status="watching", notes="Imported from local MFlix / Kiri library")
        match = _match_mflix_and_kiri_for_watch(entry, mflix_rows, kiri_done, kiri_part, wmap)
        db.update_anime_watch(
            entry["id"],
            {
                "owned_episodes": match["owned_episodes"],
                "partial_episodes": match["partial_episodes"],
                "watched_episodes": match["watched_count"],
            },
        )
        if is_new:
            imported += 1

    return {"ok": True, "imported": imported, "total_tracked": len(db.list_anime_watchlist())}


# =============================================================================
# ANIME AGENT 1: ANIRADAR (Tracked Anime Airing & New Episode Radar)
# =============================================================================
def run_aniradar(runner: Any, agent: Dict[str, Any], run_id: str, net_snap: Dict[str, Any]) -> Dict[str, Any]:
    trace: List[Dict[str, Any]] = []
    watchlist = [
        x for x in runner.db.list_anime_watchlist()
        if x["track_status"] in ("tracking", "watching")
    ]
    if not watchlist:
        return {
            "apps_read": ["anilist", "mflix"],
            "items_scanned": 0,
            "proposals_created": 0,
            "summary": "Your Tracked Anime list is empty — add an anime or click 'Import MFlix' in the Anime Mailbox!",
            "trace": [{"step": "watchlist_empty"}],
        }

    mflix_rows, wmap = _load_mflix_anime_snapshot()
    kiri_done, kiri_part = _scan_kiri_anime_dir()
    cursor = dict(agent.get("cursor") or {})
    start_idx = int(cursor.get("idx") or 0)
    limit = max(1, min(10, int(agent["batch_size"])))

    scanned = 0
    created = 0
    updated_cnt = 0
    newly_aired_alerts: List[str] = []

    for offset in range(min(limit, len(watchlist))):
        item = watchlist[(start_idx + offset) % len(watchlist)]
        scanned += 1
        query = item["canonical_title"] or item["raw_title"]
        prev_aired = int(item.get("aired_episodes") or 0)

        # Refresh local MFlix + Kiri ownership first (0 network)
        match = _match_mflix_and_kiri_for_watch(item, mflix_rows, kiri_done, kiri_part, wmap)
        patch: Dict[str, Any] = {
            "owned_episodes": match["owned_episodes"],
            "partial_episodes": match["partial_episodes"],
            "watched_episodes": max(int(item.get("watched_episodes") or 0), match["watched_count"]),
        }

        # Live AniList GraphQL airing check
        al = _anilist_lookup(query)
        if al:
            poster_file = _cache_poster(al["poster_url"], f"{al['anilist_id'] or query}") if al["poster_url"] else item.get("poster_file", "")
            patch.update({
                "anilist_id": al["anilist_id"],
                "airing_status": al["airing_status"],
                "total_episodes": al["total_episodes"],
                "aired_episodes": al["aired_episodes"],
                "next_airing_ep": al["next_airing_ep"],
                "next_airing_at": al["next_airing_at"],
                "season_label": al["season_label"],
                "poster_url": al["poster_url"],
                "poster_file": poster_file,
            })
            if not item.get("canonical_title") or not item.get("sanitized"):
                patch["canonical_title"] = al["canonical_title"]
            updated_cnt += 1

            # Alert if an ongoing/releasing anime dropped a newer episode not yet owned!
            new_aired = int(al["aired_episodes"] or 0)
            owned_set = set(match["owned_episodes"])
            if new_aired > 0 and (new_aired not in owned_set) and (al["airing_status"] == "releasing" or (prev_aired > 0 and new_aired > prev_aired)):
                newly_aired_alerts.append(f"{al['canonical_title']} Ep {new_aired}")
                prev_img = f"/api/preview?file={poster_file}" if poster_file else ""
                pid = runner.db.create_proposal(
                    dedup_key=f"aniradar:new_ep:{item['id']}:{new_aired}",
                    run_id=run_id,
                    agent_id="aniradar",
                    target_app="kiri",
                    action_type="anime_queue_dispatch",
                    title=f"New Episode Out → {al['canonical_title']} Ep {new_aired}",
                    summary=(
                        f"{al['canonical_title']} ({al['season_label'] or al['airing_status']}) has Episode {new_aired} aired "
                        f"and you own {len(owned_set)}/{new_aired}. Approve to hand straight to AniDispatch for Kiri verification."
                    ),
                    confidence=0.94,
                    verify_note="Confirmed live via AniList GraphQL airing schedule.",
                    risk_level="low",
                    preview_image=prev_img,
                    before={"anime": al["canonical_title"], "owned_episodes": sorted(owned_set)[-6:], "aired": new_aired},
                    after={"action": "Hand off Episode " + str(new_aired) + " to AniDispatch (Kiri verifier)"},
                    payload={"watch_id": item["id"], "canonical_title": al["canonical_title"], "episode": new_aired},
                )
                if pid:
                    created += 1

        runner.db.update_anime_watch(item["id"], patch)
        time.sleep(0.32)

    cursor["idx"] = (start_idx + scanned) % max(1, len(watchlist))
    trace.append({"step": "anilist_sync", "checked": scanned, "updated": updated_cnt, "new_drops": newly_aired_alerts})
    summary = (
        f"Tracked {scanned}/{len(watchlist)} active anime via AniList ({updated_cnt} updated, "
        f"{len(newly_aired_alerts)} airing drop(s), {created} new proposal(s))."
    )
    return {
        "apps_read": ["anilist", "mflix"],
        "items_scanned": scanned,
        "proposals_created": created,
        "summary": summary,
        "trace": trace,
        "cursor": cursor,
    }


# =============================================================================
# ANIME AGENT 2: ANISCOUT (Name Sanitizer + MFlix Cross-Check & Poster Fixer)
# =============================================================================
def run_aniscout(runner: Any, agent: Dict[str, Any], run_id: str, net_snap: Dict[str, Any]) -> Dict[str, Any]:
    trace: List[Dict[str, Any]] = []
    watchlist = [
        x for x in runner.db.list_anime_watchlist()
        if x["track_status"] in ("tracking", "watching")
    ]
    if not watchlist:
        return {
            "apps_read": ["kiri", "anilist", "mflix"],
            "items_scanned": 0,
            "proposals_created": 0,
            "summary": "No active anime in AniRadar list to sanitize yet.",
            "trace": [],
        }

    kiri_anime = _load_kiri_anime()
    mflix_rows, wmap = _load_mflix_anime_snapshot()
    kiri_done, kiri_part = _scan_kiri_anime_dir()

    limit = max(1, min(8, int(agent["batch_size"])))
    # Prioritize unsanitized entries first, then check MFlix hygiene on the rest
    ordered = sorted(watchlist, key=lambda x: (1 if x["sanitized"] else 0, x["updated_at"]))

    scanned = 0
    created = 0
    sanitized_now = 0

    for item in ordered[:limit]:
        scanned += 1
        raw_t = item["raw_title"]

        # 1. Kiri Lexicon spell guard
        kiri_fixed = raw_t
        spell_changed = False
        if kiri_anime and hasattr(kiri_anime, "spell_check_title"):
            try:
                sp = kiri_anime.spell_check_title(raw_t) or {}
                if sp.get("corrected"):
                    kiri_fixed = str(sp["corrected"])
                    spell_changed = bool(sp.get("was_corrected"))
            except Exception:
                pass

        # 2. AniList canonical verification
        al = _anilist_lookup(kiri_fixed)
        canonical = (al or {}).get("canonical_title") or kiri_fixed
        poster_url = (al or {}).get("poster_url") or item.get("poster_url") or ""
        anilist_id = (al or {}).get("anilist_id") or item.get("anilist_id")
        poster_file = _cache_poster(poster_url, f"{anilist_id or canonical}") if poster_url else item.get("poster_file", "")

        # Update tracked anime entry with sanitized exact title & ownership
        updated_item = dict(item)
        updated_item["canonical_title"] = canonical
        match = _match_mflix_and_kiri_for_watch(updated_item, mflix_rows, kiri_done, kiri_part, wmap)

        patch: Dict[str, Any] = {
            "canonical_title": canonical,
            "sanitized": True,
            "owned_episodes": match["owned_episodes"],
            "partial_episodes": match["partial_episodes"],
            "watched_episodes": max(int(item.get("watched_episodes") or 0), match["watched_count"]),
        }
        if al:
            patch.update({
                "anilist_id": anilist_id,
                "airing_status": al["airing_status"],
                "total_episodes": al["total_episodes"],
                "aired_episodes": al["aired_episodes"],
                "next_airing_ep": al["next_airing_ep"],
                "next_airing_at": al["next_airing_at"],
                "season_label": al["season_label"],
                "poster_url": poster_url,
                "poster_file": poster_file,
            })
        runner.db.update_anime_watch(item["id"], patch)
        sanitized_now += 1
        trace.append({
            "step": "sanitize",
            "raw": raw_t,
            "canonical": canonical,
            "spell_guard": spell_changed,
            "mflix_eps": len(match["owned_episodes"]),
        })

        # 3. Cross-check matched MFlix rows: fix misspelled series_name and/or missing poster_path + anilist_id!
        m_rows = match["matched_mflix_rows"]
        if m_rows and (poster_url or canonical):
            cur_series = str(m_rows[0].get("series_name") or "")
            missing_posters = sum(1 for r in m_rows if not (r.get("poster_path") or "").strip())
            needs_rename = bool(cur_series and cur_series != canonical)
            needs_anilist = bool(anilist_id and any(not r.get("anilist_id") for r in m_rows))

            if needs_rename or missing_posters > 0 or needs_anilist:
                changes = []
                if needs_rename:
                    changes.append(f"fix spelling '{cur_series}' → '{canonical}'")
                if missing_posters > 0 and poster_url:
                    changes.append(f"attach AniList poster to {missing_posters} episode(s)")
                if needs_anilist:
                    changes.append(f"link AniList #{anilist_id}")

                row_ids = [int(r["id"]) for r in m_rows]
                prev_img = f"/api/preview?file={poster_file}" if poster_file else ""
                sim = _title_sim(cur_series or raw_t, canonical)
                pid = runner.db.create_proposal(
                    dedup_key=f"aniscout:mflix_meta:{item['id']}:{hashlib.md5((canonical + poster_url).encode()).hexdigest()[:8]}",
                    run_id=run_id,
                    agent_id="aniscout",
                    target_app="mflix",
                    action_type="anime_update_mflix_meta",
                    title=f"Sanitize MFlix Series → {canonical[:46]} ({len(row_ids)} eps)",
                    summary="Cross-checked with AniList & Kiri Title Guard: " + "; ".join(changes) + ".",
                    confidence=round(min(0.97, max(0.74, sim)), 2),
                    verify_note=(
                        f"Matched {len(row_ids)} MFlix DB rows for '{cur_series}'. "
                        "Updates SQLite metadata/poster ONLY — video files untouched, 1-click Rollback ready."
                    ),
                    risk_level="low",
                    preview_image=prev_img,
                    before={
                        "series_name": cur_series or "(unset)",
                        "episodes_in_mflix": len(row_ids),
                        "missing_posters": missing_posters,
                        "anilist_id": m_rows[0].get("anilist_id"),
                    },
                    after={
                        "series_name": canonical,
                        "poster_source": "AniList CDN",
                        "anilist_id": anilist_id,
                        "episodes_updated": len(row_ids),
                    },
                    payload={
                        "row_ids": row_ids,
                        "series_name": canonical,
                        "poster_path": poster_url,
                        "anilist_id": anilist_id,
                    },
                )
                if pid:
                    created += 1
        time.sleep(0.32)

    summary = f"Sanitized {sanitized_now} tracked anime name(s) via Kiri + AniList and staged {created} MFlix metadata/poster fix(es)."
    return {
        "apps_read": ["kiri", "anilist", "mflix"],
        "items_scanned": scanned,
        "proposals_created": created,
        "summary": summary,
        "trace": trace,
    }


# =============================================================================
# ANIME AGENT 3: ANIDISPATCH (Kiri Anime Stream Verifier & Fast-Net Fetcher)
# =============================================================================
def run_anidispatch(runner: Any, agent: Dict[str, Any], run_id: str, net_snap: Dict[str, Any]) -> Dict[str, Any]:
    trace: List[Dict[str, Any]] = []
    kiri_anime = _load_kiri_anime()
    if kiri_anime is None:
        return {
            "apps_read": ["kiri"],
            "items_scanned": 0,
            "proposals_created": 0,
            "summary": "Kiri anime_engine could not be imported.",
            "trace": [{"step": "import_failed"}],
        }

    extractor = kiri_anime.AnimeHeavenExtractor()
    net_tier = net_snap.get("tier", "offline")
    mbps = net_snap.get("mbps", 0)

    watchlist = [
        x for x in runner.db.list_anime_watchlist()
        if x["track_status"] in ("tracking", "watching")
    ]
    _, kiri_part = _scan_kiri_anime_dir()

    limit = max(1, min(4, int(agent["batch_size"])))
    scanned = 0
    created = 0

    # 1. Check stalled .aria2 partials in ~/Downloads/Kiri/Anime first!
    for kp in kiri_part[:2]:
        if created >= limit:
            break
        scanned += 1
        s_title = kp["series_guess"]
        ep = kp.get("episode") or "latest"
        shows = extractor.search(s_title)
        if not shows:
            trace.append({"step": "partial_not_found", "series": s_title, "ep": ep})
            continue
        show = shows[0]
        stream = extractor.extract_direct_stream(show["id"], ep)
        passed, verdict = kiri_anime.evaluate_anime_stream(stream)
        if passed and stream:
            size_mb = round((stream.get("file_size") or 0) / 1_048_576, 1)
            pid = runner.db.create_proposal(
                dedup_key=f"anidispatch:resume:{kp['name']}",
                run_id=run_id,
                agent_id="anidispatch",
                target_app="kiri",
                action_type="anime_download_kiri",
                title=f"Resume Stalled Partial → {show['title'][:42]} Ep {stream['episode_number']}",
                summary=(
                    f"Detected stalled .aria2 partial ({kp['size_mb']} MB on disk, {kp['age_hours']}h old). "
                    f"Verified fresh Kiri MP4 mirror ({size_mb} MB) — approve to resume cleanly via 8x aria2c."
                ),
                confidence=0.91,
                verify_note=(
                    f"{verdict} • Current net: {net_tier.upper()} ({mbps} Mbps). "
                    + ("Fast window active — ready to resume immediately!" if net_tier == "fast" else "Recommend approving during Fast TelOne window (or force-start).")
                ),
                risk_level="low",
                before={"partial_file": kp["name"], "on_disk_mb": kp["size_mb"], "status": "Stalled (.aria2)"},
                after={"action": "Resume via aria2c -c (8x)", "dest": str(KIRI_ANIME_DIR / kp["name"]), "full_size_mb": size_mb},
                payload={
                    "stream_url": stream["stream_url"],
                    "referer": stream["referer"],
                    "filename": kp["name"],
                    "anime_title": show["title"],
                    "episode": stream["episode_number"],
                    "file_size": stream.get("file_size") or 0,
                    "is_resume": True,
                },
            )
            if pid:
                created += 1
        time.sleep(0.35)

    # 2. Fetch next missing episode for sanitized tracked anime!
    sanitized_with_missing = [
        x for x in watchlist
        if x["sanitized"] and x["missing_episodes"]
    ]
    for item in sanitized_with_missing:
        if created >= limit:
            break
        scanned += 1
        canonical = item["canonical_title"] or item["raw_title"]
        next_ep = item["missing_episodes"][0]
        shows = extractor.search(canonical)
        if not shows and item["raw_title"] != canonical:
            shows = extractor.search(item["raw_title"])
        if not shows:
            trace.append({"step": "kiri_no_match", "anime": canonical, "ep": next_ep})
            continue
        show = shows[0]
        stream = extractor.extract_direct_stream(show["id"], next_ep)
        passed, verdict = kiri_anime.evaluate_anime_stream(stream)
        trace.append({"step": "kiri_verify", "anime": canonical, "ep": next_ep, "passed": passed, "verdict": verdict})
        if not (passed and stream):
            continue

        ep_num = stream["episode_number"]
        ep_pad = str(ep_num).zfill(2) if str(ep_num).isdigit() else str(ep_num)
        clean_slug = re.sub(r"[^a-zA-Z0-9_\-]+", "_", canonical).strip("_") or "Anime"
        fname = f"{clean_slug}_EP{ep_pad}_1080p.mp4"
        size_mb = round((stream.get("file_size") or 0) / 1_048_576, 1)
        prev_img = item.get("poster_preview") or ""

        pid = runner.db.create_proposal(
            dedup_key=f"anidispatch:ep:{item['id']}:{ep_num}",
            run_id=run_id,
            agent_id="anidispatch",
            target_app="kiri",
            action_type="anime_download_kiri",
            title=f"Kiri Fetch → {canonical[:46]} Ep {ep_num}",
            summary=(
                f"Sanitized by AniScout → verified direct MP4 on AnimeHeaven ({size_mb or '?'} MB). "
                f"You own {len(item['owned_episodes'])}/{item['aired_episodes'] or item['total_episodes'] or '?'} aired episodes."
            ),
            confidence=0.90,
            verify_note=(
                f"{verdict} • Net: {net_tier.upper()} ({mbps} Mbps). "
                + ("Fast window ready!" if net_tier == "fast" else "Downloads wait for Fast window unless you explicitly approve.")
            ),
            risk_level="medium" if net_tier != "fast" else "low",
            preview_image=prev_img,
            before={"anime": canonical, "episode": ep_num, "status": "Aired & Missing Locally"},
            after={"engine": "Kiri Anime → aria2c 8x", "filename": fname, "size_mb": size_mb, "dest": "~/Downloads/Kiri/Anime"},
            payload={
                "watch_id": item["id"],
                "stream_url": stream["stream_url"],
                "referer": stream["referer"],
                "filename": fname,
                "anime_title": canonical,
                "episode": ep_num,
                "file_size": stream.get("file_size") or 0,
            },
        )
        if pid:
            created += 1
        time.sleep(0.35)

    summary = (
        f"Verified {scanned} anime target(s) via Kiri Engine (net={net_tier} @ {mbps} Mbps) "
        f"and staged {created} clean direct-MP4 download proposal(s)."
    )
    return {
        "apps_read": ["kiri", "mflix"],
        "items_scanned": scanned,
        "proposals_created": created,
        "summary": summary,
        "trace": trace,
    }


# =============================================================================
# ANIME AGENT 4: ANIARCHIVIST (Episode Organizer & Messy Filename Cleaner)
# =============================================================================
def run_aniarchivist(runner: Any, agent: Dict[str, Any], run_id: str, net_snap: Dict[str, Any]) -> Dict[str, Any]:
    trace: List[Dict[str, Any]] = []
    limit = max(1, min(10, int(agent["batch_size"])))
    scanned = 0
    created = 0

    watchlist = runner.db.list_anime_watchlist()
    mflix_rows, _ = _load_mflix_anime_snapshot()
    kiri_done, _ = _scan_kiri_anime_dir()

    def _canonical_for(raw_name: str) -> str:
        best_c, best_s = raw_name, 0.0
        for w in watchlist:
            for cand in (w["canonical_title"], w["raw_title"]):
                sc = _title_sim(raw_name, cand)
                if sc > best_s:
                    best_s = sc
                    best_c = w["canonical_title"] or w["raw_title"]
        return best_c if best_s >= 0.72 else raw_name

    def _safe_fs(name: str) -> str:
        s = re.sub(r'[<>:"/\\|?*]+', "", name).strip(". ")
        return re.sub(r"\s{2,}", " ", s) or "Anime"

    # 1. Completed downloads waiting in ~/Downloads/Kiri/Anime/ -> Move to /mnt/ssd_e/mflix/<Series>/
    for kf in kiri_done:
        if created >= limit:
            break
        scanned += 1
        src = Path(kf["path"])
        canon = _canonical_for(kf["series_guess"])
        ep = kf.get("episode") or 1
        clean_dir = MFLIX_SSD_DIR / _safe_fs(canon)
        clean_name = f"{_safe_fs(canon)} - S01E{int(ep):02d}{src.suffix.lower()}"
        dest = clean_dir / clean_name
        if dest.exists():
            continue

        pid = runner.db.create_proposal(
            dedup_key=f"aniarchivist:import:{src.name}",
            run_id=run_id,
            agent_id="aniarchivist",
            target_app="mflix",
            action_type="anime_organize_file",
            title=f"Organize Download → {clean_name[:56]}",
            summary=f"Move completed Kiri download ({kf['size_mb']} MB) into MFlix SSD library folder '{clean_dir.name}/'.",
            confidence=0.92,
            verify_note="Non-destructive move (never deletes). 1-click Rollback moves the file right back.",
            risk_level="low",
            before={"location": "~/Downloads/Kiri/Anime", "filename": src.name},
            after={"location": f"/mnt/ssd_e/mflix/{clean_dir.name}", "filename": clean_name},
            payload={"mode": "move_import", "src_path": str(src), "dest_path": str(dest), "series_name": canon, "season": 1, "episode": int(ep)},
        )
        if pid:
            created += 1

    # 2. Messy release-tagged filenames already inside /mnt/ssd_e/mflix/ (update file + mflix.db atomically!)
    for r in mflix_rows:
        if created >= limit:
            break
        fp_str = str(r.get("file_path") or "")
        if not fp_str or not os.path.isfile(fp_str):
            continue
        p = Path(fp_str)
        scanned += 1
        if not MESSY_FILENAME_RE.search(p.name):
            continue
        series_raw = str(r.get("series_name") or p.parent.name or "Anime")
        canon = _canonical_for(series_raw)
        season = int(r.get("season") or 1)
        ep = r.get("episode") or _parse_episode_from_filename(p.name) or 1
        clean_name = f"{_safe_fs(canon)} - S{season:02d}E{int(ep):02d}{p.suffix.lower()}"
        dest = p.parent / clean_name
        if dest == p or dest.exists():
            continue

        pid = runner.db.create_proposal(
            dedup_key=f"aniarchivist:clean:{r['id']}:{clean_name}",
            run_id=run_id,
            agent_id="aniarchivist",
            target_app="mflix",
            action_type="anime_organize_file",
            title=f"Clean Filename → {clean_name[:56]}",
            summary=f"Strip messy release tags from '{p.name[:68]}' and update MFlix DB file_path in lockstep.",
            confidence=0.95,
            verify_note="Renames in-place inside the same folder & updates mflix.db.movies.file_path. 1-click Rollback restores exact old name.",
            risk_level="low",
            before={"movie_id": r["id"], "filename": p.name},
            after={"movie_id": r["id"], "filename": clean_name, "mflix_title": f"{canon} - S{season:02d}E{int(ep):02d}"},
            payload={
                "mode": "rename_in_place",
                "movie_id": int(r["id"]),
                "src_path": str(p),
                "dest_path": str(dest),
                "new_title": f"{canon} - S{season:02d}E{int(ep):02d}",
            },
        )
        if pid:
            created += 1

    # 3. Season gap audit (0 tokens, recorded cleanly in trace)
    gaps: List[str] = []
    for w in watchlist:
        owned = w.get("owned_episodes") or []
        if len(owned) >= 2:
            mx = max(owned)
            missing_mid = [e for e in range(1, mx) if e not in set(owned)]
            if missing_mid:
                gaps.append(f"{w['canonical_title']}: missing Ep {missing_mid}")
    trace.append({"step": "organize_audit", "kiri_completed": len(kiri_done), "mflix_scanned": len(mflix_rows), "season_gaps": gaps})

    summary = (
        f"Audited {scanned} anime files across Kiri & MFlix SSD; staged {created} clean filename/organization proposal(s)"
        + (f"; detected {len(gaps)} season gap(s)." if gaps else ".")
    )
    return {
        "apps_read": ["mflix", "kiri"],
        "items_scanned": scanned,
        "proposals_created": created,
        "summary": summary,
        "trace": trace,
    }


# =============================================================================
# ANIME AGENT 5: ANICURATOR (Watchlist & Watch Progress Keeper)
# =============================================================================
def run_anicurator(runner: Any, agent: Dict[str, Any], run_id: str, net_snap: Dict[str, Any]) -> Dict[str, Any]:
    trace: List[Dict[str, Any]] = []
    watchlist = runner.db.list_anime_watchlist()
    if not watchlist:
        return {
            "apps_read": ["mflix"],
            "items_scanned": 0,
            "proposals_created": 0,
            "summary": "No tracked anime in AniRadar yet — add or import anime first.",
            "trace": [],
        }

    mflix_rows, wmap = _load_mflix_anime_snapshot()
    kiri_done, kiri_part = _scan_kiri_anime_dir()

    scanned = 0
    created = 0
    synced = 0

    for item in watchlist:
        scanned += 1
        match = _match_mflix_and_kiri_for_watch(item, mflix_rows, kiri_done, kiri_part, wmap)
        watched_now = match["watched_count"]
        owned_now = match["owned_episodes"]
        if watched_now != item["watched_episodes"] or owned_now != item["owned_episodes"]:
            runner.db.update_anime_watch(
                item["id"],
                {
                    "owned_episodes": owned_now,
                    "partial_episodes": match["partial_episodes"],
                    "watched_episodes": max(watched_now, item["watched_episodes"]),
                },
            )
            synced += 1

        # Milestone 1: Started watching a 'tracking' anime -> propose moving to 'watching'
        if item["track_status"] == "tracking" and watched_now > 0:
            pid = runner.db.create_proposal(
                dedup_key=f"anicurator:start_watching:{item['id']}",
                run_id=run_id,
                agent_id="anicurator",
                target_app="mcrcore",
                action_type="anime_update_watch_status",
                title=f"Mark Watching → {item['canonical_title'][:50]} ({watched_now} eps watched)",
                summary=f"Detected {watched_now} watched episode(s) in MFlix watch_progress — move status from 'tracking' to 'watching'.",
                confidence=0.96,
                verify_note="Grounded directly in MFlix watch_progress.",
                risk_level="low",
                preview_image=item.get("poster_preview") or "",
                before={"anime": item["canonical_title"], "track_status": item["track_status"], "watched": item["watched_episodes"]},
                after={"anime": item["canonical_title"], "track_status": "watching", "watched": watched_now},
                payload={"watch_id": item["id"], "track_status": "watching", "watched_episodes": watched_now},
            )
            if pid:
                created += 1

        # Milestone 2: Finished all episodes of a FINISHED anime -> propose marking 'completed'
        tot = item.get("total_episodes") or item.get("aired_episodes") or 0
        if item["track_status"] in ("tracking", "watching") and item.get("airing_status") == "finished" and tot > 0 and watched_now >= tot:
            pid = runner.db.create_proposal(
                dedup_key=f"anicurator:complete:{item['id']}:{tot}",
                run_id=run_id,
                agent_id="anicurator",
                target_app="mcrcore",
                action_type="anime_update_watch_status",
                title=f"Mark Completed 🎉 → {item['canonical_title'][:48]} ({watched_now}/{tot})",
                summary=f"You finished all {tot} episodes in MFlix! Mark as completed so AniRadar & AniDispatch stop polling it.",
                confidence=0.97,
                verify_note="All episodes reached >=75% playback in MFlix watch_progress.",
                risk_level="low",
                preview_image=item.get("poster_preview") or "",
                before={"anime": item["canonical_title"], "track_status": item["track_status"], "watched": watched_now},
                after={"anime": item["canonical_title"], "track_status": "completed", "watched": watched_now},
                payload={"watch_id": item["id"], "track_status": "completed", "watched_episodes": watched_now},
            )
            if pid:
                created += 1

    trace.append({"step": "progress_sync", "tracked": len(watchlist), "synced": synced, "proposals": created})
    summary = f"Synced MFlix watch_progress across {scanned} tracked anime ({synced} updated) and staged {created} watchlist status update(s)."
    return {
        "apps_read": ["mflix"],
        "items_scanned": scanned,
        "proposals_created": created,
        "summary": summary,
        "trace": trace,
    }


# =============================================================================
# EXECUTIVE MANAGER 1: OVERSEER (Fleet Operations & Watchdog Manager)
# =============================================================================
def run_overseer(runner: Any, agent: Dict[str, Any], run_id: str, net_snap: Dict[str, Any]) -> Dict[str, Any]:
    trace: List[Dict[str, Any]] = []
    matrix = runner.db.agent_health_matrix()
    watchlist = runner.db.list_anime_watchlist()
    focus = get_mread_focus_dashboard(runner.db)
    _, kiri_part = _scan_kiri_anime_dir()

    notices_made = 0
    created = 0
    findings: List[str] = []

    # 1. Check for worker errors
    for row in matrix:
        if row["id"] in ("overseer", "auditor"):
            continue
        if row["last_status"] == "error":
            findings.append(f"{row['name']} last run errored")
            nid = runner.db.create_executive_notice(
                dedup_key=f"overseer:err:{row['id']}",
                agent_id="overseer",
                severity="alert",
                title=f"Worker Error Detected: {row['name']}",
                body=f"{row['name']} ({row['mailbox']} mailbox) ended its last run with an error ({row['err_runs']} total error run(s)). Inspect Traces or pause it temporarily.",
                related_agent=row["id"],
            )
            if nid:
                notices_made += 1

        # 2. Check full calm inbox caps blocking a worker
        if row["enabled"] and row["pending"] >= row["pending_cap"]:
            findings.append(f"{row['name']} inbox cap reached ({row['pending']}/{row['pending_cap']})")
            nid = runner.db.create_executive_notice(
                dedup_key=f"overseer:cap:{row['id']}:{row['pending']}",
                agent_id="overseer",
                severity="info",
                title=f"{row['name']} Paused Politely ({row['pending']}/{row['pending_cap']} Waiting)",
                body=f"Your {row['mailbox'].upper()} Mailbox has {row['pending']} unreviewed cards from {row['name']}. Review a few to let it resume patiently.",
                related_agent=row["id"],
            )
            if nid:
                notices_made += 1

    # 3. Check stalled .aria2 anime partials in ~/Downloads/Kiri/Anime
    for kp in kiri_part:
        if kp["age_hours"] >= 2.0:
            findings.append(f"Stalled partial: {kp['name']} ({kp['size_mb']} MB)")
            pid = runner.db.create_proposal(
                dedup_key=f"overseer:wake_dispatch_partial:{kp['name']}",
                run_id=run_id,
                agent_id="overseer",
                target_app="mcrcore",
                action_type="exec_run_agent",
                title=f"Recommended Action → Wake AniDispatch for Stalled {kp['series_guess'][:32]} Ep {kp['episode'] or '?'}",
                summary=f"Found {kp['size_mb']} MB stalled .aria2 partial sitting untouched for {kp['age_hours']}h in ~/Downloads/Kiri/Anime/. Approve to run AniDispatch now.",
                confidence=0.92,
                verify_note="Executive recommendation (Tier 1) — runs AniDispatch to verify a fresh Kiri resume URL.",
                risk_level="low",
                before={"file": kp["name"], "status": f"Stalled ({kp['age_hours']}h old)"},
                after={"action": "Run AniDispatch micro-batch", "goal": "Stage clean 8x aria2c resume card"},
                payload={"target_agent_id": "anidispatch"},
            )
            if pid:
                created += 1
            nid = runner.db.create_executive_notice(
                dedup_key=f"overseer:partial:{kp['name']}",
                agent_id="overseer",
                severity="watch",
                title=f"Stalled Anime Download: {kp['series_guess']} ({kp['size_mb']} MB)",
                body=f"'{kp['name']}' has an unfinished .aria2 marker from {kp['age_hours']}h ago. Approve the Executive action card below to wake AniDispatch.",
                related_agent="anidispatch",
                proposal_id=pid or "",
            )
            if nid:
                notices_made += 1

    # 4. Check Active Zwanane Focus Courses with ZERO StudyVault diagrams!
    empty_focus = [c for c in (focus.get("courses") or []) if c["vault_diagrams"] == 0 and c["pending_diagrams"] == 0]
    if empty_focus:
        codes = ", ".join(c["code"] for c in empty_focus)
        findings.append(f"Active Focus courses missing visuals: {codes}")
        pid = runner.db.create_proposal(
            dedup_key=f"overseer:atlas_focus_gap:{codes}",
            run_id=run_id,
            agent_id="overseer",
            target_app="mcrcore",
            action_type="exec_run_agent",
            title=f"Recommended Action → Wake Atlas for Active Focus Courses ({codes})",
            summary=f"{len(empty_focus)} active Zwanane Focus Room course(s) currently have 0 diagrams in StudyVault. Approve to wake Atlas's multi-source curator.",
            confidence=0.94,
            verify_note="Strictly fetches for active Zwanane Focus courses across Openverse, Wikipedia, Wikimedia & Local Schematics.",
            risk_level="low",
            before={"empty_focus_courses": codes, "vault_diagrams": 0},
            after={"action": "Wake Atlas (mRead Mailbox)", "sources": "Openverse + Wikipedia + Wikimedia + Schematic"},
            payload={"target_agent_id": "atlas"},
        )
        if pid:
            created += 1
        nid = runner.db.create_executive_notice(
            dedup_key=f"overseer:focus_gap:{codes}",
            agent_id="overseer",
            severity="watch",
            title=f"Zwanane Focus Coverage Gap: {codes}",
            body=f"Active Focus Room courses ({codes}) have 0 StudyVault diagrams yet while {focus.get('legacy_skipped', 0)} legacy courses are cleanly ignored.",
            related_agent="atlas",
            proposal_id=pid or "",
        )
        if nid:
            notices_made += 1

    # 5. Fast TelOne Window Alert when tracked anime need episodes!
    missing_anime = [w for w in watchlist if w["track_status"] in ("tracking", "watching") and w["missing_episodes"]]
    if net_snap.get("tier") == "fast" and missing_anime:
        findings.append(f"Fast TelOne window ({net_snap.get('mbps')} Mbps) with {len(missing_anime)} anime needing episodes")
        pid = runner.db.create_proposal(
            dedup_key=f"overseer:fast_net_anime:{datetime.now().strftime('%Y-%m-%d-%H')}",
            run_id=run_id,
            agent_id="overseer",
            target_app="mcrcore",
            action_type="exec_run_agent",
            title=f"Fast Network Window ({net_snap.get('mbps')} Mbps) → Run AniDispatch",
            summary=f"TelOne link is FAST right now and {len(missing_anime)} tracked anime have missing aired episodes. Approve to let AniDispatch verify Kiri streams.",
            confidence=0.93,
            verify_note="Only stages verified MP4 cards — downloads still wait for your click.",
            risk_level="low",
            before={"network": f"FAST ({net_snap.get('mbps')} Mbps)", "anime_needing_eps": len(missing_anime)},
            after={"action": "Run AniDispatch (Anime Mailbox)"},
            payload={"target_agent_id": "anidispatch"},
        )
        if pid:
            created += 1
        nid = runner.db.create_executive_notice(
            dedup_key=f"overseer:fast_window:{datetime.now().strftime('%Y-%m-%d-%H')}",
            agent_id="overseer",
            severity="opportunity",
            title=f"Fast TelOne Window Open ({net_snap.get('mbps')} Mbps)!",
            body=f"{len(missing_anime)} tracked anime have missing episodes ready for Kiri verification.",
            related_agent="anidispatch",
            proposal_id=pid or "",
        )
        if nid:
            notices_made += 1

    # Always write a crisp daily routine checkup if fleet is clean
    if not findings:
        nid = runner.db.create_executive_notice(
            dedup_key=f"overseer:all_clear:{datetime.now().strftime('%Y-%m-%d')}",
            agent_id="overseer",
            severity="info",
            title="Routine Fleet Checkup: All 10 Worker Agents Healthy",
            body=f"Zero errors, zero stalled inbox bottlenecks, and TelOne link is {net_snap.get('tier', 'unknown').upper()} ({net_snap.get('mbps', 0)} Mbps).",
            related_agent="",
        )
        if nid:
            notices_made += 1

    trace.append({"step": "fleet_checkup", "agents_inspected": len(matrix), "findings": findings, "notices": notices_made})
    summary = f"Inspected {len(matrix)} agents, {len(kiri_part)} partial download(s), and {focus.get('active_count', 0)} Focus courses → {notices_made} briefing(s), {created} recommended action(s)."
    return {
        "apps_read": ["mcrcore", "kiri", "mflix", "zwanane"],
        "items_scanned": len(matrix) + len(kiri_part) + len(focus.get("courses") or []),
        "proposals_created": created,
        "summary": summary,
        "trace": trace,
    }


# =============================================================================
# EXECUTIVE MANAGER 2: AUDITOR (Quality, Flag Notes & Policy Director)
# =============================================================================
def run_auditor(runner: Any, agent: Dict[str, Any], run_id: str, net_snap: Dict[str, Any]) -> Dict[str, Any]:
    trace: List[Dict[str, Any]] = []
    matrix = runner.db.agent_health_matrix()
    flag_m = runner.db.flag_metrics()
    tok = runner.db.token_summary_today()

    notices_made = 0
    created = 0
    audited = 0

    for row in matrix:
        if row["id"] in ("overseer", "auditor"):
            continue
        audited += 1
        ag_full = runner.db.get_agent(row["id"])
        if not ag_full:
            continue
        fl = row["flags"]
        decided = row["applied"] + row["rejected"]

        # 1. High Red/Yellow flags or low approval ratio -> Recommend reducing batch size / tuning!
        if fl["red"] >= 2 or (decided >= 5 and row["approval_pct"] < 60.0):
            new_batch = max(2, int(ag_full["batch_size"]) - 2)
            pid = runner.db.create_proposal(
                dedup_key=f"auditor:tune_batch:{row['id']}:{new_batch}:{fl['red']}",
                run_id=run_id,
                agent_id="auditor",
                target_app="mcrcore",
                action_type="exec_apply_policy",
                title=f"Policy Tune → Trim {row['name']} Batch ({ag_full['batch_size']} → {new_batch})",
                summary=(
                    f"{row['name']} has {fl['red']}🔴 Red flag(s) and {row['approval_pct']}% approval across {decided} card(s). "
                    "Trimming its batch size slows it down until you address its Flag Notes."
                ),
                confidence=0.89,
                verify_note="Adjusts MCR Core agent policy only — 1-click Rollback restores exact prior batch_size.",
                risk_level="low",
                before={"agent": row["name"], "batch_size": ag_full["batch_size"], "red_flags": fl["red"], "approval_pct": row["approval_pct"]},
                after={"agent": row["name"], "batch_size": new_batch},
                payload={"target_agent_id": row["id"], "patch": {"batch_size": new_batch}},
            )
            if pid:
                created += 1
            nid = runner.db.create_executive_notice(
                dedup_key=f"auditor:flag_alert:{row['id']}:{fl['red']}",
                agent_id="auditor",
                severity="alert",
                title=f"Quality Review Needed for {row['name']} ({fl['red']}🔴 / {row['approval_pct']}%)",
                body=f"{row['name']} triggered quality thresholds. Review its open Flag Notes in Operator Console or approve the batch trim.",
                related_agent=row["id"],
                proposal_id=pid or "",
            )
            if nid:
                notices_made += 1

        # 2. Star performers (>= 5 applied & >= 85% approval, 0 red flags)
        elif row["applied"] >= 5 and row["approval_pct"] >= 85.0 and fl["red"] == 0:
            nid = runner.db.create_executive_notice(
                dedup_key=f"auditor:star:{row['id']}:{row['applied']//10}",
                agent_id="auditor",
                severity="info",
                title=f"Top Performer: {row['name']} ({row['applied']} Applied • {row['approval_pct']}% Accuracy)",
                body=f"{row['name']} is delivering clean, high-trust proposals in the {row['mailbox'].upper()} Mailbox with 0 open Red flags.",
                related_agent=row["id"],
            )
            if nid:
                notices_made += 1

    # 3. Groq Daily Token Spend Audit
    cap = max(1, int(tok.get("global_daily_cap") or 50000))
    used = int(tok.get("tokens_today") or 0)
    pct_used = round((used / cap) * 100.0, 1)
    if pct_used >= 75.0:
        nid = runner.db.create_executive_notice(
            dedup_key=f"auditor:tok_high:{datetime.now().strftime('%Y-%m-%d')}",
            agent_id="auditor",
            severity="watch",
            title=f"Groq Token Pace at {pct_used}% ({used:,} / {cap:,})",
            body="Approaching today's hard daily Groq token ceiling. Offline agents (AniArchivist, AniCurator, Overseer, Auditor, Atlas Local Schematic) continue at 0 tokens.",
            related_agent="",
        )
        if nid:
            notices_made += 1
    else:
        nid = runner.db.create_executive_notice(
            dedup_key=f"auditor:quality_digest:{datetime.now().strftime('%Y-%m-%d')}",
            agent_id="auditor",
            severity="info",
            title=f"Daily Quality Audit: {flag_m.get('quality_score_pct', 100)}% Fleet Score • {pct_used}% Token Cap Used",
            body=(
                f"Open flags: {flag_m['open_totals']['green']}🟢 {flag_m['open_totals']['yellow']}🟡 {flag_m['open_totals']['red']}🔴. "
                f"Groq spend today: {used:,}/{cap:,} tokens (${tok.get('est_cost_today_usd', 0):.4f})."
            ),
            related_agent="",
        )
        if nid:
            notices_made += 1

    trace.append({"step": "quality_audit", "agents_audited": audited, "quality_pct": flag_m.get("quality_score_pct"), "tok_pct": pct_used})
    summary = f"Audited {audited} specialist(s), flag score {flag_m.get('quality_score_pct', 100)}%, token pace {pct_used}% → {notices_made} notice(s), {created} policy recommendation(s)."
    return {
        "apps_read": ["mcrcore"],
        "items_scanned": audited,
        "proposals_created": created,
        "summary": summary,
        "trace": trace,
    }


# =============================================================================
# AUTHORIZED WRITE-BACK & ROLLBACK EXECUTORS FOR ANIME & EXECUTIVE PROPOSALS
# =============================================================================
def execute_anime_or_exec_action(runner: Any, act: str, payload: Dict[str, Any]) -> Tuple[bool, str, Dict[str, Any]]:
    """
    Executes an explicitly approved Anime or Executive proposal and returns
    (ok, error_or_msg, rollback_dict).
    """
    # 1. AniScout: Sanitize MFlix series_name, poster_path & anilist_id
    if act == "anime_update_mflix_meta":
        row_ids = [int(x) for x in (payload.get("row_ids") or [])]
        if not row_ids:
            return False, "No MFlix row IDs specified", {}
        conn = _rw_mflix()
        try:
            ph = ",".join("?" * len(row_ids))
            prev_rows = [
                dict(r)
                for r in conn.execute(
                    f"SELECT id, series_name, poster_path, anilist_id FROM movies WHERE id IN ({ph})",
                    row_ids,
                ).fetchall()
            ]
            if not prev_rows:
                return False, "MFlix rows not found", {}
            new_series = str(payload.get("series_name") or "").strip()
            new_poster = str(payload.get("poster_path") or "").strip()
            new_al = payload.get("anilist_id")
            for pr in prev_rows:
                conn.execute(
                    """
                    UPDATE movies SET
                        series_name = COALESCE(NULLIF(?, ''), series_name),
                        poster_path = CASE WHEN ? != '' THEN ? ELSE poster_path END,
                        anilist_id = COALESCE(?, anilist_id)
                    WHERE id = ?
                    """,
                    (new_series, new_poster, new_poster, new_al, pr["id"]),
                )
            conn.commit()
            return True, f"Updated {len(prev_rows)} MFlix rows", {
                "type": "mflix_bulk_meta",
                "rows": prev_rows,
            }
        finally:
            conn.close()

    # 2. AniRadar -> Wake AniDispatch for a newly aired episode
    if act == "anime_queue_dispatch":
        res = runner.run_agent("anidispatch", trigger="radar_handoff", ignore_pending_cap=True)
        if not res.get("ok"):
            return False, res.get("error") or "AniDispatch handoff failed", {}
        return True, res.get("summary") or "Handed off to AniDispatch", {"type": "note_only", "info": "Triggered AniDispatch scan"}

    # 3. AniDispatch -> Launch non-blocking 8x aria2c direct MP4 download into ~/Downloads/Kiri/Anime
    if act == "anime_download_kiri":
        stream_url = str(payload.get("stream_url") or "").strip()
        referer = str(payload.get("referer") or "https://animeheaven.me/gate.php").strip()
        fname = os.path.basename(str(payload.get("filename") or "anime_episode.mp4"))
        if not stream_url.startswith(("http://", "https://")):
            return False, "Invalid stream URL", {}
        KIRI_ANIME_DIR.mkdir(parents=True, exist_ok=True)
        aria_bin = shutil.which("aria2c")
        if not aria_bin:
            return False, "aria2c is not installed on this machine", {}
        log_f = PREVIEW_DIR.parent / "kiri_dispatch.log"
        cmd = [
            aria_bin,
            "-c",
            "-x", "8",
            "-s", "8",
            "-k", "1M",
            "--file-allocation=none",
            "--max-tries=5",
            "--retry-wait=3",
            f"--header=Referer: {referer}",
            f"--user-agent={BROWSER_UA}",
            "-d", str(KIRI_ANIME_DIR),
            "-o", fname,
            stream_url,
        ]
        with open(log_f, "ab") as lf:
            proc = subprocess.Popen(cmd, stdout=lf, stderr=lf, start_new_session=True)
        return True, f"Started 8x aria2c download (PID {proc.pid}) → {fname}", {
            "type": "note_only",
            "info": f"Dispatched aria2c PID {proc.pid} for {fname} into {KIRI_ANIME_DIR}",
        }

    # 4. AniArchivist -> Non-destructive move or clean rename + MFlix DB update
    if act == "anime_organize_file":
        mode = str(payload.get("mode") or "rename_in_place")
        src = Path(str(payload.get("src_path") or ""))
        dest = Path(str(payload.get("dest_path") or ""))
        if not src.is_file():
            return False, f"Source video file not found: {src}", {}
        if dest.exists() and dest.resolve() != src.resolve():
            return False, f"Destination already exists: {dest.name}", {}
        dest.parent.mkdir(parents=True, exist_ok=True)

        if mode == "rename_in_place":
            mid = int(payload["movie_id"])
            conn = _rw_mflix()
            try:
                prev = conn.execute("SELECT title, file_path FROM movies WHERE id = ?", (mid,)).fetchone()
                if not prev:
                    return False, "MFlix movie row not found", {}
                shutil.move(str(src), str(dest))
                conn.execute(
                    "UPDATE movies SET file_path = ?, title = ? WHERE id = ?",
                    (str(dest), str(payload.get("new_title") or prev["title"]), mid),
                )
                conn.commit()
                return True, f"Renamed cleanly to {dest.name}", {
                    "type": "anime_file_move",
                    "src_path": str(src),
                    "dest_path": str(dest),
                    "movie_id": mid,
                    "prev_title": prev["title"],
                    "prev_file_path": prev["file_path"],
                }
            finally:
                conn.close()
        else:
            shutil.move(str(src), str(dest))
            return True, f"Organized into {dest.parent.name}/{dest.name}", {
                "type": "anime_file_move",
                "src_path": str(src),
                "dest_path": str(dest),
            }

    # 5. AniCurator -> Update tracked anime status cleanly
    if act == "anime_update_watch_status":
        wid = str(payload.get("watch_id") or "")
        prev = runner.db.get_anime_watch(wid)
        if not prev:
            return False, "Tracked anime entry not found", {}
        runner.db.update_anime_watch(
            wid,
            {
                "track_status": payload.get("track_status", prev["track_status"]),
                "watched_episodes": int(payload.get("watched_episodes", prev["watched_episodes"])),
            },
        )
        return True, f"Updated {prev['canonical_title']} status", {
            "type": "anime_watch_status",
            "watch_id": wid,
            "prev_status": prev["track_status"],
            "prev_watched": prev["watched_episodes"],
        }

    # 6. Executive Auditor -> Apply policy patch with 1-click Rollback
    if act == "exec_apply_policy":
        target_id = str(payload.get("target_agent_id") or "")
        patch = payload.get("patch") or {}
        prev = runner.db.get_agent(target_id)
        if not prev:
            return False, f"Agent '{target_id}' not found", {}
        prev_vals = {k: prev[k] for k in patch.keys() if k in prev}
        runner.db.update_agent(target_id, patch)
        return True, f"Updated policy for {prev['name']}", {
            "type": "agent_policy",
            "target_agent_id": target_id,
            "prev_vals": prev_vals,
        }

    # 7. Executive Overseer -> Wake a specific specialist agent
    if act == "exec_run_agent":
        target_id = str(payload.get("target_agent_id") or "")
        res = runner.run_agent(target_id, trigger="executive", ignore_pending_cap=True)
        if not res.get("ok"):
            return False, res.get("error") or f"Failed to wake {target_id}", {}
        return True, res.get("summary") or f"Woke {target_id}", {"type": "note_only", "info": f"Woke {target_id}: {res.get('summary', '')}"}

    return False, f"Unhandled anime/exec action '{act}'", {}


def rollback_anime_or_exec_action(runner: Any, rb: Dict[str, Any]) -> Tuple[bool, str]:
    rtype = rb.get("type")
    if rtype == "mflix_bulk_meta":
        conn = _rw_mflix()
        try:
            for pr in (rb.get("rows") or []):
                conn.execute(
                    "UPDATE movies SET series_name = ?, poster_path = ?, anilist_id = ? WHERE id = ?",
                    (pr["series_name"], pr["poster_path"], pr["anilist_id"], pr["id"]),
                )
            conn.commit()
            return True, "Restored MFlix anime metadata"
        finally:
            conn.close()

    if rtype == "anime_file_move":
        dest = Path(str(rb.get("dest_path") or ""))
        src = Path(str(rb.get("src_path") or ""))
        if not dest.is_file():
            return False, f"Cannot rollback — file missing at {dest}"
        src.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(dest), str(src))
        if rb.get("movie_id"):
            conn = _rw_mflix()
            try:
                conn.execute(
                    "UPDATE movies SET file_path = ?, title = ? WHERE id = ?",
                    (rb["prev_file_path"], rb["prev_title"], int(rb["movie_id"])),
                )
                conn.commit()
            finally:
                conn.close()
        return True, f"Moved file back to {src.name}"

    if rtype == "anime_watch_status":
        runner.db.update_anime_watch(
            rb["watch_id"],
            {"track_status": rb["prev_status"], "watched_episodes": rb["prev_watched"]},
        )
        return True, "Restored tracked anime status"

    if rtype == "agent_policy":
        runner.db.update_agent(rb["target_agent_id"], rb["prev_vals"])
        return True, "Restored previous agent policy"

    return False, ""
