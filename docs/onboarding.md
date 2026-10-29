# Team onboarding

## What GitHub is for

Git is the change history on a computer. GitHub hosts the shared repository and helps the team organize tasks, branches, pull requests, and reviews. It is how we avoid overwriting each other's work and how we integrate 19 people's contributions deliberately.

- **Issue:** a task or decision with an owner.
- **Branch:** isolated work for one task.
- **Commit:** a saved checkpoint.
- **Push:** upload your branch to GitHub.
- **Pull:** bring remote changes into your local copy.
- **Pull request:** ask for review and merging into `main`.
- **Codespace:** optional cloud development computer. It is not required to use GitHub.

## Learning videos

### Everyone: Git and GitHub

- Egyptian Arabic: [Elzero Web School — Git & GitHub](https://elzero.org/category/courses/git-and-github/)
- English: [freeCodeCamp — Learn Git: Full Course for Beginners](https://www.youtube.com/watch?v=zTjRZNkhiEU)
- Official supplement: [GitHub Flow](https://docs.github.com/en/get-started/using-github/github-flow)

Everyone should complete one onboarding PR: add their name and role to `docs/team.md`, open a PR, and review a teammate's PR.

### Firmware / C++ / ESP32

- Egyptian Arabic: [Elzero C++ fundamentals](https://www.youtube.com/watch?v=XDuWyYxksXU&list=PLDoPjvoNmBAwy-rS6WKudwVeb_x63EzgS)
- Egyptian Arabic: [Mohamed Youssef — ESP32 with Arduino IDE](https://www.youtube.com/playlist?list=PLfgCIULRQavz1evD_oQMN4ytBSf3rSJqi)
- English: [freeCodeCamp C++ tutorial](https://www.youtube.com/watch?v=vLnPwxZdW4Y)
- Reference: [Espressif Arduino-ESP32 documentation](https://docs.espressif.com/projects/arduino-esp32/en/latest/)

Arduino is the C++ framework/API used for ESP32 firmware here, not a separate programming language.

### Laptop / Python / vision / AI

- Egyptian Arabic: [Elzero — Mastering Python](https://www.youtube.com/playlist?list=PLDoPjvoNmBAyE_gei5d18qkfIe-Z8mocs)
- English: [freeCodeCamp Python for Beginners](https://www.youtube.com/watch?v=rfscVS0vtbw)
- English: [OpenCV with Python course](https://www.youtube.com/watch?v=oXlwWbU8l2o)
- Practical YOLO learning: [Ultralytics Academy](https://academy.ultralytics.com/)
- Reference: [Ollama API](https://github.com/ollama/ollama/blob/main/docs/api.md)

Do not make every teammate watch every full course. Everyone learns Git; then each person follows the material for their assigned module.

## Two-week intensive demo target

This is an ambitious target for a working integrated demo after midterms, not a guarantee that every feature and cosmetic detail will be finished.

1. **Before midterms / preparation:** agree scope, select owners, learn Git basics, draft interfaces, CAD the base/body, confirm local suppliers and battery/servo power requirements. Avoid large purchases before the team approves the BOM.
2. **Days 1–3 after midterms:** assemble and bench-test power, motors, emergency stop, encoders, and teleoperation. Keep wheels off the ground during first drive tests.
3. **Days 4–6:** bring up OLED, sensors, servos, head pan/tilt, and camera stream as separate vertical slices.
4. **Days 7–9:** implement onboard mic/speaker path, laptop speech/vision, local LLM plan schema, and dashboard telemetry.
5. **Days 10–12:** connect the modules over local Wi-Fi; prove timeout, stale-data, and obstacle stop behavior.
6. **Days 13–14:** rehearse one mission, fix integration failures, document setup, and finish the presentation shell if time allows.

## Safety boundary

The local model proposes named actions; ordinary software validates them; the ESP32 independently enforces speed/angle/time limits and stop behavior. Low confidence means ask for clarification. Lost heartbeat or stale input means stop. The model must never emit raw PWM commands.
