/*
 * egrossa1 - Hardware Diagnostic & Serial Echo
 * Tests LED Pin 13 and streams serial heartbeat @ 115200 baud
 */

const int PIN_LED = 13;
unsigned long counter = 0;

void setup() {
  pinMode(PIN_LED, OUTPUT);
  Serial.begin(115200);
}

void loop() {
  digitalWrite(PIN_LED, HIGH);
  delay(500);
  digitalWrite(PIN_LED, LOW);
  delay(500);

  counter++;
  Serial.print(F("[EGROSSA1_ALIVE] Heartbeat #"));
  Serial.print(counter);
  Serial.print(F(" | Uptime: "));
  Serial.print(millis() / 1000);
  Serial.println(F("s"));
}

