# Robot Lab · Egyptian Arabic demo

Run from the repository root with Python 3.11 or later.

```powershell
python -m pc.demo --open
```

The demo opens at [127.0.0.1:8008](http://127.0.0.1:8008/). Keep the terminal open while you rehearse. Press Ctrl+C to stop the server. Use `--port 8010` if the default port is busy. Python and a browser are enough to run the simulator and the offline replies.

## What we'll show

| Say or do | What the audience sees |
| --- | --- |
| Use the mic and say `حرك إيدك`. Review the transcript and send it. | The simulated robot moves its arm. You can type the same phrase if the mic is unavailable. |
| Say or type `اتحرك`. | The simulated wheels move briefly and then stop. The movement comes from a fixed command with a short expiry. |
| Ask `لو هنعرض الروبوت في مكان ضيق، نبدأ بإيه وليه؟`. Then ask `طب ولو الواي فاي فصل؟`. | With the local model ready, the robot answers the questions in text. The screen shows the reply source so the audience can tell when the model answered and when an offline reply was used. |
| Run the connection-loss rehearsal and reconnect. | The simulated wheels stop about a second after the last heartbeat. Reconnecting keeps the wheels stopped. |

**What to say:** «هنتكلم مع الروبوت بالمصري. لو قلت له اتحرك، المحاكي ينفّذ حركة قصيرة. لو سألته ليه أو إزاي، الموديل يرد بالكلام. ولو إشارة المتابعة وقفت، المحاكي بيوقف العجل حتى لو الموديل لسه بيجهّز الرد.»

## Voice and local AI

Try the mic and reply playback in the browser before presenting. Dictation uses the browser’s speech recognition in Egyptian Arabic (`ar-EG`). It needs permission, and some browsers send the audio to their recognition service. Read-aloud depends on having an Egyptian Arabic voice available. Visitors can type if speech is unavailable.

With Ollama running on the same laptop and a model already installed, start the demo with:

```powershell
python -m pc.demo --open --ollama-model qwen3:4b-instruct-2507-q4_K_M
```

Use the actual tag from `ollama list` and add `--ollama-port` if your local server uses a different port. The tested Qwen tag answered an open question and a follow-up in about two seconds each after warming up. Dialect quality varied. Before presenting, check that the interface shows a local model reply and ask a fresh question. Model replies are separate from the small set of approved motion inputs. If the model is unavailable, times out, or fails a basic response check, the interface labels the fallback. The browser speech features are separate from the robot’s speech hardware in #26 and #27.

## Where to run it

Run the full demo on the team laptop for the presentation. The browser connects to the Python server on the same laptop, and Python calls local Ollama for open-ended questions. Each teammate can clone the private repo and run their own copy. Rehearse on the actual presentation laptop, including its microphone and speakers.

GitHub stores and reviews the code. [GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages) can later host a separate project overview, screenshots, and a recording. Pages serves static files, so the Python API and local model stay on the laptop for the live demo.

## Team integration

The default session uses temporary implementations inside this folder so the team can rehearse before the production modules merge. The in-memory robot follows the current draft from [protocol #20](https://github.com/zoghby-ctrl/AI-Mobile-Robot/issues/20). With [simulator #21](https://github.com/zoghby-ctrl/AI-Mobile-Robot/issues/21) running on loopback port 8765, try `python -m pc.demo --open --simulator-port 8765`. The adapter checks for simulation status at startup. Review the draft contract against the merged simulator when it lands.

| Work to connect later | Current starting point |
| --- | --- |
| Egyptian Arabic intent matching | [#24](https://github.com/zoghby-ctrl/AI-Mobile-Robot/issues/24) |
| Chat backend and offline replies | [#25](https://github.com/zoghby-ctrl/AI-Mobile-Robot/issues/25) |
| Speech input and output | [#26](https://github.com/zoghby-ctrl/AI-Mobile-Robot/issues/26) ([PR #33](https://github.com/zoghby-ctrl/AI-Mobile-Robot/pull/33)), [#27](https://github.com/zoghby-ctrl/AI-Mobile-Robot/issues/27) |
| Operator dashboard | [#29](https://github.com/zoghby-ctrl/AI-Mobile-Robot/issues/29) |

The browser preview depicts the planned face, arms and chassis. The physical build still needs tests for motor direction and stop timing, servo travel, OLED wiring and refresh rate, and microphone and speaker quality.
