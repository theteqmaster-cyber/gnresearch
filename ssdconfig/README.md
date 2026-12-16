# Second SSD Extra Partition Setup (`ssdconfig`)

## Drive & Partition Overview (`/dev/sda` — `TS256ASTMM1600X`)

| Partition | Size | Filesystem | Mount Point | Sharing / Sidebar |
| :--- | :--- | :--- | :--- | :--- |
| `/dev/sda4` *(existing)* | `159.3 GiB` | `ntfs` (`e`) | `/mnt/ssd_e` | `mphatic:www-data` (`dmask=002,fmask=113`), `nofail`, bookmark `Second SSD` |
| `/dev/sda3` *(target)* | `77.6 GiB` | `ext4` (`ssd_covert`) | `/mnt/ssd_covert` | `mphatic:www-data` (`chmod 2775` + default POSIX ACLs), `nofail`, `noatime`, bookmark `SSD Covert` |

> **Why `ext4` options differ in `/etc/fstab`:** Unlike `ntfs-3g`, Linux `ext4` does not accept `uid=`, `gid=`, `dmask=`, or `fmask=` mount options. Instead, `setup_ssd_covert.sh` sets native `ext4` mount options (`defaults,noatime,nofail 0 2`) and applies `chown mphatic:www-data`, `chmod 2775` (`setgid`), and default `setfacl` rules so both `mphatic` and Apache (`www-data`) have shared read/write access on new files and folders—matching `/mnt/ssd_e` while keeping native Linux performance and `fstrim` support.

## Files

- `setup_ssd_covert.sh` — Safety checks, formats `/dev/sda3` as `ext4` (`-m 1`, label `ssd_covert`), adds the new UUID to `/etc/fstab` (with timestamped backup), mounts `/mnt/ssd_covert`, sets `mphatic:www-data` permissions/ACLs, adds the Nemo sidebar bookmark, and runs `verify_ssd_covert.sh`.
- `verify_ssd_covert.sh` — Non-destructive check for `/dev/sda3`, `/etc/fstab`, mount status, inherited write permissions, and bookmark.

## Run

```bash
bash "/home/mphatic/Desktop/gnresearch/ssdconfig/setup_ssd_covert.sh"
```

