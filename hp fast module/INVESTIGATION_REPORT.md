# HP ProBook 450 G6 — Performance & Lag Forensic Report

**Verdict:** It is **not** in your head. Although your **HP ProBook 450 G6** (Intel Core i5-8265U, 4 cores / 8 threads, 16 GB Dual-Channel DDR4) is hardware-wise **~2× faster** in multi-core than your previous **Dell Latitude E7470** (i7-6600U, 2 cores / 4 threads), your HP is currently operating at a **measured 3.24× single-core slowdown** and experiencing **severe disk I/O stalls**.

*Note: All findings below are from direct live system measurements. No persistent system configuration changes were made during this investigation.*

---

## 1. Hardware Reality Check (HP vs. Previous Dell)

| Component | Previous Dell (per `mintDegrade`) | Current HP (Measured Live) | Should HP Be Faster? |
| :--- | :--- | :--- | :--- |
| **Model / BIOS** | Dell Latitude E7470 | HP ProBook 450 G6 (`R71 Ver. 01.19.00`) | Newer platform |
| **CPU** | Intel Core i7-6600U (2C / 4T, 2.60–3.40 GHz) | Intel Core i5-8265U (4C / 8T, 1.60–3.90 GHz) | **Yes (~2× multi-core, +15–30% single-core)** |
| **RAM** | 16 GB | 16 GiB DDR4 Dual-Channel (2× 8 GiB @ 2400 MT/s) | **Yes (Dual-channel verified)** |
| **GPU** | Intel HD 520 | Intel UHD 620 (`i915`, Mesa 25.2.8, Accel: Yes) | **Yes** |
| **Boot / Root Drive** | *(OS migrated from Dell; hostname still `mphatic-Latitude-E7470`)* | `/dev/sdb2`: `HJDK SSD 256GB` (SATA 6 Gbps, **91% full / 22G free**) | **Bottlenecked** |
| **Secondary Drive** | — | `/dev/sda`: `TS256ASTMM1600X` (238.5G SATA, **unmounted**) | Unused |

---

## 2. The 5 Proven Culprits (With Hard Evidence)

### Culprit #1 (Primary): CPU Clamped at 800–900 MHz by `power-saver` Mode
Even though the laptop is **plugged into AC power** (`AC online: 1`, battery charging at 17.75 W, 80–82%), the system power profile is locked to **`power-saver`**.

* **Evidence Observed:**
  * `powerprofilesctl get` $\rightarrow$ `power-saver`
  * `/sys/devices/system/cpu/cpu*/cpufreq/energy_performance_preference` $\rightarrow$ `power`
  * Under load (`load average: 5.38`), all 8 threads stayed clamped at **799–800 MHz** (`21%` of 3.90 GHz).
* **Controlled A/B Benchmark Proof (10M Python loop):**
  * **Current state (`power-saver`):** **`6.226 s`** (CPU stuck at `800–901 MHz`)
  * **Temporary `balanced` test (restored immediately):** **`1.923 s`** (CPU boosted to `3043–3632 MHz`)
  * **Measured Penalty:** Your CPU is running **3.24× slower** than normal!

---

### Culprit #2 (Thermal Warning): High Idle Temps (68–74°C) & Instant 90°C Spike
* **Evidence Observed:**
  * Even while throttled down at **800 MHz**, `x86_pkg_temp` (`thermal_zone13`) sits at **68–73°C** and `B0D4` (`thermal_zone12`) hits **74°C**.
  * During just **1.923 seconds** of boosting to 3.0–3.6 GHz in our A/B test, package temperature immediately jumped to **90.0°C** (TCC Offset = 2°C $\rightarrow$ 98°C max).
* **Why This Matters:**
  * Two things combine here: continuous background load (`load average: 5.38–7.39`) + likely **clogged fan/exhaust vents or aged thermal paste** on the ProBook 450 G6. If you switch out of `power-saver` without also reducing background CPU burn and ensuring airflow, the CPU will hit thermal throttling under sustained work.

---

### Culprit #3 (Storage Bottleneck): Severe Disk I/O Stalls (`io full` = 4.1%–7.2%)
* **Evidence Observed:**
  * `/proc/pressure/io` measured `full avg10=7.21 avg60=6.20` (and `4.11–4.53` at baseline). A healthy SSD should be near `0.00`. This proves **all active tasks froze waiting for disk I/O 4.5%–6.2% of the time**.
  * Root `/` is on **`HJDK SSD 256GB`** (`/dev/sdb2`), which is **91% full** (`200G / 234G` used, `22G` available).
  * Direct benchmark on `/dev/sdb2`:
    * Direct Read (64 MB): **406 MB/s**
    * Direct Sync Write (64 MB): **309 MB/s** initially, dropping to **143 MB/s** on back-to-back write (classic DRAM-less SLC cache exhaustion on a nearly-full SSD)
    * 4K Sync Writes (200 × 4K `dsync`): **2.8 MB/s**
  * Meanwhile, `vm.swappiness` is still **`100`**, and `tracker-miner-fs-3` is still active (`180.7 MB` read in 16 minutes of uptime).

---

### Culprit #4: Crash-Looping Services & 4.6 GB Log Spam Flooding the SSD
* **Evidence Observed:**
  * `/var/log` consumes **4.6 GB** (`syslog` = `796 MB`, `syslog.1` = `774 MB`, `journalctl` = `2.7 GB`).
  * **`ttyd.service`** (`WorkingDirectory=/var/www/html/mstudio` does not exist) **crash-loops every 5 seconds**, accounting for **11,375 of the last 20,000 syslog lines (>56%)**.
  * **`warp-svc.service`** writes continuous large JSON `DEBUG` payloads; **`cloudflared.service`** logs continuous TLS handshake timeouts (and adds `18.85s` to boot); **`csd-power`** logs repeated `enum unrecognised: 17` errors every 30s (Bluetooth headset `T780` status enum); **`ci_network_monitor.py`** (`PID 1196`) logged **20 lines in 1.5 ms** during burst activity.
  * Additionally, heavy background daemons run 24/7 at boot: `apache2`, `mariadb`, `docker`, `containerd`, `ollama`, `v2raya`, `ilearn_daemon.py`, and 4 UDP/mDNS Python beacons.

---

### Culprit #5: Cinnamon Compositor & Blur Shaders Eating Half a CPU Core
* **Evidence Observed:**
  * `cinnamon --replace` used **6m12s** of CPU time in ~20 minutes (`31.4%` continuous CPU); `Xorg` used **4m52s** (`24.5%`).
  * `gsettings` shows `org.cinnamon desktop-effects = true` and `enabled-extensions = ['transparent-panels@germanfr', 'BlurCinnamon@klangman']` — meaning the optimizations written in [mintDegrade/apply_cinnamon_debloat.sh](file:///home/mphatic/Desktop/gnresearch/mintDegrade/apply_cinnamon_debloat.sh) are **not currently active**.

---

## 3. Recommended Action Plan (In Priority Order)

1. **Immediate (0 risk, instant 3× speed jump):** Switch power profile from `power-saver` to `balanced`:
   ```bash
   powerprofilesctl set balanced
   ```
2. **Stop the disk-thrashing & boot/log spam:**
   * Disable the broken crash-looping `ttyd.service` (`sudo systemctl disable --now ttyd.service`) or fix `/var/www/html/mstudio`.
   * Vacuum bloated logs (`sudo journalctl --vacuum-size=200M`) and review `ci_network_monitor.py` / `warp-svc` debug logging.
   * Disable unused heavy startup servers (`docker`, `ollama`, `mariadb`, `apache2`, `cloudflared`, `v2raya`) when coding locally on laptop battery/thermals, and start them only when needed.
3. **Apply your existing Cinnamon & Memory tuning:**
   * Run [mintDegrade/apply_cinnamon_debloat.sh](file:///home/mphatic/Desktop/gnresearch/mintDegrade/apply_cinnamon_debloat.sh) (disables `BlurCinnamon`, `transparent-panels`, desktop animations, and masks `tracker-miner-fs-3`) and set `sudo sysctl vm.swappiness=10`.
4. **Free up space on `/dev/sdb2` (currently 91% full):**
   * Clear old files from `/home/mphatic/Downloads` (`56 GB`) or offload them to your unused second SSD (`/dev/sda`, `TS256ASTMM1600X`). Keeping an SSD under 75–80% used restores write performance and endurance.
5. **Physical Cooling Check (High Priority):**
   * Because idle is 68–73°C and 1.9s of boost hits **90°C**, elevate the laptop's rear edge for airflow, blow dust out of the HP ProBook 450 G6 fan/exhaust heatsink, and consider fresh thermal paste (e.g., PTM7950 or Noctua NT-H1) if temperatures remain >85°C under light load.

