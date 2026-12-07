# Dashboard and integration

Show robot state, camera FPS, model latency, Wi-Fi delay, wheel speeds, battery voltage/current, task progress, and safety events. The dashboard should make the computer-architecture tradeoffs visible during the demo.

## Status view (issue #29)

A read-only page showing the simulated robot's status. Python standard library
only, no install step and no new dependencies (so no requirements file).
The dashboard never sends commands: it only reads `GET /status`, and its own
server answers 405 to any POST/PUT/PATCH/DELETE.

Fields shown: connection, heartbeat, stopped/moving, linear speed, angular
speed, last action, last seq, face emotion. Camera FPS, model latency, Wi-Fi
delay, battery and similar real-hardware readings are not part of this status
API yet and are not shown or invented here.

## Run (from the repo root)

**Sample mode (default, no simulator needed).** All values are mock data and the
page shows a "SAMPLE DATA" banner the whole time.

    python pc/dashboard/dashboard_server.py --mode sample

**Live mode.** Polls `GET <simulator-url>/status` (default `http://127.0.0.1:8765`).

    python pc/dashboard/dashboard_server.py --mode live
    python pc/dashboard/dashboard_server.py --mode live --simulator-url http://127.0.0.1:9000

Then open http://127.0.0.1:8766 (change with `--port`). The server binds to
127.0.0.1 only.

## Failure behaviour

| Situation | Dashboard shows |
|---|---|
| Simulator unreachable or timed out (1 s) | "Disconnected" with a reason, immediately; all values `unavailable` |
| Non-200, non-JSON or wrong-shape response | "Invalid response" with the reason; values `unavailable` |
| Dashboard server itself unreachable | "Disconnected" on the next failed request; no stale values kept |
| `simulated: true` in `/status` | "SIMULATED robot" banner |

## What changes during wave, move and lost heartbeat

The sample frames (cycling every 3 s) demonstrate these; in live mode the
values come from the simulator's `/status`:

- **move / turn**: `moving` true, `linear_mps` / `angular_rps` non-zero, `last_action` and `last_seq` update.
- **wave**: `last_action` shows the gesture; speeds stay zero.
- **lost heartbeat**: `heartbeat_ok` false, `moving` false, both speeds 0.0 (per the issue's contract).
- **link loss / recovery**: the connection-loss frame clears current values; the following recovery frame supplies a fresh status snapshot.

## Transition history (issue #54)

The Recent transitions list is derived from successive envelopes returned by the existing `/api/status` dashboard view (which reads only the simulator's `GET /status`). It records connection changes, moving/stopped changes, and non-null action changes. Identical consecutive snapshots do not add entries. The server retains at most 50 entries; previous entries remain visible as history while current status values are unavailable during disconnection. If the status source includes an optional string `stop_reason`, it is shown with the stopped event and in the current status table.

### Try it locally

Sample mode: run the sample command above, open the page and leave it open for
about 25 seconds. The history is recorded only while the page (or another
client) is polling.

Live mode: start these in two terminals from the repo root, then open the page.

    python pc/simulator/simulator.py
    python pc/dashboard/dashboard_server.py --mode live

In a third terminal, run the simulator-side script below with `python`. It moves
for about 2 seconds and then waves. Stop and restart the simulator to see link
loss and recovery.

```python
import json, time, urllib.request as u

def post(path, body):
    u.urlopen(u.Request("http://127.0.0.1:8765" + path, json.dumps(body).encode()))

def command(seq, action, **args):
    post("/command", {"version": 1, "seq": seq, "action": action,
                      "timestamp_ms": int(time.time() * 1000), "expires_ms": 2000, **args})

seq = json.load(u.urlopen("http://127.0.0.1:8765/status"))["last_seq"] or 0
post("/heartbeat", {})
command(seq + 1, "move", linear_mps=0.2)
for _ in range(10):
    time.sleep(0.2)
    post("/heartbeat", {})
command(seq + 2, "gesture", gesture="wave")
```

Changes shorter than the 1 second poll interval can be missed.

## Tests

    python -m unittest discover -s pc/dashboard/tests -v

## Layout

    dashboard_server.py        server, validation, sample and live sources
    index.html                 page (HTML, CSS, JS in one file, no external assets)
    fixtures/                  sample_status.json (mock frames)
    tests/                     unittest suite (uses a fake simulator on localhost)

## Assumptions to confirm during integration

- The dashboard server proxies `/status` so the browser needs no CORS support from the simulator.
- `last_action` values are shown as the simulator sends them; the sample uses `move`, `turn`, `gesture`.
- Shared message changes are tracked in the protocol issue; the sample fixtures stand in until it merges.
