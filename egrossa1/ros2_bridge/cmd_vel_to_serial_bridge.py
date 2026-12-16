#!/usr/bin/env python3
"""
egrossa1 - ROS 2 Jazzy cmd_vel to Serial Motor Bridge
Subscribes to '/cmd_vel' (geometry_msgs/Twist) and transmits
differential drive PWM motor commands to the Arduino Uno over USB.

Compatible with ROS 2 Jazzy & Nav2.
"""

import math
import sys
import time

try:
    import rclpy
    from rclpy.node import Node
    from geometry_msgs.msg import Twist
except ImportError:
    print("[!] ROS 2 python libraries not found. Did you source ROS 2?")
    print("    source /opt/ros/jazzy/setup.bash")
    sys.exit(1)

try:
    import serial
except ImportError:
    print("[!] pyserial not found. Run: pip install pyserial")
    sys.exit(1)


class CmdVelToSerialBridge(Node):
    def __init__(self):
        super().__init__('egrossa_serial_bridge')

        # Declare parameters with realistic defaults for a ground rover
        self.declare_parameter('port', '/dev/ttyACM0')
        self.declare_parameter('baud', 115200)
        self.declare_parameter('wheel_base', 0.28)       # Track width between wheels in meters
        self.declare_parameter('wheel_radius', 0.045)     # Wheel radius in meters
        self.declare_parameter('max_linear_speed', 1.0)  # Max speed in m/s corresponding to PWM 255
        self.declare_parameter('cmd_timeout', 0.5)       # Stop if no cmd_vel received in seconds

        self.port = self.get_parameter('port').get_parameter_value().string_value
        self.baud = self.get_parameter('baud').get_parameter_value().integer_value
        self.wheel_base = self.get_parameter('wheel_base').get_parameter_value().double_value
        self.max_linear_speed = self.get_parameter('max_linear_speed').get_parameter_value().double_value
        self.cmd_timeout = self.get_parameter('cmd_timeout').get_parameter_value().double_value

        self.get_logger().info(f"Connecting to Arduino on {self.port} at {self.baud} baud...")
        try:
            self.ser = serial.Serial(self.port, self.baud, timeout=0.1)
            time.sleep(1.5)  # Arduino boot time
            self.ser.flushInput()
            self.ser.flushOutput()
            self.get_logger().info("[OK] Connected to Arduino Uno motor controller.")
        except Exception as e:
            self.get_logger().error(f"Failed to open {self.port}: {e}")
            self.ser = None

        self.last_cmd_time = self.get_clock().now()

        # Subscribe to /cmd_vel
        self.subscription = self.create_subscription(
            Twist,
            '/cmd_vel',
            self.cmd_vel_callback,
            10
        )

        # 20 Hz loop for sending commands & watchdog maintenance
        self.timer = self.create_timer(0.05, self.timer_callback)
        self.target_l = 0
        self.target_r = 0

    def cmd_vel_callback(self, msg: Twist):
        self.last_cmd_time = self.get_clock().now()
        v = msg.linear.x
        omega = msg.angular.z

        # Differential kinematics:
        # Left wheel velocity = v - (omega * wheel_base / 2)
        # Right wheel velocity = v + (omega * wheel_base / 2)
        v_l = v - (omega * self.wheel_base / 2.0)
        v_r = v + (omega * self.wheel_base / 2.0)

        # Convert m/s to PWM (-255 to 255)
        pwm_l = int((v_l / self.max_linear_speed) * 255)
        pwm_r = int((v_r / self.max_linear_speed) * 255)

        self.target_l = max(-255, min(255, pwm_l))
        self.target_r = max(-255, min(255, pwm_r))

    def timer_callback(self):
        if not self.ser or not self.ser.is_open:
            return

        now = self.get_clock().now()
        dt = (now - self.last_cmd_time).nanoseconds / 1e9

        # Safety timeout: if no cmd_vel received recently, zero the motors
        if dt > self.cmd_timeout:
            self.target_l = 0
            self.target_r = 0

        cmd_str = f"M {self.target_l} {self.target_r}\n"
        try:
            self.ser.write(cmd_str.encode('utf-8'))
        except Exception as e:
            self.get_logger().warn(f"Serial write error: {e}")

        # Check for incoming feedback/telemetry from Uno
        try:
            while self.ser.in_waiting > 0:
                line = self.ser.readline().decode('utf-8', errors='replace').strip()
                if line:
                    self.get_logger().info(f"[ARDUINO] {line}")
        except Exception:
            pass

    def destroy_node(self):
        if self.ser and self.ser.is_open:
            try:
                self.ser.write(b"S\n")
                self.ser.close()
            except Exception:
                pass
        super().destroy_node()


def main(args=None):
    rclpy.init(args=args)
    bridge = CmdVelToSerialBridge()
    try:
        rclpy.spin(bridge)
    except KeyboardInterrupt:
        pass
    finally:
        bridge.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()

