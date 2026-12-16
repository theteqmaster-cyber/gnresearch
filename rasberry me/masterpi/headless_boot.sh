#!/usr/bin/env bash
# Headless Power-On Audio & BT3401 Auto-Connect Script for Master Pi
# Runs automatically on boot (no monitor required) via systemd user lingering.
set -u

BT_MAC="41:42:49:66:85:B5"
CHIME_WAV="/home/master/masterpi/boot_chime.wav"
export XDG_RUNTIME_DIR="/run/user/$(id -u)"

# 1. Generate a clean 3-tone pleasant startup chime WAV if not already present
if [ ! -f "$CHIME_WAV" ]; then
  python3 - "$CHIME_WAV" <<'PY'
import math, struct, sys, wave

out_path = sys.argv[1]
sr = 44100
notes = [(523.25, 0.14), (659.25, 0.14), (783.99, 0.28)]  # C5 -> E5 -> G5
samples = []
for freq, dur in notes:
    n = int(sr * dur)
    for i in range(n):
        t = i / sr
        env = min(1.0, i / (sr * 0.015)) * math.exp(-3.2 * (t / dur))
        val = 0.35 * env * (math.sin(2 * math.pi * freq * t) + 0.25 * math.sin(4 * math.pi * freq * t))
        samples.append(int(max(-1.0, min(1.0, val)) * 32767))
    samples.extend([0] * int(sr * 0.03))

with wave.open(out_path, "wb") as wf:
    wf.setnchannels(1)
    wf.setsampwidth(2)
    wf.setframerate(sr)
    wf.writeframes(struct.pack("<" + "h" * len(samples), *samples))
PY
fi

# 2. Wait briefly for PipeWire & network on cold boot
for _ in $(seq 1 15); do
  if wpctl status >/dev/null 2>&1; then
    break
  fi
  sleep 1
done

# 3. Ensure BT3401 is trusted and connected (retry a few times quietly)
bluetoothctl trust "$BT_MAC" >/dev/null 2>&1 || true
for _ in $(seq 1 4); do
  if bluetoothctl info "$BT_MAC" 2>/dev/null | grep -q "Connected: yes"; then
    break
  fi
  bluetoothctl connect "$BT_MAC" >/dev/null 2>&1 || true
  sleep 2
done

# 4. Route default audio sink to BT3401 if connected, else wired 3.5mm Stereo
sleep 1
BT_SINK_ID="$(wpctl status 2>/dev/null | awk '/Sinks:/,/Sources:/' | grep -i 'BT3401' | grep -oE '[0-9]+\.' | head -n1 | tr -d '.')"
if [ -n "$BT_SINK_ID" ]; then
  wpctl set-default "$BT_SINK_ID" >/dev/null 2>&1 || true
  wpctl set-volume "$BT_SINK_ID" 0.85 >/dev/null 2>&1 || true
else
  WIRED_ID="$(wpctl status 2>/dev/null | awk '/Sinks:/,/Sources:/' | grep -i 'Built-in Audio Stereo' | grep -oE '[0-9]+\.' | head -n1 | tr -d '.')"
  if [ -n "$WIRED_ID" ]; then
    wpctl set-default "$WIRED_ID" >/dev/null 2>&1 || true
  fi
fi

# 5. Play crisp power-on ready chime so you hear the Pi is online with no screen
if command -v pw-play >/dev/null 2>&1 && [ -f "$CHIME_WAV" ]; then
  pw-play "$CHIME_WAV" >/dev/null 2>&1 || true
fi

