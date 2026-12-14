# ECU Robot Lab

An interactive mobile robot built at Egyptian Chinese University. Speak or type in Egyptian Arabic or English, watch the robot respond in 3D, and ask it to present the project.

[Open the live demo](https://ecu-robot-lab.zoghby2007.workers.dev/) · [Run locally](#run-the-demo) · [Engineer handoff](START-HERE.md) · [Release checks](docs/software-release/qa-verification-record.md) · [Six face expressions](docs/software-release/expressions.svg)

![Robot Lab showing the white robot with orange grille and side rails, a black chassis, live simulator status and Egyptian Arabic controls](docs/software-release/robot-lab.png)

## Run the demo

Select **Start talking** once and alternate between Egyptian Arabic and English. After each answer, wait for **Listening**. **End chat** releases the microphone. The [hosted demo](pc/demo/site/README.md) sends short microphone clips to Cloudflare for transcription with your permission. The local Windows voice setup can run offline.

Use Python 3.11+ and a current browser. On Windows, extract the complete project and double-click [Start-demo.cmd](Start-demo.cmd). On any platform, run this from the repository root.

```sh
python -m pc.demo --open
```

Open [localhost on port 8008](http://127.0.0.1:8008/) and keep the terminal running. Add `--port 8010` if needed. Press Ctrl+C to stop the server. The typed demo runs offline with Python’s standard library. The mesh, fonts, captions and fallback image ship with the project.

| Try this | What to look for |
| --- | --- |
| **حرك يدك** | An arm waves while the wheel speed stays at zero. |
| **سلم علينا** | The robot lifts its arm and nods to the audience. |
| **ابتسم** or **Smile** | The face changes to Happy. |
| **Presentation** → **قدم المشروع** | Hear the Egyptian Arabic introduction. Switch to **EN** for **Present the project**. |
| **Project** → **ألوان الروبوت إيه؟** | Hear the breakdown of the 37 black, white and orange pieces. |
| **Project** → **Camera** or **الكاميرا بتعمل إيه؟** | See the ESP32-CAM lens on the 3D model and hear how video works. |
| **المحاكي بيوضح إيه؟** | An Arabic caption explains the demo. Open **Request path** to see how it was answered. |
| **Guided rehearsal** → **Rehearse link loss** | The preview moves briefly and stops when its heartbeat expires. Choose **Reconnect**. The wheels stay stopped. |

For spoken replies and microphone input, follow the [local voice setup](pc/robot_voice/README.md) and use [Start-demo.cmd](Start-demo.cmd). To review a single recording before sending, choose **AR** or **EN** and tap the small microphone. The browser uses the laptop microphone. The separate USB voice app uses the DevKit microphone.

Drag to rotate the [Blender assembly](mechanical/cad/Robot-assembly.blend), zoom in to inspect the hardware, or expand the stage to present. Open the [two-minute presenter script](docs/software-demo/README.md) for a live walkthrough.

## From the laptop to the bench

**All wheel movement is simulated.** The stationary bench build uses an ESP32-WROOM DevKit for the OLED, microphone, range sensor and servos. A separate ESP32-CAM serves video. Leave the wheel motors disconnected. Physical fit, power and actuator travel require bench verification.

| Task | Start here |
| --- | --- |
| Connect the OLED over USB, use dictation or try local Ollama | [Browser demo](pc/demo/README.md) |
| Run local Whisper and Windows speech with the robot microphone | [Windows voice setup](pc/robot_voice/README.md) |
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
