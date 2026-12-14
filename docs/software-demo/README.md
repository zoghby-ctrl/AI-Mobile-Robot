# Software demo walkthrough

The AI Mobile Robot demo runs on a laptop in a browser. Give the audience the [one-page handout](handout.html), then use the cues below. To print the handout, download the HTML, open it in a browser, and choose A4.

## Before you present

From the repository root, run this with Python 3.11 or later.

```powershell
python -m pc.demo --open
```

Leave the terminal running. The browser opens at `http://127.0.0.1:8008`. If the port is busy, add `--port 8010`. Use the built-in preview for this script. It includes offline captions and the link-loss control. Typed input is enough for every step. For the voice demo, use [Start-demo.cmd](../../Start-demo.cmd) after [voice setup](../../pc/robot_voice/README.md). Choose **AR** or **EN** and open **Presentation**. Choose **قدم المشروع** or **Present the project** for the introduction, then **Where is the AI?** for a description of the pretrained models. The small microphone lets you review a transcript. **Start talking** submits each turn automatically until you choose **End chat**. [Demo setup and optional voice and model modes](../../pc/demo/README.md)

## Two-minute script

| Time | Do this | Say this |
| --- | --- | --- |
| 0:00–0:16 | Rotate the 3D robot and point to the speed readout. | “This is the AI Mobile Robot software rehearsal. The laptop understands Egyptian Arabic and English and decides whether to send a supported command, answer a question, or ask for clarification. You’ll see the results in the laptop simulator.” |
| 0:16–0:38 | Type **حرك يدك**, then send it. Point to the arm and the **Stopped** status. | “The robot recognized the hand command. It sent a named gesture, and the simulator accepted it. The arm moves in the preview while the wheels stay stopped.” |
| 0:38–1:08 | Invite one new audience question in Egyptian Arabic. Type it and show the caption. If the audience needs a prompt, ask **إيه اللي بيخلي الروبوت يقف لو الاتصال قطع؟** | “This goes to the conversation path. The offline mode uses the team’s notes and can say when the answer is unconfirmed. The simulator’s last command stays the wave.” |
| 1:08–1:35 | Open **Guided rehearsal** and click **Rehearse link loss**. Wait for **Heartbeat lost** and **Stopped**, then click **Reconnect**. | “The preview moves briefly while we pause the heartbeat. About a second after the last heartbeat, the watchdog stops the simulated wheels. The link comes back and the wheels stay stopped.” |
| 1:35–2:00 | Point to the ESP32 section of the handout. | “The laptop handles speech and language work. The DevKit can mirror face states over USB. Wheel motion stays in the simulator. Today’s evidence covers command routing and the simulated stop. The workshop will verify how the assembled robot behaves.” |

For an extra fallback check, open **Guided rehearsal**, enable **Simulate chat timeout**, close the panel and send a question. Show **CHAT FALLBACK** and the resulting caption, then turn the switch off. For an explicit stop check, prepare **لا، قف** in chat, start another **Rehearse link loss** cycle and immediately press Enter or click **Stop**. Wait for **Heartbeat lost** before reconnecting. The standalone simulator option supports wave, smile and STOP. The **Rehearse link loss** control used in the script belongs to the built-in preview. [Rehearsal commands and expected results](../../pc/demo/README.md)

## Short answers for the audience

**Why run AI on the laptop?** Speech and language models need more memory and compute than the controller’s timing loops. The laptop runs those tasks and sends validated, named commands. The demo keeps heartbeats in a separate worker so a slow reply can leave them running. [Demo routing and heartbeat loop](../../pc/demo/session.py)

**Why put stop logic on the ESP32?** The receiving controller needs to enforce the timeout even if the laptop or link fails. The simulation models this with a monotonic clock and a 1,000 ms watchdog. The laptop attempts a heartbeat about every 250 ms. Real stopping time needs a separate measurement. [v1 timing rules](../../protocols/README.md#runtime-order-and-clocks)

**How would we swap in the robot?** The demo already has interchangeable built-in and local HTTP simulator adapters. A future device adapter would carry the validated command and status exchange to the ESP32 over the agreed transport. The controller would still enforce its own command lifetime, watchdog, and STOP. The team would verify the interface and actual stopping behavior before enabling movement. [Adapter code](../../pc/demo/robot.py) · [v1 command contract](../../protocols/README.md)

**What does this demonstration establish?** The software routes supported phrases, returns captions, and shows simulated stop and recovery. Measurements for the assembled robot include wheel direction and stopping time, joint travel and power under load, and checks of the display, camera, and audio. [Assembly verification topics](../../pc/demo/README.md)

## Rehearsal check

Follow the script from a clean checkout. Check that the wave succeeds with the wheels stopped, an audience question leaves the last action and sequence unchanged, and restoring the heartbeat never resumes old movement. Use the project’s automated checks for the same contracts. [Automated rehearsal checks](../../pc/demo/README.md#rehearse-in-this-order)
