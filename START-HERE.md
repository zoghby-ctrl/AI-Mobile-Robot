# ARC engineer handoff

Start with the [battery-free presentation](SHOWCASE.md) and [firmware guide](firmware/README.md). Keep motor and servo power disconnected. For the previous USB build, see [RD6 controls](ROBOT-USB.md).

## Earlier RobotDirect assembly

Use the [wiring and checkout PDF](firmware/main-controller/ECU-Wiring-Direct.pdf) with [RobotDirect.ino](firmware/Board-sketches/RobotDirect/RobotDirect.ino). The main board needs just this one sketch. It contains the display frames and drives all four servo signals directly. Leave the wheel motors disconnected.

## Assemble and check the main board

1. Confirm a classic 38-pin ESP32-WROOM DevKit with GPIO16 and GPIO17 available. Check the [pin map and power paths](firmware/main-controller/README.md). Start with servo power disconnected.
2. Follow the [Arduino build instructions](firmware/README.md). Use SPI unless the actual SSD1309 panel is configured for I²C. Check the face, distance and microphone readings at 115200 baud.
3. Support the joints and test one unloaded servo at a time. Record rail voltages under load, travel, direction, clearance and temperature. The [mechanical notes](mechanical/README.md) explain the 37-piece build and earlier 55-piece quote.
4. Close Serial Monitor. Choose one USB client at a time. The [browser](pc/demo/README.md) uses the laptop mic and can mirror face states. The [voice console](pc/robot_voice/README.md) uses the robot mic.

## Connect the laptop

After [Windows voice setup](pc/robot_voice/README.md), install Ollama and run `ollama pull qwen3:4b-instruct-2507-q4_K_M` once. Set Windows playback to the connected amplifier. From the project root run `.\Start-Robot-USB.cmd --port COM5` with the actual DevKit port. Speak after each prompt. Ctrl+C stops the session. Three empty or failed clips also end it.

For a laptop-only rehearsal use [Start-Instruct.cmd](Start-Instruct.cmd) on port 8011. Project prompts use reviewed answers. Open questions use local Qwen Instruct and can contain mistakes. Model replies never control servos.

## Package for the workshop

Run `python tools/engineer/kit.py` from the repository root with Python 3.11 or later. It uses the checked-in sketch and PDF directly. The optional [PDF source](tools/engineer/guide.py) needs ReportLab and Windows Segoe UI and Consolas fonts only when editing the guide.

- Send **build/handoff/ECU-Engineer-Direct.zip** to the engineer. It includes the wiring guide, one uploadable sketch, and an optional Windows mic check and voice client. See [laptop setup](tools/engineer/voice.txt). Model weights are installed separately.
- Keep **build/handoff/ECU-ESP32-CAM-Only.zip** for the camera owner. Follow the [independent camera guide](firmware/camera-node/README.md). Keep all six camera files together.
