#!/usr/bin/env python3
"""
mcr_mread_atlas.py — Zwanane Focus-Room-Guided Multi-Source Visual Curator for Cannai's mRead.

Core Guarantees:
  1. STRICT Zwanane Focus-Room Relevance (Read-Only):
     Reads ONLY `courses WHERE is_deleted = 0 AND is_active = 1` from Zwanane (`?mode=ro`).
     Never writes to Zwanane, and never wastes cycles on the 50+ legacy/completed courses.
  2. True Multi-Source Visual Pipeline (4 Providers, rotated per batch):
     - Openverse Creative Commons API (`Openverse`)
     - Dynamic Wikipedia REST Media-List (`Wikipedia`)
     - Wikimedia Commons Educational Search (`Wikimedia`)
     - Local High-DPI Study Schematic Synthesizer (`Local Schematic`, 0 network fallback!)
  3. Clean White-Paper Compositing:
     Every transparent diagram is composited onto crisp white RGB paper so text & strokes
     stay 100% legible in both MCR Core and mRead dark interfaces.
"""

from __future__ import annotations

import hashlib
import io
import json
import os
import re
import sqlite3
import textwrap
import time
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from PIL import Image, ImageDraw, ImageFont

from mcr_db import PREVIEW_DIR

ZWANANE_DB = Path("/home/mphatic/Zwanane/zwanane.db")
NSERVER_BUCKET_DB = Path("/home/mphatic/StudyVault/.metadata/media_bucket.db")
MREAD_COURSES_DIR = Path("/var/www/html/mread/data/courses")

USER_AGENT = "MCRCore-Atlas/2.0 (Local Study Visual Curator; +https://idevmight29k.vercel.app)"

# Curated rich concept bank for known active courses + generic fallback generator for any new Focus Room course
COURSE_CONCEPT_HINTS: Dict[str, List[Dict[str, Any]]] = {
    "SCS2210": [
        {
            "title": "Mobile App Architecture (Flutter Widget Tree & Platform Channels)",
            "query": "Flutter architecture widget tree platform channels",
            "wiki": "Flutter_(software)",
            "tags": "mobile,flutter,widgets,platform channels,scs2210",
            "schematic": {
                "subtitle": "SCS 2210 • Mobile Application Development",
                "layout": "layers",
                "nodes": [
                    ("Presentation Layer (UI)", "Declarative Widgets • Material 3 • Impeller Renderer", "#0ea5e9"),
                    ("State & Business Logic", "Bloc / Provider / Riverpod • Reactive Streams", "#6366f1"),
                    ("Platform Channel Bridge", "MethodChannel (Async) • EventChannel • Dart FFI", "#8b5cf6"),
                    ("Native OS Hardware SDKs", "Android CameraX / BLE / Sensors  |  iOS CoreBluetooth / AVFoundation", "#10b981"),
                ],
                "footer": "Cross-platform UI renders at 60–120 FPS via Skia/Impeller while native bridges talk to hardware.",
            },
        },
        {
            "title": "Android Activity & Fragment Lifecycle States",
            "query": "Android activity lifecycle diagram",
            "wiki": "Android_(operating_system)",
            "tags": "android,lifecycle,activity,mobile,scs2210",
            "schematic": {
                "subtitle": "SCS 2210 • Mobile OS Lifecycle",
                "layout": "flow",
                "nodes": [
                    ("onCreate()", "Inflate UI & init state", "#0284c7"),
                    ("onStart()", "Activity becomes visible", "#2563eb"),
                    ("onResume()", "Foreground interactive", "#10b981"),
                    ("onPause()", "Partially obscured / save fast", "#f59e0b"),
                    ("onStop()", "Backgrounded / release UI", "#f97316"),
                    ("onDestroy()", "Cleanup resources & exit", "#ef4444"),
                ],
                "footer": "Surviving rotation & low-memory kills requires saving transient UI state in ViewModel / SavedState.",
            },
        },
        {
            "title": "Mobile UI Ergonomics, Touch Targets & Responsive Grid",
            "query": "mobile user interface wireframe grid responsive design",
            "wiki": "Material_Design",
            "tags": "ui,ux,mobile,grid,touch targets,scs2210",
            "schematic": {
                "subtitle": "SCS 2210 • Mobile UI Design & Graphics",
                "layout": "cards",
                "nodes": [
                    ("48×48 dp Touch Targets", "Minimum comfortable thumb hit area with ≥8 dp spacing", "#ec4899"),
                    ("4-Column Mobile Grid", "16 dp outer margins • 8 dp baseline spacing rhythm", "#8b5cf6"),
                    ("Thumb-Zone Hierarchy", "Primary actions bottom-anchored; read-only status top", "#0ea5e9"),
                    ("DPI & Density Scaling", "Use dp/sp & vector SVG so layouts scale crisply", "#10b981"),
                ],
                "footer": "Good mobile graphics balance 60fps GPU compositing with clear visual hierarchy & low battery draw.",
            },
        },
        {
            "title": "REST API & Offline-First Sync for Mobile Clients",
            "query": "REST API mobile client server architecture",
            "wiki": "REST",
            "tags": "rest,api,offline sync,sqlite,mobile,scs2210",
            "schematic": {
                "subtitle": "SCS 2210 • Mobile Backend & Offline Persistence",
                "layout": "flow",
                "nodes": [
                    ("Mobile UI", "Instant optimistic read", "#0ea5e9"),
                    ("Local SQLite", "Single source of truth", "#6366f1"),
                    ("Sync Queue", "Retry w/ exponential backoff", "#f59e0b"),
                    ("HTTPS + JWT", "Authenticated JSON/REST", "#8b5cf6"),
                    ("Gateway API", "Conflict check & DB commit", "#10b981"),
                ],
                "footer": "Offline-first apps never block the UI on flaky mobile data; writes queue locally and reconcile cleanly.",
            },
        },
    ],
    "SCS2203": [
        {
            "title": "Discrete Graph Theory: Trees, DAGs & Shortest Path",
            "query": "directed acyclic graph tree theory diagram",
            "wiki": "Graph_theory",
            "tags": "math,graphs,trees,dag,discrete,scs2203",
            "schematic": {
                "subtitle": "SCS 2203 • Advanced Mathematical Structures",
                "layout": "cards",
                "nodes": [
                    ("Simple Graph G = (V, E)", "Undirected edges • Handshaking: Σ deg(v) = 2|E|", "#6366f1"),
                    ("Tree (Connected Acyclic)", "|E| = |V| - 1 • Unique path between every u, v ∈ V", "#10b981"),
                    ("Directed Acyclic Graph", "Topological ordering exists iff G has no directed cycle", "#0ea5e9"),
                    ("Bipartite & Planar Graphs", "No odd cycles • Euler's Formula: V - E + F = 2", "#f59e0b"),
                ],
                "footer": "Graph invariants (degree sequence, chromatic number, connectivity) classify isomorphic structures.",
            },
        },
        {
            "title": "Algebraic Structures Hierarchy (Semigroup → Group → Ring → Field)",
            "query": "algebraic structure group ring field hierarchy",
            "wiki": "Algebraic_structure",
            "tags": "algebra,group,monoid,ring,field,scs2203",
            "schematic": {
                "subtitle": "SCS 2203 • Abstract Algebra Hierarchy",
                "layout": "layers",
                "nodes": [
                    ("Semigroup (S, •)", "Closure + Associativity: (a • b) • c = a • (b • c)", "#64748b"),
                    ("Monoid (M, •, e)", "Semigroup + Identity element e: a • e = e • a = a", "#0ea5e9"),
                    ("Group (G, •, e)", "Monoid + Every element has an inverse a⁻¹ (Abelian if commutative)", "#6366f1"),
                    ("Ring (R, +, ×) → Field (F)", "Abelian under + • Distributive × • Field adds multiplicative inverses", "#10b981"),
                ],
                "footer": "Lagrange's Theorem: For any finite group G and subgroup H ≤ G, |H| divides |G|.",
            },
        },
        {
            "title": "Partial Orders, Hasse Diagrams & Boolean Lattices",
            "query": "Hasse diagram partial order lattice mathematics",
            "wiki": "Hasse_diagram",
            "tags": "poset,hasse,lattice,boolean algebra,scs2203",
            "schematic": {
                "subtitle": "SCS 2203 • Order Theory & Lattices",
                "layout": "cards",
                "nodes": [
                    ("Poset (P, ≼)", "Reflexive (a≼a) • Antisymmetric • Transitive", "#0284c7"),
                    ("Hasse Diagram Rules", "Omit self-loops & transitive edges; draw upward a < b", "#8b5cf6"),
                    ("Lattice (L, ∨, ∧)", "Every pair {a, b} has Join (LUB a∨b) & Meet (GLB a∧b)", "#10b981"),
                    ("Boolean Algebra", "Bounded, distributive, complemented lattice — powers digital logic", "#ec4899"),
                ],
                "footer": "Example: Power set (P(S), ⊆) and Divisibility (Dₙ, |) form canonical finite lattices.",
            },
        },
        {
            "title": "Recurrence Relations & Generating Functions",
            "query": "recurrence relation master theorem algorithm complexity",
            "wiki": "Recurrence_relation",
            "tags": "recurrence,combinatorics,master theorem,math,scs2203",
            "schematic": {
                "subtitle": "SCS 2203 • Recurrences & Asymptotics",
                "layout": "flow",
                "nodes": [
                    ("Model Problem", "T(n) = aT(n/b) + f(n)", "#0ea5e9"),
                    ("Characteristic Eq.", "Solve roots rᵏ for linear recurrences", "#6366f1"),
                    ("Initial Conditions", "Match T(0), T(1) constants", "#8b5cf6"),
                    ("Closed Form", "Verify by Mathematical Induction", "#10b981"),
                ],
                "footer": "Strong induction proves closed-form bounds cleanly across base case and inductive hypothesis.",
            },
        },
    ],
    "SCS2209": [
        {
            "title": "Computational Modelling & Simulation Lifecycle",
            "query": "mathematical modelling simulation cycle flowchart",
            "wiki": "Computer_simulation",
            "tags": "modelling,simulation,validation,verification,scs2209",
            "schematic": {
                "subtitle": "SCS 2209 • Computational Modelling Process",
                "layout": "flow",
                "nodes": [
                    ("Real System", "Observe & bound scope", "#0ea5e9"),
                    ("Conceptual Model", "Assumptions & variables", "#6366f1"),
                    ("Math / Code", "ODEs, Agents or DES", "#8b5cf6"),
                    ("Verification", "Did we build the model right?", "#f59e0b"),
                    ("Validation", "Did we build the right model?", "#10b981"),
                ],
                "footer": "Iterate parameters via sensitivity analysis whenever simulated outputs diverge from real telemetry.",
            },
        },
        {
            "title": "Monte Carlo Stochastic Simulation & Random Sampling",
            "query": "Monte Carlo simulation probability distribution",
            "wiki": "Monte_Carlo_method",
            "tags": "monte carlo,stochastic,random,simulation,scs2209",
            "schematic": {
                "subtitle": "SCS 2209 • Stochastic & Monte Carlo Methods",
                "layout": "flow",
                "nodes": [
                    ("Input PDFs", "Normal / Poisson / Uniform", "#0ea5e9"),
                    ("PRNG Draw", "Generate N random trials", "#6366f1"),
                    ("Evaluate f(Xᵢ)", "Run deterministic kernel", "#8b5cf6"),
                    ("Aggregate Stats", "Mean μ̂, Variance σ², 95% CI", "#10b981"),
                ],
                "footer": "Standard error shrinks as O(1/√N): halving estimation error requires 4× more independent runs.",
            },
        },
        {
            "title": "Discrete-Event Queueing Model (M/M/1 & M/M/c)",
            "query": "queueing theory M/M/1 arrival service rate diagram",
            "wiki": "Queueing_theory",
            "tags": "queueing,mm1,discrete event,poisson,scs2209",
            "schematic": {
                "subtitle": "SCS 2209 • Discrete-Event Queueing Systems",
                "layout": "flow",
                "nodes": [
                    ("Arrivals (λ)", "Poisson inter-arrival ~ Exp(λ)", "#0ea5e9"),
                    ("FIFO Queue", "Avg wait Wq • Length Lq", "#f59e0b"),
                    ("Server (μ)", "Utilization ρ = λ / μ < 1", "#6366f1"),
                    ("Departures", "Little's Law: L = λ · W", "#10b981"),
                ],
                "footer": "System remains stable iff ρ < 1; as ρ → 1, mean queue wait Wq = ρ / (μ(1 - ρ)) explodes non-linearly.",
            },
        },
        {
            "title": "System Dynamics: Stocks, Flows & Feedback Loops",
            "query": "system dynamics feedback loop stock flow diagram",
            "wiki": "System_dynamics",
            "tags": "system dynamics,ode,euler,rk4,feedback,scs2209",
            "schematic": {
                "subtitle": "SCS 2209 • Continuous Models & Numerical Solvers",
                "layout": "cards",
                "nodes": [
                    ("Stocks (State)", "Accumulated quantities integrated over time: dS/dt = In - Out", "#0ea5e9"),
                    ("Reinforcing Loop (+)", "Exponential growth or collapse (e.g., viral spread, interest)", "#ef4444"),
                    ("Balancing Loop (-)", "Goal-seeking stabilization (thermostat, carrying capacity)", "#10b981"),
                    ("Euler vs RK4 Solver", "Euler O(Δt) simple but drifts; RK4 O(Δt⁴) high accuracy", "#8b5cf6"),
                ],
                "footer": "Choosing too large a time step Δt causes numerical oscillation even when the true ODE is stable.",
            },
        },
    ],
    "CSZHR": [
        {
            "title": "Fintech & Airtime Recharge Gateway Architecture",
            "query": "payment gateway API microservice architecture diagram",
            "wiki": "Payment_gateway",
            "tags": "fintech,recharge,api,gateway,hackathon,cszhr",
            "schematic": {
                "subtitle": "CSZHR • Hot Recharge Hackathon Architecture",
                "layout": "flow",
                "nodes": [
                    ("Client App / USSD", "Phone / Web / WhatsApp Bot", "#0ea5e9"),
                    ("API Gateway", "Rate limit • Auth • Idempotency", "#6366f1"),
                    ("Wallet & Ledger", "Atomic double-entry debit", "#f59e0b"),
                    ("Hot Recharge API", "Airtime / ZESA / Bundles vend", "#ec4899"),
                    ("Webhook & Receipt", "Instant SMS / push receipt", "#10b981"),
                ],
                "footer": "Always attach an Idempotency-Key per vend request so retries never double-charge a customer.",
            },
        },
        {
            "title": "Idempotent Transaction & Webhook Reconciliation Flow",
            "query": "webhook event driven architecture payment reconciliation",
            "wiki": "Webhook",
            "tags": "webhooks,idempotency,transactions,security,cszhr",
            "schematic": {
                "subtitle": "CSZHR • Reliable Payments & Reconciliation",
                "layout": "layers",
                "nodes": [
                    ("1. Pending Hold", "Reserve balance locally with unique tx_ref before external call", "#f59e0b"),
                    ("2. Signed Provider Call", "HTTPS POST w/ HMAC/Bearer token + 15s timeout", "#6366f1"),
                    ("3. Webhook / Poll Verify", "Confirm terminal state (SUCCESS | FAILED) before finalizing", "#0ea5e9"),
                    ("4. Commit or Auto-Refund", "Issue digital token on SUCCESS; auto-release hold on FAILED", "#10b981"),
                ],
                "footer": "Never trust client-side payment callbacks alone — verify every transaction server-to-server.",
            },
        },
        {
            "title": "Hackathon MVP Pitch & System Demo Blueprint",
            "query": "software prototype MVP system architecture diagram",
            "wiki": "Minimum_viable_product",
            "tags": "hackathon,mvp,architecture,demo,cszhr",
            "schematic": {
                "subtitle": "CSZHR • Hackathon Delivery Playbook",
                "layout": "cards",
                "nodes": [
                    ("Pain Point & Local Context", "Quantify real Zim/SME friction in 30 seconds", "#ec4899"),
                    ("Live End-to-End Flow", "1 crisp happy-path demo > 10 half-built screens", "#10b981"),
                    ("Offline / Low-Data Edge", "Graceful fallback for slow mobile links & USSD", "#0ea5e9"),
                    ("Monetization & Scale", "Per-transaction margin + merchant API hooks", "#f59e0b"),
                ],
                "footer": "Judges reward working end-to-end reliability, clear unit economics, and crisp visual storytelling.",
            },
        },
    ],
}


def _norm_code(code: str) -> str:
    return re.sub(r"[^A-Z0-9]+", "", (code or "").upper())


def _argb_to_hex(color_val: Any, fallback: str = "#ec4899") -> str:
    try:
        iv = int(color_val)
        return f"#{(iv & 0xFFFFFF):06x}"
    except Exception:
        return fallback


def _http_json(url: str, timeout: float = 8.0) -> Optional[Any]:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8", errors="replace"))
    except Exception:
        return None


def _http_bytes(url: str, timeout: float = 10.0, max_bytes: int = 8 * 1024 * 1024) -> Optional[bytes]:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data = r.read(max_bytes + 1)
            return data if len(data) <= max_bytes else None
    except Exception:
        return None


def _ro_sqlite(path: Path) -> Optional[sqlite3.Connection]:
    if not path.is_file():
        return None
    try:
        c = sqlite3.connect(f"file:{path}?mode=ro", uri=True, timeout=6.0)
        c.row_factory = sqlite3.Row
        return c
    except Exception:
        return None


def get_zwanane_active_focus_courses() -> Tuple[List[Dict[str, Any]], int]:
    """
    Strictly READ-ONLY query of Zwanane Focus Room active courses (`is_deleted=0 AND is_active=1`).
    Returns (active_courses, inactive_or_legacy_count).
    """
    conn = _ro_sqlite(ZWANANE_DB)
    if not conn:
        return [], 0
    try:
        rows = conn.execute(
            "SELECT id, code, name, color_value, updated_at FROM courses WHERE is_deleted = 0 AND is_active = 1 ORDER BY updated_at DESC"
        ).fetchall()
        inactive_zw = int(
            conn.execute("SELECT COUNT(*) FROM courses WHERE is_deleted = 0 AND is_active = 0").fetchone()[0]
        )
        courses: List[Dict[str, Any]] = []
        for r in rows:
            code = str(r["code"] or "").strip()
            name = str(r["name"] or code).strip()
            norm = _norm_code(code)
            docs = [
                dict(d)
                for d in conn.execute(
                    """
                    SELECT title, topic, category FROM documents
                    WHERE is_deleted = 0 AND (course_code = ? OR REPLACE(UPPER(course_code),' ','') = ?)
                    ORDER BY updated_at DESC LIMIT 20
                    """,
                    (code, norm),
                ).fetchall()
            ]
            notes = [
                dict(n)
                for n in conn.execute(
                    """
                    SELECT title, topic, SUBSTR(COALESCE(content,''), 1, 220) AS snippet FROM notes
                    WHERE is_deleted = 0 AND (course_code = ? OR REPLACE(UPPER(course_code),' ','') = ?)
                    ORDER BY updated_at DESC LIMIT 20
                    """,
                    (code, norm),
                ).fetchall()
            ]
            courses.append({
                "id": str(r["id"]),
                "code": code,
                "norm_code": norm,
                "name": name,
                "color": _argb_to_hex(r["color_value"]),
                "doc_count": len(docs),
                "note_count": len(notes),
                "docs": docs,
                "notes": notes,
            })
        legacy_mread = len(list(MREAD_COURSES_DIR.glob("*.json"))) if MREAD_COURSES_DIR.is_dir() else 0
        skipped = max(inactive_zw, legacy_mread - len(courses), 0)
        return courses, skipped
    finally:
        conn.close()


def _vault_stats() -> Tuple[Dict[str, int], Dict[str, int], set]:
    """Returns (counts_by_norm_course, counts_by_source_provider, existing_source_urls)."""
    by_course: Dict[str, int] = {}
    by_source: Dict[str, int] = {}
    urls: set = set()
    bconn = _ro_sqlite(NSERVER_BUCKET_DB)
    if not bconn:
        return by_course, by_source, urls
    try:
        for r in bconn.execute(
            "SELECT course_code, source, source_url FROM bucket_assets WHERE deleted_at IS NULL"
        ).fetchall():
            nc = _norm_code(r["course_code"] or "")
            if nc:
                by_course[nc] = by_course.get(nc, 0) + 1
            src = str(r["source"] or "unknown")
            if ":" in src:
                prov = src.split(":", 1)[1]
            elif "wikipedia" in str(r["source_url"] or "").lower() or "wikimedia" in str(r["source_url"] or "").lower():
                prov = "Wikipedia / Wikimedia"
            elif src == "mcr_atlas":
                prov = "Wikipedia / Wikimedia"
            else:
                prov = src
            by_source[prov] = by_source.get(prov, 0) + 1
            if r["source_url"]:
                urls.add(str(r["source_url"]))
    finally:
        bconn.close()
    return by_course, by_source, urls


def get_mread_focus_dashboard(db: Any) -> Dict[str, Any]:
    """Rich data payload powering the mRead Mailbox visual dashboard."""
    active_courses, skipped = get_zwanane_active_focus_courses()
    by_course, by_source, _ = _vault_stats()

    # Pending proposals per course
    pending_props = db.list_proposals(status="pending", agent_id="atlas", limit=50)
    pend_by_course: Dict[str, int] = {}
    for p in pending_props:
        cc = _norm_code((p.get("payload") or {}).get("course_code") or "")
        if cc:
            pend_by_course[cc] = pend_by_course.get(cc, 0) + 1

    enriched = []
    for c in active_courses:
        nc = c["norm_code"]
        sample_titles = [
            t for t in ([d["title"] for d in c["docs"][:4]] + [n["title"] for n in c["notes"][:4]])
            if t and not t.lower().startswith("screenshot")
        ][:5]
        enriched.append({
            "id": c["id"],
            "code": c["code"],
            "name": c["name"],
            "color": c["color"],
            "doc_count": c["doc_count"],
            "note_count": c["note_count"],
            "sample_materials": sample_titles,
            "vault_diagrams": by_course.get(nc, 0),
            "pending_diagrams": pend_by_course.get(nc, 0),
        })

    return {
        "ok": True,
        "active_count": len(enriched),
        "legacy_skipped": skipped,
        "total_vault_diagrams": sum(by_source.values()),
        "active_vault_diagrams": sum(x["vault_diagrams"] for x in enriched),
        "source_breakdown": by_source,
        "sources_available": ["Openverse", "Wikipedia", "Wikimedia", "Local Schematic"],
        "courses": enriched,
    }


def _build_course_concepts(course: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Build targeted visual concepts strictly for one active Zwanane Focus Room course."""
    norm = course["norm_code"]
    code = course["code"]
    name = course["name"]
    concepts: List[Dict[str, Any]] = []

    if norm in COURSE_CONCEPT_HINTS:
        for item in COURSE_CONCEPT_HINTS[norm]:
            concepts.append({**item, "course_code": code, "course_name": name, "course_color": course["color"]})

    # Dynamically extract concepts from real Zwanane docs & notes inside this active course!
    raw_materials = [d["title"] for d in course["docs"]] + [n["title"] for n in course["notes"]]
    seen_q = {c["query"].lower() for c in concepts}
    for raw_t in raw_materials:
        clean = re.sub(r"\.(?:pdf|docx?|pptx?|png|jpe?g)$", "", str(raw_t or ""), flags=re.IGNORECASE)
        clean = re.sub(r"\b(?:SCS\s*\d+|Lecture\s*\d+|Assignment\s*\d*|Dec\s*20\d\d|study\s*pack\s*AI|explained|simplier|online|screenshot[^\s]*)\b", " ", clean, flags=re.IGNORECASE)
        clean = re.sub(r"[^a-zA-Z0-9\s&/-]+", " ", clean)
        clean = re.sub(r"\s{2,}", " ", clean).strip(" -")
        if len(clean) < 8 or clean.lower() in ("group members", "links", "login", "google classroom", "course outline"):
            continue
        q = f"{clean} {name} diagram"
        if q.lower() in seen_q:
            continue
        seen_q.add(q.lower())
        concepts.append({
            "course_code": code,
            "course_name": name,
            "course_color": course["color"],
            "title": f"{clean[:62]} ({code})",
            "query": q,
            "wiki": "",
            "tags": ",".join(
                sorted({w.lower() for w in re.findall(r"[a-zA-Z0-9]{3,}", f"{code} {name} {clean}")})[:8]
            ),
            "schematic": {
                "subtitle": f"{code} • {name}",
                "layout": "cards",
                "nodes": [
                    ("Core Concept", clean[:80], course["color"]),
                    ("Course Context", f"Active Zwanane Focus Course: {name}", "#6366f1"),
                    ("Key Revision Lens", "Define inputs, mechanism, tradeoffs & exam example", "#0ea5e9"),
                    ("StudyVault Grounding", "Indexed for Cannai mRead visual recall", "#10b981"),
                ],
                "footer": f"Auto-derived from active Zwanane Focus Room material in {code}.",
            },
        })

    # Always ensure at least 1 concept even for a brand-new empty active course
    if not concepts:
        concepts.append({
            "course_code": code,
            "course_name": name,
            "course_color": course["color"],
            "title": f"{name} — Concept Overview",
            "query": f"{name} architecture diagram",
            "wiki": "",
            "tags": ",".join(sorted({w.lower() for w in re.findall(r"[a-zA-Z0-9]{3,}", f"{code} {name}")})[:6]),
            "schematic": {
                "subtitle": f"{code} • Active Focus Course",
                "layout": "cards",
                "nodes": [
                    (name, "Primary subject in Zwanane Focus Room", course["color"]),
                    ("Core Foundations", "Key definitions, structures & formal rules", "#6366f1"),
                    ("Applied Systems", "Real-world architecture & implementation patterns", "#0ea5e9"),
                    ("Exam Synthesis", "Compare tradeoffs & sketch canonical flows", "#10b981"),
                ],
                "footer": f"Active Focus Room visual anchor for {code} ({name}).",
            },
        })
    return concepts


# =============================================================================
# MULTI-SOURCE VISUAL FETCHERS (Openverse, Wikipedia, Wikimedia, Local Schematic)
# =============================================================================
def _save_white_paper_png(raw_bytes: bytes, out_path: Path) -> Optional[Tuple[int, int]]:
    try:
        with Image.open(io.BytesIO(raw_bytes)) as im:
            if im.width < 260 or im.height < 160:
                return None
            # Reject extreme banners or thin strips
            ratio = im.width / max(1, im.height)
            if ratio > 3.6 or ratio < 0.35:
                return None
            if im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info):
                rgba = im.convert("RGBA")
                canvas = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
                canvas.alpha_composite(rgba)
                out_img = canvas.convert("RGB")
            else:
                out_img = im.convert("RGB")
            if out_img.width > 1280:
                nh = int(out_img.height * (1280 / out_img.width))
                out_img = out_img.resize((1280, max(160, nh)), Image.Resampling.LANCZOS)
            out_img.save(out_path, format="PNG", optimize=True)
            return out_img.size
    except Exception:
        return None


def _fetch_openverse(concept: Dict[str, Any], existing_urls: set) -> Optional[Dict[str, Any]]:
    """Source 1: Openverse Creative Commons API (Flickr, WordPress, museums, CC diagrams)."""
    # Keep Openverse query crisp (3-4 core keywords) for strong CC educational hits
    words = [w for w in re.findall(r"[a-zA-Z0-9]+", concept["query"]) if len(w) >= 3]
    q = " ".join(words[:4]) or concept["course_name"]
    url = f"https://api.openverse.org/v1/images/?q={urllib.parse.quote(q)}&page_size=8&mature=false"
    data = _http_json(url, timeout=8.0)
    results = (data or {}).get("results") or []
    q_words = {w.lower() for w in re.findall(r"[a-zA-Z]{3,}", f"{concept['title']} {concept['course_name']} {q}")}

    best = None
    best_score = -1
    for it in results:
        img_url = str(it.get("url") or "")
        thumb_url = str(it.get("thumbnail") or img_url)
        if not img_url or img_url in existing_urls:
            continue
        w = int(it.get("width") or 0)
        if w and w < 280:
            continue
        title = str(it.get("title") or "")
        tags_txt = " ".join(str(t.get("name") or "") for t in (it.get("tags") or []) if isinstance(t, dict))
        blob = f"{title} {tags_txt}".lower()
        overlap = sum(1 for w_q in q_words if w_q in blob)
        is_diag = any(k in blob for k in ("diagram", "chart", "graph", "architecture", "flowchart", "model", "math", "code", "mobile", "ui", "wireframe", "network", "system", "api"))
        score = overlap * 3 + (4 if is_diag else 0) + (1 if (it.get("filetype") or "") in ("png", "svg") else 0)
        if score > best_score and score >= 2:
            best_score = score
            best = {
                "provider": "Openverse",
                "subsource": str(it.get("source") or "openverse"),
                "title": title or concept["title"],
                "url": img_url,
                "fetch_url": thumb_url if img_url.lower().endswith(".svg") else img_url,
                "license": str(it.get("license") or "cc").upper(),
            }
    if not best:
        return None
    raw = _http_bytes(best["fetch_url"], timeout=10.0)
    if not raw or len(raw) < 2500:
        return None
    return {**best, "raw": raw}


def _fetch_wikipedia(concept: Dict[str, Any], existing_urls: set) -> Optional[Dict[str, Any]]:
    """Source 2: Dynamic Wikipedia OpenSearch + REST Media-List (technical SVG/PNG diagrams)."""
    slug = concept.get("wiki") or ""
    if not slug:
        search_q = re.sub(r"\bdiagram\b", "", concept["query"], flags=re.IGNORECASE).strip()
        os_url = f"https://en.wikipedia.org/w/api.php?action=opensearch&search={urllib.parse.quote(search_q[:70])}&limit=3&format=json"
        res = _http_json(os_url, timeout=7.0)
        if isinstance(res, list) and len(res) >= 4 and res[3]:
            page_url = str(res[3][0])
            slug = page_url.rsplit("/", 1)[-1]
    if not slug:
        return None
    data = _http_json(f"https://en.wikipedia.org/api/rest_v1/page/media-list/{slug}", timeout=8.0)
    items = (data or {}).get("items") or []
    bad_kw = ("icon", "logo", "flag_", "commons-logo", "wiki", "question_book", "ambox", "edit-clear", "portrait", "headshot", "padlock", "stub")
    for it in items:
        if it.get("type") != "image":
            continue
        ft = str(it.get("title") or "")
        low = ft.lower()
        if any(b in low for b in bad_kw):
            continue
        srcset = it.get("srcset") or []
        src = str((srcset[-1] if srcset else {}).get("src") or "")
        if not src:
            continue
        if src.startswith("//"):
            src = "https:" + src
        if src in existing_urls:
            continue
        if any(ext in low for ext in (".svg", ".png")) or "diagram" in low or "graph" in low:
            raw = _http_bytes(src, timeout=10.0)
            if raw and len(raw) >= 2200:
                return {
                    "provider": "Wikipedia",
                    "subsource": f"en.wikipedia/{slug}",
                    "title": ft or concept["title"],
                    "url": src,
                    "license": "CC / Wikipedia",
                    "raw": raw,
                }
    return None


def _fetch_wikimedia_search(concept: Dict[str, Any], existing_urls: set) -> Optional[Dict[str, Any]]:
    """Source 3: Wikimedia Commons direct educational diagram search."""
    q = f"{concept['query']} diagram"
    api = (
        "https://commons.wikimedia.org/w/api.php?action=query&generator=search&gsrnamespace=6"
        f"&gsrsearch={urllib.parse.quote(q)}&gsrlimit=6&prop=imageinfo&iiprop=url|size|mime&iiurlwidth=960&format=json"
    )
    data = _http_json(api, timeout=8.0)
    pages = ((data or {}).get("query") or {}).get("pages") or {}
    bad_kw = ("icon", "logo", "flag", "coat_of_arms", "portrait", "signature", "map_of")
    for p in pages.values():
        title = str(p.get("title") or "")
        low = title.lower()
        if any(b in low for b in bad_kw):
            continue
        ii = (p.get("imageinfo") or [{}])[0]
        thumb = str(ii.get("thumburl") or ii.get("url") or "")
        orig = str(ii.get("url") or thumb)
        if not thumb or orig in existing_urls or thumb in existing_urls:
            continue
        mime = str(ii.get("mime") or "")
        if not any(m in mime for m in ("image/png", "image/svg", "image/jpeg")):
            continue
        raw = _http_bytes(thumb, timeout=10.0)
        if raw and len(raw) >= 2500:
            return {
                "provider": "Wikimedia",
                "subsource": title.replace("File:", ""),
                "title": title.replace("File:", "") or concept["title"],
                "url": orig,
                "license": "Wikimedia Commons",
                "raw": raw,
            }
    return None


def _load_font(size: int, bold: bool = False) -> ImageFont.ImageFont:
    candidates = (
        [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        ]
        if bold
        else [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        ]
    )
    for fp in candidates:
        if os.path.isfile(fp):
            try:
                return ImageFont.truetype(fp, size)
            except Exception:
                pass
    return ImageFont.load_default()


def _hex_rgb(hx: str, fallback: Tuple[int, int, int] = (14, 165, 233)) -> Tuple[int, int, int]:
    s = (hx or "").lstrip("#")
    if len(s) == 6:
        try:
            return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16))
        except Exception:
            pass
    return fallback


def _tint(rgb: Tuple[int, int, int], factor: float = 0.88) -> Tuple[int, int, int]:
    return tuple(int(c + (255 - c) * factor) for c in rgb)  # type: ignore


def _render_local_schematic(concept: Dict[str, Any], out_path: Path) -> Tuple[int, int]:
    """
    Source 4: High-DPI Local Study Schematic Synthesizer (100% offline, 0 tokens).
    Renders publication-clean white-paper study diagrams tailored to active Zwanane Focus courses.
    """
    W, H = 1040, 620
    im = Image.new("RGB", (W, H), (255, 255, 255))
    draw = ImageDraw.Draw(im)

    spec = concept.get("schematic") or {}
    accent = _hex_rgb(concept.get("course_color") or "#0ea5e9")
    f_badge = _load_font(15, bold=True)
    f_title = _load_font(25, bold=True)
    f_sub = _load_font(16, bold=False)
    f_node_t = _load_font(18, bold=True)
    f_node_b = _load_font(15, bold=False)
    f_foot = _load_font(14, bold=False)

    # Crisp top accent bar & subtle grid dots
    draw.rectangle([0, 0, W, 10], fill=accent)
    for gx in range(36, W - 20, 44):
        for gy in range(118, H - 64, 44):
            draw.ellipse([gx, gy, gx + 2, gy + 2], fill=(226, 232, 240))

    # Header section
    code_txt = f"  {concept['course_code']}  "
    draw.rounded_rectangle([36, 28, 36 + max(110, len(code_txt) * 10), 58], radius=8, fill=_tint(accent, 0.84), outline=accent, width=2)
    draw.text((46, 34), concept["course_code"], fill=accent, font=f_badge)
    draw.text((36 + max(122, len(code_txt) * 10 + 14), 34), str(spec.get("subtitle") or concept["course_name"]), fill=(71, 85, 105), font=f_sub)
    draw.text((36, 68), textwrap.shorten(concept["title"], width=62, placeholder="…"), fill=(15, 23, 42), font=f_title)
    draw.line([36, 108, W - 36, 108], fill=(226, 232, 240), width=2)

    nodes = spec.get("nodes") or []
    layout = spec.get("layout") or "layers"

    if layout == "layers":
        n = max(1, len(nodes))
        top_y = 132
        avail_h = H - 210
        gap = 18
        box_h = min(92, max(62, (avail_h - gap * (n - 1)) // n))
        for i, (nt, nb, nc) in enumerate(nodes):
            rgb = _hex_rgb(nc)
            y0 = top_y + i * (box_h + gap)
            y1 = y0 + box_h
            draw.rounded_rectangle([64, y0, W - 64, y1], radius=14, fill=_tint(rgb, 0.9), outline=rgb, width=3)
            draw.rounded_rectangle([64, y0, 82, y1], radius=6, fill=rgb)
            draw.text((104, y0 + 14), nt, fill=(15, 23, 42), font=f_node_t)
            draw.text((104, y0 + 42), textwrap.shorten(nb, width=82, placeholder="…"), fill=(51, 65, 85), font=f_node_b)
            if i < n - 1:
                cx = W // 2
                draw.line([cx, y1 + 2, cx, y1 + gap - 4], fill=(100, 116, 139), width=3)
                draw.polygon([(cx - 7, y1 + gap - 9), (cx + 7, y1 + gap - 9), (cx, y1 + gap - 1)], fill=(100, 116, 139))

    elif layout == "flow":
        # Clean 2-row or 1-row connected pipeline with arrows
        n = max(1, len(nodes))
        per_row = 3 if n > 4 else n
        rows = [nodes[i:i + per_row] for i in range(0, n, per_row)]
        box_w = min(280, (W - 96 - (per_row - 1) * 44) // per_row)
        box_h = 135 if len(rows) == 2 else 190
        start_y = 148 if len(rows) == 2 else 200
        for r_idx, row in enumerate(rows):
            row_w = len(row) * box_w + (len(row) - 1) * 44
            start_x = (W - row_w) // 2
            y0 = start_y + r_idx * (box_h + 54)
            for c_idx, (nt, nb, nc) in enumerate(row):
                rgb = _hex_rgb(nc)
                x0 = start_x + c_idx * (box_w + 44)
                x1 = x0 + box_w
                y1 = y0 + box_h
                draw.rounded_rectangle([x0, y0, x1, y1], radius=16, fill=_tint(rgb, 0.9), outline=rgb, width=3)
                draw.rounded_rectangle([x0, y0, x1, y0 + 40], radius=14, fill=rgb)
                draw.text((x0 + 16, y0 + 10), textwrap.shorten(nt, width=22, placeholder="…"), fill=(255, 255, 255), font=f_node_t)
                wrapped = textwrap.wrap(nb, width=25)[:4]
                for li, line in enumerate(wrapped):
                    draw.text((x0 + 16, y0 + 54 + li * 22), line, fill=(30, 41, 59), font=f_node_b)
                if c_idx < len(row) - 1:
                    ay = y0 + box_h // 2
                    draw.line([x1 + 4, ay, x1 + 36, ay], fill=(100, 116, 139), width=3)
                    draw.polygon([(x1 + 30, ay - 7), (x1 + 30, ay + 7), (x1 + 41, ay)], fill=(100, 116, 139))
            if r_idx < len(rows) - 1:
                cx = W // 2
                ay0 = y0 + box_h + 4
                ay1 = y0 + box_h + 46
                draw.line([cx, ay0, cx, ay1], fill=(100, 116, 139), width=3)
                draw.polygon([(cx - 8, ay1 - 8), (cx + 8, ay1 - 8), (cx, ay1 + 2)], fill=(100, 116, 139))
    else:
        # 2×2 structured concept cards grid
        cols, rows_n = 2, 2
        card_w = (W - 96 - 24) // cols
        card_h = 172
        for idx, (nt, nb, nc) in enumerate(nodes[:4]):
            r_i, c_i = divmod(idx, cols)
            x0 = 48 + c_i * (card_w + 24)
            y0 = 138 + r_i * (card_h + 22)
            rgb = _hex_rgb(nc)
            draw.rounded_rectangle([x0, y0, x0 + card_w, y0 + card_h], radius=16, fill=_tint(rgb, 0.91), outline=rgb, width=3)
            draw.ellipse([x0 + 18, y0 + 18, x0 + 46, y0 + 46], fill=rgb)
            draw.text((x0 + 27, y0 + 23), str(idx + 1), fill=(255, 255, 255), font=f_badge)
            draw.text((x0 + 58, y0 + 21), textwrap.shorten(nt, width=30, placeholder="…"), fill=(15, 23, 42), font=f_node_t)
            wrapped = textwrap.wrap(nb, width=42)[:4]
            for li, line in enumerate(wrapped):
                draw.text((x0 + 20, y0 + 64 + li * 24), line, fill=(51, 65, 85), font=f_node_b)

    # Footer study takeaway bar
    draw.rounded_rectangle([36, H - 56, W - 36, H - 16], radius=10, fill=(241, 245, 249), outline=(203, 213, 225), width=1)
    foot_txt = f"Key Takeaway: {spec.get('footer') or 'Grounded study visual curated by MCR Core Atlas.'}"
    draw.text((52, H - 45), textwrap.shorten(foot_txt, width=106, placeholder="…"), fill=(30, 41, 59), font=f_foot)

    im.save(out_path, format="PNG", optimize=True)
    return (W, H)


def run_atlas(runner: Any, agent: Dict[str, Any], run_id: str, net_snap: Dict[str, Any]) -> Dict[str, Any]:
    """
    Atlas v2.0 — Strictly guided by Zwanane Focus Room active courses, rotating across 4 visual sources:
    Openverse, Wikipedia, Wikimedia Diagrams, and Local High-DPI Schematics.
    """
    trace: List[Dict[str, Any]] = []
    scanned = 0
    created = 0
    net_tier = net_snap.get("tier", "offline")

    active_courses, legacy_skipped = get_zwanane_active_focus_courses()
    if not active_courses:
        return {
            "apps_read": ["zwanane", "nserver"],
            "items_scanned": 0,
            "proposals_created": 0,
            "summary": "No active courses found in Zwanane Focus Room — activate a course in Zwanane first.",
            "trace": [{"step": "zwanane_focus", "active_courses": 0}],
        }

    by_course, by_source, existing_urls = _vault_stats()

    # Build round-robin concept queue interleaved across ONLY the active Focus Room courses!
    per_course_concepts = [_build_course_concepts(c) for c in active_courses]
    interleaved: List[Dict[str, Any]] = []
    max_len = max((len(x) for x in per_course_concepts), default=0)
    for idx in range(max_len):
        for clist in per_course_concepts:
            if idx < len(clist):
                interleaved.append(clist[idx])

    cursor = dict(agent.get("cursor") or {})
    start_idx = int(cursor.get("focus_idx") or 0)
    limit = max(1, min(6, int(agent["batch_size"])))

    # Provider rotation order: guarantees genuine source diversity every batch!
    online_orders = [
        ["Openverse", "Wikipedia", "Wikimedia", "Local Schematic"],
        ["Wikipedia", "Openverse", "Wikimedia", "Local Schematic"],
        ["Wikimedia", "Openverse", "Wikipedia", "Local Schematic"],
        ["Local Schematic", "Openverse", "Wikipedia", "Wikimedia"],
    ]

    trace.append({
        "step": "zwanane_focus_filter",
        "active_courses": [f"{c['code']} ({c['name']})" for c in active_courses],
        "legacy_skipped": legacy_skipped,
        "concepts_pool": len(interleaved),
        "net_tier": net_tier,
    })

    picked = 0
    sources_used: Dict[str, int] = {}
    pt_total = 0
    ct_total = 0
    vision_model_used = ""
    vision_rejected = 0
    batch_t0 = time.monotonic()

    for offset in range(len(interleaved)):
        if picked >= limit:
            break
        if (time.monotonic() - batch_t0) > 42.0 and picked > 0:
            trace.append({"step": "time_budget_stop", "picked": picked})
            break
        c_idx = (start_idx + offset) % len(interleaved)
        concept = interleaved[c_idx]
        scanned += 1
        course_code = concept["course_code"]
        norm_c = _norm_code(course_code)

        # Pick preferred provider sequence for this slot so every batch spans multiple sources
        if net_tier == "offline" or (time.monotonic() - batch_t0) > 32.0:
            order = ["Local Schematic"]
        else:
            order = online_orders[(start_idx + picked) % len(online_orders)]

        chosen = None
        w_out = h_out = 0
        prev_name = ""
        vision_note = ""
        vision_conf = 0.87
        ext_tries = 0

        for prov in order:
            if prov != "Local Schematic":
                if ext_tries >= 2 or (time.monotonic() - batch_t0) > 36.0:
                    continue
                ext_tries += 1
            if prov == "Local Schematic":
                slug = hashlib.sha1(f"schematic:{norm_c}:{concept['title']}".encode()).hexdigest()[:10]
                dedup_check = f"local://mcr_atlas/schematic/{slug}"
                if dedup_check in existing_urls:
                    continue
                prev_name = f"atlas_sch_{slug}.png"
                w_out, h_out = _render_local_schematic(concept, PREVIEW_DIR / prev_name)
                vision_conf = 0.94
                vision_note = "Synthesized locally at 1040×620px (0 network)"
                chosen = {
                    "provider": "Local Schematic",
                    "subsource": f"MCR Core Study Renderer ({course_code})",
                    "title": concept["title"],
                    "url": dedup_check,
                    "license": "Generated Locally (0 Network)",
                    "dedup_key": f"atlas:v2:sch:{slug}",
                }
                break
            elif prov == "Openverse":
                hit = _fetch_openverse(concept, existing_urls)
            elif prov == "Wikipedia":
                hit = _fetch_wikipedia(concept, existing_urls)
            elif prov == "Wikimedia":
                hit = _fetch_wikimedia_search(concept, existing_urls)
            else:
                hit = None

            if hit and hit.get("raw"):
                slug = hashlib.sha1(hit["url"].encode()).hexdigest()[:10]
                prev_name = f"atlas_{prov.lower()[:3]}_{slug}.png"
                prev_path = PREVIEW_DIR / prev_name
                dims = _save_white_paper_png(hit["raw"], prev_path)
                if dims:
                    # Gemini Free-Tier Vision QA Gate: inspect external Openverse/Wikipedia/Wikimedia pixels
                    # BEFORE staging so Zoom screenshots, random faces, or off-topic photos are rejected!
                    if getattr(runner, "llm", None) and runner.llm.gemini_configured:
                        rem_bud = runner._remaining_budget(agent)
                        try:
                            v_bytes = prev_path.read_bytes()
                            vres = runner.llm.inspect_image_json(
                                image_bytes=v_bytes,
                                mime_type="image/png",
                                budget_remaining=rem_bud,
                                max_tokens=160,
                                prompt=(
                                    f"Evaluate this candidate study image for university course '{course_code} ({concept['course_name']})' "
                                    f"on topic '{concept['title']}'. "
                                    "REJECT webcam/Zoom/video-call screenshots, stock photos of people, dark blurry screenshots, or unrelated photos. "
                                    "ACCEPT ONLY crisp educational diagrams, architecture schematics, math/graph plots, flowcharts, or clear technical charts. "
                                    'Return ONLY JSON: {"accept": true/false, "score": 0-100, "reason": "concise 1-sentence reason"}'
                                ),
                            )
                            pt_total += int(vres.get("prompt_tokens") or 0)
                            ct_total += int(vres.get("completion_tokens") or 0)
                            if vres.get("model"):
                                vision_model_used = vres["model"]
                            if vres.get("ok") and isinstance(vres.get("data"), dict):
                                vdata = vres["data"]
                                accepted = bool(vdata.get("accept"))
                                vscore = int(vdata.get("score") or 0)
                                vreason = str(vdata.get("reason") or "").strip()
                                if (not accepted) or vscore < 58:
                                    vision_rejected += 1
                                    trace.append({
                                        "step": "vision_qa_reject",
                                        "course": course_code,
                                        "provider": prov,
                                        "score": vscore,
                                        "reason": vreason[:140],
                                    })
                                    prev_path.unlink(missing_ok=True)
                                    existing_urls.add(hit["url"])
                                    continue
                                vision_conf = round(max(0.65, min(0.99, vscore / 100.0)), 2)
                                vision_note = f"👁 Gemini Vision QA ({vscore}/100): {vreason[:130]}"
                        except Exception as ve:
                            trace.append({"step": "vision_qa_warn", "err": str(ve)[:100]})

                    w_out, h_out = dims
                    chosen = {
                        **hit,
                        "dedup_key": f"atlas:v2:{prov.lower()[:3]}:{slug}",
                    }
                    break
            time.sleep(0.25)

        if not chosen:
            continue

        prov_name = chosen["provider"]
        vnote_full = f"Source: {prov_name} ({chosen['subsource']}) • Active Focus Course: {course_code}."
        if vision_note:
            vnote_full += f" {vision_note}"
        else:
            vnote_full += " Verify clarity before filing into StudyVault/mread_media."

        pid = runner.db.create_proposal(
            dedup_key=chosen["dedup_key"],
            run_id=run_id,
            agent_id="atlas",
            target_app="nserver",
            action_type="nserver_add_diagram",
            title=f"[{course_code}] {concept['title'][:58]}",
            summary=(
                f"{prov_name} visual ({w_out}×{h_out}px) strictly for active Zwanane Focus Room course "
                f"'{course_code} — {concept['course_name']}'."
            ),
            confidence=vision_conf,
            verify_note=vnote_full,
            risk_level="low",
            preview_image=f"/api/preview?file={prev_name}",
            before={
                "course": f"{course_code} ({concept['course_name']})",
                "vault_diagrams": by_course.get(norm_c, 0),
                "focus_filter": "Active Zwanane Focus Room ONLY",
            },
            after={
                "bucket": "mread_diagrams",
                "course": course_code,
                "source_provider": prov_name,
                "title": concept["title"][:64],
                "tags": concept["tags"],
            },
            payload={
                "course_code": course_code,
                "title": concept["title"],
                "tags": concept["tags"],
                "preview_file": prev_name,
                "source_url": chosen["url"],
                "source_provider": prov_name,
            },
        )
        if pid:
            created += 1
            picked += 1
            sources_used[prov_name] = sources_used.get(prov_name, 0) + 1
            existing_urls.add(chosen["url"])

    cursor["focus_idx"] = (start_idx + max(1, picked)) % max(1, len(interleaved))
    src_str = ", ".join(f"{k}: {v}" for k, v in sources_used.items()) or "none new"
    rej_str = f"; Gemini Vision filtered out {vision_rejected} low-quality image(s)" if vision_rejected else ""
    summary = (
        f"Zwanane Focus-only scan ({len(active_courses)} active courses, {legacy_skipped} legacy skipped): "
        f"staged {created} multi-source visual(s) ({src_str}){rej_str}."
    )
    trace.append({"step": "staged", "sources_used": sources_used, "vision_rejected": vision_rejected, "proposals": created})
    return {
        "apps_read": ["zwanane", "nserver", "mread"],
        "items_scanned": scanned,
        "proposals_created": created,
        "model": vision_model_used,
        "prompt_tokens": pt_total,
        "completion_tokens": ct_total,
        "est_cost_usd": 0.0,
        "summary": summary,
        "trace": trace,
        "cursor": cursor,
    }
