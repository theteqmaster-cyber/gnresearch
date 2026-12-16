# Rasberry Me — Master Pi 4 Headless Appliance (v3)

Headless **Raspberry Pi 4 (4 GB)** appliance managed over SSH (`master@master.local`), serving a **`Mphathisi`-style multi-page web OS** on **port `80`** with zero monitor required and live **Gateway Connect QR + Host IP** auto-discovery.

## Dedicated Standalone Pages (`http://192.168.10.58`)
- **`/` — Home Dashboard** ([home.html](masterpi/static/home.html)): Dynamic greeting, central Quick Command bar (launches straight into QLinker, mRead, or Music), and a 3×2 glowing feature cards grid with live status pills.
- **`/qlinker` — iLearn QLinker (Read-Only)** ([qlinker.html](masterpi/static/qlinker.html)): Full-height split workspace with pinned chat bar and read-only Markdown/PDF viewer; falls back seamlessly to local Pi Library when Gateway is offline.
- **`/mread` — Cannai • mRead AI** ([mread.html](masterpi/static/mread.html)): Ultra-minimal grounded study chat with course scope picker, inline `[Source: ...]` citations, and pinned prompt bar.
- **`/music` — Okum Music Deck → `BT3401`** ([music.html](masterpi/static/music.html)): Powered by headless **`mpv` Unix JSON IPC** (`OkumMpvEngine`) for real decoder `time-pos`/`duration`, instant (<100 ms) `end-file` EOF auto-advance, resilient stream-error retry/skip, Up Next priority queue, Cosmic Shuffle, Loop All/One/Off, synced Favorites, and BT3401 / 3.5 mm switching.
- **`/pi-library` — Offline Pi Library Vault** ([pi_library.html](masterpi/static/pi_library.html)): Local SD-card vault fed by iLearn's **"🍓 Add to Pi Library"** button (25 MB/file cap), 100% Gateway-independent.
- **`/camera` — Sony IMX500 Camera** ([camera.html](masterpi/static/camera.html)): On-demand `1024×768` live MJPEG view + Snap Photo with auto-stop on page leave.
- **`/system` — Pi & QR Control** ([system.html](masterpi/static/system.html)): Offline QR SVG, Gateway 3-bridge link (`mSpot`, `iLearn`, `mRead`), CPU/RAM/SD telemetry, `BT3401` clock sync (`bt-clock-sync.service`), chime test, and safe Reboot/Shutdown.

*(MFlix has been permanently removed from Master Pi.)*

## Shared Architecture & Hardware Ledger
- Shared `Mphathisi`-style collapsible sidebar (with built-in Now-Playing footer that never overlaps content): [app.css](masterpi/static/assets/app.css) & [shell.js](masterpi/static/assets/shell.js).
- Breadboard & HC-SR04P ultrasonic wiring ledger: [HARDWARE_WIRING.md](HARDWARE_WIRING.md).

## Quick Commands (From Laptop)
- **Show live Pi IP & terminal QR code:** `./show_pi_qr.sh`
- **Re-deploy updates to Pi 4:** `./deploy_to_pi.sh`
- **Reflash SD card:** `./flash_pi4.sh`
