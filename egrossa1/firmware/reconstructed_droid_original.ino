/*
 * RECONSTRUCTED FIRMWARE - DROID AUTONOMOUS ROVER
 * Reverse-engineered directly from ATmega328P Flash ROM Dump (egrossa1/firmware_dump.hex)
 *
 * Microcontroller: Arduino Uno (ATmega328P) @ 16 MHz
 * Serial Baud Rate: 9600 Baud
 *
 * Connected Droid Components:
 *   1. Dual Ultrasonic Distance Sensors (HC-SR04):
 *      - Left Sensor:  TRIG = Pin 12, ECHO = Pin 13
 *      - Right Sensor: TRIG = Pin 15 (A1), ECHO = Pin 16 (A2)
 *      - Obstacle Avoidance Threshold: 26 cm
 *
 *   2. Dual Infrared (IR) Boundary / Line Sensors:
 *      - Left IR Sensor:  Pin 2 (Digital Input)
 *      - Right IR Sensor: Pin 4 (Digital Input)
 *      - Logic: Triggers "BOUNDARY DETECTED!"
 *
 *   3. Dual H-Bridge DC Motor Driver (L298N / TB6612):
 *      - Left Motor PWM (Speed):  Pin 5 (Forward Speed: 170, Rev: 150)
 *      - Right Motor PWM (Speed): Pin 3 (Forward Speed: 170, Rev: 150)
 *      - Motor Direction Control: Pins 6, 7, 8, 9
 *
 * Behavior:
 *   - Continuous navigation with boundary avoidance and dual-ultrasonic obstacle avoidance.
 *   - When obstacle detected (< 26 cm): Stops, backs up, compares Left vs Right clearance,
 *     and turns toward the side with more open space ("TURNING LEFT" / "TURNING RIGHT").
 */

// --- PIN ASSIGNMENTS ---
const int PIN_IR_LEFT   = 2;
const int PIN_IR_RIGHT  = 4;

const int PIN_MOTOR_R_PWM = 3;  // Right motor speed PWM
const int PIN_MOTOR_L_PWM = 5;  // Left motor speed PWM

const int PIN_IN1 = 6;          // Motor direction control pins
const int PIN_IN2 = 7;
const int PIN_IN3 = 8;
const int PIN_IN4 = 9;

const int PIN_US_LEFT_TRIG  = 12;
const int PIN_US_LEFT_ECHO  = 13;

const int PIN_US_RIGHT_TRIG = 15; // Analog Pin A1
const int PIN_US_RIGHT_ECHO = 16; // Analog Pin A2

const int OBSTACLE_THRESHOLD_CM = 26;

// Motor speeds identified from disassembly constants
const int SPEED_FORWARD = 170;
const int SPEED_TURN    = 170;
const int SPEED_REVERSE = 150;

long measureDistanceCm(int trigPin, int echoPin) {
  digitalWrite(trigPin, LOW);
  delayMicroseconds(2);
  digitalWrite(trigPin, HIGH);
  delayMicroseconds(10);
  digitalWrite(trigPin, LOW);

  long duration = pulseIn(echoPin, HIGH, 30000); // 30ms timeout (~5m max)
  if (duration == 0) return 400; // No echo / out of range
  return duration / 58.2; // Convert microseconds to cm
}

void stopRobot() {
  analogWrite(PIN_MOTOR_L_PWM, 0);
  analogWrite(PIN_MOTOR_R_PWM, 0);
  digitalWrite(PIN_IN1, LOW);
  digitalWrite(PIN_IN2, LOW);
  digitalWrite(PIN_IN3, LOW);
  digitalWrite(PIN_IN4, LOW);
}

void moveForward() {
  analogWrite(PIN_MOTOR_L_PWM, SPEED_FORWARD);
  analogWrite(PIN_MOTOR_R_PWM, SPEED_FORWARD);
  digitalWrite(PIN_IN1, LOW);
  digitalWrite(PIN_IN2, HIGH);
  digitalWrite(PIN_IN3, HIGH);
  digitalWrite(PIN_IN4, LOW);
}

void moveBackward() {
  analogWrite(PIN_MOTOR_L_PWM, SPEED_REVERSE);
  analogWrite(PIN_MOTOR_R_PWM, SPEED_REVERSE);
  digitalWrite(PIN_IN1, HIGH);
  digitalWrite(PIN_IN2, LOW);
  digitalWrite(PIN_IN3, LOW);
  digitalWrite(PIN_IN4, HIGH);
}

void turnLeft() {
  analogWrite(PIN_MOTOR_L_PWM, SPEED_TURN);
  analogWrite(PIN_MOTOR_R_PWM, SPEED_TURN);
  digitalWrite(PIN_IN1, HIGH);
  digitalWrite(PIN_IN2, LOW);
  digitalWrite(PIN_IN3, HIGH);
  digitalWrite(PIN_IN4, LOW);
}

void turnRight() {
  analogWrite(PIN_MOTOR_L_PWM, SPEED_TURN);
  analogWrite(PIN_MOTOR_R_PWM, SPEED_TURN);
  digitalWrite(PIN_IN1, LOW);
  digitalWrite(PIN_IN2, HIGH);
  digitalWrite(PIN_IN3, LOW);
  digitalWrite(PIN_IN4, HIGH);
}

void setup() {
  Serial.begin(9600);

  // Motor pins
  pinMode(PIN_MOTOR_L_PWM, OUTPUT);
  pinMode(PIN_MOTOR_R_PWM, OUTPUT);
  pinMode(PIN_IN1, OUTPUT);
  pinMode(PIN_IN2, OUTPUT);
  pinMode(PIN_IN3, OUTPUT);
  pinMode(PIN_IN4, OUTPUT);

  // Ultrasonic pins
  pinMode(PIN_US_LEFT_TRIG, OUTPUT);
  pinMode(PIN_US_LEFT_ECHO, INPUT);
  pinMode(PIN_US_RIGHT_TRIG, OUTPUT);
  pinMode(PIN_US_RIGHT_ECHO, INPUT);

  // IR Boundary sensors
  pinMode(PIN_IR_LEFT, INPUT);
  pinMode(PIN_IR_RIGHT, INPUT);

  stopRobot();
  delay(1000);
}

void loop() {
  // 1. Read IR Boundary / Line sensors
  int irLeft  = digitalRead(PIN_IR_LEFT);
  int irRight = digitalRead(PIN_IR_RIGHT);

  Serial.print("IR LEFT: ");
  Serial.print(irLeft);
  Serial.print(" | IR RIGHT: ");
  Serial.println(irRight);

  // Check Boundary
  if (irLeft == HIGH || irRight == HIGH) {
    Serial.println("BOUNDARY DETECTED!");
    stopRobot();
    delay(150);
    moveBackward();
    delay(300);
    stopRobot();
    delay(150);

    if (irLeft == HIGH && irRight == LOW) {
      turnRight();
      delay(300);
    } else if (irRight == HIGH && irLeft == LOW) {
      turnLeft();
      delay(300);
    } else {
      turnRight();
      delay(400);
    }
    stopRobot();
    delay(150);
    return;
  }

  // 2. Read Ultrasonic Distance Sensors
  long leftDist  = measureDistanceCm(PIN_US_LEFT_TRIG, PIN_US_LEFT_ECHO);
  delay(10);
  long rightDist = measureDistanceCm(PIN_US_RIGHT_TRIG, PIN_US_RIGHT_ECHO);

  Serial.print("LEFT DISTANCE: ");
  Serial.print(leftDist);
  Serial.print(" cm | RIGHT DISTANCE: ");
  Serial.print(rightDist);
  Serial.println(" cm");

  // 3. Obstacle Avoidance Decision Logic
  if (leftDist < OBSTACLE_THRESHOLD_CM || rightDist < OBSTACLE_THRESHOLD_CM) {
    Serial.println("OBSTACLE DETECTED!");
    stopRobot();
    delay(150);
    moveBackward();
    delay(300);
    stopRobot();
    delay(150);

    // Steer towards the clearer side
    if (rightDist > leftDist) {
      Serial.println("TURNING RIGHT");
      turnRight();
      delay(400);
    } else {
      Serial.println("TURNING LEFT");
      turnLeft();
      delay(400);
    }
    stopRobot();
    delay(150);
  } else {
    // Path is clear: Drive forward
    moveForward();
    delay(50);
  }
}

