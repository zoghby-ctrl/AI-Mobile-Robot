# RobotDirect 04 | one main ESP32, offline

**Archived RD4 reference.** For the current stationary configuration, see the [hardware guide](README.md). The later [RD6 USB](ROBOT-USB.md) build used a different pin map. Keep motor and servo power disconnected.

**Power down before moving any wire.** The battery button feeds the buck. It is not a software command. For USB data and power, physically isolate the buck's VIN/5V feed first. Keep wheel power isolated. Never connect a motor to an ESP GPIO. On a DevKit, 5V/VIN feeds the regulator, 3V3 feeds the chip, and VN is a different pin (GPIO39). Never put 5 V on VN or another GPIO.

## Bench check

1. The [single sketch](../../firmware/Board-sketches/RobotDirect/RobotDirect.ino) uses **ESP32 Dev Module**, Espressif 2.0.17, U8g2 2.36.19 and four-wire SSD1309 SPI. A successful boot shows a white flash, RD4 card, then eyes. If flashing again, close every serial client and use upload speed 115200. Leave the camera unplugged.
2. Close Serial Monitor. Run **scripts/windows/Start-Robot.cmd** for USB (auto-selects a single COM port). Type **screen**, **eyes**, **status**. SPI can't report whether the panel lit. Use the [pin and fault guide](../../firmware/main-controller/README.md) if dark.
3. To use the servos, keep the wheel branch physically isolated. Verify the separate servo rail at the connector and a common ground with the DevKit. Support the joints and remove horns for first tests. Run **head**, type **READY** once, then **left arm** and **wave**, a few seconds apart. Each test lasts 1.2 seconds. **stop** releases pulses and locks gestures. A printed pulse is a command acknowledgement only.
4. For questions, start Ollama. Type a question, or press Enter and speak for five seconds through the laptop microphone. Use **mic** for a five-second recording and playback from the robot. Type **robot** to use it on Enter or **laptop** to switch back. Without AUX, keep playback on the laptop.
5. After the servo checks, try **move your hand**, **raise your hand** or **ارفع إيدك** for the same small right wave. **Raise your left hand** selects the left wave. Only exact phrases request an action. Every spoken gesture needs a typed **READY** at the confirmation prompt. Pressing Enter there cancels the gesture. To retry, give the command again.

## If the OLED stays black

Unplug USB and disconnect external power before touching wires or using continuity mode. On the blue ZJY_M242 SSD1309 module with **two columns of eight pins**, face the printed back toward you. Put the gold ribbon at the top and the connector on the right. The left column is nearest the ribbon. Read from the top down.

| Row | Left column | Right column |
| --- | --- | --- |
| 1 | RES → GPIO25 | CS → GPIO27 |
| 2 | R/W | DC → GPIO26 |
| 3 | D0 → GPIO18 (clock) | ERD |
| 4 | D2 | D1 → GPIO23 (data) |
| 5 | D4 | D3 |
| 6 | D6 | D5 |
| 7 | D7 | GND |
| 8 | 3.3V → ESP32 3V3 | GND → ESP32 GND |

Only the entries with arrows need wires from the ESP32 for this setup. Check the labels on the actual board. Keep V5 away from the display.

1. Trace OLED GND to ESP32 GND. A separate Wago works if it has a continuous path back to ESP32 GND. Check the 3.3V wire back to 3V3 separately. Keep these two groups separate.
2. With all power still disconnected, check each of the five signal wires end to end. D0 and D1 are diagonally offset. Check that the module is set for SPI (the printed chart lists R4 and R11). Take a close photo if unsure before changing anything.
3. Once the connections are verified, use USB alone with the external 5V feed disconnected and motor and servo power off. Run **screen**. A zero GPIO mismatch mask only confirms the levels at the ESP32 pins. The OLED cannot report its image over this connection.

## No-service demo

1. While on the USB connection, type **pair** once. Keep the private password off the projector. Type **quit**. The main ESP32 remembers the hotspot until you type **forget** via USB.
2. Join **RobotDirect-…** in Windows Wi-Fi and stay connected when Windows says **No internet**. Run **scripts/windows/Start-Robot-WiFi.cmd**. Try **status**, then **screen**. The ESP32 can stay powered from USB with the VIN wire isolated. For untethered power, fully power down first and use a single verified board supply. Keep motor power isolated until the unexpected motion is resolved.
3. The main board hosts one Wi-Fi station and one TCP connection on 192.168.4.1 port 8240. The hotspot password controls access to audio and commands. Only connect your own laptop. The sketch has no firmware upload service. A USB cable remains the fallback.
4. Wi-Fi carries commands and robot mic audio. Qwen and Whisper run locally. The PAM8403 still needs an analogue input to play laptop audio. Keep your speaker across OUT R+ and OUT R−, both L outputs open. Do not ground either speaker lead.

## Laptop setup

On a fresh Windows laptop, run [Setup-once.cmd](../../pc/robot_voice/Setup-once.cmd) and install Ollama with `ollama pull qwen3:4b-instruct-2507-q4_K_M` **before** going offline. Model files and passwords are excluded from this kit. Use `scripts/windows/Start-Robot.cmd --port COM9` to choose a USB port, replacing COM9 as needed. Append `--language ar` or `--language en` for short phrases. Ctrl+C or **quit** ends the session. Voice capture and AI replies can take seconds. Never rely on a spoken stop or a laptop link as the physical cutoff.
