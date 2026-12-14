# Software release manifest

## Verified commit

The clean Windows checkout at [`096314bc185fa71a85aa1d8730e5c782a00900dd`](https://github.com/zoghby-ctrl/AI-Mobile-Robot/commit/096314bc185fa71a85aa1d8730e5c782a00900dd) passed **61 of 61 cases** on 12 December 2026. The [verification record](qa-verification-record.md) lists every verdict. The [integration pull request](https://github.com/zoghby-ctrl/AI-Mobile-Robot/pull/76) includes the updated documentation and the continuous integration run for the final changes.

For an exact replay, run the following in a fresh folder with access to the team repository. Existing checkouts can use the current branch for development.

```sh
git clone https://github.com/zoghby-ctrl/AI-Mobile-Robot.git
cd AI-Mobile-Robot
git switch --detach 096314bc185fa71a85aa1d8730e5c782a00900dd
git status --porcelain
```

A clean checkout produces no output from the last command. Run all subsequent commands at the project root. On systems where Python 3 is named `python3`, use that executable throughout.

## Required checks

Use Python 3.11 or newer and a current browser. The built-in typed demo and these checks use only the Python standard library, local files and loopback ports. The verification machine ran Python 3.12.10.

```sh
python -m unittest discover -s pc/demo -p "test_*.py" -v
python -m pc.demo_scenarios.validate
python pc/qa/blackbox_check.py --use-fixture
```

Expect **13 tests OK**, **8 scenarios verified** and **6/6 black-box checks passed**. Run `python tools/preflight/check.py` before opening `python -m pc.demo --open`. Follow the [typed walkthrough and recovery steps](README.md#typed-demo-walkthrough).

## Optional tools

| Goal | Tools and commands |
| --- | --- |
| [Full regression](../../pc/qa/final_round/README.md) | Git, Python, NumPy and pytest, Node.js with npm and Ajv, CMake and a C++17 compiler. Prepare packages once, then run `python pc/qa/final_round/run_final_regression.py --strict`. |
| [Protocol checks](../../protocols/README.md) | Node 24.18.0 tested. Run `npm ci --prefix protocols --no-audit --ignore-scripts` before `npm test --prefix protocols`. |
| [Face and drive checks](../../firmware/main-controller/expressions/README.md) | CMake 4.3.0-rc2 and MSVC 19.38 tested. Build with C++17, then use CTest to export a local sheet. |
| [Vision](../../pc/vision/README.md) | Synthetic input works offline. Install OpenCV for optional camera, clip and image processing checks. |
| [Optional voice](../../pc/robot_voice/README.md) | 64-bit Python 3.12 on Windows for the voice launcher. Set up Whisper and Windows US English and Egyptian Arabic voices. Local model replies require Ollama and an installed model. |
| [Firmware](../../firmware/README.md) | Arduino CLI 1.6.0, Espressif ESP32 core 2.0.17 and U8g2 2.36.19 for the two board sketches. |

## Fixture directories

| Source | Purpose |
| --- | --- |
| [Arabic scenarios](../../pc/demo_scenarios/scenarios.json) | Built-in commands, questions and recovery |
| [v1 scenarios](../../protocols/fixtures/scenarios.json) | Command responses and state transitions |
| [Fake simulator](../../pc/qa/fixtures/fake_sim.py) | Disposable black-box target |
| [Q&A examples](../../pc/agent/fixtures/qa_examples.json) | Offline facts and fallbacks |
| [Dashboard frames](../../pc/dashboard/fixtures/sample_status.json) | Status samples within v1 limits |
| [Speech replies](../../pc/voice/tts/fixtures/replies.json) | Caption and failure cases |
| [Gesture timelines](../../pc/gesture_check/fixtures/) | Accepted and rejected motion sequences |
| [WAV generator](../../pc/voice/stt/scripts/make_fixtures.py) | Generates local samples under `pc/voice/stt/fixtures/generated/` |

## Reviewed changes

[Browser rehearsal #72](https://github.com/zoghby-ctrl/AI-Mobile-Robot/pull/72) established the earlier baseline. [Regression runner #73](https://github.com/zoghby-ctrl/AI-Mobile-Robot/pull/73) and [handoff #74](https://github.com/zoghby-ctrl/AI-Mobile-Robot/pull/74) are incorporated with the corrections in [#76](https://github.com/zoghby-ctrl/AI-Mobile-Robot/pull/76). [Face preview #75](https://github.com/zoghby-ctrl/AI-Mobile-Robot/pull/75) covers [issue #49](https://github.com/zoghby-ctrl/AI-Mobile-Robot/issues/49). See the [module history](../../pc/demo/README.md#team-handoff) for the earlier interfaces.
