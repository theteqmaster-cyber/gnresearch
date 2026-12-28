# iSee My Screen — Cua Driver MCP & Linux Desktop Vision Assessment

**Date:** 2026-12-27  
**Machine Audited:** Linux Mint 22.1 • GNOME 46.0 (**Wayland**, `WAYLAND_DISPLAY=wayland-0`, XWayland `DISPLAY=:0`) • 15 GiB RAM (6.6 GiB free)  
**Global MCP Config:** `~/.gemini/config/mcp_config.json` (symlinked from `~/.gemini/antigravity/mcp_config.json`; existing servers: `wordcraft`, `deckcraft`, `gridcraft`, `rea`)

---

## 1. What Cua Driver MCP (`trycua/cua`) Actually Gives You

- **Open-source Rust binary (`cua-driver`, MIT license)** exposing a local `stdio` MCP server (`command: "cua-driver"`, `args: ["mcp"]`) compatible with Antigravity's shared `~/.gemini/config/mcp_config.json`.
- **Hybrid Perception (Better than blind pixel-clicking):**
  1. **OS Accessibility Tree (AT-SPI2):** Reads real UI widget roles, labels, and deterministic element tokens.
  2. **Visual Screenshots:** Returns window/desktop screenshots (`get_window_state`, `get_desktop_state`) when visual layout or non-accessible canvases (Blender, Gazebo, games, Flutter canvases) matter.
  3. **Action Tools:** `click`, `type_text`, `press_key`, `scroll`, `drag` — designed to target background windows where supported.

---

## 2. Critical Compatibility Check on *This* Machine

| Component | Local Status | Impact |
|---|---|---|
| **Global MCP Config** | `~/.gemini/config/mcp_config.json` exists & shared | Ready — adding a `stdio` entry immediately surfaces tools in Antigravity IDE/App/CLI. |
| **AT-SPI2 Bus** | Running (`at-spi-bus-launcher` + `at-spi2-registryd`) | Accessibility tree inspection works out of the box for GTK/Qt/Electron/Chrome apps. |
| **Display Server** | **GNOME 46 on Wayland** (`SESSION_TYPE=wayland`) | **Key Caveat:** Default `cua-driver` Linux backend assumes X11/XWayland, where GNOME Mutter blocks synthetic `XSendEvent` inputs and raw cross-window `GetImage` captures on native Wayland windows. |
| **Wayland Workaround** | `xdg-desktop-portal-gnome 46.2` installed | Native Wayland mode requires `CUA_DRIVER_RS_ENABLE_WAYLAND=1` plus a GNOME Shell helper extension (`winrects@cua`) for window geometry — or switching login session to **Xorg (X11)** for friction-free full control. |

---

## 3. Impact Assessment Against *Your* Real Projects

### Where It **Significantly Improves** Our Process (High ROI)
1. **Eliminates Manual Screenshot Pasting (Visual QA Loop):** Previously you had to manually screenshot **Download Seagate**, **Wakina / MSpot**, **Cudy Router**, **mRead**, and **Android Studio** to show layout clipping or UI bugs. Live screen vision lets the agent inspect rendered layouts directly, catch clipping/alignment bugs before you see them, and verify fixes in one turn.
2. **Native Non-Browser Desktop Apps:** Huge unlock for **Zwanane Flutter Desktop**, **Android Emulator** (`flutter experiences`, `Wakina APK` visual testing without pushing to your phone every edit), **Download Seagate** (PyQt/Tk), **Blender** (`NUST Technovation`), and **ROS2/Gazebo** (`egrocca`).
3. **Cross-App Workflows:** Bridging local apps that don't have clean APIs (e.g., inspecting Android Studio emulator output while tweaking Flutter code).

### Where It Does **NOT** Help (Use Better Existing Tools Instead)
1. **Web Apps (Wakina Web, MSpot, iLearn, Gateway, iDevmight):** Chrome Remote Debugging / Antigravity `/browser` (DevTools + DOM + Console + Network) is much faster, cheaper in tokens, and more accurate than OS-level screenshots.
2. **Backend / Pi / SSH / PHP / Git / ESP32:** Direct terminal & file tools are 100× faster and deterministic.
3. **Office Docs:** Already covered by your installed `wordcraft`, `deckcraft`, and `gridcraft` MCP servers.

---

## 4. Risks & Trade-Offs to Weigh

- **Security / Blast Radius:** Full click/type desktop control can interact with *any* visible window (open root terminals, browser sessions, passwords). If you mainly want the agent to *see* your screen ("iSee My Screen"), full input injection adds risk you may not even need.
- **Token Overhead:** Every high-res desktop screenshot uses multimodal tokens — should be called on-demand for visual verification, never in tight polling loops.
- **GNOME Wayland Friction:** Expect extra setup (`CUA_DRIVER_RS_ENABLE_WAYLAND=1` + `winrects@cua` GNOME extension, or logging into X11) if going full Cua Driver on this laptop.

---

## 5. Recommended Paths Forward

1. **Path A — Build a Clean Read-Only "iSee My Screen" MCP First *(Safest & Fastest Win on GNOME Wayland)*:**
   - A tiny custom Python `stdio` MCP right inside this folder (`isee_mcp.py`) exposing **read-only** `capture_screen`, `capture_window`, and `list_windows` (via GNOME portal / `gdbus` + AT-SPI2).
   - **Zero** risk of rogue clicks/typing, works cleanly with your current workflow, and immediately ends manual screenshot pasting for Android Emulator, Zwanane Desktop, Seagate, and Blender.
2. **Path B — Install Full `cua-driver` MCP *(Full See + Click + Type Control)*:**
   - Install `cua-driver`, run `cua-driver doctor`, wire `CUA_DRIVER_RS_ENABLE_WAYLAND=1` (and GNOME extension if needed, or test on X11 / the Linux Mint workstation), and register in `~/.gemini/config/mcp_config.json`.
   - Best if you actually want the agent to *click through* Android Studio / Emulator, Blender UI, or native apps hands-free.
3. **Path C — Pair `/browser` (Web DevTools) + Path A or B:**
   - Use `/browser` for all web apps (`Wakina`, `MSpot`, `iLearn`, `Gateway`, `iDevmight`) and desktop MCP strictly for native Linux windows & emulators.
