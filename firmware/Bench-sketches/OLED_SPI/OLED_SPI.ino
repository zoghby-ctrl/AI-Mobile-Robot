#include <U8g2lib.h>

// ESP32-WROOM-32, seven-pin SSD1309 board set to four-wire SPI.
constexpr uint8_t clockPin = 18;
constexpr uint8_t dataPin = 23;
constexpr uint8_t selectPin = 27;
constexpr uint8_t commandPin = 26;
constexpr uint8_t resetPin = 25;
U8G2_SSD1309_128X64_NONAME0_F_4W_SW_SPI display(
    U8G2_R0, clockPin, dataPin, selectPin, commandPin, resetPin);

void setup() {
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
