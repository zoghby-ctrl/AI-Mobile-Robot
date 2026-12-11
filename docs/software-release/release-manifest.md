# Software release manifest

Laptop-only release of the AI Mobile Robot software demo (milestone **Round 2 Software (Final)**). Nothing here needs a robot, a camera, a microphone, internet access or credentials.

## Verified commit

| Item | Value |
| --- | --- |
| Commit | `e5a01043ade8640dd21bd4c3f3e396e6d4d24301` (snapshot of `main`, 9 December 2026) |
| Re-pin rule | If #58 or any later PR changes `main`, re-run the [required checks](#required-checks), then replace the hash above. |
| Final QA sign-off | _Fill in: link to the QA comment or PR that checked this commit._ |

## Supported laptop runtime

| Tool | Version | Needed for |
| --- | --- | --- |
| Python | 3.11 or later (author pre-check used 3.12.3) | Everything below. Standard library only. |
| A web browser | Any current one | The demo page at `http://127.0.0.1:8008` |
| Node.js | 22 (version used in the pre-check; older versions untested) | **Optional.** `protocols/` contract checks |
| `npm ci` in `protocols/` | `ajv` 8.20.0, needs internet once | **Optional.** `npm test` in `protocols/` |
| `pytest` | 7 or later | **Optional.** `pc/intent` and `pc/voice/stt` tests |
| `opencv-python`, `numpy` | See `pc/vision/requirements-opencv.txt` | **Optional.** Only `--source clip`, `--source webcam`, `--window` |
| Ollama and a pulled model tag | Any tag from `ollama list` | **Optional.** Local-model chat. Offline chat works without it. |

On Linux or macOS write `python3` where the commands below say `python`. Run every command from the repository root.

## Start the demo

```powershell
python -m pc.demo --open
```

Opens `http://127.0.0.1:8008` with the built-in simulator preview. Press Ctrl+C to stop. Typed input is enough for every step. See the [demo script](../software-demo/README.md) and [typed walkthrough](README.md#typed-demo-walkthrough).

## Required checks

These need only Python. Together they take under 15 seconds.

```powershell
python -m unittest discover -s pc/demo -p "test_*.py" -v
python -m pc.demo_scenarios.validate
python pc/qa/blackbox_check.py --use-fixture
```

Expected: `Ran 5 tests ... OK`, `Verified 8 scenarios.`, and `6/6 checks passed`. Exit code 0 for each.

## Module checks (optional)

| Module | Command | Expected |
| --- | --- | --- |
| Simulator | `python -m unittest discover -s pc/simulator -v` and `python pc/simulator/demo.py` | 18 tests OK, `ALL CHECKS PASSED` |
| Standalone simulator + QA | `python pc/simulator/simulator.py`, then in a second terminal `python pc/qa/blackbox_check.py --base-url http://127.0.0.1:8765 --fresh` | 6/6 passed |
| Dashboard | `python -m unittest discover -s pc/dashboard/tests -v` | 24 tests OK |
| Vision (synthetic) | `python -m unittest discover -s pc/vision/tests -t . -v` and `python -m pc.vision --duration 3` | 18 tests OK, `[OK]` status lines |
| Agent | `python -m unittest discover -s pc/agent -v` and `python pc/agent/demo_smoke.py` | 10 tests OK, fallback replies printed |
| Speech output | `python -B -m unittest discover -s pc/voice/tts -p "test_*.py" -v` | 17 tests OK |
| Gesture timeline | `python -m unittest discover -s pc/gesture_check` | 6 tests OK |
| Protocol audit | `node --test protocols/audit.test.mjs` | 14 pass, 0 fail |
| Protocol contract | `cd protocols; npm ci; npm test` | Needs internet for `npm ci` |
| Intent | `python -m pytest pc/intent -q` | Needs `pytest` |
| Speech input | `python -m pytest pc/voice/stt/tests -q` | Needs `pytest` |

## Fixture directories

| Path | Used by |
| --- | --- |
| `pc/demo_scenarios/scenarios.json` | Eight Egyptian Arabic rehearsal cases (`pc.demo_scenarios.validate`) |
| `protocols/fixtures/scenarios.json` | v1 protocol responses and state transitions |
| `pc/qa/fixtures/fake_sim.py` | Disposable simulator for `blackbox_check.py --use-fixture` |
| `pc/agent/fixtures/qa_examples.json` | Offline Q&A examples |
| `pc/dashboard/fixtures/sample_status.json` | Dashboard sample mode |
| `pc/voice/tts/fixtures/replies.json` | Speech-output caption cases |
| `pc/gesture_check/fixtures/` | Valid and invalid gesture timelines |
| `pc/voice/stt/fixtures/generated/` | Created by `pc/voice/stt/scripts/make_fixtures.py` (not committed) |

## Linked work

Merged modules, from the [demo handoff table](../../pc/demo/README.md#team-handoff): protocol [#41](https://github.com/zoghby-ctrl/AI-Mobile-Robot/pull/41), simulator [#21](https://github.com/zoghby-ctrl/AI-Mobile-Robot/issues/21), rehearsal [#34](https://github.com/zoghby-ctrl/AI-Mobile-Robot/pull/34), intent [#40](https://github.com/zoghby-ctrl/AI-Mobile-Robot/pull/40), Q&A [#39](https://github.com/zoghby-ctrl/AI-Mobile-Robot/pull/39), speech input [#33](https://github.com/zoghby-ctrl/AI-Mobile-Robot/pull/33), speech output [#38](https://github.com/zoghby-ctrl/AI-Mobile-Robot/pull/38), dashboard [#37](https://github.com/zoghby-ctrl/AI-Mobile-Robot/pull/37), offline QA [#43](https://github.com/zoghby-ctrl/AI-Mobile-Robot/pull/43), drive control [#42](https://github.com/zoghby-ctrl/AI-Mobile-Robot/pull/42), expressions [#35](https://github.com/zoghby-ctrl/AI-Mobile-Robot/pull/35), camera [#36](https://github.com/zoghby-ctrl/AI-Mobile-Robot/pull/36).

Round 2 issues this release builds on: #45, #57, #58. _Fill in the checked PR link and QA evidence link for each._

## What this release does not cover

The release shows command routing, captions and a simulated stop on a laptop. It does not measure wheel direction, stopping time, servo travel, power under load, the OLED, the real camera feed or microphone and speaker quality on the assembled robot. The firmware under `firmware/` is not built or run here.
