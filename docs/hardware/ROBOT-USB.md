# ARC · Earlier RD6 USB and local voice setup

**Current firmware** — Use the [stationary Wi-Fi eyes guide](ARC-WIFI.md). The RD6 commands below are for the saved USB firmware only.

**Motor power must stay disconnected.** ARC reversed unexpectedly when the ESP32 USB cable came out. If motion power is still connected, use the battery or motor cutoff first while leaving USB in place. Keep clear of the wheels. Once stopped, isolate the battery, motors and servos and switch off the buck before removing USB. Disconnect both USB cables before handling wires. Leave the body accessible for inspection.

The RD6 firmware drives four direction inputs. It has no control of ENA or ENB. If the driver remains enabled while the ESP32 loses power, the inputs may no longer have defined levels. This is one possible explanation for the reversal. A software stop cannot keep an unpowered controller in charge. Have the lab check the actual driver, jumpers, power paths and common ground before any wheel power returns. For an L298N, both enables need a hardware default LOW through reset and controller power loss. The [L298 datasheet, pages 4 and 9](https://www.st.com/resource/en/datasheet/l298.pdf#page=9) specifies LOW to disable the bridges and for supply transitions. Verify that behavior with the motors disconnected and working test equipment. Do not short an enable strapped to 5 V to ground or confuse the enable links with the regulator jumper.

**Laptop only** — Open [Start-TA-Demo.cmd](../../scripts/windows/Start-TA-Demo.cmd) and type `talk` or a question. Both can run with the robot fully unplugged. Ask “Who are you?” to hear “I'm ARC, the ECU robot.” The name is fixed locally. General questions go to Qwen. Say “goodbye” to end the conversation.

**Visitor mode** — Close Serial Monitor and any other robot console. Keep the wheel and servo feeds physically disconnected and the ESP32 external V5 lead disconnected and insulated. Connect both the ESP32 and the Uno with its correctly seated TFT to laptop USB data ports. No jumper is needed between boards. Power only the verified sensor branch via its switched buck. Open [Start-Greeter.cmd](../../scripts/windows/Start-Greeter.cmd) and wait for **Ready**. This mode has no wheel or servo commands.

The face starts directly with idle eyes. Blue is idle, green means the laptop mic is listening, amber means speech recognition or Qwen is processing and purple means the laptop is speaking. The Uno's test card is available on request only. Press Enter or Esc in the terminal to stop the greeter before unplugging the boards. Switch the sensor supply off first.

**Automatic greeting** in the terminal includes the measured distance. After a conversation, let the sensor see at least 120 cm for three readings or no echo for four seconds. The display shows when the front is clear. If a visitor arrives during the 15-second pause and stays in range, ARC now greets them when the pause ends.

After 12 consecutive missing readings the two-board greeter requests a diagnostic pulse. A persistent **G35=no-rise** means the ESP32 saw no rising edge. With all power off, check the Wago feed, common ground, G14 trigger lead and G35 divider connection. Avoid moving the exposed divider or letting its leads touch. Keep the mic off G35. A working buck light alone cannot confirm voltage at the sensor. Use working meter leads for electrical checks.

Press **G** once without Enter at idle to test the greeting, eyes and audio. From the project directory, `scripts/windows/Start-Greeter.cmd test` gives the same single test on startup. Both return to automatic waiting after the conversation. A manual greeting does not verify proximity detection.

For manual controls and local chat use [Start-TA-Demo.cmd](../../scripts/windows/Start-TA-Demo.cmd) instead. The laptop hosts local Qwen 3 4B Instruct, Whisper and Windows audio. RD6 runs on the main ESP32. The Uno draws the eyes.

## Quick start

| At the prompt | Type | What happens |
| --- | --- | --- |
| AI | A question | Local Ollama answers using the laptop speakers |
| AI | `greet` | Same two-board visitor mode as scripts/windows/Start-Greeter.cmd |
| AI or locked USB | `talk` or `talk face` | Hands-free questions in 5-second laptop mic clips. The face uses the Uno or laptop eyes if the Uno is absent. |
| AI | `usb`, then Enter when safe | Connect the ESP32, check the firmware and start with motion locked |
| Locked USB | `distance` or `sensor` | Read a new distance in cm or inspect the trigger and echo timing |
| Locked USB | `auto` or `auto face` | Greet a nearby target once without listening |
| Locked USB | `auto talk` or `auto talk face` | Greet, listen and answer, then wait for the next visitor |
| Locked USB | `preview` | Use real sonar readings to display navigation choices without driving |
| USB | `stop` or `!` | End the motion session and lock the controls |
| Either | `quit` | Close the console after switching off motion power |

In conversation, say **stop** or **goodbye** to finish talking. Three silent clips also end that conversation. In automatic greeting mode the robot returns to watching for another approach. Press Esc or Enter in the terminal to leave monitoring. An in-progress model reply or speech may finish first. Ctrl+C exits. Press F in the laptop face window for full screen. Close that window to end the face session. Use `mute` or `sound` to change speech output.

The mic is active only during the displayed listening intervals. Spoken questions and model replies cannot issue drive or gesture commands. In visitor mode, conversation history is separate for each greeting. Three consecutive readings at or below 80 cm trigger a greeting. After the conversation, three readings at or above 120 cm or four seconds with no echo reset the greeter. There is a 15-second minimum gap between greetings. A hand, person or static object can trigger it. A long gap with no echo leaves the greeter waiting. Automatic navigation still stops on a missing reading.

## Power and wiring on this robot

**Disconnect all supplies before changing wires.** Keep the loose OLED leads individually insulated or remove them with all power disconnected. Power the main board through [USB alone](https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32/esp32-devkitc/user_guide.html#power-supply-options) and keep the external V5/VIN feed disconnected and insulated. The button switches the buck feeding the Wago. The ESP32 can still be online when the sensor is off.

| Connection | Current routing |
| --- | --- |
| HC-SR04 VCC and GND | Verified regulated 5 V buck output through the Wago and a common signal ground with the ESP32 |
| TRIG | G14 |
| ECHO | **G35** at the [divider junction](https://learn.adafruit.com/distance-measurement-ultrasound-hcsr04/connect-the-sensor). G34 is empty. Never apply raw 5 V ECHO to a GPIO. Leave the robot microphone SD disconnected. |
| Head, left arm, right arm | G16, G32, G33 |
| L298N IN1 through IN4 | G5, G17, G21, G22 in firmware. A is assumed left. Verify actual polarity and enable wiring on the lifted chassis. |
| TFT | Separate Uno R3 with its own USB. The corrected shield connection passed three RGBW readbacks on COM8. [Check the prototype carrier](../../mechanical/RD6-Uno-carrier/README.md) before mounting. |

For stationary sonar use, isolate the motor and servo power branches physically. After USB startup, switch on only the verified sensor feed. If the button also energizes a motion branch you cannot isolate, leave it off and use laptop-only `talk face`. Power the sensor down before disconnecting USB.

`sensor` prints the G14 level sequence and G35 pulse width in microseconds. A 010 trace verifies the ESP32 trigger pad only. No rise can mean an unpowered sensor, bad ground, trigger fault or missing echo path. No fall means the line stayed high beyond the measurement window. Missing echoes are never clear space. Check a flat target at known distances before any navigation. The [HC-SR04 data sheet](https://cdn.sparkfun.com/datasheets/Sensors/Proximity/HCSR04.pdf) describes the sensor's narrow sensing angle and timing.

## Fitting the face and speaker

Only with the battery, external supplies and both USB cables disconnected, trace each old lead to its loose display end. The [old SPI sketch](../../firmware/Board-sketches/RobotDirect/RobotDirect.ino) assigns the following pins.

| Old OLED lead | Remove only the OLED wire from |
| --- | --- |
| D0 / CLK | G18 |
| D1 / DIN | G23 |
| RES / RST | G25 |
| DC | G26 |
| CS | G27 |
| VCC and GND | OLED branch of 3V3 and GND only |

Keep the shared ground, G14 trigger, protected G35 echo and motor and servo wires in place. Removing those five signal leads frees space. RD6 still drives those GPIOs LOW, so change the firmware before repurposing them.

**TFT** — Keep the shield plugged into the Uno. Support the Uno on insulating standoffs, with the TFT facing out over the old opening. Secure the USB cable with slack for the neck, away from the sensor and joints. Check socket and solder clearance. The [mounting template](../../mechanical/RD6-Uno-carrier/fit-check.svg) and [carrier instructions](../../mechanical/RD6-Uno-carrier/README.md) are for an untested prototype. Check the printed 50 mm reference and the real hole pattern. Check the extra weight and clearance with the head supported and unpowered.

**Chest speaker** — The previous assembly notes identify a PAM8403 board. Confirm its label, input and output markings, and the 4 Ω, 3 W speaker rating before connecting anything. Follow the [module wiring diagram](https://www.farnell.com/datasheets/3216137.pdf#page=2) and [PAM8403 datasheet](https://catalog.tinytronics.nl/product_files/000054_PAM8403.pdf). For a single speaker on the right channel, use these connections.

| Source | Destination |
| --- | --- |
| Laptop headphone output or USB audio adapter, right signal | Amplifier R IN |
| AUX signal ground | Amplifier input GND |
| Verified regulated 5 V and return on a branch isolated from motion power | Amplifier power +5 V and power GND |
| Amplifier R+ and R− | Speaker + and − respectively |

Neither speaker lead connects to ground. Keep both left outputs unconnected and insulated. Never join the two audio outputs. No ESP32 pins are needed. USB serial to the controllers carries no speaker audio. Use a labeled audio breakout, secure the cable, and keep the terminals insulated behind the chest grille. Use the matching [P05 and P08 parts](../../mechanical/README.md) only if the speaker fits. For a later isolated audio test, select the wired output in Windows, start muted and raise the volume gradually.

## Motion checkout after the hardware fault is resolved

Keep a physical cutoff in reach. Cut power at once if any joint or wheel moves without a command, binds, buzzes or the board resets. Software cannot guarantee pin states during reset or disconnect battery power. Switch motion power off before connecting, resetting or unplugging USB.

- **Gestures** — With the wheels disconnected, use a tested joint with clearance and support. Follow the [unloaded servo check](SERVO-SHOWCASE.md). Type `unlock`, then `READY` once. `head`, `wave` and `left arm` each request 1.2 seconds of movement. Use `stop` before changing modes.
- **Manual wheels** — Physically isolate the servo supply. Secure the chassis with wheels raised, fingers and cables clear. Check [driver wiring and independent cutoff](../../firmware/main-controller/README.md) including the [L298 enable inputs](https://www.st.com/resource/en/datasheet/l298.pdf). Type `wheels`, confirm `WHEELS`, then type one of `forward`, `backward`, `left` or `right`. Each requests a finite 240 ms pulse. These commands do not automatically brake for obstacles. Check each direction, wait at least one second between commands and cut power before adjusting wiring. After 60 seconds of inactivity a new direction requires unlocking again. `stop` locks both modes.
- **Supervised automatic trial** — First confirm wheel polarity, stopping distance, sensor accuracy, startup behavior and reliable power. Check `preview` with motion power off. Only after these checks, use a clear, level test area with space on all sides, secured slack USB, no bystanders and no stairs or edges. Keep servo power off. From the locked prompt type `roam` and confirm `ROAM`. Any key requests an end to the trial. Use the physical cutoff immediately for unexpected motion. Never leave it running unattended.

The laptop asks for three fresh, consistent front readings per decision. Below 60 cm, on inconsistent samples or with no valid echo, it stops. From 60 to under 100 cm it can pivot right, at most twice in total. At 100 cm or more it can step forward. The ESP32 independently checks a fresh echo before every automatic pulse. Each trial is limited to five 100 ms pulses and a 10-second decision deadline. There is no automatic reversing. These thresholds are conservative starting choices, not a measured stopping distance. A single front sensor cannot see the sides, rear or drops. The laptop and USB cable are required. Motion and listening run separately.

## Service

Use [RobotUSB.ino](../../firmware/Board-sketches/RobotUSB/RobotUSB.ino) for the main board with ESP32 Dev Module, Arduino-ESP32 2.0.17 and 115200 baud. The USB status line must include `sonar=14/35`. The former RD4 and RD5 firmware have different capabilities and wiring. The original RD4 application, RD5 image and current `RobotUSB-G35.ino.bin` are stored on the demo laptop in `E:\ECU-Robot-Voice\ESP32-backups\before-ServoOnly-20261220-0343`. The older `RobotUSB.ino.bin` in that folder uses G34. Never restore an older sketch without reviewing the wiring first.

Run the offline tests from the repository root with `python -B -m unittest discover -s pc/robot_voice -t .`. They use simulated USB and audio for hardware cases. Actual wheel direction, clearance, stability and final display fit require physical checks.
