#include <Wire.h>
#include <U8g2lib.h>

// SSD1309 physically configured for I2C. For SPI use the separate OLED_SPI sketch.
// GPIO25 may be left unconnected on a four-pin module with onboard reset.
constexpr uint8_t sdaPin = 21;
constexpr uint8_t sclPin = 22;
constexpr uint8_t resetPin = 25;
U8G2_SSD1309_128X64_NONAME0_F_HW_I2C display(U8G2_R0, resetPin, sclPin, sdaPin);

void setup() {
  Serial.begin(115200);
  Wire.begin(sdaPin, sclPin);
  // Release reset before checking the address if the module exposes that pin.
  pinMode(resetPin, OUTPUT);
  digitalWrite(resetPin, LOW);
  delay(10);
  digitalWrite(resetPin, HIGH);
  delay(30);

  uint8_t address = 0x3C;
  for (; address <= 0x3D; ++address) {
    Wire.beginTransmission(address);
    if (Wire.endTransmission() == 0) break;
  }
  if (address > 0x3D) {
    Serial.println("No OLED at 0x3C or 0x3D. Check interface, reset and wiring.");
    return;
  }

  Serial.printf("OLED responded at 0x%02X\n", address);
  display.setI2CAddress(address << 1);  // U8g2 expects the shifted address.
  display.begin();
  display.clearBuffer();
  display.drawFrame(0, 0, 128, 64);
  display.drawRBox(27, 14, 22, 17, 5);
  display.drawRBox(79, 14, 22, 17, 5);
  display.setFont(u8g2_font_6x12_tf);
  display.drawStr(22, 50, "ROBOT DISPLAY");
  display.sendBuffer();
}

void loop() {}
