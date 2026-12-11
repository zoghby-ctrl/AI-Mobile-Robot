# Software release guide (issue #59)

Reproduce the final laptop demo from a clean checkout and find the matching QA evidence without relying on chat history.

| File | Purpose |
| --- | --- |
| [release-manifest.md](release-manifest.md) | Verified commit, runtime, commands, fixtures, linked PRs |
| [qa-verification-record.md](qa-verification-record.md) | Author pre-check and the teammate's clean-checkout run |
| [../software-demo/README.md](../software-demo/README.md) | Two-minute presenter script and audience answers |
| [../../pc/demo/README.md](../../pc/demo/README.md) | Full demo options and the 9 December rehearsal results |

## Quick start

1. Check out the commit in the [manifest](release-manifest.md#verified-commit).
2. Confirm `python --version` shows 3.11 or later (`python3` on Linux or macOS).
3. Run the three [required checks](release-manifest.md#required-checks).
4. Run `python -m pc.demo --open` and follow the walkthrough below.

## Typed demo walkthrough

Use the built-in preview. Type each input and press send. Inputs come from `pc/demo_scenarios/scenarios.json`.

| Step | Do this | Expected |
| --- | --- | --- |
| 1 | Type **حرك إيدك** | Arm waves. Status stays **Stopped**. One command sent. |
| 2 | Type **ابتسم** | Face turns happy. Wheels stay stopped. |
| 3 | Type **ما تتحركش شمال** | Arabic clarification. Zero commands sent. |
| 4 | Type **المحاكي بيوضح إيه؟** | Egyptian Arabic caption labelled **Offline example**. Last action stays the wave. |
| 5 | Type **المحاكي بيوضح إيه؟** with **Simulate chat timeout** on, then again with it off | First caption labelled **CHAT FALLBACK**, second **OFFLINE EXAMPLE**. Zero commands each time. |
| 6 | Click **Rehearse link loss**, wait for **Heartbeat lost** and **Stopped**, click **Reconnect** | Wheels stop about 1 s after the last heartbeat and stay stopped after reconnect. |
| 7 | Click **Rehearse link loss** again, then type **لا، قف** | Preview stops at once, before the watchdog. |

Check that `GET http://127.0.0.1:8008/api/status` shows `moving=false` with both speeds at zero after every step.

## Recovery guide

| Problem | What you see | Fix |
| --- | --- | --- |
| **Port 8008 is busy** | The demo fails to start, or the page is another program | Start on another port: `python -m pc.demo --open --port 8010`. To find the owner on Windows: `netstat -ano \| findstr :8008`. |
| **Standalone simulator port 8765 is busy** | `simulator.py` fails to start | `python pc/simulator/simulator.py --port 8766`, then `python -m pc.demo --open --simulator-port 8766`. QA check: `--base-url http://127.0.0.1:8766`. |
| **Local simulator unavailable** | The page reports the simulator as unavailable and hides its telemetry. Offline questions still work. | Start `python pc/simulator/simulator.py`. The same page recovers without a reload. If you only need the demo, drop `--simulator-port` and use the built-in preview. |
| **Backend (Ollama) timeout or down** | Reply is labelled **Chat fallback**. No command is sent. | Expected behaviour. Use the offline answer. To restore the model, check the tag with `ollama list` and relaunch with `--ollama-model TAG`. To rehearse the failure on purpose, add `--ollama-port 9`. |
| **Model tag not installed** | Chat falls back on every question | Run `ollama list`, use an installed tag, or omit `--ollama-model` for offline mode. |
| **Wheels keep "moving" after a stop** | `moving=true` in `/api/status` | Click **Stop** or type **قف**. If it persists, restart the demo and report it with the launch command and the `/api/status` output. |
| **`blackbox_check.py` exits with 2** | Setup problem (URL not loopback, or simulator unreachable) | Start the simulator first and use a `127.0.0.1` URL. Exit 1 means a check failed; exit 0 means all passed. |
| **`npm test` fails with `ERR_MODULE_NOT_FOUND`** | `ajv` is not installed | Run `npm ci` in `protocols/` once with internet. `node --test audit.test.mjs` works without it. |
| **`No module named pytest`** | Intent or speech-input tests will not start | `python -m pip install pytest`. These tests are optional for the demo. |

## Known issues

None approved yet. Record any issue the teammate hits in [qa-verification-record.md](qa-verification-record.md) and have the project lead approve it before listing it here.

## Handoff

Open one PR to `main` from `feat/59-offline-release-handoff`, include `Closes #59` and the commands and results from the verification record, and request lead review per [CONTRIBUTING.md](../../CONTRIBUTING.md).
