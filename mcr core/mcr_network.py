#!/usr/bin/env python3
"""
mcr_network.py — TelOne-Aware 3-Tier Network Speed Gate (0 LLM Tokens).

Measures real download throughput with a tiny cached probe so MCR Core's Patient Drip
scheduler automatically adapts to TelOne Blaze speed fluctuations:
  - offline : No internet reachability (only local DB/note agents run)
  - slow    : < 0.5 Mbps (severely congested link; local agents run, web drips pause)
  - normal  : 0.5 - 4.0 Mbps (TelOne daytime normal: cover art, diagrams, Groq JSON & MSpot songs)
  - fast    : >= 4.0 Mbps or off-peak 01:00-07:00 with >= 2.2 Mbps (unlocks heavy MFlix anime via Kiri)
"""

from __future__ import annotations

import threading
import time
import urllib.request
from datetime import datetime
from typing import Any, Dict

TIER_ORDER = {"offline": 0, "slow": 1, "normal": 2, "fast": 3}

PROBE_URLS = [
    "https://speed.cloudflare.com/__down?bytes=200000",
    "https://www.gstatic.com/generate_204",
]


class NetworkSpeedGate:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._state: Dict[str, Any] = {
            "tier": "unknown",
            "mbps": 0.0,
            "latency_ms": 0,
            "off_peak": False,
            "checked_at": 0.0,
            "note": "Not probed yet",
        }

    def status(self) -> Dict[str, Any]:
        with self._lock:
            return dict(self._state)

    def tier_meets(self, required: str) -> bool:
        req_rank = TIER_ORDER.get(required, 0)
        if req_rank == 0:
            return True
        cur = self.probe(max_age_sec=600)
        return TIER_ORDER.get(cur.get("tier", "offline"), 0) >= req_rank

    def probe(self, max_age_sec: int = 600, force: bool = False) -> Dict[str, Any]:
        with self._lock:
            if not force and self._state["checked_at"] > 0 and (time.time() - self._state["checked_at"]) < max_age_sec:
                return dict(self._state)

        hour = datetime.now().hour
        off_peak = (1 <= hour <= 6)
        mbps = 0.0
        latency_ms = 0
        tier = "offline"
        note = "No internet route detected"

        try:
            t0 = time.perf_counter()
            req = urllib.request.Request(
                PROBE_URLS[0],
                headers={"User-Agent": "MCRCore-SpeedGate/1.0"},
            )
            with urllib.request.urlopen(req, timeout=6.0) as resp:
                t_first = time.perf_counter()
                data = resp.read(220000)
                t_end = time.perf_counter()
            latency_ms = int((t_first - t0) * 1000)
            dl_sec = max(0.05, t_end - t_first)
            mbps = round((len(data) * 8.0) / (dl_sec * 1_000_000.0), 2)
            if mbps >= 4.0 or (off_peak and mbps >= 2.2):
                tier = "fast"
                note = f"Fast window ({mbps} Mbps) — Anime & media resolution unlocked"
            elif mbps >= 0.5:
                tier = "normal"
                note = f"Normal TelOne link ({mbps} Mbps) — Cover art, diagrams & light song drips active; heavy anime waits for Fast"
            else:
                tier = "slow"
                note = f"Congested link ({mbps} Mbps) — Local-only agents active; web drips paused"
        except Exception:
            # Fallback reachability ping
            try:
                t0 = time.perf_counter()
                with urllib.request.urlopen(PROBE_URLS[1], timeout=3.5):
                    latency_ms = int((time.perf_counter() - t0) * 1000)
                tier = "slow"
                mbps = 0.5
                note = f"Reachable but slow ({latency_ms}ms) — Keeping heavy media paused"
            except Exception:
                tier = "offline"
                mbps = 0.0
                note = "Offline — Local Okum/Zwanane agents continue cleanly"

        snap = {
            "tier": tier,
            "mbps": mbps,
            "latency_ms": latency_ms,
            "off_peak": off_peak,
            "checked_at": time.time(),
            "checked_iso": datetime.now().astimezone().isoformat(timespec="seconds"),
            "note": note,
        }
        with self._lock:
            self._state = snap
        return dict(snap)
