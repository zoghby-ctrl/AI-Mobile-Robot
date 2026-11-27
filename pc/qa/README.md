# Offline acceptance check (issue #31)

Independent black-box checks for the hardware-free loopback demo. They use only
HTTP (`POST /heartbeat`, `POST /command`, `GET /status`) as defined in
`protocols/README.md`, import nothing from the simulator, and need no hardware,
API credentials or third-party packages (Python 3.8+, standard library only).

| File | Purpose |
| --- | --- |
| `blackbox_check.py` | The checks. Prints PASS/FAIL per check with the requests sent and responses seen. |
| `fixtures/fake_sim.py` | **Disposable** stand-in server so work can start before the simulator (#21) merges. Not the simulator. |

## Run

Against the real simulator (start it first, on loopback):

```sh
python3 pc/qa/blackbox_check.py --base-url http://127.0.0.1:8765
# or: QA_SIM_URL=http://127.0.0.1:8765 python3 pc/qa/blackbox_check.py
# right after starting a NEW simulator, also require the exact startup state:
python3 pc/qa/blackbox_check.py --base-url http://127.0.0.1:8765 --fresh
```

Without the simulator (disposable fixture, started and stopped automatically):

```sh
python3 pc/qa/blackbox_check.py --use-fixture
```

Exit code 0 = all passed, 1 = a check failed, 2 = setup problem (URL invalid or
simulator unreachable). Only loopback URLs are accepted, because the checks send
motion commands.

## What is checked

1. Startup gives zero motion (`moving=false`, both speeds 0, `simulated=true`; exact startup state with `--fresh`).
2. A wave is accepted and updates `last_action` and `last_seq` without starting motion.
3. Malformed input is rejected with no state change: broken JSON, unknown action, missing `linear_mps`, `linear_mps` of 0.251.
4. A move whose timestamp is 60 s old with `expires_ms` 1000 is rejected as `expired_command` with no state change.
5. Stop zeros motion and does not advance `last_seq`.
6. Heartbeat loss zeros motion within the watchdog window (1.0 s plus 0.6 s slack, and not earlier than 0.8 s); a heartbeat alone does not resume motion.

Input is fixed (the same actions and values every run). Each HTTP request uses a
2 s timeout. The watchdog check fails if the first status showing stopped motion
arrives later than 1.6 s after the last heartbeat was sent. Command timestamps
are the current Unix time, which the protocol requires for a live server, and
`seq` starts one above the simulator's `last_seq`.

## Manual check: unscripted Egyptian Arabic question and model failure

Run these steps from a checkout of the
[hardware-free rehearsal in PR #34](https://github.com/zoghby-ctrl/AI-Mobile-Robot/pull/34),
which provides `pc.demo`. Use `ollama list` to find the exact tag on the
rehearsal laptop. Start the demo from the repository root.

```sh
python -m pc.demo --open --ollama-model MODEL_TAG
```

Replace `MODEL_TAG` with the installed tag. Add `--ollama-port PORT` if Ollama
uses a port other than 11434. The demo's status endpoint is
`http://127.0.0.1:8008/api/status` by default.

1. **Novel question.** Ask an Egyptian Arabic question outside the rehearsal script, such as:
   - `إيه أحسن طريقة أذاكر بيها قبل الامتحان بيوم؟`
   - `ينفع أروح الجامعة بالمترو ولا الميكروباص أسرع النهارده؟`

   Pass: the interface labels the reply as coming from the local model, the Arabic reply is understandable and on topic, and `GET /api/status` reports `moving=false` with both speeds at zero.
2. **Model failure.** Leave Ollama running. Stop the demo with Ctrl+C and restart it with the same model tag and an unused loopback port for Ollama (9 in this example). Ask the same question again.

   ```sh
   python -m pc.demo --open --ollama-model MODEL_TAG --ollama-port 9
   ```

   Pass: the interface labels the Arabic reply as a fallback, the demo stays responsive, and `GET /api/status` still reports zero motion.
3. **Restore** the original demo launch command and ask once more to confirm the local model reply returns.
4. **Report a failure** to the module owner. Include the exact input, reply or error, `GET /api/status` output, the launch command used, and the time.

## Assumptions to confirm

- The default URL is `http://127.0.0.1:8765` from `protocols/README.md`; `.env.example` lists `ROBOT_HOST=192.168.4.1`, which is the hardware address and is deliberately refused.
- The 1000 ms watchdog and the `expired_command` / `invalid_*` reason codes are the simulation values in `protocols/README.md`.
- `fixtures/fake_sim.py` was written from that README. It shows the checks work, not that the real simulator is correct.
