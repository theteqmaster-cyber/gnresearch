#!/usr/bin/env python3
"""
MSpot x Okum Wrapped 2026 — Unified Multi-Source Music Analytics Engine.

Aggregates pure-music listening data across:
  1. MSpot SQLite DB (/var/www/html/mspot/data/mspot.db) + legacy stats.json
  2. Okum Desktop SQLite DB (~/.local/share/okum/okum.db)
  3. Master Pi 4, Galaxy A17 & Web sessionized Apache logs + paired_devices + live play_events
  4. Mphathisi AI Music Agent DB (~/Desktop/mphathisias/storage/local_database.sqlite)
  5. On-disk ID3 / audio metadata via mutagen (incrementally cached)

Outputs:
  data/wrapped_2026.json  (consumed by /mspot-wrapped/ UI & Gateway card)
"""

import argparse
import glob
import gzip
import hashlib
import json
import os
import re
import sqlite3
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

try:
    import mutagen
except ImportError:
    mutagen = None

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
CACHE_DIR = BASE_DIR / "cache"
TAG_CACHE_FILE = CACHE_DIR / "tag_cache.json"
DEVICE_LOG_CACHE_FILE = DATA_DIR / "device_log_cache.json"
OUTPUT_JSON_FILE = DATA_DIR / "wrapped_2026.json"

MSPOT_DB = Path("/var/www/html/mspot/data/mspot.db")
MSPOT_STATS_JSON = Path("/var/www/html/mspot/data/stats.json")
OKUM_DB = Path("/home/mphatic/.local/share/okum/okum.db")
MPHATHISIAS_DB = Path("/home/mphatic/Desktop/mphathisias/storage/local_database.sqlite")
APACHE_LOG_GLOB = "/var/log/apache2/access.log*"
MSPOT_ART_CACHE = Path("/var/www/html/mspot/cache/art")
OKUM_ART_CACHE = Path("/home/mphatic/.local/share/okum/cover_art")

TARGET_YEAR = "2026"

# Curated alias normalizer for noisy YouTube/ID3 uploader strings
ARTIST_ALIASES = {
    "amymacdonaldvevo": "Amy Macdonald",
    "gotyemusic": "Gotye",
    "bukzinkeysvevo": "Bukzin Keyz",
    "gracewave zw": "GraceWave ZW",
    "gracewave.zw": "GraceWave ZW",
    "gracewave_zw": "GraceWave ZW",
    "pixiesofficial": "Pixies",
    "pixies official": "Pixies",
    "nolita werrett": "Harare Mambos",
    "iam aurora": "AURORA",
    "flavian nyathi & blues revolution": "Flavian Nyathi & Blues Revolution",
    "teddy swims": "Teddy Swims",
    "bebe rexha": "Bebe Rexha",
    "original sedi": "Original Sedi",
    "original_sedi": "Original Sedi",
    "jos feliciano": "José Feliciano",
    "jose feliciano": "José Feliciano",
    "03.bethii bethii": "Bello B",
    "03. bethii bethii": "Bello B",
    "dj maphorisa": "DJ Maphorisa",
    "kabza de small": "Kabza De Small",
    "zara larsson": "Zara Larsson",
    "imagine dragons": "Imagine Dragons",
    "ed sheeran": "Ed Sheeran",
    "bob marley & the wailers": "Bob Marley",
    "bob marley and the wailers": "Bob Marley",
    "burning spear": "Burning Spear",
    "bunny wailer": "Bunny Wailer",
    "felo le tee x myztro": "Felo Le Tee & Myztro",
    "felo le tee & myztro": "Felo Le Tee & Myztro",
    "cassö raye d-block europe": "cassö, RAYE & D-Block Europe",
    "casso raye d-block europe": "cassö, RAYE & D-Block Europe",
    "cassö, raye, d-block europe": "cassö, RAYE & D-Block Europe",
    "tman xpress & mellow & sleazy": "Tman Xpress, Mellow & Sleazy",
    "harare mambos": "Harare Mambos",
    "men of thunder": "Men of Thunder",
    "boys of thunder zim": "Boys of Thunder Zim",
    "sun-el musician": "Sun-El Musician",
    "jnr spragga": "Jnr Spragga",
    "enzo ishall": "Enzo Ishall",
    "nutty o": "Nutty O",
    "shinsoman": "Shinsoman",
    "bello b": "Bello B",
    "vance joy": "Vance Joy",
    "aaron smith": "Aaron Smith",
    "teddy swims": "Teddy Swims",
    "kendrick lamar": "Kendrick Lamar",
    "roddy ricch": "Roddy Ricch",
    "ariana grande": "Ariana Grande",
    "doja cat": "Doja Cat",
    "rihanna": "Rihanna",
    "pixies": "Pixies",
    "lady zamar": "Lady Zamar",
    "alan walker": "Alan Walker",
    "bebe rexha": "Bebe Rexha",
    "celine dion": "Céline Dion",
    "céline dion": "Céline Dion",
    "robot boii": "Robot Boii",
    "naughty boy, sam smith": "Naughty Boy & Sam Smith",
    "naughty boy sam smith": "Naughty Boy & Sam Smith",
    "lil wayne, wiz khalifa & imagine dragons": "Lil Wayne, Wiz Khalifa & Imagine Dragons",
}

UPLOADER_NOISE = {
    "7clouds", "mr-luu de stylist", "lyrical lemonade", "trap nation", "bass nation",
    "chillspot recordz", "chillspot", "vevo", "topic", "lyrics", "local music",
    "unknown", "unknown artist", "music", "audio", "mspot master", "studio master",
    "artist", "various", "various artists", "none", "n/a",
    "artist", "various", "various artists", "none", "n/a", "just 8d", "hade music",
}

# Pure-music Sound DNA vibe definitions
VIBE_CATALOG = {
    "Amapiano & SA Groove": {
        "color": "#f43f5e",
        "accent": "#fb7185",
        "keywords": [
            "bello b", "dladla mshunqisi", "felo le tee", "myztro", "dj maphorisa",
            "kabza de small", "tyler icu", "tman xpress", "mellow", "sleazy",
            "robot boii", "uncle waffles", "royal musiq", "zee nxumalo",
            "sun-el musician", "lady zamar", "bukzin keyz", "benzoo", "tango supreme",
            "cyfred", "scott maphuma", "sir trill", "daliwonga", "young stunna",
            "nkosazana daughter", "mluusician", "officixl rsa", "mordecai", "smilo",
            "original sedi", "lekunye", "bopedi", "amapiano", "gqom", "banyana",
            "mopepe", "malacosta", "salary salary", "phuthuma", "ithuba", "bona",
            "ngyozama", "ngiya gowa", "bonga", "akanamali", "bopha", "bethii",
        ],
    },
    "Zim Afro, Dancehall & Gospel": {
        "color": "#f59e0b",
        "accent": "#fbbf24",
        "keywords": [
            "gracewave", "tonosangana", "harare mambos", "mbuya nehanda",
            "men of thunder", "boys of thunder", "dhe nhanha", "enzo ishall",
            "nutty o", "shinsoman", "jnr spragga", "winky d", "jah prayzah",
            "tongai", "dehwa", "moyo", "hulengende", "chillspot", "zimbabwe",
            "zimdancehall", "joyous celebration", "mweya wangu", "muponesi",
            "gospel", "worship", "christian", "abantu bathi yebo", "nkonzeleni",
            "tsamba ndoiverenga", "vasingazvinzwisise", "ndlovu", "holy ten",
        ],
    },
    "Roots Reggae & Dancehall": {
        "color": "#10b981",
        "accent": "#34d399",
        "keywords": [
            "bob marley", "burning spear", "bunny wailer", "beres hammond",
            "julian marley", "damian marley", "stephen marley", "peter tosh",
            "lucky dube", "alborosie", "notch", "vybz kartel", "sizzla",
            "chronixx", "buju banton", "reggae", "dance hall", "dancehall",
            "ragga", "concious", "conscious", "jah", "sensemilla", "rasta",
            "dub", "wailers", "culture", "morgan heritage", "tarrus riley",
        ],
    },
    "Global Pop & Indie Anthems": {
        "color": "#6366f1",
        "accent": "#818cf8",
        "keywords": [
            "imagine dragons", "ed sheeran", "vance joy", "amy macdonald",
            "aaron smith", "pixies", "ariana grande", "zara larsson", "clean bandit",
            "teddy swims", "gotye", "kimbra", "alan walker", "bebe rexha",
            "céline dion", "celine dion", "cassö", "raye", "sombr",
            "the neighbourhood", "artemas", "sevdaliza", "naughty boy", "sam smith",
            "josé feliciano", "jose feliciano", "michael jackson", "rosé", "rose",
            "sam barber", "peter manos", "mike posner", "seeb", "vaultboy",
            "benson boone", "nsync", "pointer sisters", "bee gees", "pharrell",
            "pop", "indie", "rock", "alternative", "electronic", "singer/songwriter",
            "ost", "naruto", "anime", "zia", "지아", "living tombstone",
        ],
    },
    "Hip-Hop, Rap & R&B": {
        "color": "#06b6d4",
        "accent": "#22d3ee",
        "keywords": [
            "kendrick lamar", "roddy ricch", "doja cat", "rihanna", "lil wayne",
            "wiz khalifa", "logic", "ty dolla", "drake", "travis scott",
            "future", "metro boomin", "sza", "the weeknd", "post malone",
            "eminem", "2pac", "tupac", "biggie", "notorious", "kanye", "ye",
            "j. cole", "j cole", "lil uzi", "ludacris", "nicki minaj", "cardi b",
            "chris brown", "usher", "beyonce", "beyoncé", "d-block europe",
            "hip-hop", "hip hop", "rap", "r&b", "rnb", "trap",
        ],
    },
}


def atomic_write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    text = json.dumps(payload, ensure_ascii=False, indent=2)
    tmp.write_text(text, encoding="utf-8")
    try:
        os.chmod(tmp, 0o666)
    except OSError:
        pass
    os.replace(tmp, path)


def load_json_safe(path: Path, default):
    if not path.is_file():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def clean_base_str(s: str) -> str:
    if not s:
        return ""
    s = str(s).replace("\ufeff", "").replace("\x00", "")
    s = s.replace("_", " ")
    s = re.sub(r"\s+", " ", s).strip()
    return s


def strip_title_noise(title: str) -> str:
    raw = str(title or "").replace("\ufeff", "").replace("\x00", "")
    # Remove YouTube 11-char IDs BEFORE turning underscores into spaces
    raw = re.sub(r"\s*\[[A-Za-z0-9_-]{11}\]\s*", " ", raw)
    t = clean_base_str(raw)
    # Remove trailing SnapTube / quality / copy markers
    t = re.sub(r"\s*\((?:MP3|M4A|OPUS|AAC|FLAC)[_ ]?\d+K(?:bps)?\)\s*", " ", t, flags=re.I)
    t = re.sub(r"\s*\(\d{2,3}kbps\)\s*", " ", t, flags=re.I)
    t = re.sub(r"\s*(?:M4A|MP3)_\d+K(?:_\d+)?$", "", t, flags=re.I)
    t = re.sub(r"\s*(?:M4A|MP3|OPUS|AAC)[_ ]?\d+K(?:[_ ]?\d+)?$", "", t, flags=re.I)
    t = re.sub(r"\s*\(8D Audio\)\s*", " ", t, flags=re.I)
    t = re.sub(r"\s*\(\d+\)\s*$", "", t)
    t = re.sub(
        r"\s*[\(\[]\s*(?:official\s+(?:music\s+|lyric\s+|hd\s+)?video|official\s+audio|official\s+visualizer|lyric\s+video|lyrics|audio|visualizer|hd|hq|4k|sub\.\s*español|music\s+video)\s*[\)\]]",
        "",
        t,
        flags=re.I,
    )
    t = re.sub(r"\s+-\s*(?:Official\s+(?:Music\s+)?Video|Official\s+Audio|Lyrics)\s*$", "", t, flags=re.I)
    t = re.sub(r"\s+Official\s+(?:Music\s+)?Video\s+[A-Za-z0-9_-]{10,12}$", "", t, flags=re.I)
    t = re.sub(r"\s+[A-Za-z0-9_-]{11}$", lambda m: "" if re.search(r"[A-Z]", m.group(0)) and re.search(r"[0-9_-]", m.group(0)) else m.group(0), t)
    t = re.sub(r"\(\s+", "(", t)
    t = re.sub(r"\s+\)", ")", t)
    t = re.sub(r"\s+", " ", t).strip(" -–—|")
    return t or clean_base_str(title)


def normalize_artist(raw_artist: str) -> str:
    a = clean_base_str(raw_artist)
    if not a:
        return "Local Music"
    # Fix weird double-spaces or missing accents
    a = re.sub(r"\s+", " ", a).strip(" -–—|")
    low = a.lower()
    if low in ARTIST_ALIASES:
        return ARTIST_ALIASES[low]
    if low.endswith("vevo") and len(a) > 4:
        stripped = a[:-4].strip()
        if stripped.lower() in ARTIST_ALIASES:
            return ARTIST_ALIASES[stripped.lower()]
        # Split CamelCase like AmyMacdonald -> Amy Macdonald
        spaced = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", stripped)
        return spaced.strip() or stripped
    if low.endswith("official") and len(a) > 8:
        stripped = a[:-8].strip(" -_")
        if stripped:
            return normalize_artist(stripped)
    # Remove leading track numbers like "03."
    a = re.sub(r"^\d{1,2}\.\s*", "", a).strip()
    low2 = a.lower()
    if low2 in ARTIST_ALIASES:
        return ARTIST_ALIASES[low2]
    return a or "Local Music"


def resolve_artist_and_title(db_artist: str, db_title: str, filename: str, tag_artist: str, tag_title: str) -> tuple[str, str]:
    """
    Produces a clean (artist, title) pair using DB values, embedded ID3 tags,
    and filename parsing while stripping noisy YouTube/SnapTube artifacts.
    """
    raw_db_a = clean_base_str(db_artist)
    raw_tag_a = clean_base_str(tag_artist)
    raw_title_orig = str(db_title or tag_title or Path(filename).stem)
    raw_title = clean_base_str(re.sub(r"\s*\[[A-Za-z0-9_-]{11}\]\s*", " ", raw_title_orig))

    # Check if filename or raw_title contains "Artist - Title"
    parsed_a, parsed_t = "", ""
    base_no_ext = clean_base_str(re.sub(r"\s*\[[A-Za-z0-9_-]{11}\]\s*", " ", Path(filename).stem))
    for cand in (raw_title, base_no_ext):
        if " - " in cand:
            left, right = cand.split(" - ", 1)
            left = clean_base_str(left)
            right = clean_base_str(right)
            if left and right and len(left) <= 60 and not re.match(r"^(?:track\s*\d+|\d+)$", left, re.I):
                parsed_a, parsed_t = left, right
                break

    # Special known swap case: "03.Bethii Bethii" as artist with "Bello B & Dladla Mshunqisi..." as title
    # Special known swap cases
    if "bethii" in raw_db_a.lower() and "bello b" in raw_title.lower():
        return "Bello B", "Bethii Bethii (ft. Dladla Mshunqisi, Anathii Deejay & Frostiano)"
    if "ropa rezimbabwe" in raw_db_a.lower() and "flavian nyathi" in raw_title.lower():
        return "Flavian Nyathi & Blues Revolution", "Ropa Rezimbabwe"
    if "bad dreams" in raw_title.lower() and ("just 8d" in raw_db_a.lower() or "just 8d" in raw_tag_a.lower() or "teddy swims" in raw_title.lower()):
        return "Teddy Swims", "Bad Dreams"
    if "you can t stop the girl" in raw_title.lower() or "you can't stop the girl" in raw_title.lower():
        return "Bebe Rexha", "You Can't Stop The Girl"

    # Pick best artist candidate
    def is_usable_artist(a: str) -> bool:
        if not a:
            return False
        low = a.lower().strip()
        if low in UPLOADER_NOISE:
            return False
        if re.match(r"^\d{1,2}\.", low):
            return False
        return True

    chosen_artist = ""
    # If DB artist is uploader noise (e.g. Mr-Luu de Stylist) but title clearly starts with "Artist - Track"
    if raw_db_a.lower() in UPLOADER_NOISE and parsed_a and is_usable_artist(parsed_a):
        chosen_artist = parsed_a
    elif is_usable_artist(raw_tag_a):
        # Prefer parsed_a if tag_artist is a compilation channel like 7clouds
        chosen_artist = raw_tag_a
    elif is_usable_artist(raw_db_a):
        chosen_artist = raw_db_a
    elif is_usable_artist(parsed_a):
        chosen_artist = parsed_a
    else:
        chosen_artist = raw_tag_a or raw_db_a or parsed_a or "Local Music"

    chosen_artist = normalize_artist(chosen_artist)

    # Pick cleanest title
    chosen_title = strip_title_noise(raw_title)
    if parsed_t and parsed_a:
        # Strip duplicate leading "Artist - " prefix from title
        norm_pa = normalize_artist(parsed_a).lower()
        norm_ca = chosen_artist.lower()
        if norm_pa == norm_ca or norm_ca in norm_pa or norm_pa in norm_ca:
            chosen_title = strip_title_noise(parsed_t)

    # Also strip if title still literally starts with "<artist> - "
    prefix_re = re.compile(r"^" + re.escape(chosen_artist) + r"\s*[-–—:]\s*", re.I)
    if prefix_re.match(chosen_title):
        stripped = prefix_re.sub("", chosen_title).strip()
        if stripped:
            chosen_title = stripped

    # Clean a few stray punctuation quirks
    chosen_title = re.sub(r"\s{2,}", " ", chosen_title).strip()
    if chosen_title.lower().startswith("from the original motion picture"):
        chosen_title = strip_title_noise(raw_title)

    # Normalize BETHII BETHII casing gently if identical
    if chosen_title == "BETHII BETHII":
        chosen_title = "Bethii Bethii (Short Cut)"

    return chosen_artist, chosen_title or Path(filename).stem


def canonical_song_key(artist: str, title: str) -> str:
    a = re.sub(r"[^a-z0-9]+", "", artist.lower())
    t = re.sub(r"[^a-z0-9]+", "", title.lower())
    # Strip trailing "feat..." or "ft..." for tighter canonical grouping
    t_core = re.sub(r"(?:feat|ft|with|official|lyrics|remix|audio|video).*$", "", t)
    t_key = t_core if len(t_core) >= 4 else t
    return f"{a[:24]}::{t_key[:32]}"


def classify_vibe(artist: str, title: str, filepath: str, raw_genre: str) -> str:
    blob = f"{artist} {title} {filepath} {raw_genre}".lower()
    scores = Counter()
    for vibe, cfg in VIBE_CATALOG.items():
        for kw in cfg["keywords"]:
            if kw in blob:
                # Longer keyword matches carry stronger signal
                scores[vibe] += 2 if len(kw) >= 6 else 1
    if scores:
        return scores.most_common(1)[0][0]
    return "Global Pop & Indie Anthems"


def parse_timestamp(ts: str | None) -> datetime | None:
    if not ts:
        return None
    s = str(ts).strip()
    if not s:
        return None
    s = s.replace("Z", "+00:00")
    for fmt in (None, "%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S"):
        try:
            if fmt is None:
                dt = datetime.fromisoformat(s)
            else:
                dt = datetime.strptime(s[:19], fmt)
            return dt.replace(tzinfo=None)
        except Exception:
            continue
    return None


def get_cached_art_mtime(filepath: str) -> int:
    if not filepath:
        return 0
    real_p = os.path.realpath(filepath) if os.path.exists(filepath) else filepath
    h = hashlib.md5(real_p.encode("utf-8", errors="ignore")).hexdigest()
    for base in (MSPOT_ART_CACHE, OKUM_ART_CACHE):
        for ext in (".jpg", ".png", ".webp"):
            p = base / (h + ext)
            if p.is_file():
                try:
                    st = p.stat()
                    if st.st_size > 256:
                        return int(st.st_mtime)
                except OSError:
                    pass
    return 0


def get_cached_art_exists(filepath: str) -> bool:
    return get_cached_art_mtime(filepath) > 0


def read_audio_tags_cached(filepaths: list[str]) -> dict[str, dict]:
    cache = load_json_safe(TAG_CACHE_FILE, {})
    dirty = False
    results = {}

    for fp in filepaths:
        if not fp or not os.path.isfile(fp):
            continue
        try:
            st = os.stat(fp)
            sig = f"{int(st.st_mtime)}:{st.st_size}"
        except OSError:
            continue

        cached = cache.get(fp)
        if isinstance(cached, dict) and cached.get("sig") == sig:
            results[fp] = cached
            continue

        entry = {"sig": sig, "dur": 0.0, "artist": "", "title": "", "genre": "", "year": "", "album": ""}
        if mutagen is not None:
            try:
                af = mutagen.File(fp)
                if af and getattr(af, "info", None) and getattr(af.info, "length", 0):
                    entry["dur"] = round(float(af.info.length), 2)
                ef = mutagen.File(fp, easy=True)
                if ef and ef.tags:
                    entry["artist"] = clean_base_str((ef.get("artist") or [""])[0])
                    entry["title"] = clean_base_str((ef.get("title") or [""])[0])
                    entry["genre"] = clean_base_str((ef.get("genre") or [""])[0])
                    entry["album"] = clean_base_str((ef.get("album") or [""])[0])
                    yr_raw = clean_base_str((ef.get("date") or [""])[0])
                    ym = re.search(r"(19|20)\d{2}", yr_raw)
                    entry["year"] = ym.group(0) if ym else ""
            except Exception:
                pass

        cache[fp] = entry
        results[fp] = entry
        dirty = True

    if dirty:
        try:
            atomic_write_json(TAG_CACHE_FILE, cache)
        except Exception:
            pass
    return results


def parse_apache_device_logs() -> dict:
    """
    Parses /var/log/apache2/access.log* when readable, sessionizing HTTP 206 stream
    range requests per (device, track_id) within a 4-minute deduplication window.
    Caches result to data/device_log_cache.json so www-data refreshes keep historical
    Master Pi / Galaxy A17 / Web breakdowns even without adm group privileges.
    """
    log_files = sorted(glob.glob(APACHE_LOG_GLOB))
    readable_files = [f for f in log_files if os.access(f, os.R_OK)]
    if not readable_files:
        cached = load_json_safe(DEVICE_LOG_CACHE_FILE, None)
        if isinstance(cached, dict):
            cached["from_cache"] = True
            return cached
        return {
            "available": False,
            "from_cache": False,
            "days": [],
            "devices": {},
            "hourly": {},
            "weekday": {},
        }

    pat = re.compile(
        r'^(\S+) \S+ \S+ \[([^\]]+)\] "(\S+) ([^"]+) HTTP/[^"]+" (\d+) (\S+) "[^"]*" "([^"]*)"'
    )
    month_map = {
        "Jan": 1, "Feb": 2, "Mar": 3, "Apr": 4, "May": 5, "Jun": 6,
        "Jul": 7, "Aug": 8, "Sep": 9, "Oct": 10, "Nov": 11, "Dec": 12,
    }

    # Collect raw (timestamp_epoch, device, track_id, kind)
    raw_streams = []
    web_play_calls = 0
    sync_event_calls = Counter()
    all_days = set()

    for fn in readable_files:
        opener = gzip.open if fn.endswith(".gz") else open
        try:
            with opener(fn, "rt", errors="replace") as fh:
                for line in fh:
                    if "/mspot/" not in line:
                        continue
                    m = pat.match(line)
                    if not m:
                        continue
                    ip, ts_str, method, path, status, _sz, ua = m.groups()
                    if status not in ("200", "206"):
                        continue

                    # Parse Apache timestamp: 03/Dec/2026:16:34:27 +0200
                    tm = re.match(r"(\d{2})/([A-Za-z]{3})/(\d{4}):(\d{2}):(\d{2}):(\d{2})", ts_str)
                    if not tm:
                        continue
                    dd, mon_s, yyyy, hh, mm, ss = tm.groups()
                    if yyyy != TARGET_YEAR:
                        continue
                    try:
                        dt = datetime(int(yyyy), month_map[mon_s], int(dd), int(hh), int(mm), int(ss))
                    except Exception:
                        continue
                    day_iso = dt.strftime("%Y-%m-%d")
                    epoch = dt.timestamp()

                    ual = ua.lower()
                    if "mpv" in ual or "python" in ual or ip == "192.168.10.58":
                        dev = "master_pi"
                    elif any(k in ual for k in ("dart", "flutter", "android", "exo", "okhttp", "dalvik")):
                        dev = "galaxy_a17"
                    else:
                        dev = "mspot_web"

                    if ("action=play" in path or "stats.php" in path) and method == "POST":
                        web_play_calls += 1
                        all_days.add(day_iso)
                        continue
                    if "action=sync_events" in path and method == "POST":
                        sync_event_calls[dev] += 1
                        all_days.add(day_iso)
                        continue

                    if "action=stream" in path or "stream.php" in path:
                        tid_m = re.search(r"[?&]id=([a-f0-9]+)", path)
                        if not tid_m:
                            continue
                        tid = tid_m.group(1)
                        all_days.add(day_iso)
                        raw_streams.append((epoch, dt, dev, tid))
        except Exception:
            continue

    # Sessionize consecutive range requests per (dev, track_id) within 240s
    raw_streams.sort(key=lambda x: x[0])
    last_seen = {}
    dev_track_sessions = defaultdict(Counter)
    dev_days = defaultdict(set)
    dev_raw_hits = Counter()
    hourly = Counter()
    weekday = Counter()

    for epoch, dt, dev, tid in raw_streams:
        dev_raw_hits[dev] += 1
        key = (dev, tid)
        prev = last_seen.get(key)
        if prev is None or (epoch - prev) > 240.0:
            dev_track_sessions[dev][tid] += 1
            dev_days[dev].add(dt.strftime("%Y-%m-%d"))
            hourly[f"{dt.hour:02d}"] += 1
            weekday[dt.strftime("%a")] += 1
        last_seen[key] = epoch

    devices_out = {}
    for dev in ("master_pi", "galaxy_a17", "mspot_web"):
        counts = dev_track_sessions.get(dev, Counter())
        devices_out[dev] = {
            "sessionized_streams": sum(counts.values()),
            "raw_http_hits": dev_raw_hits.get(dev, 0),
            "sync_event_batches": sync_event_calls.get(dev, 0),
            "web_play_calls": web_play_calls if dev == "mspot_web" else 0,
            "unique_tracks": len(counts),
            "active_days": len(dev_days.get(dev, set())),
            "top_track_ids": [[tid, cnt] for tid, cnt in counts.most_common(15)],
        }

    days_sorted = sorted(all_days)
    result = {
        "available": True,
        "from_cache": False,
        "parsed_at": datetime.now().isoformat(timespec="seconds"),
        "window_start": days_sorted[0] if days_sorted else None,
        "window_end": days_sorted[-1] if days_sorted else None,
        "days_count": len(days_sorted),
        "devices": devices_out,
        "hourly": dict(hourly),
        "weekday": dict(weekday),
    }

    try:
        atomic_write_json(DEVICE_LOG_CACHE_FILE, result)
    except Exception:
        pass
    return result


def fetch_play_events() -> list[dict]:
    """Reads live future-proof append-only play_events from mspot.db and okum.db (deduplicated)."""
    events = []
    seen_keys = set()
    for db_path, default_surface in ((MSPOT_DB, "web"), (OKUM_DB, "okum_desktop")):
        if not db_path.is_file():
            continue
        try:
            con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
            con.row_factory = sqlite3.Row
            has_tbl = con.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='play_events'"
            ).fetchone()
            if has_tbl:
                for r in con.execute(
                    "SELECT track_id, filepath, title, artist, duration, surface, device_id, device_name, played_at FROM play_events WHERE played_at LIKE ?",
                    (f"{TARGET_YEAR}%",),
                ):
                    d = dict(r)
                    surface = d.get("surface") or default_surface
                    d["surface"] = surface
                    raw_ts = str(d.get("played_at") or "").strip().replace("Z", "+00:00")
                    ts_key = raw_ts[:19]
                    if raw_ts:
                        try:
                            dt_aware = datetime.fromisoformat(raw_ts)
                            if dt_aware.tzinfo is None:
                                dt_aware = dt_aware.astimezone()
                            ts_key = dt_aware.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")
                        except Exception:
                            pass
                    dedup_key = (d.get("filepath") or "", surface, ts_key)
                    if dedup_key in seen_keys:
                        continue
                    seen_keys.add(dedup_key)
                    events.append(d)
            con.close()
        except Exception:
            continue
    return events


def build_wrapped() -> dict:
    t0 = time.monotonic()

    # 1. Read MSpot DB
    m_by_fp = {}
    m_by_id = {}
    paired_devices = []
    if MSPOT_DB.is_file():
        con = sqlite3.connect(f"file:{MSPOT_DB}?mode=ro", uri=True)
        con.row_factory = sqlite3.Row
        for r in con.execute("SELECT * FROM music_tracks"):
            d = dict(r)
            m_by_fp[d["filepath"]] = d
            m_by_id[d["id"]] = d
        try:
            for r in con.execute(
                "SELECT device_id, device_name, device_model, last_ip, paired_at, last_seen_at FROM paired_devices"
            ):
                d = dict(r)
                # Filter out localhost test fixtures
                if "test" in (d.get("device_id") or "").lower() or d.get("last_ip") == "127.0.0.1":
                    continue
                paired_devices.append(d)
        except Exception:
            pass
        con.close()

    # 2. Read Okum Desktop DB (Pure Music ONLY — music_tracks)
    o_by_fp = {}
    if OKUM_DB.is_file():
        con = sqlite3.connect(f"file:{OKUM_DB}?mode=ro", uri=True)
        con.row_factory = sqlite3.Row
        for r in con.execute("SELECT * FROM music_tracks"):
            d = dict(r)
            o_by_fp[d["filepath"]] = d
        con.close()

    # 3. Read Mphathisi AI Music Agent DB (music_runs + mspot telemetry)
    ai_runs = []
    ai_telemetry_count = 0
    if MPHATHISIAS_DB.is_file():
        try:
            con = sqlite3.connect(f"file:{MPHATHISIAS_DB}?mode=ro", uri=True)
            con.row_factory = sqlite3.Row
            for r in con.execute(
                """
                SELECT id, user_request, track_title, artist_name, album_name,
                       release_year, duration_seconds, genre, status, audio_source,
                       download_filename, created_at
                FROM music_runs
                ORDER BY created_at DESC
                """
            ):
                ai_runs.append(dict(r))
            ai_telemetry_count = con.execute(
                "SELECT COUNT(*) FROM telemetry_events WHERE service = 'mspot'"
            ).fetchone()[0]
            con.close()
        except Exception:
            pass

    # 4. Read Apache device logs (or cached snapshot) + live play_events
    apache_data = parse_apache_device_logs()
    live_events = fetch_play_events()

    # 5. Unified file-level merge across MSpot + Okum
    all_fps = set(m_by_fp) | set(o_by_fp)
    total_library_tracks = len(all_fps)

    # Catalog artist counts across entire vault for Deep Cuts trivia
    vault_source_counts = Counter()
    vault_ext_counts = Counter()
    played_fps = []
    for fp in all_fps:
        mr = m_by_fp.get(fp, {})
        or_ = o_by_fp.get(fp, {})
        src = mr.get("source") or (
            "ssd" if fp.startswith("/mnt/ssd_e/") else (
                "downloads" if "/downloads/" in fp.lower() else "music"
            )
        )
        vault_source_counts[src] += 1
        ext = (mr.get("ext") or or_.get("ext") or Path(fp).suffix or ".mp3").lower().lstrip(".")
        vault_ext_counts[ext] += 1
        mp = int(mr.get("play_count") or 0)
        op = int(or_.get("play_count") or 0)
        if mp > 0 or op > 0:
            played_fps.append(fp)

    # Read cached/fresh mutagen tags for all played files
    tags_by_fp = read_audio_tags_cached(played_fps)

    # Build enriched file-level records
    file_records = []
    folder_plays = Counter()
    ext_plays = Counter()
    source_plays = Counter()
    hourly_lp = Counter()
    weekday_lp = Counter()
    monthly_tracks = defaultdict(list)
    all_timestamps = []

    for fp in played_fps:
        mr = m_by_fp.get(fp, {})
        or_ = o_by_fp.get(fp, {})
        mp = int(mr.get("play_count") or 0)
        op_raw = or_.get("okum_play_count") if or_.get("okum_play_count") is not None else or_.get("play_count")
        op = int(op_raw or 0)
        plays = max(mp, op)
        if plays <= 0:
            continue

        tag = tags_by_fp.get(fp, {})
        dur = float(tag.get("dur") or 0.0)
        if dur <= 0:
            d_raw = max(int(mr.get("duration") or 0), int(or_.get("duration") or 0))
            if d_raw > 1000:
                dur = round(d_raw / 1000.0, 2)
            elif d_raw > 0:
                dur = float(d_raw)
        if dur <= 0:
            dur = 210.0  # Sensible 3:30 fallback only when unreadable

        db_artist = mr.get("artist") or or_.get("artist") or ""
        db_title = mr.get("title") or or_.get("title") or Path(fp).stem
        filename = mr.get("filename") or or_.get("filename") or Path(fp).name
        artist, title = resolve_artist_and_title(
            db_artist, db_title, filename, tag.get("artist", ""), tag.get("title", "")
        )

        # Normalize duration anomalies (avoid bogus > 45min unless really long mix)
        src = mr.get("source") or (
            "ssd" if fp.startswith("/mnt/ssd_e/") else (
                "downloads" if "/downloads/" in fp.lower() else "music"
            )
        )
        ext = (mr.get("ext") or or_.get("ext") or Path(fp).suffix or ".mp3").lower().lstrip(".")
        fav = max(int(mr.get("is_favorite") or 0), int(or_.get("is_favorite") or 0))
        lp_m = mr.get("last_played_at") or ""
        lp_o = or_.get("last_played_at") or ""
        dt_m = parse_timestamp(lp_m)
        dt_o = parse_timestamp(lp_o)
        dt_best = max([d for d in (dt_m, dt_o) if d is not None], default=None)
        lp_best = dt_best.isoformat(timespec="seconds") if dt_best else (lp_m or lp_o or "")

        if dt_best and str(dt_best.year) == TARGET_YEAR:
            all_timestamps.append(dt_best)
            hourly_lp[f"{dt_best.hour:02d}"] += 1
            weekday_lp[dt_best.strftime("%a")] += 1

        # Track folder bucket for vault trivia
        parts = fp.split("/")
        if fp.startswith("/mnt/ssd_e/mspot/") and len(parts) > 5:
            folder_name = parts[4]
        elif fp.startswith("/mnt/ssd_e/mspot/"):
            folder_name = "SSD Root"
        elif "/Downloads/" in fp:
            folder_name = "Downloads"
        elif "/Music/" in fp:
            folder_name = "Music / " + (parts[4] if len(parts) > 5 else "Root")
        else:
            folder_name = "Local Vault"

        folder_plays[folder_name] += plays
        ext_plays[ext.upper()] += plays
        source_plays[src] += plays

        vibe = classify_vibe(artist, title, fp, tag.get("genre", ""))
        mspot_id = mr.get("id") or ""
        okum_id = or_.get("id") or ""
        fp_hash = hashlib.md5(fp.encode("utf-8", errors="ignore")).hexdigest()[:16]

        art_mtime = get_cached_art_mtime(fp)
        v_qs = f"&v={art_mtime}" if art_mtime > 0 else ""

        # Build playable URLs (prefer MSpot direct stream/art; fallback to Wrapped safe Okum proxy)
        if mspot_id:
            art_url = f"/mspot/art.php?id={mspot_id}"
            art_url = f"/mspot/art.php?id={mspot_id}{v_qs}"
            stream_url = f"/mspot/stream.php?id={mspot_id}"
        else:
            art_url = f"/mspot-wrapped/api.php?action=art&okum_id={okum_id}"
            art_url = f"/mspot-wrapped/api.php?action=art&okum_id={okum_id}{v_qs}"
            stream_url = f"/mspot-wrapped/api.php?action=stream&okum_id={okum_id}"

        rec = {
            "filepath": fp,
            "fp_hash": fp_hash,
            "mspot_id": mspot_id,
            "okum_id": okum_id,
            "title": title,
            "artist": artist,
            "plays": plays,
            "mspot_plays": mp,
            "okum_plays": op,
            "duration_sec": round(dur, 1),
            "minutes": round((plays * dur) / 60.0, 1),
            "is_favorite": fav,
            "last_played_at": lp_best,
            "dt_best": dt_best,
            "source": src,
            "ext": ext.upper(),
            "vibe": vibe,
            "year_tag": tag.get("year", ""),
            "has_cached_art": get_cached_art_exists(fp),
            "has_cached_art": art_mtime > 0,
            "art_url": art_url,
            "stream_url": stream_url,
            "folder": folder_name,
        }
        file_records.append(rec)

        if dt_best and str(dt_best.year) == TARGET_YEAR:
            ym = dt_best.strftime("%Y-%m")
            monthly_tracks[ym].append(rec)

    # 6. Canonical Song Folding (merge duplicate copies like .mp3 + .m4a or Downloads + Music)
    # Two files belong to the same canonical song if they share canonical_song_key AND duration within 10s
    grouped = defaultdict(list)
    for rec in file_records:
        ckey = canonical_song_key(rec["artist"], rec["title"])
        placed = False
        for existing_key in list(grouped.keys()):
            if existing_key.startswith(ckey + "|"):
                rep = grouped[existing_key][0]
                if abs(rep["duration_sec"] - rec["duration_sec"]) <= 12.0:
                    grouped[existing_key].append(rec)
                    placed = True
                    break
        if not placed:
            dur_bucket = int(rec["duration_sec"] // 15)
            grouped[f"{ckey}|{dur_bucket}"].append(rec)

    canonical_songs = []
    mspot_id_to_canonical = {}
    for _gkey, copies in grouped.items():
        # Prefer copy with mspot_id + cached art + highest plays as display winner
        copies.sort(
            key=lambda x: (
                1 if x["mspot_id"] else 0,
                1 if x["has_cached_art"] else 0,
                x["plays"],
                len(x["title"]),
            ),
            reverse=True,
        )
        winner = copies[0]
        total_plays = sum(c["plays"] for c in copies)
        total_mspot = sum(c["mspot_plays"] for c in copies)
        total_okum = sum(c["okum_plays"] for c in copies)
        total_mins = round(sum(c["minutes"] for c in copies), 1)
        is_fav = max(c["is_favorite"] for c in copies)
        best_lp = max((c["last_played_at"] for c in copies if c["last_played_at"]), default="")
        song_obj = {
            "id": winner["mspot_id"] or winner["okum_id"] or winner["fp_hash"],
            "mspot_id": winner["mspot_id"],
            "okum_id": winner["okum_id"],
            "title": winner["title"],
            "artist": winner["artist"],
            "plays": total_plays,
            "mspot_plays": total_mspot,
            "okum_plays": total_okum,
            "copy_count": len(copies),
            "duration_sec": winner["duration_sec"],
            "minutes": total_mins,
            "is_favorite": is_fav,
            "last_played_at": best_lp,
            "source": winner["source"],
            "ext": winner["ext"],
            "vibe": winner["vibe"],
            "art_url": winner["art_url"],
            "stream_url": winner["stream_url"],
            "has_cached_art": any(c["has_cached_art"] for c in copies),
        }
        canonical_songs.append(song_obj)
        for c in copies:
            if c["mspot_id"]:
                mspot_id_to_canonical[c["mspot_id"]] = song_obj

    canonical_songs.sort(key=lambda x: (-x["plays"], -x["minutes"], x["title"].lower()))
    for idx, s in enumerate(canonical_songs, 1):
        s["rank"] = idx

    # 7. Headline totals
    total_plays = sum(s["plays"] for s in canonical_songs)
    total_minutes = round(sum(s["minutes"] for s in canonical_songs), 1)
    total_hours = round(total_minutes / 60.0, 1)
    total_days = round(total_hours / 24.0, 2)
    unique_tracks_played = len(canonical_songs)
    vault_explored_pct = round((len(played_fps) / max(1, total_library_tracks)) * 100.0, 1)
    favorites = [s for s in canonical_songs if s["is_favorite"] == 1]

    # 8. Top Artists (exclude generic noise from artist leaderboard, keep count honest)
    artist_buckets = defaultdict(list)
    for s in canonical_songs:
        a = s["artist"]
        if not a or a.lower() in UPLOADER_NOISE:
            continue
        # Primary artist grouping (strip featured artists only for primary attribution if comma/ft)
        primary = re.split(r"\s+(?:ft\.?|feat\.?)\s+", a, maxsplit=1, flags=re.I)[0].strip()
        primary = normalize_artist(primary)
        artist_buckets[primary].append(s)

    top_artists = []
    for artist_name, songs in artist_buckets.items():
        songs_sorted = sorted(songs, key=lambda x: (-x["plays"], -x["minutes"]))
        a_plays = sum(x["plays"] for x in songs)
        a_mins = round(sum(x["minutes"] for x in songs), 1)
        sig_song = songs_sorted[0]
        vibe_counts = Counter(x["vibe"] for x in songs)
        top_artists.append({
            "artist": artist_name,
            "plays": a_plays,
            "minutes": a_mins,
            "hours": round(a_mins / 60.0, 1),
            "track_count": len(songs),
            "top_track_title": sig_song["title"],
            "top_track_plays": sig_song["plays"],
            "art_url": sig_song["art_url"],
            "stream_url": sig_song["stream_url"],
            "vibe": vibe_counts.most_common(1)[0][0],
        })
    top_artists.sort(key=lambda x: (-x["plays"], -x["minutes"], x["artist"].lower()))
    for idx, a in enumerate(top_artists, 1):
        a["rank"] = idx

    # 9. Sound DNA (Vibe Breakdown) + Dynamic Listener Persona
    vibe_plays = Counter()
    vibe_tracks = Counter()
    vibe_artists = defaultdict(Counter)
    for s in canonical_songs:
        v = s["vibe"]
        vibe_plays[v] += s["plays"]
        vibe_tracks[v] += 1
        if s["artist"].lower() not in UPLOADER_NOISE:
            vibe_artists[v][s["artist"]] += s["plays"]

    sound_dna_items = []
    for vibe_name, plays in vibe_plays.most_common():
        pct = round((plays / max(1, total_plays)) * 100.0, 1)
        cfg = VIBE_CATALOG.get(vibe_name, {"color": "#8b5cf6", "accent": "#a78bfa"})
        sound_dna_items.append({
            "vibe": vibe_name,
            "plays": plays,
            "pct": pct,
            "tracks": vibe_tracks[vibe_name],
            "color": cfg["color"],
            "accent": cfg["accent"],
            "top_artists": [a for a, _ in vibe_artists[vibe_name].most_common(3)],
        })

    # 10. Rhythm: Hourly + Monthly + Weekday
    # Combine last_played_at hours + sessionized Apache hours + live play_events
    hourly_combined = Counter(hourly_lp)
    for hh, cnt in (apache_data.get("hourly") or {}).items():
        hourly_combined[hh] += int(cnt)
    weekday_combined = Counter(weekday_lp)
    for wd, cnt in (apache_data.get("weekday") or {}).items():
        weekday_combined[wd] += int(cnt)

    for ev in live_events:
        dt = parse_timestamp(ev.get("played_at"))
        if dt:
            hourly_combined[f"{dt.hour:02d}"] += 1
            weekday_combined[dt.strftime("%a")] += 1

    hourly_list = [{"hour": f"{h:02d}", "count": int(hourly_combined.get(f"{h:02d}", 0))} for h in range(24)]
    total_hr_obs = sum(x["count"] for x in hourly_list) or 1
    peak_hour_obj = max(hourly_list, key=lambda x: x["count"])
    peak_h = int(peak_hour_obj["hour"])

    dawn_cnt = sum(hourly_combined.get(f"{h:02d}", 0) for h in range(4, 9))
    day_cnt = sum(hourly_combined.get(f"{h:02d}", 0) for h in range(9, 17))
    eve_cnt = sum(hourly_combined.get(f"{h:02d}", 0) for h in range(17, 22))
    night_cnt = sum(hourly_combined.get(f"{h:02d}", 0) for h in (22, 23, 0, 1, 2, 3))

    if 4 <= peak_h <= 8:
        peak_window = "Dawn Sessions (05:00–07:00)"
    elif 9 <= peak_h <= 16:
        peak_window = "Daytime Focus (09:00–16:00)"
    elif 17 <= peak_h <= 21:
        peak_window = "Golden Hour & Evening (17:00–21:00)"
    else:
        peak_window = "Late-Night Owls (22:00–03:00)"

    # Build listener persona strictly from real patterns
    top_vibe_name = sound_dna_items[0]["vibe"] if sound_dna_items else "Global Pop & Indie Anthems"
    second_vibe_name = sound_dna_items[1]["vibe"] if len(sound_dna_items) > 1 else ""
    if dawn_cnt >= eve_cnt and dawn_cnt >= night_cnt:
        persona_title = "The Dawn Frequency Architect"
        persona_sub = f"You kick off mornings early ({peak_hour_obj['hour']}:00 peak) blending {top_vibe_name} with {second_vibe_name or 'deep vault cuts'} across every device you own."
    elif eve_cnt >= dawn_cnt:
        persona_title = "The Golden-Hour Selector"
        persona_sub = f"Your sound peaks as the day winds down ({peak_hour_obj['hour']}:00), fusing {top_vibe_name} and {second_vibe_name or 'timeless classics'} from desktop to BT3401."
    else:
        persona_title = "The Midnight Signal Curator"
        persona_sub = f"Late hours belong to your vault — weaving {top_vibe_name} into nocturnal sessions across Okum, Galaxy A17, and Master Pi."

    # Monthly pulse (honestly grounded in last_played_at + acquisition activity)
    month_names = {
        "01": "Jan", "02": "Feb", "03": "Mar", "04": "Apr", "05": "May", "06": "Jun",
        "07": "Jul", "08": "Aug", "09": "Sep", "10": "Oct", "11": "Nov", "12": "Dec",
    }
    monthly_list = []
    for ym in sorted(monthly_tracks.keys()):
        recs = sorted(monthly_tracks[ym], key=lambda x: (-x["plays"], -x["minutes"]))
        top_r = recs[0]
        monthly_list.append({
            "ym": ym,
            "label": month_names.get(ym[5:7], ym),
            "active_tracks": len(recs),
            "recorded_plays": sum(r["plays"] for r in recs),
            "top_track": top_r["title"],
            "top_artist": top_r["artist"],
            "top_art_url": top_r["art_url"],
        })

    weekday_order = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    weekday_list = [{"day": d, "count": int(weekday_combined.get(d, 0))} for d in weekday_order]

    # 11. 4-Surface Multi-Device Ecosystem Breakdown
    def resolve_log_top_tracks(tid_pairs: list) -> list[dict]:
        out = []
        for tid, cnt in tid_pairs:
            can = mspot_id_to_canonical.get(tid)
            if not can and tid in m_by_id:
                row = m_by_id[tid]
                a, t = resolve_artist_and_title(row.get("artist", ""), row.get("title", ""), row.get("filename", ""), "", "")
                can = {
                    "id": tid,
                    "title": t,
                    "artist": a,
                    "art_url": f"/mspot/art.php?id={tid}",
                    "stream_url": f"/mspot/stream.php?id={tid}",
                }
            if can:
                out.append({
                    "id": can["id"],
                    "title": can["title"],
                    "artist": can["artist"],
                    "streams": int(cnt),
                    "art_url": can["art_url"],
                    "stream_url": can["stream_url"],
                })
            if len(out) >= 5:
                break
        return out

    # Okum Desktop top 5 directly from okum.db okum_play_count (desktop-only plays)
    okum_top = sorted(
        [s for s in canonical_songs if s["okum_plays"] > 0],
        key=lambda x: (-x["okum_plays"], -x["plays"]),
    )[:5]
    okum_total_plays = sum(
        int(r.get("okum_play_count") if r.get("okum_play_count") is not None else (r.get("play_count") or 0))
        for r in o_by_fp.values()
    )
    okum_unique = sum(
        1 for r in o_by_fp.values()
        if int(r.get("okum_play_count") if r.get("okum_play_count") is not None else (r.get("play_count") or 0)) > 0
    )

    pi_meta = next((d for d in paired_devices if "master_pi" in d["device_id"].lower()), None)
    a17_devices = [d for d in paired_devices if "master_pi" not in d["device_id"].lower()]
    a17_meta = sorted(a17_devices, key=lambda x: x.get("last_seen_at") or "", reverse=True)[0] if a17_devices else None

    ap_devs = apache_data.get("devices") or {}
    pi_log = ap_devs.get("master_pi", {})
    a17_log = ap_devs.get("galaxy_a17", {})
    web_log = ap_devs.get("mspot_web", {})

    # Add live play_events counts per surface (for instant future-proof updates!)
    live_by_surface = Counter(ev.get("surface") for ev in live_events)

    ecosystem = {
        "apache_window": {
            "start": apache_data.get("window_start"),
            "end": apache_data.get("window_end"),
            "days": apache_data.get("days_count", 0),
        },
        "surfaces": [
            {
                "key": "okum_desktop",
                "name": "Okum Desktop",
                "subtitle": "Native Linux PyQt6 Music Engine",
                "badge": "ALL-TIME 2026 DB",
                "color": "#a855f7",
                "metric_label": "Recorded Plays",
                "metric_value": okum_total_plays,
                "unique_tracks": okum_unique,
                "active_days": None,
                "live_events": live_by_surface.get("okum_desktop", 0),
                "top_tracks": [
                    {
                        "id": s["id"],
                        "title": s["title"],
                        "artist": s["artist"],
                        "streams": s["okum_plays"],
                        "art_url": s["art_url"],
                        "stream_url": s["stream_url"],
                    }
                    for s in okum_top
                ],
            },
            {
                "key": "galaxy_a17",
                "name": a17_meta["device_name"] if a17_meta else "Galaxy A17 Mobile",
                "subtitle": f"{a17_meta['device_model']} • Native Flutter APK" if a17_meta else "MSpot Mobile APK",
                "badge": f"PAIRED {(a17_meta['paired_at'][:10] if a17_meta else 'NOV 2026')}",
                "color": "#ec4899",
                "metric_label": "Sessionized Streams",
                "metric_value": int(a17_log.get("sessionized_streams", 0)) + live_by_surface.get("mobile", 0),
                "raw_hits": int(a17_log.get("raw_http_hits", 0)),
                "unique_tracks": int(a17_log.get("unique_tracks", 0)),
                "active_days": int(a17_log.get("active_days", 0)),
                "last_seen_at": a17_meta["last_seen_at"] if a17_meta else None,
                "live_events": live_by_surface.get("mobile", 0),
                "top_tracks": resolve_log_top_tracks(a17_log.get("top_track_ids", [])),
            },
            {
                "key": "master_pi",
                "name": pi_meta["device_name"] if pi_meta else "Master Pi 4",
                "subtitle": pi_meta["device_model"] if pi_meta else "Raspberry Pi 4B + BT3401 Speaker",
                "badge": f"BT3401 • PAIRED {(pi_meta['paired_at'][:10] if pi_meta else 'NOV 2026')}",
                "color": "#38bdf8",
                "metric_label": "Speaker Sessions",
                "metric_value": int(pi_log.get("sessionized_streams", 0)) + live_by_surface.get("master_pi", 0),
                "raw_hits": int(pi_log.get("raw_http_hits", 0)),
                "unique_tracks": int(pi_log.get("unique_tracks", 0)),
                "active_days": int(pi_log.get("active_days", 0)),
                "last_seen_at": pi_meta["last_seen_at"] if pi_meta else None,
                "live_events": live_by_surface.get("master_pi", 0),
                "top_tracks": resolve_log_top_tracks(pi_log.get("top_track_ids", [])),
            },
            {
                "key": "mspot_web",
                "name": "MSpot Web Player",
                "subtitle": "Gateway Browser Streamer",
                "badge": "GATEWAY WEB",
                "color": "#10b981",
                "metric_label": "Web Play Triggers",
                "metric_value": max(int(web_log.get("web_play_calls", 0)), int(web_log.get("sessionized_streams", 0))) + live_by_surface.get("web", 0),
                "raw_hits": int(web_log.get("raw_http_hits", 0)),
                "unique_tracks": int(web_log.get("unique_tracks", 0)),
                "active_days": int(web_log.get("active_days", 0)),
                "live_events": live_by_surface.get("web", 0),
                "top_tracks": resolve_log_top_tracks(web_log.get("top_track_ids", [])),
            },
        ],
    }

    # 12. Mphathisi AI Music Agent ("Hunted & Acquired" -> On Repeat!)
    completed_runs = [r for r in ai_runs if r.get("status") == "completed"]
    ai_sources = Counter(r.get("audio_source") or "Direct Relay" for r in completed_runs)

    # Match completed AI acquisitions against canonical played songs
    hunted_matches = []
    seen_hunted_titles = set()
    for r in completed_runs:
        rt = clean_base_str(r.get("track_title") or "")
        ra = normalize_artist(r.get("artist_name") or "")
        if not rt or rt.lower() in seen_hunted_titles:
            continue
        seen_hunted_titles.add(rt.lower())
        rt_norm = re.sub(r"[^a-z0-9]+", "", rt.lower())
        best_match = None
        for s in canonical_songs:
            st_norm = re.sub(r"[^a-z0-9]+", "", s["title"].lower())
            if len(rt_norm) >= 4 and (rt_norm in st_norm or st_norm in rt_norm):
                if best_match is None or s["plays"] > best_match["plays"]:
                    best_match = s
        hunted_matches.append({
            "track_title": rt,
            "artist_name": ra if ra.lower() != "mspot master" else (best_match["artist"] if best_match else "Local Music"),
            "acquired_at": (r.get("created_at") or "")[:10],
            "audio_source": r.get("audio_source") or "AI Relay",
            "plays_since": best_match["plays"] if best_match else 0,
            "art_url": best_match["art_url"] if best_match else "",
            "stream_url": best_match["stream_url"] if best_match else "",
            "matched_id": best_match["id"] if best_match else "",
        })
    hunted_matches.sort(key=lambda x: (-x["plays_since"], x["acquired_at"]))

    ai_hunted = {
        "total_runs": len(ai_runs),
        "completed": len(completed_runs),
        "telemetry_events": ai_telemetry_count,
        "sources": [{"name": k, "count": v} for k, v in ai_sources.most_common()],
        "highlights": hunted_matches[:10],
        "hunted_and_replayed_count": sum(1 for h in hunted_matches if h["plays_since"] > 0),
    }

    # 13. Vault Deep Cuts & Fun Pure-Music Trivia
    # Filter realistic audio durations for longest/shortest (exclude > 60 min mixes or < 15s glitches)
    valid_dur_songs = [s for s in canonical_songs if 15.0 <= s["duration_sec"] <= 3600.0]
    longest_played = max(valid_dur_songs, key=lambda x: x["duration_sec"]) if valid_dur_songs else None
    repeated_songs = [s for s in valid_dur_songs if s["plays"] >= 5]
    shortest_repeated = min(repeated_songs, key=lambda x: x["duration_sec"]) if repeated_songs else None

    heavy_rotation = sum(1 for s in canonical_songs if s["plays"] >= 10)
    one_timers = sum(1 for s in canonical_songs if s["plays"] == 1)

    # Clean folder display names (ignore single-file root entries)
    clean_folders = [
        {"name": name, "plays": plays}
        for name, plays in folder_plays.most_common(12)
        if not name.lower().endswith((".mp3", ".m4a", ".wav", ".flac", ".ogg"))
    ][:6]

    vault_deep_cuts = {
        "longest_played": {
            "title": longest_played["title"],
            "artist": longest_played["artist"],
            "duration_sec": longest_played["duration_sec"],
            "plays": longest_played["plays"],
            "art_url": longest_played["art_url"],
            "stream_url": longest_played["stream_url"],
        } if longest_played else None,
        "shortest_repeated": {
            "title": shortest_repeated["title"],
            "artist": shortest_repeated["artist"],
            "duration_sec": shortest_repeated["duration_sec"],
            "plays": shortest_repeated["plays"],
            "art_url": shortest_repeated["art_url"],
            "stream_url": shortest_repeated["stream_url"],
        } if shortest_repeated else None,
        "heavy_rotation_count": heavy_rotation,
        "one_play_discoveries": one_timers,
        "source_split": [
            {"source": k.upper(), "tracks": vault_source_counts[k], "plays": source_plays[k]}
            for k in ("ssd", "downloads", "music")
            if vault_source_counts[k] > 0
        ],
        "format_split": [
            {"ext": k, "plays": v} for k, v in ext_plays.most_common(5)
        ],
        "top_folders": clean_folders,
        "favorites": [
            {
                "id": f["id"],
                "title": f["title"],
                "artist": f["artist"],
                "plays": f["plays"],
                "art_url": f["art_url"],
                "stream_url": f["stream_url"],
            }
            for f in favorites[:10]
        ],
    }

    # Date span
    all_timestamps.sort()
    span_start = all_timestamps[0].strftime("%Y-%m-%d") if all_timestamps else "2026-05-25"
    span_end = all_timestamps[-1].strftime("%Y-%m-%d") if all_timestamps else datetime.now().strftime("%Y-%m-%d")
    days_spanned = max(1, (all_timestamps[-1] - all_timestamps[0]).days + 1) if len(all_timestamps) >= 2 else 1

    payload = {
        "meta": {
            "year": int(TARGET_YEAR),
            "generated_at": datetime.now().isoformat(timespec="seconds"),
            "build_ms": int((time.monotonic() - t0) * 1000),
            "span_start": span_start,
            "span_end": span_end,
            "days_spanned": days_spanned,
            "live_play_events": len(live_events),
            "apache_log_mode": "cached" if apache_data.get("from_cache") else "live",
            "pure_music": True,
        },
        "headline": {
            "total_plays": total_plays,
            "total_minutes": total_minutes,
            "total_hours": total_hours,
            "total_days": total_days,
            "unique_tracks_played": unique_tracks_played,
            "total_library_tracks": total_library_tracks,
            "vault_explored_pct": vault_explored_pct,
            "unique_artists_played": len(artist_buckets),
            "favorites_count": len(favorites),
            "repeat_factor": round(total_plays / max(1, unique_tracks_played), 2),
        },
        "persona": {
            "title": persona_title,
            "subtitle": persona_sub,
            "peak_window": peak_window,
            "peak_hour": peak_hour_obj["hour"],
            "top_vibe": top_vibe_name,
        },
        "top_songs": canonical_songs[:50],
        "top_artists": top_artists[:30],
        "sound_dna": sound_dna_items,
        "rhythm": {
            "hourly": hourly_list,
            "peak_hour": peak_hour_obj["hour"],
            "peak_window": peak_window,
            "buckets": {
                "dawn": round((dawn_cnt / total_hr_obs) * 100.0, 1),
                "day": round((day_cnt / total_hr_obs) * 100.0, 1),
                "evening": round((eve_cnt / total_hr_obs) * 100.0, 1),
                "night": round((night_cnt / total_hr_obs) * 100.0, 1),
            },
            "monthly": monthly_list,
            "weekday": weekday_list,
        },
        "ecosystem": ecosystem,
        "ai_hunted": ai_hunted,
        "vault_deep_cuts": vault_deep_cuts,
    }

    atomic_write_json(OUTPUT_JSON_FILE, payload)
    return payload


def main():
    parser = argparse.ArgumentParser(description="Build MSpot x Okum Wrapped 2026 JSON snapshot.")
    parser.add_argument("--summary", action="store_true", help="Print a concise CLI summary after build.")
    args = parser.parse_args()

    data = build_wrapped()
    if args.summary:
        h = data["headline"]
        print(f"MSpot x Okum Wrapped {data['meta']['year']} built in {data['meta']['build_ms']}ms")
        print(f"Span: {data['meta']['span_start']} -> {data['meta']['span_end']} ({data['meta']['days_spanned']} days)")
        print(f"Totals: {h['total_plays']} plays | {h['total_minutes']} mins ({h['total_hours']} hrs / {h['total_days']} days)")
        print(f"Library: {h['unique_tracks_played']} unique songs played / {h['total_library_tracks']} vault ({h['vault_explored_pct']}%) | {h['unique_artists_played']} artists")
        print(f"Persona: {data['persona']['title']} ({data['persona']['peak_window']})")
        print("\nTop 10 Songs:")
        for s in data["top_songs"][:10]:
            print(f"  #{s['rank']:2d} [{s['plays']:2d} plays | {s['minutes']:5.1f}m | {s['copy_count']}x] {s['artist']} — {s['title']}")
        print("\nTop 10 Artists:")
        for a in data["top_artists"][:10]:
            print(f"  #{a['rank']:2d} [{a['plays']:3d} plays | {a['track_count']:2d} tracks] {a['artist']} ({a['vibe']})")
        print("\nSound DNA:")
        for v in data["sound_dna"]:
            print(f"  {v['pct']:5.1f}% ({v['plays']:4d} plays) | {v['vibe']} -> {', '.join(v['top_artists'])}")
        print("\n4-Surface Ecosystem:")
        for surf in data["ecosystem"]["surfaces"]:
            top1 = surf["top_tracks"][0] if surf["top_tracks"] else None
            t1_str = f"{top1['artist']} — {top1['title']} ({top1['streams']})" if top1 else "n/a"
            print(f"  {surf['name']:18s}: {surf['metric_value']:4d} {surf['metric_label']} | {surf['unique_tracks']} tracks | #1: {t1_str}")
        print("\nAI Agent Hunted -> Replayed:")
        for hm in data["ai_hunted"]["highlights"][:6]:
            print(f"  [{hm['plays_since']:2d} plays] {hm['artist_name']} — {hm['track_title']} (acquired {hm['acquired_at']})")


if __name__ == "__main__":
    main()
