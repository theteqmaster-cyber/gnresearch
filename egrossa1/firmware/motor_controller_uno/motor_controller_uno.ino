/*
 * egrossa1 - High-Reliability Motor Controller Firmware
 * Target Microcontroller: Arduino Uno (ATmega328P)
 * USB Interface: FIREPHX USB SER / CDC-ACM
 *
 * Designed for: Differential Drive Ground Rover (ShopDroid / egrossa)
 * Supports: L298N, TB6612FNG, BTS7960, or Dual H-Bridge Drivers
 *
 * Pin Mapping (Standard Arduino Uno PWM + Digital Pins):
 *   Left Motor:
 *     ENA (PWM Speed)    : Pin 5
 *     IN1 (Direction 1)  : Pin 7
 *     IN2 (Direction 2)  : Pin 8
 *   Right Motor:
 *     ENB (PWM Speed)    : Pin 6
 *     IN3 (Direction 1)  : Pin 9
 *     IN4 (Direction 2)  : Pin 10
 *   Diagnostics:
 *     Built-in LED       : Pin 13
 *
 * Serial Command Protocol (115200 baud):
 *   'M <left_pwm> <right_pwm>\n' -> Differential drive (-255 to 255 for each side)
 *   'F [speed]\n'                -> Move forward (default speed: 180)
 *   'B [speed]\n'                -> Move backward
 *   'L [speed]\n'                -> Spin left (pivot in place)
 *   'R [speed]\n'                -> Spin right (pivot in place)
 *   'S\n'                        -> Emergency stop
 *   'PING\n'                     -> Echo 'PONG' and report status
 *
 * Fail-safe:
 *   Includes a 750ms Watchdog Timer. If serial communication drops,
 *   the motors automatically brake to prevent runaway vehicle.
 */

// --- Pin Definitions ---
const int PIN_ENA = 5;  // PWM pin Left
const int PIN_IN1 = 7;
const int PIN_IN2 = 8;

const int PIN_ENB = 6;  // PWM pin Right
const int PIN_IN3 = 9;
const int PIN_IN4 = 10;

const int PIN_LED = 13; // Status LED

// --- Safety & Watchdog ---
const unsigned long WATCHDOG_TIMEOUT_MS = 750;
unsigned long lastPacketTime = 0;
bool isFailsafeActive = false;

// Current motor speeds (-255 to 255)
int targetLeft = 0;
int targetRight = 0;

void setMotorLeft(int speed) {
  speed = constrain(speed, -255, 255);
  if (speed > 0) {
    digitalWrite(PIN_IN1, HIGH);
    digitalWrite(PIN_IN2, LOW);
    analogWrite(PIN_ENA, speed);
  } else if (speed < 0) {
    digitalWrite(PIN_IN1, LOW);
    digitalWrite(PIN_IN2, HIGH);
    analogWrite(PIN_ENA, -speed);
  } else {
    digitalWrite(PIN_IN1, LOW);
    digitalWrite(PIN_IN2, LOW);
    analogWrite(PIN_ENA, 0);
  }
}

void setMotorRight(int speed) {
  speed = constrain(speed, -255, 255);
  if (speed > 0) {
    digitalWrite(PIN_IN3, HIGH);
    digitalWrite(PIN_IN4, LOW);
    analogWrite(PIN_ENB, speed);
  } else if (speed < 0) {
    digitalWrite(PIN_IN3, LOW);
    digitalWrite(PIN_IN4, HIGH);
    analogWrite(PIN_ENB, -speed);
  } else {
    digitalWrite(PIN_IN3, LOW);
    digitalWrite(PIN_IN4, LOW);
    analogWrite(PIN_ENB, 0);
  }
}

void emergencyStop() {
  targetLeft = 0;
  targetRight = 0;
  setMotorLeft(0);
  setMotorRight(0);
}

void setup() {
  pinMode(PIN_ENA, OUTPUT);
  pinMode(PIN_IN1, OUTPUT);
  pinMode(PIN_IN2, OUTPUT);

  pinMode(PIN_ENB, OUTPUT);
  pinMode(PIN_IN3, OUTPUT);
  pinMode(PIN_IN4, OUTPUT);

  pinMode(PIN_LED, OUTPUT);

  emergencyStop();

  Serial.begin(115200);
  while (!Serial && millis() < 2000) {
    // Wait for serial monitor or USB host
  }

  // Flash LED 3 times on boot
  for (int i = 0; i < 3; i++) {
    digitalWrite(PIN_LED, HIGH);
    delay(100);
    digitalWrite(PIN_LED, LOW);
    delay(100);
  }

  lastPacketTime = millis();
  Serial.println(F("[EGROSSA1_READY] Motor Controller initialized. Failsafe: 750ms"));
}

String inputBuffer = "";

void processCommand(String cmd) {
  cmd.trim();
  if (cmd.length() == 0) return;

  lastPacketTime = millis();
  isFailsafeActive = false;
  digitalWrite(PIN_LED, HIGH);

  char firstChar = toupper(cmd.charAt(0));

  if (firstChar == 'M') {
    // Format: "M <left> <right>"
    int spaceIndex = cmd.indexOf(' ');
    if (spaceIndex != -1) {
      int secondSpace = cmd.indexOf(' ', spaceIndex + 1);
      if (secondSpace != -1) {
        targetLeft = cmd.substring(spaceIndex + 1, secondSpace).toInt();
        targetRight = cmd.substring(secondSpace + 1).toInt();
      } else {
        targetLeft = cmd.substring(spaceIndex + 1).toInt();
        targetRight = targetLeft;
      }
      setMotorLeft(targetLeft);
      setMotorRight(targetRight);
      Serial.print(F("ACK M "));
      Serial.print(targetLeft);
      Serial.print(F(" "));
      Serial.println(targetRight);
      return;
    }
  } else if (firstChar == 'F') {
    // Forward
    int spd = 180;
    int spaceIndex = cmd.indexOf(' ');
    if (spaceIndex != -1) spd = cmd.substring(spaceIndex + 1).toInt();
    targetLeft = spd;
    targetRight = spd;
    setMotorLeft(targetLeft);
    setMotorRight(targetRight);
    Serial.println(F("ACK F"));
    return;
  } else if (firstChar == 'B') {
    // Backward
    int spd = 180;
    int spaceIndex = cmd.indexOf(' ');
    if (spaceIndex != -1) spd = cmd.substring(spaceIndex + 1).toInt();
    targetLeft = -spd;
    targetRight = -spd;
    setMotorLeft(targetLeft);
    setMotorRight(targetRight);
    Serial.println(F("ACK B"));
    return;
  } else if (firstChar == 'L') {
    // Turn Left (skid-steer: Left reverse, Right forward)
    int spd = 160;
    int spaceIndex = cmd.indexOf(' ');
    if (spaceIndex != -1) spd = cmd.substring(spaceIndex + 1).toInt();
    targetLeft = -spd;
    targetRight = spd;
    setMotorLeft(targetLeft);
    setMotorRight(targetRight);
    Serial.println(F("ACK L"));
    return;
  } else if (firstChar == 'R') {
    // Turn Right (skid-steer: Left forward, Right reverse)
    int spd = 160;
    int spaceIndex = cmd.indexOf(' ');
    if (spaceIndex != -1) spd = cmd.substring(spaceIndex + 1).toInt();
    targetLeft = spd;
    targetRight = -spd;
    setMotorLeft(targetLeft);
    setMotorRight(targetRight);
    Serial.println(F("ACK R"));
    return;
  } else if (firstChar == 'S') {
    // Stop
    emergencyStop();
    Serial.println(F("ACK S (STOP)"));
    return;
  } else if (cmd.equalsIgnoreCase("PING")) {
    Serial.println(F("PONG"));
    return;
  } else if (cmd.equalsIgnoreCase("STATUS")) {
    Serial.print(F("STATUS L="));
    Serial.print(targetLeft);
    Serial.print(F(" R="));
    Serial.print(targetRight);
    Serial.print(F(" SAFE="));
    Serial.println(isFailsafeActive ? F("TRIGGERED") : F("OK"));
    return;
  }

  Serial.println(F("ERR: Unknown command. Use: M <L> <R>, F, B, L, R, S, PING, STATUS"));
}

void loop() {
  // Read incoming serial commands
  while (Serial.available() > 0) {
    char c = (char)Serial.read();
    if (c == '\n' || c == '\r') {
      if (inputBuffer.length() > 0) {
        processCommand(inputBuffer);
        inputBuffer = "";
      }
    } else {
      if (inputBuffer.length() < 64) {
        inputBuffer += c;
      }
    }
  }

  // Safety Watchdog Check
  if (millis() - lastPacketTime > WATCHDOG_TIMEOUT_MS) {
    if (!isFailsafeActive && (targetLeft != 0 || targetRight != 0)) {
      emergencyStop();
      isFailsafeActive = true;
      digitalWrite(PIN_LED, LOW);
      Serial.println(F("[SAFETY] Watchdog timeout: Motors auto-braked."));
    }
  }
}

