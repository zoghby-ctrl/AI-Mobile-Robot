// Logic-only meter test. Disconnect servo power and all servos before upload.
// Measure CH0 signal relative to GND. This produces static levels, not servo PWM.
#include <Wire.h>

constexpr uint8_t address = 0x40;
constexpr uint8_t full = 0x10;
constexpr unsigned long intervalMs = 5000;
unsigned long lastChange;
bool ready = false;
bool high = false;

bool setLevel(bool on) {
  Wire.beginTransmission(address);
  Wire.write(uint8_t(0x06));  // LED0_ON_L through LED0_OFF_H
  Wire.write(uint8_t(0));
  Wire.write(uint8_t(on ? full : 0));
  Wire.write(uint8_t(0));
  Wire.write(uint8_t(on ? 0 : full));
  return Wire.endTransmission() == 0;
}

void setup() {
  Serial.begin(115200);
  if (!Wire.begin(21, 22, 100000)) {
    Serial.println("I2C initialization failed.");
    return;
  }
  Wire.beginTransmission(address);
  Wire.write(uint8_t(0x00));
  Wire.write(uint8_t(0x20));  // MODE1: awake, auto-increment
  if (Wire.endTransmission() != 0) {
    Serial.println("No PCA9685 at 0x40.");
    return;
  }
  delay(1);
  Wire.beginTransmission(address);
  Wire.write(uint8_t(0x01));
  Wire.write(uint8_t(0x04));  // MODE2: non-inverted, totem pole
  ready = Wire.endTransmission() == 0 && setLevel(false);
  lastChange = millis();
  Serial.println(ready ? "CH0 LOW. Toggling every five seconds." : "PCA9685 setup failed.");
}

void loop() {
  if (!ready || millis() - lastChange < intervalMs) return;
  high = !high;
  ready = setLevel(high);
  lastChange = millis();
  Serial.println(!ready ? "I2C error. Test halted." : (high ? "CH0 HIGH" : "CH0 LOW"));
}
