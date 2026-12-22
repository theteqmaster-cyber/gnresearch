# Rasberry Me — Master Pi 4 Headless Appliance (v5.0 + Native Android APK)

Headless **Raspberry Pi 4 (4 GB)** appliance managed over SSH (`master@192.168.10.58`), serving a **`Mphathisi`-style multi-page web OS** on **port `80`** (plus an automatic local **HTTPS `:8443`** bridge for LAN browser microphone access) alongside a native **Flutter Android companion APK** (`v5.0.0+2`).

## Dedicated Standalone Pages (`http://192.168.10.58`)
- **`/` — Home Dashboard** ([home.html](masterpi/static/home.html)): Dynamic greeting, live **Timio 48h Timeline Mirror** ([timio_strip.js](masterpi/static/assets/timio_strip.js)), **The Morning Press** daily iLearn briefing (cached offline), central Quick Command bar (QLinker, mRead, Music, or Voice AI), and module cards.
- **`/voice` — Groq Voice Assistant** ([voice.html](masterpi/static/voice.html) + [voice_assistant.py](masterpi/voice_assistant.py)): Talk into whichever device is accessing Master Pi (1-tap native Android mic in the APK over LAN HTTP, or browser mic over HTTPS `:8443` + typed-to-voice on HTTP). Uses **Groq `whisper-large-v3-turbo`** STT → **`openai/gpt-oss-120b`** (with live DuckDuckGo + Wikipedia web search tool) → 4-tier neural TTS (`canopylabs/orpheus-v1-english` → `edge-tts` neural voices → online fallback → `espeak`) speaking directly out of your active Pi sink (**BT3401 Bluetooth speaker** or **Wired 3.5 mm jack**) with automatic Okum Music pause/resume ducking.
- **`/music` — Okum Music Hub → `BT3401`** ([music.html](masterpi/static/music.html) + [music_cache.py](masterpi/music_cache.py)): Event-driven headless **`mpv` Unix JSON IPC** (`OkumMpvEngine`) with **<30 ms pre-indexed search** across 5,300+ tracks, **500-song rolling auto-cache on play** (LRU eviction, never auto-prefills, permanent Pin tier, 1.5 GB SD safety floor, local cover art & offline event sync so music plays cleanly even when PC is off), Genre Categories + **Category-First Shuffle Lock**, **Smart Flow** mode, persistent Up Next queue, and MSpot Wishlist quick-add.
- **`/qlinker` — iLearn QLinker (Read-Only)** ([qlinker.html](masterpi/static/qlinker.html)): Read-only knowledgebase across all 4 unified iLearn origins (**Zwanane**, **NoTak**, **Okum**, **gnresearch**), offline catalog cache, and 1-tap Pi Library pinning.
- **`/view` — Full-Screen Document Viewer** ([viewer.html](masterpi/static/viewer.html)): Clean full-viewport reader for Markdown, code/text, PDFs (with chunked HTTP `206 Range` support), and images.
- **`/mread` — Cannai • mRead AI** ([mread.html](masterpi/static/mread.html)): Grounded study assistant synced with Gateway SQLite history, **Internal Visual Cards** (`pic_get` / `pic_serve` from NServer Bucket & iLearn slides), interactive **5Q Grounded Quizzes**, and **Pinned Sessions**.
- **`/pi-library` — Offline Pi Library Vault** ([pi_library.html](masterpi/static/pi_library.html)): Local SD-card vault fed by iLearn's **"🍓 Add to Pi Library"** button (25 MB/file cap), 100% Gateway-independent.
- **`/camera` — Sony IMX500 Camera** ([camera.html](masterpi/static/camera.html)): Multi-viewer-safe `1024×768` live MJPEG + frame-sync preview and instant snapshot with thermal idle sleep.
- **`/system` — Pi & QR Control** ([system.html](masterpi/static/system.html)): Offline QR SVG, native APK OTA download, Gateway 3-bridge link (`mSpot`, `iLearn`, `mRead`), Groq Voice key/voice setup (`0600`), CPU/RAM/SD telemetry, `BT3401` clock sync (`bt-clock-sync.service`), chime test, and safe Reboot/Shutdown.

## Native Flutter Companion APK (`masterpi_flutter/`)
- Version **`5.0.0+2`** published to `/var/www/html/masterpi/masterpi.apk` (served via `/masterpi/download_apk.php`).
- Features 3-tier UDP `:45458` / cached / `/24` subnet Pi auto-discovery, native Kotlin `MethodChannel("masterpi/mic")` audio capture (`RECORD_AUDIO`) for 1-tap Voice AI over LAN HTTP, instant Music search, 500-song Pi cache manager, Categories & Smart Flow, Timio 48h Mirror, mRead Visual Cards + 5Q Quiz + Pinned Sessions, QLinker, Pi Library, IMX500 Camera, and System Control.

## Shared Architecture & Hardware Ledger
- Shared `Mphathisi`-style collapsible sidebar & design system: [app.css](masterpi/static/assets/app.css), [shell.js](masterpi/static/assets/shell.js), [timio_strip.js](masterpi/static/assets/timio_strip.js).
- Breadboard & HC-SR04P ultrasonic wiring ledger: [HARDWARE_WIRING.md](HARDWARE_WIRING.md).

## Quick Commands (From Laptop)
- **Show live Pi IP & terminal QR code:** `./show_pi_qr.sh`
- **Atomically re-deploy updates to Pi 4:** `./deploy_to_pi.sh master@192.168.10.58`
- **Apply 5-layer sudden-power-cut SD armor:** `sudo bash ./harden_pi_powercut_sdcard.sh`
- **Reflash SD card:** `./flash_pi4.sh`
