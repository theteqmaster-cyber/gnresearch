# egrossa1: Autonomous Ground Robotics Architecture & Opportunity Roadmap

> **Platform:** egrossa1 / ShopDroid Terrestrial Autonomous Mobile Robot (AMR)  
> **Embedded Core:** Arduino Uno (ATmega328P) via USB CDC-ACM (`FIREPHX 0843:5740`)  
> **Host Middleware:** ROS 2 Jazzy Jalisco (`/opt/ros/jazzy`) on Linux  
> **Ecosystem Integration:** NUST CS & Mechatronics / M.P.A.S Sovereign Fleet  

---

## 1. System Architecture Overview

The system utilizes a **Hierarchical Distributed Control Model**, separating hard real-time motor actuation from high-level spatial perception and planning:

```mermaid
graph TD
    subgraph Host ["Level 1: Host Controller (Linux / ROS 2 Jazzy)"]
        Nav2["Nav2 / Autonomous Planner"]
        Teleop["Keyboard / Web Teleop (teleop_keyboard.py)"]
        Bridge["ROS 2 Serial Bridge (cmd_vel_to_serial_bridge.py)"]
        Teleop --> Bridge
        Nav2 -->|/cmd_vel| Bridge
    end

    subgraph SerialLink ["USB Serial Link (115200 Baud)"]
        USB["/dev/ttyACM0 (FIREPHX CDC-ACM)"]
    end

    subgraph MCU ["Level 0: Microcontroller HAL (Arduino Uno)"]
        Failsafe["750ms Hardware Watchdog Timer"]
        PWMGen["Dual PWM & Direction Logic"]
        Sensors["Analog/Digital Safety Bumpers"]
    end

    subgraph Hardware ["Actuation & Drive Train"]
        Driver["Dual H-Bridge Motor Driver (L298N / BTS7960)"]
        Motors["Left & Right Geared DC Motors (Differential Drive)"]
        Battery["12V LiFePO4 / Li-ion Battery Pack"]
    end

    Bridge <==>|Bi-directional Serial| USB
    USB <==> MCU
    MCU --> Driver
    Battery --> Driver
    Driver --> Motors
```

---

## 2. Hardware Implementation: Getting It Moving

### A. Recommended Wiring Matrix (Arduino Uno to Dual H-Bridge)

| Arduino Uno Pin | Function | Driver Pin (e.g. L298N / TB6612) | Notes |
| :--- | :--- | :--- | :--- |
| **Pin 5 (PWM)** | Left Motor Speed | `ENA` / `PWMA` | Hardware 8-bit timer PWM (0–255) |
| **Pin 7** | Left Direction A | `IN1` / `AIN1` | Digital output |
| **Pin 8** | Left Direction B | `IN2` / `AIN2` | Digital output |
| **Pin 6 (PWM)** | Right Motor Speed | `ENB` / `PWMB` | Hardware 8-bit timer PWM (0–255) |
| **Pin 9** | Right Direction A | `IN3` / `BIN1` | Digital output |
| **Pin 10** | Right Direction B | `IN4` / `BIN2` | Digital output |
| **GND** | Logic Common | `GND` | **Must share common ground with motor battery** |
| **Pin 13** | Status Indicator | Built-in LED | Visual packet activity / Watchdog alert |

> [!CAUTION]
> **Power Isolation Rule:** Never power DC drive motors from the Arduino 5V pin. Motors induce inductive flyback spikes and large current draws that will reset or damage the microcontroller. Always use an external battery (7.4V–12V) connected to the driver's power terminals, while connecting the battery GND to the Arduino GND.

---

## 3. High-Priority Features & Opportunities

### Phase 1: Immediate Locomotion & Safety
- **Watchdog Auto-Brake (Implemented):** If communication with the host PC drops for > 750ms, the Uno instantly zeroes all PWM outputs to prevent runaways.
- **Bi-directional Differential Protocol (Implemented):** Compact serial commands (`M <left> <right>`) enabling smooth arc steering and in-place spinning.
- **Hardware Emergency Stop:** Physical normally-closed switch in line with driver enable pins or battery relay.

### Phase 2: Sensor Augmentation (Hard Real-Time Obstacle Avoidance)
- **Ultrasonic / ToF Ranging:** Connect 3x HC-SR04 or VL53L0X sensors (Front-Center, Front-Left, Front-Right) to pins A0–A3. When distance `< 20 cm`, Arduino overrides host commands and halts immediately.
- **Wheel Encoders & Closed-Loop PID:** Add optical or Hall-effect quadrature encoders to Uno interrupt pins (Pin 2 and Pin 3) for tick-counting, allowing precise straight-line travel and odometry feedback.
- **Battery Voltage Telemetry:** Voltage divider connected to Analog Pin A0 to report battery state of charge (SoC) back to ROS 2.

### Phase 3: Autonomous Navigation & ROS 2 Integration
- **Direct Nav2 Compatibility:** The included `cmd_vel_to_serial_bridge.py` subscribes to `/cmd_vel`, allowing Nav2 waypoint navigation in rural simulation and physical environments.
- **SLAM (Simultaneous Localization & Mapping):** Mount a budget 2D LiDAR (RPLIDAR A1 / LD19) connected to the host PC running `slam_toolbox`.
- **IMU Sensor Fusion:** Add an MPU6050 or BNO055 IMU for pitch/roll attitude monitoring when traversing slopes and unpaved terrain.

---

## 4. Strategic Commercial & Applied Opportunities

### 1. Rural Last-Mile Delivery Droid (ShopDroid Expansion)
* **Application:** Autonomous transport of medical supplies, essential pantry kits, and documents between rural business centers and remote homesteads.
* **Value:** Bypasses unpaved road degradation and flash flood chokepoints where standard 4-wheel vehicles get stuck.

### 2. Smart Agriculture & Autonomous Field Scouting (egrossa)
* **Application:** Soil moisture profiling, automated row navigation, weed identification, and micro-spraying.
* **Value:** Replaces manual backpack spraying and provides georeferenced soil telemetry to local farmers.

### 3. Grounds & Facility Maintenance (thelawnguru Synergy)
* **Application:** Autonomous perimeter patrolling, commercial grass management, and security inspection.
* **Value:** Lower operational cost and silent, zero-emission electric maintenance.

### 4. Fleet Cloud Telemetry (M.P.A.S Ecosystem)
* **Application:** Stream real-time GPS, battery health, and mission state to `service.mphathisi.com` via Cloudflare zero-trust tunnels.

