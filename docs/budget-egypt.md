# Embodied Local-AI Mobile Robot

> Historical estimate for the October concept. See the [engineer handoff](../START-HERE.md) for the current boards and print set. Confirm quantities and quotes before ordering.

## Team onboarding, software plan, learning resources, and Egypt budget

**Research snapshot:** 29 October 2026  
**Team:** 19 people, including the project lead  
**Currency:** Egyptian pounds (EGP)  
**Budget scope:** one complete robot, bought in two build stages; shipping and an existing GPU laptop are excluded.

## 1. What we are building

This is an **embodied mobile robot**, not just a car with a chatbot. Its four-wheel base gives it mobility; the full system senses, perceives, plans, moves, expresses itself, and checks whether it completed the task.

The ESP32-S3 handles the fast, physical work: motor outputs, encoder reading, servo motion, sensors, OLED face, and the emergency stop response. A GPU laptop already available to the team runs local vision, speech recognition, the task planner/LLM, text-to-speech, and the dashboard. The ESP32-CAM sends the camera stream over local Wi-Fi. The robot carries its own microphone and speaker.

The best differentiator is not simply “we used an LLM.” It is a **measurable closed loop**: the robot hears a request, sees the scene, asks if uncertain, plans from a small set of safe actions, moves, and verifies the result. The laptop dashboard can show model time, camera FPS, network delay, wheel speed, battery voltage/current, and safety state. A planned Wi-Fi-loss demonstration should show the ESP32 stopping the wheels on its own.

### Features worth prioritizing

1. **Task agent with verified actions.** The local model returns a constrained plan such as `look_at(person)`, `navigate_to(marker)`, `gesture(wave)`, or `speak(text)`. A normal program checks the plan. The model never sends raw PWM values or overrides the emergency stop.
2. **Active head and face.** Two micro-servos pan and tilt the head. OLED eyes follow the currently tracked person; touch pads trigger a face reaction and gesture.
3. **Person/gesture awareness.** Detect a person and a small set of obvious gestures, such as a wave, then track that person briefly. Do not save face identities for the demo.
4. **Safe local navigation.** Wheel encoders and the IMU estimate motion; the ultrasonic sensors and front ToF sensor give near-field obstacle checks. Add a 2D LiDAR map only after the base is reliable.
5. **Architecture dashboard.** Compare CPU/GPU inference time, frame rate, Wi-Fi delay, and behavior after a packet or network interruption. This directly demonstrates the computer-architecture decisions behind the project.
6. **One memorable mission.** For example: hear “go to the blue marker, find the person waving, say hello, and wave back”; navigate, stop, look, speak, gesture, then report whether it succeeded.

Build one planner with modules and a skill executor. A swarm of autonomous LLM agents adds coordination risk without helping the physical robot.

## 2. Recommended hardware and budget

Prices are web-listed snapshots from Egyptian sellers, not reserved quotes. Recheck stock and the model variant with the seller shortly before buying—especially because your purchase is likely about two weeks away. Shipping is excluded. Unpriced mechanical/power items are explicitly marked as allowances rather than pretending they are firm quotes.

### Stage 1 — drive base, battery, sensors, and real-time control

This is the first build stage; Stage 2 adds to the same robot. The **recommended drive motor** is the JGB37-520 12V 110RPM set. RAM lists rated torque of 10 kg·cm, rated current up to 1A, 2.3A stall current, and a set including motor, encoder, bracket, coupling, and 65mm wheel for EGP 950. That is a better starting point for a torso-bearing robot than the cheaper GA25 motor, whose RAM page lists 0.9 kg·cm rated torque and 1.8A stall current at EGP 475. Final suitability still depends on the robot’s measured mass, wheel radius, and acceleration. [RAM JGB37-520 110RPM set](https://www.ram-e-shop.com/shop/dc-jgb37-12v-set-110rpm-jgb37-520-dc-geared-motor-12vdc-110-rpm-complete-set-with-encoder-9326) · [RAM GA25-370 130RPM](https://www.ram-e-shop.com/shop/dc-jga25-370-enc-12v130r-25ga370-dc-geared-motor-with-encoder-12vdc-130-rpm-9331?search=motor)

| Item | Qty. | Planning unit price | Planning subtotal | Research / notes |
|---|---:|---:|---:|---|
| JGB37-520 12V 110RPM encoder motor set, with bracket, coupling, and 65mm wheel | 4 | 950 | 3,800 | [RAM listing](https://www.ram-e-shop.com/shop/dc-jgb37-12v-set-110rpm-jgb37-520-dc-geared-motor-12vdc-110-rpm-complete-set-with-encoder-9326). Two motors per side, each side driven together. |
| BTS7960 H-bridge motor driver modules | 2 | 450 | 900 | [Elfar listing](https://elfarelectronics.com/product-category/motors/); another local seller lists EGP 450 and in stock [MOKWN](https://mokwn.com/products/bts7960-43a-high-power-motor-driver-module/). Treat the “43A” headline as a module rating, not a safe continuous robot current; design around motor stall current and cooling. |
| ESP32-S3 main controller, 16MB flash / 8MB PSRAM class | 1 | 500 | 500 | [RAM Electronics](https://www.ram-e-shop.com/shop/kit-esp32-s3-1n16r8-wroom-1-esp32-s3-1n16r8-wifi-bluetooth-5-0-ble-mesh-development-board-9280). Current availability can change; confirm before order. |
| 3S 6000mAh pack advertised with 20A BMS (low-cost budget option only) | 1 | 749 | 749 | [Most Electronics](https://mostelectronic.com/shop/batteries-accessories/rechargeable-lithium-ion-battery-pack-11-3v-to-12v-6000mah-with-bms-20a/). The listing explicitly says the cells are “original used cells.” Do not treat the printed 20A BMS label as proof that the cells can deliver 20A continuously. |
| 3S 12.6V charger, DC plug | 1 | 225 | 225 | [RAM 3S lithium charger adapter](https://www.ram-e-shop.com/shop/charger-for-battery-pack-12v-3s-lithium-battery-charger-adapter-9438) listing; verify the pack connector and charging method. A 12.6V charger is for 3S Li-ion, not LiFePO4. |
| Logic buck converter, 12V battery to clean 5V rail | 1 | 150 allowance | 150 | RAM’s XL4015 listing is EGP 95 but currently appears out of stock; allow up to EGP 150 if bought elsewhere. It is for logic only, not servo power. [RAM XL4015 listing](https://www.ram-e-shop.com/shop/dc-dc-101-dc-dc-step-down-voltage-converter-adjustable-5a-xl4015-5v-32vdc-to-0-8v-30vdc-sku-dc101-7258) |
| MPU-6050 IMU | 1 | 110 | 110 | [ElectroHub listing](https://electrohub-eg.com/) / [Egypt price comparison](https://electronicsegypt.com/); recent listings start near EGP 110. |
| HC-SR04 ultrasonic obstacle sensor | 2 | 50 | 100 | [Tech Hub Egypt](https://tech-hubeg.com/product-category/sensors/?orderby=popularity&per_page=18&per_row=4&shop_view=grid) lists EGP 50 each. Use a safe level interface/divider on 5V Echo signals. |
| VL53L1X front-facing Time-of-Flight sensor | 1 | 550 | 550 | [Circuit Electronics](https://circuit-electronics.com/product/vl53l1x-time-of-flight-sensor-4m-precision-distance-measurements/) lists EGP 550. It is a narrow forward distance sensor, not a scanning LiDAR or a camera replacement. |
| ACS758 50A Hall current sensor | 1 | 275 | 275 | [Spark Electronics](https://spark-e-shop.com/product/current-sensor-acs758lcb-ac-or-dc-50a/), listed in stock. This is telemetry; it does not replace a fuse or hardware current protection. |
| GA/JGB37-compatible base plate, standoffs, and chassis fabrication | 1 set | 1,000 allowance | 1,000 | Budget placeholder for a custom two-deck base; obtain a local fabrication quote after dimensions and robot mass are known. Motor sets include wheels and motor brackets, not the complete chassis. |
| Latching emergency stop, fuse, power wiring, connectors, signal-level parts | 1 set | 500 allowance | 500 | Budget allowance; choose fuse and conductor ratings from the measured worst-case current and wiring length. |
| **Stage 1 subtotal, low-cost advertised battery** |  |  | **8,859** |  |
| 10% parts/price contingency |  |  | **886** |  |
| **Stage 1 target with low-cost advertised battery** |  |  | **9,745** |  |

#### Battery option I would budget for the actual robot

The EGP 749 pack is attractive but its “used cells” disclosure makes the continuous-current capability the largest unresolved power risk. A local alternative is a 3S 5200mAh LiPo listed as 30C for EGP 2,750 [MOKWN battery listing](https://mokwn.com/products/super-nano-lithium-polymer-battery-111-v-5200-mah--30c/), plus an AC-powered balance charger around EGP 1,850 [MOKWN iMAX B6 AC](https://mokwn.com/products/imax-b6-ac-rc-charger-80w/). Both ratings/connectors must be confirmed with the seller; budget the battery only if it is supplied with the matching balance lead and charge instructions. A balancing charger and the correct cell chemistry setting are required for this option.

Replacing the EGP 749 pack and EGP 225 charger with that listed pack/charger pair changes the Stage 1 target from about **EGP 9,745 to EGP 13,734** after the same 10% contingency. The LiPo is a stronger current-rated budget candidate, not a reason to skip a fuse, low-voltage cutoff, correct balancing, or careful charging.

### Stage 2 — camera, onboard audio, expressive body, and finished shell

Yes, the head can move. Fit two position-control MG90S servos in a two-axis pan/tilt bracket. Keep LiDAR (if purchased) fixed and level on the chassis; do not mount it to the moving head. The arms in this budget make gestures, not forceful lifting or grasping.

| Item | Qty. | Planning unit price | Planning subtotal | Research / notes |
|---|---:|---:|---:|---|
| ESP32-CAM with OV2640 | 1 | 550 | 550 | Current Egyptian listings are about EGP 495–750; Most lists EGP 549. [Most Electronics](https://mostelectronic.com/shop/arduino-development-boards/esp32-cam-development-board-with-camera/) · [price comparison](https://electronicsegypt.com/p/esp32-cam-development-board-with-ov2640-camera). RAM lists EGP 300 but that listing has been out of stock. |
| ESP32-CAM USB download/base adapter | 1 | 75 | 75 | [Makers Electronics](https://makerselectronics.com/ar/esp32-boards-egypt/) lists ESP32-CAM-MB at EGP 75; check whether the camera board you buy already includes a USB base. |
| 1.3-inch, 128×64 I2C OLED face, SH1106 controller | 1 | 265 | 265 | [RAM Electronics](https://www.ram-e-shop.com/ar/shop/oled-1-3-4pin-oled-1-3-4pin-lcd-display-module-i2c-iic-communicate-7794?category=17) confirms SH1106, 128×64, I2C, and EGP 265. |
| MG996R 180° positional metal-gear servos | 3 | 195 | 585 | [RAM Electronics](https://www.ram-e-shop.com/shop/servo-mg996-180-mg996r-servo-motor-180deg-11-kg-cm-metal-gears-7397). Buy the 180° positional version, not the 360° continuous-rotation version. Use for arm gestures/light torso motion only. |
| MG90S 180° positional metal-gear micro servos | 2 | 150 | 300 | [RAM Electronics](https://www.ram-e-shop.com/ar/shop/servo-mg90s-180-mg90s-micro-servo-motor-180deg-2-2-kg-cm-metal-gears-9060?search=Mic). Head pan and tilt. |
| 2-axis pan/tilt servo bracket | 1 | 30 | 30 | [RAM Electronics](https://www.ram-e-shop.com/shop/servo-ptz-servo-motor-ptz-pan-tilt-bracket-platform-anti-vibration-7398). |
| PCA9685 16-channel PWM servo driver | 1 | 210 | 210 | [RAM Electronics](https://www.ram-e-shop.com/shop/kit-servo-pwm-pca9685-pca9685-16-channel-12-bit-pwm-servo-motor-driver-i2c-module-for-arduino-7323); market comparisons are roughly EGP 190–375. External servo V+ supply is required. |
| TTP223 touch modules | 4 | 14 | 56 | [MicroOhm](https://microohm-eg.com/ttp223-capacitive-touch-key-module/). They detect touch under a thin non-metallic shell; they are not force or pressure sensors. |
| Dedicated 6V servo buck with documented high-current rating | 1 | 1,500 allowance | 1,500 | **No comparable local listing with a verified continuous rating was confirmed.** Budget placeholder only. Select a unit rated for 3× MG996R plus head servo current peaks, with cooling; never power servos from the ESP32 board or logic buck. |
| INMP441 I2S microphone | 1 | 180 | 180 | [Future Electronics](https://store.fut-electronics.com/collections/audio) lists EGP 180. This is mounted on the robot and connects to ESP32-S3 I2S. |
| MAX98357A I2S mono amplifier | 1 | 75 | 75 | [Egypt price comparison](https://electronicsegypt.com/ar/p/max98357a-i2s-3w-class-d-mono-amplifier-module-unassembled), cheapest current listing EGP 75. |
| Enclosed 4Ω, 3W speaker | 1 | 80 | 80 | [Future Electronics audio list](https://store.fut-electronics.com/collections/audio) lists a 3W/4Ω unit at EGP 80. A piezo buzzer can signal an alarm; it cannot play intelligible speech. |
| Outsourced PLA+ shell printing | 750 g estimate | 3/g | 2,250 | [Gravity Electronics 3D printing](https://www.gravityelectronic.com/3dprinting) lists one-color PLA+ at EGP 3/g and 20×20×20cm max per part. The shell must be split into parts. If the university provides a printer, subtract the paid-service amount; this is not a printer purchase. |
| Primer, sanding materials, color coat, matte clear coat | 1 set | 700 allowance | 700 | Decorative indoor finish for head/face bezel/torso; estimate only. Painted accents avoid paying multicolor print rates. |
| Mounts, fasteners, camera bracket, cable, strain relief | 1 set | 300 allowance | 300 | Estimate; include removable access panels and keep camera, OLED, speaker, and sensors unobstructed. |
| **Stage 2 subtotal** |  |  | **7,156** |  |
| 10% parts/price contingency |  |  | **716** |  |
| **Stage 2 target** |  |  | **7,872** |  |

The microphone and speaker are in the onboard BOM. No laptop microphone or speaker is required. PC-side STT/TTS runs locally; the robot sends mic data to the laptop and plays returned speech through its own speaker.

### Optional mapping upgrade — RPLIDAR A1M8

RAM’s current page lists the A1M8 at **EGP 8,500** [RAM A1M8 listing](https://www.ram-e-shop.com/shop/lidar-a1m8-slamtec-a1-rplidar-360deg-laser-range-scanner-9536). Current local listings range roughly **EGP 8,200–9,500** [Egypt comparison](https://electronicsegypt.com/c/distance-motion-sensors). Add EGP 300 for a level mount/cable allowance, then a 10% cushion: **EGP 9,680 total add-on**, or about **EGP 510 each** across 19 people.

LiDAR does not replace the camera, ultrasonic sensors, or the VL53L1X. The A1M8 is a **2D horizontal 360° range scanner** useful for mapping/navigation at its scan plane. It cannot identify a person, read a gesture, see a face, detect an object above or below that plane, or understand a scene. Keep the camera for vision and the other distance sensors for near-field/other-angle safety. The VL53L1X is rated up to 4m and up to 50Hz, with a 27° typical field of view; it is one forward-ranging beam/region, not 360° coverage. [ST VL53L1X specifications](https://www.st.com/en/imaging-and-photonics-solutions/vl53l1x.html)

For the tethered architecture, A1 serial data must reach the laptop over the ESP32/Wi-Fi bridge, or the laptop must be physically carried on the robot and connect over USB. Mapping and SLAM integration is mainly a **software engineering** job (serial/data bridge, coordinate frames, odometry, driver and mapping stack); the physical work is a rigid level mount, power, and signal wiring. Get teleoperation, odometry, and the physical stop reliable before buying LiDAR.

### Complete one-robot estimate and 19-person contribution

These are staged purchases for **one BOM**. Stage 2 is added to Stage 1; it is not a second version of the robot. The estimate assumes the team already has a GPU laptop and a local Wi-Fi router/hotspot. Software libraries listed later are free/open source for this student prototype; optional Codespaces use is not part of the hardware budget.

| Scenario | Stage 1 target | Stage 2 target | Whole robot | Per person (19) |
|---|---:|---:|---:|---:|
| Lower-cost motors + EGP 749 used-cell pack (do not buy until current capability is confirmed) | ~7,655 | 7,872 | **~15,527** | **~817** |
| JGB37-520 drive + same low-cost pack (more torque; pack still unverified) | 9,745 | 7,872 | **~17,617** | **~927** |
| **Recommended planning case:** JGB37-520 drive + listed high-discharge 3S LiPo + balance charger | **13,734** | **7,872** | **~21,606** | **~1,137** |
| Recommended planning case + RPLIDAR A1M8 mapping upgrade | 13,734 | 7,872 + 9,680 LiDAR add-on | **~31,286** | **~1,647** |

The low-cost motor option is 4× GA25-370 motors at EGP 475 each instead of 4× JGB37-520 sets at EGP 950 each. It lowers the whole estimate by about **EGP 2,090 after contingency**, but has much lower listed rated torque. Select it only after CAD mass and rolling tests show it is enough.

For the recommended planning case, the 19-person equal share works out to about **EGP 723 per person for Stage 1** and **EGP 414 per person for Stage 2**. Rounding those staged collections changes the full total by a few pounds; reconcile the last contribution against receipts. The LiDAR add-on is about **EGP 510 each** if the team elects to buy it.

**Not included:** laptop/GPU purchase, shipping, extra spare motors/servos, repairs, workshop fees, printed CAD design, a new 3D printer, or a router. The print line pays a service for estimated shell material; it does not buy printer access. If the university or a teammate prints it for free, reduce the estimate by about EGP 2,250.

### Power risk to resolve before purchase

With the recommended JGB motors, the seller lists 2.3A stall current each, or 9.2A for four motors at stall. Three MG996R servos can each reach 2.5A stall at 6V according to RAM’s product page; the two MG90S units add further peaks. This makes the battery and servo regulator the most important sizing issue—not a reason to trust a printed “20A BMS” label. Do not intentionally lock the motors or servos to test them. Ask the battery seller for cell model/condition and a documented continuous discharge rating; measure current on the assembled robot with a current-limited supply/current sensor, fuse the pack, and make the physical e-stop interrupt motor drive.

The EGP 1,500 servo buck remains an unverified allowance. Do not order a random module based only on a “15A” advertisement. Get a datasheet/specification for input range, regulated 6V output current, thermal limits, and cooling. Keep the servo rail separate from the logic rail but share signal ground.

## 3. Languages and software stack

| Part | Use | Language / tool choice |
|---|---|---|
| Main ESP32-S3 firmware | Motors, encoder counters, IMU/ToF/ultrasonic, servo interpolation, OLED, watchdog, command validation, emergency stop | **C++ using Espressif Arduino-ESP32 core, managed as a PlatformIO project**. “Arduino” is the framework/API in this choice, not a separate ESP language. Espressif supports the Arduino core on ESP32-S3. [Official core docs](https://espressif.github.io/arduino-esp32/) |
| ESP32-CAM | OV2640 camera stream over local Wi-Fi | C++ with Arduino-ESP32; separate camera node so the control MCU remains responsive |
| PC vision | Read MJPEG stream; detect/track people, objects, and selected gestures | Python, OpenCV, Ultralytics YOLO on laptop GPU |
| PC speech/agent | Audio capture/stream, local Whisper STT, one local Ollama planner, constrained actions, TTS | Python; Faster-Whisper and a local TTS option such as Piper |
| Robot audio | INMP441 mic to I2S; return audio to MAX98357A and onboard speaker | ESP32-S3 I2S; Python side handles heavier recognition/synthesis |
| Link and telemetry | Camera stream separate from control/status; request/reply and telemetry over WebSocket/HTTP on local Wi-Fi | C++ firmware + Python service. Version and document the packet schema. |
| Dashboard | State, latencies, FPS, battery telemetry, mission trace, safety events | Python dashboard (for example, a small Streamlit app) to avoid making every contributor learn a third language |
| LiDAR mapping (optional) | A1 scan processing, mapping, navigation | Add ROS 2/SLAM Toolbox only after Stage 1 is stable; likely Linux/Ubuntu or WSL2 plus a reliable serial bridge |

**JSON is the message format, not a programming language.** A packet can contain a validated task intent and expiry time; the ESP32 independently applies motor/servo limits. If person/object confidence is low, the planner asks a question. If camera data or command heartbeat is stale, it stops. Keep safety and motion control independent from model text.

Software direction for the team:

- Main loop: **observe → interpret → plan → validate → execute a named skill → observe again → report success/failure**.
- Keep firmware responsive while Wi-Fi, vision, speech, and the model are busy. Control loops, the watchdog, and emergency stop stay on the ESP32.
- Use a camera MJPEG stream for vision and WebSocket messages for commands/status. Stream mic audio in chunks to the local laptop; send TTS audio back to the onboard speaker.
- Store model downloads outside Git. Keep passwords, Wi-Fi credentials, tokens, private audio/video, and `.env` files out of the repository.
- Pin library/runtime versions in the setup instructions so 19 machines do not silently use different dependencies.

## 4. GitHub for 19 people: what it is and how we use it

### Plain-English explanation

- **Git** records the history of files on a developer’s computer.
- **GitHub** hosts the shared project repository and gives the team a place for issues, code review, pull requests, and releases.
- **Repository (repo):** the project files plus their change history.
- **Commit:** one named checkpoint of changes, such as “add head pan command.”
- **Branch:** a separate line of work so a feature can be built without destabilizing `main`.
- **Push:** upload your branch/commits to GitHub.
- **Pull:** bring the latest remote changes into your local copy.
- **Pull request (PR):** ask the team to review a branch and merge it into `main`. It is a review/merge proposal, not the same thing as `git pull`.
- **Merge:** combine reviewed branch changes into `main`.
- **Issue:** a task/bug/decision with an owner and completion conditions.
- **Codespace:** an optional cloud development computer with a VS Code workspace attached to a GitHub repository. It is neither Git itself nor required to use GitHub.

### Does Codespaces matter for this robot?

**No, it is optional and not a project dependency.** Use local VS Code plus GitHub Desktop (or Git CLI) as the standard setup. Firmware members need the ESP32 physically plugged into their computer to flash and use serial logs, so a local development environment is the practical choice for board bring-up.

Your verified student/Pro benefit makes Codespaces available as a convenient backup cloud workspace; GitHub currently lists 180 core-hours/month and 20GB-month for Pro personal accounts. It may help someone get the Python/dashboard environment running without local setup. It is not needed for all 19 people, does not run the laptop GPU model for you, and does not replace the shared repository. GitHub’s organization plan has no included Codespaces quota, and your personal Pro account does not automatically upgrade an organization’s subscription. [GitHub Codespaces quotas and rates](https://docs.github.com/en/billing/concepts/product-billing/github-codespaces) · [Plan allowances](https://docs.github.com/en/billing/reference/product-usage-included)

GitHub Free for organizations supports branch protection for **public** repositories, while protected branches on **private** repositories require Pro/Team/Enterprise. Since this is a university portfolio project, a public repo is a sensible no-cost default if the team never commits secrets, personal data, or private footage. If private is required, decide whether to use a Pro-owned personal repository or confirm the university’s organization plan; an individual Pro subscription does not make a Free organization a paid Team plan. [GitHub protected branches](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches)

### Recommended project setup

1. Create one GitHub Organization for the project and one repository, for example `embodied-local-ai-robot`. Keep modules as folders rather than spinning up many independent repositories.
2. Make you and one trusted backup the only organization owners. Invite the other 17 as members; use teams/permissions for maintainers. GitHub recommends limiting owners and documents team-based access control. [Organization teams](https://docs.github.com/en/organizations/organizing-members-into-teams/about-teams)
3. Create five small software groups: `firmware` (4), `vision-navigation` (4), `voice-audio` (3), `agent-orchestration` (3), `dashboard-integration-docs` (2). Hardware/mechanical has 3 people total including you. Thus 3 hardware + 16 software = 19.
4. Start with this folder layout:

```text
firmware/main-controller/
firmware/camera-node/
pc/vision/
pc/voice/
pc/agent/
pc/dashboard/
protocols/
mechanical/cad/
docs/
```

5. Protect `main`. Nobody pushes directly to it. Each task gets an Issue with an owner, a concise completion condition, and its module label.
6. The owner creates a short branch, such as `feat/42-head-pan` or `fix/57-stale-command-stop`; makes small commits; pushes; opens a PR to `main`; asks one relevant teammate for review; addresses comments; then merges. GitHub describes this branch → commit → PR/review → merge cycle as GitHub Flow. [GitHub Flow](https://docs.github.com/en/get-started/using-github/github-flow) · [Pull request quickstart](https://docs.github.com/en/pull-requests/get-started/pull-request-quickstart)
7. Keep PRs small and module-scoped. Require one person other than the author to review each software PR. Assign a code owner for protocol/firmware safety boundaries and one for the PC/agent API. Reviewers should check behavior and interfaces, not just formatting.
8. Define the hardware/software interface before parallel coding: JSON schema, command timeout, telemetry units, motor sign convention, servo angle ranges, audio chunk format, camera stream URL, and what “stop” means.
9. Use a `.gitignore`, `.env.example`, PR template, `CODEOWNERS`, labels, and `README` setup steps. Do not commit model weights, large recordings, generated build folders, credentials, or secrets. Git LFS is only for unavoidable versioned large assets, not the default place for models/video.
10. Weekly integrate working pieces onto `main` and record a short demo/log. Avoid waiting until the end for one giant integration merge.

GitHub Classroom is not a suitable new foundation for this team: GitHub’s current docs say Classroom retired on **28 August 2026**. Use a normal Organization/repo, Issues, project board, and PRs. [GitHub Classroom retirement notice](https://docs.github.com/en/education/manage-coursework-with-github-classroom/get-started-with-github-classroom/about-github-classroom)

## 5. Learning videos and two-week onboarding path

Do not ask all 19 people to learn every subsystem. Everyone learns the common Git workflow; then each person follows the track for their assigned module. Watch with a keyboard open and do the exercise—watching passively will not prepare people to review a PR.

### Everyone: Git and GitHub

**Egyptian Arabic:** [Elzero Web School — Git & GitHub course](https://elzero.org/category/courses/git-and-github/) — 20 lessons, about 2h30; covers repository/clone, add/commit, push/pull, pull requests, branches, merges, and ignore files. Its lesson page links to the videos.

**English:** [freeCodeCamp — Learn Git: Full Course for Beginners](https://www.youtube.com/watch?v=zTjRZNkhiEU) — covers commits, branches, merges/conflicts, push to GitHub, and pull requests. For platform concepts, GitHub’s [GitHub for Beginners playlist](https://www.youtube.com/playlist?list=PL0lo9MOBetEFcp4SCWinBdpml9B2U25-f) is also useful.

**Codespaces, optional:** [Beginner Codespaces walkthrough (2026)](https://www.youtube.com/watch?v=gnC_NwDfkmI), then the [official Codespaces quickstart](https://docs.github.com/en/codespaces/quickstart). People who use local VS Code can skip this.

**GitHub onboarding exercise:** each member takes one small issue such as adding their name/role to `docs/team.md`, creates a branch, commits and pushes, opens a PR, and reviews a teammate’s PR. Do this before splitting into firmware and AI tasks. The result is a real, low-risk first contribution and proves the team can collaborate.

### Firmware, C++, and ESP32

**Egyptian Arabic:** [Elzero Web School — C++ fundamentals playlist](https://www.youtube.com/watch?v=XDuWyYxksXU&list=PLDoPjvoNmBAwy-rS6WKudwVeb_x63EzgS) for members who need C++ basics. [Mohamed Youssef — ESP32 with Arduino IDE course](https://www.youtube.com/playlist?list=PLfgCIULRQavz1evD_oQMN4ytBSf3rSJqi) is an Arabic ESP32/IoT series.

**English:** [freeCodeCamp C++ tutorial](https://www.youtube.com/watch?v=vLnPwxZdW4Y) for C++ fundamentals. For embedded setup, [Shawn Hymel — ESP32 Getting Started with ESP-IDF](https://www.youtube.com/watch?v=h7VfpoJvIpg) is a good explanation of the more advanced framework; it is not the default framework proposed here. Use [Espressif Arduino-ESP32 docs](https://docs.espressif.com/projects/arduino-esp32/en/latest/) as the project reference.

### PC, vision, voice, and local AI

**Egyptian Arabic Python:** [Elzero Web School — Mastering Python](https://www.youtube.com/playlist?list=PLDoPjvoNmBAyE_gei5d18qkfIe-Z8mocs) (large course; focus first on variables, control flow, functions, lists/dictionaries, files, modules, exceptions, and classes). [Codezilla Python course](https://www.youtube.com/playlist?list=PLuXY3ddo_8nzrO74UeZQVZOb5-wIS6krJ) is another Egyptian Arabic option.

**English Python:** [freeCodeCamp — Learn Python for Beginners](https://www.youtube.com/watch?v=rfscVS0vtbw). Do not make every student watch the entire course; focus on the Python basics used in their module, then build a tiny working program.

**Computer vision:** [freeCodeCamp — OpenCV Course with Python](https://www.youtube.com/watch?v=oXlwWbU8l2o) covers image/video input, transformations, detection, and tracking concepts. Then use the [Ultralytics Academy](https://academy.ultralytics.com/) hands-on YOLO path for training/inference; the version and license should be checked and pinned before integration.

**Local AI references:** Ollama is a local model runtime, not a language; the agent team uses its local HTTP/API from Python. Start with the [Ollama API docs](https://github.com/ollama/ollama/blob/main/docs/api.md), including structured output. Use [Faster-Whisper](https://github.com/SYSTRAN/faster-whisper) and [Piper](https://github.com/OHF-Voice/piper1-gpl) project documentation for local speech. Keep the first task small: microphone sample → transcript, then transcript → JSON plan, then validated plan → safe mock action, then real movement.

### Suggested two-week preparation

- **Days 1–2:** all 19 make/verify GitHub accounts, learn the Git vocabulary, install VS Code and GitHub Desktop (or Git), and complete the onboarding PR.
- **Days 3–5:** module leads agree on folder structure, protocol JSON, hardware pin map, command deadlines, and issue templates. Firmware track begins an ESP32 blink + serial log; Python track begins a small local service that accepts a mock command.
- **Days 6–9:** each group completes one independent vertical slice: motor command locally, OLED emotion locally, camera frames received by PC, mic audio captured, Ollama JSON plan validated, or dashboard mock telemetry.
- **Days 10–12:** integrate over Wi-Fi with the robot on blocks or bench fixture; prove stop/timeout behavior before free driving.
- **Days 13–14:** write README setup instructions, record a first architecture diagram and component decisions, then review the BOM and price/stock with sellers before purchase.

## 6. Team organization: 19 people, without 19 people editing one file

| Group | People | Owns |
|---|---:|---|
| Hardware/mechanical | 3 (including you) | Procurement, power/system layout, base and body assembly, shell CAD/finish, sensor/actuator mounting, testing records |
| ESP32 firmware | 4 | Motor/encoder drivers, servo movement, OLED, sensor polling, audio I2S, network command parsing, watchdog and local safety |
| Vision/navigation | 4 | ESP32-CAM stream, PC OpenCV/YOLO, person/gesture tracking, ToF/ultrasonic fusion, optional LiDAR mapping after base readiness |
| Voice/audio | 3 | Onboard mic capture, chunk transport, voice activity/transcription, TTS output to robot speaker, audio timing |
| Agent/orchestration | 3 | Local Ollama API, schema validation, skill planner, confidence/clarification behavior, mission state machine and verification |
| Dashboard/integration/docs | 2 | Python dashboard, protocol docs, build/setup docs, demo recording and end-to-end integration support |
| **Total** | **19** | **3 hardware + 16 software** |

You can lead hardware and keep only two regular hardware collaborators. The software groups do not need to block on detailed chassis tasks if the hardware/software interface is documented early. Each module has one owner, one backup, and one reviewer; a person can help another module, but nobody pushes unreviewed changes into `main`.

## 7. Source/price notes and purchase checklist

### High-value decision points

- **Motors:** JGB37-520 at EGP 950/set includes wheel and bracket and has more listed torque than the EGP 475 GA25 option. Confirm that all four sets have the same 110RPM/gear ratio and encoder pinout. Avoid mixing speeds on the same side.
- **Distance sensors:** keep 2× HC-SR04 for broad side/front zone coverage, add 1× VL53L1X at the front as a cleaner narrow beam. If funds are tight, defer the ToF sensor rather than pretending it replaces every other sensor.
- **LiDAR:** RAM A1M8 is EGP 8,500 and is the premium add-on. It improves mapping/navigation, not object understanding or face/gesture detection.
- **Servos:** check that the MG996R listings are 180° positional units. The MG90S should also be 180° positional. Actual servo stall current and regulator temperature matter more than the PCA9685 board rating.
- **OLED:** the 1.3-inch RAM unit is SH1106. Select a compatible SH1106 library; do not assume it is SSD1306 just because both are 128×64 I2C OLEDs.
- **Audio:** the robot mic and speaker are included. The INMP441 requires 3.3V I2S; MAX98357A drives a 4Ω speaker. The piezo alarm is separate.
- **3D print:** get a quote from the slicer’s estimated gram weight. Gravity’s one-color pricing is EGP 3/g but max part size is 20cm cube; split the head/torso shell into printable panels. Primer/paint/clear coat are separately budgeted.
- **Battery and servo regulator:** confirm cell chemistry, actual continuous discharge, charge path, connectors, 6V servo rail current, thermal behavior, and fuse before ordering. These are the least certain line items.

### Sources for local prices and official technical references

- [RAM Electronics](https://www.ram-e-shop.com/) — motors, ESP32-S3, OLED, servos, PCA9685, charger, LiDAR.
- [Most Electronics](https://mostelectronic.com/) — battery, ESP32-CAM, 3S charger, speaker/robotics components.
- [ElectronicsEgypt price comparisons](https://electronicsegypt.com/) — cross-store price snapshots for the A1M8, ToF, HC-SR04, PCA9685, microphone/amplifier, and camera.
- [STMicroelectronics VL53L1X specifications](https://www.st.com/en/imaging-and-photonics-solutions/vl53l1x.html) — up to 4m, up to 50Hz, typical 27° field of view.
- [SLAMTEC RPLIDAR A1 page](https://www.slamtec.com/en/lidar/a1) and [A1 manual](https://bucket-download.slamtec.com/af084741a46129dfcf2b516110be558561d55767/LM108_SLAMTEC_rplidarkit_usermanual_A1M8_v2.2_en.pdf) — LiDAR hardware interface and scan behavior.
- [Espressif Arduino-ESP32 core](https://espressif.github.io/arduino-esp32/) — supported ESP32 boards/framework docs.
- [GitHub Codespaces billing](https://docs.github.com/en/billing/concepts/product-billing/github-codespaces), [protected branches](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches), and [GitHub Flow](https://docs.github.com/en/get-started/using-github/github-flow) — current team workflow and plan boundaries.

## Bottom line for the team

Use **C++ on the ESP32, Python on the local GPU PC, GitHub for reviewed collaboration, and Codespaces only if someone wants an optional cloud workspace**. Start with a reliable moving base and real stop behavior. Add the expressive body, onboard voice, and coated shell next. Add LiDAR only if the first two stages are working. A well-engineered, measurable local perception-to-action demo will stand out more than a long feature list that does not work end to end.
