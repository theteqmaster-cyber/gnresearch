#!/usr/bin/env python3
"""
voice_assistant.py — Master Pi General Conversational Voice Assistant.

Pipeline (works online directly on Pi 4, even when PC/Gateway is powered OFF):
  1. STT  : Groq `whisper-large-v3-turbo` (fallback `whisper-large-v3`)
  2. Brain: Groq `openai/gpt-oss-120b` (fallback `openai/gpt-oss-20b` / `qwen/qwen3.8-27b`)
            equipped with live `web_search` tool (DuckDuckGo + Wikipedia + current date/time)
  3. TTS  : Groq `canopylabs/orpheus-v1-english` neural voice (chunked <=185 chars for zero 400s),
            played straight to the active PipeWire sink (BT3401 Bluetooth or Wired 3.5mm jack)
            via `pw-play`, with smart Okum Music pause/resume ducking and instant Stop Speaking.
"""

from __future__ import annotations

import html
import json
import os
import re
import shutil
import subprocess
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

GROQ_API_BASE = "https://api.groq.com/openai/v1"
STT_MODELS = ("whisper-large-v3-turbo", "whisper-large-v3")
LLM_MODELS = ("openai/gpt-oss-120b", "openai/gpt-oss-20b", "qwen/qwen3.8-27b")
TTS_MODEL = "canopylabs/orpheus-v1-english"
ORPHEUS_VOICES = ("troy", "diana", "hannah", "autumn", "austin", "daniel")
EDGE_VOICE_MAP = {
    "troy": "en-US-AndrewNeural",
    "diana": "en-US-AriaNeural",
    "hannah": "en-US-EmmaNeural",
    "autumn": "en-GB-SoniaNeural",
    "austin": "en-US-ChristopherNeural",
    "daniel": "en-GB-RyanNeural",
}

SEARCH_TOOL_SPEC = [
    {
        "type": "function",
        "function": {
            "name": "web_search",
            "description": (
                "Search the live internet for up-to-date facts, news, weather, sports scores, "
                "dates, prices, people, definitions, or anything you are not 100% certain about."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Concise search query to look up on the web.",
                    }
                },
                "required": ["query"],
            },
        },
    }
]


def _clean_html(raw: str) -> str:
    txt = re.sub(r"<[^>]+>", " ", raw or "")
    txt = html.unescape(txt)
    return re.sub(r"\s+", " ", txt).strip()


def live_web_search(query: str, max_results: int = 5) -> dict:
    """Zero-key resilient web search (DuckDuckGo HTML/Instant + Wikipedia fallback)."""
    q = (query or "").strip()
    if not q:
        return {"query": q, "results": []}

    results: list[dict] = []
    seen_urls: set[str] = set()
    ua = "Mozilla/5.0 (X11; Linux aarch64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"

    # 1. DuckDuckGo HTML endpoint (best live general web snippets)
    try:
        form = urllib.parse.urlencode({"q": q}).encode("utf-8")
        req = urllib.request.Request(
            "https://html.duckduckgo.com/html/",
            data=form,
            headers={
                "User-Agent": ua,
                "Content-Type": "application/x-www-form-urlencoded",
                "Accept-Language": "en-US,en;q=0.9",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=6.0) as resp:
            page = resp.read(300 * 1024).decode("utf-8", errors="ignore")

        blocks = re.split(r'<div[^>]+class="[^"]*result\b[^"]*"', page)
        for blk in blocks[1:]:
            link_m = re.search(r'<a[^>]+class="[^"]*result__a[^"]*"[^>]+href="([^"]+)"[^>]*>([\s\S]*?)</a>', blk)
            if not link_m:
                continue
            href = html.unescape(link_m.group(1))
            if "uddg=" in href:
                parsed = urllib.parse.parse_qs(urllib.parse.urlparse(href).query)
                href = parsed.get("uddg", [href])[0]
            title = _clean_html(link_m.group(2))
            snip_m = re.search(r'class="[^"]*result__snippet[^"]*"[^>]*>([\s\S]*?)</(?:a|div|span)>', blk)
            snippet = _clean_html(snip_m.group(1)) if snip_m else ""
            if not title or href in seen_urls:
                continue
            seen_urls.add(href)
            domain = urllib.parse.urlparse(href).netloc.replace("www.", "")
            results.append({
                "title": title[:140],
                "snippet": snippet[:320],
                "url": href,
                "source": domain or "web",
            })
            if len(results) >= max_results:
                break
    except Exception:
        pass

    # 2. DuckDuckGo Instant Answer API (fast facts / conversions / summaries)
    if len(results) < 3:
        try:
            qs = urllib.parse.urlencode({"q": q, "format": "json", "no_html": "1", "skip_disambig": "1"})
            req = urllib.request.Request(
                f"https://api.duckduckgo.com/?{qs}",
                headers={"User-Agent": "MasterPiVoice/5.0"},
            )
            with urllib.request.urlopen(req, timeout=4.5) as resp:
                j = json.loads(resp.read(120 * 1024).decode("utf-8", errors="ignore"))
            abstract = (j.get("AbstractText") or j.get("Answer") or "").strip()
            if abstract:
                url = j.get("AbstractURL") or "https://duckduckgo.com"
                if url not in seen_urls:
                    seen_urls.add(url)
                    results.insert(0, {
                        "title": j.get("Heading") or q,
                        "snippet": abstract[:360],
                        "url": url,
                        "source": j.get("AbstractSource") or "Instant Answer",
                    })
            for rt in (j.get("RelatedTopics") or [])[:3]:
                if isinstance(rt, dict) and rt.get("Text"):
                    u = rt.get("FirstURL") or ""
                    if u and u not in seen_urls:
                        seen_urls.add(u)
                        results.append({
                            "title": rt["Text"].split(" - ", 1)[0][:120],
                            "snippet": rt["Text"][:280],
                            "url": u,
                            "source": "DuckDuckGo",
                        })
        except Exception:
            pass

    # 3. Wikipedia Search API backup (reliable factual fallback)
    if len(results) < 2:
        try:
            qs = urllib.parse.urlencode({
                "action": "query",
                "list": "search",
                "srsearch": q,
                "srlimit": 3,
                "format": "json",
            })
            req = urllib.request.Request(
                f"https://en.wikipedia.org/w/api.php?{qs}",
                headers={"User-Agent": "MasterPiVoice/5.0 (local-assistant)"},
            )
            with urllib.request.urlopen(req, timeout=4.5) as resp:
                wj = json.loads(resp.read(120 * 1024).decode("utf-8", errors="ignore"))
            for item in (wj.get("query", {}).get("search") or [])[:3]:
                t = item.get("title") or ""
                url = f"https://en.wikipedia.org/wiki/{urllib.parse.quote(t.replace(' ', '_'))}"
                if t and url not in seen_urls:
                    seen_urls.add(url)
                    results.append({
                        "title": t,
                        "snippet": _clean_html(item.get("snippet") or "")[:300],
                        "url": url,
                        "source": "Wikipedia",
                    })
        except Exception:
            pass

    return {"query": q, "results": results[:max_results]}


def sanitize_for_speech(text: str) -> str:
    """Strips markdown syntax and URLs so spoken TTS sounds completely natural."""
    s = str(text or "")
    s = re.sub(r"```[\s\S]*?```", " ", s)
    s = re.sub(r"`([^`]+)`", r"\1", s)
    s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s)
    s = re.sub(r"https?://\S+", "", s)
    s = re.sub(r"[*_#~>|]+", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def split_speech_chunks(text: str, max_len: int = 185) -> list[str]:
    """Splits speech text cleanly at sentence/clause boundaries <= 185 chars for Orpheus TTS."""
    clean = sanitize_for_speech(text)
    if not clean:
        return []
    # Cap overly long monologues for crisp voice responses (~950 chars max spoken)
    if len(clean) > 950:
        clean = clean[:940].rsplit(" ", 1)[0].rstrip(",;:") + "."

    sentences = re.split(r"(?<=[.!?])\s+", clean)
    chunks: list[str] = []
    buf = ""
    for sent in sentences:
        sent = sent.strip()
        if not sent:
            continue
        if len(sent) <= max_len:
            if not buf:
                buf = sent
            elif len(buf) + 1 + len(sent) <= max_len:
                buf = f"{buf} {sent}"
            else:
                chunks.append(buf)
                buf = sent
        else:
            if buf:
                chunks.append(buf)
                buf = ""
            # Break long sentence at commas or words
            parts = re.split(r"(?<=[,;:])\s+", sent)
            sub = ""
            for p in parts:
                if len(p) <= max_len:
                    if not sub:
                        sub = p
                    elif len(sub) + 1 + len(p) <= max_len:
                        sub = f"{sub} {p}"
                    else:
                        chunks.append(sub)
                        sub = p
                else:
                    if sub:
                        chunks.append(sub)
                        sub = ""
                    words = p.split()
                    wbuf = ""
                    for w in words:
                        if len(wbuf) + 1 + len(w) <= max_len:
                            wbuf = f"{wbuf} {w}".strip()
                        else:
                            if wbuf:
                                chunks.append(wbuf)
                            wbuf = w[:max_len]
                    if wbuf:
                        chunks.append(wbuf)
            if sub:
                chunks.append(sub)
    if buf:
        chunks.append(buf)
    return chunks


class GroqVoiceAssistant:
    """General conversational voice assistant speaking through Pi's active PipeWire sink."""

    def __init__(self, get_key_fn, get_voice_fn, audio_eng=None):
        self._get_key = get_key_fn
        self._get_voice = get_voice_fn
        self.audio_eng = audio_eng

        self.lock = threading.RLock()
        self.history: list[dict] = []  # last 12 messages (6 turns)
        self.speaking: bool = False
        self.busy: bool = False
        self.last_error: str = ""
        self.last_user: str = ""
        self.last_reply: str = ""
        self._stop_event = threading.Event()
        self._active_proc: subprocess.Popen | None = None
        self._music_was_playing = False
        self._speak_gen = 0
        self._orpheus_blocked_until = 0.0

    def has_key(self) -> bool:
        return bool((self._get_key() or "").strip())

    def current_voice(self) -> str:
        v = str(self._get_voice() or "troy").strip().lower()
        return v if v in ORPHEUS_VOICES else "troy"

    def status(self) -> dict:
        with self.lock:
            return {
                "configured": self.has_key(),
                "speaking": self.speaking,
                "busy": self.busy,
                "voice": self.current_voice(),
                "voices": list(ORPHEUS_VOICES),
                "history_count": len(self.history),
                "last_error": self.last_error,
            }

    def get_history(self) -> list[dict]:
        with self.lock:
            return list(self.history)

    def clear_history(self):
        with self.lock:
            self.history.clear()
            self.last_error = ""

    def stop_speaking(self):
        self._stop_event.set()
        proc = None
        with self.lock:
            self._speak_gen += 1
            proc = self._active_proc
            self._active_proc = None
            self.speaking = False
            resume = self._music_was_playing
            self._music_was_playing = False
        if proc:
            try:
                proc.terminate()
                proc.wait(timeout=1.5)
            except Exception:
                try:
                    proc.kill()
                except Exception:
                    pass
        if resume and self.audio_eng:
            try:
                if self.audio_eng.play_state == "paused":
                    self.audio_eng.music_control("toggle")
            except Exception:
                pass

    # --- 1. Groq Whisper STT ---
    def _post_groq_json(self, path: str, payload: dict, timeout: float = 30.0) -> tuple[int, dict]:
        key = (self._get_key() or "").strip()
        if not key:
            return 401, {"error": {"message": "Groq API key not configured on Master Pi."}}
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        req = urllib.request.Request(
            f"{GROQ_API_BASE}{path}",
            data=data,
            headers={
                "Authorization": f"Bearer {key}",
                "Content-Type": "application/json",
                "User-Agent": "MasterPi/5.0",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.status, json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            raw = e.read().decode("utf-8", errors="ignore")
            try:
                return e.code, json.loads(raw)
            except Exception:
                return e.code, {"error": {"message": raw or f"Groq HTTP {e.code}"}}
        except Exception as e:
            return 503, {"error": {"message": f"Groq unreachable: {e}"}}

    def _transcode_to_wav(self, audio_bytes: bytes, ext_hint: str = "webm") -> bytes | None:
        if not shutil.which("ffmpeg"):
            return None
        with tempfile.TemporaryDirectory(prefix="mp_stt_") as td:
            src = Path(td) / f"in.{ext_hint or 'bin'}"
            dst = Path(td) / "out.wav"
            src.write_bytes(audio_bytes)
            try:
                res = subprocess.run(
                    ["ffmpeg", "-y", "-i", str(src), "-ac", "1", "-ar", "16000", "-f", "wav", str(dst)],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    timeout=10,
                )
                if res.returncode == 0 and dst.is_file() and dst.stat().st_size > 200:
                    return dst.read_bytes()
            except Exception:
                pass
        return None

    def transcribe_audio(self, audio_bytes: bytes, filename: str = "voice.m4a", mime: str = "audio/mp4") -> dict:
        key = (self._get_key() or "").strip()
        if not key:
            return {"ok": False, "error": "Groq API key not set on Master Pi."}
        if not audio_bytes or len(audio_bytes) < 200:
            return {"ok": False, "error": "Audio clip too short — speak clearly and try again."}

        def send_multipart(raw_bytes: bytes, fname: str, mtype: str, model: str) -> tuple[int, dict]:
            boundary = f"----MasterPiVoice{uuid.uuid4().hex}"
            parts = [
                f"--{boundary}\r\n"
                f'Content-Disposition: form-data; name="model"\r\n\r\n{model}\r\n',
                f"--{boundary}\r\n"
                f'Content-Disposition: form-data; name="response_format"\r\n\r\njson\r\n',
                f"--{boundary}\r\n"
                f'Content-Disposition: form-data; name="file"; filename="{fname}"\r\n'
                f"Content-Type: {mtype}\r\n\r\n",
            ]
            body = "".join(parts).encode("utf-8") + raw_bytes + f"\r\n--{boundary}--\r\n".encode("utf-8")
            req = urllib.request.Request(
                f"{GROQ_API_BASE}/audio/transcriptions",
                data=body,
                headers={
                    "Authorization": f"Bearer {key}",
                    "Content-Type": f"multipart/form-data; boundary={boundary}",
                    "User-Agent": "MasterPi/5.0",
                },
                method="POST",
            )
            try:
                with urllib.request.urlopen(req, timeout=20.0) as resp:
                    return resp.status, json.loads(resp.read().decode("utf-8"))
            except urllib.error.HTTPError as e:
                raw = e.read().decode("utf-8", errors="ignore")
                try:
                    return e.code, json.loads(raw)
                except Exception:
                    return e.code, {"error": {"message": raw or f"STT HTTP {e.code}"}}
            except Exception as e:
                return 503, {"error": {"message": str(e)}}

        clean_name = re.sub(r"[^a-zA-Z0-9._-]", "_", filename or "voice.m4a")
        if "." not in clean_name:
            clean_name += ".m4a"
        ext = clean_name.rsplit(".", 1)[-1].lower()
        cur_bytes, cur_name, cur_mime = audio_bytes, clean_name, (mime or "audio/mp4")

        for attempt, model in enumerate(STT_MODELS):
            code, res = send_multipart(cur_bytes, cur_name, cur_mime, model)
            if code == 200 and isinstance(res.get("text"), str):
                text = res["text"].strip()
                if not text:
                    return {"ok": False, "error": "Couldn't hear speech clearly — try again."}
                return {"ok": True, "text": text, "model": model}
            # On 400 invalid media format, transcode once with ffmpeg to 16kHz wav and retry
            if code == 400 and attempt == 0:
                wav = self._transcode_to_wav(audio_bytes, ext)
                if wav:
                    cur_bytes, cur_name, cur_mime = wav, "voice.wav", "audio/wav"
                    code2, res2 = send_multipart(cur_bytes, cur_name, cur_mime, model)
                    if code2 == 200 and isinstance(res2.get("text"), str):
                        text = res2["text"].strip()
                        if text:
                            return {"ok": True, "text": text, "model": model}
            err_msg = str((res.get("error") or {}).get("message") or f"STT error {code}")
            if "rate" not in err_msg.lower() and "limit" not in err_msg.lower() and attempt > 0:
                return {"ok": False, "error": err_msg}
        return {"ok": False, "error": "Voice transcription failed."}

    # --- 2. Groq Chat + Live Web Search Tool ---
    def _chat_with_search(self, user_text: str) -> dict:
        now_str = time.strftime("%A, %B %d, %Y, %H:%M (%Z)")
        system_prompt = (
            f"You are Master Pi Voice — a friendly, sharp, general-purpose voice assistant running on a Raspberry Pi 4.\n"
            f"Current local date & time: {now_str}.\n"
            f"Rules:\n"
            f"1. Keep replies crisp, warm, natural, and easy to listen to out loud (usually 2 to 4 clear sentences unless the user asks for more detail).\n"
            f"2. Avoid markdown symbols, bullet clutter, or reading raw URLs aloud.\n"
            f"3. For ANY factual, current, news, weather, sports, pricing, date, or uncertain question, ALWAYS call the `web_search` tool first so you never guess or give outdated info.\n"
            f"4. For casual greetings or simple chat (like 'hello', 'how are you', 'tell me a joke'), answer right away without searching."
        )

        with self.lock:
            prior = [{"role": m["role"], "content": m["content"]} for m in self.history[-8:]]

        messages: list[dict] = [{"role": "system", "content": system_prompt}] + prior + [
            {"role": "user", "content": user_text}
        ]

        sources: list[dict] = []
        searched_queries: list[str] = []
        used_model = LLM_MODELS[0]
        final_text = ""

        for model in LLM_MODELS:
            used_model = model
            local_msgs = list(messages)
            local_sources: list[dict] = []
            local_queries: list[str] = []
            succeeded = False
            rate_limited = False

            for _round in range(3):
                payload = {
                    "model": model,
                    "messages": local_msgs,
                    "tools": SEARCH_TOOL_SPEC,
                    "tool_choice": "auto",
                    "temperature": 0.4,
                    "max_tokens": 550,
                }
                code, res = self._post_groq_json("/chat/completions", payload, timeout=28.0)
                if code != 200:
                    err = str((res.get("error") or {}).get("message") or f"HTTP {code}")
                    if any(k in err.lower() for k in ("rate", "limit", "capacity", "overloaded")):
                        rate_limited = True
                    # If model rejects tool format, retry once without tools (with manual search if needed)
                    if code == 400 and "tool" in err.lower():
                        break
                    self.last_error = err
                    break

                choice = (res.get("choices") or [{}])[0]
                msg = choice.get("message") or {}
                tool_calls = msg.get("tool_calls") or []

                if tool_calls:
                    local_msgs.append({
                        "role": "assistant",
                        "content": msg.get("content") or "",
                        "tool_calls": tool_calls,
                    })
                    for tc in tool_calls[:2]:
                        fn = tc.get("function") or {}
                        if fn.get("name") == "web_search":
                            try:
                                args = json.loads(fn.get("arguments") or "{}")
                            except Exception:
                                args = {}
                            q = str(args.get("query") or user_text).strip()
                            local_queries.append(q)
                            sr = live_web_search(q, max_results=5)
                            for r in sr.get("results", []):
                                if not any(s.get("url") == r.get("url") for s in local_sources):
                                    local_sources.append({
                                        "title": r["title"],
                                        "source": r["source"],
                                        "url": r["url"],
                                    })
                            tool_out = json.dumps(sr, ensure_ascii=False)
                            local_msgs.append({
                                "role": "tool",
                                "tool_call_id": tc.get("id") or f"call_{uuid.uuid4().hex[:8]}",
                                "content": tool_out,
                            })
                    continue

                content = (msg.get("content") or "").strip()
                if content:
                    final_text = content
                    sources = local_sources[:5]
                    searched_queries = local_queries
                    succeeded = True
                break

            if succeeded:
                break
            if not rate_limited and final_text:
                break

        if not final_text:
            return {"ok": False, "error": self.last_error or "Assistant could not generate a response right now."}

        return {
            "ok": True,
            "reply": final_text,
            "spoken_text": sanitize_for_speech(final_text),
            "sources": sources,
            "searched": bool(searched_queries),
            "search_queries": searched_queries,
            "model": used_model,
        }

    # --- 3. Neural TTS (Groq Orpheus -> Edge Neural TTS -> espeak) -> Active Pi Audio Sink ---
    def _synthesize_orpheus_wav(self, chunk: str, voice: str) -> bytes | None:
        if time.monotonic() < self._orpheus_blocked_until:
            return None
        key = (self._get_key() or "").strip()
        if not key or not chunk.strip():
            return None
        payload = json.dumps({
            "model": TTS_MODEL,
            "input": chunk.strip(),
            "voice": voice,
            "response_format": "wav",
        }).encode("utf-8")
        req = urllib.request.Request(
            f"{GROQ_API_BASE}/audio/speech",
            data=payload,
            headers={
                "Authorization": f"Bearer {key}",
                "Content-Type": "application/json",
                "User-Agent": "MasterPi/5.0",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=14.0) as resp:
                raw = resp.read()
                return raw if len(raw) > 256 else None
        except urllib.error.HTTPError as e:
            try:
                err_txt = e.read().decode("utf-8", errors="ignore")
                if "terms acceptance" in err_txt.lower() or "terms" in err_txt.lower():
                    # Don't waste latency retrying Orpheus until terms are accepted in Groq Console
                    self._orpheus_blocked_until = time.monotonic() + 600.0
                else:
                    self.last_error = f"TTS HTTP {e.code}: {err_txt[:140]}"
            except Exception:
                pass
            return None
        except Exception as e:
            self.last_error = f"TTS error: {e}"
            return None

    def _edge_tts_bin(self) -> str | None:
        venv_bin = Path(__file__).resolve().parent / ".venv" / "bin" / "edge-tts"
        if venv_bin.is_file():
            return str(venv_bin)
        return shutil.which("edge-tts")

    def _synthesize_edge_mp3(self, text: str, voice: str) -> bytes | None:
        et_bin = self._edge_tts_bin()
        if not et_bin or not text.strip():
            return None
        edge_voice = EDGE_VOICE_MAP.get(voice, "en-US-AndrewNeural")
        tmp_path = None
        try:
            with tempfile.NamedTemporaryFile(prefix="mp_edge_", suffix=".mp3", delete=False) as tf:
                tmp_path = tf.name
            res = subprocess.run(
                [et_bin, "--voice", edge_voice, "--text", text.strip(), "--write-media", tmp_path],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=18,
            )
            if res.returncode == 0 and Path(tmp_path).is_file() and Path(tmp_path).stat().st_size > 256:
                return Path(tmp_path).read_bytes()
        except Exception:
            pass
        finally:
            if tmp_path:
                try:
                    os.unlink(tmp_path)
                except Exception:
                    pass
        return None

    def _synthesize_gtts_mp3(self, chunk: str, voice: str) -> bytes | None:
        """Zero-dependency online TTS fallback (works immediately with no pip packages or terms gate)."""
        if not chunk.strip():
            return None
        tld = "co.uk" if voice in ("daniel", "autumn") else "com"
        qs = urllib.parse.urlencode({
            "ie": "UTF-8",
            "client": "tw-ob",
            "tl": "en",
            "q": chunk.strip()[:190],
        })
        req = urllib.request.Request(
            f"https://translate.google.{tld}/translate_tts?{qs}",
            headers={"User-Agent": "Mozilla/5.0 (X11; Linux aarch64) AppleWebKit/537.36"},
        )
        try:
            with urllib.request.urlopen(req, timeout=10.0) as resp:
                raw = resp.read()
                return raw if len(raw) > 512 else None
        except Exception:
            return None

    def _play_audio_bytes(self, audio_bytes: bytes, suffix: str, gen: int) -> bool:
        if self._stop_event.is_set() or gen != self._speak_gen:
            return False
        if suffix == ".wav":
            player = shutil.which("pw-play") or shutil.which("paplay") or shutil.which("mpv") or shutil.which("aplay")
        else:
            player = shutil.which("mpv") or shutil.which("pw-play")
        if not player:
            return False
        tmp_path = None
        try:
            with tempfile.NamedTemporaryFile(prefix="mp_tts_", suffix=suffix, delete=False) as tf:
                tf.write(audio_bytes)
                tmp_path = tf.name
            cmd = (
                [player, "--no-video", "--ao=pulse", "--really-quiet", tmp_path]
                if os.path.basename(player) == "mpv"
                else [player, tmp_path]
            )
            proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            with self.lock:
                self._active_proc = proc
            while proc.poll() is None:
                if self._stop_event.is_set() or gen != self._speak_gen:
                    try:
                        proc.terminate()
                    except Exception:
                        pass
                    return False
                time.sleep(0.05)
            return proc.returncode == 0
        except Exception:
            return False
        finally:
            with self.lock:
                self._active_proc = None
            if tmp_path:
                try:
                    os.unlink(tmp_path)
                except Exception:
                    pass

    def speak_async(self, text: str, voice: str | None = None) -> bool:
        """Speaks text aloud through Pi's currently active audio sink (BT3401 or 3.5mm) with music ducking."""
        clean_full = sanitize_for_speech(text)
        if not clean_full:
            return False
        chunks = split_speech_chunks(clean_full, max_len=185)
        if not chunks:
            return False

        self.stop_speaking()
        self._stop_event.clear()
        use_voice = (voice or self.current_voice()).lower()
        if use_voice not in ORPHEUS_VOICES:
            use_voice = "troy"

        with self.lock:
            self._speak_gen += 1
            gen = self._speak_gen
            self.speaking = True
            self._music_was_playing = False

        # Smart Music Ducking: pause Okum Music while Pi speaks, resume cleanly afterward
        if self.audio_eng and getattr(self.audio_eng, "play_state", "") == "playing":
            try:
                self.audio_eng.music_control("toggle")
                with self.lock:
                    self._music_was_playing = True
            except Exception:
                pass

        def runner():
            try:
                # Try Groq Orpheus on chunk 0 first (skipped immediately if terms unaccepted),
                # then seamlessly fall back to Microsoft Edge Neural TTS (full utterance, natural intonation!)
                orpheus_ok = False
                if time.monotonic() >= self._orpheus_blocked_until:
                    first_wav = self._synthesize_orpheus_wav(chunks[0], use_voice)
                    if first_wav:
                        orpheus_ok = True
                        next_wav: list[bytes | None] = [None]
                        for idx, chunk in enumerate(chunks):
                            if self._stop_event.is_set() or gen != self._speak_gen:
                                break
                            wav = first_wav if idx == 0 else (next_wav[0] if next_wav[0] is not None else self._synthesize_orpheus_wav(chunk, use_voice))
                            next_wav[0] = None
                            prefetch_t = None
                            if idx + 1 < len(chunks) and not self._stop_event.is_set():
                                nxt_txt = chunks[idx + 1]
                                def _pf(t=nxt_txt):
                                    next_wav[0] = self._synthesize_orpheus_wav(t, use_voice)
                                prefetch_t = threading.Thread(target=_pf, daemon=True)
                                prefetch_t.start()
                            if wav:
                                self._play_audio_bytes(wav, ".wav", gen)
                            if prefetch_t:
                                prefetch_t.join(timeout=15.0)

                if not orpheus_ok and not self._stop_event.is_set() and gen == self._speak_gen:
                    # Tier 2: Edge Neural TTS (full paragraph in one ultra-natural synthesis)
                    spoken_cap = clean_full[:940].rsplit(" ", 1)[0] + "." if len(clean_full) > 950 else clean_full
                    mp3 = self._synthesize_edge_mp3(spoken_cap, use_voice)
                    if mp3:
                        self._play_audio_bytes(mp3, ".mp3", gen)
                    else:
                        # Tier 3: Zero-dependency pure-stdlib chunked online TTS -> mpv
                        gtts_any = False
                        for chunk in chunks:
                            if self._stop_event.is_set() or gen != self._speak_gen:
                                break
                            gmp3 = self._synthesize_gtts_mp3(chunk, use_voice)
                            if gmp3:
                                gtts_any = True
                                self._play_audio_bytes(gmp3, ".mp3", gen)
                        # Tier 4: Offline espeak fallback
                        if not gtts_any:
                            espeak = shutil.which("espeak-ng") or shutil.which("espeak")
                            if espeak and not self._stop_event.is_set():
                                try:
                                    p = subprocess.Popen([espeak, "-s", "160", spoken_cap], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                                    with self.lock:
                                        self._active_proc = p
                                    p.wait(timeout=20)
                                except Exception:
                                    pass
            finally:
                with self.lock:
                    if gen == self._speak_gen:
                        self.speaking = False
                        resume = self._music_was_playing
                        self._music_was_playing = False
                    else:
                        resume = False
                if resume and self.audio_eng:
                    try:
                        if self.audio_eng.play_state == "paused":
                            self.audio_eng.music_control("toggle")
                    except Exception:
                        pass

        threading.Thread(target=runner, daemon=True).start()
        return True

    # --- Unified Ask Entrypoint (Audio OR Text -> Groq + Web Search -> Pi Speaker) ---
    def handle_ask(
        self,
        text: str = "",
        audio_bytes: bytes | None = None,
        audio_filename: str = "voice.m4a",
        audio_mime: str = "audio/mp4",
        speak: bool = True,
        voice: str | None = None,
    ) -> dict:
        if not self.has_key():
            return {"ok": False, "error": "Groq API key is not configured on Master Pi yet."}

        t0 = time.monotonic()
        with self.lock:
            self.busy = True
            self.last_error = ""

        try:
            prompt = (text or "").strip()
            stt_model = ""
            if not prompt and audio_bytes:
                stt = self.transcribe_audio(audio_bytes, filename=audio_filename, mime=audio_mime)
                if not stt.get("ok"):
                    return stt
                prompt = stt["text"]
                stt_model = stt.get("model", "")

            if not prompt:
                return {"ok": False, "error": "Nothing to ask — speak or type a message."}

            chat = self._chat_with_search(prompt)
            if not chat.get("ok"):
                return chat

            now_iso = time.strftime("%Y-%m-%dT%H:%M:%S")
            with self.lock:
                self.last_user = prompt
                self.last_reply = chat["reply"]
                self.history.append({"role": "user", "content": prompt, "ts": now_iso})
                self.history.append({
                    "role": "assistant",
                    "content": chat["reply"],
                    "sources": chat["sources"],
                    "searched": chat["searched"],
                    "model": chat["model"],
                    "ts": now_iso,
                })
                if len(self.history) > 20:
                    self.history = self.history[-20:]

            spoke = False
            if speak:
                spoke = self.speak_async(chat["spoken_text"], voice=voice)

            return {
                "ok": True,
                "transcript": prompt,
                "reply": chat["reply"],
                "sources": chat["sources"],
                "searched": chat["searched"],
                "search_queries": chat["search_queries"],
                "model": chat["model"],
                "stt_model": stt_model,
                "speaking": spoke,
                "latency_ms": int((time.monotonic() - t0) * 1000),
                "history": self.get_history(),
            }
        finally:
            with self.lock:
                self.busy = False
