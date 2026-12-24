# ARC hardware setup

Start with the [battery-free presentation](SHOWCASE.md) and [firmware guide](../../firmware/README.md). Keep motor and servo power disconnected. For the previous USB build, see [RD6 controls](ROBOT-USB.md).

## Hardware references

| Configuration | Documentation |
| --- | --- |
| ArcEyes and Uno | [Connection sheet](ARC-CONNECTIONS.html) and [wireless configuration](ARC-WIFI.md) |
| Stationary presentation | [Display setup](SHOWCASE.md) and [offline face preview](../software-demo/Robot-Face-Backup.html) |
| Earlier controllers | [RD6 USB](ROBOT-USB.md), [RobotDirect checkout](ROBOT-CHECK.md) and [servo reference](SERVO-SHOWCASE.md) |

Open the HTML files locally after extracting the project. Run the commands below from the repository root.

## Earlier RobotDirect assembly

Use the [wiring and checkout PDF](../../firmware/main-controller/ECU-Wiring-Direct.pdf) with [RobotDirect.ino](../../firmware/Board-sketches/RobotDirect/RobotDirect.ino). The main board needs just this one sketch. It contains the display frames and drives all four servo signals directly. Leave the wheel motors disconnected.

## Assemble and check the main board

1. Confirm a classic 38-pin ESP32-WROOM DevKit with GPIO16 and GPIO17 available. Check the [pin map and power paths](../../firmware/main-controller/README.md). Start with servo power disconnected.
2. Follow the [Arduino build instructions](../../firmware/README.md). Use SPI unless the actual SSD1309 panel is configured for I²C. Check the face, distance and microphone readings at 115200 baud.
3. Support the joints and test one unloaded servo at a time. Record rail voltages under load, travel, direction, clearance and temperature. The [mechanical notes](../../mechanical/README.md) explain the 37-piece build and earlier 55-piece quote.
4. Close Serial Monitor. Choose one USB client at a time. The [browser](../../pc/demo/README.md) uses the laptop mic and can mirror face states. The [voice console](../../pc/robot_voice/README.md) uses the robot mic.

## Connect the laptop

After [Windows voice setup](../../pc/robot_voice/README.md), install Ollama and run `ollama pull qwen3:4b-instruct-2507-q4_K_M` once. Set Windows playback to the connected amplifier. From the project root run `scripts/windows/Start-Robot-USB.cmd --port COM5` with the actual DevKit port. Speak after each prompt. Ctrl+C stops the session. Three empty or failed clips also end it.

For a laptop-only rehearsal use [Start-Instruct.cmd](../../scripts/windows/Start-Instruct.cmd) on port 8011. Project prompts use reviewed answers. Open questions use local Qwen Instruct and can contain mistakes. Model replies never control servos.
