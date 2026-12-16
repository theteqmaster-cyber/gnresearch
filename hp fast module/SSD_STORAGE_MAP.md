# Dual-SSD Audit & Safe Migration Map

**Objective:** Free space on the main OS SSD (`/dev/sdb2`, currently **91% full / 23 GB free**) and eliminate I/O bottlenecks by safely utilizing the second SSD (`/dev/sda`), **without breaking any running services, symlinks, or applications**.

*Note: This is a read-only audit. No files were moved, deleted, or modified.*

---

## 1. Current State of Both SSDs

| Drive / Partition | Model & Speed | Mount | Used / Total | Free | Role & Notes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`/dev/sdb1`** | `HJDK SSD 256GB` (SATA 6G) | `/boot/efi` | `6.2M / 511M` | `505M` | **Active Boot EFI (`Boot0000`)** |
| **`/dev/sdb2`** | `HJDK SSD 256GB` (R: `406 MB/s`, W: `309→143 MB/s`) | `/` | `200G / 234G` (**91%**) | **`23G`** | **Active OS Root + `/home` (`142G`) + `/var` (`17G`)** |
| **`/dev/sda1–2`** | `TS256ASTMM1600X` (SATA 6G) | *(unmounted)* | `513M` EFI (`19EC-F640`) | — | Secondary EFI (`Boot0007`, legacy install) |
| **`/dev/sda3`** | `TS256ASTMM1600X` | *(unmounted)* | `77.6 GiB` (`ext4`) | **Locked** | Unmounted `ext4` partition (likely old Linux OS) |
| **`/dev/sda4`** | `TS256ASTMM1600X` (R: `395 MB/s`) | `/media/mphatic/e` | `125G / 160G` (`79%`) | **`35G`** | NTFS media/backup partition (`e`) |

---

## 2. CRITICAL: What We MUST NOT Move / Break (Active Process Dependencies)

Moving any of these without reconfiguring their services/paths will break running software:

| Path on Main SSD (`/dev/sdb2`) | Size | Used By / Why It Must Stay (or Be Relinked Carefully) |
| :--- | :--- | :--- |
| `/usr`, `/boot`, `/etc`, `/opt`, `/var/lib/dpkg`, `/var/lib/apt` | `~29G` | Core OS, ROS 2 (`/opt/ros`), OnlyOffice, Vivaldi, Brave, PacketTracer. |
| `/home/mphatic/Documents/antigravity 2.8/` | `622M` | **Currently running Antigravity IDE binary** (`PID 7442`, `7508`, etc.). |
| `/home/mphatic/Desktop/okum/` | `627M` | Symlinked by Apache (`/var/www/html/okum -> /home/mphatic/Desktop/okum`) and run by `okum-ilearn.desktop` (`ilearn_daemon.py`). |
| `/home/mphatic/Desktop/mphathisias/` | `266M` | Actively served by `mphathisias.service` (PHP port `9292`). |
| `/home/mphatic/Desktop/{Bannai,Cannai,mspot,nserver}` | — | Referenced by systemd units (`bannai`, `cannai`, `mspot`, `nserver`). |
| `/var/www/html/` (except `mshare/data` cleanup if desired) | `5.5G` | Served by `apache2` + 4 active user beacon services (`reader`, `mflix`, `mspot`, `mdns`) + `ci_network_monitor.service` (`ci.sqlite`). |
| `/home/mphatic/.local/share/Euro Truck Simulator 2/profiles` & `mod` & `.sii` | `~280M` | Active ETS2 game saves, controls, and mods (last modified Nov 6). |
| `/home/mphatic/Zwanane/` | `732M` | Live SQLite database (`zwanane.db` + `-wal`) and library data. |
| `/home/mphatic/.local/share/zwanane/` | `31M` | Executed by `Desktop/zwanane.desktop`. |
| `/home/mphatic/.wine`, `.wine_fifa22`, `.wine_forza` | `6.3G` | Referenced by `SlideDog.desktop`, `Virtual Families 2.desktop`, `play_fifa22.sh`, `play_forza.sh`. |
| `/home/mphatic/.local/lib/python3.12/` (`nvidia`, `torch`, `triton`, `PyQt6`, `cv2`) | `5.4G` | System-wide user Python AI/CV libraries (`okum`, voice/vision scripts). |
| `/home/mphatic/Android/Sdk` & `development/flutter` | `6.2G` | Active Flutter/Android build toolchain (only move if symlinked or `ANDROID_HOME` updated). |

---

## 3. Confirmed Exact Duplicates & Safe Cleanup (~68–75 GB Recoverable on `sdb2`!)

### Tier A: Byte-for-Byte / Confirmed Duplicates Already on `/dev/sda4` (`0` space needed on `e`!)
1. **`~/.local/share/Euro Truck Simulator 2/music` (`18 GiB` / `19,314,444,931 B`)**
   * **Proof:** Exact byte-for-byte duplicate of `/media/mphatic/e/mspot/songs` (`19,314,444,931 B`).
   * **Safe Fix:** Make `/media/mphatic/e` auto-mount on boot (via `/etc/fstab` `nofail`), verify checksums/file count, replace `~/.local/share/Euro Truck Simulator 2/music` with a symlink pointing to `/media/mphatic/e/mspot/songs`.
   * **Result:** **Saves `18 GiB` on `sdb2`**; ETS2, `mspot/db.php`, and `okum/services/music_service.py` continue working identically.

2. **`~/Downloads/Euro Truck Simulator 2` (`38 GiB` / `40,567,852,285 B`)**
   * **Proof:** Nearly identical copy of `/media/mphatic/e/Euro Truck Simulator 2` (`40,390,735,725 B` — `177 MB` delta). Active desktop launcher `~/.local/share/applications/Euro Truck Simulator 2.desktop` points to `Downloads/Euro Truck Simulator 2/start`.
   * **Safe Fix:** Sync only the `177 MB` delta from `Downloads/Euro Truck Simulator 2` into `/media/mphatic/e/Euro Truck Simulator 2`, verify launch works from `/media/mphatic/e`, update the `.desktop` shortcut (or symlink), and remove the duplicate in `Downloads/`.
   * **Result:** **Saves `38 GiB` on `sdb2`** (uses only `~177 MB` net on `sda4`!).

### Tier B: Safe Bloated Logs, Old Installers, Caches & Build Artifacts (`~13–17 GB`)
1. **Bloated `/var/log` (`4.6 GB`):**
   * `journalctl` (`2.7–2.8 GB`) + `syslog` (`796 MB`) + `syslog.1` (`774 MB`) caused by `ttyd.service` crash-looping and `warp-svc`/`ci_network_monitor`.
   * Vacuuming journals (`--vacuum-size=150M`) and truncating rotated/bloated syslog safely recovers **`~4.0 GB`** immediately.
2. **Duplicate / Old Antigravity & Devin Copies (`~3.4 GB`):**
   * Active IDE is `/home/mphatic/Documents/antigravity 2.8/` (`622 MB`).
   * Older / download copies:
     * `~/Documents/antigravity 2.5.5/` (`775 MB`)
     * `~/Documents/Antigravity IDE/` (`740 MB`)
     * `~/Downloads/Antigravity IDE/` (`763 MB`), `~/Downloads/Antigravity-x64/` (`498 MB`), `~/Downloads/Antigravity IDE.tar.gz` (`187 MB`)
     * `~/Downloads/Devin/` (`954 MB`), `~/Downloads/Devin-linux-x64-3.5.17.tar.gz` (`280 MB`)
   * Old `.deb` installers already installed (`CiscoPacketTracer_900...deb` `373 MB`, `cursor_3.24.18_amd64.deb` `200 MB`, `Lunacy.deb` `59 MB`).
3. **Browser & Build Caches (`~5.7 GB`):**
   * `~/zwanane/build/` (`2.5 GB` — regeneratable Flutter build directory; `flutter clean` or rebuild anytime).
   * `~/.cache/BraveSoftware` (`1.4 GB`) + `~/.cache/mozilla` (`1.1 GB`) + `~/.cache/vivaldi` (`840 MB`) + `~/.cache/tracker3` (`329 MB`).
4. **Duplicate `SAKAMOTO_DAYS` Episodes in `~/Downloads` (`~2.1 GB`):**
   * Two copies of Season 2/Episodes 1–10 (`SAKAMOTO_DAYS_2nd_Season_EP01..10.mp4` and `[AH2] SAKAMOTO DAYS - 01..11.mkv.mp4`).

---

## 4. What Can Be Safely Moved to the Second SSD (`/dev/sda`)

Once space is opened on `/dev/sda`, these items are **pure data/cold archives** with **zero daemon or service dependencies**:

| Item on `/dev/sdb2` | Size | Destination / Notes |
| :--- | :--- | :--- |
| `~/Downloads/reggae/` | `4.8G` | Move to `/dev/sda` (also contains `- Copy` duplicate Bob Marley folders `~180M`). |
| `~/Videos/` (Bleach episodes) | `2.9G` | Move to `/dev/sda` (`mflix/api.php` searches `/media` as well as `~/Videos`). |
| `~/Downloads/SAKAMOTO_DAYS...` | `~4.4G` | Deduplicate and move kept copy to `/dev/sda`. |
| `~/Desktop/old 1/` | `4.1G` | Cold archive folder from July (`old 1 downloads`, `mshare-`, etc.) — verify no active scripts point to it, then archive to `/dev/sda`. |
| `~/Desktop/legacy gateway/` | `2.9G` | Old snapshot of `/var/www/html` (`legacy gateway/okum` symlink points to live `Desktop/okum`, so don't move blindly if `okum_workspace` symlink on Desktop points into `legacy gateway/okum2/workspace`). |
| `~/Downloads/android-studio/` | `3.3G` | Only move if you move & symlink (since you launch it from Downloads). |
| `/usr/share/ollama` (`4.4G`) | `4.4G` | Can be moved to `/dev/sda` (ext4 partition) by setting `OLLAMA_MODELS` in `ollama.service` if you want another `4.4G` off `sdb2`. |

---

## 5. Best Long-Term Architecture to Utilise BOTH SSDs

Right now, your second SSD (`/dev/sda`) is split awkwardly:
* **`sda4` (`160 GB` NTFS)** has only `35 GB` free (`125 GB` used).
* **`sda3` (`77.6 GB` `ext4`)** is completely unmounted and unused!

### Recommended Setup
1. **Inspect `/dev/sda3` (`77.6 GB` `ext4`) read-only first** to confirm whether it holds only an old unused Linux installation or any personal files you still need.
2. **Repurpose `/dev/sda3` (`77.6 GB` `ext4`)** (and optionally consolidate `sda4`) into a permanent auto-mounted Linux storage volume at `/mnt/data` (or `/media/mphatic/fastdata`) via `/etc/fstab` (`defaults,noatime,nofail`):
   * **Why `ext4` on `sda3` is way better than NTFS (`sda4`) for Linux:** Native POSIX permissions, full symlink compatibility, no `fuseblk` CPU overhead (`ntfs-3g`/`fuse` uses extra CPU when streaming games/code/media!), and full `fstrim` support.
3. **Ideal Workload Split Across Both SSDs:**
   * **Main SSD (`/dev/sdb2`, 238G `ext4`) — Keep under 55–65% used (~120–140G used, ~95–115G free):**
     * Linux Mint OS, `/usr`, `/var/www/html` active web services, `Desktop/` active code (`gnresearch`, `okum`, `mphathisias`), Python libs, Android/Flutter SDKs, active IDEs (`antigravity 2.8`).
     * Keeping `sdb2` with **80–115 GB free** keeps its SLC write cache fast and stops the I/O stalls (`io full`).
   * **Second SSD (`/dev/sda`: `sda3` `77.6G` `ext4` + `sda4` `160G` NTFS) — Bulk Media, Games, Cold Archives & Large Weights:**
     * Games (`Euro Truck Simulator 2` `38G`, game Wine prefixes if desired)
     * Media (`mflix` `44G`, `mspot/songs` `18G` symlinked for ETS2/`mspot`, `Videos`, `SAKAMOTO_DAYS`, `reggae`)
     * Cold backups (`old 1`, `.tar.gz`/`.deb` installers, `UNSORTED`, `backup`)
     * Optional: `ollama` models (`4.4G`) and `android-studio` (`3.3G`) on `sda3` (`ext4`).

