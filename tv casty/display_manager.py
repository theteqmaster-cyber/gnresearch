#!/usr/bin/env python3
"""TV Casty — Zero-Cable X11 Virtual 2nd Monitor Manager (HDMI-1 via xrandr)."""

import atexit
import os
import re
import subprocess
import time


# Rock-solid standard CVT/CEA modeline parameters (avoiding cvt dependency quirks)
MODELINES = {
    (1280, 720):  ("TVCasty_1280x720",  "74.50 1280 1344 1472 1664 720 723 728 748 -hsync +vsync"),
    (1366, 768):  ("TVCasty_1366x768",  "85.25 1368 1440 1576 1784 768 771 781 798 -hsync +vsync"),
    (1920, 1080): ("TVCasty_1920x1080", "173.00 1920 2048 2248 2576 1080 1083 1088 1120 -hsync +vsync"),
}


class VirtualDisplayManager:
    """Creates and tears down a real extended X11 2nd display on an unused HDMI/DP output."""

    def __init__(self, primary_output: str | None = None, virtual_output: str | None = None, on_log=None):
        self.on_log = on_log or (lambda msg: print(f"[DISP] {msg}", flush=True))
        self.env = os.environ.copy()
        self.env.setdefault("DISPLAY", ":0")
        self.primary_output = primary_output or self._detect_primary_output()
        self.virtual_output = virtual_output or self._detect_unused_output()
        self.active_mode_name: str | None = None
        self.virtual_active: bool = False
        atexit.register(self.disable_virtual_display)

    def _run_xrandr(self, args: list[str], check: bool = False) -> subprocess.CompletedProcess:
        return subprocess.run(
            ["xrandr"] + args,
            env=self.env,
            capture_output=True,
            text=True,
            timeout=5,
            check=check,
        )

    def _detect_primary_output(self) -> str:
        res = self._run_xrandr(["--query"])
        for line in res.stdout.splitlines():
            if " connected primary " in line:
                return line.split()[0]
        for line in res.stdout.splitlines():
            if " connected " in line:
                return line.split()[0]
        return "eDP-1"

    def _detect_unused_output(self) -> str:
        res = self._run_xrandr(["--query"])
        candidates = []
        for line in res.stdout.splitlines():
            if " disconnected" in line:
                name = line.split()[0]
                candidates.append(name)
        for preferred in ("HDMI-1", "HDMI-A-1", "DP-1", "HDMI-2"):
            if preferred in candidates:
                return preferred
        return candidates[0] if candidates else "HDMI-1"

    def get_monitors(self) -> dict[str, tuple[int, int, int, int]]:
        """
        Parse real live xrandr --listmonitors.
        Returns {output_name: (x, y, width, height)}.
        """
        res = self._run_xrandr(["--listmonitors"])
        monitors: dict[str, tuple[int, int, int, int]] = {}
        # Example: " 0: +*eDP-1 1366/344x768/193+0+0  eDP-1"
        pat = re.compile(r"^\s*\d+:\s+\S+\s+(\d+)/\d+x(\d+)/\d+\+(-?\d+)\+(-?\d+)\s+(\S+)")
        for line in res.stdout.splitlines():
            m = pat.match(line)
            if m:
                w, h, x, y, name = int(m.group(1)), int(m.group(2)), int(m.group(3)), int(m.group(4)), m.group(5)
                monitors[name] = (x, y, w, h)
        return monitors

    def get_primary_region(self) -> tuple[int, int, int, int]:
        """Return inclusive (startx, starty, endx, endy) for primary laptop display."""
        mons = self.get_monitors()
        if self.primary_output in mons:
            x, y, w, h = mons[self.primary_output]
            return (x, y, x + w - 1, y + h - 1)
        return (0, 0, 1365, 767)

    def enable_virtual_display(self, width: int = 1280, height: int = 720, side: str = "right") -> tuple[int, int, int, int]:
        """
        Activate virtual 2nd monitor on HDMI-1 next to primary output.
        Returns exact live inclusive capture region (startx, starty, endx, endy).
        """
        # Clean previous virtual mode first if resizing
        if self.virtual_active:
            self.disable_virtual_display()

        if (width, height) in MODELINES:
            mode_name, timing = MODELINES[(width, height)]
        else:
            mode_name, timing = self._generate_cvt_modeline(width, height)

        self._run_xrandr(["--newmode", mode_name] + timing.split())
        self._run_xrandr(["--addmode", self.virtual_output, mode_name])

        pos_flag = "--left-of" if side == "left" else "--right-of"
        res = self._run_xrandr([
            "--output", self.virtual_output,
            "--mode", mode_name,
            pos_flag, self.primary_output,
        ])
        if res.returncode != 0:
            self._cleanup_mode(mode_name)
            raise RuntimeError(f"xrandr failed to enable {self.virtual_output}: {res.stderr.strip()}")

        self.active_mode_name = mode_name
        self.virtual_active = True
        # Wait briefly for X11/Cinnamon WM to settle geometry
        time.sleep(0.35)

        mons = self.get_monitors()
        if self.virtual_output not in mons:
            self.disable_virtual_display()
            raise RuntimeError(f"Virtual display {self.virtual_output} did not appear in xrandr --listmonitors")

        x, y, w, h = mons[self.virtual_output]
        region = (x, y, x + w - 1, y + h - 1)
        self.on_log(
            f"Extended 2nd monitor LIVE on {self.virtual_output}: {w}x{h}+{x}+{y} ({side} of {self.primary_output})"
        )
        return region

    def _generate_cvt_modeline(self, width: int, height: int) -> tuple[str, str]:
        mode_name = f"TVCasty_{width}x{height}"
        out = subprocess.check_output(["cvt", str(width), str(height), "60"], text=True, timeout=3)
        for line in out.splitlines():
            if line.strip().startswith("Modeline"):
                # Modeline "1280x720_60.00"   74.50  1280 ...
                parts = line.split('"')
                if len(parts) >= 3:
                    return mode_name, parts[2].strip()
        return MODELINES[(1280, 720)]

    def _cleanup_mode(self, mode_name: str | None):
        if not mode_name:
            return
        self._run_xrandr(["--delmode", self.virtual_output, mode_name])
        self._run_xrandr(["--rmmode", mode_name])

    def disable_virtual_display(self):
        """Turn off virtual 2nd monitor and snap primary display cleanly back to +0+0."""
        if not self.virtual_active and not self.active_mode_name:
            # Also defensively check if HDMI-1 was left enabled from a previous crash
            mons = self.get_monitors()
            if self.virtual_output not in mons:
                return

        self._run_xrandr(["--output", self.virtual_output, "--off"])
        # Ensure primary display returns cleanly to origin +0+0 (important if side was 'left')
        self._run_xrandr(["--output", self.primary_output, "--pos", "0x0", "--primary"])
        self._cleanup_mode(self.active_mode_name)
        for mname, _ in MODELINES.values():
            self._cleanup_mode(mname)
        self.active_mode_name = None
        self.virtual_active = False
        self.on_log(f"Virtual monitor {self.virtual_output} turned OFF — windows restored to {self.primary_output}.")

    def get_summary(self) -> str:
        mons = self.get_monitors()
        if self.virtual_output in mons:
            x, y, w, h = mons[self.virtual_output]
            return f"Extend ({self.virtual_output} {w}x{h} +{x},{y})"
        if self.primary_output in mons:
            x, y, w, h = mons[self.primary_output]
            return f"Mirror ({self.primary_output} {w}x{h})"
        return "Single Display"

