# Robot Lab · Egyptian Arabic demo

From the repository root, start the rehearsal with Python 3.11 or later and a browser.

```powershell
python -m pc.demo --open
```

The demo opens at [127.0.0.1:8008](http://127.0.0.1:8008/). Keep the terminal open, or press Ctrl+C to stop. Use `--port 8010` if the default port is busy. The built-in preview and offline answers run without devices, internet or credentials.

## Rehearse in this order

| Say or do | Expected result |
| --- | --- |
| Type حرك إيدك and send it. Try ابتسم as well. | The simulated robot waves and smiles. The wheels stay still. |
| Type ما تتحركش شمال. | The demo asks for clarification and sends no command. |
| Ask the professor for a question in Egyptian Arabic. For example, إزاي نعرف إن الموتور هيستحمل وزن الروبوت؟ | A configured local model answers in a caption. Offline, the demo says what information it has. No simulator command is sent. |
| Turn on **Simulate chat timeout** and ask again. | The transcript shows **Chat fallback** and an Arabic caption. Turn the switch off for the next question. |
| Click **Rehearse link loss**, then **Stop** while the wheels are moving. | The preview moves briefly and stops on the explicit command. You can also type قف for the same stop path. The Stop button stays available during model replies. |
| Wait for **Heartbeat lost**, then click **Reconnect**. Click **Rehearse link loss** again and let it run. | The watchdog stops the wheels about one second after the last heartbeat. Reconnect after the stop. Both speeds stay at zero until another explicit rehearsal step. |

Run the automated offline rehearsal and the simulator fixture check from a clean checkout.

```powershell
python -m unittest discover -s pc/demo -p "test_*.py" -v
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

The preview ships with the demo. After the standalone simulator passes review, start it on loopback and run `python -m pc.demo --open --simulator-port 8765` to connect the browser demo to it. The demo accepts the simulator’s status, sends heartbeats every 250 ms, and uses its v1 command endpoint for wave, smile and STOP. The separate link-loss drive step is available in the built-in preview.

| Module | Integration |
| --- | --- |
| [v1 protocol PR #41](https://github.com/zoghby-ctrl/AI-Mobile-Robot/pull/41) and [simulator issue #21](https://github.com/zoghby-ctrl/AI-Mobile-Robot/issues/21) | The loopback adapter uses the merged protocol. The standalone simulator is still in review. |
| [Intent PR #40](https://github.com/zoghby-ctrl/AI-Mobile-Robot/pull/40) and [Q&A PR #39](https://github.com/zoghby-ctrl/AI-Mobile-Robot/pull/39) | The demo uses the merged `classify` and `reply` functions. |
| [Speech input PR #33](https://github.com/zoghby-ctrl/AI-Mobile-Robot/pull/33) and [speech output PR #38](https://github.com/zoghby-ctrl/AI-Mobile-Robot/pull/38) | The optional terminal rehearsal uses `transcribe_wav` and `synthesize_wav`. The browser also supports optional dictation and read-aloud. |
| [Dashboard PR #37](https://github.com/zoghby-ctrl/AI-Mobile-Robot/pull/37) and [offline QA PR #43](https://github.com/zoghby-ctrl/AI-Mobile-Robot/pull/43) | Both use the shared status contract. The dashboard and independent runner can check the standalone simulator. |
| [Drive control PR #42](https://github.com/zoghby-ctrl/AI-Mobile-Robot/pull/42), [expressions PR #35](https://github.com/zoghby-ctrl/AI-Mobile-Robot/pull/35), and [camera PR #36](https://github.com/zoghby-ctrl/AI-Mobile-Robot/pull/36) | The browser shows a visual preview. Use the module checks during hardware bring-up. |

On the assembled robot, check motor direction, STOP and link-loss timing, servo travel, OLED operation, the real camera feed, and microphone and speaker quality.

## Final offline rehearsal - Issue #57

Test date: 7 December 2026
Environment: Windows laptop, local browser and simulator.

### Manual rehearsal results

| Scenario | Observed result | Status |
| --- | --- | --- |
| Wave gesture | Gesture accepted and wheels remained stopped. | PASS |
| Clarification | Arabic clarification displayed without sending a command. | PASS |
| Project question | Egyptian Arabic offline answer displayed without movement. | PASS |
| Chat timeout | Chat fallback caption displayed without sending a command. | PASS |
| Manual STOP | Stop command accepted and wheel speed remained at zero. | PASS |
| Link loss | Watchdog stopped simulated wheel movement. | PASS |
| Recovery | Heartbeat restored and wheels remained stopped. | PASS |

### Automated test results

- Demo unit tests: 4/4 passed in 2.544 seconds.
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
- Simulator disconnection displayed as unavailable.
- Connection restored after restarting the simulator.
- Wheel speed remained at 0.00 m/s after recovery.

All recorded results are from laptop simulation,
not physical hardware.