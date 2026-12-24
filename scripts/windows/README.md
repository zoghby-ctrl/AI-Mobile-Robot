# Windows launchers

For the offline simulator, open [Start-demo.cmd](../../Start-demo.cmd) in the repository root. For the scripts below, open this folder in Explorer or run the script from this directory in Command Prompt. The [voice setup](../../pc/robot_voice/README.md) covers the optional local dependencies.

> [!WARNING]
> Unexpected wheel reversal occurred on USB loss. Disconnect battery, charger, motor and servo power. Leave the damaged ultrasonic sensor disconnected. Motion scripts are retained for engineering review.

| Configuration | Scripts | Reference |
| --- | --- | --- |
| Stationary Uno display | `ARC-TA.cmd` | [Battery-free setup](../../SHOWCASE.md) |
| Laptop with Ollama | `Start-Instruct.cmd` | [Local model](../../START-HERE.md) |
| ArcEyes wireless | `Pair-ARC-WiFi.cmd`, `Start-ARC-WiFi.cmd`, `Talk-ARC-WiFi.cmd`, `Start-ARC-Auto.cmd` | [Wireless modes](../../ARC-WIFI.md) |
| RD6 USB | `Start-TA-Demo.cmd`, `Start-Greeter.cmd` | [RD6 guide](../../ROBOT-USB.md) |
| RobotDirect | `Start-Robot.cmd`, `Start-Robot-WiFi.cmd`, `Start-Robot-USB.cmd` | [Controller setup](../../ROBOT-CHECK.md) |
| Motion references | `Start-Servos.cmd`, `Start-Showcase.cmd`, `ARC-Finale.cmd` | [Servo configurations](../../SERVO-SHOWCASE.md) and [finale](../../ARC-WIFI.md) |

The v1.0.0 source archive predates this folder. Its hardware scripts are at the repository root.
