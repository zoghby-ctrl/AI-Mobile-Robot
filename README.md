# ECU Robot Lab

An interactive mobile robot built at Egyptian Chinese University. Type in Egyptian Arabic, watch the robot respond in 3D, and trace each command from the laptop to the simulator.

[Run the demo](#run-the-demo) · [Engineer handoff](START-HERE.md) · [Release checks](docs/software-release/qa-verification-record.md) · [Six face expressions](docs/software-release/expressions.svg)

![Robot Lab showing the white robot with orange grille and side rails, a black chassis, live simulator status and Egyptian Arabic controls](docs/software-release/robot-lab.png)

## Run the demo

Use Python 3.11+ and a current browser. On Windows, extract the complete project and double-click [Start-demo.cmd](Start-demo.cmd). On any platform, run this from the repository root.

```sh
python -m pc.demo --open
```

Open [localhost on port 8008](http://127.0.0.1:8008/) and keep the terminal running. Add `--port 8010` if needed. Press Ctrl+C to stop the server. The typed demo runs offline with Python’s standard library. The mesh, fonts, captions and fallback image ship with the project.

| Try this | What to look for |
| --- | --- |
| **لوّح بإيدك** | An arm waves while the wheel speed stays at zero. |
| **ابتسم** | The face changes to Happy. |
| **المحاكي بيوضح إيه؟** | An Arabic caption explains the demo. Open **Request path** to see how it was answered. |
| **Guided rehearsal** → **Rehearse link loss** | The preview moves briefly and stops when its heartbeat expires. Choose **Reconnect**. The wheels stay stopped. |

Drag to rotate the [Blender assembly](mechanical/cad/Robot-assembly.blend), zoom in to inspect the hardware, or expand the stage to present. Open the [two-minute presenter script](docs/software-demo/README.md) for a live walkthrough.

## From the laptop to the bench

**All wheel movement is simulated.** The stationary bench build uses an ESP32-WROOM DevKit for the OLED, microphone, range sensor and servos. A separate ESP32-CAM serves video. Leave the wheel motors disconnected. Physical fit, power and actuator travel require bench verification.

| Task | Start here |
| --- | --- |
| Connect the OLED over USB, use dictation or try local Ollama | [Browser demo](pc/demo/README.md) |
| Run local Whisper and Piper with the robot microphone | [Windows voice setup](pc/robot_voice/README.md) |
| Build the two board sketches and test components | [Firmware guide](firmware/README.md) |
| Review the assembly, speaker revision and 55-piece print order | [Mechanical handoff](mechanical/README.md) |
| Inspect the face frames and blink at three timestamps | [C++17 host preview](firmware/main-controller/expressions/README.md) |
| Trace the simulator, dashboard and command contract | [Architecture](docs/architecture.md) · [Laptop modules](pc/README.md) · [Protocol v1](protocols/README.md) |

## Verify a checkout

```sh
python tools/preflight/check.py
python -m pc.demo_scenarios.validate
python pc/qa/blackbox_check.py --use-fixture
```

The [release guide](docs/software-release/README.md) covers expected results and recovery. The [full regression](pc/qa/final_round/README.md) also checks the real loopback services, host builds, firmware previews, print files and failure paths.

## Project notes

The earlier working estimate was EGP 10,593, including a provisional EGP 2,000 battery and charger allowance and 10% contingency, before shipping. The [October budget](docs/budget-egypt.md) describes an older design. Confirm the board list, component fit and supplier quotes before ordering.

Read [CONTRIBUTING.md](CONTRIBUTING.md) before opening a pull request. Keep credentials, speech models and private recordings outside the repository.
