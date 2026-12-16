#!/usr/bin/env python3
"""
Latitude Control Desk — Local Visual Migration Cockpit (Port 8787)
- Real actual truth telemetry: live kernel NIC TX bytes + live target 512 GB df bytes
- Clean Pause / Resume rsync with zero progress-bar lies
- 1-click Ethernet setup, Pass 1, Pass 2 (DB-safe), Make Bootable (UEFI GRUB),
  7-Point 100% Truth Verifier, and Safe Unmount
- Serves read-only /scripts/* & /pubkey over direct Ethernet (10.77.0.2), while
  restricting all control endpoints strictly to localhost (127.0.0.1).
"""

import collections
import json
import os
import re
import shlex
import shutil
import signal
import subprocess
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
RUNTIME_DIR = BASE_DIR / ".runtime"
KEY_FILE = RUNTIME_DIR / "mig_id_ed25519"
SAFE_KEY_FILE = Path("/tmp/lcd_mig_id_ed25519")
PUBKEY_FILE = RUNTIME_DIR / "mig_id_ed25519.pub"
EXCLUDES_FILE = BASE_DIR / "excludes.txt"
PORT = int(os.environ.get("LCD_PORT", "8787"))
HP_IP = "10.77.0.1"
TARGET_IP = "10.77.0.2"
TARGET_HOST = f"root@{TARGET_IP}"

RUNTIME_DIR.mkdir(parents=True, exist_ok=True)


def detect_wired_iface() -> str:
    if Path("/sys/class/net/enp1s0").is_dir():
        return "enp1s0"
    net_dir = Path("/sys/class/net")
    for p in sorted(net_dir.iterdir()):
        if p.name == "lo":
            continue
        if (p / "device").is_dir() and not (p / "wireless").is_dir():
            return p.name
    return "enp1s0"


def read_sys_str(path: str, default: str = "") -> str:
    try:
        return Path(path).read_text().strip()
    except Exception:
        return default


def get_iface_ipv4(iface: str) -> str:
    try:
        out = subprocess.check_output(["ip", "-o", "-4", "addr", "show", "dev", iface], text=True, timeout=2)
        m = re.search(r"inet\s+([0-9.]+/\d+)", out)
        return m.group(1) if m else ""
    except Exception:
        return ""


def get_source_disk_truth() -> dict:
    try:
        out = subprocess.check_output(["df", "-B1", "--output=size,used,avail", "/"], text=True, timeout=3)
        sz, used, avail = [int(x) for x in out.strip().splitlines()[-1].split()]
        # Subtract 2 GB /swapfile (recreated on target) + apt cache for honest target expectation
        swap_bytes = 0
        try:
            swap_bytes = Path("/swapfile").stat().st_size
        except Exception:
            pass
        expected = max(1, used - swap_bytes)
        return {
            "size_bytes": sz,
            "used_bytes": used,
            "avail_bytes": avail,
            "swap_excluded_bytes": swap_bytes,
            "expected_sync_bytes": expected,
        }
    except Exception:
        return {"size_bytes": 0, "used_bytes": 0, "avail_bytes": 0, "swap_excluded_bytes": 0, "expected_sync_bytes": 1}


class MigrationController:
    def __init__(self):
        self.lock = threading.RLock()
        self.iface = detect_wired_iface()
        self.state = "idle"  # idle | syncing_p1 | paused | syncing_p2 | making_bootable | verifying | done | error
        self.active_proc: subprocess.Popen | None = None
        self.active_task: str = ""
        self.current_file: str = ""
        self.rsync_progress_line: str = ""
        self.files_transferred: int = 0
        self.last_error: str = ""
        self.started_at: float = 0.0
        self.logs: collections.deque[str] = collections.deque(maxlen=400)

        # Live target & wire telemetry
        self.ping_ok: bool = False
        self.ssh_ok: bool = False
        self.target_mounted: bool = False
        self.target_disk: dict = {}
        self.wire_mb_s: float = 0.0
        self.disk_mb_s: float = 0.0
        self._last_tx_bytes: int = 0
        self._last_tx_wall: float = 0.0
        self._disk_samples: collections.deque[tuple[float, int]] = collections.deque(maxlen=15)

        # Pass completion flags & 7-point verifier result
        self.pass1_done: bool = False
        self.pass2_done: bool = False
        self.bootable_done: bool = False
        self.unmounted: bool = False
        self.verify_report: dict | None = None

        self.log("Latitude Control Desk initialized. Source '/' will be read strictly read-only.")
        threading.Thread(target=self._telemetry_loop, daemon=True).start()

    def log(self, msg: str):
        ts = time.strftime("%H:%M:%S")
        line = f"[{ts}] {msg}"
        with self.lock:
            self.logs.append(line)

    def _ensure_safe_key(self) -> Path:
        """Mirror key to a space-free /tmp path (0600) so rsync -e never splits on spaces in folder name."""
        if KEY_FILE.is_file():
            try:
                if (not SAFE_KEY_FILE.is_file()) or SAFE_KEY_FILE.read_bytes() != KEY_FILE.read_bytes():
                    shutil.copy2(KEY_FILE, SAFE_KEY_FILE)
                    os.chmod(SAFE_KEY_FILE, 0o600)
                return SAFE_KEY_FILE
            except Exception:
                pass
        return KEY_FILE

    def _ssh_opts(self, fast_cipher: bool = False) -> list[str]:
        kpath = self._ensure_safe_key()
        opts = [
            "-i", str(kpath),
            "-o", "StrictHostKeyChecking=no",
            "-o", "UserKnownHostsFile=/dev/null",
            "-o", "BatchMode=yes",
            "-o", "ConnectTimeout=3",
        ]
        if fast_cipher:
            opts += ["-c", "aes128-gcm@openssh.com"]
        return opts

    def _telemetry_loop(self):
        while True:
            try:
                # 1. Real kernel NIC TX throughput
                tx = int(read_sys_str(f"/sys/class/net/{self.iface}/statistics/tx_bytes", "0") or 0)
                now = time.monotonic()
                if self._last_tx_wall > 0 and now > self._last_tx_wall and tx >= self._last_tx_bytes:
                    mb_s = (tx - self._last_tx_bytes) / (now - self._last_tx_wall) / (1024 * 1024)
                    with self.lock:
                        self.wire_mb_s = round(mb_s, 2)
                self._last_tx_bytes = tx
                self._last_tx_wall = now

                # 2. Ping & Target 512 GB SSD real disk truth via SSH
                ping_ok = subprocess.run(
                    ["ping", "-c", "1", "-W", "1", TARGET_IP],
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                ).returncode == 0

                ssh_ok = False
                mounted = False
                tdisk = {}
                if ping_ok and KEY_FILE.is_file():
                    probe = (
                        "if mountpoint -q /mnt/target512; then "
                        "  echo MOUNTED=1; "
                        "  echo EFI_MNT=$(mountpoint -q /mnt/target512/boot/efi && echo 1 || echo 0); "
                        "  RP=$(findmnt -n -o SOURCE /mnt/target512); "
                        "  EP=$(findmnt -n -o SOURCE /mnt/target512/boot/efi 2>/dev/null || true); "
                        "  echo ROOT_PART=$RP; "
                        "  echo EFI_PART=$EP; "
                        "  echo ROOT_UUID=$(blkid -s UUID -o value \"$RP\" 2>/dev/null || true); "
                        "  echo EFI_UUID=$(blkid -s UUID -o value \"$EP\" 2>/dev/null || true); "
                        "  echo DF=$(df -B1 --output=size,used,avail /mnt/target512 | tail -n 1); "
                        "else echo MOUNTED=0; fi"
                    )
                    p = subprocess.run(
                        ["ssh"] + self._ssh_opts() + [TARGET_HOST, probe],
                        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, timeout=5,
                    )
                    if p.returncode == 0:
                        ssh_ok = True
                        kv = {}
                        for ln in p.stdout.splitlines():
                            if "=" in ln:
                                k, v = ln.split("=", 1)
                                kv[k.strip()] = v.strip()
                        if kv.get("MOUNTED") == "1":
                            mounted = True
                            parts = (kv.get("DF") or "0 0 0").split()
                            sz, used, avail = [int(x) for x in parts[:3]] if len(parts) >= 3 else (0, 0, 0)
                            tdisk = {
                                "root_part": kv.get("ROOT_PART", ""),
                                "efi_part": kv.get("EFI_PART", ""),
                                "efi_mounted": kv.get("EFI_MNT") == "1",
                                "root_uuid": kv.get("ROOT_UUID", ""),
                                "efi_uuid": kv.get("EFI_UUID", ""),
                                "size_bytes": sz,
                                "used_bytes": used,
                                "avail_bytes": avail,
                            }
                            self._disk_samples.append((now, used))
                            if len(self._disk_samples) >= 2:
                                t0, u0 = self._disk_samples[0]
                                if now > t0 and used >= u0:
                                    self.disk_mb_s = round((used - u0) / (now - t0) / (1024 * 1024), 2)

                with self.lock:
                    self.ping_ok = ping_ok
                    self.ssh_ok = ssh_ok
                    self.target_mounted = mounted
                    if mounted:
                        self.target_disk = tdisk
                        self.unmounted = False
            except Exception:
                pass
            time.sleep(2.0)

    def setup_ethernet(self) -> dict:
        self.log("Running 01_hp_setup_ethernet.sh...")
        p = subprocess.run(
            ["bash", str(BASE_DIR / "01_hp_setup_ethernet.sh"), self.iface],
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=20,
        )
        for ln in p.stdout.splitlines():
            if ln.strip():
                self.log(ln)
        return {"ok": p.returncode == 0, "output": p.stdout}

    def start_sync(self, final_pass: bool = False) -> dict:
        with self.lock:
            if self.active_proc is not None and self.active_proc.poll() is None:
                return {"ok": False, "error": f"Task '{self.active_task}' is already running."}
            if not self.ssh_ok or not self.target_mounted:
                return {"ok": False, "error": "Spare Latitude /mnt/target512 is not mounted & reachable over SSH yet."}
            self.state = "syncing_p2" if final_pass else "syncing_p1"
            self.active_task = "Pass 2 Final Delta Sync" if final_pass else "Pass 1 Full OS Sync"
            self.last_error = ""
            self.started_at = time.time()
            self.verify_report = None

        threading.Thread(target=self._run_sync_worker, args=(final_pass,), daemon=True).start()
        return {"ok": True, "state": self.state}

    def _run_sync_worker(self, final_pass: bool):
        apache_stopped = False
        try:
            if final_pass:
                self.log("=== PASS 2: FINAL CONSISTENCY DELTA SYNC (--delete) ===")
                if subprocess.run(["systemctl", "is-active", "--quiet", "apache2"]).returncode == 0:
                    self.log("Pausing apache2 briefly for crash-consistent SQLite databases...")
                    subprocess.run(["systemctl", "stop", "apache2"], timeout=15)
                    apache_stopped = True
            else:
                self.log("=== PASS 1: LIVE RESUMABLE FULL OS SYNC (HP / -> 512 GB SSD) ===")

            ssh_cmd = "ssh " + " ".join(shlex.quote(x) for x in self._ssh_opts(fast_cipher=True))
            cmd = [
                "rsync", "-aAXHS", "--numeric-ids", "--one-file-system", "--partial",
                "--compress", "--compress-choice=zstd", "--compress-level=1",
                "--info=progress2", "--out-format=FILE::%n",
                f"--exclude-from={EXCLUDES_FILE}",
                "-e", ssh_cmd,
            ]
            if final_pass:
                cmd.append("--delete")
            cmd += ["/", f"{TARGET_HOST}:/mnt/target512/"]

            proc = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
            )
            with self.lock:
                self.active_proc = proc

            buf = ""
            assert proc.stdout is not None
            while True:
                ch = proc.stdout.read(1)
                if not ch:
                    break
                if ch in ("\r", "\n"):
                    line = buf.strip()
                    buf = ""
                    if not line:
                        continue
                    if line.startswith("FILE::"):
                        fpath = line[6:].strip()
                        with self.lock:
                            self.current_file = "/" + fpath.lstrip("/")
                            self.files_transferred += 1
                    elif "%" in line and ("/s" in line or "xfr#" in line):
                        with self.lock:
                            self.rsync_progress_line = line
                    else:
                        self.log(line)
                else:
                    buf += ch

            rc = proc.wait()
            with self.lock:
                was_paused = (self.state == "paused")
                self.active_proc = None

            if was_paused:
                self.log("Sync paused cleanly. All transferred data is safe on the 512 GB SSD — click Resume anytime.")
                return

            if rc in (0, 24):
                # Sync /boot/efi on Pass 1 as well
                if not final_pass:
                    self.log("Syncing /boot/efi partition...")
                    subprocess.run(
                        ["rsync", "-rltD", "--no-perms", "--no-owner", "--no-group", "-e", ssh_cmd,
                         "/boot/efi/", f"{TARGET_HOST}:/mnt/target512/boot/efi/"],
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                    )
                with self.lock:
                    if final_pass:
                        self.pass2_done = True
                    else:
                        self.pass1_done = True
                    self.state = "idle"
                    self.current_file = ""
                self.log(f"[OK] {'Pass 2 Final Delta Sync' if final_pass else 'Pass 1 Full OS Sync'} finished cleanly (rc={rc})!")
            else:
                with self.lock:
                    self.state = "error"
                    self.last_error = f"rsync exited with code {rc}"
                self.log(f"[ERROR] rsync exited with code {rc}")
        except Exception as e:
            with self.lock:
                self.state = "error"
                self.last_error = str(e)
                self.active_proc = None
            self.log(f"[ERROR] Sync failed: {e}")
        finally:
            if apache_stopped:
                self.log("Restarting apache2 on HP...")
                subprocess.run(["systemctl", "start", "apache2"], timeout=15)

    def pause_sync(self) -> dict:
        with self.lock:
            proc = self.active_proc
            if proc is None or proc.poll() is not None:
                return {"ok": False, "error": "No active sync to pause."}
            self.state = "paused"
        self.log("Pause requested — stopping rsync cleanly (partial progress preserved)...")
        try:
            proc.send_signal(signal.SIGTERM)
        except Exception:
            pass
        return {"ok": True, "state": "paused"}

    def make_bootable(self) -> dict:
        with self.lock:
            if self.active_proc is not None and self.active_proc.poll() is None:
                return {"ok": False, "error": f"Wait for '{self.active_task}' to finish first."}
            if not self.ssh_ok or not self.target_mounted:
                return {"ok": False, "error": "Target 512 GB SSD not mounted on Spare Latitude."}
            self.state = "making_bootable"
            self.active_task = "Install UEFI GRUB & fstab"
            self.last_error = ""

        def worker():
            try:
                self.log("=== STEP 4: MAKING 512 GB SSD 100% UEFI BOOTABLE ===")
                script_text = (BASE_DIR / "04_latitude_make_bootable.sh").read_text(encoding="utf-8")
                proc = subprocess.Popen(
                    ["ssh"] + self._ssh_opts() + [TARGET_HOST, "bash -s"],
                    stdin=subprocess.PIPE,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                )
                with self.lock:
                    self.active_proc = proc
                assert proc.stdin is not None and proc.stdout is not None
                proc.stdin.write(script_text)
                proc.stdin.close()
                for line in proc.stdout:
                    s = line.rstrip()
                    if s:
                        self.log(s)
                rc = proc.wait()
                with self.lock:
                    self.active_proc = None
                    if rc == 0:
                        self.bootable_done = True
                        self.state = "idle"
                    else:
                        self.state = "error"
                        self.last_error = f"Make Bootable failed (rc={rc})"
            except Exception as e:
                with self.lock:
                    self.active_proc = None
                    self.state = "error"
                    self.last_error = str(e)
                self.log(f"[ERROR] Make Bootable error: {e}")

        threading.Thread(target=worker, daemon=True).start()
        return {"ok": True}

    def run_verifier(self) -> dict:
        with self.lock:
            if self.active_proc is not None and self.active_proc.poll() is None:
                return {"ok": False, "error": f"Wait for '{self.active_task}' to finish first."}
            if not self.ssh_ok or not self.target_mounted:
                return {"ok": False, "error": "Target 512 GB SSD must be mounted to verify."}
            self.state = "verifying"
            self.active_task = "7-Point 100% Truth Verifier"
            self.last_error = ""

        def worker():
            try:
                self.log("=== STEP 5: RUNNING 7-POINT REAL TRUTH VERIFIER ===")
                proc = subprocess.Popen(
                    ["bash", str(BASE_DIR / "05_verify_migration.sh"), "--json"],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                )
                with self.lock:
                    self.active_proc = proc
                out, err = proc.communicate(timeout=450)
                with self.lock:
                    self.active_proc = None
                try:
                    rep = json.loads(out)
                except Exception:
                    rep = {"ok": False, "score_pct": 0, "passed": 0, "total": 7, "checks": [], "raw_error": (err or out)[:500]}
                with self.lock:
                    self.verify_report = rep
                    self.state = "done" if rep.get("ok") else "idle"
                self.log(f"Verifier complete: {rep.get('passed', 0)}/{rep.get('total', 7)} checks passed ({rep.get('score_pct', 0)}%).")
            except Exception as e:
                with self.lock:
                    self.active_proc = None
                    self.state = "error"
                    self.last_error = str(e)
                self.log(f"[ERROR] Verifier error: {e}")

        threading.Thread(target=worker, daemon=True).start()
        return {"ok": True}

    def safe_unmount(self) -> dict:
        with self.lock:
            if self.active_proc is not None and self.active_proc.poll() is None:
                return {"ok": False, "error": "Cannot unmount while a task is running."}
        self.log("Flushing buffers (sync) & safely unmounting /mnt/target512 on Spare Latitude...")
        cmd = "sync && umount /mnt/target512/boot/efi && umount /mnt/target512 && sync && echo UNMOUNT_OK"
        p = subprocess.run(
            ["ssh"] + self._ssh_opts() + [TARGET_HOST, cmd],
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=60,
        )
        ok = "UNMOUNT_OK" in p.stdout
        with self.lock:
            if ok:
                self.unmounted = True
                self.target_mounted = False
        self.log("[OK] 512 GB SSD cleanly unmounted! Safe to power off Spare Latitude and swap drive." if ok else f"[ERROR] Unmount failed: {p.stdout}")
        return {"ok": ok, "output": p.stdout}

    def snapshot(self) -> dict:
        src = get_source_disk_truth()
        carrier = read_sys_str(f"/sys/class/net/{self.iface}/carrier", "0") == "1"
        speed_mbps = read_sys_str(f"/sys/class/net/{self.iface}/speed", "0")
        hp_ip = get_iface_ipv4(self.iface)

        with self.lock:
            t_used = int(self.target_disk.get("used_bytes", 0))
            t_size = int(self.target_disk.get("size_bytes", 0))
            t_avail = int(self.target_disk.get("avail_bytes", 0))
            expected = int(src.get("expected_sync_bytes", 1))
            raw_pct = (t_used / max(1, expected)) * 100.0 if t_used > 0 else 0.0
            # Never claim 100% until 7-point verifier confirms 100% truth!
            if self.verify_report and self.verify_report.get("ok"):
                true_pct = 100.0
            elif self.pass2_done or self.pass1_done:
                true_pct = min(99.5, round(raw_pct, 1))
            else:
                true_pct = min(99.0, round(raw_pct, 1))

            # Honest ETA based on real measured throughput
            rem_bytes = max(0, expected - t_used)
            eff_mb_s = self.disk_mb_s if self.disk_mb_s >= 0.5 else (self.wire_mb_s if self.wire_mb_s >= 0.5 else 0.0)
            eta_sec = int(rem_bytes / (eff_mb_s * 1024 * 1024)) if eff_mb_s > 0.2 and self.state.startswith("syncing") else None

            return {
                "ok": True,
                "state": self.state,
                "active_task": self.active_task,
                "last_error": self.last_error,
                "ethernet": {
                    "iface": self.iface,
                    "carrier": carrier,
                    "speed_mbps": speed_mbps,
                    "hp_ip": hp_ip,
                    "target_ip": TARGET_IP,
                    "ping_ok": self.ping_ok,
                    "ssh_ok": self.ssh_ok,
                    "wire_mb_s": self.wire_mb_s,
                    "disk_mb_s": self.disk_mb_s,
                },
                "source": src,
                "target": {
                    "mounted": self.target_mounted,
                    "unmounted": self.unmounted,
                    "size_bytes": t_size,
                    "used_bytes": t_used,
                    "avail_bytes": t_avail,
                    "root_part": self.target_disk.get("root_part", ""),
                    "efi_part": self.target_disk.get("efi_part", ""),
                    "root_uuid": self.target_disk.get("root_uuid", ""),
                    "efi_uuid": self.target_disk.get("efi_uuid", ""),
                },
                "progress": {
                    "true_pct": true_pct,
                    "eta_sec": eta_sec,
                    "current_file": self.current_file,
                    "rsync_line": self.rsync_progress_line,
                    "files_transferred": self.files_transferred,
                },
                "milestones": {
                    "eth_ready": bool(hp_ip.startswith(HP_IP)) and PUBKEY_FILE.is_file(),
                    "target_ready": self.ssh_ok and self.target_mounted,
                    "pass1_done": self.pass1_done,
                    "pass2_done": self.pass2_done,
                    "bootable_done": self.bootable_done,
                    "verified_100": bool(self.verify_report and self.verify_report.get("ok")),
                    "unmounted": self.unmounted,
                },
                "verify_report": self.verify_report,
                "logs": list(self.logs)[-120:],
            }


ctrl = MigrationController()


class DeskHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        pass

    def _is_local(self) -> bool:
        ip = self.client_address[0]
        return ip in ("127.0.0.1", "::1", "::ffff:127.0.0.1")

    def _send(self, code: int, ctype: str, data: bytes):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _send_json(self, obj: dict, code: int = 200):
        self._send(code, "application/json; charset=utf-8", json.dumps(obj).encode("utf-8"))

    def do_GET(self):
        path = urllib.parse.urlparse(self.path).path.rstrip("/") or "/"

        # Read-only endpoints exposed to Spare Latitude (10.77.0.2) over direct Ethernet
        if path == "/pubkey":
            if PUBKEY_FILE.is_file():
                self._send(200, "text/plain; charset=utf-8", PUBKEY_FILE.read_bytes())
            else:
                self._send(404, "text/plain", b"Run Step 1 on HP first")
            return

        if path in ("/scripts/02_latitude_prepare_target.sh", "/scripts/04_latitude_make_bootable.sh"):
            fname = path.split("/")[-1]
            fp = BASE_DIR / fname
            if fp.is_file():
                self._send(200, "text/x-shellscript; charset=utf-8", fp.read_bytes())
            else:
                self._send(404, "text/plain", b"Not found")
            return

        # All GUI & API endpoints strictly localhost-only
        if not self._is_local():
            self._send_json({"ok": False, "error": "Control Desk GUI is localhost-only."}, code=403)
            return

        if path == "/":
            self._send(200, "text/html; charset=utf-8", (STATIC_DIR / "index.html").read_bytes())
            return

        if path == "/api/status":
            self._send_json(ctrl.snapshot())
            return

        self._send_json({"ok": False, "error": "Not found"}, code=404)

    def do_POST(self):
        if not self._is_local():
            self._send_json({"ok": False, "error": "Forbidden"}, code=403)
            return
        path = urllib.parse.urlparse(self.path).path.rstrip("/")
        if path == "/api/setup_ethernet":
            self._send_json(ctrl.setup_ethernet())
        elif path == "/api/sync/start":
            self._send_json(ctrl.start_sync(final_pass=False))
        elif path == "/api/sync/final":
            self._send_json(ctrl.start_sync(final_pass=True))
        elif path == "/api/sync/pause":
            self._send_json(ctrl.pause_sync())
        elif path == "/api/make_bootable":
            self._send_json(ctrl.make_bootable())
        elif path == "/api/verify":
            self._send_json(ctrl.run_verifier())
        elif path == "/api/unmount":
            self._send_json(ctrl.safe_unmount())
        else:
            self._send_json({"ok": False, "error": "Unknown action"}, code=404)


class ReusableThreadingHTTPServer(ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True


def main():
    if os.geteuid() != 0:
        print("[WARNING] Run via 'sudo bash launch_control_desk.sh' so Ethernet setup & full-OS rsync have root access.")
    server = ReusableThreadingHTTPServer(("0.0.0.0", PORT), DeskHandler)
    print(f"[LATITUDE CONTROL DESK] Visual GUI -> http://127.0.0.1:{PORT}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()

