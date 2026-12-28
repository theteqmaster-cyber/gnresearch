# MCR Core — Problem-Locked 5-Agent Specification & Gateway Blueprint

> **Core Mission:** Turn your 7 passive, disconnected apps (`Zwanane`, `Okum`, `NoTak/StudyVault`, `iLearn`, `Cannai's mRead`, `MSpot`, `MFlix`) into one **governed, self-enriching ecosystem** — without adding AI clutter inside the apps themselves.

---

## 1. Architecture (Gateway Backbone + Isolated Playground)

```text
  [ Zwanane · Okum · NoTak/Bucket · iLearn · mRead · MSpot · MFlix ]
             │                                             ▲
      (1) READ-ONLY                                (3) AUTHORIZED
     SQLite (?mode=ro)                            Write-Back ONLY
             ▼                                    (+ Rollback Log)
  ┌────────────────────────────────────────────────────────────────┐
  │              MCR CORE (Main Linux Gateway /mcrcore/)           │
  │  • 5 Sleeping Specialist Agents (scales 5 -> 3,000)            │
  │  • Groq Router + Hard Daily Token Caps + 0-Token Python Hooks  │
  │  • Immutable Run Traces, Diffs, Cost Ledger & 1-Click Rollback │
  │  • Unified Calendar + Unified Wishlist + Visual Approval Queue │
  └──────────────────────────────┬─────────────────────────────────┘
                                 │ Same REST API (LAN / Connect QR)
                  ┌──────────────┴──────────────┐
                  ▼                             ▼
       PC Web Studio (/mcrcore/)       Flutter Mobile App
       ├─ 🌿 Daily Driver View         ├─ Calm Cards, Calendar & Wishlist
       └─ 🛠 Operator / Trace View     └─ 1-Tap Approve/Reject & Traces
```

---

## 2. Live Data Audit (Real Gaps Verified on Disk)

| System | Real Verified State on Disk | Bottleneck Solved by MCR Core |
|---|---|---|
| **Zwanane + Okum** | `153` Okum notes, `116` Zwanane notes, `293` tasks/quick-notes, `26` receipts — vs. only `3` `season_expenses`, `1` `inflow`, `1` `grocery_item`, `7` `debtors`, `10` `debts` | Real spending, debts, creditors & life events are written naturally in notes/lists, leaving Federal Reserve & Debtors incomplete |
| **Zwanane Calendar** | `293` tasks + `182` Timio blocks + `269` notes, no unified calendar | Dated events & deadlines stay buried inside tasks/notes instead of a calendar |
| **MSpot** | `5,370` tracks (`2,342` = **43.6%** stuck in `'other'`, `1,696` missing album, missing cover arts fall back to procedural vinyl) | Library metadata & artwork require hours of tedious manual cleanup |
| **MSpot + MFlix Wishlists** | `13` unresolved rows in `mspot_qlinker.music_wishlist`; `0` rows in `mflix.wishlist` & `mflix.requests` | Wished songs stay unresolved; MFlix lacks an active dedicated wishlist flow |
| **Cannai's mRead Images** | `nserver/bucket_lib.php` (`media_bucket.db` -> `StudyVault/mread_media/Images/`) ready, but visually sparse across courses | Needs curated, relevant technical diagrams fetched & tagged per course |

---

## 3. The 5 Founding Agents of MCR Core

### Agent 1 — **`Reserve`** *(Federal Reserve, Receipts, Debts & Creditors)*
- **Target Apps:** `Okum Notes (153)` + `Zwanane Notes (116)` + `Zwanane Tasks/Lists (293)` + `Receipts (26)` → authorized write-back to Zwanane `debtors`, `debts`, `season_expenses`, `inflows`, `grocery_items`.
- **How It Works:** You keep writing freely in Okum Notes & Lists (never fighting rigid multi-button forms!). `Reserve` parses your notes, lists, and receipts to extract hidden spending reality, who owes you, and who you owe → builds a **True Spending Reality & Net Balance Dashboard** inside MCR Core + stages clean **Before/After Proposals** to populate Zwanane's Federal Reserve & Debtors/Creditors tables on 1-click Authorize.

### Agent 2 — **`Chronos`** *(Unified Calendar & Event Extractor)*
- **Target Apps:** `Zwanane tasks (293)` + `timio_blocks (182)` + `notes (116)` + `Okum notes (153)` + `debtors/debts due dates`.
- **How It Works:** Scans tasks, notes, and debt due dates for real dates/deadlines/events → powers a **dedicated Monthly/Weekly/Agenda Calendar** inside MCR Core (PC + Mobile) distinguishing Events, Deadlines, and Payment Due Dates → proposes promoting event-tasks into Zwanane `timio_blocks` or adding missing `due_date` values on 1-click Authorize.

### Agent 3 — **`Sleeve`** *(MSpot Cover Art Hunter & Category Classifier)*
- **Target Apps:** `MSpot` (`5,370` tracks, `mspot/cache/art/`, `mspot.db`).
- **How It Works:**
  1. **Missing Cover Art (0 LLM tokens):** Detects songs falling back to generic vinyl sleeves → queries free public art APIs (iTunes / Deezer / MusicBrainz Cover Art Archive) in small batches → displays actual cover previews side-by-side in MCR Core → on Approve, caches crisp cover art directly for `mspot/art.php`.
  2. **Category Fixer:** Processes the `2,342` `'other'` tracks and checks suspected miscategorized tracks in cheap batches (`qwen/qwen3.8-27b`) → stages a Before/After table → on Approve, updates `music_tracks.category` cleanly with 1-click Rollback.

### Agent 4 — **`Hunter`** *(Unified MSpot + MFlix Wishlist Resolver)*
- **Target Apps:** `mspot_qlinker.music_wishlist (13)` + `mflix.db` (`wishlist`, `requests`, `movies`) + `Okum/Zwanane notes` + local `Downloads/Seagate` scan.
- **How It Works:** Provides a **dedicated MFlix + MSpot Wishlist Hub** in MCR Core (writing cleanly to `mflix.wishlist` when you add movies/series, and auto-harvesting movie/song wishes mentioned in your notes). Automatically checks if a wished item already exists in MSpot, MFlix, or Downloads to resolve it, and enriches unresolved entries with real posters/covers, release year, artist/overview, and action links.

### Agent 5 — **`Atlas`** *(Cannai's mRead Visual Diagram & StudyVault Bucket Curator)*
- **Target Apps:** `iLearn` / `Cannai's mRead` courses + `nserver` Image Bucket (`StudyVault/.metadata/media_bucket.db` → `StudyVault/mread_media/Images/`).
- **How It Works:** Audits your active courses & study topics to find visual gaps → fetches clean, open educational diagrams (Wikimedia Commons / technical SVGs & illustrations — strictly non-junk educational visuals) → shows an **Image Approval Grid** in MCR Core with proposed `course_code`, `title`, and `tags` → on 1-click Authorize, saves & indexes them straight into `nserver`'s `media_bucket.db` so **Cannai's mRead** serves crisp, accurate visuals immediately.

---

## 4. Two Views + Investor Value

1. **`🌿 Daily Driver View` ("Breathing Room"):**
   - Clean sections: **Approval Inbox** (visual cover/diagram/diff cards with 1-tap Approve/Skip), **Federal Reserve Reality**, **Unified Calendar**, and **Unified Wishlist (MSpot + MFlix)**.
2. **`🛠 Operator / Editor View` ("Trace & Accountability"):**
   - Agent Registry (`5` active, architected for `3,000` sleeping specialists), Groq token & cost ledger with hard daily caps, immutable run traces, per-agent Authority Tiers (`Observer` / `Proposer` / `Authorized Delegate`), and **1-Click Rollback** history.
3. **Investor Proof:** Every personal agent solves a universal B2B bottleneck (unstructured notes → structured ERP/receivables, messy catalog enrichment, RAG visual curation, cross-app scheduling) with **zero app lock-in, full audit trails, and 90%+ lower token cost**.

---

## 5. The "Patient Drip" Operating Philosophy (Anti-Rush, Network-Aware, Verified)

MCR Core is deliberately **NOT** engineered to blast through 2,000 items in seconds. Slow, steady, verified batching wins on every axis (zero API bans, near-\$0 Groq usage, zero approval fatigue, and TelOne-LTE resilience):

1. **Micro-Batches + Pending-Queue Cap:**
   - `Sleeve`: **5 cover arts** + **10–15 category/title verifications** per relaxed cycle.
   - `Atlas`: **3–5 educational diagrams** per cycle.
   - `Reserve` & `Chronos`: Incremental — only processes **new/modified** Okum/Zwanane notes, tasks & receipts since last cursor.
   - **Calm Inbox Cap:** Each agent automatically pauses once it has `~10–15` unreviewed proposals waiting in Daily Driver, resuming automatically as you approve/skip.
2. **2-Step Verification Gate (Catch Wrong Titles & Bad Matches):**
   - Every cover art, category change, note-to-finance extraction, and Kiri media match passes a verification check (confidence score, duration/artist sanity check, messy-title cleanup like `[YouTubeID]` or `THENKIRI.COM`). Low-confidence items are explicitly badged **`Verify Carefully`** instead of guessing blindly.
3. **TelOne-Aware 3-Tier Network Gate (0-Token Speed Probe):**
   - **Slow / Offline (`< 1.5 Mbps`):** Local-only work (`Reserve` notes/receipts, `Chronos` calendar, local title/duplicate verification).
   - **Normal (`1.5 – 4.5 Mbps`):** Light web drips (`Sleeve` 5 covers + category checks, `Atlas` 3 diagrams, `Hunter` resolving **1–2 MSpot wishlist songs** via **Kiri**).
   - **Fast Window (`>= 4.5 Mbps` or off-peak night window):** Unlocks heavy **MFlix anime** resolution via **`/home/mphatic/Desktop/kiri/engines/`** (Smart Title Guard + AnimeHeaven/Kitsu + Seagate `aria2c`), **1 item at a time**, automatically pausing if bandwidth drops.
4. **Kiri Engine Reuse:**
   - MCR Core acts as the **patient brain, verifier, scheduler & authority gate**; your existing **Kiri × Seagate** engine (`/home/mphatic/Desktop/kiri/`) provides the proven Deezer/iTunes music curator, Anime Tri-Agent, and 8× `aria2c` downloader hands.

---

## 6. Build Roadmap

- **Stage 1 (Gateway Core + Web Studio):** Build `mcrcore_server.py` (SQLite trace/proposal/rollback DB, Groq budget guard, 5 specialized adapters & agent workers) + dual-view Web UI (`/mcrcore/` behind Apache Gateway + Gateway Card) — test live on your real data!
- **Stage 2 (Flutter Mobile Companion):** Native `mcrcore_flutter` APK connecting to the exact same `/mcrcore/` Gateway API (1-scan Connect Hub QR) for Daily Driver approvals, Calendar, Wishlist, Spending Reality & Traces on your phone.
