# Download Seagate + QLinker Bot

Clean, calm, high-signal **PyQt6 + `aria2c` JSON-RPC** download manager for Linux Mint, paired with a native conversational **💬 QLinker Bot** for instant link detection, multi-stream downloads, self-healing range recovery, and desktop completion notifications.

---

## Quick Launch

```bash
cd "/home/mphatic/Desktop/gnresearch/download seagate"
./launch_seagate.sh
```
Or launch **Download Seagate** from your Linux Mint app menu.  
*(Single-instance protected: launching again raises your open window — or run `./launch_seagate.sh "https://..."` to send a link straight to QLinker Bot.)*

---

## What's New (Clean Focus + QLinker Bot)

- **Focused Download Workspace:** Removed unrelated game launcher copies (still safely kept in `/media/mphatic/covert/Games/`), clean default download folder on the **512 GB NVMe SSD** at `/home/mphatic/Downloads/Seagate` (`~/Downloads/Seagate`), and easy folder switching anytime.
- **Native 💬 QLinker Bot Panel:**
  - **Paste 1 or multiple URLs** (or messy text containing links, or `<url> as my_file.mp4`) → QLinker probes the real `Content-Disposition` filename & file size in the background and starts downloading automatically with **8x split** (`--min-split-size=2M` for fast TelOne LTE multi-stream speeds!).
  - **Quick Commands & Clickable Chips:** `status`, `start`, `pause`, `retry`, `safe <name>`, `swap <new_url>`, `clear done`, `remove <name>`, `cap 2M` / `cap 0`, `folder <path>`, `clipboard on/off`, `menu`.
  - **Optional `📋 Auto-Catch` Clipboard Mode:** Toggle ON to get a 1-click download prompt in QLinker whenever you copy a direct download link.
- **Real Desktop Notifications & Sound:** Native Linux Mint `notify-send` popups + subtle completion chime + QLinker chat card with **`▶ Open File`** and **`📂 Open Folder`** buttons the exact moment a download finishes (even when hidden in the tray!).
- **Self-Healing Error 8 Recovery & Bounded-Range Probe:** Before starting a download, `probe_url_metadata()` tests `Range: bytes=0-1023` to detect servers (like `dl.fuckingfast.co`) that ignore the end byte and stream to `EOF` — automatically running those hosts in Safe `1x` Single-Stream mode from byte `0` (and remembering the host). If any multi-split `.aria2` file still hits `Error 8`, `range_patcher.py` automatically parses the `.aria2` binary bitfield and patches ONLY the missing middle slices using open-ended `Range: bytes=START-` requests without losing a single byte!
- **Zero-Loss `Swap URL`:** Refresh expired download tokens without losing a single byte already downloaded on disk.

---

## Core Files

- `seagate_gui.py` — PyQt6 split interface (Download Queue + QLinker Bot drawer + System Tray + Single-Instance IPC)
- `qlinker_bot.py` — Conversational URL detector, command parser, quick-action chips & event notification formatter
- `aria2_backend.py` — Managed `aria2c` JSON-RPC engine, async `Content-Disposition` metadata probe, Error 8 auto-recovery & session persistence
- `range_patcher.py` — Binary `.aria2` v1 bitfield parser & open-ended `Range: bytes=START-` hole patcher for Error 8 recovery
- `launch_seagate.sh` — Ensures `~/Downloads/Seagate` exists on the 512 GB SSD and starts Seagate
- `links_queue.json` — Clean persistent preferences & active queue config

