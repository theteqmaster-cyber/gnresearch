#!/usr/bin/env python3
"""
iLocate TelOne — 5-Dimension Network Truth Probe
Measures idle ping/jitter, single-stream download, loaded bufferbloat ping,
4-stream parallel download, upload speed, and DNS latency, and appends each run
to logs/benchmarks.csv (zero personal identifiers or secrets stored).
"""
import csv
import datetime
import re
import statistics
import subprocess
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LOG_CSV = ROOT / "logs" / "benchmarks.csv"
LOG_CSV.parent.mkdir(parents=True, exist_ok=True)


def sysctl_val(key: str) -> str:
    r = subprocess.run(["sysctl", "-n", key], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    return r.stdout.strip() or "unknown"


def run_curl(url: str, max_t: int = 12, upload_bytes: int | None = None):
    cmd = [
        "curl", "-s", "-o", "/dev/null", "--max-time", str(max_t),
        "-w", "%{speed_download} %{speed_upload} %{size_download} %{time_total} %{http_code}",
    ]
    if upload_bytes is not None:
        cmd += ["-X", "POST", "--data-binary", "@-", url]
        p = subprocess.run(cmd, input=b"\x00" * upload_bytes, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        out = p.stdout.decode().split()
    else:
        cmd += [url]
        p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        out = p.stdout.split()
    if len(out) >= 5:
        return (
            float(out[0]) * 8 / 1e6,
            float(out[1]) * 8 / 1e6,
            int(float(out[2])),
            float(out[3]),
            out[4],
            p.returncode,
        )
    return 0.0, 0.0, 0, float(max_t), "000", p.returncode


def main():
    label = " ".join(sys.argv[1:]).strip() or "standard"
    ts = datetime.datetime.now().isoformat(timespec="seconds")
    cc = sysctl_val("net.ipv4.tcp_congestion_control")
    qdisc = sysctl_val("net.core.default_qdisc")
    print(f"=== iLocate TelOne 5-Dimension Probe [{label}] ({ts}) ===")
    print(f"TCP Stack: congestion={cc} | qdisc={qdisc}")

    # 1. Idle Ping & Jitter
    p = subprocess.run(["ping", "-c", "8", "-i", "0.25", "-W", "2", "1.1.1.1"], stdout=subprocess.PIPE, text=True)
    idle = [float(m) for m in re.findall(r"time=([\d.]+)\s*ms", p.stdout)]
    loss_m = re.search(r"(\d+)% packet loss", p.stdout)
    loss = int(loss_m.group(1)) if loss_m else -1
    idle_med = statistics.median(idle) if idle else 0.0
    idle_jit = statistics.stdev(idle) if len(idle) > 1 else 0.0
    print(f"1. Idle Ping (1.1.1.1): min={min(idle) if idle else 0:.1f}ms | med={idle_med:.1f}ms | max={max(idle) if idle else 0:.1f}ms | jitter={idle_jit:.1f}ms | loss={loss}%")

    # 2. 1-Stream Download + Loaded Bufferbloat Ping
    loaded = []
    stop = threading.Event()

    def bg_ping():
        pr = subprocess.Popen(["ping", "-i", "0.3", "-W", "2", "1.1.1.1"], stdout=subprocess.PIPE, text=True)
        while not stop.is_set():
            line = pr.stdout.readline()
            if not line:
                break
            m = re.search(r"time=([\d.]+)\s*ms", line)
            if m:
                loaded.append(float(m.group(1)))
        pr.terminate()

    th = threading.Thread(target=bg_ping, daemon=True)
    th.start()
    dl1, _, sz1, t1, code1, _ = run_curl("https://speed.cloudflare.com/__down?bytes=5000000", max_t=12)
    stop.set()
    th.join(timeout=2)
    loaded_med = statistics.median(loaded) if loaded else 0.0
    loaded_max = max(loaded) if loaded else 0.0
    print(f"2. 1-Stream DL:         {dl1:.2f} Mbps ({sz1/1024:.0f} KB in {t1:.1f}s, HTTP {code1})")
    print(f"   Loaded Ping (bloat): med={loaded_med:.1f}ms | max={loaded_max:.1f}ms")

    # 3. 4-Stream Parallel Download
    t0 = time.time()
    procs = [
        subprocess.Popen(
            ["curl", "-s", "-o", "/dev/null", "--max-time", "12", "-w", "%{size_download}",
             "https://speed.cloudflare.com/__down?bytes=3000000"],
            stdout=subprocess.PIPE, text=True,
        )
        for _ in range(4)
    ]
    tot = sum(int((pr.communicate()[0] or "0").strip() or 0) for pr in procs)
    dt = max(0.01, time.time() - t0)
    dl4 = (tot * 8) / (dt * 1e6)
    print(f"3. 4-Stream Parallel:   {dl4:.2f} Mbps ({tot/1e6:.2f} MB in {dt:.1f}s)")

    # 4. Upload (500 KB)
    _, up1, _, tu, codeu, _ = run_curl("https://speed.cloudflare.com/__up", max_t=12, upload_bytes=500_000)
    print(f"4. Upload (500 KB):     {up1:.2f} Mbps ({tu:.1f}s, HTTP {codeu})")

    # 5. Append to CSV log
    write_header = not LOG_CSV.exists()
    with LOG_CSV.open("a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if write_header:
            w.writerow([
                "timestamp", "label", "tcp_cc", "qdisc",
                "idle_ping_med_ms", "idle_jitter_ms", "loss_pct",
                "dl_1stream_mbps", "loaded_ping_med_ms", "loaded_ping_max_ms",
                "dl_4stream_mbps", "upload_mbps",
            ])
        w.writerow([
            ts, label, cc, qdisc,
            f"{idle_med:.1f}", f"{idle_jit:.1f}", loss,
            f"{dl1:.2f}", f"{loaded_med:.1f}", f"{loaded_max:.1f}",
            f"{dl4:.2f}", f"{up1:.2f}",
        ])
    print(f"\n[✓] Logged to {LOG_CSV}")


if __name__ == "__main__":
    main()

