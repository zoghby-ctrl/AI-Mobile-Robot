#pragma once

#ifndef OLED_DISPLAY_ENABLED
#define OLED_DISPLAY_ENABLED 1
#endif

#define OLED_WIDTH 128
#define OLED_HEIGHT 64

// ESP32-WROOM-32 bench wiring. The ESP32 Dev Module hardware SPI
// defaults provide SCK on GPIO18 and MOSI on GPIO23.
#ifndef OLED_CS_PIN
#define OLED_CS_PIN 27
#endif

#ifndef OLED_DC_PIN
#define OLED_DC_PIN 26
#endif

#ifndef OLED_RESET_PIN
#define OLED_RESET_PIN 25
#endif
