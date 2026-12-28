#!/usr/bin/env python3
"""
serve_studio.py — 100% Offline Local Server for NUST 5D Architectural Studio & WebXR Walkthrough.

Serves:
  - http://127.0.0.1:8095/studio/    -> Architectural Dimension & Layout Studio (Satellite Underlay + Live Fine-Tune)
  - http://127.0.0.1:8095/viewer/    -> Restricted 1:1 Offline Walkthrough & WebXR Viewer (auto-loads Studio overrides!)
  - GET  /api/catalog                -> Live manifest + overrides + blueprint JSON (re-hashes GLBs on disk!)
  - POST /api/save_override          -> Saves live transform/scale/visibility tweaks for any module -> overrides.json
  - POST /api/reset_override         -> Resets a module back to its exact Blender GLB origin
  - POST /api/save_review            -> Saves module verification status (draft / needs_tweak / verified) & note
"""

import hashlib
import json
import mimetypes
import os
import sys
import time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

ROOT      = Path(__file__).resolve().parent.parent
MOD_DIR   = ROOT / "exports" / "modules"
REF_DIR   = ROOT / "reference"
MAN_PATH  = MOD_DIR / "manifest.json"
OV_PATH   = MOD_DIR / "overrides.json"
BP_PATH   = REF_DIR / "master_blueprint_v2.json"

mimetypes.add_type("model/gltf-binary", ".glb")
mimetypes.add_type("application/javascript", ".js")
mimetypes.add_type("application/json", ".json")


def read_json(path: Path, default):
    try:
        if path.exists():
            return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        pass
    return default


def write_json(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def build_catalog():
    bp  = read_json(BP_PATH, {"modules": [], "photo_pins": [], "calibration": {}, "walkable_zones": []})
    man = read_json(MAN_PATH, {"version": 2, "modules": {}})
    ov  = read_json(OV_PATH, {"version": 2, "modules": {}})
    ov_mods = ov.get("modules") or {}
    man_mods = man.get("modules") or {}

    items = []
    counts = {"total": 0, "verified": 0, "needs_tweak": 0, "draft": 0, "with_overrides": 0}
    dirty = False
    for spec in bp.get("modules", []):
        fname = spec["file"]
        glb = MOD_DIR / fname
        on_disk = glb.exists()
        sha10 = hashlib.sha1(glb.read_bytes()).hexdigest()[:10] if on_disk else None
        kb = round(glb.stat().st_size / 1024.0, 1) if on_disk else 0.0
        mrec = man_mods.setdefault(fname, {"status": "draft", "note": "", "tris": 0, "objects": 0})
        if sha10 and mrec.get("hash") != sha10:
            mrec["hash"] = sha10
            mrec["size_kb"] = kb
            dirty = True
        status = mrec.get("status", "draft")
        if status not in ("verified", "needs_tweak", "draft"):
            status = "draft"
        has_ov = fname in ov_mods and bool(ov_mods[fname])
        counts["total"] += 1
        counts[status] += 1
        if has_ov:
            counts["with_overrides"] += 1
        items.append({
            **spec,
            "on_disk": on_disk,
            "hash": sha10,
            "size_kb": kb,
            "tris": mrec.get("tris", 0),
            "objects": mrec.get("objects", 0),
            "status": status,
            "note": mrec.get("note", ""),
            "has_override": has_ov,
            "override": ov_mods.get(fname, None),
        })
    if dirty:
        man["updated_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        write_json(MAN_PATH, man)

    return {
        "ok": True,
        "counts": counts,
        "calibration": bp.get("calibration", {}),
        "levels_m": bp.get("levels_m", {}),
        "walkable_zones": bp.get("walkable_zones", []),
        "photo_pins": bp.get("photo_pins", []),
        "modules": items,
        "overrides": ov_mods,
    }


class StudioHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def end_headers(self):
        # Always avoid stale local browser cache during architectural fine-tuning!
        self.send_header("Cache-Control", "no-store, must-revalidate")
        super().end_headers()

    def _send_json(self, payload, status=200):
        body = json.dumps(payload, indent=2).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path in ("/", ""):
            self.send_response(302)
            self.send_header("Location", "/studio/")
            self.end_headers()
            return
        if parsed.path == "/api/catalog":
            self._send_json(build_catalog())
            return
        super().do_GET()

    def do_POST(self):
        parsed = urlparse(self.path)
        n = int(self.headers.get("Content-Length", "0") or "0")
        raw = self.rfile.read(n) if n > 0 else b"{}"
        try:
            body = json.loads(raw.decode("utf-8"))
        except Exception:
            self._send_json({"ok": False, "error": "Invalid JSON"}, 400)
            return

        fname = str(body.get("file", "")).strip()
        if not fname.endswith(".glb") or "/" in fname or ".." in fname:
            self._send_json({"ok": False, "error": "Invalid module filename"}, 400)
            return

        if parsed.path == "/api/save_override":
            ov = read_json(OV_PATH, {"version": 2, "modules": {}})
            ov.setdefault("modules", {})
            clean = {
                "dx": round(float(body.get("dx", 0.0)), 3),
                "dy": round(float(body.get("dy", 0.0)), 3),
                "dz": round(float(body.get("dz", 0.0)), 3),
                "yawDeg": round(float(body.get("yawDeg", 0.0)), 2),
                "scale": round(float(body.get("scale", 1.0)), 4),
                "scaleY": round(float(body.get("scaleY", 1.0)), 4),
                "visible": bool(body.get("visible", True)),
            }
            ov["modules"][fname] = clean
            ov["updated_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
            write_json(OV_PATH, ov)
            self._send_json({"ok": True, "file": fname, "override": clean, "catalog": build_catalog()})
            return

        if parsed.path == "/api/reset_override":
            ov = read_json(OV_PATH, {"version": 2, "modules": {}})
            ov.setdefault("modules", {}).pop(fname, None)
            ov["updated_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
            write_json(OV_PATH, ov)
            self._send_json({"ok": True, "file": fname, "catalog": build_catalog()})
            return

        if parsed.path == "/api/save_review":
            status = str(body.get("status", "draft"))
            if status not in ("draft", "needs_tweak", "verified"):
                status = "draft"
            note = str(body.get("note", ""))[:400]
            man = read_json(MAN_PATH, {"version": 2, "modules": {}})
            rec = man.setdefault("modules", {}).setdefault(fname, {})
            rec["status"] = status
            rec["note"] = note
            man["updated_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
            write_json(MAN_PATH, man)
            self._send_json({"ok": True, "file": fname, "status": status, "note": note, "catalog": build_catalog()})
            return

        self._send_json({"ok": False, "error": "Unknown API endpoint"}, 404)


class ReusableThreadingHTTPServer(ThreadingHTTPServer):
    allow_reuse_address = True


def main():
    base_port = int(os.environ.get("PORT", "8095"))
    httpd = None
    port = base_port
    for candidate in range(base_port, base_port + 20):
        try:
            httpd = ReusableThreadingHTTPServer(("127.0.0.1", candidate), StudioHandler)
            port = candidate
            break
        except OSError as e:
            if e.errno == 98:
                continue
            raise
    if httpd is None:
        raise RuntimeError(f"No free port found in {base_port}..{base_port + 19}")
    if port != base_port:
        print(f"[Notice] Port {base_port} was already in use — switched cleanly to port {port}!")
    print(f"==============================================================")
    print(f" NUST 5D v2 — 100% Offline Architectural Studio & WebXR Server")
    print(f"==============================================================")
    print(f"  Studio (Satellite Match & Fine-Tune): http://127.0.0.1:{port}/studio/")
    print(f"  Walkthrough / VR (Restricted Zone)  : http://127.0.0.1:{port}/viewer/")
    print(f"  Press Ctrl+C to stop.")
    print(f"==============================================================")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped cleanly.")


if __name__ == "__main__":
    main()
