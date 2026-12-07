# SSD1309 OLED bench sketch

The sketch targets an ESP32 DevKit with an ESP32-WROOM-32 module and a 128 × 64 SSD1309 breakout configured for four-wire SPI. It alternates between neutral and happy every two seconds and shows the current face name.

| OLED signal | ESP32 DevKit pin |
| --- | --- |
| SCK (D0) | GPIO18 |
| MOSI (D1) | GPIO23 |
| CS | GPIO27 |
| DC | GPIO26 |
| RESET | GPIO25 |
| GND | GND |

Use 3.3 V logic and a common ground. Confirm the supply voltage on the breakout before wiring VCC. The adapter uses the ESP32 Dev Module's default hardware SPI bus. The CS, DC and reset defaults can be overridden through `display_config.h` or build flags.

## Build

Install the Espressif ESP32 Arduino core and the U8g2 library. From the repository root, use the commands below. The builds were verified with Arduino-ESP32 2.0.17 and U8g2 2.36.19.

```sh
arduino-cli compile --fqbn esp32:esp32:esp32 firmware/main-controller/display
arduino-cli compile --fqbn esp32:esp32:esp32 --build-property compiler.cpp.extra_flags=-DOLED_DISPLAY_ENABLED=0 firmware/main-controller/display
```

For a device check, upload the enabled sketch to the bench ESP32 DevKit. The display should show the neutral face and `Neutral`, then alternate with the happy face and `Happy`. The disabled build leaves the display pins alone.

For integration, call `begin()` once, set the face or status when it changes, and call `update()` from the display work. `update()` skips unchanged frames and starts at most one transfer every 40 ms. A changed frame is transferred synchronously over SPI, so schedule it outside timing-sensitive control work. The six-expression host preview lives in `firmware/main-controller/expressions/`.
