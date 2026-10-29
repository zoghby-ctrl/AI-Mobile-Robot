# Architecture overview

```text
Robot sensors / actuators                         Local laptop/PC with GPU
┌────────────────────────────────┐   Wi-Fi       ┌──────────────────────────────┐
│ ESP32-S3: motor/safety loops    │◄────────────►│ Python service + dashboard    │
│ sensors, encoders, servos, OLED │              │ local vision, STT, LLM, TTS  │
│ mic I2S in / speaker I2S out    │              │ task planner + skill checks  │
├────────────────────────────────┤              └──────────────────────────────┘
│ ESP32-CAM / OV2640 video stream │───────────────────────────────►
└────────────────────────────────┘
```

## Responsibilities

- ESP32-S3 owns timing-sensitive control and safe-stop behavior. It continues to enforce local limits even if the laptop or Wi-Fi fails.
- ESP32-CAM provides video. Do not let video decode or LLM latency block the motor-control loop.
- Laptop owns heavier inference and task-level planning. One local model may plan over named skills; multiple collaborating LLM agents are not a first-version requirement.
- Camera, ToF, ultrasonic, and optional 2D LiDAR are complementary. LiDAR is optional and does not replace vision.
- The robot carries its own microphone and speaker. The laptop runs local speech recognition and TTS processing.

## Demo loop

`observe → interpret → plan → validate → execute a named skill → observe again → report success/failure`

Log model latency, vision FPS, Wi-Fi delay, wheel speeds, battery voltage/current, safety state, and task outcome. A strong architecture demo includes the behavior when packets stop or sensor confidence falls.
