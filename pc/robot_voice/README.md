# Talk to ARC

Use [ARC-TA.cmd](../../scripts/windows/ARC-TA.cmd) for the [battery-free presentation](../../docs/hardware/SHOWCASE.md). The laptop provides the microphone and speakers. [Start-TA-Demo.cmd](../../scripts/windows/Start-TA-Demo.cmd) requires the earlier [RD6 build](../../docs/hardware/ROBOT-USB.md).

For hands-free USB turns, follow the [assembly guide](../../docs/hardware/README.md) and run [Start-Robot-USB.cmd](../../scripts/windows/Start-Robot-USB.cmd) with the DevKit port. The laptop requests five seconds per turn and pauses during playback. Ctrl+C or three empty captures end the session.

For the **web demo**, use [Start-demo.cmd](../../Start-demo.cmd) after setup. Under **Presentation**, choose **قدم المشروع** or **Present the project**. Use **Start talking** for automatic turn-taking in either language, or tap the small microphone to review a single transcript. On the laptop, the browser uses local Whisper, Kokoro Heart and optional [KemeTone replies](../demo/site/README.md). **End chat** releases the microphone. The 3D preview responds to explicit action commands. See the [demo controls](../demo/README.md).

For the **USB voice app**, the laptop transcribes five seconds from the DevKit microphone with Whisper, looks up a reviewed project answer, then speaks through the Windows default audio device. English uses [Kokoro](https://github.com/thewh1teagle/kokoro-onnx) with the American Heart voice on CPU. Microsoft Zira is the backup. Prepared Arabic replies use KemeTone when installed. Other Arabic replies use Microsoft Hoda (Egypt). Both voices run locally. The controller handles capture and the OLED. Model text never becomes a motion command.

## Try the offline fact card

From the **repository root**, use Python 3.11+ for captions and tests. This path needs no third-party packages, network, serial device or audio hardware.

```powershell
python -m pc.robot_voice --text-only --facts
```

Ask `المحاكي بيوضح إيه؟` or `what does the simulator demonstrate`. Expect a reply in the same language labeled `Offline fact card`. Type `/quit` to exit.

## Set up spoken replies on Windows

1. Extract the complete handoff or clone the repository. Install 64-bit Python 3.12 with the `py` launcher. Connect to the internet for setup.
2. Double-click [Setup-once.cmd](Setup-once.cmd) in this folder. It creates a private virtual environment, installs the [tested packages](voice-requirements.txt), downloads Whisper base, MiniLM and Kokoro, and prepares the spoken replies.
3. Select the intended speaker as the Windows default playback device. Test the keyboard and speaker first using the commands below. Install the Windows English (United States) and Arabic (Egypt) speech voices. If the selected voice is unavailable, the caption stays on screen.
4. Flash [RobotDirect](../../firmware/Board-sketches/RobotDirect/RobotDirect.ino), connect the DevKit by USB and close Serial Monitor and the browser's serial connection. Double-click [Talk-to-robot.cmd](Talk-to-robot.cmd). If several ports are present, select the DevKit explicitly. Press Enter at the prompt and speak after `Speak now`. Wait for playback before asking again.

Run these examples in PowerShell from the repository root.

| Test | Command | Expected result |
| --- | --- | --- |
| Keyboard and speaker | `.\pc\robot_voice\Talk-to-robot.cmd --typed --facts` | The local voice reads the fact card. |
| Offline project Q&A | `.\pc\robot_voice\Talk-to-robot.cmd --typed` | Type a question. The caption shows the source file when matched. |
| USB microphone and OLED | `.\pc\robot_voice\Talk-to-robot.cmd --port COM5` | Replace COM5 with the DevKit port. The eyes listen, think, speak and return to idle. |
| Alternative local model | `.\pc\robot_voice\Talk-to-robot.cmd --model TAG` | Replace TAG with an installed local chat model. |

## Present without Wi-Fi

Run `Talk-to-robot.cmd --typed`. Wait for Ready, then type a question or choose 1–8. Ask one question at a time and include the topic each time. Use `--text-only` for silent rehearsal. The default mode requires no server, credentials or internet connection.

The team wrote and tested project answers and example questions. Whisper, MiniLM and Kokoro use pretrained weights. Updating the prompts or rebuilding the voice cache does not train a new model.

The [local MiniLM encoder](https://huggingface.co/Xenova/all-MiniLM-L6-v2) compares English questions to examples in [the project answers](knowledge.py). The robot selects a fixed answer, asks for clarification or says it cannot verify the answer. Egyptian Arabic uses a smaller set of topic phrases. A correct transcript can still match the wrong topic. The source shown is relative to the repository root.

If the encoder cannot load, exact English examples, menu numbers and Arabic phrases remain available. After editing the answers, run `python -m pc.robot_voice.cache_answers` with the voice environment active. Run `python -m pc.robot_voice.benchmark` to check offline answers and time retrieval through WAV loading. This excludes microphone capture, transcription and speaker playback.

For optional open chat, install Ollama, pull `qwen3:4b-instruct-2507-q4_K_M` before leaving for campus and pass `--ollama` or `--model TAG`. Open chat can invent details and is separate from the presentation mode.

Whisper detects the language of each microphone clip. For short questions, use `--mic-language en` or `--mic-language ar` to lock recognition to one language. If the transcript is wrong, repeat the question or use `--typed`. Type Arabic in Arabic script.

If loading Ollama on the GPU fails, set `$env:ECU_VOICE_CPU = '1'` before launching. This requests CPU inference with a 2,048-token context for this app.

With `--typed` or `--text-only`, the app opens a serial port only if you supply `--port`. The optional Ollama endpoint is `127.0.0.1:11434`. A failed or empty reply switches to the project fact card. Use `--facts` to skip all model requests.

## Storage and recovery

The launchers use `%LOCALAPPDATA%\ECU-Robot-Voice`. To reuse a trusted existing installation or choose a different drive, set `$env:ECU_VOICE_HOME = 'D:\ECU-Robot-Voice'` before running both launchers in the same PowerShell session. Replace the example path with your directory containing `venv`, `minilm`, `presentation`, `kokoro` and `whisper`. Ollama manages its own model directory separately.

```powershell
py -3.12 -m pc.robot_voice.prepare_voice --check
python -m unittest discover -s pc/robot_voice -v
```

The first command checks four Whisper files, two MiniLM files and two Kokoro files against the size and SHA-256 values in [prepare_voice.py](prepare_voice.py) without downloading. Run setup again after an interrupted download. It skips verified files and only replaces files after successful verification.

The DevKit sends `ECU_AUDIO_MULAW_8000 40000` after the laptop writes `B` at 115200 baud, followed by 40,000 binary G.711 μ-law samples and `ECU_AUDIO_OK`. The app rejects incomplete frames and microphone faults. Check the selected port and firmware for a missing handshake. Check the microphone connection for `MIC_UNAVAILABLE` or `ECU_AUDIO_FAULT`. A serial disconnect may require reconnecting and restarting the app.

## Privacy and optional cloud replies

The app processes audio in memory and prints the transcript and answer in the terminal. Keep the terminal private. Only open chat uses up to three prior question and answer pairs for context.

To opt into cloud replies, set `ROBOT_CLOUD_MODEL` to a Responses API model available to your account and add `--cloud`. The app reads `OPENAI_API_KEY` only in this mode, or asks for the key in a hidden prompt. Press Enter at the prompt for local-only replies. Never put a key in a command, repository or handoff archive.

Cloud mode sends the current **text** and up to three prior turns to OpenAI with `store=false`. Audio processing stays local. Charges may apply. If cloud replies fail, the app tries local Ollama and finally the fact card.
