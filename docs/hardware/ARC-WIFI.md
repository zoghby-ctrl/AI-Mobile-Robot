# ARC • Wireless eyes

For a stationary presentation, follow the [battery-free guide](SHOWCASE.md). The wheels previously reversed on USB loss. Keep motor and servo power disconnected until the fault has been resolved and independently verified.

## Motion finale reference

Run **scripts/windows/ARC-Finale.cmd** with both boards on laptop USB, Uno first. Begin with battery removed, switch off, V5 and charger out, damaged ultrasonic disconnected, screen secured, all wheels clear on a stable stand, and centered joints free. Close other robot consoles. The servo connections are G16 for the head and G33 for the right arm. Keep the cutoff accessible. At READY use only the switched battery connector with the switch off. Switch on and cut power for any unexpected motion or binding.

Press **Space** once while stationary for both wheel channels, wave, head turn and speech. Escape cancels. Cut motor power immediately after the gestures and leave USB in for conversation. Green means speak, amber means thinking, purple means talking. Say goodbye to finish. Enter starts another conversation. The T option skips all motion. Disconnect the battery before closing the window or removing USB. The motion sequence is single-use per boot. To repeat, with the battery disconnected close the console, reset the ESP32 and relaunch.

The finale replaces the earlier A/B checkout interface described below. USB commands use a one-use token per stage. Wi-Fi driving is locked. No voice prompt can start the motors. The laptop supplies the microphone, speaker and local Qwen inference.

## Earlier wireless setup

The laptop runs Ollama, speech recognition, the microphone and the speaker. ARC's ESP32 runs a private access point and sends eye cues to the Uno. The Uno draws the face. The two boards need a ground wire and a signal wire inside ARC. The current build also has a manual wheel controller. The greeter sends no wheel commands. Servos remain disabled.

## Wheel controller installed on 2026-12-23

**Isolated motor pair test.** The HC-SR04 was powered with reversed polarity and showed signs of damage. Keep the module disconnected and its four loose leads individually insulated. The previous sonar-gated forward test issued no pulse. Do not use floor driving with the range sensor out of service.

The separate USB-only raised-wheel check in `pc/robot_voice/wheel_stand.py` requires all four wheels clear on a stable support, a secured screen, isolated servos, disconnected charger and V5, and the operator at the cutoff. Keep both USB cables in place until motor power is off and the battery disconnected. Open and close the port only while motor power is disconnected. This check uses no sonar. Channel A and then B each require a fresh keypress, once per boot, with no automatic retry. Each receives at most one 100 ms sequence. The second pair stays disabled if the first output fails its pin check. An output report is not evidence of actual rotation. Log file `build/arc-stand.log`. Cut power immediately in case of unexpected movement.

**Wi-Fi wheel control remains in DRIVER_CHECK.** The wired bench checkout is separate. The operator reported both enables measured LOW at the driver during startup and ESP32 USB loss with motors disconnected, with signal pins and common ground checked. No persistent approval was written. The ESP32 cannot independently verify that wiring.

The USB bench test in `pc/robot_voice/wheel_bench.py` requires a stable raised chassis, four clear wheels, secured TFT, isolated servos, an operator at the physical cutoff and no charging or external ESP32 V5 connection. Open and close the serial port only with motor power disconnected. The USB host performs a fresh LOW check and a range check, then a short-lived, single-use handshake. A second range check runs on the board before a single 100 ms forward pulse. A successful start consumes the test for this boot. No automatic retries. The log in `build/arc-wheel-session.log` reports the commanded pulse and pin state. Wheel rotation and physical stopping require observation. Cut power immediately for any unintended motion.

The earlier USB-only check showed both enable pins LOW through 40,249 samples, including the G27 preview. The operator saw the TFT change. Windows could not read COM8 during that preview. The updated bench firmware reported LOW through 48,536 samples before the first bench session.

With motors physically disconnected, have the actual ENA and ENB posts, independent pull-downs, and ground return checked at the L298N. Verify that both enables stay LOW at driver power transitions and controller power loss. The ESP32-side resistors cannot hold the driver disabled if a signal lead comes off. See the [L298 application notes](https://www.st.com/resource/en/datasheet/l298.pdf#page=9).

The Wi-Fi status query is `WHEELS`. USB `!` and Wi-Fi `STOP` cancel pending requests and stop output. A single direction request requires a matching one-use response within 650 ms. Output is limited to a 100 ms hardware sequence with a one-second cooldown. Forward and turn requests also require a fresh front distance of at least 600 mm. The front sensor cannot check behind the robot. There is no automatic driving.

## First use

1. Keep the battery, wheel and servo feeds physically disconnected and the external ESP32 V5 lead isolated. Leave the old OLED wires disconnected and insulate loose ends individually. Keep the two soldered Uno power wires separately insulated, even when USB is powering the Uno.
2. For pairing, connect the ESP32 to laptop USB. Close Serial Monitor. In CMD in this folder, run `scripts/windows/Start-ARC-WiFi.cmd pair`. Copy the password privately. You can retrieve the same password later. Do not change networks until you have these instructions saved locally.
3. Disconnect both USB cables, power bank and all other power before wiring. Use only the matching ArcEyes and RobotFaceUno builds.
4. Connect ESP32 **GND** to a free Uno **GND** first. If the TFT blocks the socket, stop and identify an accessible ground before proceeding. Never wedge a wire under a shield pin or identify ground by wire color alone.
5. Connect **G27 → 220 Ω → 330 Ω → SCL**. SCL and A5 are the same electrical input on the Uno R3. Use one socket only. With USB on the left viewed from the component side, SCL is the outermost socket beside SDA on the digital row. Check the label. Use red-red-brown-gold and orange-orange-brown-gold in series. Insulate the joints. No resistor branch goes to ground. No 5V, VIN, SDA, RX or TX link.
6. Seat the TFT squarely on the Uno with USB unplugged. Keep it outside the mask, with the USB plug exiting left. Support the board by its mounting holes and leave the glass, ribbon, USB socket and solder joints clear. Check the [carrier fit guide](../../mechanical/RD6-Uno-carrier/README.md) before mounting.
7. Power the Uno from its power bank first. Power the ESP32 via USB for the bench test. The data link uses Wi-Fi. A separate, suitable USB supply for the ESP32 is needed to remove its laptop power cable. On shutdown, unplug ESP32 USB first, then Uno power. Avoid operating either board alone with the signal attached.
8. Join the printed **ARC-Eyes** network in Windows. It has no Internet. Keep automatic reconnection off if you want to use your normal network later. Run the test below, then the voice command.

![Two connections and plug clearance](../../mechanical/RD6-Uno-carrier/ARC-wireless.svg)

## Commands in this folder

| CMD | What to expect |
| --- | --- |
| `scripts/windows/Start-ARC-WiFi.cmd pair` | Read the local Wi-Fi name and password from the ESP32 over USB. |
| `scripts/windows/Start-ARC-WiFi.cmd` | Eight seconds of blue, green, amber, purple, then blue. No microphone. Check the actual screen. |
| `scripts/windows/Start-ARC-WiFi.cmd talk` | ARC greets you. Speak when the eyes turn green. Amber means thinking, purple means speaking. Say “stop” or press Esc to finish. |
| `scripts/windows/Start-ARC-WiFi.cmd greet` | Optional proximity mode. G starts a greeting manually. Automatic detection requires a powered HC-SR04 with TRIG G14 and protected ECHO G35, common ground and isolated motion feeds. Leave the shared buck off for the eye test. |

If the laptop loses Internet, switch back to the original network after the test. If the terminal acknowledges color changes but the TFT stays blue, check the ground, G27 and SCL labels with all power off. The ESP32 cannot read the screen back. Unplug the signal before loading another sketch on either board.

## Technical details

**Wheel power stays disconnected.** On 2026-12-23 a USB-only reset on COM9 reported `G18=1 G23=1 entry=11 high=11 samples=1 mode=CHECK`. About a second later both read LOW, with the warning still latched. The position of the driver leads during this test is unconfirmed.

After removing both driver enable leads at the ESP32 and leaving the two pull-downs in place, a fresh USB power-up reported `G18=0 G23=0 entry=01 high=01 samples=20014 mode=CHECK`. G23 registered HIGH even with the driver enable leads removed. Check the G23 pull-down, its ground return and any other connection to that pin with all power off. These results do not identify the cause of the earlier reversal. Verify the actual enable inputs and common ground at the driver with the motors disconnected before considering a powered wheel test.

**Follow-up on 2026-12-23.** With both enable leads removed, the temporary RAM check recorded zero HIGH readings on each pin in three rounds of 128 samples per configuration, including each pin's weak pull-up. This cannot distinguish a working pull-down from a short to ground. Two subsequent application starts reported `entry=00 high=00`. USB status requests stopped getting replies after the first startup check, so the longer observation is inconclusive. No wheel test or flash write was performed.

**Stationary enable check.** See the [wiring sheet](ARC-CONNECTIONS.html). USB command `E` at 115200 reads G18 (ENA) and G23 (ENB). `entry` records whether either pin read HIGH in a brief unbiased window at application entry. `high` records HIGH samples in the loop. The order is G18, then G23. `LOW_ONLY` describes operation after configuration. Check the entry bits separately. A nonzero bit or `CHECK` warrants inspection with all power removed. The check cannot verify disconnected wires, resistor values, the boot ROM interval, a short between pins, short transients or power loss.

On the isolated ESP32 with both resistors reported fitted, all three application starts showed `entry=00`, both pins read LOW, and no HIGH was sampled during the five-state eye preview. The L298N was disconnected. Keep wheel power off pending verification at the driver. Serial `D` runs the G27 preview when no Wi-Fi controller is connected. `?` reads the G27 edge counts. The Uno accepts `V` to report SCL pulse statistics over its own USB connection.

The ESP32 listens on 192.168.4.1 port 8247 for a single client. It accepts ARC?, PING, RANGE and four FACE states. Only state codes and distance data cross the link. USB P retrieves the private key. USB X clears the key. The host sends a heartbeat once a second. The output goes quiet on disconnect or after 4.5 seconds without a request. The Uno returns to idle after about 450 ms without valid frames.

G27 is open drain with a weak internal 3.3 V pull-up. The Uno samples ADC5 with its pull-up off. This custom one-way link uses 3, 6, 9 or 12 ms high in each 25 ms period. The series resistors limit current. They do not convert a 5 V signal to 3.3 V. Do not connect an I²C device or any pull-up to 5 V. See the [Uno R3 pinout](https://docs.arduino.cc/resources/pinouts/A000066-full-pinout.pdf).

The earlier USB greeter and USB motion console require RD6 on the main board. Preserve the backups in the voice drive's ARC-backups folder. The earlier unexpected reversal on USB loss still needs a hardware investigation. Do not enable motor power.
