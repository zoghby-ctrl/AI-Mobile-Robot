# ESP32-WROOM main controller

Flash [RobotController](../Board-sketches/RobotController/) using the [board build guide](../README.md). The sketch drives a 128 × 64 face, reports range and microphone levels, streams short microphone clips over USB and supports manual servo checks. It starts with every PCA9685 channel disabled.

## Handoff wiring

Confirm the actual board markings and power arrangements before connecting parts. These are the pin assignments for the classic 38-pin DevKit.

| Component | Connections |
| --- | --- |
| SSD1309, SPI default | CLK/D0 18 · MOSI/D1 23 · CS 27 · DC 26 · RESET 25 |
| SSD1309, optional I²C | SDA 21 · SCL 22 · RESET 25 if exposed · address `0x3C` or `0x3D` |
| PCA9685 | SDA 21 · SCL 22 · logic VCC 3V3 · address `0x40` |
| INMP441 | VDD 3V3 · SCK 4 · WS 19 · SD 35 · L/R grounded for the left channel |
| HC-SR04 | VCC 5 V · TRIG 14 · ECHO through 1 kΩ to GPIO34, with 2 kΩ from GPIO34 to ground |

Use common ground, verify the OLED’s 3.3 V supply and pin order, and keep the servo V+ rail separate from the logic rail. The panel determines the physical eye colour. The laptop sends audio to its playback device, independently of this sketch.

## USB commands

Use a single ASCII byte per command at **115200 baud, 8N1**. Commands are case sensitive. Only send the listed bytes. Free-form text can contain servo commands.

| Bytes | Action |
| --- | --- |
| `I` · `L` · `T` · `S` | Idle, listen, think, speak. A non-idle face returns to idle after two minutes without a new face selection. |
| `A` · `D` | Cycle the four animations until a face is selected, or toggle the range overlay |
| `B` | Send one binary microphone frame to the voice console |
| `0` · `1` · `2` · `3` | Select pan, tilt, left shoulder or right shoulder |
| `c` · `l` · `r` | Centre or trim the selected servo at 1,500, 1,450 or 1,550 µs respectively |
| `x` · `!` | Release the selected servo or all four channels |

Support the head before releasing a servo. Verify one unloaded servo at centre before fitting a horn. The serial release command depends on the I²C bus. If the controller reports a PCA fault, disconnect the servo supply and check wiring.

### Microphone frame

The [laptop reader](../../pc/robot_voice/controller.py) skips ordinary status lines until it receives the header. A missing I²S driver produces the single line `MIC_UNAVAILABLE`. A successful request produces three consecutive fields.

| Field | Wire representation |
| --- | --- |
| Header | `ECU_AUDIO_MULAW_8000 40000\r\n` |
| Audio | Exactly 40,000 binary G.711 µ-law bytes, 8 kHz mono for five seconds. Read by byte count, since samples can contain line breaks. |
| Trailer | `ECU_AUDIO_OK\r\n` or `ECU_AUDIO_FAULT\r\n` |

During capture, `!` requests servo release and `I` cancels the clip. Other bytes are discarded. A failed read or cancellation fills the remainder with µ-law silence and marks the frame faulty. Discard that clip. Telemetry resumes after the trailer.

The [OLED bench adapter](display/README.md), [expression preview](expressions/README.md) and [virtual drive exercise](control/README.md) are independent development targets.
