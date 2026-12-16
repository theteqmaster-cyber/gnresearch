# Full Hard-Drive Project Audit — Mphathisi Ndlovu (Updated CV Master Ledger)

> **Audit Scope & Date:** Compiled `2026-11-18` across ALL mounted drives & system locations (`/home/mphatic`, `/home/mphatic/Desktop`, `/home/mphatic/Desktop/old 1`, `/home/mphatic/Desktop/gnresearch`, `/home/mphatic/Documents`, `/home/mphatic/Downloads`, `/home/mphatic/Projects`, `/home/mphatic/StudyVault`, `/var/www/html`, `/opt/c3`, `/mnt/ssd_e`).
> **Audit Rule:** *No project too small, no project left behind.* Every `% Completion`, timeline (`git log` + filesystem `mtime`), and capability below is verified directly from inspected source files, SQLite databases, binaries, and git history. Duplicate forks/archives are cross-linked cleanly to their live canonical successor so your CV stays sharp and non-repetitive.

---

## Executive Snapshot for Your CV

- **Previous CV Baseline (`/home/mphatic/Desktop/old 1/old 1 downloads/Mphathisi_Ndlovu_CV-2.pdf`, `2026-06-24`):** Listed only **5** projects (`Returni`, `MStudio`, `MShare`, `Notak2`, `LiveScript`). Note that `MStudio` on disk is an empty 1-line concept repo — while since May–Nov 2026 you built **60+ substantive software, AI/ML, embedded robotics, Linux kernel/network, and hackathon deliverables**!
- **Top CV-Worthy Flagship Projects (Highest Technical Depth & Live Impact):**
  1. **`eyeC` (BancABC 2026 Hackathon — NUST Final Top 10)** — DuckDB 3-grain deduplication, chronological LightGBM (`0.9788` AUC, `0.0453` Brier), TreeSHAP, FastAPI cockpit (`98%`).
  2. **`Zwanane` OS & P2P Offline Mesh** — `45,288` LOC Flutter + `31`-table SQLite WAL (`9,699` sync events) + UDP/HTTP cluster sync & OTA APK/tarball distribution (`95%`).
  3. **`Mphathisi LAN Gateway, Telemetry, Stealth Auth & mDNS Helper`** (`/var/www/html`) — Live Apache/PHP/Python infrastructure, UDP `5353` Android unicast mDNS responder, `ci_network_monitor.py` packet/spike daemon (`4,033` rows), and `morning_press.py` RSS+Groq broadsheet (`95%`).
  4. **`MFlix`, `MShare`, `MSpot`, `iLearn` + Compiled Native Flutter APKs + `mRead` RAG + `MKVM`** — Complete multi-app LAN & mobile ecosystem (`4,314` indexed tracks, `6,859` RAG chunks across `861` docs, encrypted `X25519`/`ChaCha20-Poly1305`/`/dev/uinput` LAN KVM) (`90%–95%`).
  5. **`Egrocca / ShopDroid` (ROS 2 Jazzy + Gazebo Harmonic + XOD/Arduino + Node-RED)** — Full digital twin & autonomous rural delivery rover stack (`78%`).
  6. **`TracePunch` Sentinel v4 + YOLOv8 ONNX + `Egrossa1` AVR Disassembly** — Physical Raspberry Pi 4 9-LED/OpenCV/SIM7600 farm provenance hardware + ATmega328P ROM dump/disassembly & `/cmd_vel` bridge (`78%–85%`).
  7. **`PRUTUS` V3 + `RETURNi` + `ZIMKNOWS` + `UniRoom`** — High-impact fintech, SME credit scoring (`0–1000` 5 Cs), V2X mobility/newsroom verification, and Meta WhatsApp AI bot architectures (`82%–92%`).
- **Verified Certification Found:** AWS Training & Certification — *Responsible Artificial Intelligence Practices* (`certificate.pdf`, `2026-06-19`).

---

## Tier 1: Flagship Full-Stack, AI/ML & Offline Ecosystem Platforms

### 1. `eyeC` — Evidence-Aware Customer Inactivity & Policy-Gated Cross-Sell Engine
- **Location:** `/home/mphatic/Desktop/gnresearch/eyeC` (tutorial mirror at `gnresearch/toutorial`, dataset/role decks in `Downloads/`)
- **Problem:** Retail banks lose customers before the 365-day dormancy cliff, while raw transaction exports suffer `13.53×` balance duplication, `SERVICE FEE` debits masking silence, Excel `2^20 − 1` row-cap leakage, and un-gated models pitching credit to `Restricted`/Pending-KYC clients.
- **Solution:** Built a 100% offline banking intelligence pipeline: 3-grain DuckDB deduplication (`1,048,575` rows $\to$ `98,475` accounts $\to$ `50,000` customers), PII masking, chronological point-in-time evaluation (`T1=2026-05-03` $\to$ `T2=2026-08-02`, `n=42,207`), isotonic-calibrated LightGBM + TreeSHAP, deterministic `Heal → Retain → Expand` policy firewall (`0%` unsafe credit in Gate 1), FastAPI 4-tab Customer 360 cockpit (`renderNativeBars()`), RM action audit logger, and ROI simulator.
- **Tech Stack:** Python 3, DuckDB, PyArrow/Parquet, Pandas, scikit-learn, LightGBM, SHAP, FastAPI, Uvicorn, Vanilla HTML5/CSS3/JS.
- **Impact:** Selected for **NUST Final Top 10** (BancABC 2026 Hackathon); `9/9` automated checks pass (`verify_demo.py`); `ROC-AUC = 0.9788` vs `0.9639` recency, `Brier = 0.0453` (`6.97×` lower error), `37,500` Gate 1 Heal blocks verified.
- **Timeline:** `2026-11-06` – `2026-11-18` (mtime; active work through Stage 2 prep).
- **Completion:** **98%**

### 2. `Zwanane` OS & P2P Offline Knowledge/Finance/Ops Mesh
- **Location:** `/home/mphatic/zwanane` (Flutter client) + `/home/mphatic/Zwanane` (live runtime vault & OTA releases); Docs `Documents/Zwanane.pptx`
- **Lineage:** Absorbed standalone `/home/mphatic/Desktop/federal reserve` (+ `/home/mphatic/FederalReserve`) and `Projects/print_shop` (`Qprint`).
- **Problem:** Students/creators need an offline, zero-cloud productivity OS spanning coursework, files, printing shop ops, personal finance, and direct file sharing synchronized cleanly across Android and Linux devices over local Wi-Fi.
- **Solution:** `45,288` LOC Flutter client (`v1.1.4+11`) backed by a 31-table SQLite WAL vault (`zwanane.db` `19.3 MB`), SHA-256 blob deduplication, UDP discovery (`41820`) + embedded HTTP sync/OTA server (`41821`). Modules include `OkumScreen`, `NotakScreen` Markdown editor, `UlwaziScreen` library + Share Sheet auto-tagger, `FocusyScreen` Groq assistant, `LinkerBot` offline SQLite bot, `FrService` (Federal Reserve ledger + inflows + smart groceries), `PrintCraft` dual-currency shop CRM, `MShare` LAN radar, `MReceipt`, `FaithWord`, `Morning Press`, and 3 offline arcade games.
- **Tech Stack:** Flutter/Dart `^3.12.0`, SQLite WAL (`sqflite_common_ffi`), UDP multicast + embedded `HttpServer`, SHA-256 content addressing, Groq REST API, Linux GTK & Android APK builds.
- **Impact:** **Live daily production system**: `9,699` `sync_events`, `196` tasks, `168` study logs, `145` SHA-256 library blobs, `91` transfers, self-hosted `67.4 MB` Android APK & `13.2 MB` Linux tarball OTA updates, and `20` test files.
- **Timeline:** `2026-09-19` (`017d254` git commit) – `2026-11-18` (active live DB/runtime).
- **Completion:** **95%**

### 3. `GNResearch` — Linux Desktop Research Hub & Atrey Agent Cockpit
- **Location:** `/home/mphatic/Desktop/gnresearch` (root Flutter project)
- **Problem:** Distraction-free Linux workspace combining long-form document drafting, task search up to 10k entries, session logging, drag-and-drop file vaults, and a structured 4-goal AI research assistant ("Atrey", succeeding *notak* and *okum*).
- **Solution:** Flutter Linux app (`home_launch_room`, `focus_room`, `library_room`, `gallery_room`) backed by SQLite + FTS5 (`tasks_fts`, `session_logs`, `atrey_runs`), filesystem vault (`gnresearch_vault/`), desktop drag-and-drop (`desktop_drop`), and Groq client (`qwen/qwen3.8-27b`) with Dig Deeper & Pin to Document controls plus unit tests.
- **Tech Stack:** Flutter/Dart `^3.12.0`, Linux GTK, SQLite3 FTS5, `desktop_drop`, `http`, `uuid`.
- **Impact:** Populated SQLite vault (`6` tasks, `3` session logs, `7` Atrey runs); builds on demand via `run.sh` (uncommitted to git; UI `LibraryRoom` limits fetch to 100 rows and current test run captured fallback stub).
- **Timeline:** Git `2026-10-08` (`67699a6`) – `2026-10-10` (mtimes).
- **Completion:** **80%**

### 4. LAN Gateway Cockpit, Stealth Guard, Traffic Monitor & Unicast mDNS Engine
- **Location:** `/var/www/html` root (`index.php`, `ci_guard.php`, `ci_network_monitor.py`, `mdns_unicast_helper.py`, `connect_api.php`, `morning_press.py`, `mobile_cloud_guard.php`, `ci.php`, `.htaccess`, `trap.php`, `ci.sqlite`); Archived snapshot: `/home/mphatic/Desktop/legacy gateway` (formerly planned in `Documents/gateway revamp`)
- **Problem:** Hosting personal apps securely over both LAN and Cloudflare Tunnel while diagnosing Android 13/14+ unicast mDNS discovery failures (`Galaxy A17`), monitoring rogue LAN bandwidth spikes, and keeping scanners locked out behind a convincing portfolio decoy.
- **Solution:** Server-side decoy session firewall (`ci_guard.php` rendering a fake HTTP 401 portfolio unless unlocked via `?qpass=` HMAC QR or secret trigger), scanner honeypot (`trap.php`), real-time 1s traffic monitor (`ci_network_monitor.py` PID 1213), UDP `5353` IPv4-forcing mDNS responder + 8s ARP warmer (`mdns_unicast_helper.py` PID 1422), offline QR code generator (`connect_api.php`), LAN-vs-tunnel guard (`mobile_cloud_guard.php`), and 4-slot RSS + Groq daily AI broadsheet (`morning_press.py`).
- **Tech Stack:** PHP 8, Python 3 (raw UDP sockets, `ss`, `qrcode`, RSS/curl), SQLite WAL (`ci.sqlite`), Apache `.htaccess`, systemd, Cloudflare Tunnel (`notak.mphathisi.com`).
- **Impact:** **Live 24/7 production gateway**: `ci.sqlite` actively logging **`4,033` `network_spikes`** and `52` tracked devices right up to `Nov 18`; fixes mobile LAN discovery reliably across AP/Android Wi-Fi power-save modes.
- **Timeline:** `2026-06-10` – `2026-11-18` (live production).
- **Completion:** **95%**

### 5. `MFlix` Ecosystem (`mflix` Server + `mflix_flutter` Android APK + Desktop)
- **Location:** `/var/www/html/mflix` & `/var/www/html/mflix_flutter` (Legacies: `/home/mphatic/Desktop/old 1/mflix`, `legacy gateway/mflix`, `Desktop/mflix2`)
- **Problem:** Zero-transcode local network cinema/anime library stored across a secondary SSD (`/mnt/ssd_e/mflix`), requiring manual import approval, playability checks, multi-device watch progress, and native mobile playback.
- **Solution:** PHP + SQLite REST server (`107 KB` `api.php`, HTTP Range `stream.php`, subtitles, thumbnail cache), `ssd_crawler.py` (`ffprobe` indexer), `udp_beacon.py` (`45456`, PID 1426), and compiled `3,239` LOC Flutter Android companion (`mflix.apk` `51 MB`) with LAN/Cloudflare discovery and offline video download cache.
- **Tech Stack:** PHP 8, Python 3 (`ffprobe`, UDP socket), SQLite WAL, Flutter/Dart (`video_player`, `sqflite`).
- **Impact:** **Live production**: `214` watch progress records, `117` queued imports, `3` paired mobile devices, compiled APK deployed; earlier standalone Flutter Linux desktop client (`old 1/mflix`, `1,919` LOC) also built.
- **Timeline:** `2026-04-27` – `2026-11-18` (latest APK `Nov 17`).
- **Completion:** **95%** (Backend/Web), **92%** (Flutter APK), **85%** (archived Desktop client).

### 6. `MShare` Ecosystem (`mshare` Server + `mshare_flutter` Android APK + Desktop)
- **Location:** `/var/www/html/mshare` & `/var/www/html/mshare_flutter` (Legacies: `legacy gateway/mshare`, `Desktop/old 1/mshare-`)
- **Problem:** Zero-internet room-based file transfers across laptops and phones over local Wi-Fi without cloud storage limits.
- **Solution:** PHP API with `flock`-safe JSON datastore (`db.json`), chunked multi-file uploads (`upload_chunk.php`), Helifar zero-CDN dark UI (`index.php`), UDP beacon (`45457`, PID 1428), mobile pairing tokens, and `2,600` LOC Flutter client (`mshare.apk` `51 MB`).
- **Tech Stack:** PHP 8, Python 3, Vanilla JS, Flutter/Dart (`file_picker`, `open_filex`, `crypto`).
- **Impact:** **Live production**: `20` active rooms cleanly managing transfers between PC and Galaxy A17 through `Nov 18`.
- **Timeline:** `2026-04-02` (`7` git commits) – `2026-11-18`.
- **Completion:** **95%** (Server), **90%** (Flutter APK).

### 7. `MSpot`, `mspot_flutter` & `MPlayer` (Self-Hosted Music + 3D Ocean + Native Clients)
- **Location:** `/var/www/html/mspot`, `/var/www/html/mspot_flutter`, `/home/mphatic/Desktop/legacy gateway/mplayer` (Legacy: `Desktop/old 1/mspot`; Empty scaffold: `Projects/mplayer`)
- **Problem:** Aggregate `4,000+` local MP3/AAC/OPUS tracks across SSD, Downloads, `~/Music`, and ETS2 radio folders into unified browser, Android offline-cached, and native Linux desktop players.
- **Solution:**
  - `mspot` PHP/Alpine.js server (`db.php`, ID3v2/MP4 cover art extractor `art.php`, HTTP Range streaming, `udp_beacon.py` `45454` PID 1429). Early `old 1/mspot` also built a Three.js pirate ship Zen ocean player (`ocean_3d.js`).
  - `mspot_flutter` (`2,758` LOC Dart, `mspot.apk` `50 MB`): rolling smart cache vs pinned offline downloads, bidirectional favorite/play-count sync.
  - `mplayer` (`1,500+` LOC Python): GTK4 + Libadwaita + GStreamer native Linux desktop client (`~/.local/share/mplayer/library.db`).
- **Tech Stack:** PHP 8, Alpine.js, SQLite WAL, Python 3 (`GTK4`, `Libadwaita`, `GStreamer 1.0`, UDP), Three.js (v1), Flutter/Dart.
- **Impact:** **Live production**: **`4,314` indexed tracks** in `mspot.db`, `4` paired mobile devices, **`3,621` songs** indexed in desktop `MPlayer`.
- **Timeline:** `2026-05-25` – `2026-11-18` (latest APK `Nov 18`).
- **Completion:** **95%** (`mspot`), **92%** (`mspot_flutter`), **90%** (`MPlayer` desktop).

### 8. Unified Academic Study Suite (`reader`, `ilearn_flutter`, `mread`, `nserver`, `qlibrary`)
- **Location:** `/var/www/html/{reader,ilearn_flutter,mread,nserver,qlibrary}` (Legacies: `Desktop/old 1/{notak,nserver,qlibrary}`, `legacy gateway/nserver`)
- **Problem:** Consolidate dispersed university materials (`~/StudyVault` NoTak `689` files + `~/Zwanane` `145` blobs), enable offline mobile access, support distraction-free EPUB/PDF reading, and deliver strictly grounded RAG Q&A/quizzing without hallucinating.
- **Solution:**
  - **`reader` + `ilearn_flutter` (`ilearn.apk` `51 MB`):** Read-only unification bridge (`bridge_core.php` canonicalizing courses & SHA-256 deduplicating files) + UDP `45455` beacon + `2,781` LOC Flutter reader app.
  - **`mread` (Cannai mRead):** Python `577`-LOC chunker indexing **46 courses / 861 docs / 6,859 chunks** into BM25-scored JSON + SSE streaming Groq RAG tutor + 5-question grounded quiz generator & SQLite history (`mread.db`).
  - **`nserver`:** Read/write web portal to `StudyVault/.metadata/library.db` with FTS5 full-text search & WYSIWYG Meditor.
  - **`qlibrary`:** Rewritten Nov 18 EPUB/PDF night reader (`extract_book.py`, `2,818`-line sanctuary UI).
  - *Ancestors (`old 1/notak`):* Original PySide6 Qt6 desktop app (`legacy1`) + Oct 30 Flutter Linux app (`1,820` LOC) with pirate canvas animation.
- **Tech Stack:** PHP 8 (SSE), Python 3 (indexer, EPUB/PDF parser, PySide6 in v1), SQLite WAL + FTS5, Groq API (`qwen/qwen3.8-27b`, `gpt-oss-120b`), Flutter/Dart.
- **Impact:** Powers live cross-device university study across **`861` documents (`6,859` searchable chunks)** and `3` paired devices with zero cloud vendor lock-in.
- **Timeline:** `2026-04-27` – `2026-11-18`.
- **Completion:** **90%–95%** across all live components.

### 9. `Okum` Desktop Assistant & `Okum2` Multi-Agent Workbench
- **Location:** `/home/mphatic/Desktop/okum` (symlinked at `/var/www/html/okum` & `legacy gateway/okum`); Spin-off `/home/mphatic/Desktop/legacy gateway/okum2`
- **Problem:** Always-on personal workstation assistant unifying translucent screen overlay notes/whiteboard, local music, Groq chat, passive X11 window activity tracking, and offline voice reactions.
- **Solution:**
  - `okum`: PyQt6 desktop suite featuring animated `FloatingOrb` (`orb_widget.py` `755` LOC), fullscreen transparent `OkumBoardCanvas` whiteboard, SQLite + Markdown `~/Documents/OkumNotes` sync (`okum.db` with 125 notes), 4,440-track music service, `edge-tts` phrase cache, Vosk STT + `voice_benchmark_server.py`, X11 daemon (`ilearn_daemon.py` **actively running PID 3045**), plus PIN-gated PHP web reader.
  - `okum2`: Early Sep 7 browser multi-agent experiment (`5,984` LOC PHP/JS/CSS) with `PrivacyGuard`, `OrchestratorAgent`, `edge-tts`, and FTS5 indexing (`3,760` files across `77` projects).
- **Tech Stack:** Python 3.12, PyQt6 (`QtMultimedia`, `QtSvg`), X11/ctypes, Vosk, `sounddevice`, `mutagen`, `edge-tts`, PHP 8, SQLite WAL + FTS5, Groq API.
- **Impact:** **Live daemon in active daily use**: **`43,384` `ilearn_activities` telemetry rows** logged; honest gap: Vosk offline mic benchmark captured `"(Silence heard)"` in Oct 29 tuning runs.
- **Timeline:** `2026-08-17` – `2026-11-13` (git `12` commits; daemon live today).
- **Completion:** **92%** (`Okum` desktop + web), **70%** (`Okum2` spin-off).

### 10. `Mphathisias` (Tri-Agent Media & MSpot Harvester + Mascot Server)
- **Location:** `/home/mphatic/Desktop/mphathisias`
- **Problem:** Replace unreliable torrent scrapers with an autonomous multi-agent assistant that resolves natural-language anime/music titles (including Japanese Romaji), fetches direct MP4/MP3 streams, voices replies (`mpchan`), and tracks latency/accuracy telemetry.
- **Solution:** Multi-agent PHP CLI server (`mphathisias.service` `:9292`, Docker/Render ready): `OrchestratorAgent` $\to$ `ExecutorAgent` $\to$ `EvaluatorAgent` with mandatory human confirmation gate, `MusicCoordinator` + `MusicResolver` (Deezer/iTunes/SoundCloud/MP3Juice/yt-dlp) with byte-range streaming, `edge-tts` (`ja-JP-NanamiNeural`) voice synthesis, Supabase Postgres + local SQLite WAL auto-fallback, and telemetry dashboard (`analytics.php`).
- **Tech Stack:** PHP 8.3 (`PHP_CLI_SERVER_WORKERS=4`), Supabase Postgres + SQLite WAL, Groq (`qwen/qwen3.8-27b`), `edge-tts`, `curl`, systemd, Vanilla JS.
- **Impact:** **Heavily verified live use up to `2026-11-18 17:52`**: SQLite stores **`28` anime runs (`166` agent msgs)**, **`51` music runs (`283` msgs)**, **`133` telemetry events**, **`51` cached MP3s**, and **`54` cached voice clips**. Needs git commit cleanup for uncommitted MSpot/telemetry additions.
- **Timeline:** `2026-09-03` (`5` commits) – `2026-11-18 17:52` (live DB).
- **Completion:** **92%**

### 11. `PRUTUS` V1 → V3 (SME Offline Ledger, 5 Cs TradeScore & IFRS Statements)
- **Location:** `/home/mphatic/Desktop/prutus` (Phase 1 archive: `old 1/prutus`; Business/PRD specs in `Downloads/`, `StudyVault/dev research/`, `OkumNotes/`)
- **Problem:** Informal Zimbabwean merchants lack auditable cashbooks, IFRS statements, or bank credibility to unlock working capital, while multi-currency USD/ZiG inflation distorts simple sales sums.
- **Solution:** Evolved from a 3-tap Dexie/IndexedDB POS PWA (May 2026) into a 4-portal RBAC Financial OS (Merchant, CBZ Bank Underwriter, Ministry/DFI with live `open.er-api.com` FX & `14.5%` ZIMRA visibility, Admin anti-fraud >85% round-number detector), **`0–1000` 5 Cs TradeScoreEngine**, **Dual-Currency 4-Statement Generator** (P&L, Balance Sheet, Cash Flow, Equity at `13.5` ZiG/USD), deterministic **VEST AI** heuristics, Firebase Auth, Supabase sync, and PHP 8 PDO SQLite backend.
- **Tech Stack:** Vite 5, Vanilla ES6 JS, Dexie.js (IndexedDB), Firebase Auth, Supabase REST/PostgreSQL, PHP 8 + PDO SQLite, Chart.js, Vercel.
- **Impact:** Compiled `dist/` bundle + full CBZ competition & ministerial business plan package (`25`-slide deck + PRD); production cloud sync requires live Supabase env vars and PHP fallback statement class retains sample baseline when DB is empty.
- **Timeline:** `2026-05-05` – `2026-10-30` (8 git commits across Phase 1 & V3).
- **Completion:** **82%**

### 12. `RETURNi` (SME BackPay Loyalty, QR/WhatsApp Loop & Offline POS PWA)
- **Location:** `/home/mphatic/Desktop/Returni` (Pitch deck & v4 revamp notes: `StudyVault/zitf hackathon/`)
- **Problem:** Informal/SME retailers struggle with customer retention amid cash opacity, load shedding, and flaky 2G/3G connectivity.
- **Solution:** Next.js 14 TypeScript Workbox PWA with Dexie (`ReturniOfflineV2`) offline sync, full 4-role architecture (`/merchant/*`, `/agent/*`, `/trader/*`, `/admin/*`), USD/ZAR/ZiG cashback BackPay QR + WhatsApp receipt claims (`/bp/[token]`), Vest AI Advisor (`gemini-3-flash-preview`), Supabase schema + 7 migrations, and JWT (`jose`) cookies. *Known stubs:* `wallet/transfer` mocks ZB/SmileCash (`PIN '1910'`, `ZB-MOCK-*`), RLS is MVP-open, and no unit tests exist.
- **Tech Stack:** Next.js 14.2 (App Router, TypeScript), React 18, Tailwind CSS, Workbox PWA, Dexie, Supabase PostgreSQL, Gemini API, `qrcode.react`.
- **Impact:** Complete `81`-file Next.js application (`73` routes built cleanly in `build_output.txt`) + ZITF pitch deck (pitch event slot later cancelled in Apr 12 notes).
- **Timeline:** `2026-03-09` – `2026-04-24` (`28` git commits; ZITF docs `Apr 6–16`).
- **Completion:** **82%**

---

## Tier 2: Hackathons, Marketplaces, SaaS & Games

### 13. `ZIMKNOWS` + `slidedeckzimknows` + `teqmaster` ZMC Pivot (V2X Mobility & Trilingual Newsroom)
- **Location:** `/home/mphatic/Desktop/zimknows` + `/home/mphatic/Desktop/slidedeckzimknows` + `/home/mphatic/Desktop/teqmaster` (`mphathisi.com`)
- **Problem:** ZMC–NUST Media Innovation Hackathon 2026 Track 6 (*Mobility & Road Safety*): rural blackspot bus crashes go unreported or face tout sabotage/false alarms before journalists can verify alerts in ChiShona, IsiNdebele, and English.
- **Solution:** Team M.P.A.S Next.js 15 TypeScript MVP featuring 4 live demo views (`/report` WhatsApp/`*789#` USSD simulator + `$3.50` Bus QR, `/newsroom` journalist workbench with PII regex scrubber, SHA-256 chain & manual redaction brush, `/alerts` low-bandwidth bulletin, `/analytics` unit-economics scaler), Haversine velocity anti-tout credibility scoring (`credibility-math.ts`), deterministic trilingual geo-RAG triage, custom HTML5 Canvas V2X mesh pitch deck (`slidedeckzimknows`), and `mphathisi.com` landing hub (`teqmaster`).
- **Tech Stack:** Next.js 15.2, React 19, TypeScript 5.7, Tailwind CSS 3.4, Leaflet, Node `crypto`, Canvas 2D, Vanilla HTML/CSS/JS, Vercel.
- **Impact:** End-to-end working hackathon demo with `/tmp` persistence (WhatsApp/USSD/LLM external calls simulated/templated locally; `teqmaster` older `projects/skills.html` pages still reflect pre-pivot portfolio).
- **Timeline:** `2026-10-26` – `2026-11-06` (`zimknows` 7 commits + `slidedeckzimknows` 5 commits + `teqmaster` ZMC pivot).
- **Completion:** **92%** (Interactive Hackathon MVP), **100%** (Slide Deck), **85%** (`teqmaster` hub).

### 14. `Vunotho` Ecosystem (PHP Web + `vunotho_mobile` APK + Vite v1)
- **Location:** `/home/mphatic/Desktop/vunotho` (compiled APK also in `Downloads/vunotho-mobile.apk`)
- **Problem:** Enactus International Competition agritech blueprint combating smallholder post-harvest waste, middleman exploitation, and fragmented rural transport.
- **Solution:** Multi-generation platform: Gen-1 Vite/TS SPA (`vunotho old lib/`), Gen-2 PHP 8 PWA with IndexedDB sync queue (`js/sync.js`), 12 REST API endpoints, PDO PostgreSQL/MySQL/SQLite fallback, and Gen-3 Flutter app (`vunotho_mobile/`) compiled to an **`82 MB` Android APK**. *Honest gaps:* Flutter auth uses a 600ms local mock delay (`SharedPreferences`) and EcoCash settlement is competition sandboxed.
- **Tech Stack:** PHP 8 (PDO Postgres/MySQL/SQLite), Flutter/Dart (`supabase_flutter`), HTML5/Tailwind/IndexedDB PWA, TypeScript/Vite (v1), Docker.
- **Impact:** Built full competition ecosystem + compiled `82 MB` Android APK across 34 git commits.
- **Timeline:** `2026-08-25` – `2026-09-03` (`34` git commits).
- **Completion:** **85%** (Competition ecosystem), **65%** (Production auth/payments hardening).

### 15. `UniRoom` (Student Accommodation Marketplace & WhatsApp AI Bot)
- **Location:** `/home/mphatic/Desktop/old 1/uniroom` (Architecture/Proposal: `old 1/uniroom_features_proposal.md`, `accommodation_feasibility.html`, `whatsapp_template_guide.md`; Note: `Desktop/uniroom` is an empty root-owned dir)
- **Problem:** Students struggle to verify safe off-campus rooms while landlords rely on unstructured WhatsApp chats rather than trackable bookings and analytics.
- **Solution:** `9,284+` LOC PHP 8 platform ("Channel Integration Architecture"): public listing marketplace & invoices, landlord portal, 17-page admin analytics/funnel dashboard, Meta WhatsApp Cloud API v19.0 webhook with E.164 `263` normalization + stateful `StudentFlow`/`LandlordFlow` + **Roomy AI** (Groq `llama-3.1-8b-instant` NL intent & viewing-date parser), Supabase PostgreSQL, and Cloudflare R2 media uploads.
- **Tech Stack:** PHP 8, Nginx, Docker Compose, Supabase PostgreSQL, Cloudflare R2, Meta WhatsApp Cloud API, Groq API.
- **Impact:** Deeply iterated **`73` git commits** resolving real production bot session loops, Meta template localization, and analytics funnels.
- **Timeline:** `2026-06-13` – `2026-08-05` (`73` git commits).
- **Completion:** **92%**

### 16. `CT MedAid` (P2P Healthcare Bidding — Flutter APK + PHP/PWA)
- **Location:** `/home/mphatic/Desktop/old 1/Cinedrive` (Flutter mobile + Vercel site + 24p specs) & `/home/mphatic/Desktop/ctmedaid` (PHP Web/PWA)
- **Problem:** Unaffordable clinical markups, opaque consultation pricing, unverified practitioners, and zero micro-insurance coverage for informal Zimbabweans ("inDrive for healthcare").
- **Solution:** Built in two coordinated layers: **`6,211` LOC Flutter mobile app** (compiled **`54 MB` APK `ct-medaid-v1.0.0.apk`**) featuring OSM geolocation, patient fee bidding, doctor bid ranking, Groq AI triage + fair pricing + $2 (80% coverage) risk underwriting, Paynow/EcoCash flows, and MDPCZ KYD admin verification; plus a companion PHP 8.2/Composer PWA (`ctmedaid`) bringing patient/doctor bidding & Groq triage to browsers (*web admin portal stubs back to Flutter; distance hardcoded to `2.0 km` on web*).
- **Tech Stack:** Flutter/Dart (`flutter_map`, `geolocator`, `supabase_flutter`), PHP 8.2 (Guzzle), Supabase PostgreSQL + RLS, Groq API, OpenStreetMap, Docker, Vercel.
- **Impact:** Compiled Android APK + full architecture/financial docs (`Chewe Technologies- CT MedAid.pdf`) + web PWA parity MVP.
- **Timeline:** Mobile/origin (`CineDrive` -> `CT MedAid`): `2026-05-31` – `2026-09-14` (`10` commits); Web PWA: `2026-07-12` – `2026-08-04` (`2` commits).
- **Completion:** **90%** (Flutter Mobile + Docs), **70%** (PHP Web PWA).

### 17. `Servu` (Local Youth & SME Gig Marketplace)
- **Location:** `/home/mphatic/Desktop/old 1/servu` (`Desktop/servu` is an empty root-owned dir)
- **Problem:** Lack of structured local service discovery, trust, and live tracking for Zimbabwean youth freelancers and SMEs.
- **Solution:** Rebuilt from an initial Next.js 16 + Firebase PWA into a complete `3,380` LOC Dockerized PHP 8.3 + Apache marketplace featuring CSRF protection, worker live geolocation (`update_location.php`), messaging, gig posting, admin panel, 1-click demo seeding (`seed.php`), and Postgres/MariaDB/SQLite `ServuPDO` compatibility.
- **Tech Stack:** PHP 8.3, Apache, Docker Compose, PostgreSQL / MariaDB / SQLite; Legacy Next.js 16 + Firestore files retained in repo.
- **Impact:** Complete full-stack marketplace + `Servu_Pitch.pptx` + `Servu_Submission.docx` across 20 git commits.
- **Timeline:** `2026-03-02` – `2026-06-18` (`20` git commits).
- **Completion:** **90%**

### 18. `IRC / StudyBee 2.0` (NotebookLM RAG Workspace & Paynow Billing)
- **Location:** `/home/mphatic/Desktop/irc`
- **Problem:** ZIMSEC and university students need cited AI Q&A over PDFs plus structured active-recall techniques (Feynman, IRAC, Blurting, SQ3R, Socratic) integrated with EcoCash/Paynow.
- **Solution:** PHP 8.2/8.3 MVC app with `pdftotext` PDF chunking, Groq Llama 3.3 70B cited chat (`[Page X]`), flashcard/quiz/Feynman/IRAC studio modules, Paynow Zimbabwe SHA512 checkout simulator, `pgvector` Supabase SQL schema, and local JSON fallback store (`firebase_local_store.json`).
- **Tech Stack:** PHP 8.2/8.3-FPM + Nginx, Docker, `poppler-utils` (`pdftotext`), Composer (`guzzle`, `phpdotenv`), PostgreSQL/`pgvector`, Groq API, Paynow API, Vanilla JS/CSS.
- **Impact:** Verified live test data in local store: `3` workspaces, **`93` document chunks**, `7` chat sessions, `2` Feynman evaluations, `3` payment test records.
- **Timeline:** `2026-07-22` – `2026-08-24` (`8` git commits).
- **Completion:** **80%**

### 19. `NoTak3` (Anti-Plagiarism AI Academic Writer) & `NoTak2` (Cloud Express Hub)
- **Location:** `/home/mphatic/Desktop/notak3` & `/home/mphatic/Desktop/old 1/notak2`
- **Problem:** University students need structured AI assistance for paraphrasing, citations, and formatting without unthinking copy-paste plagiarism.
- **Solution:**
  - `notak3`: PHP 8 + PDO MySQL (+ Postgres schema) split workspace featuring live target URL metadata scraping for citations, floating editor toolbar, configurable `copy_cooldown` friction gate blocking instant copy-paste, and a deterministic client-side cliché/variance/lexical AI-score heuristic.
  - `notak2`: Earlier Node.js + Express 4 + EJS + Supabase Postgres + Cloudflare R2 + Pino PWA study hub (`17` git commits, Jun 22–29).
- **Tech Stack:** `notak3`: PHP 8, MySQL/Postgres, Groq (`llama-3.3-70b-versatile`), Vanilla JS/CSS, Docker. `notak2`: Node.js, Express 4, EJS, PostgreSQL, Cloudflare R2, Multer, Workbox PWA.
- **Impact:** Two full-stack multi-user web applications ready for `.env` deployment.
- **Timeline:** `notak2`: `2026-06-22` – `2026-06-29` (`17` commits); `notak3`: `2026-07-07` – `2026-07-08` (`2` commits).
- **Completion:** **88%** (`notak3`), **80%** (`notak2`).

### 20. `AgroSight Zimbabwe (NRite)` — POTRAZ AI4I 2026 Track 2 Dashboard
- **Location:** `/home/mphatic/Desktop/nrite`
- **Problem:** POTRAZ AI for Impact 2026 Track 2 (*Data Experience Design*): turn raw multi-province climate, pest, NDVI, and crop-yield CSV logs into actionable early warnings for AGRITEX planners.
- **Solution:** Zero-backend browser BI dashboard parsing `02_agriculture_climate_market_signals.csv` via PapaParse into 5 KPI cards, 5 Chart.js visualizations, 4 dynamic filters, rule-based risk insights, and paginated tables, plus a `426`-line design specification.
- **Tech Stack:** Static HTML5, CSS3, Vanilla JS, Chart.js 4.4, PapaParse 5.4.
- **Impact:** Complete interactive Track 2 hackathon deliverable (`NRT001`); proposal markdown retains minor portal-ID placeholders.
- **Timeline:** `2026-06-19` – `2026-07-13` (`2` git commits).
- **Completion:** **92%**

### 21. `Script-Splitter (sspliter)` — Cimas Healthathon 3.0 Concept & MVP
- **Location:** `/home/mphatic/Desktop/sspliter` + `/home/mphatic/Desktop/Research Proposal - Script-Splitter.pdf` (`Downloads`, `StudyVault`)
- **Problem:** Zimbabwean medical-aid patients face surprise cash shortfalls and manual pharmacy hunting.
- **Solution:** Built a Team Akagami showcase hub (`sspliter.vercel.app`) with clickable smartphone Patient MVP (`patient_mvp.html`, `935` LOC: prescription upload, 15-min reverse-auction countdown, `$0.00` shortfall voucher), Pharmacy Kanban dashboard (`pharmacy_mvp.html`), print posters, QR assets, and 8-page Research Proposal PDF. *(Pure HTML interactive MVP — zero backend/WebSocket/OCR runtime.)*
- **Tech Stack:** HTML5, CSS3, Vanilla JS, SVG QR, Vercel (spec targets Next.js/Supabase/Flutter).
- **Impact:** Complete competition pitch package + clickable UI prototypes.
- **Timeline:** `2026-07-12` (`3` git commits; proposal PDF `13:58`).
- **Completion:** **95%** (Design/Pitch MVP), **15%** (Backend software).

### 22. `MusinaGas` (LP Gas Ordering, Zones & Dispatch)
- **Location:** `/home/mphatic/Desktop/musinagas` + Spec in `/home/mphatic/StudyVault/musina gass app/`
- **Problem:** Replace chaotic manual WhatsApp LP gas ordering with zone-based ZAR delivery pricing, driver dispatch tracking, and EFT/COD verification in Musina.
- **Solution:** Dockerized PHP 8.2 MVC platform (6 controllers, Leaflet coverage map, Supabase PostgREST client + local `mock_db.json` automatic fallback). Unfinished migration: an unused `FirebaseClient.php` was added in commit 7 without wiring controllers.
- **Tech Stack:** PHP 8.2, Nginx, Docker, Leaflet.js, Supabase REST, Vanilla JS.
- **Impact:** Working customer calculator, driver workflows, and local mock orders (`MG-75572`).
- **Timeline:** `2026-07-17` (spec) – `2026-09-14` (`7` git commits).
- **Completion:** **75%**

### 23. `IPACU` (Phaser 4 Labyrinth Game + Groq Puppet Master + Synth Horror Audio)
- **Location:** `/home/mphatic/Desktop/ipacu`
- **Problem:** Reimagine Pac-Man as an atmospheric 80×60 horror labyrinth with tactical traps/skills, synthesized dynamic dread violin audio, and an AI-driven boss antagonist.
- **Solution:** Phaser 4.2.1 arcade/story game (`GameScene.js` `1,217` LOC: 3 player skills, traps, Undead/Knight/Saint AI, 5-General boss loop, betrayal ending), procedural Web Audio horror synth (`audio.js`), and PHP 8.3 backend (`api/index.php`) validating score rates and proxying Groq Llama 3.3 70B Demon Lord taunts/minion triggers. *Gap:* `MultiplayerManager.js` mocks room codes locally without Firebase SDK integration.
- **Tech Stack:** Phaser 4.2, Vite 8.1, Vanilla JS, Web Audio API, PHP 8.3-FPM + Nginx Docker, Groq API.
- **Impact:** Playable compiled web bundle (`dist/`) across 15 commits.
- **Timeline:** `2026-07-21` – `2026-07-23` (`15` git commits).
- **Completion:** **80%**

### 24. `MightySpeed` (Godot 4.7 Zimbabwe Highway Kombi Simulator)
- **Location:** `/home/mphatic/Desktop/mightyspeed`
- **Problem:** Build a 3D physics driving game modeling a 1650 kg Toyota HiAce Kombi hauling fragile freight across Zimbabwean highways with real geometry potholes, rural growth-point humps, and police roadblocks.
- **Solution:** Built in Godot 4.7 (`VehicleBody3D` RWD physics, 5 auto gears, vertical-jerk cargo damage, infinite procedural 120m highway chunks generating physical 18cm-deep 3D potholes, zigzag roadblock drums, acacia savannas, HUD, and headless `run_sim.gd` check). Uncommitted to git; lacks menus/audio/missions.
- **Tech Stack:** Godot Engine 4.7 (GL Compatibility), GDScript, Godot 3D Physics.
- **Impact:** Playable core 3D driving/hazard prototype built in a focused Oct 12 sprint.
- **Timeline:** `2026-10-12` (`1` init commit + uncommitted Godot scenes `15:52–15:59`).
- **Completion:** **55%**

### 25. `Naruto Senki` Android Modernization & Linux Native Flutter 2D Port
- **Location:** `/home/mphatic/Desktop/gnresearch/naruto senki rea7` (`naruto_mod_project/` & `naruto_senki_pc/`)
- **Problem:** Update a legacy 2014 32-bit Cocos2d-x Android mod APK failing on modern Android screens/SDK rules, AND port its XML/plist sprite assets natively to 64-bit Linux PC via Flutter.
- **Solution:** Track A decompiled with `apktool v3.0.3`, bumped `targetSdkVersion: 31`, enabled aspect/notch/storage flags, stripped adware permissions, and re-signed a **`105.2 MB` modernized APK** via `uber-apk-signer`. Track B built and compiled a native Linux Flutter 2D arena prototype parsing `.plist` sprite atlases and `.xml` movesets (`Naruto`, `Sasuke`, `Choji` 1v1 combat; misses remaining 51 chars, audio, projectiles, and 3v3 lanes).
- **Tech Stack:** Apktool 3.0.3, Smali/Android XML, `uber-apk-signer`, Flutter/Dart (`CustomPainter`, `Ticker`, Linux GTK).
- **Impact:** Verified working `105.2 MB` signed Android APK + compiled Linux executable `naruto_senki_pc`.
- **Timeline:** `2026-10-25`.
- **Completion:** **85%** (Android Mod APK), **50%** (PC Flutter Port).

### 26. `WEEFAS` (Three.js 3D Solar Farm Rover & Pest Yield Simulator)
- **Location:** `/home/mphatic/Desktop/weefas`
- **Problem:** Visualize precision ag-rover sector monitoring (Fall Armyworm, Striga weeds) and short-term yield degradation interactively in 3D.
- **Solution:** Express 5 backend generating an `8×8` synthetic maize grid + rule-based weekly degradation model paired with a React 19 + TypeScript + React Three Fiber (`Three.js`) frontend rendering a custom 3D solar rover over an isometric clickable sector grid. Synthetic RAM data only (`localhost:3001`).
- **Tech Stack:** Node.js, Express 5.2, React 19, TypeScript 6, Vite 8.1, Three.js / React Three Fiber.
- **Impact:** Interactive 3D visualization concept MVP.
- **Timeline:** `2026-06-29` – `2026-06-30` (`2` git commits).
- **Completion:** **70%** (Visual Demo), **20%** (Real Hardware/ML).

---

## Tier 3: Robotics, Embedded Systems, IoT, Hardware RE & Linux Engineering

### 27. `Egrocca / ShopDroid` (ROS 2 Jazzy + Gazebo Harmonic + XOD/Arduino + Node-RED)
- **Location:** `/home/mphatic/Desktop/egrocca` (Origin base: `/home/mphatic/Desktop/group project gazebo` [built copy] & `/home/mphatic/Documents/shopdroid` [clean copy]; SRS in `Documents/ShopDrone.pdf` & `Downloads/E-Grossa_SRS.docx`; empty stub `Desktop/ggazebo ros 2 2`)
- **Problem:** NUST SCS 2214 Group 6 autonomous rural Zimbabwe last-mile delivery system navigating dirt tracks, kopjes, acacia trees, storms, battery constraints, and OTP-secured cargo delivery.
- **Solution:** Complete **ROS 2 Jazzy + Gazebo Harmonic** simulation (`rural_zimbabwe.sdf` + `shopdroid` 4WD SDF + 7 Python `rclpy` nodes: `ground_controller`, `flight_controller`, `obstacle_monitor`, `battery_monitor` 25% RTH failsafe, `cargo_lock` 4-digit OTP `'4921'` with 3-strike lock, telemetry, mission runner) + `run_demo_cli.py` + 4 tests (`test_prototype.py`) + **`xod/`** visual differential steering/E-stop firmware & Arduino `.ino` + **`nodered/`** telemetry failsafe dashboard + draw.io wiring/patent blueprints + `987`-para draft report. *(Subsystems run independently in simulation/web rather than wired end-to-end across serial/MQTT yet.)*
- **Tech Stack:** ROS 2 Jazzy (`rclpy`), Gazebo Harmonic, SDF 1.9, Python 3.12, Docker, XOD IDE, Arduino C++, Node-RED Dashboard, HTML/JS, draw.io.
- **Impact:** Clean `colcon build --symlink-install` (`rc=0`), verified standalone CLI/tests, patent design, and comprehensive engineering SRS/draft docs.
- **Timeline:** `2026-10-15` (`shopdroid` 2 commits) – `2026-11-13` (`egrocca` 22 commits + report draft).
- **Completion:** **78%**

### 28. `TracePunch` Sentinel v4 + YOLOv8 ONNX Agricultural Provenance Hardware
- **Location:** `/home/mphatic/Desktop/tracepunch` + Blueprint/SVG/Decks (`StudyVault/texpo hackathon`, `ull ulwazi...`, `/home/mphatic/tracepunch.svg`, `Downloads/`)
- **Problem:** Texpo SteamON 2026 (*MOVE! FARM TO MARKET*): enable rural smallholders (Temba Moyo) to capture tamper-evident GLOBALG.A.P. farm input/irrigation/presence logs without continuous video wasting SD cards/data.
- **Solution:** Built 4 iterations culminating in **Sentinel v4 (`tracepunchtest4/app.py`, `2,174` LOC)** on Raspberry Pi 4: 9-LED GPIO/PWM indicators, `Picamera2` / V4L2 + 160×90 OpenCV motion detection (<0.5% CPU), soil moisture GPIO 4 probe, SIM7600 USB GPS AT/NMEA polling, zero-lag HTTP MJPEG server (`:5000`), and JSON event audit log (`farm_events.json`), alongside teammate YOLOv8 **ONNX (`best.onnx`, `11 MB`)** `detect.py` classifier (`fertiliser_bag`, `pesticide_container`, `sprayer`) + QR `scan.py` + `records.py`. *Remaining integration gaps:* `tracepunch_hook.py` missing between `app.py` and `v4 fab ai`, `pyserial` missing for SIM7600, and cloud batch sync unimplemented.
- **Tech Stack:** Python 3, Tkinter, `gpiozero` / `lgpio`, `Picamera2`, OpenCV, NumPy, YOLOv8 ONNX, MJPEG HTTP server, SIM7600 Serial, Raspberry Pi 4.
- **Impact:** Verified real hardware runs: `5` logged farm events on `Oct 7` + **`202` labeled camera captures (`56 MB` in `evidence/` & `evidence.csv` `0.46–0.97` confidences)**.
- **Timeline:** `2026-04-08` (initial TEXPO notes) & `2026-09-24` – `2026-10-08` (hardware/software sprint).
- **Completion:** **78%**

### 29. `Grosa Droid` (Bench Obstacle-Avoiding Delivery Rover + Local Web Dispatch)
- **Location:** `/home/mphatic/Desktop/grosa droid`
- **Problem:** Physical corridor delivery rover using dual ultrasonic sensors to avoid front/rear collisions plus a browser store trigger.
- **Solution:** ATmega328P + L298N H-bridge firmware (`delivery_rover.ino` + `motor_test.ino`, compiled to `.hex` binaries) with 2-ping glitch filtering, 50° probe sweep, 360° 6-step escape scan, and rear reverse-clearance check (`>15cm`), paired with a `:5000` Python store UI (`server.py`) that pulses Arduino DTR reset over `/dev/ttyACM0` to launch a timed mission (telemetry UI timer-simulated).
- **Tech Stack:** Arduino C++ (`AVR ATmega328P`), `L298N`, `HC-SR04`, Python 3 (`http.server`, `stty`), HTML/JS, Web Audio API.
- **Impact:** Compiled `.hex` firmware binaries (`delivery_rover.hex` `22.8 KB`) & verified Python dispatch runtime.
- **Timeline:** `2026-11-06` – `2026-11-13` (server runtime `.pyc`).
- **Completion:** **75%**

### 30. `Egrossa1` (Arduino Flash ROM Reverse-Engineering, Reconstructed Firmware & ROS 2 Bridge)
- **Location:** `/home/mphatic/Desktop/gnresearch/egrossa1`
- **Problem:** Interface, flash, and reverse-engineer a pre-programmed ATmega328P rover using a non-standard `FIREPHX USB SER` (`0843:5740`) bridge without DTR auto-reset, and connect it to ROS 2 `/cmd_vel`.
- **Solution:** Built `inspect_droid.py` (`avrdude` ROM extraction), dumped real 32 KB `firmware_dump.hex`/`.bin`, generated `16,117`-line `disassembly.asm` (`684 KB`), reconstructed original dual-ultrasonic + dual-IR sketch (`reconstructed_droid_original.ino`), wrote new serial/watchdog motor firmware (`motor_controller_uno.ino`, `249` LOC), keyboard teleop, ROS 2 `rclpy` `/cmd_vel` differential bridge, and `arduino-cli` flasher. *(Udev rule script created, not currently installed in `/etc`.)*
- **Tech Stack:** AVR Assembly / Arduino C++, Python 3 (`pyserial`), ROS 2 Jazzy (`rclpy`), `avrdude`, `arduino-cli`, Bash/udev.
- **Impact:** Verified physical USB probe, full ROM dump, 16k-line disassembly, and clean source reconstruction.
- **Timeline:** `2026-11-04` – `2026-11-05` (dir touched `Nov 13`).
- **Completion:** **85%**

### 31. `MKVM` (Zero-Internet Encrypted LAN KVM & Screen PiP Streamer)
- **Location:** `/var/www/html/mkvm`
- **Problem:** Replace legacy Barrier KVM with an authenticated, encrypted Linux-to-Linux mouse/keyboard/clipboard + low-latency screen preview tool across X11, Wayland, TTY, and lock screens.
- **Solution:** `2,491` LOC Python suite: `X25519` ECDH + `Ed25519` key pinning + 6-digit `HMAC` pairing + `ChaCha20-Poly1305` AEAD (`crypto_net.py`), encrypted TCP (`47891`) + anti-replay UDP (`47892`) + MJPEG/VAAPI video (`47893`), kernel `/dev/uinput` input injection (`input_inject.py` with `XTEST` fallback), PyQt6 controller HUD (`680` LOC), and tarball installer `mkvm.tar.gz`.
- **Tech Stack:** Python 3, PyQt6, `cryptography` (`X25519`/`Ed25519`/`ChaCha20Poly1305`), Linux `/dev/uinput`, `python-xlib`, `ffmpeg` VAAPI/MJPEG.
- **Impact:** Complete self-contained deployment archive hosted directly via gateway (`install_receiver.sh`).
- **Timeline:** `2026-11-14` – `2026-11-15`.
- **Completion:** **95%**

### 32. `EK` / Node-RED Hardware Task 7 IoT Dashboard
- **Location:** `/home/mphatic/.node-red/flows.json` (plus `/home/mphatic/Desktop/ek/`)
- **Problem:** Coursework IoT dashboard reading Arduino USB serial JSON (`Temp`, `Door`) and firing live visual alerts above `12°C` or `Door == OPEN`.
- **Solution:** `398`-line Node-RED FlowFuse Dashboard 2.0 flow with `/dev/ttyACM0` serial input (`9600` baud, disabled offline), 4 inject simulation test cases, JS parser, gauge (`0–30°C`), door status, and conditional red/green Vue alert indicator.
- **Tech Stack:** Node-RED, `@flowfuse/node-red-dashboard`, `node-red-node-serialport`, JavaScript/Vue.
- **Impact:** Verified live local screenshots running `127.0.0.1:1880` across boundary/normal/fault inject tests.
- **Timeline:** `2026-11-05`.
- **Completion:** **90%** (`~/.node-red`), **70%** (`Desktop/ek` backup + screenshots).

### 33. `RasSim` (Browser Raspberry Pi 5 / RP2040 Circuit Emulator & SHA-256 Chain Demo)
- **Location:** `/home/mphatic/Desktop/rassim`
- **Problem:** Demonstrate TracePunch GPIO wiring and tamper-evident provenance chains cleanly in any browser without physical boards connected.
- **Solution:** Pure ES6 interactive simulator (`index.html`, `891`-LOC `app.js`) toggling **Raspberry Pi Pico** & **Raspberry Pi 5** 40-pin headers wired via SVG Bezier jumpers to a 30-column breadboard, LEDs, resistors, Web Audio piezo buzzer, basic regex Python loop runner, plus real Web Crypto API (`crypto.subtle`) **SHA-256** block-chain provenance & tamper detector.
- **Tech Stack:** HTML5, CSS3, Vanilla ES6 JS, SVG, Web Crypto API, Web Audio API.
- **Impact:** Interactive hackathon demo tool (custom line interpreter covers basic `GPIO`/`Pin`/`sleep` loops only).
- **Timeline:** `2026-10-05` (`1` commit).
- **Completion:** **85%** (Hackathon UI Demo), **45%** (General Circuit Emulator).

### 34. `iLocate` (ZTE MiFi LTE RSRP + Wi-Fi Signal Radar & Spot Leaderboard)
- **Location:** `/home/mphatic/Documents/ilocate`
- **Problem:** Diagnose whether poor TelOne ZTE Blaze LTE throughput stems from Cellular tower RSRP vs indoor Wi-Fi attenuation without wasting metered data bundles.
- **Solution:** `767`-line Python stdlib `curses` TUI + `--stream` CLI querying ZTE HTTP router API (`/goform/goform_get_cmd_process`) + `/proc/net/wireless` + `iw dev link` + threaded ICMP RTT/jitter sparklines + weighted 0–100 score + 2.5s safe chunk speedtest + WAV `AudioRadar` via `paplay` + JSON spot saver (`ilocate_report.json`). *(Minor shebang typo `h#!/usr/bin/env` on line 1; run with `python3 ilocate.py`.)*
- **Tech Stack:** Python 3.12 (`curses`, `urllib`, `threading`, `wave`), Linux `iw`, `ip`, `ping`, `paplay`, ZTE HTTP API.
- **Impact:** Active daily diagnostic utility (`pyc` compiled `Oct 12`, modified `Nov 18`).
- **Timeline:** `2026-10-12` – `2026-11-18`.
- **Completion:** **95%**

### 35. `mSpeed` (TelOne LTE Bufferbloat, TCP BBR, ARP-Flux & Keepalive Toolkit)
- **Location:** `/home/mphatic/Desktop/mspeed`
- **Problem:** Eliminated severe 10–12s RTT bufferbloat, simultaneous USB+Wi-Fi ARP flux stalling Wi-Fi to `0 B/s`, ZTE DNS lag, and 30–60s CGNAT idle drops.
- **Solution:** Diagnostic script (`mspeed-diag.sh`), `optimize-network.sh` (loads `tcp_bbr`, sets `fq`, `tcp_notsent_lowat`, `arp_ignore=1`/`arp_announce=2`, MTU `1420`, disables Wi-Fi power-save, sets `systemd-resolved` `1.1.1.1`/`8.8.8.8`), `telone-keepalive.sh`, and `restore-defaults.sh`.
- **Tech Stack:** Bash, Linux `sysctl`/tc/`iproute2`, NetworkManager, `systemd-resolved`, `iw`, `dig`.
- **Impact:** Reversible network stabilization toolkit grounded in documented live packet diagnostics.
- **Timeline:** `2026-09-24`.
- **Completion:** **95%**

### 36. `SpecSpan` (Dual-Wi-Fi `ip netns` / `macvlan` / `aria2c` Splitter)
- **Location:** `/home/mphatic/Desktop/specspan`
- **Problem:** Bypass single-device campus Wi-Fi throttling by bonding/isolating internal Intel Wi-Fi (`wlp1s0`) + external USB Wi-Fi (`wlxc8fe0fd07841`).
- **Solution:** `dualwifi.sh` (`192` LOC) automating `macchanger`, policy routing (`table 200`), isolated `ip netns` + `macvlan` dual Firefox launch, and `aria2c --interface` split downloads (+ architecture `plan.md` specs; sibling `ciRoute/ciroute` script is theatrical mock only).
- **Tech Stack:** Bash, `iproute2` (`ip netns`, `macvlan`), `macchanger`, `aria2c`, NetworkManager.
- **Impact:** Manual dual-NIC splitting & browser isolation implemented for hardcoded laptop interfaces.
- **Timeline:** `2026-06-28` – `2026-06-29`.
- **Completion:** **55%**

### 37. Linux Performance, ZRAM, Debloat & Dual-SSD Automation (`hp fast module`, `mintDegrade`, `getClear`, `ssdconfig`)
- **Location:** `Desktop/gnresearch/{hp fast module, mintDegrade, ssdconfig}`, `/home/mphatic/getClear`
- **Problem:** Cure 1–4s UI stalls, `vm.swappiness=100` disk-swap thrashing, 4.6 GB journal bloat, crash-looping `ttyd.service`, Cinnamon GPU shader lag, and unused second SSD capacity (`/dev/sda3`) on HP ProBook 450 G6.
- **Solution:** Built a forensic benchmark tool (`verify_proof.sh`), `1_boost_performance.sh`, `2_setup_dual_ssd.sh`, reversible Cinnamon/XFCE debloaters (`mintDegrade`), `setup_hybrid_swap.sh` (`zram-tools` LZO-RLE 4 GB swap + HTML manifesto in `getClear`), and safe ACL/fstab formatter `setup_ssd_covert.sh` (`ssdconfig`).
- **Tech Stack:** Bash (`set -euo pipefail`), `zram-tools`, `sysctl`, `gsettings`, `xfconf-query`, `journalctl`, `mkfs.ext4`, `setfacl`, `findmnt`.
- **Impact:** Root disk free space improved `22G` $\to$ `48G`, `powerprofilesctl` switched to `performance`, `/dev/sda4` active at `/mnt/ssd_e`; `ssdconfig` & `mintDegrade` remain ready/unexecuted for `/dev/sda3` & swappiness.
- **Timeline:** `getClear` & `mintDegrade`: `2026-10-13`; `hp fast module`: `2026-11-10`; `ssdconfig`: `2026-11-13`.
- **Completion:** **90%–100%** (Scripts & audits complete).

### 38. `Rapoo` BLE & USB Autosuspend Hardware Fix
- **Location:** `/home/mphatic/Desktop/gnresearch/rapoo`
- **Problem:** Random BLE disconnects & 50ms lag on Rapoo BLE Mouse + BT4.0 Keyboard caused by Intel `8087:0a2b` 2s USB autosuspend.
- **Solution:** `rapoo_diagnosis.md` + `fix_rapoo_disconnect.sh` pairing via `bluetoothctl` and generating permanent udev rule.
- **Tech Stack:** Bash, BlueZ `bluetoothctl`, sysfs, `udev`.
- **Impact:** **Verified deployed live on host**: `/etc/udev/rules.d/50-bluetooth-no-autosuspend.rules` active (`Oct 25`).
- **Timeline:** `2026-10-25`.
- **Completion:** **100%**

### 39. `PHP_Alert` (`CVE-2026-109618/19` Local Hardening Audit)
- **Location:** `/home/mphatic/Desktop/gnresearch/php_alert`
- **Problem:** Audit local `PHP 8.3.6` + Apache `mod_php` exposure on Cloudflare-tunneled `/var/www/html` against "PHP2Shell" RCE advisories.
- **Solution:** Authored `php_alert_research.md` (`192` LOC) and step-by-step `php8.3-fpm` + `mpm_event` migration runbook `php_fpm_migration_guide.md` (`163` LOC). Documentation only.
- **Tech Stack:** Markdown security audit / Ubuntu Apache/PHP-FPM hardening runbook.
- **Impact:** Documented risk remediation ready for operator run.
- **Timeline:** `2026-10-22`.
- **Completion:** **100%** (Runbook).

### 40. `New World Office Suite` + `Craft MSSuite` + `REA` (MCP Desktop Deployment & Research)
- **Location:** `/home/mphatic/Desktop/gnresearch/{new_world_office_suite, craft_mssuite, rea}` (+ symlinks)
- **Problem:** Replace MS Office on Linux with Rust-based, MCP-integrated office apps (`WordCraft`, `GridCraft`, `DeckCraft`) and evaluate RE tooling (`morluto/rea`).
- **Solution:** `download_all_craft_apps.sh` (`203` LOC) extracting icons/AppImages/CLIs for all 3 apps (`v0.6.1`), verifying output `.docx`/`.pdf`/`.pptx`, plus deep-dive MCP architecture docs (`craft_mssuite_research.md`, `rea_deep_dive_research.md`).
- **Tech Stack:** Bash, ArtCraft AppImages/CLIs (Rust), MCP stdio servers.
- **Impact:** **Verified operational** in active agent environment (`wordcraft`, `gridcraft`, `deckcraft` MCP servers).
- **Timeline:** `2026-10-12` – `2026-10-26`.
- **Completion:** **100%**

### 41. `PrinterCanonFix` (Canon MegaTank `5B00` Reverse-Engineering Workspace)
- **Location:** `/home/mphatic/Desktop/gnresearch/printercanonfix`
- **Problem:** Reset Canon MegaTank "5B00 ink absorber full" counter on Linux without proprietary Windows tools.
- **Solution:** Unmodified upstream clone of `Jesssullivan/canon-megatank-reset` (92 upstream commits, `pyusb` EEPROM reset CLI + Ghidra scripts + USB pcaps), upstream `shpgn/service_tool_canon` (3 commits), and extracted Windows `ServiceTool_v4906`/`v5103` binaries. *(0 custom local code authored.)*
- **Tech Stack:** Python `>=3.12` (`pyusb`, `pytest`, `hypothesis`), Ghidra Python, USB `pcapng`, Windows PE `.exe`.
- **Timeline:** Cloned/downloaded `2026-10-23` (upstream history `May–Oct 2026`).
- **Completion:** **90%** upstream, **0%** custom authoring.

---

## Tier 4: AI Media/Speech Tools, Dev Portals, Client Websites & Utilities

### 42. `Ngizwe` (FastAPI + Faster-Whisper Accent ASR Studio, LoRA & Dictation)
- **Location:** `/home/mphatic/Desktop/ngizwe`
- **Problem:** Improve Whisper transcription accuracy on Zimbabwean English accents for Linux dictation & voice commands.
- **Solution:** FastAPI studio (`server.py` + 4-tab JS UI) supporting prompt audio capture (`ffmpeg` 16 kHz mono WAV), live `faster-whisper` (`base.en` int8 + Silero VAD) inference, `jiwer` WER benchmarking, CLI `peft` LoRA trainer + `ctranslate2` exporter, and `scripts/dictate.sh` (`arecord` + `xdotool`). *Gaps:* `data/recordings/` empty (`0` clips), `btnStartLocalTraining` unwired, and ZIP exporter lacks Colab notebook.
- **Tech Stack:** Python 3.12, FastAPI, Uvicorn, `faster-whisper`, `jiwer`, `peft`/`transformers`, `ctranslate2`, `ffmpeg`, `arecord`/`xdotool`.
- **Timeline:** `2026-10-14` (`1` git commit).
- **Completion:** **65%**

### 43. `MBK Studio` (Automated Story-to-Video & Shorts Factory)
- **Location:** `/home/mphatic/Desktop/mbkstudio`
- **Problem:** Automate YouTube 16:9 & Shorts 9:16 video production from a single topic prompt without paid SaaS tools.
- **Solution:** Express 5 REST + SSE progress server (`src/routes/api.js`) chaining Groq LLaMA 3.3 scripts, `edge-tts` narration, Pollinations.ai scenes, `ffmpeg` Ken Burns `zoompan` stitching + 9:16 crop, and Groq Whisper subtitles. *Verified test:* `7.9 KB` `test1.mp3` generated, `workspace/exports/` empty (no full MP4 export on disk).
- **Tech Stack:** Node.js, Express 5.2, `fluent-ffmpeg`, Python `edge-tts`, Groq API (LLaMA 3.3 + Whisper), Pollinations.ai, HTML/JS SSE.
- **Timeline:** `2026-07-10` – `2026-07-12` (`2` git commits).
- **Completion:** **72%**

### 44. `OkoTunes` v1 & v2 (Cloudflare R2 Music Streamer $\to$ Multimodal AI Studio)
- **Location:** `/home/mphatic/Desktop/okotunes`
- **Problem:** Pivoted from a private Cloudflare R2 music streamer (Aug 2026) into an auth-gated multimodal AI chat studio capable of curating gold-standard LoRA datasets (`JSONL`).
- **Solution:** PHP 8 + Nginx Docker app with Tailwind 3.4 UI, image upload preview, Groq SSE streaming (`qwen3.8-27b`, `gpt-oss-120b`), `lore.json` prompt constitution, gold-answer tagging, `.jsonl` dataset export (`export.php`), and pure PHP AWS SigV4 R2 client (`r2.php`).
- **Tech Stack:** PHP 8, Nginx, Docker, Tailwind CSS 3.4, Vanilla JS ES6, Groq API, Cloudflare R2 SigV4.
- **Timeline:** Phase 1 `2026-08-03` – `2026-08-14`; Phase 2 pivot `2026-10-21` (`25` total git commits).
- **Completion:** **90%**

### 45. `Bannai` & `Cannai` (Self-Hosted Ollama & Cloud Groq SSE Terminals)
- **Location:** `/home/mphatic/Desktop/old 1/Bannai` & `/home/mphatic/Desktop/old 1/Cannai`
- **Problem:** Minimal-footprint zero-framework PHP browser chat UIs + system telemetry for both offline Ollama (`11500`) and Groq Cloud (`11600`) inference.
- **Solution:** Raw PHP + SQLite WAL SSE proxies supporting live model switching, per-thread system prompts, `.md` export, and CRT hardware `monitor.php` dashboards. Retired via `stop_services.sh`.
- **Tech Stack:** PHP 8, SQLite WAL (`bannai.db` **15 chats / 77 msgs**; `cannai.db` **2 chats / 7 msgs**), Vanilla JS, `marked.js`, Ollama & Groq APIs, systemd.
- **Timeline:** `2026-06-11` – `2026-06-15`.
- **Completion:** **95%** each.

### 46. `LiveScript` (`leviscript` ANSI Terminal AI & `ffplay` Music Suite)
- **Location:** `/home/mphatic/Desktop/old 1/leviscript`
- **Problem:** Run streaming AI chat (`cannai.sh`) and background music (`mspot.sh` via `ffplay` + `SIGSTOP`/`SIGCONT`) directly inside a terminal without browser/GUI RAM overhead.
- **Solution:** Modular Bash TUI suite (`livescript.sh` + `lib/core.sh`); future `notak` and `qlibrary` CLI flags remain stubbed.
- **Tech Stack:** Bash, `curl`, Python JSON helper, `ffplay` (FFmpeg), Groq API.
- **Timeline:** `2026-06-19` – `2026-06-20` (`1` git commit).
- **Completion:** **85%**

### 47. `Personal-Ticket-System` (`MSpace` Electron Kanban + `PTS-Workspace`)
- **Location:** `/home/mphatic/Desktop/old 1/Personal-Ticket-System` & `old 1/PTS-Workspace`
- **Problem:** Local desktop Kanban board paired with structured task workspaces (`PTS-Workspace`, `9` folders).
- **Solution:** Electron 30 + `better-sqlite3` frameless Kanban & notes manager (`main.js`). Initially (`May 19`, `3,969` LOC) included JARVIS Voice Mode, `ollama.js`, and `fileManager.js`; an uncommitted `May 28` cleanup removed those backend IPC modules while `renderer/app.js` still references them.
- **Tech Stack:** Electron 30, Node.js, `better-sqlite3`, Vanilla HTML/CSS/JS.
- **Timeline:** `2026-05-18` – `2026-05-28` (`3` git commits).
- **Completion:** **60%** current working tree (**85%** at commit `790f74a`).

### 48. `Glopkit` (CSS HSL Liquid-Glass Design System & Vite Sandbox)
- **Location:** `/home/mphatic/Desktop/glopkit`
- **Problem:** Stop AI coding tools from outputting generic unstyled HTML by building an enforceable design token system & AI rulebook (`DESIGN.md`, `INSPIRATIONS.md`, `MOBILE_PATTERNS.md`).
- **Solution:** HSL custom-property tokens (`tokens.css`), UI primitives, 146 reference inspirations, and 4 compiled Vite sandboxes (`dist/` built; reused directly inside `iDevMight` & `NDBP`; `mspot_revamp_*.md` stubs blank).
- **Tech Stack:** HTML5, CSS3 Custom Properties, Vanilla ES6 JS, Vite 5.0.
- **Timeline:** `2026-07-30` – `2026-08-05` (`5` git commits).
- **Completion:** **90%**

### 49. `iDevMight` (Developer Tutorial Showcase & Learner Portal)
- **Location:** `/home/mphatic/Desktop/idevmight`
- **Problem:** Showcase Mphathisi's project architectures alongside timestamped tutorial videos and learner notes.
- **Solution:** React 18 + Vite 5 SPA styled with `glopkit.css`, JSON-LD SEO, client `localStorage` chapter tracking/notes, and admin CRUD gate (*uses placeholder YouTube IDs, 7 of 9 README projects, client-side password `wish2026`, built `dist/` before Aug 4 HTML edit*).
- **Tech Stack:** React 18.2, Vite 5.1, `lucide-react`, Glopkit CSS, `localStorage`, Vercel.
- **Timeline:** `2026-08-03` – `2026-08-04` (`3` git commits).
- **Completion:** **65%**

### 50. `Uptime` (Next.js Ecosystem Status & Latency Monitor)
- **Location:** `/home/mphatic/Desktop/uptime`
- **Problem:** Check health & latency across `mphathisi.com` ecosystem subdomains from one Next.js dashboard.
- **Solution:** Next.js 14 TypeScript UI with ECG heartbeat splash screen, SSRF-allowlisted `/api/check` route (`HEAD`->`GET`, 7s timeout, >2500ms `degraded`), and 2-minute `sessionStorage` cache. On-demand only (no background cron/DB).
- **Tech Stack:** Next.js 14.2, React 18, TypeScript 5.6, Tailwind CSS 3.4.
- **Timeline:** `2026-08-04` (`2` git commits).
- **Completion:** **85%** (On-demand), **50%** (Continuous monitor).

### 51. `Mphathisi Portfolio & Hydra Space` (`mphathisi.com` v1)
- **Location:** `/home/mphatic/Desktop/old 1/mphathisi` (plus `Studies/hydra-space`, `mphatic_seo_plan.md`)
- **Problem:** Canonical developer portfolio & SEO strategy hub + resource page (`hydra-space.html`).
- **Solution:** Evolved from multi-page dark HTML (`archive/`, Feb 28) into a Vercel PHP single-page portfolio serving `assets/cv.pdf`, light/dark toggle, spotlight JS, and contact endpoint (`sample*.mp4` files are 0B stubs and form lacks backend email dispatch).
- **Tech Stack:** PHP 8, Vercel, HTML5/CSS3, Vanilla JS (+ React CDN in `archive/`).
- **Timeline:** `2026-02-28` – `2026-08-03` (`16` git commits).
- **Completion:** **85%**

### 52. `Yallo` (Grade 3–7 Kid-Safe Groq Tutor w/ Parental PIN)
- **Location:** `/home/mphatic/Desktop/yallo`
- **Problem:** Provide a safe, low-bandwidth primary school tutor anchored in Zimbabwean contexts with parental review.
- **Solution:** Vercel-routed PHP Groq (`llama-3.1-8b-instant`) proxy with grade-level prompting, optional Supabase `chat_history` logging, and client PIN (`1234`) Parent Corner. *(Relative `/api` rewrites work on Vercel, 404 on plain `php -S`.)*
- **Tech Stack:** PHP (Vercel Runtime), Groq API, Supabase REST, HTML5/CSS3/JS.
- **Timeline:** `2026-07-12` – `2026-07-22` (`5` git commits).
- **Completion:** **85%**

### 53. `Mphatic Hub` (Early Flutter Cluster Controller & WebView APK)
- **Location:** `/home/mphatic/Desktop/legacy gateway/mphatic_hub` (APK at `Desktop/old 1/mphatic_hub.apk`)
- **Problem:** Manage local PHP/Python service ports (`mshare`, `mflix`, `mspot`, `notak`, `bannai`, `cannai`) on Linux desktop and open `mphatic.local` on Android.
- **Solution:** `1,400` LOC Flutter desktop/mobile app + compiled **`49.9 MB` APK** (`ClusterManager` + `webview_flutter`). Retired after migrating all apps onto unified Apache `/var/www/html` + standalone native Flutter APKs.
- **Tech Stack:** Flutter/Dart (`provider`, `webview_flutter`, `shared_preferences`).
- **Timeline:** `2026-06-17`.
- **Completion:** **75%**

### 54. `NDBP` (50 Zimbabwe Government Ministry Concept Portal)
- **Location:** `/home/mphatic/Desktop/ndbp`
- **Problem:** Present 50 ministry digitalization pitch concepts (2 per ministry across 25 ministries).
- **Solution:** Static keyword-searchable index linking 50 styled HTML showcase mockups (`agriculture-01-agrimap.html` custom 3-step sim + 49 Glopkit-templated static ministry cards). Showcase mockups only.
- **Tech Stack:** Static HTML5, CSS3, Vanilla JS.
- **Timeline:** `2026-08-01` – `2026-08-02` (`2` git commits).
- **Completion:** **100%** Showcase (**5%** Real Software).

### 55. `PrintM`, `QPrint` & Commercial Print Design Suite (`Qwand Printing`, `Enara Fragrances`)
- **Locations:** `/home/mphatic/Desktop/printm`, `old 1/Qprint`, `old 1/qwand printing`, `old 1/Enara Fragrances*.pdf`, `StudyVault/Qwand printing/{nakai_shop,mashura projects}`, `gnresearch/printm shop`, `Documents/{qwand,people}`
- **Summary of Distinct Deliverables:**
  - **`QPrint` (`old 1/Qprint`, `2026-05-31`, 3 commits, **90%**):** Full offline Flutter shop ledger & ZAR/USD profit tracker (`8` screens, SQLite transactions, `fl_chart`, JSON backup).
  - **`PrintM` (`Desktop/printm`, `2026-09-25`, 3 commits, **90%**):** Commercial printing marketing storefront (`index/services/contact.html`) with live JS quote calculator & WhatsApp order prefill.
  - **HTML/Python Print Automation (`Enara Fragrances`, `Nakai Shop`, `Mashura Grade 4 CALA`, `School Timetable`, `QUE Exam Papers`, `ZANU PF Rosters`, `CV` formatting):** Print-CSS (`@page size: A4`) & Python scripts producing crisp vector PDF catalogs, butcher signage posters, school projects, and formatted Word/ODT jobs (**95%–100%**).

### 56. Client Showcase Sites, Experiments & Games (`TheLawnGuru`, `EcoCloud Proxy`, `Say`, `KnightCup`, `Invoice`)
- **`TheLawnGuru` (`/home/mphatic/Desktop/thelawnguru`, `2026-09-20`, 3 commits, **78%**):** 5-page Harare landscaping site (`lawnguru.drawio` wireframe + 13 real job photos, `localStorage` reviews; still has `+263771234567` placeholder phone & modal-only contact form).
- **`EcoCloud Proxy` (`old 1/experiments/ecocloud experiment`, `2026-06-11–12`, **80%**):** Reverse-engineered PHP chunk-assembly proxy (`proxy.php`, CSRF/cookie extraction) streaming base64-chunked EcoCloud share links into HTML5 `<video>`.
- **`Say — NUST News` (`old 1/say`, `2026-06-11`, **75%**):** `1,129` LOC PHP campus news feed + anonymous story submission endpoint (`submit-tip.php` -> `submissions.json`).
- **`Knight Cup` (`old 1/knightcup`, `2026-06-17`, 1 commit, **90%**):** `2,048` LOC PHP/SQLite 16-team dual-bracket elimination tournament & live score tracker (Vercel/PDO compatible).
- **`Invoice` & `Invoice2` (`old 1/invoice*`, `2026-05-15`, **65%**):** PHP session auth + MySQL `invoice_db` + `calcArea()` UI form (`DB save` left stubbed).

---

## Tier 5: University CS Software, Exam Portals, Algorithms & Specs

### 57. `StudyBreak / Kyukei` (`SCS 2211` Part 2.2 + `old kyukei` Part 2.1 Revision Portal)
- **Location:** `/home/mphatic/Desktop/studybreak`
- **Problem:** Fast, offline, zero-font-lag revision across 2 semesters (`SCS2108/2110/2111` & `SCS2211`).
- **Solution:** Self-hosted Tailwind CSS `4.3.5` + PHP portal featuring 9 swipeable `SCS 2211` slide decks (ICCF, WBS, COCOMO, PERT/CPM, EVM, ISO 9126, Ishikawa), `698`-line master Zwanane vault (`allnotes.md`), plus archived Semester 2.1 phases & drills.
- **Tech Stack:** HTML5, PHP wrapper, Tailwind CSS 4.3.5 CLI, Vanilla JS, Canvas particles, Markdown.
- **Timeline:** `2026-06-23` – `2026-11-11` (`9` git commits across Part 2.1 & 2.2).
- **Completion:** **95%**

### 58. `Cere Wars`, `Exam Wars`, `Panic` & `Research Wars` (Exam Mastery Trainers)
- **Location:** `/home/mphatic/StudyVault/{cere wars, Object oriented.../exam wars, Object oriented.../panic, Rsearch methods.../research wars}`
- **Problem:** Turn dense PDFs and past papers into active-recall drills, past-paper walkthroughs, and syntax typing practice before exams.
- **Solution:** Built `cerewarsscs2111` (`3,864` LOC: 4 solved past papers + 2 strategy papers + `localStorage` mastery bar), `cerewarsscs2108` (`1,960` LOC: 12 drills + 8 flashcards), `exam_wars_mastery.html` (`2,290` LOC code-typing verifier + 3 `.java` solutions), `panic/` (22-phase OOP distinction cram cards), and `research wars` (`2,374` LOC 39-card SCS2110 explorer).
- **Tech Stack:** Vanilla HTML5, CSS3, JS (`localStorage`), Java, Markdown.
- **Timeline:** `2026-07-27` – `2026-08-18`.
- **Completion:** **95%**

### 59. `iLearn` — CGP-Styled `SCS 2212` Algorithm Slides & Decks
- **Location:** `/home/mphatic/Desktop/gnresearch/ilearn` (+ `StudyVault/ull ulwazi.../SCS2212 Session 4.html`)
- **Problem:** Low-cognitive-friction revision slides for NUST SCS 2212 (Design & Analysis of Algorithms).
- **Solution:** CGP pedagogical spec + `1,430`-line interactive HTML slide/quiz deck + 3 PowerPoint decks (`Lectures 1–3`) + Session 4 Divide & Conquer HTML deck.
- **Tech Stack:** HTML5/CSS3/JS, PPTX, Markdown.
- **Timeline:** `2026-09-11` – `2026-10-26`.
- **Completion:** **100%** (Lectures 1–4 scope).

### 60. `GraphShortestPathSearch` (arXiv:2504.17033 $O(m \log^{2/3} n)$ SSSP Research)
- **Location:** `/home/mphatic/Desktop/gnresearch/graphshortestpathsearch`
- **Problem:** NUST SCS 2212 Group 4 research evaluating Duan et al.'s 2025 sorting-barrier SSSP paper vs Dijkstra on transport graphs.
- **Solution:** Compiled arXiv LaTeX sources + plain-English gap analysis + 2 complete Chapters 1–3 research drafts (`DOCX`, `PDF`, IEEE `LaTeX`). *(0 C++/Python benchmark code built yet.)*
- **Tech Stack:** LaTeX, Markdown, DOCX, PDF.
- **Timeline:** `2026-10-22` (arXiv source `2025-07-30`).
- **Completion:** **60%**

### 61. `Cportal` (Tswayi High School 6-Role LMS + Groq AI)
- **Location:** `/home/mphatic/Desktop/old 1/Cportal` (`old 1/cportal build plan.pdf`, early sketch `Tswayi High school portal`)
- **Problem:** Group academic portal integrating admissions, parents, fee-gated student transcripts, teachers, bursars, admins, and IT helpdesk.
- **Solution:** `3,187` LOC PHP 8 + PDO MySQL web system (8 SQL tables, USD/ZiG bursar toggle, helpdesk audit logs, Groq Llama-3.1-8B-Instant fallback helper).
- **Tech Stack:** PHP 8 PDO, MySQL, HTML5/CSS3/JS, Groq API.
- **Timeline:** `2026-05-13` (sketch) – `2026-05-29` (`3` git commits).
- **Completion:** **90%**

### 62. `MSU BED 133` Automated `Edge-TTS` & `FFmpeg` Presentation Dubber + Video Submissions
- **Location:** `/home/mphatic/Desktop/msu ict ass1` + `/home/mphatic/{ncube*.mp4, Candidate A*.pdf}`
- **Problem:** Produce Word & Excel teaching decks, AI-dubbed OBS videos, and final human-narrated video presentations + oral prep guides for MSU assignment.
- **Solution:** Python `edge-tts` (`en-ZA-LeahNeural`) audio generator (`20` MP3s), `ffmpeg` multi-track `adelay`/`atempo`/`amix` video dubber (`word/excel_presentation_dubbed_Ncube A S.mp4`), 6 HTML slide decks, final PPTXs, and re-recorded Sep 30 `48kHz` MP4s (`watch_dubbed.html` filename still points to older `_leah.mp4`).
- **Tech Stack:** Python (`edge-tts`), `ffmpeg`/`ffprobe`, HTML/CSS/JS, OBS Studio, PPTX.
- **Timeline:** `2026-09-19` – `2026-10-11`.
- **Completion:** **90%–100%**

### 63. Java SE / OOP Coursework Suite (Assignments 1–3 & Sandboxes)
- **Locations:** `Desktop/{oop ass1, New Folder, assingment mphathisi ndlovu n02529052a, daphne ncube ,practical assignment, assignment3 oop, JaggedArrayDemo.java, studentRegistrationForm.java}`, `Documents/{javalearn1, oop, ezra, assignment_explanation.md}`, `Downloads/*.java`
- **Problem:** Progressive Java OOP curriculum spanning AWT/Swing custom GUIs, scientific expression parsing, 10-class store UML hierarchy, JDBC authentication, connection/object pooling, `ExecutorService` thread pools, and GC demos.
- **Solution:** All 3 assignments built & compiled to `.class` bytecode (`oop ass1`: 3-step CardLayout wizard + scientific eval calculator + 10-class Store; `Practical Assignment`: `StudentTestAnalyzer` + Swing/MariaDB login + DDL; `Assignment 3`: 3 full solution variants with MySQL/SQLite/HashMap auto-fallback JDBC auth, custom connection pool, 5-thread pool, GC demo, SQLite DB, HTML/PDF reports), plus `javalearn1` 7-module lab & `oop` C++ starter.
- **Tech Stack:** Java SE (AWT, Swing, JDBC, `java.util.concurrent`), MariaDB/MySQL Connectors, SQLite JDBC, SQL, C++.
- **Timeline:** `2026-06-29` – `2026-08-15`.
- **Completion:** **98%**

### 64. `SafeNet`, `ZIFA SSMS`, `itNite Smart Livestock`, & `Biometric Exam Auth` (`SCS2104`/`2110`)
- **Locations:** `old 1/{dfd assignment, itNite}`, `StudyVault/Rsearch methods scs2110/Notes/mini research exam auth.html`
- **Deliverables:** Interactive single-file **SafeNet** network-filtering MVP simulator + formal NUST SAD report & slides; **ZIFA SSMS** Levels 0–2 interactive HTML DFD visualizations; **itNite** Smart Livestock IoT spec portal (with playful `sessionStorage` "Teqmaster Paywall" anti-copy lock, `5` commits); **Biometric Exam Auth** PRISMA/DSR report (`needs group member names inserted`).
- **Tech Stack:** HTML5, CSS3, Vanilla JS, `localStorage`, SVG, PDF/PPTX.
- **Timeline:** `2026-05-08` – `2026-07-21`.
- **Completion:** **90%–95%**

### 65. `Federal Reserve` — Standalone P2P Financial Vault (*Merged into Zwanane*)
- **Location:** `/home/mphatic/Desktop/federal reserve` & `/home/mphatic/FederalReserve`
- **Problem:** Standalone offline P2P personal finance ledger (inflows, groceries, debtors, debts, wardrobe cost-per-wear, wishlist cool-off, investments).
- **Solution:** `8,207` LOC Flutter app (`federal_reserve.db` 11 SQLite tables, SHA-256 blobs, dedicated UDP `41830` / TCP `41831` sync + 2 test files) built in one sprint and absorbed directly into `Zwanane` (`lib/services/fr/`).
- **Tech Stack:** Flutter/Dart, SQLite WAL, UDP/HTTP P2P, SHA-256.
- **Timeline:** `2026-09-22`.
- **Completion:** **85%** (Superseded by `Zwanane` integration).

### 66. `OkumNotes`, `MPAS Control Room` & `GCI Telecom Churn Notebook`
- **`OkumNotes` (`Documents/OkumNotes`, `162` `.md` files, Aug 17–Nov 18, **100%**):** Live architectural & engineering knowledge base covering `gateway upgrade`, `zwanane audit`, `mRead RAG`, `blackbox bus`, `eyeC`, `prutus v3`, `tracepunch`, and active project backlog.
- **`MPAS Control Room` (`gnresearch/mpas_control_room`, `Oct 26`, **100%** doc):** Routing map connecting all 8 `mphathisi.com` subdomains to Cloudflare/Vercel/Render/repos.
- **`GCI World Telecom Churn Notebook` (`old 1/Final Assignment`, Apr 12–Jun 4, **60%**):** Coursework Jupyter notebook (`46` cells / `12` executed) training baseline sklearn/pandas churn predictors on `Client.csv`/`Record.csv`.

### 67. Competition Proposals, Architecture Blueprints & Client Docs (`100%` Documents)
- **`Five Serve` Spec (`Downloads/implementation_plan.md`, Sep 17):** Peer-to-peer LAN Markdown/file sync engine blueprint (`Node.js`, `ws`, `multicast-dns`, `chokidar`, SHA-256, LWW).
- **Enactus Delta `"Breathe & Go"` (`StudyVault/enactus`, Sep 8):** Public smart-breathalyzer kiosk + subsidized $5 safe-ride voucher pilot proposal (`244 KB` `.docx` + FAQ).
- **POTRAZ AI4I `"Inzwi-Agri Ledger"` (`StudyVault/dev research`, Jul 12):** WhatsApp voice-note Shona/Ndebele/English crop-pest diagnostic & epidemiological map concept.
- **`Sparksphere` & `Heightra Designs` (`Desktop/*.docx`, Sep 12):** NUST club site scoping doc (`$14` infra-only plan) & 3-founder web-collective charter.
- **`Mpopoma High School Transparency Service` (`Desktop/flyer 090926sf26.docx`, Sep 9):** Fund-approval & voucher transparency workflow.

### 68. Micro-Utilities, UI Components & Lab Configs
- **Self-Hosted Penpot `v2.17` Compose (`/home/mphatic/docker-compose.yaml` & `/home/mphatic/penpot/`, Sep                                       16–18, **100%**):** 7-container Docker stack (Frontend, Backend+MCP, Postgres 15, Valkey 8.1, Mailcatcher) — upstream YAML config.
- **Wine/DXVK Game Launchers (`~/play_fifa22.sh`, `~/play_forza.sh`, Jul 26, **100%**):** External HDD mount-checked Wine launchers with `zenity` GUI errors and `DXVK`/`WINEDLLOVERRIDES`.
- **Cisco Packet Tracer Labs (`/home/mphatic/pt/saves/`, Jul 17–Nov 16, **100%**):** `.pkt` topologies (`data comms lecture packet tracer.pkt`, `linux1.pkt`, `test.pkt`).
- **HTML/CSS Micro-Artifacts:** `coffee-icon.html` (`Downloads/`, Aug 16, **100%** SVG cup animation), `mixlibrary` (`old 1/`, May 21, **100%** basic PHP login lab), `CSUpdates` (`Desktop/csupdates`, Jul 18, `3` commits, **15%** static splash), `getClear`, vector brand SVGs (`tracepunch.svg`, `gnresearch logo.svg`, `zwanane logo.svg`), Lunacy UI files (`Untitled 2/5/6.free`), `NServer — Study Hub.pdf` (`Jul 10` printed export), `itevmight` screencasts, and `SCS 2211 SPM Revison` (`gnresearch/software project management revison`, Oct 12–Nov 13, **35%** — gathered corpus behind splash stub `index.html`).

---

## Explicitly Verified Stubs, Empty Placeholders, External Repos & Media Stores (*Zero Left Behind*)

| Item & Path | Observed Dates | Status & Exact Contents Verified | Completion |
| :--- | :--- | :--- | :---: |
| **`bonkude`** (`Desktop/bonkude`) | `2026-11-13` (1 commit) | Title-only GitHub init (`README.md` + Apache License, 0 code). | **2%** |
| **`gurag`** (`Desktop/gurag`) | `2026-10-11` (1 commit) | Title-only GitHub init ("study group", 0 code). | **2%** |
| **`moungaz`** (`Desktop/moungaz`) | `2026-10-20` (1 commit) | Title-only GitHub init ("present neater and cleaner", 0 code). | **2%** |
| **`old 1/{estay, kbot, museM}`** & **`Mstudio`** | May 1–Jun 24 | Concept-only GitHub inits (`README.md` only, 0 code). Note old CV listed `MStudio`. | **1–2%** |
| **`Projects/print_shop`** & **`Tswayi` sketch** | May 13 / May 31 | Default Flutter counter template / empty HTML sketch (superseded by `QPrint`/`Cportal`). | **5%** |
| **Mock APK Text Stubs** (`Downloads/mflix-cinema-v2.0.4.apk`, `kyukei-study-v1.0.8.apk`) | `2026-09-11` | ~150-byte plain text placeholders (`MStore Application Binary Package`), not real binaries (real APKs are 50–82 MB). | **0%** |
| **Empty Workspace Placeholders** | Jun–Nov 2026 | `Desktop/{ggazebo ros 2 2, imirror, Untitled Folder 1-3, servu, uniroom}`, `gnresearch/{nodered, xod, panic assignment, design and analysis... revision, quizzy, updated cv}`, `Documents/{gateway revamp, graphs group, shopping group egrocca, ilearn3 stub}`, `Projects/mplayer`, empty `StudyVault/*` dirs. | **0%–10%** |
| **External Unmodified Repos / Toolchains** | Jun–Oct 2026 | `/opt/c3` (`C3 v0.8.1` compiler), `/home/mphatic/rtl8852cu-20251113` (Realtek DKMS driver, 0 local edits), `gnresearch/printercanonfix` (upstream clone + Win PE tools). | **N/A (External)** |
| **Secondary SSD `/mnt/ssd_e`** | Jul–Nov 2026 | Verified pure media/backup storage (`mspot` 4,605 tracks/videos, `mflix` movies, `downlods`/`UNSORTED` anime, `backup/mshare old` duplicate assets + study PDFs, empty `e` & `leaflet station2`). Zero unique codebases. | **Media Store** |

