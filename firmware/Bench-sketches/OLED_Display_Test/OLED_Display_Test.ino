#include <Arduino.h>
#include <SPI.h>
#include <U8g2lib.h>

// Same SPI wiring as RobotController. GPIO4 is the microphone clock.
constexpr uint8_t OLED_CS = 27;
constexpr uint8_t OLED_DC = 26;
constexpr uint8_t OLED_RST = 25;

// SSD1309 128x64 SPI
U8G2_SSD1309_128X64_NONAME0_F_4W_HW_SPI
display(U8G2_R0, OLED_CS, OLED_DC, OLED_RST);

int x = 0;
int direction = 1;

void setup() {

  Serial.begin(115200);

  // ESP32 SPI Pins
  SPI.begin(18, -1, 23, OLED_CS);

  // Initialize OLED
  display.begin();

  Serial.println("OLED Started!");

  display.clearBuffer();

  display.setFont(u8g2_font_6x10_tf);
  display.drawStr(15, 15, "OLED TEST");

  display.setFont(u8g2_font_7x14_tf);
  display.drawStr(10, 35, "Hello ESP32!");

  display.drawFrame(5, 43, 118, 18);
  display.drawCircle(110, 20, 7);

  display.sendBuffer();

  delay(2000);
}

void loop() {

  display.clearBuffer();

  // Title
  display.setFont(u8g2_font_6x10_tf);
  display.drawStr(20, 10, "SSD1309 DISPLAY");

  // Moving rectangle
  display.drawFrame(x, 25, 20, 15);

  // Bottom line
  display.drawHLine(0, 55, 128);

  // Animation counter
  display.setCursor(5, 63);
  display.print("X: ");
  display.print(x);

  display.sendBuffer();

  x += direction * 2;

  if (x >= 108) {
    direction = -1;
  }

  if (x <= 0) {
    direction = 1;
  }

  delay(30);
}
