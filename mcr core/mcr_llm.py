#!/usr/bin/env python3
"""
mcr_llm.py — Budget-Guarded Tiered Groq Client for MCR Core.

Rules enforced strictly:
  - Stateless compact JSON prompts only (no runaway chat history compounding).
  - Hard per-agent and global daily token budgets checked BEFORE every call.
  - Ultra-fast qwen/qwen3.8-27b default (live Groq 2026); tracks exact prompt/completion tokens & USD pennies.
  - Graceful offline/no-key fallback so deterministic Python heuristics still keep working.
"""

from __future__ import annotations

import json
import os
import re
import time
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional, Tuple

GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"

DEFAULT_GROQ_MODEL = "qwen/qwen3.8-27b"

# Approximate USD per 1M tokens for transparent cost ledger (live Groq 2026 catalog)
MODEL_RATES = {
    "qwen/qwen3.8-27b": (0.15, 0.45),
    "openai/gpt-oss-20b": (0.075, 0.30),
    "openai/gpt-oss-120b": (0.15, 0.60),
}

LEGACY_MODEL_MAP = {
    "llama-3.1-8b-instant": DEFAULT_GROQ_MODEL,
    "llama-3.3-70b-versatile": "openai/gpt-oss-120b",
}


def load_groq_key() -> str:
    k = os.environ.get("GROQ_API_KEY", "").strip()
    if k:
        return k
    for p in ("/var/www/html/okum/.env", "/var/www/html/mread/.env", "/home/mphatic/.env"):
        if os.path.isfile(p):
            try:
                for line in open(p, encoding="utf-8", errors="ignore"):
                    if line.strip().startswith("GROQ_API_KEY="):
                        val = line.strip().split("=", 1)[1].strip().strip("\"'")
                        if val:
                            return val
            except Exception:
                pass
    return ""


def estimate_cost(model: str, prompt_tokens: int, completion_tokens: int) -> float:
    in_rate, out_rate = MODEL_RATES.get(model, (0.08, 0.12))
    return (prompt_tokens * in_rate + completion_tokens * out_rate) / 1_000_000.0


def extract_json_block(text: str) -> Any:
    raw = (text or "").strip()
    # Strip markdown fences if present
    m = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", raw)
    if m:
        raw = m.group(1).strip()
    try:
        return json.loads(raw)
    except Exception:
        # Try extracting first JSON object or array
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
    def __init__(self) -> None:
        self._key = load_groq_key()

    @property
    def configured(self) -> bool:
        if not self._key:
            self._key = load_groq_key()
        return bool(self._key)

    def complete_json(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        model: str = DEFAULT_GROQ_MODEL,
        max_tokens: int = 900,
        temperature: float = 0.15,
        budget_remaining: int = 5000,
        _allow_fallback: bool = True,
    ) -> Dict[str, Any]:
        model = LEGACY_MODEL_MAP.get(model, model) or DEFAULT_GROQ_MODEL
        if budget_remaining < 300:
            return {"ok": False, "error": "Daily token budget reached (circuit breaker active)", "prompt_tokens": 0, "completion_tokens": 0, "est_cost_usd": 0.0}
        if not self.configured:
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
                "User-Agent": "MCRCore/1.0",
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
            # Automatic 1-hop fallback on 429 rate-limit between our two fast Groq models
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
                        _allow_fallback=False,
                    )
                    if fb.get("ok"):
                        return fb
            return {
                "ok": False,
                "error": f"Groq HTTP {e.code}: {body}",
                "prompt_tokens": 0,
                "completion_tokens": 0,
                "est_cost_usd": 0.0,
                "latency_ms": int((time.perf_counter() - t0) * 1000),
            }
        except Exception as e:
            return {
                "ok": False,
                "error": f"Groq network error: {e}",
                "prompt_tokens": 0,
                "completion_tokens": 0,
                "est_cost_usd": 0.0,
                "latency_ms": int((time.perf_counter() - t0) * 1000),
            }
