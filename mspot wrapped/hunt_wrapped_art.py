#!/usr/bin/env python3
"""
hunt_wrapped_art.py — Official High-Res Cover Art Hunter for MSpot x Okum Wrapped 2026.

Ensures EVERY track referenced anywhere in wrapped_2026.json (Top 50 Songs, Top 30 Artists,
4-Surface Ecosystem anthems, AI Hunted tracks, Deep Cuts, Favorites, Monthly toppers) has
crisp, real, high-resolution square cover art cached in BOTH:
  - /var/www/html/mspot/cache/art/<md5(realpath)>.jpg
  - /home/mphatic/.local/share/okum/cover_art/<md5(realpath)>.jpg
and updates okum.db cover_art_status = 1.
"""

import hashlib
import io
import json
import os
import re
import sqlite3
import subprocess
import time
import urllib.parse
import urllib.request
from pathlib import Path

from PIL import Image, ImageStat

BASE_DIR = Path(__file__).resolve().parent
WRAPPED_JSON = BASE_DIR / "data" / "wrapped_2026.json"
MSPOT_DB = Path("/var/www/html/mspot/data/mspot.db")
OKUM_DB = Path("/home/mphatic/.local/share/okum/okum.db")
MPHATHISIAS_DB = Path("/home/mphatic/Desktop/mphathisias/storage/local_database.sqlite")
MSPOT_ART = Path("/var/www/html/mspot/cache/art")
OKUM_ART = Path("/home/mphatic/.local/share/okum/cover_art")

UA = "MSpotWrappedArtHunter/1.0 (+http://mphatic.local)"


def norm_tokens(s: str) -> set[str]:
    s = re.sub(r"\([^)]*\)|\[[^\]]*\]", " ", str(s or "").lower())
    s = re.sub(r"\b(?:ft|feat|featuring|official|audio|video|lyrics|remix|version|edit|prod|the|and|with|from|original|motion|picture)\b", " ", s)
    toks = re.findall(r"[a-z0-9]+", s)
    return {t for t in toks if len(t) >= 2}


def clean_query_title(title: str) -> str:
    t = re.sub(r"\([^)]*\)|\[[^\]]*\]", " ", str(title or ""))
    t = re.sub(r"\b(?:ft\.?|feat\.?|prod\.?).*$", "", t, flags=re.I)
    t = re.sub(r"\bV\d+(?:\.\d+)?\b", "", t, flags=re.I)
    t = re.sub(r"\s+", " ", t).strip(" -–—|")
    return t or title


def clean_query_artist(artist: str) -> str:
    a = str(artist or "")
    if a.lower() in ("local music", "unknown", "artist", ""):
        return ""
    a = re.split(r"[,&x]|\b(?:ft\.?|feat\.?)\b", a, maxsplit=1, flags=re.I)[0]
    return re.sub(r"\s+", " ", a).strip()


def http_get_json(url: str, timeout: float = 8.0):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8", errors="replace"))


def http_get_bytes(url: str, timeout: float = 10.0) -> bytes | None:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            if r.status != 200:
                return None
            data = r.read()
            return data if len(data) > 2000 else None
    except Exception:
        return None


def score_match(want_artist: str, want_title: str, got_artist: str, got_title: str) -> float:
    wt = norm_tokens(want_title)
    gt = norm_tokens(got_title)
    wa = norm_tokens(want_artist)
    ga = norm_tokens(got_artist)

    if not wt or not gt:
        return 0.0
    title_overlap = len(wt & gt) / max(1, len(wt))
    # Also check exact substring for short titles like "66" or "Zero"
    wt_str = re.sub(r"[^a-z0-9]", "", clean_query_title(want_title).lower())
    gt_str = re.sub(r"[^a-z0-9]", "", clean_query_title(got_title).lower())
    if wt_str and gt_str and (wt_str == gt_str or (len(wt_str) >= 4 and wt_str in gt_str)):
        title_overlap = max(title_overlap, 0.95)

    artist_overlap = 0.0
    if wa and ga:
        artist_overlap = len(wa & ga) / max(1, len(wa))
        wa_str = re.sub(r"[^a-z0-9]", "", clean_query_artist(want_artist).lower())
        ga_str = re.sub(r"[^a-z0-9]", "", str(got_artist or "").lower())
        if wa_str and ga_str and (wa_str in ga_str or ga_str in wa_str):
            artist_overlap = max(artist_overlap, 0.95)
    elif not wa:
        artist_overlap = 0.6  # Artist unknown in local DB

    # Require strong title match AND reasonable artist match (when artist is known)
    if title_overlap < 0.5:
        return 0.0
    if wa and artist_overlap < 0.35:
        return 0.0
    return (title_overlap * 0.55) + (artist_overlap * 0.45)


def hunt_itunes(artist: str, title: str) -> tuple[str | None, float]:
    q_art = clean_query_artist(artist)
    q_tit = clean_query_title(title)
    queries = []
    if q_art:
        queries.append(f"{q_art} {q_tit}")
    queries.append(q_tit)

    best_url, best_score = None, 0.0
    for q in queries:
        try:
            url = "https://itunes.apple.com/search?" + urllib.parse.urlencode({
                "term": q, "entity": "song", "limit": "8"
            })
            js = http_get_json(url, timeout=8.0)
            for item in js.get("results", []):
                art_url = item.get("artworkUrl100") or item.get("artworkUrl60")
                if not art_url:
                    continue
                sc = score_match(artist, title, item.get("artistName", ""), item.get("trackName", ""))
                if sc > best_score:
                    best_score = sc
                    best_url = re.sub(r"/\d+x\d+bb\.", "/600x600bb.", art_url)
            if best_score >= 0.78:
                break
        except Exception:
            continue
    return (best_url, best_score) if best_score >= 0.62 else (None, 0.0)


def hunt_deezer(artist: str, title: str) -> tuple[str | None, float]:
    q_art = clean_query_artist(artist)
    q_tit = clean_query_title(title)
    q = f"{q_art} {q_tit}".strip()
    try:
        url = "https://api.deezer.com/search?" + urllib.parse.urlencode({"q": q, "limit": "8"})
        js = http_get_json(url, timeout=8.0)
        best_url, best_score = None, 0.0
        for item in js.get("data", []):
            alb = item.get("album") or {}
            art_url = alb.get("cover_xl") or alb.get("cover_big") or alb.get("cover_medium")
            if not art_url:
                continue
            sc = score_match(artist, title, (item.get("artist") or {}).get("name", ""), item.get("title", ""))
            if sc > best_score:
                best_score = sc
                best_url = art_url
        if best_score >= 0.62:
            return best_url, best_score
    except Exception:
        pass
    return None, 0.0


def hunt_musicbrainz(artist: str, title: str) -> str | None:
    q_art = clean_query_artist(artist)
    q_tit = clean_query_title(title)
    q = f'recording:"{q_tit}"' + (f' AND artist:"{q_art}"' if q_art else "")
    try:
        url = "https://musicbrainz.org/ws/2/recording/?" + urllib.parse.urlencode({
            "query": q, "fmt": "json", "limit": "5"
        })
        js = http_get_json(url, timeout=8.0)
        for rec in js.get("recordings", []):
            for rel in rec.get("releases", [])[:3]:
                rid = rel.get("id")
                if not rid:
                    continue
                caa_url = f"https://coverartarchive.org/release/{rid}/front-500"
                raw = http_get_bytes(caa_url, timeout=8.0)
                if raw:
                    return caa_url
    except Exception:
        pass
    return None


def hunt_yt_thumb(artist: str, title: str, filename: str = "") -> str | None:
    # 1. Check if filename already carries an 11-char YouTube ID
    m = re.search(r"\[([A-Za-z0-9_-]{11})\]", filename or "")
    if m:
        vid = m.group(1)
        for q in ("maxresdefault.jpg", "sddefault.jpg", "hqdefault.jpg"):
            u = f"https://i.ytimg.com/vi/{vid}/{q}"
            if http_get_bytes(u, timeout=6.0):
                return u
    # 2. Check yt-dlp search if installed
    ytdlp = subprocess.run(["which", "yt-dlp"], capture_output=True, text=True).stdout.strip()
    if ytdlp:
        q = f"ytsearch1:{clean_query_artist(artist)} {clean_query_title(title)}".strip()
        try:
            out = subprocess.check_output(
                [ytdlp, "--skip-download", "--print", "%(id)s", "--no-warnings", q],
                text=True, timeout=15, stderr=subprocess.DEVNULL
            ).strip().splitlines()
            if out and re.match(r"^[A-Za-z0-9_-]{11}$", out[0]):
                vid = out[0]
                for qual in ("maxresdefault.jpg", "sddefault.jpg", "hqdefault.jpg"):
                    u = f"https://i.ytimg.com/vi/{vid}/{qual}"
                    if http_get_bytes(u, timeout=6.0):
                        return u
        except Exception:
            pass
    return None


def validate_and_square_jpeg(raw_bytes: bytes, force_square_crop: bool = False) -> bytes | None:
    try:
        im = Image.open(io.BytesIO(raw_bytes))
        im = im.convert("RGB")
        w, h = im.size
        if w < 220 or h < 220:
            return None
        # Reject solid blank/black images
        stat = ImageStat.Stat(im)
        if max(stat.stddev) < 6.0:
            return None

        # Trim pure black letterbox bars on 4:3 / 16:9 YouTube thumbnails
        if force_square_crop or abs((w / h) - 1.0) > 0.12:
            # Trim top/bottom near-black bars first
            gray = im.convert("L")
            bbox = gray.point(lambda p: 255 if p > 18 else 0).getbbox()
            if bbox:
                bw = bbox[2] - bbox[0]
                bh = bbox[3] - bbox[1]
                if bw >= 220 and bh >= 220:
                    im = im.crop(bbox)
                    w, h = im.size
            # Center-crop to crisp square
            side = min(w, h)
            left = (w - side) // 2
            top = (h - side) // 2
            im = im.crop((left, top, left + side, top + side))
            if side > 800:
                im = im.resize((800, 800), Image.Resampling.LANCZOS)
        elif w > 1000:
            im = im.resize((1000, 1000), Image.Resampling.LANCZOS)

        buf = io.BytesIO()
        im.save(buf, format="JPEG", quality=92, optimize=True)
        out = buf.getvalue()
        return out if len(out) > 2500 else None
    except Exception:
        return None


def save_art_to_both_caches(real_path: str, jpg_bytes: bytes, okum_conn: sqlite3.Connection | None) -> str:
    h = hashlib.md5(real_path.encode("utf-8", errors="ignore")).hexdigest()
    MSPOT_ART.mkdir(parents=True, exist_ok=True)
    OKUM_ART.mkdir(parents=True, exist_ok=True)

    # Remove stale sentinels & old extensions
    for base in (MSPOT_ART, OKUM_ART):
        for ext in (".none", ".png", ".webp", ".jpg"):
            old = base / (h + ext)
            if old.exists():
                try:
                    old.unlink()
                except OSError:
                    pass

    m_dst = MSPOT_ART / (h + ".jpg")
    o_dst = OKUM_ART / (h + ".jpg")
    m_dst.write_bytes(jpg_bytes)
    o_dst.write_bytes(jpg_bytes)
    try:
        os.chmod(m_dst, 0o666)
        os.chmod(o_dst, 0o644)
    except OSError:
        pass

    if okum_conn is not None:
        try:
            okum_conn.execute(
                "UPDATE music_tracks SET cover_art_status = 1, cover_art_path = ? WHERE filepath = ?",
                (str(o_dst), real_path),
            )
        except Exception:
            pass
    return str(m_dst)


def main():
    d = json.loads(WRAPPED_JSON.read_text(encoding="utf-8"))

    m_con = sqlite3.connect(f"file:{MSPOT_DB}?mode=ro", uri=True)
    m_con.row_factory = sqlite3.Row
    o_con = sqlite3.connect(str(OKUM_DB))
    o_con.row_factory = sqlite3.Row

    m_by_id = {r["id"]: dict(r) for r in m_con.execute("SELECT id, filepath, filename, title, artist FROM music_tracks")}
    o_by_id = {r["id"]: dict(r) for r in o_con.execute("SELECT id, filepath, filename, title, artist FROM music_tracks")}

    # Load Mphathisi AI artwork_urls as bonus source
    ai_art_map = {}
    if MPHATHISIAS_DB.is_file():
        try:
            a_con = sqlite3.connect(f"file:{MPHATHISIAS_DB}?mode=ro", uri=True)
            a_con.row_factory = sqlite3.Row
            for r in a_con.execute("SELECT track_title, artist_name, artwork_url FROM music_runs WHERE artwork_url IS NOT NULL AND artwork_url LIKE 'http%'"):
                key = re.sub(r"[^a-z0-9]", "", (r["track_title"] or "").lower())
                if key:
                    ai_art_map[key] = r["artwork_url"]
            a_con.close()
        except Exception:
            pass

    # Collect EVERY unique track referenced anywhere in wrapped_2026.json
    targets = {}  # art_url -> dict
    def add_target(tag, artist, title, art_url):
        if not art_url:
            return
        if art_url not in targets:
            targets[art_url] = {"tag": tag, "artist": artist, "title": title, "art_url": art_url}

    for s in d.get("top_songs", []):
        add_target(f"top50:#{s['rank']}", s["artist"], s["title"], s.get("art_url"))
    for a in d.get("top_artists", []):
        add_target(f"artist:#{a['rank']}", a["artist"], a["top_track_title"], a.get("art_url"))
    for sf in d.get("ecosystem", {}).get("surfaces", []):
        for t in sf.get("top_tracks", []):
            add_target(f"eco:{sf['key']}", t["artist"], t["title"], t.get("art_url"))
    for h in d.get("ai_hunted", {}).get("highlights", []):
        add_target("ai_hunted", h["artist_name"], h["track_title"], h.get("art_url"))
    dc = d.get("vault_deep_cuts", {})
    for k in ("longest_played", "shortest_repeated"):
        if dc.get(k):
            add_target(f"deep:{k}", dc[k]["artist"], dc[k]["title"], dc[k].get("art_url"))
    for f in dc.get("favorites", []):
        add_target("favorite", f["artist"], f["title"], f.get("art_url"))
    for mo in d.get("rhythm", {}).get("monthly", []):
        add_target(f"month:{mo['ym']}", mo["top_artist"], mo["top_track"], mo.get("top_art_url"))

    print(f"Auditing & upgrading cover art for {len(targets)} unique tracks in Wrapped 2026...\n")

    upgraded = 0
    synced = 0
    cropped = 0
    already_crisp = 0
    failed = []

    for art_url, info in targets.items():
        mm = re.search(r"[?&]id=([a-f0-9]+)", art_url)
        om = re.search(r"[?&]okum_id=([^&]+)", art_url)
        row = m_by_id.get(mm.group(1)) if mm else (o_by_id.get(om.group(1)) if om else None)
        if not row or not row.get("filepath"):
            failed.append((info, "DB row not found"))
            continue

        fp = row["filepath"]
        real_p = os.path.realpath(fp) if os.path.exists(fp) else fp
        h = hashlib.md5(real_p.encode("utf-8", errors="ignore")).hexdigest()

        # Check current cached art
        existing_file = None
        for base in (MSPOT_ART, OKUM_ART):
            for ext in (".jpg", ".png", ".webp"):
                cand = base / (h + ext)
                if cand.is_file() and cand.stat().st_size > 256:
                    existing_file = cand
                    break
            if existing_file:
                break

        cur_w = cur_h = 0
        is_crisp_square = False
        if existing_file:
            try:
                with Image.open(existing_file) as im:
                    cur_w, cur_h = im.size
                if cur_w >= 450 and cur_h >= 450 and abs((cur_w / cur_h) - 1.0) <= 0.12:
                    is_crisp_square = True
            except Exception:
                existing_file = None

        # If already crisp >=450x450 square, ensure BOTH caches have it and move on
        if is_crisp_square and existing_file:
            m_has = any((MSPOT_ART / (h + e)).is_file() for e in (".jpg", ".png", ".webp"))
            o_has = any((OKUM_ART / (h + e)).is_file() for e in (".jpg", ".png", ".webp"))
            if not m_has or not o_has:
                raw = existing_file.read_bytes()
                jpg = validate_and_square_jpeg(raw, force_square_crop=False)
                if jpg:
                    save_art_to_both_caches(real_p, jpg, o_con)
                    synced += 1
                    print(f"  [SYNC ] {info['tag']:10s} | {info['artist']} — {info['title']} ({cur_w}x{cur_h})")
            else:
                already_crisp += 1
            continue

        # Needs hunting or upgrading (missing, .none, <450px, or 16:9 YouTube frame)!
        artist = info["artist"]
        title = info["title"]
        filename = row.get("filename") or ""
        source_used = None
        final_jpg = None

        # 1. iTunes + Deezer official square covers
        it_url, it_sc = hunt_itunes(artist, title)
        dz_url, dz_sc = hunt_deezer(artist, title)
        candidates = []
        if dz_url and dz_sc >= it_sc:
            candidates.append(("Deezer 1000px", dz_url))
            if it_url:
                candidates.append(("iTunes 600px", it_url))
        else:
            if it_url:
                candidates.append(("iTunes 600px", it_url))
            if dz_url:
                candidates.append(("Deezer 1000px", dz_url))

        # 2. Mphathisi AI DB artwork URL
        tkey = re.sub(r"[^a-z0-9]", "", clean_query_title(title).lower())
        if tkey in ai_art_map:
            candidates.append(("AI DB", ai_art_map[tkey]))

        for src_name, url in candidates:
            raw = http_get_bytes(url)
            if raw:
                jpg = validate_and_square_jpeg(raw, force_square_crop=False)
                if jpg:
                    final_jpg = jpg
                    source_used = src_name
                    break

        # 3. MusicBrainz Cover Art Archive (for classics not on iTunes/Deezer)
        if final_jpg is None:
            mb_url = hunt_musicbrainz(artist, title)
            if mb_url:
                raw = http_get_bytes(mb_url)
                if raw:
                    jpg = validate_and_square_jpeg(raw, force_square_crop=False)
                    if jpg:
                        final_jpg = jpg
                        source_used = "MusicBrainz CAA"

        # 4. If STILL missing completely (no existing file), try YouTube thumbnail search
        if final_jpg is None and not existing_file:
            yt_url = hunt_yt_thumb(artist, title, filename)
            if yt_url:
                raw = http_get_bytes(yt_url)
                if raw:
                    jpg = validate_and_square_jpeg(raw, force_square_crop=True)
                    if jpg:
                        final_jpg = jpg
                        source_used = "YouTube Square"

        # 5. If we already have a real local/YouTube high-res 16:9 image, center-crop cleanly to square!
        if final_jpg is None and existing_file:
            raw = existing_file.read_bytes()
            jpg = validate_and_square_jpeg(raw, force_square_crop=True)
            if jpg:
                final_jpg = jpg
                source_used = f"Clean Square Crop ({cur_w}x{cur_h})"
                cropped += 1

        if final_jpg:
            save_art_to_both_caches(real_p, final_jpg, o_con)
            if not source_used.startswith("Clean Square"):
                upgraded += 1
            im_check = Image.open(io.BytesIO(final_jpg))
            print(f"  [OK   ] {info['tag']:10s} | {source_used:22s} | {im_check.size[0]}x{im_check.size[1]} | {artist} — {title}")
        else:
            failed.append((info, "No cover found"))
            print(f"  [MISS ] {info['tag']:10s} | {artist} — {title}")

        time.sleep(0.15)  # Polite API pacing

    o_con.commit()
    o_con.close()
    m_con.close()

    print("\n" + "=" * 68)
    print(f"Cover Art Hunt Complete: already_crisp={already_crisp} | upgraded_official={upgraded} | synced={synced} | square_cropped={cropped} | still_missing={len(failed)}")
    if failed:
        for info, reason in failed:
            print(f"  STILL MISSING: {info['tag']} {info['artist']} — {info['title']} ({reason})")


if __name__ == "__main__":
    main()
