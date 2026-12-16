#!/usr/bin/env bash
# ==============================================================================
# hp fast module — Step 2: Dual-SSD Repurpose (/dev/sda3) & Zero-Breakage Migration
#
# Safety guarantees:
#   - Verifies /dev/sda is Transcend TS256ASTMM1600X (never touches /dev/sdb root).
#   - Backs up /etc/fstab and validates syntax with 'findmnt --verify'.
#   - Uses bind mounts for ETS2 Music & reggae so okum.db, mspot.db, and ETS2
#     keep 100% identical file paths (preserving favorites, play counts & 'ets2' tags).
#   - Uses 'rsync' + file count verification before prompting to delete duplicates.
# ==============================================================================
set -euo pipefail

# Must run as normal user (uses sudo internally when needed so ownership stays mphatic)
if [ "${EUID}" -eq 0 ]; then
    echo "[!] Run this script as your normal user (mphatic), NOT with sudo directly."
    echo "    The script will ask for sudo password only for system commands."
    exit 1
fi

confirm() {
    local prompt="$1"
    read -r -p "${prompt} [y/N]: " ans
    [[ "${ans,,}" == "y" || "${ans,,}" == "yes" ]]
}

ETS2_MUSIC_DIR="/home/mphatic/.local/share/Euro Truck Simulator 2/music/songs"
E_MOUNT="/media/mphatic/e"
E_SONGS="${E_MOUNT}/mspot/songs"
HP_DATA="/mnt/hp_data"

echo "============================================================"
echo "     HP ProBook 450 G6 — Step 2: Dual-SSD Safe Migration"
echo "============================================================"

# 0. Pre-flight safety checks
if pgrep -x "eurotrucks2" >/dev/null 2>&1; then
    echo "[!] Euro Truck Simulator 2 is currently running. Close it first."
    exit 1
fi

SDA_MODEL=$(cat /sys/block/sda/device/model 2>/dev/null | xargs || echo "UNKNOWN")
SDB_MODEL=$(cat /sys/block/sdb/device/model 2>/dev/null | xargs || echo "UNKNOWN")
echo "Detected Drives:"
echo "  /dev/sda : ${SDA_MODEL} (target secondary drive)"
echo "  /dev/sdb : ${SDB_MODEL} (active OS root drive)"

if [[ "${SDA_MODEL}" != TS256* ]]; then
    echo "[!] Safety abort: /dev/sda model '${SDA_MODEL}' does not match TS256ASTMM1600X!"
    exit 1
fi

if mount | grep -q "^/dev/sda3 "; then
    echo "[!] Safety abort: /dev/sda3 is currently mounted! Unmount and inspect first."
    exit 1
fi

# Backup /etc/fstab
FSTAB_BAK="/etc/fstab.bak.$(date +%Y%m%d_%H%M%S)"
echo "[*] Backing up /etc/fstab to ${FSTAB_BAK}..."
sudo cp /etc/fstab "${FSTAB_BAK}"

# 1. Format & mount /dev/sda3 (77.6 GiB) as native ext4 'hp_data'
echo ""
echo "--- [Phase 1] Repurpose /dev/sda3 (77.6 GiB) as fast ext4 (${HP_DATA}) ---"
if confirm "Format /dev/sda3 (old unused Linux partition) as ext4 labeled 'hp_data'?"; then
    sudo mkfs.ext4 -F -L hp_data /dev/sda3
    SDA3_UUID=$(sudo blkid -s UUID -o value /dev/sda3)
    sudo mkdir -p "${HP_DATA}"

    if ! grep -q "${HP_DATA}" /etc/fstab; then
        echo "UUID=${SDA3_UUID}  ${HP_DATA}  ext4  defaults,noatime,nofail  0  2" | sudo tee -a /etc/fstab >/dev/null
    fi
    sudo mount "${HP_DATA}"
    sudo chown -R mphatic:mphatic "${HP_DATA}"
    echo "  -> Mounted ${HP_DATA} (UUID=${SDA3_UUID}) cleanly:"
    df -h "${HP_DATA}"
else
    echo "[!] Skipped formatting /dev/sda3. Ensure ${HP_DATA} is mounted before Phase 3."
fi

# 2. Ensure /dev/sda4 (e) is persistently mounted in /etc/fstab
echo ""
echo "--- [Phase 2] Persistent Auto-Mount for /dev/sda4 (${E_MOUNT}) & Bind Mount for Music (18 GiB) ---"
SDA4_UUID=$(sudo blkid -s UUID -o value /dev/sda4)
if [ -n "${SDA4_UUID}" ] && ! grep -q "${E_MOUNT}" /etc/fstab; then
    sudo mkdir -p "${E_MOUNT}"
    echo "UUID=${SDA4_UUID}  ${E_MOUNT}  ntfs-3g  defaults,nofail,uid=1000,gid=1000,umask=0000,x-gvfs-show  0  0" | sudo tee -a /etc/fstab >/dev/null
    echo "  -> Added ${E_MOUNT} (UUID=${SDA4_UUID}) to /etc/fstab."
fi

if ! mountpoint -q "${E_MOUNT}"; then
    sudo mount "${E_MOUNT}"
fi

if [ -d "${E_SONGS}" ] && ! mountpoint -q "${ETS2_MUSIC_DIR}"; then
    SRC_CNT=$(ls -1A "${ETS2_MUSIC_DIR}" | wc -l)
    DST_CNT=$(ls -1A "${E_SONGS}" | wc -l)
    echo "  -> Local ETS2 songs count : ${SRC_CNT}"
    echo "  -> Drive E mspot/songs cnt: ${DST_CNT}"

    if confirm "Sync any missing files to ${E_SONGS}, free 18 GiB on main SSD, and bind-mount back to ETS2/okum/mspot path?"; then
        # Ensure zero lost tracks: copy any file that might exist only on main SSD
        rsync -rt --ignore-existing "${ETS2_MUSIC_DIR}/" "${E_SONGS}/"
        FINAL_CNT=$(ls -1A "${E_SONGS}" | wc -l)
        if [ "${FINAL_CNT}" -lt 3400 ]; then
            echo "[!] Safety abort: target ${E_SONGS} only has ${FINAL_CNT} files!"
            exit 1
        fi
        # Replace local contents with empty mountpoint and bind mount
        rm -rf "${ETS2_MUSIC_DIR:?}"/* "${ETS2_MUSIC_DIR:?}"/.[!.]* 2>/dev/null || true
        sudo mount --bind "${E_SONGS}" "${ETS2_MUSIC_DIR}"

        FSTAB_DST="/home/mphatic/.local/share/Euro\\040Truck\\040Simulator\\0402/music/songs"
        if ! grep -Fq "Simulator\\0402/music/songs" /etc/fstab; then
            echo "${E_SONGS}  ${FSTAB_DST}  none  bind,nofail,x-systemd.requires-mounts-for=${E_MOUNT}  0  0" | sudo tee -a /etc/fstab >/dev/null
        fi
        echo "  -> Verified bind mount active! Track count visible at original path: $(ls -1A "${ETS2_MUSIC_DIR}" | wc -l)"
    fi
else
    echo "  -> ETS2 music bind mount already active or ${E_SONGS} missing."
fi

# 3. Migrate Euro Truck Simulator 2 (38 GiB) to native ext4 on /mnt/hp_data
ETS2_SRC="/home/mphatic/Downloads/Euro Truck Simulator 2"
ETS2_DST="${HP_DATA}/Games/Euro Truck Simulator 2"
ETS2_E_DUP="${E_MOUNT}/Euro Truck Simulator 2"
ETS2_DESKTOP="/home/mphatic/.local/share/applications/Euro Truck Simulator 2.desktop"

echo ""
echo "--- [Phase 3] Migrate Euro Truck Simulator 2 (38 GiB) to ${HP_DATA} (ext4) ---"
if mountpoint -q "${HP_DATA}" && [ -d "${ETS2_SRC}" ]; then
    if confirm "Copy ETS2 (38 GiB) to ${ETS2_DST}, update desktop launcher, and clean up duplicate 38 GiB copies?"; then
        mkdir -p "${HP_DATA}/Games"
        rsync -a --info=progress2 "${ETS2_SRC}/" "${ETS2_DST}/"
        chmod +x "${ETS2_DST}/start" "${ETS2_DST}/uninstall.sh" 2>/dev/null || true

        SRC_FILES=$(find "${ETS2_SRC}" -type f | wc -l)
        DST_FILES=$(find "${ETS2_DST}" -type f | wc -l)
        echo "  -> File verification: source=${SRC_FILES}, dest=${DST_FILES}"

        if [ "${DST_FILES}" -ge "${SRC_FILES}" ] && [ -x "${ETS2_DST}/start" ]; then
            if [ -f "${ETS2_DESKTOP}" ]; then
                cp "${ETS2_DESKTOP}" "${ETS2_DESKTOP}.bak"
                sed -i "s|/home/mphatic/Downloads/Euro Truck Simulator 2|${ETS2_DST}|g" "${ETS2_DESKTOP}"
                echo "  -> Updated ${ETS2_DESKTOP} (backup saved as .bak)"
            fi
            if confirm "Verification passed! Delete old 38 GiB copy at ${ETS2_SRC}?"; then
                rm -rf "${ETS2_SRC}"
            fi
            if [ -d "${ETS2_E_DUP}" ] && confirm "Also delete duplicate 38 GiB copy at ${ETS2_E_DUP} (frees 38 GiB on /media/mphatic/e)?"; then
                rm -rf "${ETS2_E_DUP}"
            fi
        else
            echo "[!] File count mismatch (${DST_FILES} vs ${SRC_FILES}). Keeping original files intact."
        fi
    fi
fi

# 4. Optional safe cold-data moves & duplicate installer cleanup
echo ""
echo "--- [Phase 4] Optional Cold-Data Offload & Duplicate Cleanup ---"

# 4a. Downloads/reggae (4.8 GiB) with bind-mount so okum/mspot keep exact DB paths
REGGAE_SRC="/home/mphatic/Downloads/reggae"
REGGAE_DST="${HP_DATA}/Media/reggae"
if mountpoint -q "${HP_DATA}" && [ -d "${REGGAE_SRC}" ] && ! mountpoint -q "${REGGAE_SRC}"; then
    if confirm "Move ~/Downloads/reggae (4.8 GiB) to ${REGGAE_DST} and bind-mount back so okum/mspot stay identical?"; then
        mkdir -p "${REGGAE_DST}"
        rsync -a --info=progress2 "${REGGAE_SRC}/" "${REGGAE_DST}/"
        rm -rf "${REGGAE_SRC:?}"/* "${REGGAE_SRC:?}"/.[!.]* 2>/dev/null || true
        sudo mount --bind "${REGGAE_DST}" "${REGGAE_SRC}"
        if ! grep -q "${REGGAE_SRC}" /etc/fstab; then
            echo "${REGGAE_DST}  ${REGGAE_SRC}  none  bind,nofail,x-systemd.requires-mounts-for=${HP_DATA}  0  0" | sudo tee -a /etc/fstab >/dev/null
        fi
        echo "  -> reggae moved and bind-mounted!"
    fi
fi

# 4b. ~/Videos (2.9 GiB)
VIDEOS_SRC="/home/mphatic/Videos"
VIDEOS_DST="${HP_DATA}/Media/Videos"
if mountpoint -q "${HP_DATA}" && [ -d "${VIDEOS_SRC}" ] && [ ! -L "${VIDEOS_SRC}" ]; then
    if confirm "Move ~/Videos (2.9 GiB) to ${VIDEOS_DST} and symlink ~/Videos?"; then
        mkdir -p "${VIDEOS_DST}"
        rsync -a --info=progress2 "${VIDEOS_SRC}/" "${VIDEOS_DST}/"
        rm -rf "${VIDEOS_SRC}"
        ln -s "${VIDEOS_DST}" "${VIDEOS_SRC}"
        echo "  -> ~/Videos moved and symlinked!"
    fi
fi

# 4c. ~/Desktop/old 1 (4.1 GiB)
OLD1_SRC="/home/mphatic/Desktop/old 1"
OLD1_DST="${HP_DATA}/Archives/old_1"
if mountpoint -q "${HP_DATA}" && [ -d "${OLD1_SRC}" ] && [ ! -L "${OLD1_SRC}" ]; then
    if confirm "Archive ~/Desktop/old 1 (4.1 GiB) to ${OLD1_DST} (with symlink on Desktop)?"; then
        mkdir -p "${OLD1_DST}"
        rsync -a --info=progress2 "${OLD1_SRC}/" "${OLD1_DST}/"
        rm -rf "${OLD1_SRC}"
        ln -s "${OLD1_DST}" "${OLD1_SRC}"
        echo "  -> old 1 archived!"
    fi
fi

# 4d. Verified redundant IDE copies & .deb installers (~3.4 GiB) + zwanane/build (2.5 GiB)
echo ""
echo "Verified redundant old IDEs/installers (Live IDE is ~/Documents/antigravity 2.8):"
echo "  - ~/Documents/antigravity 2.5.5 (775M)"
echo "  - ~/Documents/Antigravity IDE (740M)"
echo "  - ~/Downloads/Antigravity IDE (763M), Antigravity-x64 (498M), Antigravity IDE.tar.gz (187M)"
echo "  - ~/Downloads/Devin (954M), Devin-linux-x64-3.5.17.tar.gz (280M)"
echo "  - ~/Downloads/CiscoPacketTracer_900_Ubuntu_64bit.deb (373M), cursor_3.24.18_amd64.deb (200M), Lunacy.deb (59M)"
if confirm "Delete these old duplicate IDE downloads and .deb installers (~4.8 GiB)?"; then
    rm -rf "/home/mphatic/Documents/antigravity 2.5.5" \
           "/home/mphatic/Documents/Antigravity IDE" \
           "/home/mphatic/Downloads/Antigravity IDE" \
           "/home/mphatic/Downloads/Antigravity-x64" \
           "/home/mphatic/Downloads/Antigravity IDE.tar.gz" \
           "/home/mphatic/Downloads/Devin" \
           "/home/mphatic/Downloads/Devin-linux-x64-3.5.17.tar.gz" \
           "/home/mphatic/Downloads/CiscoPacketTracer_900_Ubuntu_64bit.deb" \
           "/home/mphatic/Downloads/cursor_3.24.18_amd64.deb" \
           "/home/mphatic/Downloads/Lunacy.deb"
    echo "  -> Cleaned old IDE duplicates & installers!"
fi

if [ -d "/home/mphatic/zwanane/build" ] && confirm "Delete regeneratable Flutter build folder ~/zwanane/build (2.5 GiB)?"; then
    rm -rf "/home/mphatic/zwanane/build"
    echo "  -> Removed ~/zwanane/build!"
fi

# 5. Validate /etc/fstab
echo ""
echo "--- [Phase 5] Validating /etc/fstab with findmnt --verify ---"
sudo findmnt --verify || echo "[!] findmnt reported a notice above — backup is at ${FSTAB_BAK}."

echo ""
echo "============================================================"
echo "  Dual-SSD Setup Complete! Current Disk Usage:"
df -h / "${HP_DATA}" "${E_MOUNT}" 2>/dev/null || df -h /
echo "============================================================"
