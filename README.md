# ARC | ECU Robot Lab

ARC is a bilingual mobile robot project at Egyptian Chinese University. Explore the 3D simulator in English or Egyptian Arabic, or use the ESP32 and Arduino Uno for a stationary presentation.

**Hardware warning**
The wheels reversed unexpectedly when USB power was lost. For presentations, disconnect the battery, charger, motor power and servo power. Leave the damaged ultrasonic sensor disconnected.

| Goal | Start here |
| --- | --- |
| Try the simulator | [Live demo](https://ecu-robot-lab.zoghby2007.workers.dev/) or [run locally](#run-the-demo) |
| Present with the Uno display | [Stationary setup](SHOWCASE.md) and [ARC-TA.cmd](ARC-TA.cmd) |
| Check the wiring | [Connection sheet](ARC-CONNECTIONS.html) and [firmware guide](firmware/README.md) |
| Review the motion finale | [ArcEyes firmware and limitations](ARC-WIFI.md) |
| Maintain an older build | [RD6 USB](ROBOT-USB.md) or [RobotDirect 04](ROBOT-CHECK.md) |

[Presenter script](docs/software-demo/README.md) | [Engineer handoff](START-HERE.md) | [Test results](docs/software-release/qa-verification-record.md)

![Robot Lab with the white, orange and black assembly, Arabic prompts and live simulator telemetry](docs/software-release/robot-lab.png)

[RobotDirect firmware](firmware/Board-sketches/RobotDirect/RobotDirect.ino) · [Wiring and checkout PDF](firmware/main-controller/ECU-Wiring-Direct.pdf) · [Separate camera setup](firmware/camera-node/README.md)

## Run the demo

The [hosted demo](https://ecu-robot-lab.zoghby2007.workers.dev/) opens without installation. For **offline typing**, use Python 3.11+ and a current browser. From the repository root, run

```sh
python -m pc.demo --open
```

On Windows you can also double-click [Start-demo.cmd](Start-demo.cmd). Keep the terminal open while using [localhost:8008](http://127.0.0.1:8008/). If the port is busy, add `--port 8010`. Press Ctrl+C to exit. The typed demo includes its own fonts, mesh, fallback image and answers. It needs no extra packages, API key or hardware.

### Try a one-minute rehearsal

| Choose or type | Watch for |
| --- | --- |
| **حرك يدك** · **Move your hand** | The arm waves. Wheel speed stays at 0.00 m/s. |
| **ابتسم** · **Smile** | The expression changes to Happy. Try the other [face frames](docs/software-release/expressions.svg). |
| **Presentation** → **قدم المشروع** · **Present the project** | Switch between **AR** and **EN** to hear or read the introduction. |
| **Project** → **Camera** | The 3D view zooms to the ESP32-CAM lens. Choose **3D** to return. |
| **Guided rehearsal** → **Rehearse link loss** | Speed briefly reaches 0.12 m/s. After **Heartbeat lost**, select **Reconnect**. The wheels stay stopped. |

Drag to rotate the model. Use **Request path** to see how the app handled a message. **Stop** ends voice capture and stops the simulator. For more examples, see the [demo guide](pc/demo/README.md) and [recovery walkthrough](docs/software-release/README.md).

### Choose how to talk

| Mode | Microphone and processing |
| --- | --- |
| [Hosted browser](pc/demo/site/README.md) | With permission, the browser sends clips of up to eight seconds to Cloudflare for transcription. Each tab runs its own simulator. |
| [Local browser on Windows](pc/robot_voice/README.md) | Run [Setup-once.cmd](pc/robot_voice/Setup-once.cmd) online, then [Start-demo.cmd](Start-demo.cmd). Whisper transcribes on the laptop. Without local Whisper, optional browser dictation may use a provider after confirmation. |
| [USB voice console](pc/robot_voice/README.md#present-without-wi-fi) | The DevKit microphone supplies audio to the laptop. Close other serial clients first. Try `python -m pc.robot_voice --text-only --facts` without hardware. |

On the hosted site or a voice-enabled laptop, **Start talking** sends each turn automatically. Wait for **Listening** between questions. **End chat** releases the microphone. To review a transcript first, pick **AR** or **EN** and use the small microphone.

## Study guides and demo voices

[Wiring and FTDI upload](docs/study/Robot-wiring.pdf) · [Software, workflow and tasks](docs/study/Robot-software.pdf) · [Compare the two Egyptian voices](https://ecu-robot-lab.zoghby2007.workers.dev/#voices) · [3D PowerPoint](https://ecu-robot-lab.zoghby2007.workers.dev/ECU-Robot-Lab-3D.pptx) · [Animated PowerPoint](https://ecu-robot-lab.zoghby2007.workers.dev/ECU-Robot-Lab-Animated.pptx)

## How it works

The [intent parser](pc/intent/README.md) matches explicit actions. Questions go to [prepared project answers](pc/robot_voice/knowledge.py). Optional local MiniLM ranks English questions by meaning. A reply cannot issue a drive command. See the [architecture](docs/architecture.md) and [laptop modules](pc/README.md).

**All wheel movement is simulated.** Keep the bench prototype stationary with wheel motors disconnected. The ESP32-WROOM DevKit handles the display, microphone, range sensor and servos. A separate ESP32-CAM serves video. Physical fit, power and actuator travel still need bench checks.

| Work area | Resources |
| --- | --- |
| Simulator and status | [Standalone simulator](pc/simulator/README.md) · [Dashboard](pc/dashboard/README.md) · [Protocol v1](protocols/README.md) |
| Electronics and faces | [Board sketches and pin map](firmware/README.md) · [C++17 face preview](firmware/main-controller/expressions/README.md) |
| Assembly and fabrication | [Blender assembly](mechanical/cad/Robot-assembly.blend) · [22 STL designs and print order](mechanical/README.md) · [Rebuild the browser model](tools/model/README.md) |
| Vision and speech | [Synthetic vision recovery](pc/vision/README.md) · [Voice adapters](pc/voice/README.md) · [Offline search](pc/robot_voice/README.md) |

The demo describes a **37-piece color kit**. The [print quote](mechanical/3D-Print-Set/PRINT-ORDER.csv) counts **55 pieces** including extra rails and spacers. Confirm quantities before printing. The [October budget](docs/budget-egypt.md) describes an earlier design.

## Verify a checkout

Run these quick checks from the project root with Python alone.

```sh
python tools/preflight/check.py
python -m pc.demo_scenarios.validate
python pc/qa/blackbox_check.py --use-fixture
```

Expect a free port, eight verified scenarios and six passing simulator checks. The [full regression](pc/qa/final_round/README.md) also exercises real loopback services, the hosted build with synthetic audio, C++ host targets and print files. The [release manifest](docs/software-release/release-manifest.md) records the tested revision and dependencies.

Read [CONTRIBUTING.md](CONTRIBUTING.md) before opening a pull request. Keep credentials, speech models, recordings and generated builds out of Git.

## License

The project's original software and associated documentation are available under the [MIT License](LICENSE). Third-party code, fonts, models and other assets retain their respective licenses. See the [camera license](firmware/Board-sketches/RobotCamera/LICENSE-APACHE-2.0.txt) for the Apache 2.0 terms.
