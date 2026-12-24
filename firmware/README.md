# ARC firmware

The current pair is [ArcEyes on ESP32](Board-sketches/ArcEyes/ArcEyes.ino) and [RobotFaceUno on Arduino Uno](Board-sketches/RobotFaceUno/RobotFaceUno.ino). See the [connection sheet](../docs/hardware/ARC-CONNECTIONS.html) and [stationary demo](../docs/hardware/SHOWCASE.md). Keep motor and servo power disconnected.

For [RobotUSB](Board-sketches/RobotUSB/RobotUSB.ino), use the [RD6 guide](../docs/hardware/ROBOT-USB.md). The G34 and microphone wiring below belongs to RD4.

## RobotDirect 04

Start with the [offline checkout](../docs/hardware/ROBOT-CHECK.md) and the [updated power and pin guide](main-controller/README.md). The current build uses one ESP32-WROOM DevKit, three servos, an SPI OLED, a digital mic and an ultrasonic range sensor. The lens is decorative. No camera software or enable GPIO is needed.

## Flash once by USB

Isolate wheel and servo power, and disconnect the external VIN/5V feed before connecting a normal USB data cable. Use [RobotDirect.ino](Board-sketches/RobotDirect/RobotDirect.ino), **ESP32 Dev Module**, Arduino ESP32 **2.0.17**, U8g2 **2.36.19**, upload speed **115200**. The single source file includes the eye frames.

From the repository root, this compiles the default four-wire SPI build without uploading.

```sh
arduino-cli compile --fqbn esp32:esp32:esp32 firmware/Board-sketches/RobotDirect
```

Wait for upload verification. A white flash, test card and eyes should appear. Use **115200 baud, Newline** for Serial Monitor. Send `?` for RD4 status, `O` for the screen, `A` to cycle the eyes or `!` to stop pulses. Close the monitor before using [Start-Robot.cmd](../scripts/windows/Start-Robot.cmd). For the no-service demonstration, pair once over USB and launch [Start-Robot-WiFi.cmd](../scripts/windows/Start-Robot-WiFi.cmd) on the main board's private hotspot.

## Troubleshooting

Repeated `invalid header: 0xffffffff` at boot means the boot ROM cannot read a valid image header. Check power, the correct port and the upload result. Use a reliable data cable and retry at 115200. For a download-mode error, hold the DevKit BOOT button while connecting the uploader, then release once writing begins. The battery button is different.

The [individual bench sketches](Bench-sketches/) replace RD4 and omit its output controls. Leave wheel and servo power isolated when using them. The old camera projects and the older four-servo wiring PDF are separate historical material. Use the current pin guide for this robot.
