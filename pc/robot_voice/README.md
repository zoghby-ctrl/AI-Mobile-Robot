# Talk to the ECU robot

The laptop transcribes five seconds from the DevKit microphone with Whisper, asks a local Ollama model, then plays an Arabic Piper voice through the Windows default audio device. The controller handles capture and the OLED. Model text never becomes a motion command.

## Try the offline fact card

From the **repository root**, use Python 3.11+ for captions and tests. This path needs no third-party packages, network, serial device or audio hardware.

```powershell
python -m pc.robot_voice --text-only --facts
```

Ask `المحاكي بيوضح إيه؟` or `what does the simulator demonstrate`. Expect an Arabic reply labeled `Offline fact card`. Type `/quit` to exit.

## Set up spoken replies on Windows

1. Extract the complete handoff or clone the repository. Install 64-bit Python 3.12 with the `py` launcher. Install and start Ollama. Connect to the internet for setup.
2. Double-click [Setup-once.cmd](Setup-once.cmd) in this folder. It creates a private virtual environment, installs the [tested packages](voice-requirements.txt), downloads Whisper base and Piper Kareem, and asks Ollama to pull `qwen3:4b-instruct-2507-q4_K_M`. Allow several GB for packages and models.
3. Select the intended speaker as the Windows default playback device. Test the keyboard and speaker first using the commands below. The ar-JO voice may pronounce Egyptian words differently.
4. Flash [RobotController](../../firmware/Board-sketches/RobotController/RobotController.ino), connect the DevKit by USB and close Serial Monitor and the browser's serial connection. Double-click [Talk-to-robot.cmd](Talk-to-robot.cmd). If several ports are present, select the DevKit explicitly. Press Enter at the prompt and speak after `Speak now`. Wait for playback before asking again.

Run these examples in PowerShell from the repository root.

| Test | Command | Expected result |
| --- | --- | --- |
| Keyboard and speaker | `.\pc\robot_voice\Talk-to-robot.cmd --typed --facts` | Piper reads the fact card without using Ollama. |
| Local chat | `.\pc\robot_voice\Talk-to-robot.cmd --typed` | The answer is labeled `Ollama` if the local model responds. |
| USB microphone and OLED | `.\pc\robot_voice\Talk-to-robot.cmd --port COM5` | Replace COM5 with the DevKit port. The eyes listen, think, speak and return to idle. |
| Alternative local model | `.\pc\robot_voice\Talk-to-robot.cmd --model TAG` | Replace TAG with an installed local chat model. |

With `--typed` or `--text-only`, the app opens a serial port only if you supply `--port`. The default chat endpoint is `127.0.0.1:11434`. A failed or empty reply switches to the project fact card. Use `--facts` to skip all model requests.

## Storage and recovery

The launchers use `%LOCALAPPDATA%\ECU-Robot-Voice`. To reuse a trusted existing installation or choose a different drive, set `$env:ECU_VOICE_HOME = 'D:\ECU-Robot-Voice'` before running both launchers in the same PowerShell session. Replace the example path with your directory containing `venv`, `piper` and `whisper`. Ollama manages its own model directory separately.

```powershell
py -3.12 -m pc.robot_voice.prepare_voice --check
python -m unittest discover -s pc/robot_voice -v
```

The first command checks seven speech files against the size and SHA-256 values in [prepare_voice.py](prepare_voice.py) without downloading. Run setup again after an interrupted download. It skips verified speech files and only replaces files after successful verification. If verification keeps failing, check disk space and whether the upstream files changed before revising any hashes. If only the Ollama pull failed, the keyboard and speaker test with `--facts` still works.

The DevKit sends `ECU_AUDIO_MULAW_8000 40000` after the laptop writes `B` at 115200 baud, followed by 40,000 binary G.711 μ-law samples and `ECU_AUDIO_OK`. The app rejects incomplete frames and microphone faults. Check the selected port and firmware for a missing handshake. Check the microphone connection for `MIC_UNAVAILABLE` or `ECU_AUDIO_FAULT`. A serial disconnect may require reconnecting and restarting the app.

## Privacy and optional cloud replies

The app processes audio in memory and prints the transcript and answer in the terminal. Keep the terminal private. It keeps up to three prior question and answer pairs for context.

To opt into cloud replies, set `ROBOT_CLOUD_MODEL` to a Responses API model available to your account and add `--cloud`. The app reads `OPENAI_API_KEY` only in this mode, or asks for the key in a hidden prompt. Press Enter at the prompt for local-only replies. Never put a key in a command, repository or handoff archive.

Cloud mode sends the current **text** and up to three prior turns to OpenAI with `store=false`. Audio processing stays local. Charges may apply. If cloud replies fail, the app tries local Ollama and finally the fact card.
