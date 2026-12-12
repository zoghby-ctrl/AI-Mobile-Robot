# Engineer handoff

Extract the whole archive first. Keep the sketch folders, Python packages, CAD and browser assets together. Start with the laptop. The current physical build is stationary and the wheel motors remain disconnected.

## 1. Confirm the laptop demo

Use Python 3.11+ and double-click [Start-demo.cmd](Start-demo.cmd) on Windows, or run `python -m pc.demo --open` from the project root. If the port is busy, add `--port 8010`. Select **لوّح بإيدك** and **ابتسم**. Run **Guided rehearsal** → **Rehearse link loss**, wait for a stop and reconnect. Confirm speed stays zero. The [walkthrough and recovery guide](docs/software-release/README.md) includes the expected states.

## 2. Match the parts to this revision

- Use the [current print manifest](mechanical/3D-Print-Set/PRINT-ORDER.csv) and [fit checklist](mechanical/README.md). The 22 STL files total 55 pieces with duplicate rails and spacers. Confirm quantities against the actual boards.
- Compare the square speaker and P05/P08 parts with the [assembly](mechanical/cad/Robot-assembly.blend). Older round-speaker exports are archived separately.
- Identify the OLED interface and both USB ports before flashing. Review the [pin map and bench checks](firmware/README.md). Keep the camera and DevKit sketches separate.

## 3. Test each interface

| Component | Procedure | Evidence to record |
| --- | --- | --- |
| ESP32-WROOM DevKit | [RobotController](firmware/Board-sketches/RobotController/) with the matching OLED configuration | Idle face, range and microphone status, chosen wiring |
| ESP32-CAM | [RobotCamera](firmware/Board-sketches/RobotCamera/) on the AI Thinker target | Local stream opens. Keep device credentials private. |
| Browser to OLED | Close Serial Monitor. Use [Settings → Connect OLED via USB](pc/demo/README.md#optional-oled-over-usb) in a Web Serial browser. | OLED returns to idle after disconnect |
| Speech | Disconnect browser USB. Follow the [voice setup](pc/robot_voice/README.md) and begin with `--typed --facts`. | Test the Windows speaker first, then a complete microphone turn. |
| Servos | Use the [component diagnostics](firmware/README.md#component-diagnostics) with unloaded joints before assembly. | Record centre, travel, clearance and supply measurements per channel. |

Only one application can own the DevKit serial port at a time. Restore RobotController after a diagnostic upload. The laptop [verification record](docs/software-release/qa-verification-record.md) covers builds, simulated behavior and fixtures. Record physical observations separately, including board revision, power configuration, failures and any changes made on the bench.
