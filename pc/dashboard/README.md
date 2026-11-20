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
