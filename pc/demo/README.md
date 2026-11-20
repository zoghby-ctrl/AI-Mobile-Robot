# Interactive Mobile Robot · software rehearsal

Run from the repository root with Python 3.11 or later.

```powershell
python -m pc.demo --open
```

The demo opens at [127.0.0.1:8008](http://127.0.0.1:8008/). Keep the terminal open while you rehearse. Press Ctrl+C to stop the server. Use `--port 8010` if the default port is busy. The default mode needs only Python and a browser.

## One minute rehearsal

| Show | What you should see |
| --- | --- |
| Send `لوّح بإيدك` or `ابتسم` | The robot waves or changes its expression. The screen shows the accepted command. |
| Ask `ليه بتستخدم اللابتوب؟` then try a question of your own | The offline mode uses project facts and admits when it lacks an answer. A question never sends a robot command. |
| Enable **Simulate chat timeout** and ask a question | An Egyptian Arabic fallback appears. Heartbeat monitoring continues. Turn the switch off to continue normally. |
| Click **Rehearse link loss** | Simulated wheel speed goes to 0.12 m/s, then drops to zero about one second after the last heartbeat. |
| Click **Reconnect** | Heartbeats return and the wheels stay stopped. The **Stop** button also cancels simulated drive immediately, even if the heartbeat is paused. |

**What to say:** “The laptop turns a short command into an approved robot action. Questions go to a separate chat path. The controller in this demo is simulated. If the connection goes quiet, the simulated controller stops the wheels on its own.”

## Optional local Q&A

With Ollama running locally and a model already installed, restart the demo with:

```powershell
python -m pc.demo --open --ollama-model qwen3:4b
```

Use the actual model name from your machine. The browser labels local model replies and reports their response time. If the model is unavailable, times out, or fails a basic Arabic response check, the demo displays a fallback. Dialect quality varies by model. The model never receives a command execution tool. Audio stays in the speech module work until the adapters are ready.

## Team integration

The default session uses temporary implementations inside this folder so the team can rehearse before the production modules merge. The in-memory robot follows the current draft from [protocol #20](https://github.com/zoghby-ctrl/AI-Mobile-Robot/issues/20). With [simulator #21](https://github.com/zoghby-ctrl/AI-Mobile-Robot/issues/21) running on loopback port 8765, try `python -m pc.demo --open --simulator-port 8765`. The adapter checks for simulation status at startup. Review the draft contract against the merged simulator when it lands.

| Work to connect later | Current starting point |
| --- | --- |
| Egyptian Arabic intent matching | [#24](https://github.com/zoghby-ctrl/AI-Mobile-Robot/issues/24) |
| Chat backend and offline replies | [#25](https://github.com/zoghby-ctrl/AI-Mobile-Robot/issues/25) |
| Speech input and output | [#26](https://github.com/zoghby-ctrl/AI-Mobile-Robot/issues/26) ([PR #33](https://github.com/zoghby-ctrl/AI-Mobile-Robot/pull/33)), [#27](https://github.com/zoghby-ctrl/AI-Mobile-Robot/issues/27) |
| Operator dashboard | [#29](https://github.com/zoghby-ctrl/AI-Mobile-Robot/issues/29) |

The browser preview depicts the planned face, arms and chassis. The physical build still needs tests for motor direction and stop timing, servo travel, OLED wiring and refresh rate, and microphone and speaker quality.
