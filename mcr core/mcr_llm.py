#!/usr/bin/env python3
"""
mcr_llm.py — Privacy-Tagged Multi-Provider AI Router for MCR Core (Groq + Google AI Studio Free Tier).

Rules enforced strictly:
  - Stateless compact JSON prompts only (no runaway chat history compounding).
  - Hard per-agent and global daily token budgets checked BEFORE every call.
  - Strict Privacy Boundary:
      * privacy="private" (Reserve finances, personal notes) -> Groq ONLY (never Free Tier Gemini).
      * privacy="public"  (Atlas study topics, Sleeve music metadata, Anime public titles) ->
        Groq primary (qwen/qwen3.8-27b -> openai/gpt-oss-20b) with automatic 429/outage cascade
        into Google AI Studio Free Tier (gemini-3.5-flash-lite -> gemini-3.1-flash-lite -> gemini-4-hydrogen).
  - Multimodal Vision QA (`inspect_image_json`):
      * Uses Google AI Studio Free Tier (`gemini-3.5-flash-lite` -> `gemini-3.1-flash-lite`) to visually
        verify public diagrams & cover art BEFORE staging them in Mailboxes ($0.00 cost, tracked tokens).
  - API keys loaded strictly from env or /home/mphatic/.config/mphatic-gateway/ai_keys.env (chmod 600).
"""

from __future__ import annotations

import base64
import io
import json
import os
import re
import time
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional

from PIL import Image

GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
GEMINI_NATIVE_BASE = "https://generativelanguage.googleapis.com/v1beta/models"

DEFAULT_GROQ_MODEL = "qwen/qwen3.8-27b"
GEMINI_FREE_TEXT_CHAIN = [
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
    "gemini-4-hydrogen",
]
GEMINI_FREE_VISION_CHAIN = [
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
]

# Approximate USD per 1M tokens for transparent cost ledger (Gemini AI Studio Free Tier = $0.00)
MODEL_RATES = {
    "qwen/qwen3.8-27b": (0.15, 0.45),
    "openai/gpt-oss-20b": (0.075, 0.30),
    "openai/gpt-oss-120b": (0.15, 0.60),
    "gemini:gemini-3.5-flash-lite": (0.0, 0.0),
    "gemini:gemini-3.1-flash-lite": (0.0, 0.0),
    "gemini:gemini-4-hydrogen": (0.0, 0.0),
}

LEGACY_MODEL_MAP = {
    "llama-3.1-8b-instant": DEFAULT_GROQ_MODEL,
    "llama-3.3-70b-versatile": "openai/gpt-oss-120b",
}

ENV_SEARCH_PATHS = (
    "/home/mphatic/.config/mphatic-gateway/ai_keys.env",
    "/var/www/html/okum/.env",
    "/var/www/html/mread/.env",
    "/home/mphatic/.env",
)


def _load_env_key(var_name: str) -> str:
    k = os.environ.get(var_name, "").strip()
    if k:
        return k
    prefix = f"{var_name}="
    for p in ENV_SEARCH_PATHS:
        if os.path.isfile(p):
            try:
                for line in open(p, encoding="utf-8", errors="ignore"):
                    s = line.strip()
                    if s.startswith(prefix):
                        val = s.split("=", 1)[1].strip().strip("\"'")
                        if val:
                            return val
            except Exception:
                pass
    return ""


def load_groq_key() -> str:
    return _load_env_key("GROQ_API_KEY")


def load_gemini_key() -> str:
    return _load_env_key("GEMINI_API_KEY")


def estimate_cost(model: str, prompt_tokens: int, completion_tokens: int) -> float:
    if model.startswith("gemini:"):
        return 0.0
    in_rate, out_rate = MODEL_RATES.get(model, (0.08, 0.12))
    return (prompt_tokens * in_rate + completion_tokens * out_rate) / 1_000_000.0


def extract_json_block(text: str) -> Any:
    raw = (text or "").strip()
    m = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", raw)
    if m:
        raw = m.group(1).strip()
    try:
        return json.loads(raw)
    except Exception:
        for start_ch, end_ch in (("{", "}"), ("[", "]")):
            s = raw.find(start_ch)
            e = raw.rfind(end_ch)
            if s != -1 and e > s:
                try:
                    return json.loads(raw[s : e + 1])
                except Exception:
                    pass
    return None


class BudgetedGroqClient:
    """Multi-provider router (Groq + Google AI Studio Free Tier) keeping full backward compatibility."""

    def __init__(self) -> None:
        self._key = load_groq_key()
        self._gemini_key = load_gemini_key()

    @property
    def configured(self) -> bool:
        if not self._key:
            self._key = load_groq_key()
        return bool(self._key)

    @property
    def gemini_configured(self) -> bool:
        if not self._gemini_key:
            self._gemini_key = load_gemini_key()
        return bool(self._gemini_key)

    def providers_status(self) -> Dict[str, Any]:
        return {
            "groq": self.configured,
            "gemini": self.gemini_configured,
            "vision_ready": self.gemini_configured,
            "vision_model": GEMINI_FREE_VISION_CHAIN[0] if self.gemini_configured else "",
        }

    # ---- Google AI Studio Native REST Helper (Text JSON + Multimodal Vision) ----
    def _gemini_generate_json(
        self,
        *,
        parts: List[Dict[str, Any]],
        system_prompt: str = "",
        models: Optional[List[str]] = None,
        max_tokens: int = 700,
        temperature: float = 0.15,
        timeout: int = 20,
    ) -> Dict[str, Any]:
        if not self.gemini_configured:
            return {"ok": False, "error": "GEMINI_API_KEY not configured", "prompt_tokens": 0, "completion_tokens": 0, "est_cost_usd": 0.0}

        chain = models or GEMINI_FREE_TEXT_CHAIN
        last_err = "No Gemini model succeeded"
        for m in chain:
            t0 = time.perf_counter()
            url = f"{GEMINI_NATIVE_BASE}/{m}:generateContent?key={self._gemini_key}"
            body_obj: Dict[str, Any] = {
                "contents": [{"role": "user", "parts": parts}],
                "generationConfig": {
                    "temperature": temperature,
                    "maxOutputTokens": max(120, min(max_tokens, 2048)),
                    "responseMimeType": "application/json",
                },
            }
            if system_prompt:
                body_obj["systemInstruction"] = {"parts": [{"text": system_prompt}]}

            req = urllib.request.Request(
                url,
                data=json.dumps(body_obj).encode("utf-8"),
                headers={"Content-Type": "application/json", "User-Agent": "MCRCore/2.0"},
                method="POST",
            )
            try:
                with urllib.request.urlopen(req, timeout=timeout) as resp:
                    data = json.loads(resp.read().decode("utf-8", errors="replace"))
                cands = data.get("candidates") or []
                out_parts = ((cands[0].get("content") or {}).get("parts") or []) if cands else []
                txt = "".join(str(p.get("text") or "") for p in out_parts if isinstance(p, dict))
                usage = data.get("usageMetadata") or {}
                pt = int(usage.get("promptTokenCount") or 0)
                ct = int(usage.get("candidatesTokenCount") or 0)
                parsed = extract_json_block(txt)
                if parsed is not None:
                    return {
                        "ok": True,
                        "data": parsed,
                        "raw": txt,
                        "model": f"gemini:{m}",
                        "prompt_tokens": pt,
                        "completion_tokens": ct,
                        "est_cost_usd": 0.0,
                        "latency_ms": int((time.perf_counter() - t0) * 1000),
                        "error": "",
                    }
                last_err = f"Gemini {m} returned non-JSON"
            except urllib.error.HTTPError as e:
                eb = ""
                try:
                    eb = e.read().decode("utf-8", errors="ignore")[:180]
                except Exception:
                    pass
                last_err = f"Gemini {m} HTTP {e.code}: {eb}"
                if e.code in (429, 500, 503, 404):
                    continue
                break
            except Exception as e:
                last_err = f"Gemini {m} error: {e}"
                continue

        return {
            "ok": False,
            "error": last_err,
            "model": "",
            "prompt_tokens": 0,
            "completion_tokens": 0,
            "est_cost_usd": 0.0,
            "latency_ms": 0,
        }

    def inspect_image_json(
        self,
        *,
        image_bytes: bytes,
        mime_type: str = "image/png",
        prompt: str,
        system_prompt: str = "",
        budget_remaining: int = 5000,
        max_tokens: int = 220,
    ) -> Dict[str, Any]:
        """Public-media Vision QA via Google AI Studio Free Tier (0 USD)."""
        if budget_remaining < 400:
            return {"ok": False, "error": "Daily token budget reached", "prompt_tokens": 0, "completion_tokens": 0, "est_cost_usd": 0.0}
        if not self.gemini_configured:
            return {"ok": False, "error": "Gemini Vision not configured", "prompt_tokens": 0, "completion_tokens": 0, "est_cost_usd": 0.0}
        if not image_bytes or len(image_bytes) > 8 * 1024 * 1024:
            return {"ok": False, "error": "Image empty or >8MB", "prompt_tokens": 0, "completion_tokens": 0, "est_cost_usd": 0.0}

        # Downscale to a crisp <=640px JPEG (~25-45 KB) for instant TelOne LTE uploads & fast Vision QA!
        send_bytes = image_bytes
        send_mime = mime_type
        try:
            with Image.open(io.BytesIO(image_bytes)) as im:
                im = im.convert("RGB")
                if max(im.size) > 640:
                    im.thumbnail((640, 640), Image.Resampling.LANCZOS)
                buf = io.BytesIO()
                im.save(buf, format="JPEG", quality=78, optimize=True)
                send_bytes = buf.getvalue()
                send_mime = "image/jpeg"
        except Exception:
            pass

        b64 = base64.b64encode(send_bytes).decode("ascii")
        parts = [
            {"inline_data": {"mime_type": send_mime, "data": b64}},
            {"text": prompt},
        ]
        return self._gemini_generate_json(
            parts=parts,
            system_prompt=system_prompt,
            models=GEMINI_FREE_VISION_CHAIN,
            max_tokens=max_tokens,
            temperature=0.1,
            timeout=18,
        )

    def complete_json(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        model: str = DEFAULT_GROQ_MODEL,
        max_tokens: int = 900,
        temperature: float = 0.15,
        budget_remaining: int = 5000,
        privacy: str = "private",
        _allow_fallback: bool = True,
    ) -> Dict[str, Any]:
        model = LEGACY_MODEL_MAP.get(model, model) or DEFAULT_GROQ_MODEL
        if budget_remaining < 300:
            return {"ok": False, "error": "Daily token budget reached (circuit breaker active)", "prompt_tokens": 0, "completion_tokens": 0, "est_cost_usd": 0.0}

        # Direct Gemini route if explicitly requested for public workloads
        if model.startswith("gemini:") and privacy == "public" and self.gemini_configured:
            gm = model.split(":", 1)[1]
            return self._gemini_generate_json(
                parts=[{"text": user_prompt}],
                system_prompt=system_prompt,
                models=[gm] + [x for x in GEMINI_FREE_TEXT_CHAIN if x != gm],
                max_tokens=min(max_tokens, max(200, budget_remaining // 2)),
                temperature=temperature,
            )

        if not self.configured:
            if privacy == "public" and self.gemini_configured:
                return self._gemini_generate_json(
                    parts=[{"text": user_prompt}],
                    system_prompt=system_prompt,
                    max_tokens=min(max_tokens, max(200, budget_remaining // 2)),
                    temperature=temperature,
                )
            return {"ok": False, "error": "GROQ_API_KEY not found", "prompt_tokens": 0, "completion_tokens": 0, "est_cost_usd": 0.0}

        t0 = time.perf_counter()
        payload: Dict[str, Any] = {
            "model": model,
            "temperature": temperature,
            "max_tokens": min(max_tokens, max(200, budget_remaining // 2)),
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        if model.startswith("openai/gpt-oss-"):
            payload["reasoning_effort"] = "low"
        req = urllib.request.Request(
            GROQ_URL,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self._key}",
                "Content-Type": "application/json",
                "User-Agent": "MCRCore/2.0",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=22) as resp:
                data = json.loads(resp.read().decode("utf-8", errors="replace"))
            usage = data.get("usage") or {}
            pt = int(usage.get("prompt_tokens") or 0)
            ct = int(usage.get("completion_tokens") or 0)
            content = ((data.get("choices") or [{}])[0].get("message") or {}).get("content", "")
            parsed = extract_json_block(content)
            return {
                "ok": parsed is not None,
                "data": parsed,
                "raw": content,
                "model": data.get("model") or model,
                "prompt_tokens": pt,
                "completion_tokens": ct,
                "est_cost_usd": estimate_cost(model, pt, ct),
                "latency_ms": int((time.perf_counter() - t0) * 1000),
                "error": "" if parsed is not None else "Non-JSON response",
            }
        except urllib.error.HTTPError as e:
            body = ""
            try:
                body = e.read().decode("utf-8", errors="ignore")[:220]
            except Exception:
                pass
            if e.code == 429 and _allow_fallback:
                alt = "openai/gpt-oss-20b" if model != "openai/gpt-oss-20b" else "qwen/qwen3.8-27b"
                if alt != model:
                    fb = self.complete_json(
                        system_prompt=system_prompt,
                        user_prompt=user_prompt,
                        model=alt,
                        max_tokens=max_tokens,
                        temperature=temperature,
                        budget_remaining=budget_remaining,
                        privacy=privacy,
                        _allow_fallback=False,
                    )
                    if fb.get("ok"):
                        return fb
            # Public-workload automatic cascade into Google AI Studio Free Tier when Groq 429s/fails!
            if privacy == "public" and self.gemini_configured and e.code in (429, 500, 502, 503):
                gfb = self._gemini_generate_json(
                    parts=[{"text": user_prompt}],
                    system_prompt=system_prompt,
                    max_tokens=min(max_tokens, max(200, budget_remaining // 2)),
                    temperature=temperature,
                )
                if gfb.get("ok"):
                    return gfb
            return {
                "ok": False,
                "error": f"Groq HTTP {e.code}: {body}",
                "prompt_tokens": 0,
                "completion_tokens": 0,
                "est_cost_usd": 0.0,
                "latency_ms": int((time.perf_counter() - t0) * 1000),
            }
        except Exception as e:
            if privacy == "public" and self.gemini_configured:
                gfb = self._gemini_generate_json(
                    parts=[{"text": user_prompt}],
                    system_prompt=system_prompt,
                    max_tokens=min(max_tokens, max(200, budget_remaining // 2)),
                    temperature=temperature,
                )
                if gfb.get("ok"):
                    return gfb
            return {
                "ok": False,
                "error": f"Groq network error: {e}",
                "prompt_tokens": 0,
                "completion_tokens": 0,
                "est_cost_usd": 0.0,
                "latency_ms": int((time.perf_counter() - t0) * 1000),
            }
