#!/usr/bin/env python3
"""
iSee My Screen — Read-Only Linux Desktop Vision & Local Firefox Gecko MCP Server.

Zero external pip/npm dependencies: uses Python stdlib + system PIL, pyatspi,
gnome-screenshot (GNOME Wayland/X11 safe), and installed Mozilla Firefox (Marionette).

Capabilities (strictly read-only desktop vision + isolated headless Firefox inspection):
  - see_screen         : Silent live full-desktop screenshot (GNOME Wayland/X11)
  - see_active_window  : Silent screenshot of currently focused window + metadata
  - list_windows       : List open desktop windows & geometries via AT-SPI2
  - inspect_window_ui  : Walk AT-SPI2 accessibility tree of a desktop window
  - firefox_inspect    : Render any URL in isolated headless Firefox Gecko (DOM, JS, overflow & screenshot)
  - firefox_open       : Open a URL in a new tab of your live Firefox browser
"""

from __future__ import annotations

import base64
import io
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from PIL import Image

BASE_DIR = Path(__file__).resolve().parent
CAPTURES_DIR = BASE_DIR / "captures"
CAPTURES_DIR.mkdir(parents=True, exist_ok=True)

SERVER_NAME = "isee"
SERVER_VERSION = "1.2.0"

TOOLS: List[Dict[str, Any]] = [
    {
        "name": "see_screen",
        "description": (
            "Capture a live read-only screenshot of the user's Linux desktop "
            "(works silently on GNOME Wayland and X11; covers Firefox, Android Emulator, "
            "Zwanane Desktop, Download Seagate, Blender, Gazebo, etc.)."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "max_width": {
                    "type": "integer",
                    "description": "Max output width in pixels (default 1366, max 2560).",
                    "default": 1366,
                },
                "quality": {
                    "type": "integer",
                    "description": "JPEG quality 40-95 (default 82).",
                    "default": 82,
                },
                "delay_sec": {
                    "type": "number",
                    "description": "Optional delay in seconds before capture (0-10).",
                    "default": 0,
                },
            },
        },
    },
    {
        "name": "see_active_window",
        "description": (
            "Capture a live read-only screenshot of ONLY the currently focused Linux window "
            "along with its title and application name."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "max_width": {
                    "type": "integer",
                    "description": "Max output width in pixels (default 1366).",
                    "default": 1366,
                },
                "quality": {
                    "type": "integer",
                    "description": "JPEG quality 40-95 (default 85).",
                    "default": 85,
                },
                "delay_sec": {
                    "type": "number",
                    "description": "Optional delay in seconds before capture (0-10).",
                    "default": 0,
                },
            },
        },
    },
    {
        "name": "list_windows",
        "description": (
            "List currently open Linux desktop windows (application name, title, size, position, "
            "and focus state) via AT-SPI2 without taking a screenshot."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {},
        },
    },
    {
        "name": "inspect_window_ui",
        "description": (
            "Inspect the AT-SPI2 accessibility tree of a desktop window (labels, buttons, text fields, "
            "tabs, status text) without using image tokens. Matches by app or title substring, or defaults "
            "to the currently focused window."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Substring of app name or window title (e.g. 'zwanane', 'firefox', 'seagate'). Empty = focused window.",
                    "default": "",
                },
                "max_nodes": {
                    "type": "integer",
                    "description": "Maximum UI nodes to return (default 120, max 300).",
                    "default": 120,
                },
            },
        },
    },
    {
        "name": "firefox_inspect",
        "description": (
            "Render and inspect any URL (localhost, LAN Pi/Gateway, or web) inside an isolated "
            "headless Mozilla Firefox (Gecko) instance via Marionette. Returns page title, final URL, "
            "layout/overflow metrics, text snippet, optional custom JS result, and a crisp Gecko screenshot."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "url": {
                    "type": "string",
                    "description": "Target URL to inspect in Firefox (e.g. 'http://192.168.10.58/music' or 'http://localhost/mspot/').",
                },
                "width": {
                    "type": "integer",
                    "description": "Viewport width in pixels (default 1366).",
                    "default": 1366,
                },
                "height": {
                    "type": "integer",
                    "description": "Viewport height in pixels (default 768).",
                    "default": 768,
                },
                "wait_ms": {
                    "type": "integer",
                    "description": "Wait time in ms after page load for async JS/API hydration (default 900, max 15000).",
                    "default": 900,
                },
                "steps": {
                    "type": "array",
                    "description": (
                        "Optional ordered list of post-load interaction steps executed before screenshot "
                        "(each step supports: click (CSS selector), wait_ms (int), wait_for (CSS selector), "
                        "eval (JS string))."
                    ),
                    "items": {"type": "object"},
                },
                "eval_js": {
                    "type": "string",
                    "description": (
                        "Optional JavaScript snippet returning a JSON-serializable value "
                        "(supports sync return or async/await promises!)."
                    ),
                    "default": "",
                },
                "post_eval_wait_ms": {
                    "type": "integer",
                    "description": "Optional wait time in ms AFTER steps/eval_js settle before taking the final screenshot & metrics (default 0, max 15000).",
                    "default": 0,
                },
                "mobile": {
                    "type": "boolean",
                    "description": "Emulate mobile viewport & touch pointer when true (also auto-compensates widths < 500px via devPixelsPerPx).",
                    "default": False,
                },
                "full_page": {
                    "type": "boolean",
                    "description": "Capture full scrollable page instead of viewport only (default false).",
                    "default": False,
                },
                "screenshot": {
                    "type": "boolean",
                    "description": "Include rendered Firefox screenshot image (default true).",
                    "default": True,
                },
            },
            "required": ["url"],
        },
    },
    {
        "name": "firefox_open",
        "description": "Open a URL in a new tab of the user's live Mozilla Firefox window.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "url": {
                    "type": "string",
                    "description": "URL to open in Firefox (http:// or https://).",
                },
            },
            "required": ["url"],
        },
    },
]


def _encode_image_jpeg(raw_png_bytes: bytes, max_width: int = 1366, quality: int = 82, save_name: Optional[str] = None) -> Tuple[str, int, int, int]:
    max_width = max(320, min(2560, int(max_width or 1366)))
    quality = max(40, min(95, int(quality or 82)))
    with Image.open(io.BytesIO(raw_png_bytes)) as im:
        rgb = im.convert("RGB")
        w, h = rgb.size
        if w > max_width:
            nh = max(1, int(round(h * (max_width / float(w)))))
            rgb = rgb.resize((max_width, nh), Image.Resampling.LANCZOS)
            w, h = rgb.size
        out = io.BytesIO()
        rgb.save(out, format="JPEG", quality=quality, optimize=True)
        jpg_bytes = out.getvalue()
    if save_name:
        try:
            (CAPTURES_DIR / save_name).write_bytes(jpg_bytes)
        except Exception:
            pass
    return base64.b64encode(jpg_bytes).decode("ascii"), w, h, len(jpg_bytes)


def _capture_gnome(window_only: bool = False, delay_sec: float = 0.0) -> bytes:
    delay_sec = max(0.0, min(10.0, float(delay_sec or 0.0)))
    if delay_sec > 0:
        time.sleep(delay_sec)
    fd, tmp_path = tempfile.mkstemp(prefix="isee_cap_", suffix=".png")
    os.close(fd)
    try:
        cmd = ["gnome-screenshot"]
        if window_only:
            cmd.append("-w")
        cmd.extend(["-f", tmp_path])
        env = dict(os.environ)
        env.setdefault("DISPLAY", ":0")
        env.setdefault("WAYLAND_DISPLAY", "wayland-0")
        env.setdefault("XDG_RUNTIME_DIR", f"/run/user/{os.getuid()}")
        res = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=12)
        p = Path(tmp_path)
        if res.returncode != 0 or not p.is_file() or p.stat().st_size == 0:
            raise RuntimeError(f"gnome-screenshot failed (code={res.returncode}): {res.stderr.strip()}")
        return p.read_bytes()
    finally:
        try:
            Path(tmp_path).unlink(missing_ok=True)
        except Exception:
            pass


def _list_atspi_windows() -> List[Dict[str, Any]]:
    import pyatspi  # type: ignore

    desktop = pyatspi.Registry.getDesktop(0)
    wins: List[Dict[str, Any]] = []
    for app in desktop:
        if not app:
            continue
        app_name = str(getattr(app, "name", "") or "")
        for win in app:
            if not win:
                continue
            try:
                title = str(getattr(win, "name", "") or "")
                role = str(win.getRoleName() or "")
                state_set = win.getState()
                active = bool(state_set.contains(pyatspi.STATE_ACTIVE))
                visible = bool(state_set.contains(pyatspi.STATE_VISIBLE))
                x = y = w = h = 0
                try:
                    ext = win.queryComponent().getExtents(pyatspi.DESKTOP_COORDS)
                    x, y, w, h = int(ext.x), int(ext.y), int(ext.width), int(ext.height)
                except Exception:
                    pass
                if w <= 0 or h <= 0:
                    continue
                # Skip empty GNOME Shell overlay/panel stubs so real desktop windows rank cleanly
                if app_name.lower() == "gnome-shell" and not title.strip() and (w < 250 or h < 120):
                    continue
                wins.append(
                    {
                        "app": app_name,
                        "title": title,
                        "role": role,
                        "x": x,
                        "y": y,
                        "width": w,
                        "height": h,
                        "active": active,
                        "visible": visible,
                    }
                )
            except Exception:
                continue
    wins.sort(key=lambda item: (not item["active"], item["app"].lower(), item["title"].lower()))
    return wins


def _inspect_atspi_window(query: str = "", max_nodes: int = 120) -> Dict[str, Any]:
    import pyatspi  # type: ignore

    max_nodes = max(10, min(300, int(max_nodes or 120)))
    q = (query or "").strip().lower()
    desktop = pyatspi.Registry.getDesktop(0)
    target_win = None
    target_meta: Dict[str, Any] = {}
    best_score = -10_000

    for app in desktop:
        if not app:
            continue
        app_name = str(getattr(app, "name", "") or "")
        app_low = app_name.lower()
        for win in app:
            if not win:
                continue
            try:
                title = str(getattr(win, "name", "") or "")
                title_low = title.lower()
                if app_low == "gnome-shell" and not title.strip():
                    continue
                state_set = win.getState()
                active = bool(state_set.contains(pyatspi.STATE_ACTIVE))
                if not q:
                    if active:
                        target_win = win
                        target_meta = {"app": app_name, "title": title, "active": active}
                        best_score = 1000
                        break
                    continue

                hay = f"{app_low} {title_low}"
                if q not in hay:
                    continue
                # Rank exact app/title matches above generic IDE windows containing folder names
                score = 20
                if title_low == q or app_low == q:
                    score += 100
                elif app_low.endswith(f".{q}") or app_low.endswith(f"-{q}"):
                    score += 85
                elif q in app_low:
                    score += 60
                if title_low.startswith(q):
                    score += 35
                if active:
                    score += 10
                if any(ide in app_low for ide in ("antigravity", "vscode", "code")) and not any(
                    k in q for k in ("antigravity", "ide", "code")
                ):
                    score -= 30
                if score > best_score:
                    best_score = score
                    target_win = win
                    target_meta = {"app": app_name, "title": title, "active": active}
            except Exception:
                continue
        if not q and target_win is not None:
            break

    if target_win is None:
        return {"ok": False, "error": f"No accessible window matched query='{query}'", "windows": _list_atspi_windows()}

    nodes: List[Dict[str, Any]] = []
    interesting_roles = {
        "push button", "toggle button", "check box", "radio button", "menu item",
        "page tab", "entry", "text", "password text", "combo box", "label",
        "heading", "link", "status bar", "alert", "dialog", "list item",
        "table cell", "document web", "static", "paragraph",
    }

    stack: List[Tuple[Any, int]] = [(target_win, 0)]
    visited = 0
    while stack and len(nodes) < max_nodes and visited < 2500:
        acc, depth = stack.pop()
        visited += 1
        if depth > 14:
            continue
        try:
            role = str(acc.getRoleName() or "")
            name = str(getattr(acc, "name", "") or "").strip()
            text_val = ""
            try:
                ti = acc.queryText()
                nchars = min(ti.characterCount, 180)
                if nchars > 0:
                    text_val = ti.getText(0, nchars).strip()
            except Exception:
                pass
            if role in interesting_roles and (name or text_val):
                entry: Dict[str, Any] = {"role": role, "depth": depth}
                if name:
                    entry["name"] = name[:140]
                if text_val and text_val != name:
                    entry["text"] = text_val[:180]
                nodes.append(entry)
            child_count = min(int(acc.childCount), 60)
            for idx in range(child_count - 1, -1, -1):
                ch = acc.getChildAtIndex(idx)
                if ch is not None:
                    stack.append((ch, depth + 1))
        except Exception:
            continue

    return {
        "ok": True,
        "window": target_meta,
        "node_count": len(nodes),
        "nodes": nodes,
    }


def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def _marionette_recv(sock: socket.socket) -> Any:
    header = b""
    while b":" not in header:
        ch = sock.recv(1)
        if not ch:
            raise EOFError("Marionette connection closed")
        header += ch
        if len(header) > 16:
            raise ValueError("Invalid Marionette frame header")
    length = int(header[:-1].decode("ascii"))
    buf = bytearray()
    while len(buf) < length:
        chunk = sock.recv(min(65536, length - len(buf)))
        if not chunk:
            raise EOFError("Marionette truncated frame")
        buf.extend(chunk)
    return json.loads(buf.decode("utf-8", errors="replace"))


def _marionette_cmd(sock: socket.socket, mid: int, cmd: str, params: Optional[Dict[str, Any]] = None) -> Any:
    raw = json.dumps([0, mid, cmd, params or {}]).encode("utf-8")
    sock.sendall(f"{len(raw)}:".encode("ascii") + raw)
    while True:
        msg = _marionette_recv(sock)
        if isinstance(msg, list) and len(msg) >= 4 and msg[0] == 1 and msg[1] == mid:
            if msg[2]:
                raise RuntimeError(str(msg[2]))
            return msg[3]


def _firefox_inspect(
    url: str,
    width: int = 1366,
    height: int = 768,
    wait_ms: int = 900,
    eval_js: str = "",
    steps: Optional[List[Dict[str, Any]]] = None,
    post_eval_wait_ms: int = 0,
    mobile: bool = False,
    full_page: bool = False,
    screenshot: bool = True,
) -> Tuple[Dict[str, Any], Optional[bytes]]:
    url = (url or "").strip()
    if not (url.startswith("http://") or url.startswith("https://") or url.startswith("file://")):
        raise ValueError("URL must start with http://, https://, or file://")

    width = max(320, min(2560, int(width or 1366)))
    height = max(320, min(2000, int(height or 768)))
    wait_ms = max(100, min(15000, int(wait_ms or 900)))
    post_eval_wait_ms = max(0, min(15000, int(post_eval_wait_ms or 0)))
    steps = steps if isinstance(steps, list) else []

    # Firefox desktop clamps outer window width to >= 500px.
    # For narrower mobile viewports, scale devPixelsPerPx so innerWidth matches requested CSS px!
    scale_dpr = 1.0
    win_req_w = width
    win_req_h = height
    if width < 500:
        scale_dpr = 500.0 / float(width)
        win_req_w = 500
        win_req_h = int(round(height * scale_dpr))

    prof = tempfile.mkdtemp(prefix="isee_ff_")
    port = _find_free_port()
    with open(os.path.join(prof, "user.js"), "w", encoding="utf-8") as f:
        f.write(f'user_pref("marionette.port", {port});\n')
        f.write('user_pref("marionette.enabled", true);\n')
        f.write('user_pref("browser.shell.checkDefaultBrowser", false);\n')
        f.write('user_pref("toolkit.telemetry.reportingpolicy.firstRun", false);\n')
        f.write('user_pref("datareporting.policy.dataSubmissionEnabled", false);\n')
        f.write('user_pref("security.enterprise_roots.enabled", true);\n')
        if scale_dpr > 1.001:
            f.write(f'user_pref("layout.css.devPixelsPerPx", "{scale_dpr:.4f}");\n')
        if mobile or width <= 520:
            f.write('user_pref("dom.w3c_touch_events.enabled", 1);\n')

    proc = subprocess.Popen(
        ["firefox", "--headless", "--no-remote", "--marionette", "--profile", prof],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    sock: Optional[socket.socket] = None
    cmd_id = 0

    def next_cmd(cmd: str, params: Optional[Dict[str, Any]] = None) -> Any:
        nonlocal cmd_id
        cmd_id += 1
        return _marionette_cmd(sock, cmd_id, cmd, params)

    def run_js(script: str, timeout_ms: int = 18000) -> Any:
        is_async = "await " in script or "__done(" in script
        if is_async:
            next_cmd("WebDriver:SetTimeouts", {"script": timeout_ms})
            wrapped = (
                "const __done = arguments[arguments.length - 1];\n"
                "(async () => {\n"
                f"{script}\n"
                "})().then(v => __done({__ok: true, value: v}), "
                "e => __done({__ok: false, error: String(e && e.stack ? e.stack : e)}));"
            )
            res = next_cmd("WebDriver:ExecuteAsyncScript", {"script": wrapped, "args": []})
            val = res.get("value") if isinstance(res, dict) else res
            if isinstance(val, dict) and "__ok" in val:
                if not val["__ok"]:
                    raise RuntimeError(f"Async JS error: {val.get('error')}")
                return val.get("value")
            return val
        res = next_cmd("WebDriver:ExecuteScript", {"script": script, "args": []})
        return res.get("value") if isinstance(res, dict) else res

    try:
        for _ in range(60):
            if proc.poll() is not None:
                raise RuntimeError(f"Headless Firefox exited early (code={proc.returncode})")
            try:
                sock = socket.create_connection(("127.0.0.1", port), timeout=1.0)
                break
            except OSError:
                time.sleep(0.15)
        if sock is None:
            raise RuntimeError("Timed out waiting for Firefox Marionette socket")

        total_wait_s = (wait_ms + post_eval_wait_ms) / 1000.0
        for st in steps:
            if isinstance(st, dict) and st.get("wait_ms"):
                total_wait_s += min(15.0, float(st["wait_ms"]) / 1000.0)
        sock.settimeout(max(25.0, total_wait_s + 20.0))

        _marionette_recv(sock)  # hello
        next_cmd("WebDriver:NewSession", {"capabilities": {"acceptInsecureCerts": True}})
        next_cmd("WebDriver:SetWindowRect", {"width": win_req_w, "height": win_req_h})
        next_cmd("WebDriver:Navigate", {"url": url})

        # Compensate for Firefox's outer window chrome so inner viewport matches target height
        try:
            chrome_pad = run_js(
                "return { dw: Math.max(0, window.outerWidth - window.innerWidth), "
                "dh: Math.max(0, window.outerHeight - window.innerHeight) };"
            ) or {}
            dh = int(chrome_pad.get("dh", 0) or 0)
            dw = int(chrome_pad.get("dw", 0) or 0)
            if scale_dpr <= 1.001 and (dh > 0 or dw > 0):
                next_cmd("WebDriver:SetWindowRect", {"width": width + dw, "height": min(2400, height + dh)})
        except Exception:
            pass

        # Hook console.error, window.onerror, and unhandledrejection for post-load interactions
        try:
            run_js("""
                if (!window.__iseeErrors) {
                    window.__iseeErrors = { console: [], page: [] };
                    const origErr = console.error.bind(console);
                    console.error = (...a) => {
                        try { window.__iseeErrors.console.push(a.map(x => String(x)).join(' ').slice(0, 300)); } catch (_) {}
                        return origErr(...a);
                    };
                    window.addEventListener('error', (e) => {
                        window.__iseeErrors.page.push(String(e.message || e.error || 'Script error').slice(0, 300));
                    });
                    window.addEventListener('unhandledrejection', (e) => {
                        window.__iseeErrors.page.push('UnhandledRejection: ' + String(e.reason || '').slice(0, 300));
                    });
                }
            """)
        except Exception:
            pass

        time.sleep(wait_ms / 1000.0)

        # Execute optional declarative steps (click, wait_ms, wait_for, eval)
        step_results: List[Any] = []
        for idx, st in enumerate(steps):
            if not isinstance(st, dict):
                continue
            if "click" in st and st["click"]:
                sel = json.dumps(str(st["click"]))
                clicked = run_js(
                    f"const el = document.querySelector({sel}); "
                    f"if (!el) return {{ok: false, missing: {sel}}}; "
                    f"el.click(); return {{ok: true, clicked: {sel}}};"
                )
                step_results.append({"step": idx, "action": "click", "result": clicked})
            if "wait_for" in st and st["wait_for"]:
                sel = json.dumps(str(st["wait_for"]))
                lim = max(200, min(15000, int(st.get("timeout_ms", 6000) or 6000)))
                found = run_js(
                    f"const deadline = Date.now() + {lim};\n"
                    f"while (Date.now() < deadline) {{\n"
                    f"  if (document.querySelector({sel})) return {{ok: true, found: {sel}}};\n"
                    f"  await new Promise(r => setTimeout(r, 120));\n"
                    f"}}\n"
                    f"return {{ok: false, timed_out: {sel}}};",
                    timeout_ms=lim + 3000,
                )
                step_results.append({"step": idx, "action": "wait_for", "result": found})
            if "wait_ms" in st and st["wait_ms"]:
                ms = max(0, min(15000, int(st["wait_ms"])))
                time.sleep(ms / 1000.0)
                step_results.append({"step": idx, "action": "wait_ms", "ms": ms})
            if "eval" in st and st["eval"]:
                ev_r = run_js(str(st["eval"]))
                step_results.append({"step": idx, "action": "eval", "result": ev_r})

        custom_val = None
        if eval_js and eval_js.strip():
            custom_val = run_js(eval_js)

        if post_eval_wait_ms > 0:
            time.sleep(post_eval_wait_ms / 1000.0)

        # Capture title + fresh DOM/layout/error metrics AFTER interactions settle
        title_res = next_cmd("WebDriver:GetTitle")
        probe_val = run_js("""
            const doc = document.documentElement;
            const body = document.body;
            const imgs = Array.from(document.querySelectorAll('img'));
            const brokenImgs = imgs.filter(i => i.complete && i.naturalWidth === 0).map(i => i.src).slice(0, 6);
            const errs = window.__iseeErrors || { console: [], page: [] };
            return {
                final_url: location.href,
                inner_width: window.innerWidth,
                inner_height: window.innerHeight,
                device_pixel_ratio: window.devicePixelRatio,
                scroll_width: doc ? doc.scrollWidth : 0,
                scroll_height: doc ? doc.scrollHeight : 0,
                horizontal_overflow_px: doc ? Math.max(0, doc.scrollWidth - window.innerWidth) : 0,
                img_count: imgs.length,
                broken_images: brokenImgs,
                console_errors: errs.console.slice(0, 20),
                page_errors: errs.page.slice(0, 20),
                text_preview: body ? (body.innerText || '').replace(/\\s+/g, ' ').trim().slice(0, 500) : ''
            };
        """)

        png_bytes: Optional[bytes] = None
        if screenshot:
            shot = next_cmd("WebDriver:TakeScreenshot", {"full": bool(full_page)})
            b64_png = shot.get("value", "") if isinstance(shot, dict) else ""
            if b64_png:
                png_bytes = base64.b64decode(b64_png)

        try:
            next_cmd("WebDriver:DeleteSession")
        except Exception:
            pass

        info: Dict[str, Any] = {
            "ok": True,
            "browser": "Mozilla Firefox (Gecko / Marionette)",
            "title": title_res.get("value", "") if isinstance(title_res, dict) else str(title_res),
            "metrics": probe_val if isinstance(probe_val, dict) else {},
        }
        if step_results:
            info["step_results"] = step_results
        if eval_js and eval_js.strip():
            info["eval_result"] = custom_val
        return info, png_bytes
    finally:
        if sock is not None:
            try:
                sock.close()
            except Exception:
                pass
        proc.terminate()
        try:
            proc.wait(timeout=3)
        except Exception:
            proc.kill()
        shutil.rmtree(prof, ignore_errors=True)


def handle_tool_call(name: str, args: Dict[str, Any]) -> Dict[str, Any]:
    if name == "see_screen":
        raw_png = _capture_gnome(window_only=False, delay_sec=args.get("delay_sec", 0))
        b64, w, h, sz = _encode_image_jpeg(
            raw_png,
            max_width=args.get("max_width", 1366),
            quality=args.get("quality", 82),
            save_name="latest_screen.jpg",
        )
        wins = []
        try:
            wins = [f"{x['app']}: {x['title']}" for x in _list_atspi_windows() if x.get("active")]
        except Exception:
            pass
        summary = f"Captured full desktop ({w}x{h}, {sz // 1024} KB JPEG, saved to {CAPTURES_DIR / 'latest_screen.jpg'})."
        if wins:
            summary += f" Active window: {wins[0]}"
        return {
            "content": [
                {"type": "image", "data": b64, "mimeType": "image/jpeg"},
                {"type": "text", "text": summary},
            ]
        }

    if name == "see_active_window":
        raw_png = _capture_gnome(window_only=True, delay_sec=args.get("delay_sec", 0))
        b64, w, h, sz = _encode_image_jpeg(
            raw_png,
            max_width=args.get("max_width", 1366),
            quality=args.get("quality", 85),
            save_name="latest_window.jpg",
        )
        active_desc = "unknown"
        try:
            act = [x for x in _list_atspi_windows() if x.get("active")]
            if act:
                active_desc = f"{act[0]['app']} — {act[0]['title']}"
        except Exception:
            pass
        return {
            "content": [
                {"type": "image", "data": b64, "mimeType": "image/jpeg"},
                {
                    "type": "text",
                    "text": f"Captured active window [{active_desc}] ({w}x{h}, {sz // 1024} KB JPEG, saved to {CAPTURES_DIR / 'latest_window.jpg'}).",
                },
            ]
        }

    if name == "list_windows":
        wins = _list_atspi_windows()
        return {"content": [{"type": "text", "text": json.dumps({"ok": True, "count": len(wins), "windows": wins}, indent=2)}]}

    if name == "inspect_window_ui":
        res = _inspect_atspi_window(query=str(args.get("query", "")), max_nodes=int(args.get("max_nodes", 120) or 120))
        return {"content": [{"type": "text", "text": json.dumps(res, indent=2, ensure_ascii=False)}]}

    if name == "firefox_inspect":
        info, png_bytes = _firefox_inspect(
            url=str(args.get("url", "")),
            width=int(args.get("width", 1366) or 1366),
            height=int(args.get("height", 768) or 768),
            wait_ms=int(args.get("wait_ms", 900) or 900),
            eval_js=str(args.get("eval_js", "")),
            steps=args.get("steps") if isinstance(args.get("steps"), list) else None,
            post_eval_wait_ms=int(args.get("post_eval_wait_ms", 0) or 0),
            mobile=bool(args.get("mobile", False)),
            full_page=bool(args.get("full_page", False)),
            screenshot=bool(args.get("screenshot", True)),
        )
        content: List[Dict[str, Any]] = []
        if png_bytes:
            b64, w, h, sz = _encode_image_jpeg(
                png_bytes,
                max_width=int(args.get("width", 1366) or 1366),
                quality=84,
                save_name="latest_firefox.jpg",
            )
            info["screenshot"] = {
                "width": w,
                "height": h,
                "kb": round(sz / 1024.0, 1),
                "saved_path": str(CAPTURES_DIR / "latest_firefox.jpg"),
            }
            content.append({"type": "image", "data": b64, "mimeType": "image/jpeg"})
        content.append({"type": "text", "text": json.dumps(info, indent=2, ensure_ascii=False)})
        return {"content": content}

    if name == "firefox_open":
        url = str(args.get("url", "")).strip()
        if not (url.startswith("http://") or url.startswith("https://")):
            raise ValueError("URL must start with http:// or https://")
        env = dict(os.environ)
        env.setdefault("DISPLAY", ":0")
        env.setdefault("WAYLAND_DISPLAY", "wayland-0")
        env.setdefault("XDG_RUNTIME_DIR", f"/run/user/{os.getuid()}")
        subprocess.Popen(["firefox", "--new-tab", url], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return {"content": [{"type": "text", "text": f"Opened {url} in a new Firefox tab."}]}

    raise ValueError(f"Unknown tool: {name}")


def _send(obj: Dict[str, Any]) -> None:
    sys.stdout.write(json.dumps(obj, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def main() -> None:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        req_id = None
        try:
            msg = json.loads(line)
            req_id = msg.get("id")
            method = msg.get("method", "")
            params = msg.get("params") or {}

            if method == "initialize":
                proto = params.get("protocolVersion") or "2024-11-05"
                _send(
                    {
                        "jsonrpc": "2.0",
                        "id": req_id,
                        "result": {
                            "protocolVersion": proto,
                            "capabilities": {"tools": {}},
                            "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
                        },
                    }
                )
            elif method in ("notifications/initialized", "notifications/cancelled"):
                continue
            elif method == "ping":
                _send({"jsonrpc": "2.0", "id": req_id, "result": {}})
            elif method == "tools/list":
                _send({"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}})
            elif method == "tools/call":
                tool_name = str(params.get("name", ""))
                tool_args = params.get("arguments") or {}
                try:
                    result = handle_tool_call(tool_name, tool_args)
                    _send({"jsonrpc": "2.0", "id": req_id, "result": result})
                except Exception as exc:
                    _send(
                        {
                            "jsonrpc": "2.0",
                            "id": req_id,
                            "result": {
                                "isError": True,
                                "content": [{"type": "text", "text": f"Tool '{tool_name}' error: {exc}"}],
                            },
                        }
                    )
            elif req_id is not None:
                _send(
                    {
                        "jsonrpc": "2.0",
                        "id": req_id,
                        "error": {"code": -32601, "message": f"Method not found: {method}"},
                    }
                )
        except Exception as exc:
            if req_id is not None:
                _send(
                    {
                        "jsonrpc": "2.0",
                        "id": req_id,
                        "error": {"code": -32603, "message": str(exc)},
                    }
                )


if __name__ == "__main__":
    main()
