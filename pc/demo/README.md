# Robot Lab · Egyptian Arabic demo

From the repository root, start the rehearsal with Python 3.11 or later and a browser.

```powershell
python -m pc.demo --open
```

The demo opens at [127.0.0.1:8008](http://127.0.0.1:8008/). Keep the terminal open, or press Ctrl+C to stop. Use `--port 8010` if the default port is busy. The built-in preview and typed offline answers need only Python's standard library. Leave dictation, read-aloud, USB and Ollama off for a fully offline browser rehearsal.

Try **لوّح بإيدك** to wave, **ابتسم** to smile or **المحاكي بيوضح إيه؟** to ask about the simulator. Watch the command and speed readouts. The robot moves only in the simulator. The optional USB link mirrors conversation states on the physical OLED.

## Rehearse in this order

Drag the [Blender assembly](../../mechanical/cad/Robot-assembly.blend) to orbit it. Use the view controls for zoom, rotation and reset. With the canvas focused, arrow keys orbit, + and − zoom, and Home resets the view. Expand the stage to present the robot and press Escape to return. Browsers without WebGL 2 show a still render. The model, poster and fonts are [bundled locally](../../tools/model/README.md).

Open **Guided rehearsal** for the walkthrough, timeout switch and link-loss action. Use **Show more** for the remaining Arabic prompts. After each reply, **Request path** explains how the message was handled. The [scenario pack](../demo_scenarios/README.md) records the exact inputs and expected simulator state. **Stop** stays available while a local model is replying.

Run the automated offline rehearsal and the simulator fixture check from a clean checkout.

```powershell
python -m unittest discover -s pc/demo -p "test_*.py" -v
python -m pc.demo_scenarios.validate
python pc/qa/blackbox_check.py --use-fixture
```

## Optional OLED over USB

1. Use a DevKit running [RobotController](../../firmware/Board-sketches/RobotController/RobotController.ino). Close Serial Monitor and the [laptop voice controller](../robot_voice/README.md) to release the serial port.
2. In a browser with Web Serial enabled, open **Settings**, click **Connect OLED via USB** and choose the DevKit port. The button stays hidden in browsers without Web Serial. The demo waits two seconds for the board to restart.
3. Send a question or use dictation. After connection the browser writes single ASCII bytes at 115200 baud. `I` means idle, `L` listening, `T` thinking and `S` speaking. A fast offline answer can finish before a thinking frame is visible. Only speech playback triggers `S`. The browser sends no microphone requests, servo commands, wheel commands or conversation text over USB.
4. Choose **Disconnect OLED** before switching applications. This requests idle and releases the port. After cable loss, reconnect explicitly.

Node.js 18 or newer runs the USB checks with a simulated port. No device or npm install is required.

```powershell
node --test pc/demo/face-link.test.mjs
```

## Optional voice and local model

With Ollama running and the selected tag already installed, launch:

```powershell
python -m pc.demo --open --ollama-model qwen3:4b-instruct-2507-q4_K_M
```

Use the tag from `ollama list`. To rehearse a real connection failure, add `--ollama-port 9` if that port is unused. The same question should show **Chat fallback**. Offline, an unfamiliar question may get an honest “I don’t know.” Ask اللي شايفينه محاكاة؟ for an offline answer about the build.

Browser dictation uses the laptop microphone and fills the text field for review before submission. The browser may send audio to its speech provider. Read-aloud prefers a local Egyptian Arabic voice. If only a remote voice is available, the checkbox warns that it sends reply text to the speech provider. Captions remain visible either way. For the robot microphone and local speech processing, use the [laptop voice controller](../robot_voice/README.md) separately.

To exercise the team’s WAV adapters, install the optional STT dependencies and run the synthetic fixture rehearsal once:

```powershell
python -m pip install -r pc/voice/stt/requirements.txt
python pc/voice/stt/scripts/make_fixtures.py
python -m pc.demo --wav-input pc/voice/stt/fixtures/generated/stop.wav --wav-output "$env:TEMP/robot-reply.wav"
```

Review the transcript before pressing Enter. You can also type a replacement. The terminal prints the reply as a caption. The optional output is a synthetic tone for checking the audio path. For a local Whisper transcript, follow the [STT setup](../voice/stt/README.md).

## Standalone simulator

Run these commands in separate terminals from the repository root. Either service can start first.

```powershell
python pc/simulator/simulator.py --port 8765
python -m pc.demo --open --simulator-port 8765
```

The demo sends heartbeats every 250 ms while the simulator responds. It uses the [v1 protocol](../../protocols/README.md) for wave, smile and STOP. Only the built-in preview offers **Rehearse link loss**.

| Browser status | What to do |
| --- | --- |
| Simulator unavailable | Start or restart the simulator on the selected port. The demo hides stale telemetry and still answers questions. |
| Invalid status | Check that the port serves the v1 simulator. A partial or inconsistent status hides the readouts until the next valid response. |
| Heartbeat lost | In the built-in rehearsal, click **Reconnect** after the watchdog expires. In standalone mode the demo retries the heartbeat automatically. |
| Demo disconnected | Restart `python -m pc.demo` with the original port options. The page keeps polling. |

The demo never retries a submitted command. If the acknowledgement is missing or malformed, check the next valid status before deciding whether to send another command. In standalone mode, restart the simulator while leaving the browser open. The page should regain a live heartbeat and show zero wheel speed.

## Team handoff

| Module | Integration |
| --- | --- |
| [v1 protocol PR #41](https://github.com/zoghby-ctrl/AI-Mobile-Robot/pull/41) and [simulator issue #21](https://github.com/zoghby-ctrl/AI-Mobile-Robot/issues/21) | The loopback adapter uses the merged protocol. |
| [Intent PR #40](https://github.com/zoghby-ctrl/AI-Mobile-Robot/pull/40) and [Q&A PR #39](https://github.com/zoghby-ctrl/AI-Mobile-Robot/pull/39) | The demo uses the merged `classify` and `reply` functions. |
| [Speech input PR #33](https://github.com/zoghby-ctrl/AI-Mobile-Robot/pull/33) and [speech output PR #38](https://github.com/zoghby-ctrl/AI-Mobile-Robot/pull/38) | The optional terminal rehearsal uses `transcribe_wav` and `synthesize_wav`. The browser also supports optional dictation and read-aloud. |
| [Dashboard PR #37](https://github.com/zoghby-ctrl/AI-Mobile-Robot/pull/37) and [offline QA PR #43](https://github.com/zoghby-ctrl/AI-Mobile-Robot/pull/43) | Both use the shared status contract. The dashboard and independent runner can check the standalone simulator. |
| [Drive control PR #42](https://github.com/zoghby-ctrl/AI-Mobile-Robot/pull/42), [expressions PR #35](https://github.com/zoghby-ctrl/AI-Mobile-Robot/pull/35), and [camera PR #36](https://github.com/zoghby-ctrl/AI-Mobile-Robot/pull/36) | The browser shows a visual preview. Use the module checks during hardware bring-up. |

Keep the wheel motors disconnected in this build. The simulator checks do not validate the physical face, camera, microphone or speaker.

## Archived offline rehearsal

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
