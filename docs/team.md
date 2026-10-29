# Team roster and ownership

Add names and GitHub usernames after the team agrees to the split. Keep one module owner and at least one backup for each module.

| Group | Suggested people | Main responsibility |
|---|---:|---|
| Hardware / mechanical | 3, including project lead | sourcing, power, chassis, shell, wiring, bench tests |
| ESP32 firmware | 4 | motors, encoders, sensors, servos, OLED, watchdog, safety |
| Vision / navigation | 4 | camera stream, CV, gesture/person tracking, distance fusion; optional LiDAR later |
| Voice / audio | 3 | robot mic/speaker, audio transport, local STT/TTS |
| Agent / orchestration | 3 | local model, schema validation, safe skills, clarification, mission verification |
| Dashboard / integration / docs | 2 | telemetry UI, interface docs, integration support, demo setup |
| **Total** | **19** | **3 hardware + 16 software** |

The project lead supervises and supports every group, including software: coordinating interfaces, helping debug, reviewing and editing contributions, and keeping integration moving. Module owners still own decisions and implementation in their area.
