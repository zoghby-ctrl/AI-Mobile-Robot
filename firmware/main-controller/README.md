# RobotDirect 04 • power and pin guide

**Earlier revision.** The assembled [RD6 robot](../../docs/hardware/ROBOT-USB.md) uses TRIG G14 and protected ECHO G35. Leave G34 unused and the robot microphone disconnected. The table below applies to RD4 only.

Use [RobotDirect.ino](../Board-sketches/RobotDirect/RobotDirect.ino) and the [offline control console](../../docs/hardware/ROBOT-CHECK.md). This is the **three-servo SPI** revision for a classic ESP32-WROOM with GPIO16 and GPIO17 available. Older four-servo drawings and the GPIO13 enable diagram do not apply. The camera is decorative.

## Power

- **Switch off and unplug supplies before wiring.** With a normal USB data cable, leave the external 5V/VIN wire disconnected and insulated. For battery operation without USB, a verified regulated 5 V feed may power the DevKit's 5V input if specified by that board. The regulator makes 3.3 V. **VN is GPIO39**, never a power input. See [DevKit power options](https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32/esp32-devkitc/user_guide.html#power-supply-options).
- The button switches power. It sends no code command. A Wago connector joins conductors within the same common group. Check the actual part and wiring. Use separate positive and ground groups. Keep independently regulated positive outputs separate. All signal grounds must share a reference. Keep motor and servo return currents out of the DevKit.
- Keep the wheel branch disconnected for normal bench work. For a shared supply, verify the voltage rating of **every** load and the combined current under load. Measure at a servo connector while pulsing. If the voltage sags, the board resets or a joint binds, cut power. Do not raise a shared rail to make a motor run. Provide a rated fuse, switch and independent motor cutoff.
- The soldered [PAM8403](https://www.diodes.com/datasheet/download/PAM8403.pdf) can use one speaker across **R+ and R−**. Neither lead goes to GND. Leave L+ and L− open. With 5 V and GND but no analogue signal on **R IN** and input ground, use laptop speakers. For AUX later, route the right headphone signal to R IN with audio ground, starting muted.

## Actual GPIO numbers

| Device | Signals | Check |
| --- | --- | --- |
| SSD1309 128×64 four-wire SPI | D0/CLK 18, D1/DIN 23, RES 25, DC 26, CS 27 | Verify the exact module supply, GND and rear SPI selection. Use 3.3 V logic. |
| INMP441 | SCK 4, WS 19, SD 35, VDD 3V3, GND and L/R to ground | Keep the sound hole clear. The [datasheet](https://invensense.tdk.com/wp-content/uploads/2015/02/INMP441.pdf) recommends 100 kΩ from SD to ground if absent. |
| HC-SR04 | TRIG 14, ECHO via divider to 34 | 5 V supply. ECHO → 2.2 kΩ → GPIO34 junction → 3.3 kΩ → ground. Verify the level. Never put 5 V directly on a GPIO. No echo when the buck is off is expected if it supplies this sensor. |
| Pan, left shoulder, right shoulder | 16, 32, 33 respectively | Three separate control wires. Tilt is unused. Use the servo-rated external supply and common GND. Check plug order. |
| L298N IN1…IN4 | 5, 17, 21, 22 | **No EN GPIO**. Never share GPIO16 with a motor input. Verify these wires before testing. |
| Optional I²C build only | OLED SDA 21, SCL 22, reset 25. L298N IN3/4 move to 18/23. | Requires an I²C-configured panel, a different physical pin map and `ROBOT_OLED_I2C=1`. Never flash this on the SPI wiring. |

## Serial diagnostics

Use 115200 baud and Newline. Stop with **!**. Close Serial Monitor before using the laptop console. The board cannot sense servo position or read pixels back from SPI.

| Console | Serial | Result |
| --- | --- | --- |
| status | `?` | RD4, uptime, reset reason, range, audio slots and output state |
| screen | `O` | Reinitialize the panel, light all pixels directly, test card, eyes |
| pins | `V` | SPI only. Cycle 0 guide, 1 CLK/DIN interchanged, 2 CS/DC interchanged. Use only with the five display pins above. A reset restores 0. |
| eyes / idle | `A` / `I` | Cycle faces / return to idle. `L`, `T`, `S` select listening, thinking and speaking. `D` toggles range. |
| slot | `M` | Cycle auto, A, B. The peak-to-peak numbers measure variation, including noise. Compare quiet and speech. |
| mic | PC only | Play back a five-second robot clip. Use laptop mic until speech is clear. |
| head / left arm / wave | `@0w` / `@2w` / `@3w` | One 1.2 s gesture, 1450–1550 µs at 50 Hz, then release |
| center | `@0c`, `@2c`, `@3c` separately | Center one joint at 1500 µs. Suffix l/r gives a small trim. |
| quick head / quick left / quick right | `@0g` / `@2g` / `@3g` | After checking clearance and attachment only. Faster step sequence, 1410–1590 µs. |
| stop | `!` | Stop pulses, cancel arming. Does not isolate power. |
| pair / forget | `P` / `X` | USB only. Start or remove the private Wi-Fi network. |

**Black screen** — An all-on flash bypasses the bitmaps using the [SSD1309 display commands](https://files.waveshare.com/wiki/2.42inch-OLED-Module/SSD1309Datasheet.pdf). A zero GPIO mismatch mask only checks the ESP32 pin levels. If all profiles stay dark, verify the voltage across the panel's own VCC and GND against its label. With power off check continuity of each wire, solder bridges, RES, CS, DC, the controller model and four-wire SPI mode. Do not guess a higher supply voltage.

**Loose joint** — Stop power, support the arm and check the horn, spline, linkage and retaining screw. If the shaft turns but the limb stays still, fix that linkage first. A buzzing, stalled servo needs immediate power removal. A silent one needs its supply, return and signal checked. With the horn off, establish the center position before assembly.

## Wheels stay locked by default

The [L298 truth table](https://www.st.com/resource/en/datasheet/l298.pdf#page=8) specifies braking when both inputs are equal and enable is high. No ESP pin drives ENA or ENB. Verify the actual module and enable jumpers. Do not leave enables floating. If strapped high, fitting an enable jumper alone does not command rotation. The 5 V regulator jumper is different. Never put its 5 V on a GPIO.

A software lock starts **after** reset. [GPIO5 is a boot strap](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32/schematic-checklist.html). Keep the driver disabled or motor supply physically isolated during startup and reset. A permanent fix needs defined safe hardware levels at reset. If a wheel runs in idle, cut power and verify IN1–4 at the driver relative to its own ground, motor leads on OUT1–4, and the actual driver model. Check the driver and common ground before blaming the program.

Only after resolving unexpected motion, secure the chassis with wheels clear and an accessible power cutoff. The console requires typed **WHEELS** for every individual request. The board accepts `#ARM` for four seconds, then a single complete packet. Left/right wheel use `#AF` / `#BF`, forward/reverse use `#FF` / `#FR`, turns use `#TF` / `#TR`. The motor input gets a 240 ms finite sequence at 37.5% duty. Opposite input stays low. Wait 500 ms after a stop. Direction depends on actual motor polarity. There is no obstacle avoidance or autonomous driving.

## Voice transport

USB and the private hotspot carry the same frames. A PC sends `B`, reads `ECU_AUDIO_MULAW_8000 40000\r\n`, exactly 40,000 binary G.711 µ-law bytes, then `ECU_AUDIO_OK\r\n`. Discard a failed trailer or an incomplete clip. A stopped controller reports `MIC_UNAVAILABLE` on an I²S fault. The robot records no files. Model text is spoken locally. Only exact user phrases select fixed hardware actions.
