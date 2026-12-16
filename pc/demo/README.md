# Robot Lab · Egyptian Arabic and English demo

[Open the public demo](https://ecu-robot-lab.zoghby2007.workers.dev/) or [read how the hosted version works](site/README.md). The public microphone sends short clips to Cloudflare for transcription after you approve it. The local voice setup below uses Whisper on the laptop.

From the repository root, start the rehearsal with Python 3.11 or later and a browser.

```powershell
python -m pc.demo --open
```

The demo opens at [127.0.0.1:8008](http://127.0.0.1:8008/). Keep the terminal open, or press Ctrl+C to stop. Use `--port 8010` if the default port is busy. The built-in preview and typed offline answers need only Python's standard library. For local speech on Windows, follow the [voice setup](../robot_voice/README.md), then run [Start-demo.cmd](../../Start-demo.cmd).

Choose **Start talking** for hands-free conversation. Allow microphone access, say **حرك يدك**, pause, then wait for **Listening** before asking “What does the camera do?” The microphone pauses during each reply. Each turn lasts up to eight seconds. **End chat**, **Stop**, hiding the tab or 60 seconds of silence releases the microphone. You can tap a prompt while the robot is listening.

For the prompt labels or single recording mode, choose **AR** or **EN**. Each of the three tabs has eight prompts in both languages. The simulator keeps its dedicated **Stop** button available throughout.

- **Actions** controls two gestures and six expressions. Try **حرك يدك** (Move your hand), **سلم علينا** (Say hello), **ابتسم** (Smile), **فكر** (Think), **استغرب** (Look confused), **انتبه** (Be alert), **ازعل** (Look sad) and **ارجع لطبيعتك** (Reset your face). A typed **قف** or **Stop** also works. These controls never drive physical wheels.
- **Presentation** starts with **قدم المشروع** or **Present the project**. Follow with **فين الذكاء الاصطناعي؟** or **Where is the AI?** The laptop runs pretrained models and uses examples and answers written by the team. The project does not retrain the models.
- **Project** covers the simulator, physical motion, electronics and design. The 37-piece kit uses 27 black, five white and five orange pieces from 22 designs. The original 55-piece quote covered extra copies. **Camera** explains the ESP32-CAM and locates it on the model. The **Lens** control opens the same view without using your webcam.

## Inspect the hardware

Choose **Parts** to fade the shell. Select a component and choose **Locate** for its installed position or **Close-up** for an isolated view. Drag to orbit, use Page Up and Page Down to switch parts, or choose **Play tour**. The last view separates the assembly. Choose **AR** or **EN** for captions. The single-file edition also plays recorded tour narration.

The CAD body comes from the same square-grille assembly. The battery, boards and cable routes are a placement study. Confirm the physical fit on the bench. See [model notes](../../tools/model/README.md).

### Build the portable file

Start with the [prepared website voices](site/README.md) and Node.js. Choose an output directory with room for the audio clips. Run the Arabic step with the existing KemeTone interpreter and English with the Kokoro interpreter. The last step reads the prepared replies from the hosted build. The optional FFmpeg executable compresses the audio. Omit its flag to preserve WAV.

~~~powershell
$clips = Join-Path $env:ECU_VOICE_HOME "prototype-build"
& "$env:ECU_VOICE_HOME\kemetone\.venv\Scripts\python.exe" -m pc.demo.site.render_tour $clips ar
& "$env:ECU_VOICE_HOME\venv\Scripts\python.exe" -m pc.demo.site.render_tour $clips en
python -m pc.demo.site.portable "$clips\ECU Robot Lab.html" $clips --ffmpeg "$clips\ffmpeg.exe"
node --test pc/demo/hardware.test.mjs
~~~

Remove an obsolete generated clip from the cache before regenerating it after a script change. Open the single HTML file in a WebGL 2 browser. It has no server dependency, microphone access or USB control.

## Rehearse in this order

Drag the [Blender assembly](../../mechanical/cad/Robot-assembly.blend) to orbit it. Use the view controls for zoom, rotation and reset. With the canvas focused, arrow keys orbit, + and − zoom, and Home resets the view. Expand the stage to present the robot and press Escape to return. Browsers without WebGL 2 show a still render. The model, poster and fonts are [bundled locally](../../tools/model/README.md).

Open **Guided rehearsal** for the walkthrough, timeout switch and link-loss action. After each reply, **Request path** explains how the message was handled. The [scenario pack](../demo_scenarios/README.md) records the exact inputs and expected simulator state. **Stop** stays available while a local model is replying.

Run the automated offline rehearsal and the simulator fixture check from a clean checkout.

```powershell
python -m unittest discover -s pc/demo -p "test_*.py" -v
python -m pc.demo_scenarios.validate
python pc/qa/blackbox_check.py --use-fixture
```

## Optional OLED over USB

1. Use a DevKit running [RobotDirect](../../firmware/Board-sketches/RobotDirect/RobotDirect.ino). Close Serial Monitor and the [laptop voice controller](../robot_voice/README.md) to release the serial port.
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

The Windows launcher looks for the voice environment under `ECU_VOICE_HOME`, a local path in `build/voice-home.txt`, or `%LOCALAPPDATA%\ECU-Robot-Voice`, in that order. Use a trusted installation. The small microphone button captures up to five seconds from the browser microphone. Tap it again to finish early. Whisper runs on the laptop and puts the transcript in the text field. Check short Arabic phrases carefully before pressing **Send**. Audio input stays in memory. Only submitted text can trigger a simulator action.

With local voice installed, the first submitted prompt plays its reply. English uses Kokoro Heart. [KemeTone](site/README.md) speaks prepared Egyptian Arabic replies when installed. Microsoft Hoda is the fallback. Use **Voice on** to mute automatic playback or click the speaker by any reply to replay or stop it. **Stop** also cancels recording and playback. When Whisper is absent, browser dictation is optional and asks for consent before using a speech provider. Captions and typed input work without speech software.

The [USB voice controller](../robot_voice/README.md) is a separate tool for the DevKit microphone. Disconnect the OLED in the browser before using that application.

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
| Chat fallback and recovery | The same caption appeared first as Chat fallback, then as Project Q&A. No commands were sent. | PASS |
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
