# Laptop robot simulator (issue #21)

Python 3.11+ and its standard library are enough. The simulator listens on 127.0.0.1:8765 and stores its state in memory.

```powershell
python pc/simulator/simulator.py
```

Use `--port` to choose a different port or `--verbose` to log every heartbeat. Press Ctrl+C to shut down.

## Verify the simulator

From the repository root, run the unit tests and the self-contained HTTP rehearsal.

```powershell
python -m unittest discover -s pc/simulator -v
python pc/simulator/demo.py
```

The tests replay the shared protocol fixtures over HTTP and verify that both the watchdog and the move deadline stop motion while no requests are being sent. The rehearsal sends heartbeats every 250 ms, pauses them, checks that reconnect leaves motion stopped, and sends a fresh command followed by STOP.

With a fresh simulator running separately, run the independent QA checks against it.

```powershell
python pc/qa/blackbox_check.py --base-url http://127.0.0.1:8765 --fresh
```

## HTTP behavior

The [v1 protocol](../../protocols/README.md) defines the flat `action` envelope, units, motion limits and acknowledgments. The heartbeat and lifetime checks apply to move and turn. A well-formed STOP clears both speeds immediately and keeps the last accepted sequence number. The watchdog uses a monotonic deadline and stops motion once the last heartbeat is 1,000 ms old. Renewing the heartbeat leaves the wheels stopped until a fresh motion command arrives.

Malformed JSON or a malformed command returns HTTP 400. Runtime rejections return HTTP 409. Requests with an invalid content length return HTTP 400 `invalid_content_length`. The server returns HTTP 413 `payload_too_large` for a request body over 16 KiB.
