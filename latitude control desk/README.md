# Latitude Control Desk — 512 GB SSD Direct-Ethernet Migration Suite

Zero-reinstall, zero-data-loss migration cockpit for cloning this HP laptop's Linux Mint 22.1 OS (`/dev/sdb`, 256 GB UEFI) over direct Ethernet onto the **512 GB SSD** inside the spare Latitude (booted from a separate Mint USB), ready to transplant directly into the old Latitude E7470 with ~310 GB free.

## Quick Start

1. **On THIS HP laptop**, launch the visual Control Desk GUI:
   ```bash
   sudo bash "/home/mphatic/Desktop/gnresearch/latitude control desk/launch_control_desk.sh"
   ```
   Open **http://127.0.0.1:8787** in your browser. It automatically configures HP Ethernet (`10.77.0.1/24` on `enp1s0`) without touching Wi-Fi and generates a migration SSH key.

2. **On the Spare Latitude (booted from Mint USB)**, paste the single 1-line command shown in **Step 2** of the GUI.
   - Auto-configures `10.77.0.2/24`, pulls the HP migration SSH key, **blacklists your Mint USB disk**, asks you to confirm `WIPE-512GB`, wipes & formats the 512 GB SSD (`512 MiB` FAT32 EFI + full `~476 GiB` ext4), and mounts `/mnt/target512`.

3. **Back in Latitude Control Desk (`http://127.0.0.1:8787`)**:
   - Click **▶ Start / Resume Pass 1** (pause/resume anytime; progress is measured directly from real bytes on the 512 GB SSD + live kernel NIC TX throughput).
   - Click **⚡ Pass 2 Final Delta** (briefly pauses Apache for crash-consistent SQLite databases + `--delete` cleanup).
   - Click **🚀 Make 512 GB Bootable** (updates `/etc/fstab` to new UUIDs, recreates 2 GB `/swapfile`, installs dual UEFI GRUB `ubuntu` + `--removable` `BOOTX64.EFI`, updates `grub.cfg` & `initramfs`).
   - Click **✅ Run 100% Verifier** (or run `sudo bash 05_verify_migration.sh` in terminal). Wait for **7/7 checks (100%)**.
   - Click **⏏ Safe Unmount 512 GB**, power off the Spare Latitude, and swap the 512 GB SSD into your old Latitude E7470!

## Files
- `launch_control_desk.sh` — Single-command launcher for the visual GUI
- `control_desk.py` + `static/index.html` — Live real-truth telemetry server & visual cockpit (`127.0.0.1:8787`)
- `01_hp_setup_ethernet.sh` — HP static Ethernet `10.77.0.1/24` + migration SSH key
- `02_latitude_prepare_target.sh` — Safe interactive 512 GB wipe, GPT UEFI partition & mount on Spare Latitude
- `03_hp_sync_os.sh` — Standalone CLI resumable 2-pass `rsync` runner
- `04_latitude_make_bootable.sh` — Target `fstab` UUID rewrite, 2 GB `/swapfile`, dual UEFI GRUB chroot
- `05_verify_migration.sh` — 7-point mathematical truth verifier (CLI + `--json` for GUI)
- `excludes.txt` — Virtual filesystem & recreatable cache exclusions

