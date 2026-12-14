# Laptop software

Run commands from the repository root. The [browser demo](demo/README.md) starts with `python -m pc.demo --open`. See the [architecture](../docs/architecture.md) for the boundaries between the browser, simulator and boards.

| Component | Responsibility |
| --- | --- |
| [demo](demo/README.md) · [demo_scenarios](demo_scenarios/README.md) | Bilingual 3D rehearsal, local voice and eight reproducible Arabic scenarios |
| [demo/site](demo/site/README.md) | Hosted simulator, public asset build and speech transcription Worker |
| [intent](intent/README.md) · [agent](agent/README.md) | Command matching, clarification and grounded answers |
| [simulator](simulator/README.md) · [dashboard](dashboard/README.md) | Standalone loopback simulator, status display and recovery |
| [robot_voice](robot_voice/README.md) | USB microphone, Whisper, MiniLM search, prepared answers and Windows playback |
| [voice](voice/README.md) | Separate speech adapters and synthetic WAV tests |
| [vision](vision/README.md) | Synthetic frames, optional local camera or clip, and freshness checks |
| [gesture_check](gesture_check/README.md) | Validate exported WAVE and GREETING timelines |
| [qa](qa/README.md) · [final_round](qa/final_round/README.md) | Black-box simulator checks and full release regression |
