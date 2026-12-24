<p align="center">
  <img src="docs/arc.jpg" width="100%" alt="ARC AI Mobile Robot, a four-wheel robot with an expressive display">
</p>

<p align="center">
  <a href="https://github.com/zoghby-ctrl/AI-Mobile-Robot/releases/latest"><img src="https://img.shields.io/github/v/release/zoghby-ctrl/AI-Mobile-Robot?color=eb641d" alt="Latest release"></a>
  <a href="https://github.com/zoghby-ctrl/AI-Mobile-Robot/actions/workflows/offline-regression.yml"><img src="https://github.com/zoghby-ctrl/AI-Mobile-Robot/actions/workflows/offline-regression.yml/badge.svg" alt="Offline regression"></a>
  <a href="#quickstart"><img src="https://img.shields.io/badge/Python-3.11%2B-3776ab" alt="Python 3.11 or newer"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-287d52" alt="MIT license"></a>
</p>

<p align="center">
  <a href="https://ecu-robot-lab.zoghby2007.workers.dev/"><strong>Try the live demo</strong></a> ·
  <a href="https://github.com/zoghby-ctrl/AI-Mobile-Robot/releases/latest">Downloads</a> ·
  <a href="docs/architecture.md">Architecture</a> ·
  <a href="scripts/windows/README.md">Windows launchers</a>
</p>

# ARC AI Mobile Robot

ARC is an open-source robotics project from Egyptian Chinese University. Ask a question in English or Egyptian Arabic, trigger a gesture, or inspect the robot's components in an interactive 3D model. The browser simulator works offline with Python's standard library.

## Quickstart

Download and extract the [offline demo](https://github.com/zoghby-ctrl/AI-Mobile-Robot/releases/download/v1.0.0/ARC-1.0.0-demo.zip), or clone the repository. With Python 3.11 or newer, run this command from the project directory.

```sh
python -m pc.demo --open
```

On Windows, double-click [Start-demo.cmd](Start-demo.cmd). Open [localhost:8008](http://127.0.0.1:8008/) if the browser stays closed. Use `--port 8010` if the port is busy. Press Ctrl+C to stop.

| Try this | What to look for |
| --- | --- |
| Type **Move your hand** or **حرك يدك** | ARC waves while the wheel speed stays at zero. |
| Type **Smile** or **ابتسم** | The display switches to a happy expression. |
| Choose **Parts** and select the camera | Orbit the model and inspect the ESP32-CAM installation. |
| Choose **Guided rehearsal → Rehearse link loss** | The simulator stops on heartbeat loss. Reconnecting leaves the wheels stopped. |

![Browser simulator with Arabic prompts, the robot assembly and telemetry](docs/software-release/robot-lab.png)

## System overview

The [intent parser](pc/intent/README.md) maps explicit actions to the [simulator](pc/simulator/README.md). Questions use [prepared answers](pc/robot_voice/knowledge.py) or an optional local model through Ollama. Generated replies cannot issue drive commands.

| Area | Resources |
| --- | --- |
| Interaction | [Browser controls](pc/demo/README.md) · [Voice setup](pc/robot_voice/README.md) · [Face expressions](docs/software-release/expressions.svg) |
| Simulation | [Protocol v1](protocols/README.md) · [Telemetry dashboard](pc/dashboard/README.md) · [Recovery guide](docs/software-release/README.md) |
| Embedded systems | [ESP32 and Uno firmware](firmware/README.md) · [Camera node](firmware/camera-node/README.md) · [Vision tools](pc/vision/README.md) |
| Mechanical design | [Blender assembly](mechanical/cad/README.md) · [22 STL designs](mechanical/3D-Print-Set) · [Model pipeline](tools/model/README.md) |

**Voice privacy** — The hosted microphone sends clips to Cloudflare for transcription after permission. For local transcription, follow the [Windows Whisper setup](pc/robot_voice/README.md). Typed offline interaction needs no microphone or API key.

## Physical prototype

> [!WARNING]
> The wheels reversed unexpectedly when USB power was lost. Keep the battery, charger, motor and servo power physically disconnected. Leave the damaged ultrasonic sensor disconnected. Powered motion remains unverified.

See the [hardware setup guide](docs/hardware/README.md) for board revisions. Use the [stationary display guide](docs/hardware/SHOWCASE.md) and [connection sheet](docs/hardware/ARC-CONNECTIONS.html) for the ArcEyes and RobotFaceUno configuration. The [Windows launcher guide](scripts/windows/README.md) separates this configuration from earlier RD6 and RobotDirect builds.

## Verification

Run the following hardware-free checks from a full checkout.

```sh
python tools/preflight/check.py
python -m pc.demo_scenarios.validate
python pc/qa/blackbox_check.py --use-fixture
```

The [full regression suite](pc/qa/final_round/README.md) also checks loopback services, the hosted build, C++ host targets and print files. See the [release guide](docs/software-release/release-manifest.md) for package contents and checksum verification.

## License

Original software and accompanying documentation are available under the [MIT License](LICENSE). Third-party components retain their respective terms, including the [camera code](firmware/Board-sketches/RobotCamera/LICENSE-APACHE-2.0.txt), [Manrope](pc/demo/web/fonts/manrope-license.txt) and [IBM Plex](pc/demo/web/fonts/plex-license.txt).
