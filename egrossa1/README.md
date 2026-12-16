# egrossa1 — Arduino Uno Ground Rover & Hardware Interface

Quick-start suite for driving an Arduino Uno differential rover, scanning connected USB serial hardware, and bridging to ROS 2 Jazzy.

---

## 1. Hardware Scan Results (Connected USB Device)

A deep USB inspection revealed the connected microcontroller:

| Property | Value / Description |
| :--- | :--- |
| **Device Node** | `/dev/ttyACM0` |
| **Persistent Symlink** | `/dev/serial/by-id/usb-FIREPHX_USB_SER_FX2348N-if00` |
| **USB Vendor ID (VID)** | `0x0843` (`FIREPHX`) |
| **USB Product ID (PID)** | `0x5740` (`USB SER`) |
| **Serial Number** | `FX2348N` |
| **Kernel Driver** | `cdc_acm` (Standard Linux CDC-ACM modem driver) |
| **Bus / Endpoint** | Bus 001 Device 028, MaxPacketSize 64, 100mA max bus draw |
| **Microcontroller Type** | Arduino Uno Clone with FIREPHX USB-UART Bridge |

> [!WARNING]
> **Crucial Flashing Note for `0843:5740` (FIREPHX):**  
> Unlike original Arduino boards or standard CH340 clones, the `FIREPHX FX2348N` bridge chip often does **not** assert the auto-reset DTR signal required by `avrdude` during sketch upload.
> 
> **How to upload code successfully:**
> 1. Click **Upload** in the Arduino IDE (or trigger `avrdude` / `arduino-cli`).
> 2. Watch the status text at the bottom.
> 3. The exact instant it switches from **"Compiling sketch..."** to **"Uploading..."**, physically **press and release the RESET button** on the Arduino Uno board.
> 4. The bootloader will catch the upload stream immediately.
> *(Alternatively, use an external USB-UART adapter or ICSP/USBasp programmer connected to the 6-pin ICSP header).*

---

## 2. One-Time Setup: USB Port Permissions

By default on Linux, `/dev/ttyACM0` is owned by `root:dialout` (`660`). To allow your user account to access the serial port without `sudo`:

Run the included permissions script:
```bash
cd /home/mphatic/Desktop/gnresearch/egrossa1
./setup_permissions.sh
```
Or manually run:
```bash
sudo usermod -a -G dialout $USER
sudo chmod 666 /dev/ttyACM*
```
*(After adding to the dialout group, run `newgrp dialout` or re-login for permanent effect).*

---

## 3. Directory Layout

```
egrossa1/
├── setup_permissions.sh               # Quick permission fix + udev rule installer
├── ROADMAP_OPPORTUNITIES.md          # Complete architecture, opportunities & features
├── .venv/                             # Python 3 virtual environment with pyserial
├── scripts/
│   ├── scan_serial.py                 # Scans USB serial devices & probes baud rates
│   └── teleop_keyboard.py             # Interactive keyboard driving interface (WASD)
├── firmware/
│   ├── motor_controller_uno/
│   │   └── motor_controller_uno.ino   # Production dual H-bridge motor firmware + watchdog
│   └── test_blink_serial/
│       └── test_blink_serial.ino      # LED Pin 13 blink & serial heartbeat test
└── ros2_bridge/
    └── cmd_vel_to_serial_bridge.py    # ROS 2 Jazzy node bridging /cmd_vel -> Arduino
```

---

## 4. How to Use

### Step 1: Probe the Serial Connection
Run the serial scanner to verify port detection and check for incoming data:
```bash
./egrossa1/.venv/bin/python3 egrossa1/scripts/scan_serial.py
```

### Step 2: Flash the Motor Firmware
Open `firmware/motor_controller_uno/motor_controller_uno.ino` in Arduino IDE:
1. Select Board: **Arduino Uno**
2. Select Port: **/dev/ttyACM0**
3. Click **Upload** (remember the quick manual reset tap when "Uploading..." appears!).

### Step 3: Drive the Rover via Keyboard
Launch the keyboard teleoperation tool:
```bash
./egrossa1/.venv/bin/python3 egrossa1/scripts/teleop_keyboard.py
```
* **`W`** : Move Forward
* **`S`** : Move Backward
* **`A`** : Spin Left
* **`D`** : Spin Right
* **`SPACE`** : Emergency Stop / Brake
* **`+` / `-`** : Adjust PWM Speed (60 to 255)
* **`Q`** : Safely Exit

### Step 4: Bridge to ROS 2 Jazzy
If you want to control the rover from ROS 2 (e.g. Nav2, Gazebo, or `teleop_twist_keyboard`):
```bash
source /opt/ros/jazzy/setup.bash
./egrossa1/.venv/bin/python3 egrossa1/ros2_bridge/cmd_vel_to_serial_bridge.py
```
Then in another terminal publish velocity commands:
```bash
source /opt/ros/jazzy/setup.bash
ros2 topic pub /cmd_vel geometry_msgs/msg/Twist "{linear: {x: 0.3}, angular: {z: 0.0}}"
```

