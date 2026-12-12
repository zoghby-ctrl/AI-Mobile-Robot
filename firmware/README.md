# Flash the two ESP32 boards

The engineer build uses two independent sketches. Select the correct board and port for each upload. Keep each folder intact, including the generated face frames and camera partition table.

| Board | Arduino IDE selection | Sketch | First check |
| --- | --- | --- | --- |
| Classic 38-pin ESP32-WROOM DevKit | ESP32 Dev Module | [RobotController](Board-sketches/RobotController/RobotController.ino) | Idle eyes and a range / microphone report twice a second |
| AI Thinker ESP32-CAM | AI Thinker ESP32-CAM | [RobotCamera](Board-sketches/RobotCamera/RobotCamera.ino) | Camera ready message, then send `P` over serial for its local Wi-Fi credentials |

**Leave the wheel motors disconnected.** The controller has no wheel outputs. The laptop simulator and [host drive tests](main-controller/control/README.md) use virtual wheels.

## Build

Install **esp32 by Espressif Systems 2.0.17** in Boards Manager and **U8g2 2.36.19** in Library Manager. The sketches use the 2.x I²S and LEDC APIs. The default face is an SSD1309 wired for four-wire SPI. For a panel configured for I²C, change `ROBOT_OLED_I2C` to `1` in the controller or use the third command.

From the repository root with Arduino CLI configured for the same board package and libraries, these commands compile without uploading.

```sh
arduino-cli compile --fqbn esp32:esp32:esp32 firmware/Board-sketches/RobotController
arduino-cli compile --fqbn esp32:esp32:esp32cam firmware/Board-sketches/RobotCamera
arduino-cli compile --fqbn esp32:esp32:esp32 --build-property compiler.cpp.extra_flags=-DROBOT_OLED_I2C=1 firmware/Board-sketches/RobotController
```

## Bring up one subsystem at a time

1. Confirm the [controller wiring and channel map](main-controller/README.md) against the actual parts before applying power. Start with the servo supply disconnected.
2. Upload RobotController. At **115200 baud**, check the startup report, use `A` to cycle through faces and send `I` for idle. Check that the range and microphone readings respond to a nearby object and speech.
3. Close Serial Monitor. Use either the [browser rehearsal](../pc/demo/README.md) or the [voice console](../pc/robot_voice/README.md) with the DevKit. Only one program can own its serial port.
4. Test the [camera](camera-node/README.md) separately. Record the board type, OLED interface, measurements and test results. Keep credentials and recordings private.

Compilation checks the toolchain and source. A live bench test is still needed for power, microphone quality, actuators, OLED timing and camera streaming.

## Component diagnostics

Every [bench sketch](Bench-sketches/) replaces RobotController on upload. Use **ESP32 Dev Module** and restore RobotController afterwards. The USB monitor runs at 115200 baud.

| Sketch | Check |
| --- | --- |
| [OLED_SPI](Bench-sketches/OLED_SPI/) · [OLED_Display_Test](Bench-sketches/OLED_Display_Test/) | Static image or moving rectangle with the controller’s SPI wiring |
| [OLED_I2C](Bench-sketches/OLED_I2C/) | Address probe and test image on an I²C panel |
| [Mic_INMP441](Bench-sketches/Mic_INMP441/) | Peak amplitude from the left microphone channel |
| [Range_HCSR04](Bench-sketches/Range_HCSR04/) | Distance reading or a no-echo report |
| [PCA9685_meter](Bench-sketches/PCA9685_meter/) | CH0 toggles between static logic levels every five seconds |
| [PCA9685_meter_serial](Bench-sketches/PCA9685_meter_serial/) | Send `1` for high, `0` for low on CH0 |
| [Servo_CH0](Bench-sketches/Servo_CH0/) | One unloaded servo. Requires Adafruit PWM Servo Driver Library 3.0.3 and Adafruit BusIO 1.17.4 |
| [Servo_heads_and_arms](Bench-sketches/Servo_heads_and_arms/) | Select channel `0`–`3` before an unloaded bench test |

**Meter tests require all servos and the servo supply to be disconnected.** They output steady logic levels. Both servo test sketches use `c` for centre, `l` and `r` for 1,400 and 1,600 µs, and `x` for release. The integrated controller uses smaller trim steps.
