# System architecture

The laptop runs two separate applications. Robot Lab is the presentation and simulator interface. The voice console uses the physical microphone and a Windows playback device. Run one serial client at a time.

```text
Browser ── localhost:8008 ── pc.demo ─┬─ intent ── built-in or localhost:8765 simulator
   │                                 └─ chat ──── offline facts or local Ollama
   └─ optional Web Serial ─────────────────────── ESP32-WROOM OLED

pc.robot_voice ── USB serial ── ESP32-WROOM microphone and OLED
   └─ Whisper → facts or language model → Piper → Windows playback

ESP32-CAM ── local Wi-Fi ── camera viewer
```

## Browser rehearsal

[Robot Lab](../pc/demo/README.md) serves its own HTML, fonts, [3D mesh and fallback render](../tools/model/README.md). The browser draws the robot and reads simulator status. Typed text goes through the [intent matcher](../pc/intent/README.md). A supported gesture, smile or stop becomes a named command. Ambiguous text asks for clarification. The [chat path](../pc/agent/README.md) provides captions and has no actuator interface.

The [loopback simulator](../pc/simulator/README.md) speaks [protocol v1](../protocols/README.md). A worker attempts a heartbeat every 250 ms. The simulated watchdog stops motion after 1,000 ms without a heartbeat. Reconnection leaves the simulated wheels stopped. During a connection failure the browser hides stale status and avoids replaying commands. The [dashboard](../pc/dashboard/README.md) can watch the same standalone simulator.

Browser dictation and read-aloud are optional and may contact the browser’s speech provider. Typed offline rehearsal uses no external service.

## Physical interfaces

| Link | What crosses it |
| --- | --- |
| Browser to [DevKit](../firmware/main-controller/README.md) | Optional USB at 115200 baud. Web Serial mirrors idle, listening, thinking and speaking with `I`, `L`, `T` and `S`. |
| [Voice console](../pc/robot_voice/README.md) to DevKit | A capture request returns five seconds of 8 kHz μ-law audio. The laptop transcribes and synthesizes locally. Cloud replies require explicit opt-in and send conversation text. |
| [Camera node](../firmware/camera-node/README.md) to viewer | The ESP32-CAM has its own firmware, local network and stream. The laptop [vision exercises](../pc/vision/README.md) run separately. |

The bench controller also handles range sensing and manual servo checks. Keep the wheels disconnected. The [portable drive tests](../firmware/main-controller/control/README.md) and [face renderer](../firmware/main-controller/expressions/README.md) are host programs. Their results describe simulated states and generated frames. Verify the physical boards and assembly separately with the [engineer checklist](../START-HERE.md).
