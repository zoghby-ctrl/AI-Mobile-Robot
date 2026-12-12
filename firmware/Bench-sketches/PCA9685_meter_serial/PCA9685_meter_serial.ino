#include <Wire.h>

// USB-powered logic test. Leave the servo supply and all servos disconnected.
constexpr uint8_t boardAddress = 0x40;  // Default when A0 through A5 are clear.
constexpr uint8_t mode1 = 0x00;
constexpr uint8_t mode2 = 0x01;
constexpr uint8_t channel0OnLow = 0x06;
constexpr uint8_t fullOnOrOff = 0x10;   // Bit 4 in the ON_H or OFF_H register.
bool ready = false;

bool writeRegister(uint8_t reg, uint8_t value) {
  Wire.beginTransmission(boardAddress);
  Wire.write(reg);
  Wire.write(value);
  return Wire.endTransmission() == 0;
}

bool setChannel0(bool high) {
  // Write all four channel registers in order. The output changes on STOP.
  Wire.beginTransmission(boardAddress);
  Wire.write(channel0OnLow);
  Wire.write(uint8_t(0));                      // ON_L
  Wire.write(uint8_t(high ? fullOnOrOff : 0));  // ON_H
  Wire.write(uint8_t(0));                      // OFF_L
  Wire.write(uint8_t(high ? 0 : fullOnOrOff));  // OFF_H
  return Wire.endTransmission() == 0;
}

void setup() {
  Serial.begin(115200);
  if (!Wire.begin(21, 22, 100000)) {
    Serial.println("ESP32 I2C initialization failed.");
    return;
  }
  if (!writeRegister(mode1, 0x20)) {  // Awake, auto-increment enabled.
    Serial.println("No reply at 0x40. Unplug USB and check labels, jumpers and address straps.");
    return;
  }
  delay(1);  // Allow the PCA9685 oscillator to start.
  if (!writeRegister(mode2, 0x04) || !setChannel0(false)) {
    Serial.println("PCA9685 initialization failed. Check connections with USB unplugged.");
    return;
  }
  ready = true;
  Serial.println("Ready. CH0 LOW. Send 1 for HIGH or 0 for LOW.");
}

void loop() {
  if (!ready || !Serial.available()) return;
  char key = Serial.read();
  if (key != '0' && key != '1') return;
  bool high = (key == '1');
  if (!setChannel0(high)) {
    ready = false;
    Serial.println("I2C write failed. Unplug USB and check connections before retrying.");
    return;
  }
  Serial.println(high ? "CH0 HIGH" : "CH0 LOW");
}
