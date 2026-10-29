# ESP32-S3 main controller

Owns real-time motion, encoder/sensor polling, servo interpolation, OLED updates, audio I/O, watchdog, and safe-stop behavior. Use C++ with the Espressif Arduino-ESP32 framework. Keep Wi-Fi/model waits out of timing-sensitive control loops.

Before implementation, document board pin mapping and electrical levels in `docs/` and agree to the command schema in `protocols/`.
