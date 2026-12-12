// HC-SR04 on the classic ESP32. ECHO MUST pass through the 5-to-3.3 V divider.
constexpr uint8_t trig = 14;
constexpr uint8_t echo = 34;

void setup() {
  Serial.begin(115200);
  pinMode(trig, OUTPUT);
  digitalWrite(trig, LOW);
  pinMode(echo, INPUT);
}

void loop() {
  digitalWrite(trig, HIGH);
  delayMicroseconds(10);
  digitalWrite(trig, LOW);
  unsigned long timeUs = pulseIn(echo, HIGH, 30000);
  if (timeUs == 0) {
    Serial.println("No echo");
  } else {
    Serial.printf("%.1f cm\n", timeUs * 0.0343f / 2);
  }
  delay(200);
}
