# Robot showcase

## Battery-free demonstration

1. Keep the battery and charger physically disconnected, the main switch off and V5 isolated. Leave all wheel and servo power disconnected. Leave the driver installed. Use the existing two laptop USB cables for the linked boards. Power the Uno first, ESP32 second. If moving wires, disconnect all power first.
2. Leave other robot terminals and Serial Monitor closed. Double-click [ARC-TA.cmd](../../scripts/windows/ARC-TA.cmd). It only opens the known Uno display, with laptop eyes as a fallback. Leave the laptop on its usual network. Local Qwen, Whisper and speech run on this laptop.
3. At the prompt, press Enter. After the greeting, ask “Who are you?” when the eyes go green. Ask “How does an ultrasonic sensor measure distance?” on the next green turn. Amber means thinking, purple means speaking and blue means idle.
4. Say “goodbye” to return to the prompt. You can type a question instead if the room is noisy. Press Enter for a fresh conversation. Type Q to quit.
5. With the battery and charger still disconnected, unplug the ESP32 first and the Uno second. Keep the motor driver unpowered.

The stationary demo does not exercise the distance sensor or motion. The sensor previously returned no echo. Keep the shared power switch off even if the sensor needs it. The wheel fault remains unresolved.

## Unresolved wheel fault

The robot has reversed at power changes. Treat the driver as live whenever its motor supply is attached. With all power disconnected, identify the actual supply path and common ground. Check whether the driver still receives power when the main switch is off, including from the charging path. Verify the driver type and any enable straps before changing connections.

For an L298N, both enable inputs must default LOW independently of firmware. A typical configuration removes the two high-enable straps and uses a separate pull-down on each enable to driver ground, with verified logic control only for deliberate motion. A floating input is unsafe. Never ground a pin tied to 5 V. The regulator jumper is separate. Have the lab verify both enables stay low at power-up, reset, USB removal and shutdown with motor outputs disconnected before reconnecting wheels. See [ST L298, pages 5 and 9](https://www.st.com/resource/en/datasheet/l298.pdf#page=9).

## Earlier Wi-Fi and USB procedures

**The main ESP32 now runs [stationary Wi-Fi eyes](ARC-WIFI.md).** Keep wheel and servo power disconnected. After wiring and pairing, open [Start-ARC-WiFi.cmd](../../scripts/windows/Start-ARC-WiFi.cmd) to check the colors and [Talk-ARC-WiFi.cmd](../../scripts/windows/Talk-ARC-WiFi.cmd) to demonstrate voice and eyes. The older two-board instructions below apply to RD4.

The laptop-only [face preview](../software-demo/Robot-Face-Backup.html) works with all hardware powered off. Open it in a browser and press **F** for full screen. Keys **1** through **4** select idle, listening, thinking and speaking. **5** cycles them. This preview runs the same 96 frames locally and sends no commands to either board.

**Historical display check** — The corrected TFT connection stayed online on COM8. Red, green, blue and white read back as F800, 07E0, 001F and FFFF. The face was visible. Use `talk face` in scripts/windows/Start-TA-Demo.cmd for a stationary demonstration with the Uno alone. Keep servo and wheel power disconnected for this test.

Run [Start-Showcase.cmd](../../scripts/windows/Start-Showcase.cmd) on the demo laptop. Close Serial Monitor and other robot consoles first. The launcher works offline. It detects the Arduino Uno and main ESP32 separately, and it can start with either board by itself. Restart the launcher after adding a board.

## Before the demonstration

- Keep wheel power physically disconnected. Use USB to power each controller. Keep the ESP32 external V5 wire disconnected and insulated. Never power a servo from the display shield or an ESP32 pin.
- If a joint moves without a command, cut its power at the physical switch. Leave the servo supply off until the wiring and cause are checked. A serial stop cannot disconnect power.
- Use the red ST7789V shield only on the unplugged Uno when fitting or removing it. Align all headers, especially the power labels. Check for offset pins and shorts to the USB connector. If Windows loses the Uno with the shield installed, unplug USB and inspect the fit before another attempt.

## Face

The Uno starts directly with animated eyes. Only the explicit screen test shows color bars and the RD4 test label. With both boards connected, the laptop coordinates them over separate USB cables. No jumper connects the boards.

| Type | Expected response |
| --- | --- |
| `screen` | Red, green, blue and white bars, then idle eyes |
| `eyes` | Cycle four original animations |
| `listen`, `think`, `speak`, `idle` | Pick one expression |
| `rotate`, `invert` | Flip the image 180 degrees or switch color polarity for this session |
| `status` | Identify the connected controllers |

## Joint test after checkout

The main ESP32 runs the existing RD4 firmware. Verify the servo-rated supply, polarity, common ground and each signal with all power disconnected. Use the [controller guide](../../firmware/main-controller/README.md). Test one unloaded servo at a time, with the horn removed for first checkout. Keep fingers clear and have an accessible cutoff. If it moves on its own, buzzes or binds, cut servo power immediately.

Use only a joint that passed checkout. Secure the robot and make clearance for the full motion. Type `head` for a small turn on G16, `wave` for the right arm on G33, or `left arm` for G32. At the prompt, type `READY` for one 1.2-second test. Press Enter to cancel. The laptop reports when RD4 stops sending pulses. Check movement visually because there is no position sensor.

The showcase launcher never sends wheel commands. `stop` requests pulse release and idle eyes. `quit` exits. Cut servo power before disconnecting the boards.

## Rebuilding the face

The [Uno sketch](../../firmware/Board-sketches/RobotFaceUno/RobotFaceUno.ino) uses MCUFRIEND_kbv 3.0.0, Adafruit GFX, and the Arduino AVR Uno board target. Run `python firmware/Board-sketches/RobotFaceUno/make_eyes.py` after changing the original RD4 eye frames. The generator checks the decompressed frames byte for byte before writing the Uno header.
