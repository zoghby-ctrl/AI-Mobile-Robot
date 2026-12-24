# RD5 servo showcase

**Archived RD5 reference.** For the current stationary configuration, see the [hardware guide](README.md). Keep wheel and servo power disconnected. The procedures below describe earlier bench work.

**TA demo with AI** — Open [Start-TA-Demo.cmd](../../scripts/windows/Start-TA-Demo.cmd). Ask any question or type `mic` for five seconds of laptop speech input. Replies use the laptop speakers. Use `mute`, `sound`, `model` or `clear`. Ollama runs Qwen 3 4B Instruct locally. AI and microphone input never issue hardware commands.

To add gestures, close other serial clients and type `usb` with motion power off. Follow the checkout below. Once the checked joint is clear, type `unlock`, then `READY` once. Type `head`, `wave` or `left arm` to request one motion. `stop` locks the session again. The older one-line commands also work. Wheel control, ultrasonic ranging, the onboard mic and displays are disabled in RD5.

Use [Start-Servos.cmd](../../scripts/windows/Start-Servos.cmd) on the demo laptop. [Start-Showcase.cmd](../../scripts/windows/Start-Showcase.cmd) detects RD5 too. Close Serial Monitor and any other robot console first. The USB console works offline. Leave the display and microphone alone.

## Before the first powered test

- Disconnect all power before changing any wiring. Secure the robot, keep wheels physically disconnected and insulate the external V5 lead. Power the ESP32 [through USB alone](https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32/esp32-devkitc/user_guide.html#power-supply-options).
- Verify the servo supply rating and polarity. Connect [servo ground to supply negative and ESP32 GND](https://learn.adafruit.com/using-servos-with-circuitpython/hardware). Keep the positive servo supply off the ESP32. On this robot the button may feed all three servos together. Verify that the regulated supply feeds the servo distribution block independently of the disconnected ESP32 V5 lead. Isolate the other servo connectors before powering the shared rail. If uncertain, leave it off.
- Test a single unloaded servo with the horn or linkage removed and the others unpowered.
- A command starts at [1500 µs neutral](https://www.pololu.com/blog/17/servo-control-interface-in-detail). The first movement can be large if the shaft starts off center. After a successful unloaded test, cut power before aligning and attaching a joint. Support it against dropping when pulses stop and verify clearance before rehearsing.

## Run one gesture

1. With servo power off, connect USB, launch Start-Servos and press Enter. Wait for **Idle, pins low**. After a fresh boot expect all counters at zero. Keep hands clear and the cutoff in reach.
2. Switch on only the checked servo supply. Watch for five seconds. **If it moves by itself, buzzes, binds or resets, cut servo power immediately and end the test.**
3. Type `head READY` (G16) and press Enter for a single turn and return. For a separately checked arm use `wave READY` (right, G33) or `left arm READY` (G32). These are small gestures. A command without `READY` asks for confirmation. Press Enter at that prompt to cancel.
4. Check the shaft visually. Type `status` to check counters. Only the requested joint should gain 60 pulses and all pins should return low. Wait at least a second before the next request.
5. During the gesture, press Esc or ! to request a stop. **The physical switch cuts power.** Turn servo power off before typing `quit`, unplugging USB, resetting the board or touching the mechanism.

## What the controller checks

[ServoOnly.ino](../../firmware/Board-sketches/ServoOnly/ServoOnly.ino) uses a finite ESP32 RMT transmission at 50 Hz. Each confirmation selects one joint, with a 1.8-second deadline for the laptop to return a matching one-use token. Signals stay low after setup until a valid command. One sequence runs for 1.2 seconds, ramps between 1450 and 1550 µs, returns to 1500 µs and ends. There is no idle animation, Wi-Fi, voice handler or wheel command. Software cannot control pin levels while the processor resets.

`status` uses counts observed on the ESP32 pins. The board has no servo power, angle or torque sensor. A fault or a missing response ends the test. Leave servo power off and inspect the circuit before retrying.

## Service

Build for ESP32 Dev Module with Arduino-ESP32 2.0.17. The installed board uses the application partition at `0x10000`. The pre-showcase **RD4 application partition** and partition metadata are saved locally on the demo laptop in `E:\ECU-Robot-Voice\ESP32-backups\before-ServoOnly-20261220-0343`. The backup covers the original application and partition metadata only. For rollback on this same board with the same partition map, isolate all motion power, use USB only and restore only `rd4-app.bin` at `0x10000` using esptool. Do not erase the chip or write metadata. After restoration use the [RD4 guide](ROBOT-CHECK.md).
