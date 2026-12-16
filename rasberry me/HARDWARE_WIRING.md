# Master Pi 4 — Hardware & Breadboard Wiring Ledger

Tracks every physical component, jumper wire color, and breadboard coordinate attached to **Master Pi 4 (`Raspberry Pi 4 Model B Rev 1.5`)** so future wiring diagrams stay 100% accurate.

---

## 1. Currently Connected Peripherals (Active)
| Peripheral | Interface | Details |
| :--- | :--- | :--- |
| **Sony IMX500 AI Camera** | CSI Ribbon (`CAM`) | 12.3 MP sensor (`4056×3040`), on-sensor NPU, live in `masterpi.service` |
| **BT3401 Clock Speaker** | Bluetooth Classic (`41:42:49:66:85:B5`) | A2DP Sink + HFP + MAP `0x1132` auto clock sync |
| **Wired Speakers** | 3.5 mm Analog Jack | PipeWire sink `Built-in Audio Stereo` (fallback / toggleable) |

---

## 2. Staged Breadboard & Sensor Inventory (Not Wired to GPIO Yet)

### A. Solderless Breadboard (`20261129_034442.jpg`, `20261129_034446.jpg`)
- **Type:** Full-size **830-point** white solderless breadboard (`63` columns `1–63`, rows `a–e` and `f–j`).
- **Power Rails:** Top and bottom continuous `+` (red) and `-` (blue) rails (10 groups of 5 tie-points per rail, continuous unbroken bus line).
- **Current State:** Empty / clean — ready for future component placement.

### B. Ultrasonic Distance Sensor (`20261129_034456.jpg`)
- **Board Variant:** Blue PCB labeled **`2020`** (`U1: LM324`, `U2`, `U3`, multi-mode jumper pads `R4+R5/1-WIRE`, `R4/IIC`, `R5/UART`, `Echo/Tx/SDA`, `Trig/Rx/SCL` — standard GPIO Trigger/Echo mode by default with R4 & R5 unpopulated).
- **Pre-Attached 4-Pin Dupont Wire Color Map (Header `J1`, left-to-right viewing PCB back):**

| Sensor Pin (`J1`) | Alternate Mode Label | Jumper Wire Color | Planned Pi 4 Connection (Future) |
| :--- | :--- | :--- | :--- |
| **`Gnd`** | GND | **Purple** | Pi GND (e.g., Physical Pin 6 / 9 / 14) |
| **`Echo`** | `Echo/Tx/SDA` | **Yellow** | Pi GPIO *(see 3.3V safety note below!)* |
| **`Trig`** | `Trig/Rx/SCL` | **Brown** | Pi GPIO (e.g., GPIO23 / Pin 16) |
| **`Vcc`** | Power | **Blue** | Pi 3.3V (Pin 1) or 5V (Pin 2) |

> **⚠️ Raspberry Pi 4 GPIO Safety Note (Important When Wiring Later):**
> Raspberry Pi 4 GPIO pins are **strictly 3.3V logic** (never 5V tolerant).
> - If `Vcc` (Blue) is wired to **5V**, you **MUST** put a resistor voltage divider (`1 kΩ` series + `2 kΩ` to GND) on `Echo` (Yellow) before connecting to any Pi GPIO pin.
> - Many `2020` multi-mode HC-SR04P boards run natively on **3.3V** (`Pin 1`), which keeps `Echo` safely at 3.3V — verify range at 3.3V first before ever touching 5V.

---

## 3. Wiring Change Log
- **2026-11-29:** Logged empty 830-point breadboard and 4-wire (`Purple=GND, Yellow=Echo, Brown=Trig, Blue=Vcc`) `2020` ultrasonic sensor module from photos `20261129_034442.jpg`, `20261129_034446.jpg`, and `20261129_034456.jpg`.

