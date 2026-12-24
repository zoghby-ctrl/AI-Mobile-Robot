# AI Thinker ESP32-CAM

The [camera sketch](../Board-sketches/RobotCamera/) creates its own Wi-Fi access point. It runs independently of the controller, browser rehearsal and laptop voice console.

## Choose one camera firmware

Look for `JPEG check OK` then `Camera Ready!` on Wi-Fi. Test /capture first and close other streams before starting Robot Vision.

For a wired demo upload [RobotCameraUSB](RobotCameraUSB/RobotCameraUSB.ino) instead with the same board and boot procedure. Close Serial Monitor and choose FTDI USB at 1 Mbaud in Robot Vision. This sends 400 × 296 JPEGs in ECUV packets with no Wi-Fi. Five consecutive missing or malformed frames stop the stream. Check power and ribbon seating with power removed, then reset. To restore Wi-Fi flash RobotCamera again. Avoid erasing flash to preserve the saved password.

## Wi-Fi upload and connection

1. Use the [board build guide](../README.md). Keep `partitions.csv`, the headers and `app_httpd.cpp` beside the sketch.
2. For the handoff’s external USB-to-UART adapter, power the board from regulated 5 V and leave adapter VCC disconnected. Join grounds and cross 3.3 V UART TX/RX to U0R/U0T. Ground IO0 and reset for upload. Remove the strap and reset after uploading.
3. Open Serial Monitor at **115200 baud**. Wait for `Camera Ready!`. Send uppercase `P` to display the network name and password. Keep the serial log private.
4. Join `ECU-RobotCam-XXXXXX` and open [camera controls](http://192.168.4.1/). Start the stream there or open the [MJPEG stream](http://192.168.4.1:81/stream) directly. Use [capture](http://192.168.4.1/capture) for a single JPEG.

The password is generated on first boot and saved in the board’s nonvolatile storage. It stays out of normal boot logs. Anyone connected to this Wi-Fi network can view or control the camera. Use it with trusted devices and keep it off public networks. The camera access point provides no internet route. Optional cloud replies need a separate connection.

## Troubleshooting

| Symptom | Check |
| --- | --- |
| No startup message | Serial speed, port, adapter wiring, power and removal of the IO0 strap |
| Initialization error | Camera ribbon seating, AI Thinker board selection and power at the module |
| Network setup or HTTP startup failure | Check the serial report. Restart after correcting power, board or flash configuration. |
| Controls load but video stalls | Close other stream clients, retry at the default QVGA size and check the power supply during playback |

The HTTP server and embedded pages originate from Espressif’s Arduino-ESP32 2.0.17 CameraWebServer example. The [server source](../Board-sketches/RobotCamera/app_httpd.cpp) includes the original copyright notice and now reports startup failures. See its [Apache 2.0 license](../Board-sketches/RobotCamera/LICENSE-APACHE-2.0.txt).
