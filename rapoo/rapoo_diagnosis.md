# Rapoo Wireless Mouse Disconnect Issue - Root Cause & Solutions

## 1. System & Device Investigation Findings

We inspected the system hardware, Bluetooth subsystem (`bluez`), kernel logs (`dmesg`), and power management configuration. Here is what was discovered:

### A. Device Connection State
- **Mouse**: `RAPOO BleMouse` (MAC: `ED:8E:0E:78:47:B5`)
  - Initial State:
    - `Connected: yes`
    - `Paired: no`
    - `Trusted: no`
    - `Address type: random`
  - **The Problem**: Because the mouse was **neither paired nor trusted**, BlueZ treated it as an unauthenticated, temporary BLE connection. When the mouse went idle and initiated low-power sleep mode, BlueZ dropped the connection and refused or dropped incoming re-connection packets when you tried moving the mouse again.
  - **Immediate Fix Applied**: Executed `bluetoothctl trust` and `bluetoothctl pair`. It is now paired and trusted.

- **Keyboard**: `RAPOO BT4.0 KB` (MAC: `B4:EE:25:E1:60:93`)
  - `Paired: yes`
  - `Trusted: yes` (updated)
  - This explains why the keyboard remained stable while the mouse was intermittently dropping.

---

### B. Intel Bluetooth USB Controller Autosuspend
- **Bluetooth Controller**: `8087:0a2b Intel Corp. Bluetooth wireless interface` on USB bus `1-8`
- **Current Power Setting**:
  - `power/control = auto`
  - `autosuspend_delay_ms = 2000` (2 seconds)
  - `usbcore.autosuspend = 2`
- **The Problem**: The Linux kernel suspends the Bluetooth USB adapter after only **2 seconds** of inactivity. When you don't move the mouse for a couple of seconds, the Bluetooth controller goes to sleep. Waking it up causes packet lag (evident in Xorg logs: `event processing lagging behind by 50ms`), BLE connection timeouts, and eventual disconnection.

---

### C. Rapoo Hardware Sleep Modes & BLE vs BT3.0 vs 2.4G
- Most multi-mode Rapoo mice (e.g., M100, M200, M300, M500, MT750, 9300M combo) provide 3 connection options:
  1. **2.4 GHz USB Dongle**: Most reliable, zero Bluetooth driver interference, instant wake.
  2. **RAPOO BT3.0 Mouse (Classic Bluetooth)**: Uses standard Bluetooth HID without BLE GATT sleep quirks.
  3. **RAPOO BleMouse (Bluetooth Low Energy)**: Aggressive hardware sleep timer (shuts off radio after 15–30 minutes of inactivity to save battery).

---

## 2. Recommended Permanent Fixes

### Step 1: Prevent Bluetooth Controller USB Sleep (Permanent)
Run this command in your terminal with `sudo` to permanently stop Linux from putting your Intel Bluetooth chip to sleep:

```bash
sudo bash -c 'cat << "EOF" > /etc/udev/rules.d/50-bluetooth-no-autosuspend.rules
ACTION=="add", SUBSYSTEM=="usb", ATTR{idVendor}=="8087", ATTR{idProduct}=="0a2b", ATTR{power/control}="on"
EOF'

sudo udevadm control --reload-rules && sudo udevadm trigger
```

### Step 2: Use BT 3.0 or 2.4G Dongle if BLE Sleep Continues
If the mouse's internal firmware still enters deep sleep:
1. **Option A (2.4G Dongle)**: Plug in the small Rapoo USB nano-receiver and switch the mouse button to 2.4G mode. This completely bypasses Bluetooth sleep timers.
2. **Option B (BT 3.0 Channel)**: Turn on Bluetooth pairing mode on the mouse and pair to **`RAPOO BT3.0 Mouse`** instead of `RAPOO BleMouse`. Classic Bluetooth handles mouse re-awakening much more reliably on Linux.
