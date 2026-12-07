# Egyptian Arabic rehearsal scenarios

From the repository root, run the eight cases with Python 3.11 or newer.

```sh
python -m pc.demo_scenarios.validate
```

The command loads [scenarios.json](scenarios.json), checks every step against the built-in laptop demo, and prints the case IDs that passed. It uses Python's standard library, an in-memory preview and the offline chat adapter. No server, model, audio device or robot is required. Pass a JSON file as the final argument to check a different set of cases.

| Case | What the presenter should see |
| --- | --- |
| `wave` | The preview waves and the wheels stay stopped. |
| `smile` | The face becomes happy and the wheels stay stopped. |
| `explicit-stop` | Start the link-loss rehearsal, then type **لا، قف**. The preview stops immediately, with one STOP command on the typed step. |
| `negated-motion` | **ما تتحركش شمال** asks for clarification and sends zero commands. |
| `project-question` | **المحاكي بيوضح إيه؟** receives the Egyptian Arabic offline example caption. |
| `unknown-question` | A question about the price receives the unconfirmed-information caption. |
| `chat-timeout-recovery` | Enable the simulated chat timeout for the question, then ask again with it disabled. The same caption appears first as **CHAT FALLBACK**, then as **OFFLINE EXAMPLE**. Both steps send zero commands. |
| `link-loss-recovery` | The preview moves briefly, stops when the heartbeat expires, and stays stopped after reconnect. Only the first step sends a command. |

## Load and use the fixtures

The UTF-8 JSON file contains an array of cases. Each has a unique `id` and ordered `steps`. Each case starts with a fresh preview, a healthy heartbeat, idle emotion and stationary wheels. Steps within one case share state.

```python
from pc.demo_scenarios.validate import load_scenarios

cases = load_scenarios()
wave = next(case for case in cases if case["id"] == "wave")
print(wave["steps"][0]["expected"]["commands"])  # [{'action': 'gesture', 'gesture': 'wave'}]
```

A consumer that only needs data can read the file with any UTF-8 JSON reader. To replay it against the browser demo, use these inputs.

| Step input | Demo operation |
| --- | --- |
| `{"text": "ابتسم"}` | Submit the text through `POST /api/ask`. |
| `{"text": "المحاكي بيوضح إيه؟", "simulate_timeout": true}` | Submit with **Simulate chat timeout** enabled. |
| `{"trigger": "link-loss"}` | Click **Rehearse link loss** (`POST /api/link-loss`). |
| `{"trigger": "watchdog-elapsed"}` | Wait for **Heartbeat lost** and sample `GET /api/status`. The offline validator advances its clock by 1.1 seconds. |
| `{"trigger": "reconnect"}` | Click **Reconnect** (`POST /api/reconnect`). |

Compare `expected.response` with the demo response after omitting `trace` and `latency_ms`. For typed text, `kind` identifies the route and `text` is the visible caption. Control buttons return a receipt. The watchdog observation has an empty response. Compare the listed `expected.status` fields after each step.

`expected.command_count` counts calls to the robot command endpoint during that step. Heartbeats, reconnects and status reads contribute zero. `expected.commands` lists the ordered v1 actions and their arguments, omitting envelope metadata. In particular, the STOP step has one command even though the robot's sequence counter does not advance.

To check diagnostics, copy the JSON file and change the wave step's `command_count` from 1 to 0. Run `python -m pc.demo_scenarios.validate path/to/copy.json`. It exits with status 1 and identifies `wave.steps[0].expected.command_count`.
