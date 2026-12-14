# Offline release guide

[Verified revision and runtime](release-manifest.md) · [QA evidence](qa-verification-record.md) · [Presenter notes](../software-demo/README.md) · [Engineer checklist](../../START-HERE.md)

Use a complete checkout or extracted archive and Python 3.11+. Run the [three required checks](release-manifest.md#required-checks) before presenting. Then start the built-in simulator from the project root.

```sh
python -m pc.demo --open
```

The page opens on [127.0.0.1:8008](http://127.0.0.1:8008/). On Windows, [Start-demo.cmd](../../Start-demo.cmd) checks the port and opens the same page. Keep the terminal running. For local speech, use the [Windows voice setup](../../pc/robot_voice/README.md). Press Ctrl+C to shut down.

## Typed demo walkthrough

Use the built-in preview. Open **Request path** after a reply to inspect the routing. The [scenario pack](../../pc/demo_scenarios/scenarios.json) contains the exact API expectations for independent cases.

| Step | Action | Expected observation |
| --- | --- | --- |
| 1 | Drag the robot, then choose **Reset view**. Send **حرك يدك**. | The arm waves and the drive stays stopped. |
| 2 | Send **ابتسم**. | A happy face appears. **Last command** reads **Smile** (`set_emotion`). |
| 3 | Send **ما تتحركش شمال**. | The reply asks for clarification. No command is sent. |
| 4 | Ask **المحاكي بيوضح إيه؟**. | A **Project Q&A** caption appears. **Smile** is still the last command. |
| 5 | In **Guided rehearsal**, enable **Simulate chat timeout**, close the panel and repeat the question. Turn the switch off and ask again. | **Chat fallback** appears, then **Project Q&A**. Neither reply sends a command. |
| 6 | Choose **Guided rehearsal** → **Rehearse link loss**. Wait for **Heartbeat lost**, then choose **Reconnect**. | Simulated speed briefly reaches 0.12 m/s and returns to zero after about one second. Reconnecting keeps the drive stopped. |
| 7 | Prepare **لا، قف** in the chat box before starting another link-loss cycle. Press Enter as soon as movement starts. Repeat using **Stop**. | Each explicit stop takes effect before the watchdog if submitted within the first second. Wait for heartbeat loss and reconnect after each cycle. |

During the link-loss test, [status JSON](http://127.0.0.1:8008/api/status) briefly shows `moving=true`. Check for `moving=false` and both speeds at zero after stopping. The last action alone cannot tell you whether the robot is moving.

## Recovery guide

| Symptom | Recovery |
| --- | --- |
| Port 8008 is busy | Start `python -m pc.demo --open --port 8010`. Use the new port for status checks. |
| Standalone simulator port is busy | In separate terminals run `python pc/simulator/simulator.py --port 8766` and `python -m pc.demo --open --simulator-port 8766`. |
| **Simulator unavailable** | Restart the standalone simulator on the selected port. The page hides telemetry, answers offline questions and recovers when valid status returns. To use the built-in simulator, restart the demo without `--simulator-port`. |
| **Invalid status** or a missing acknowledgement | Check that the selected port serves the v1 simulator. Wait for a valid status before repeating any command. |
| **Demo disconnected** | Restart `pc.demo` on the original port. The open page keeps polling. |
| **Chat fallback** on every question | Disable the rehearsal timeout. For optional Ollama, check `ollama list` and launch with `--ollama-model TAG` using an installed tag. Omit the flag to return to the offline examples. |
| A still image appears | The local poster keeps chat and status usable. Use a WebGL 2 browser with graphics acceleration for 3D interaction. |
| Speed remains nonzero after Stop | End the rehearsal, save the launch command and status output for diagnosis, then restart the simulator. |

For an independent recheck, record the commit, OS, Python version, observed outputs and one recovery case in the release review. Attach the [strict report](../../pc/qa/final_round/README.md) after checking it for local paths. Track any unresolved issue with its reproduction steps and approval link.
