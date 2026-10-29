# Embodied Local-AI Robot

An expressive mobile robot that senses its surroundings, plans bounded actions locally, moves safely, and verifies what happened. The robot uses a 4WD base, articulated torso/head/gesture arms, OLED face, camera, onboard microphone and speaker, and multiple distance/touch/inertial sensors.

## System at a glance

- **ESP32-S3 firmware (C++):** real-time motor/encoder control, servo movement, sensor polling, OLED, audio I/O, watchdog, and safe-stop behavior.
- **ESP32-CAM:** camera stream over local Wi-Fi.
- **GPU laptop/PC (Python):** local computer vision, speech recognition, one local LLM-based task planner, text-to-speech, mission verification, and dashboard.
- **GitHub:** shared source, task tracking, reviews, and integration. Codespaces is optional; local VS Code is the default.

The model can request named skills, but it cannot directly set motor PWM or bypass firmware limits. If confidence is low, ask for clarification. If commands or sensor data become stale, stop safely.

## Build stages

1. **Drive and safety foundation:** chassis, motors/drivers, battery and regulated rails, ESP32-S3, encoders, basic sensors, fuse and emergency stop. Goal: teleoperate reliably and stop on command/network timeout.
2. **Sensing and expression:** camera, onboard mic/speaker, OLED, pan/tilt head, gesture arms, shell, paint/finish, and integrated demo.
3. **Optional mapping upgrade:** RPLIDAR A1M8 only if stages 1–2 work and the team approves the added cost. It complements the camera and near-field sensors; it does not replace them.

## Planning budget (Egypt, EGP)

For one robot, bought in stages: Stage 1 ≈ **13,734 EGP total** (≈ **723 EGP/person** with 19 people); Stage 2 ≈ **7,872 EGP total** (≈ **414 EGP/person**); both ≈ **21,606 EGP total** (≈ **1,137 EGP/person**). Optional LiDAR adds ≈ **9,680 EGP** (≈ 510 EGP/person). These are planning estimates, not a collection request or final quote. Shipping, an existing GPU laptop, workshop/repair costs, and some allowances are excluded. Recheck prices, stock, battery discharge rating, and servo regulator before ordering.

Detailed sourcing and assumptions: [`docs/budget-egypt.md`](docs/budget-egypt.md).

## Repository map

```text
firmware/main-controller/  ESP32-S3 control firmware
firmware/camera-node/      ESP32-CAM stream
pc/vision/                 camera processing and detection
pc/voice/                  onboard audio transport, STT and TTS
pc/agent/                  validated task planner and skill runner
pc/dashboard/              telemetry and demo dashboard
protocols/                 versioned messages between modules
mechanical/cad/            robot shell/base CAD and print notes
docs/                      architecture, onboarding, team plan
```

## Start here

1. Read [`CONTRIBUTING.md`](CONTRIBUTING.md) and [`docs/onboarding.md`](docs/onboarding.md).
2. Pick an issue and a module; create a short branch.
3. Make a small commit, push, and open a pull request.
4. Ask one teammate to review before merging to `main`.

Never commit Wi-Fi passwords, API keys, private recordings, model weights, or generated build folders. See `.gitignore` and `.env.example`.
