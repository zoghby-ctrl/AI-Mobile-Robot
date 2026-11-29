# Laptop robot simulator (issue #21)

Python 3.11+, standard library only. No internet, model or devices needed. Listens on `127.0.0.1:8765`. HTTP request bodies are limited to 16 KiB.

Run it (from the repo root):

    python pc/simulator/simulator.py            # add --port N, --verbose for heartbeats

Checks:

    python -m unittest discover -s pc/simulator -v
    python pc/simulator/demo.py

Manual, with the simulator running (PowerShell: use `curl.exe`; `NOW` = current Unix ms):

    curl -X POST localhost:8765/heartbeat -d "{}"
    curl -X POST localhost:8765/command -d '{"version":1,"type":"move","seq":1,"timestamp_ms":NOW,"expires_ms":5000,"linear_mps":0.2}'
    curl localhost:8765/status

Rejections: malformed request -> HTTP 400, oversized body -> HTTP 413, runtime refusal -> HTTP 409. Responses use `{"accepted": false, "reason": "<code>"}`.

Codes: invalid_json, invalid_content_length, payload_too_large, invalid_envelope, unsupported_version, unknown_command, invalid_seq, invalid_timestamp, invalid_expires, invalid_linear_mps, linear_mps_out_of_range, invalid_angular_rps, angular_rps_out_of_range, invalid_gesture, invalid_emotion, invalid_heartbeat; runtime codes: future_timestamp, expired, duplicate_seq, heartbeat_timeout.
