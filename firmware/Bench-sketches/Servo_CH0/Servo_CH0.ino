#include <Wire.h>
#include <Adafruit_PWMServoDriver.h>

// One unloaded MG90S on channel zero. Commands arrive over USB at 115200.
constexpr uint8_t servoAddress = 0x40;
constexpr uint8_t channel = 0;
Adafruit_PWMServoDriver servoBoard(servoAddress);
bool ready = false;

void setup() {
  Serial.begin(115200);
  Wire.begin(21, 22);
  Wire.beginTransmission(servoAddress);
  if (Wire.endTransmission() != 0 || !servoBoard.begin()) {
    Serial.println("PCA9685 missing at 0x40. Check VCC, GND, SDA, SCL and A0-A5.");
    return;
  }
  servoBoard.setPWMFreq(50);
  // Set every output fully off so that reset never commands a sweep.
  for (uint8_t ch = 0; ch < 16; ++ch) {
    servoBoard.setPWM(ch, 0, 4096);
  }
  ready = true;
  Serial.println("PCA9685 OK. CH0: c=center, l=small left, r=small right, x=release.");
}

void loop() {
  if (!ready || !Serial.available()) return;
  switch (Serial.read()) {
    case 'c': servoBoard.writeMicroseconds(channel, 1500); break;
    case 'l': servoBoard.writeMicroseconds(channel, 1400); break;
    case 'r': servoBoard.writeMicroseconds(channel, 1600); break;
    case 'x': servoBoard.setPWM(channel, 0, 4096); break;
  }
}
