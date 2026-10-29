# Robot message protocol

Messages are JSON over the local network. This directory is the source of truth for message shapes and versioning. Keep camera and audio streams separate from small command/status messages where practical.

## Safety requirements

- Commands use named actions and expire quickly; the ESP32 rejects expired or out-of-range commands.
- The model never sends raw PWM values.
- A missing heartbeat, stale perception, explicit stop, or local sensor emergency makes the ESP32 stop the wheels.
- Commands and telemetry carry a protocol version, sequence number, and timestamp.
- Low confidence is surfaced to the planner so it can ask the user instead of guessing.

Draft schema is in `robot-messages.schema.json`. Revise it with a PR and keep firmware and laptop implementations compatible.
