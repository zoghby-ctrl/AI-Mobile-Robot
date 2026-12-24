# OLED test for the RD4 harness

This temporary program runs on the original ESP32 in RAM and leaves the installed sketch in flash. It talks directly to an SSD1309 without U8g2. It uses only the OLED signal pins and the USB serial port. The ROM loader resets the chip, so keep wheel and servo power physically isolated throughout. Leave the external 5V/VIN feed disconnected and the battery switch off.

## Connections

Unplug USB and all external supplies before changing wires. Use the [rear connector diagram](../../../docs/hardware/ROBOT-CHECK.md#if-the-oled-stays-black). On the blue ZJY_M242, orient the gold ribbon up with the printed back facing you and the connector on the right.

| OLED | Header location | Main ESP32 | Test function |
| --- | --- | --- | --- |
| D0 | Row 3 left | G18 | SPI clock or I²C SCL |
| D1 | Row 4 right | G23 | SPI data or I²C SDA |
| RES | Row 1 left | G25 | Reset |
| DC | Row 2 right | G26 | SPI data/command or I²C address select |
| CS | Row 1 right | G27 | Chip select |
| 3.3V | Bottom left | 3V3 | Module power |
| GND | Bottom right | GND | Common ground |

Both D0 and D1 must be connected. D5 and D7 do not carry signals in either test. This diagnostic reuses the RD4 display pins even for I²C. Avoid GPIO21 and GPIO22, which go to the motor driver on this harness.

The module's printed mode table lists R4 and R11 for SPI, and R3, R5 and R11 for I²C. Software cannot change those connections. Check the actual fitted components before considering a mode change. The [SSD1309 datasheet, section 8.1.5](https://files.waveshare.com/wiki/2.42inch-OLED-Module/SSD1309Datasheet.pdf#page=19) describes the SDA return on D2. If it is disconnected, the panel can receive without acknowledging. The diagnostic uses weak internal pull-ups for a slow check. A working I²C bus needs suitable pull-ups to 3.3V.

## Repeating a test

This directory's build script uses the Windows Arduino ESP32 2.0.17 toolchain. The host runner uses Python with esptool 4.8.1. From this directory in PowerShell, run `./build.ps1` to create the RAM image. Close other serial clients. With USB power alone, hold BOOT, tap and release EN, then release BOOT. Use the serial port assigned to the main board.

```powershell
python -B run.py --port COM9 --test sri
```

| Selection | What to watch for |
| --- | --- |
| s | White, checkerboard, then another white attempt with clock and data reversed |
| r | Alternate reset positions on the OLED header, then 3-wire SPI |
| i | I²C at 0x3C and 0x3D, with an all-on attempt even if D2 gives no reply |
| sri | All three tests in order |
| ssii | Two standard sequences, then two I²C sequences |

The host pulses EN at the end and checks RD4's stop response. If interrupted, release BOOT and tap EN once with motion power still disconnected. SPI is write-only. Only a visible image confirms that the display lit. A missing I²C reply alone cannot establish that the panel is faulty.
