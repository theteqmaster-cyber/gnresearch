#!/usr/bin/env bash
# Post-fix / Post-reboot Linux Mint 22.1 Stability Verification Checklist
set -u

echo "=== Linux Mint Stability Check ($(date '+%Y-%m-%d %H:%M:%S %Z')) ==="
echo "1. Kernel:           $(uname -r)"
echo "2. Cinnamon version: $(dpkg-query -W -f='${Version}' cinnamon 2>/dev/null || echo unknown)"
echo "3. Active WM:        $(pgrep -a -x cinnamon || pgrep -a -x metacity || echo 'none detected')"
echo "4. Cinnamon Exts:    $(gsettings get org.cinnamon enabled-extensions 2>/dev/null || echo 'n/a')"
echo "5. ttyd.service:     enabled=$(systemctl is-enabled ttyd.service 2>/dev/null || echo disabled) active=$(systemctl is-active ttyd.service 2>/dev/null || echo inactive)"
echo "6. light-locker:     $(dpkg -s light-locker >/dev/null 2>&1 && echo 'STILL INSTALLED' || echo 'Removed (OK)')"
echo "7. earlyoom.service: $(systemctl is-active earlyoom.service 2>/dev/null || echo inactive)"
echo "8. WARP sleep hook:  $([[ -x /usr/lib/systemd/system-sleep/99-warp-suspend-fix.sh ]] && echo 'Installed & executable (OK)' || echo 'Missing')"
echo "9. Orphan soffice:   $(pgrep -fc '[z]w_thumb_' 2>/dev/null || echo 0)"
echo "10. Load Average:    $(uptime)"
echo "11. Failed Services:"
systemctl --failed --no-pager --no-legend 2>/dev/null | sed 's/^/    /' || true
echo "12. Coredumps in Current Boot:"
coredumpctl list --since "$(uptime -s)" --no-pager 2>/dev/null | tail -n 10 || echo "    None (OK)"

