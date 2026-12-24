# Robot Vision

## Open the viewer

Keep Robot-Vision.html in one permanent folder and open it in desktop Edge or Chrome. The page contains the AI models. It works offline without a Python server, Ollama, or any cloud account. It sends no motion commands.

### Wi-Fi with the current RobotCamera sketch

1. Leave the board powered in normal boot mode with IO0 disconnected from ground. If the board is already running, no rewiring or new upload is needed.
2. Close other streams and join ECU-RobotCam-… on the laptop. Stay connected without internet. The firmware prints the credentials when you send uppercase P at 115200 baud.
3. Choose Wi-Fi, click Connect camera and allow local network access if prompted. Start with Auto and use soft front lighting. The camera serves status and controls on 192.168.4.1 and video on port 81.
4. Auto starts at 400 × 296, decreases resolution or JPEG quality on stalls and tries higher detail after sustained good throughput. Fixed modes retain their resolution. Lower JPEG numbers retain more detail. Clear and Still detail require more bandwidth. Low light changes the camera exposure target and gain ceiling and brightens the preview and AI input. Grayscale only changes the preview.
5. An old frame is marked paused after 1.6 s. After about 5 s without a new frame during playback, the viewer aborts the stream and retries with increasing delays. Disconnect cancels retries. If it remains slow, try the optional USB firmware. Reset the camera to restore its boot picture settings.

### Optional FTDI USB mode

This replaces Wi-Fi firmware on the camera only. Keep the original RobotCamera folder intact to switch back. No need to change the main robot controller.

1. Use the same verified camera upload setup with Arduino ESP32 2.0.17 and AI Thinker ESP32-CAM. Disconnect power before changing wiring. Use a stable regulated board supply, common ground and 3.3 V UART logic. Never apply 5 V to a data pin. A successful upload does not establish that the adapter can reliably power the board.
2. Open RobotCameraUSB/RobotCameraUSB.ino. Enter download mode with IO0 grounded at reset and upload. Remove power before removing the IO0 jumper. Restart normally. Close Serial Monitor and any other apps using the port.
3. Leave the camera powered and FTDI attached. After uploading, video only uses camera U0T to FTDI RX and common ground. Choose FTDI · USB 1 Mbaud in Robot Vision, click Connect camera and select the camera serial port. No Wi-Fi is required. Continuous binary video is sent while powered, even with the browser closed.
4. The USB sketch uses 400 × 296 and JPEG 13 at 1,000,000 baud. This is a bandwidth limit of about 100,000 bytes per second before frame overhead. Actual FPS varies with frame size, lighting, adapter and driver support. If the port cannot sustain this rate, return to the Wi-Fi sketch. Wireless controls are hidden in USB mode. Low light affects preview and analysis only in USB mode.
5. To return to Wi-Fi, upload RobotCamera/RobotCamera.ino using its original companion files. Keep flash erase disabled to preserve the camera access point credentials.

## Face profiles

Enable recognition. With one consenting teammate in good light, enter a name and choose Enroll. Hold still until the profile shows saved. Keep Remember new faces checked to store new profiles. Uncheck it before enrollment for temporary profiles. Previously temporary profiles from older versions must be enrolled once again.

The file uses IndexedDB in the same browser profile, scoped by file path. Reopen that file in the same regular browser profile to reload saved profiles and recognition automatically. Moving or renaming the file, switching browsers, private browsing, browser eviction or clearing site data can make profiles unavailable. Keep the laptop private. The names and three 128-number face vectors per person are sensitive and stored unencrypted. No photos are saved. The HTML file and zip do not contain your roster. Use Forget or Forget everyone to delete profiles and reload any other open tabs. Deleting the HTML alone does not delete browser storage.

The worker runs Tiny Face Detector at 320 pixels and retries at 224 pixels when it misses a face. Recognition adds a 68-point landmark model, then computes a face descriptor and compares it with enrolled samples. It is a human face demo. No animal detection, liveness checks or guaranteed identity. It can match a printed photo. Never use it for access decisions.

## Development

Run python tools/vision/build.py from the repository root. The builder downloads two checksum-pinned packages on first build and creates build/Robot-Vision.html. Only the generated file is needed on the presentation laptop.

For the replay test, run python tools/vision/smoke_stream.py path/to/test.jpg with a consenting single-face JPEG, Python Playwright and Edge installed. This uses temporary local HTTP and simulated serial streams. It checks recognition, persistence, removal, automatic reconnection, settings and USB frame parsing. It does not measure live recognition accuracy or physical serial throughput.
