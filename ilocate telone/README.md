# iLocate TelOne — LTE RF Diagnostics, TCP BBR & Download Resilience Kit

Systematic RF and Linux networking investigation into **TelOne Blaze LTE (Band 20, 800 MHz)** performance on a **Cudy LT500 V2.0** (`Quectel EC200A` modem, fixed indoor omni antennas), plus reusable Linux TCP **BBR** tuning, segmented downloading, and 5-dimension benchmarking tools.

---

## 1. Root-Cause Findings (Verified by Live RF & Network Telemetry)

### Hardware & Radio Profile
- **Router / Modem:** Cudy `LT500 V2.0` (OpenWrt LuCI, FW `2.5.43`), internal **Quectel `EC200A`** LTE Cat-4 modem, fixed omni-directional indoor antennas.
- **Carrier Spectrum:** TelOne Blaze LTE (`MCC 648`, `MNC 06`), **Band 20 (`800 MHz` FDD)**, **`EARFCN 6350`**, **`20 MHz` DL / `20 MHz` UL** channel bandwidth.
- **Local Wi-Fi & MTU:** `5 GHz` Wi-Fi (`866 Mbps`, `~2.4 ms` to router, `0%` loss) and clean `MTU 1500` — local Wi-Fi and DNS (`~40 ms`) are **not** the bottleneck.

### Why "5 Full Bars" Near the Roof Still Crawls During Peak Hours
1. **3-Way Co-Channel Interference on `EARFCN 6350`:**
   `AT+QENG="servingcell"` and `AT+QENG="neighbourcell"` revealed **three overlapping TelOne cells** hitting the indoor omni antennas simultaneously on the exact same frequency (`6350`):
   - **Serving cell (`PCI 11`)**: `RSRP -80 dBm` (5/5 full bars), `RSRQ -14 to -15 dB`, **`SINR -2 to -4 dB`**
   - **Adjacent sector (`PCI 10`)**: `RSRP -87 dBm` (only `7 dB` lower — sector boundary overlap)
   - **Neighboring tower (`PCI 149`)**: `RSRP -87 dBm` (also only `7 dB` lower)
   Because all three transmit on `800 MHz` (`37.5 cm` wavelength, which penetrates indoor brick walls easily), indoor repositioning with omni antennas could not isolate a clean positive-SINR spot during peak load.
2. **Active Neighbor Load Drives Time-of-Day Swings:**
   - **Peak evening (~23:00–23:30):** Competing traffic on all three cells pushes `SINR` negative (`-4 dB`), idle ping spikes to **`196–204 ms` avg (`277–342 ms` max, `85–113 ms` jitter)**, and single-stream downloads collapse to **`0.11–2.53 Mbps`**.
   - **Off-peak night / early morning (~00:36 & ~06:00):** Neighbor traffic drops → idle ping cleans up to **`44.6 ms` (`7.7 ms` jitter)**, loaded bufferbloat stays low (`50.7 ms`), upload hits **`5.25 Mbps`**, 4-stream download reaches **`8.16 Mbps`** (and up to **`~15 Mbps`** around 06:00).
3. **Why Single-File Downloads Decay from `2 Mbps` → `48 KB/s` (and Jump Back on Pause/Resume):**
   Two mechanisms combine on long-lived single TCP connections:
   - **Per-flow burst-then-throttle shaping** on CGNAT (fresh TCP flows get an initial burst bucket, then sustained single flows get throttled; Pause/Resume opens a fresh TCP socket via HTTP `Range`).
   - **Linux TCP `cubic` congestion-window collapse** on LTE jitter/retransmissions (one stream stalls at `~48 KB/s` and fails to recover, whereas our live test measured **`8.16 Mbps` across 4 parallel streams vs `2.94 Mbps` on 1 stream — a 2.8× gap**).

---

## 2. LTE Signal Cheat Sheet (Watch `SINR`, Not Bars!)

| Metric | Poor / Jammed | Usable | Good / Fast |
|---|---|---|---|
| **`SINR` (#1 Priority)** | `< 0 dB` (to `+6 dB` weak) | `+7` to `+12 dB` | **`+13` to `+20+ dB`** |
| **`RSRQ` (#2 Priority)** | `-14 dB` or worse | `-11` to `-13 dB` | **`-6` to `-10 dB`** |
| **`RSRP` (Signal Bars)** | `< -110 dBm` | `-99` to `-109 dBm` | `-80` to `-98 dBm` |

*Rule:* A 2-bar spot (`RSRP -98`, `SINR +15`) consistently outperforms a 5-bar spot (`RSRP -80`, `SINR -2`).

### Useful Read-Only Cudy / Quectel `EC200A` AT Commands
```text
ATI                        # Modem hardware & firmware revision
AT+QENG="servingcell"      # Active Cell ID, PCI, EARFCN, Band, RSRP, RSRQ, RSSI, SINR
AT+QENG="neighbourcell"    # Competing neighboring cells on the same frequency
AT+QNWLOCK="common/4g",0   # Ensure automatic cell selection (no stale lock)
```

---

## 3. Software Takeaway & Toolkit (Included in This Folder)

### A. Enable Persistent Google TCP `BBR` + Fair Queue (`fq`)
Replaces Linux Mint's default `cubic + fq_codel` with `bbr + fq` (both `tcp_bbr` and `sch_fq` are already built into kernel `6.8.0-151-generic`), preventing single-stream TCP collapses during LTE jitter spikes:
```bash
./enable-bbr.sh
```
To roll back to Linux Mint defaults anytime:
```bash
./revert-bbr.sh
```

### B. Multi-Stream Auto-Resuming Downloads (`aria2c`)
Automates Pause/Resume and splits large downloads into 8 parallel byte-range chunks (reconnecting any chunk that stalls below `80 KB/s`):
```bash
./fast-dl.sh "https://example.com/large-file.iso"
```

### C. 5-Dimension Benchmark & History Logger
Measures idle ping/jitter, 1-stream download, loaded bufferbloat ping, 4-stream parallel download, and upload speed, appending results to `logs/benchmarks.csv`:
```bash
python3 probe.py "after-bbr-night"
```

---

## 4. Future Hardware Option (If Daytime Speed Becomes Essential)
Because `800 MHz` penetrates indoor walls from all directions, indoor omni placement cannot isolate one tower during daytime peak hours. The only physical upgrade that beats 3-tower `800 MHz` interference is **directionality**:
- **Lowest-cost option (for fixed-antenna Cudy LT500):** Mount the router inside a small weatherproof **IP65 plastic junction box** high under the roof eaves facing the known fast outdoor direction (so the house wall shields the rear 180°), powered over a single Cat5e Ethernet cable via a **12V Passive PoE injector/splitter**.
- **Alternative:** Upgrade to an LTE router with external **SMA MIMO ports** paired with a real **800 MHz directional antenna** (Yagi / LPDA / parabolic grid).

