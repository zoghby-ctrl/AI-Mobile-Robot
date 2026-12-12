#include <Wire.h>

constexpr uint8_t pcaAddress = 0x40;
uint8_t selectedChannel = 0;
bool ready = false;

bool writeRegister(uint8_t reg, uint8_t value) {
  Wire.beginTransmission(pcaAddress);
  Wire.write(reg);
  Wire.write(value);
  return Wire.endTransmission() == 0;
}

// At 50 Hz one frame lasts 20 ms. Zero disables just this channel.
bool setPulse(uint8_t channel, uint16_t microseconds) {
  uint16_t ticks = (uint32_t(microseconds) * 4096 + 10000) / 20000;
  Wire.beginTransmission(pcaAddress);
  Wire.write(uint8_t(0x06 + 4 * channel));  // LEDn_ON_L
  Wire.write(uint8_t(0));
  Wire.write(uint8_t(0));
  Wire.write(uint8_t(ticks));
  Wire.write(uint8_t(microseconds ? ticks >> 8 : 0x10));  // Full OFF
  return Wire.endTransmission() == 0;
}

bool initializeServos() {
  if (!Wire.begin(21, 22, 100000)) return false;
  if (!writeRegister(0x00, 0x30)) return false;  // Sleep, auto-increment on
  if (!writeRegister(0xFE, 121)) return false;   // 50 Hz, nominal 25 MHz clock
  if (!writeRegister(0x01, 0x04)) return false;  // Non-inverted totem-pole
  for (uint8_t ch = 0; ch < 16; ++ch) {
    if (!setPulse(ch, 0)) return false;
  }
  if (!writeRegister(0x00, 0x20)) return false;  // Wake
  delay(2);
  return true;
}

void setup() {
  Serial.begin(115200);
  ready = initializeServos();
  Serial.println(ready ? "Ready. 0=pan 1=tilt 2=left arm 3=right arm; c=center l/r=small move x=release selected"
                       : "Check PCA9685 address 0x40 and its four ESP32 wires.");
}

void loop() {
  if (!ready || !Serial.available()) return;
  char command = Serial.read();
  if (command >= '0' && command <= '3') {
    selectedChannel = command - '0';
    Serial.printf("CH%u selected\n", selectedChannel);
    return;
  }
  uint16_t pulse;
  switch (command) {
    case 'c': pulse = 1500; break;
    case 'l': pulse = 1400; break;
    case 'r': pulse = 1600; break;
    case 'x': pulse = 0; break;
    default: return;
  }
  if (!setPulse(selectedChannel, pulse)) {
    ready = false;
    Serial.println("I2C write failed. Switch off servo power and check wiring.");
  }
}
