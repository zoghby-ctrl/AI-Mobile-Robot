# Robot Lab · Egyptian Arabic demo

From the repository root, start the rehearsal with Python 3.11 or later and a browser.

```powershell
python -m pc.demo --open
```

The demo opens at [127.0.0.1:8008](http://127.0.0.1:8008/). Keep the terminal open, or press Ctrl+C to stop. Use `--port 8010` if the default port is busy. The built-in preview and offline answers run without devices, internet or credentials.

## Rehearse in this order

Follow **Guided rehearsal** in the built-in preview. The [scenario pack](../demo_scenarios/README.md) records the exact Egyptian Arabic inputs and expected simulator state. The Stop button stays available while a local model is replying.

Run the automated offline rehearsal and the simulator fixture check from a clean checkout.

```powershell
python -m unittest discover -s pc/demo -p "test_*.py" -v
python -m pc.demo_scenarios.validate
python pc/qa/blackbox_check.py --use-fixture
```

## Optional voice and local model

With Ollama running and the selected tag already installed, launch:

```powershell
python -m pc.demo --open --ollama-model qwen3:4b-instruct-2507-q4_K_M
```

Use the tag from `ollama list`. To rehearse a real connection failure, add `--ollama-port 9` if that port is unused. The same question should show **Chat fallback**. Offline, an unfamiliar question may get an honest “I don’t know.” Ask اللي شايفينه محاكاة؟ for an offline answer about the build.

Browser dictation fills the text field for review before submission. It uses the browser’s Egyptian Arabic speech service, which may send audio to its provider. Read-aloud uses any Egyptian Arabic voice installed in the browser. The caption is always visible and the rehearsal works with typed input.

To exercise the team’s WAV adapters, install the optional STT dependencies and run the synthetic fixture rehearsal once:

```powershell
python -m pip install -r pc/voice/stt/requirements.txt
python pc/voice/stt/scripts/make_fixtures.py
python -m pc.demo --wav-input pc/voice/stt/fixtures/generated/stop.wav --wav-output "$env:TEMP/robot-reply.wav"
```

Review the transcript before pressing Enter. You can also type a replacement. The terminal prints the reply as a caption. The optional output is a synthetic tone for checking the audio path. For a local Whisper transcript, follow the [STT setup](../voice/stt/README.md).

## Team handoff

The preview ships with the demo. Start the standalone simulator on loopback and run `python -m pc.demo --open --simulator-port 8765` to connect the browser demo to it. The demo accepts the simulator’s status, sends heartbeats every 250 ms, and uses its v1 command endpoint for wave, smile and STOP. The separate link-loss drive step is available in the built-in preview.

| Module | Integration |
| --- | --- |
| [v1 protocol PR #41](https://github.com/zoghby-ctrl/AI-Mobile-Robot/pull/41) and [simulator issue #21](https://github.com/zoghby-ctrl/AI-Mobile-Robot/issues/21) | The loopback adapter uses the merged protocol. |
| [Intent PR #40](https://github.com/zoghby-ctrl/AI-Mobile-Robot/pull/40) and [Q&A PR #39](https://github.com/zoghby-ctrl/AI-Mobile-Robot/pull/39) | The demo uses the merged `classify` and `reply` functions. |
| [Speech input PR #33](https://github.com/zoghby-ctrl/AI-Mobile-Robot/pull/33) and [speech output PR #38](https://github.com/zoghby-ctrl/AI-Mobile-Robot/pull/38) | The optional terminal rehearsal uses `transcribe_wav` and `synthesize_wav`. The browser also supports optional dictation and read-aloud. |
| [Dashboard PR #37](https://github.com/zoghby-ctrl/AI-Mobile-Robot/pull/37) and [offline QA PR #43](https://github.com/zoghby-ctrl/AI-Mobile-Robot/pull/43) | Both use the shared status contract. The dashboard and independent runner can check the standalone simulator. |
| [Drive control PR #42](https://github.com/zoghby-ctrl/AI-Mobile-Robot/pull/42), [expressions PR #35](https://github.com/zoghby-ctrl/AI-Mobile-Robot/pull/35), and [camera PR #36](https://github.com/zoghby-ctrl/AI-Mobile-Robot/pull/36) | The browser shows a visual preview. Use the module checks during hardware bring-up. |

On the assembled robot, check motor direction, STOP and link-loss timing, servo travel, OLED operation, the real camera feed, and microphone and speaker quality.

## Final offline rehearsal

Rehearsal on 9 December 2026 using a local browser and laptop simulation.

### Manual rehearsal results

| Scenario | Observed result | Status |
| --- | --- | --- |
| Wave and smile | Both actions were accepted and the wheels stayed stopped. | PASS |
| Clarification | Arabic clarification displayed without sending a command. | PASS |
| Project questions | Egyptian Arabic captions explained the simulator and reported that the price was unconfirmed. No commands were sent. | PASS |
| Chat fallback and recovery | The same caption appeared first as Chat fallback, then as Offline example. No commands were sent. | PASS |
| Button and typed STOP | Each stopped simulated motion before the watchdog expired. | PASS |
| Link loss | Watchdog stopped simulated wheel movement. | PASS |
| Recovery | Heartbeat restored and wheels remained stopped. | PASS |

### Automated test results

- Demo unit tests passed (5/5).
- Egyptian Arabic scenario fixtures passed (8/8).
- Blackbox fixture checks: 6/6 passed.

### Standalone simulator rehearsal

Start the simulator in the first terminal:

    python pc/simulator/simulator.py

Start the browser demo in a second terminal:

    python -m pc.demo --open --simulator-port 8765

Observed results:

- Team simulator loopback connection established.
- Wave gesture accepted.
- STOP command accepted.
- The browser reported the simulator as unavailable, hid its telemetry, and continued answering offline questions.
- The same browser page recovered after the simulator restarted. It accepted a new wave and the wheels stayed at 0.00 m/s.
