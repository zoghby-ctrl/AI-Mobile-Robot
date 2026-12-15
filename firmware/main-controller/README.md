# RobotDirect · main ESP32-WROOM

Use the [single Arduino sketch](../Board-sketches/RobotDirect/RobotDirect.ino) and [wiring PDF](ECU-Wiring-Direct.pdf). GPIO numbers refer to a classic 38-pin WROOM DevKit. Check labels before wiring. Leave wheel motors disconnected.

## Power and signals

Power down for wiring. Use a protected source with a correctly rated fuse and switch, with both buck inputs in parallel. Check module ratings and polarity. Measure each output before attaching loads. Join grounds and keep positive rails separate.

| Device | Wiring |
| --- | --- |
| DevKit | USB data and power from the laptop. Leave VIN/5V open. |
| Four MG90S servos | Large buck dedicated to servo power. Confirm the actual voltage and peak current requirements. Use 4.8 V for confirmed Tower Pro MG90S. Return current directly to the distribution block. Provide a physical power cut-off. |
| Small LM2596 | Regulated 5.0 V to HC-SR04 and one amplifier. Measure under load. |
| SSD1309 SPI default | Verified 3.3 V panel, GND, D0/CLK 18, D1/MOSI 23, CS 27, DC 26, reset 25 |
| SSD1309 I²C alternative | Set `ROBOT_OLED_I2C` to 1. 3V3, GND, SDA 21, SCL 22, reset 25 if exposed. Pull-ups to 3V3. Address 0x3C or 0x3D. |
| INMP441 | VDD 3V3, GND and L/R grounded, SCK 4, WS 19, SD 35 |
| HC-SR04 | 5 V, GND, TRIG 14. ECHO through 2.2 kΩ to GPIO34, then 3.3 kΩ from GPIO34 to ground. Use 1% resistors and verify the junction before connecting. Never apply 5 V directly. |
| PAM8403 | Laptop left analogue audio to L input and sleeve to audio ground. Enable mono. One 4 Ω / 3 W speaker across L+ and L−. Neither speaker lead goes to ground. For Bluetooth use a verified XH-A158 instead. |

## Component diagnostics

Check servo signal compatibility with 3.3 V and use 10 kΩ signal pull-downs. Support the joints, remove horns and check pulses before applying servo power. Use **115200 baud, 8N1, Newline**. Left and right refer to the robot.

| Joint | GPIO | Centre |
| --- | --- | --- |
| Pan | 16 | `@0c` |
| Tilt | 17 | `@1c` |
| Left shoulder | 32 | `@2c` |
| Right shoulder | 33 | `@3c` |

Each check selects one joint for about 1.5 seconds at 50 Hz. Suffixes `l`, `c` and `r` select 1450, 1500 and 1550 µs. Send `!` for PWM release. Use the physical power cut-off if a joint binds. Automatic gestures remain simulated.

Send `A` to cycle the eyes, `D` to toggle range or `I`, `L`, `T`, `S` for idle, listening, thinking and speaking. Reserve `B` for the USB microphone client. Close Serial Monitor before opening another client.

### Microphone frame

The [laptop reader](../../pc/robot_voice/controller.py) skips ordinary status lines until it receives the header. A missing I²S driver produces the single line `MIC_UNAVAILABLE`. A successful request produces three consecutive fields.

| Field | Wire representation |
| --- | --- |
| Header | `ECU_AUDIO_MULAW_8000 40000\r\n` |
| Audio | Exactly 40,000 binary G.711 µ-law bytes, 8 kHz mono for five seconds. Read by byte count, since samples can contain line breaks. |
| Trailer | `ECU_AUDIO_OK\r\n` or `ECU_AUDIO_FAULT\r\n` |

During capture, `!` requests servo release and `I` cancels the clip. Other bytes are discarded. A failed read or cancellation fills the remainder with µ-law silence and marks the frame faulty. Discard that clip. Telemetry resumes after the trailer.

The [OLED bench adapter](display/README.md), [expression preview](expressions/README.md) and [virtual drive exercise](control/README.md) are independent development targets.
