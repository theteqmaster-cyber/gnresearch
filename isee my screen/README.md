# iSee My Screen — Desktop Vision & Firefox Gecko MCP (`isee`)

A zero-dependency, 100% local MCP server registered globally in `~/.gemini/config/mcp_config.json` (shared across Antigravity IDE, App, and CLI).

## Why We Built This (Path C — Firefox Edition)
1. **Why Antigravity's inbuilt `/browser` failed on this machine:**
   - `google-chrome` / `chromium` is not installed (only **Mozilla Firefox 161** and **Brave Browser 158** are installed).
   - `npx` fetches to `registry.npmjs.org` time out (`ETIMEDOUT`) on flaky links, breaking `npx`-spawned MCP servers.
2. **How `isee` fixes both web (Firefox) and native Linux desktop windows:**
   - **Zero `npm`, zero `pip`, 100% offline-capable** (Python stdlib + pre-installed `PIL`, `pyatspi`, `gnome-screenshot`, and `/usr/bin/firefox`).
   - **Strictly read-only** on your desktop (can see your screen/windows and inspect UI trees, never hijacks your mouse or types into unlocked windows).

## Available MCP Tools (`isee`)

| Tool | What It Does | Best For |
|---|---|---|
| `see_screen` | Silent full-desktop capture on GNOME 46 Wayland/X11 | Seeing your live Firefox tab, Android Emulator, Zwanane, Seagate, Blender, Gazebo without manual screenshot pasting |
| `see_active_window` | Silent capture of ONLY the focused window + title | Focused UI inspection with minimal clutter |
| `list_windows` | Lists all open desktop windows & sizes via AT-SPI2 | Checking what's open without spending image tokens |
| `inspect_window_ui` | Walks a window's AT-SPI2 UI tree (labels, buttons, inputs, status) | Reading error dialogs, tabs, and widget states cleanly |
| `firefox_inspect` | Isolated headless **Mozilla Firefox (Gecko/Marionette)** render + DOM/overflow & console-error capture + multi-step `steps` (`click`, `wait_ms`, `wait_for`, `eval`) + async `eval_js` + `post_eval_wait_ms` + exact viewport & `<500px` mobile DPR scaling + screenshot | Verifying interactive SPAs, 3D WebGL apps, mobile layouts & transitions cleanly in Firefox |
| `firefox_open` | Opens a URL in a new tab of your live running Firefox | Quick handoff to your active browser |

## Registered Global MCP Entry (`~/.gemini/config/mcp_config.json`)

```json
"isee": {
  "command": "/usr/bin/python3",
  "args": ["/home/mphatic/Desktop/gnresearch/isee my screen/isee_mcp.py"]
}
```

> **Note:** After registering a new MCP server in `mcp_config.json`, click **`...` → `MCP Servers` → Refresh** (or reload Antigravity IDE) so the new `isee` tools load into your next turn.
