# Windows launchers

For the offline simulator, open [Start-demo.cmd](../../Start-demo.cmd) in the repository root. For the scripts below, open this folder in Explorer or run the script from this directory in Command Prompt. The [voice setup](../../pc/robot_voice/README.md) covers the optional local dependencies.

The launchers use the same voice directory as setup, `%LOCALAPPDATA%\ECU-Robot-Voice`. An explicit `ECU_VOICE_HOME` takes precedence over the local `build/voice-home.txt` override. The stationary display client checks the original Uno identity and falls back to a laptop display on other machines. Motion utilities are specific to the original bench hardware.

> [!WARNING]
> Unexpected wheel reversal occurred on USB loss. Disconnect battery, charger, motor and servo power. Leave the damaged ultrasonic sensor disconnected. Motion scripts are retained for engineering review.

| Configuration | Scripts | Reference |
| --- | --- | --- |
| Stationary Uno display | `ARC-TA.cmd` | [Battery-free setup](../../docs/hardware/SHOWCASE.md) |
| Laptop with Ollama | `Start-Instruct.cmd` | [Local model](../../docs/hardware/README.md) |
| ArcEyes wireless | `Pair-ARC-WiFi.cmd`, `Start-ARC-WiFi.cmd`, `Talk-ARC-WiFi.cmd`, `Start-ARC-Auto.cmd` | [Wireless modes](../../docs/hardware/ARC-WIFI.md) |
| RD6 USB | `Start-TA-Demo.cmd`, `Start-Greeter.cmd` | [RD6 guide](../../docs/hardware/ROBOT-USB.md) |
| RobotDirect | `Start-Robot.cmd`, `Start-Robot-WiFi.cmd`, `Start-Robot-USB.cmd` | [Controller setup](../../docs/hardware/ROBOT-CHECK.md) |
| Motion references | `Start-Servos.cmd`, `Start-Showcase.cmd`, `ARC-Finale.cmd` | [Servo configurations](../../docs/hardware/SERVO-SHOWCASE.md) and [finale](../../docs/hardware/ARC-WIFI.md) |

Use the full source archive for these launchers. The standalone demo package includes only Start-demo.cmd.
