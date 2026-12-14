# Release verification

**63 passed · 0 failed · 0 pending** on 14 December 2026 in a clean Windows 11 checkout of [`7152792`](https://github.com/zoghby-ctrl/AI-Mobile-Robot/commit/7152792d7424355029c1f7a62aa5309991f4b690). The run used Python 3.12.10, Node.js 24.18.0 and CMake 4.3.0-rc2.

## Reproduce

Follow the [manifest](release-manifest.md) and [test setup](../../pc/qa/final_round/README.md), then run the following command from the repository root.

```sh
python pc/qa/final_round/run_final_regression.py --strict
```

The runner saves Markdown and JSON under `pc/qa/final_round/reports/`. The case list below comes from the Windows JSON report. Each row can cover several tests.

## Additional observations

| Area | Evidence |
| --- | --- |
| Local rehearsal | 19 demo tests, eight Arabic scenarios and six fixture checks passed. Playwright exercised the browser at 1366 × 768 and 390 × 844. Arabic gestures, smile, English camera focus, Stop and link recovery worked. The wheels stayed at 0.00 m/s after reconnecting. |
| [Vision recovery #53](https://github.com/zoghby-ctrl/AI-Mobile-Robot/issues/53) | The synthetic feed hid the marker while stale and showed a different position on the first fresh frame. |
| [Simulator recovery #56](https://github.com/zoghby-ctrl/AI-Mobile-Robot/issues/56) | The demo hid invalid telemetry, kept Q&A available and accepted fresh status without retrying commands. |
| [Hosted build](../../pc/demo/site/README.md) | Eight tests passed with synthetic audio and separately with the cached voices. The deployable build contained 92 files. Worker transcription was mocked. |
| [Local speech](../../pc/robot_voice/README.md) | 22 voice tests passed. The installed model files passed integrity checks. The offline benchmark matched 80 of 80 prepared cases and read 73 cached replies. It measures retrieval and cached audio loading. |

No board was flashed. Physical travel, power, stopping time, live microphone quality, audible playback and live cloud transcription require separate verification. The [previous verification](https://github.com/zoghby-ctrl/AI-Mobile-Robot/blob/f5ffc79bd08d79fcd9b211d5f9c836e063e9a1fe/docs/software-release/qa-verification-record.md) records earlier board builds.

## Case results

| Case ID | Observation | Result |
| --- | --- | --- |
| `env-checkout` | Tested commit and clean checkout | PASS |
| `py-demo-unit` | Demo unit tests | PASS |
| `py-scenarios` | Egyptian Arabic scenario fixtures (offline) | PASS |
| `py-blackbox-fixture` | Black-box checks on the fixture server | PASS |
| `py-sim-unit` | Simulator unit tests | PASS |
| `py-sim-demo` | Simulator HTTP rehearsal | PASS |
| `py-agent-unit` | Q&A unit tests | PASS |
| `py-agent-smoke` | Q&A smoke check (fallback, delayed service) | PASS |
| `py-intent` | Intent parser tests (ambiguous text, STOP) | PASS |
| `py-dashboard-unit` | Dashboard tests | PASS |
| `py-vision-unit` | Vision tests | PASS |
| `py-vision-ok` | Vision preview · OK state | PASS |
| `py-vision-stale` | Vision preview · OK then STALE, marker hidden | PASS |
| `py-vision-missing` | Vision preview · ABSENT state | PASS |
| `py-gesture-valid` | Gesture timeline checker accepts the valid sample | PASS |
| `py-gesture-invalid` | Gesture timeline checker rejects the invalid sample (negative control) | PASS |
| `py-gesture-unit` | Gesture checker unit tests | PASS |
| `py-stt` | Speech-to-text fixture tests | PASS |
| `py-tts-unit` | Speech output tests (WAV format, hashes) | PASS |
| `py-tts-success` | Generated audio caption recovery · success | PASS |
| `py-tts-synthesis-failure` | Generated audio caption recovery · synthesis-failure | PASS |
| `py-tts-playback-failure` | Generated audio caption recovery · playback-failure | PASS |
| `py-runner-self` | Final-round runner self-test | PASS |
| `preflight` | Offline startup and port checks | PASS |
| `print-set` | Print manifest and STL dimensions | PASS |
| `robot-voice` | Voice controller and fallback | PASS |
| `scenario-tests` | Scenario validator tests | PASS |
| `vision-recovery` | Fresh frame after a stale feed | PASS |
| `hosted-demo` | Hosted build, simulator and speech endpoint | PASS |
| `node-conversation` | Hands-free microphone turn taking | PASS |
| `node-face` | Web Serial OLED synchronization | PASS |
| `node-audit` | Protocol audit tests | PASS |
| `node-test` | Protocol fixtures and schema | PASS |
| `cpp-build` | C++ host build | PASS |
| `cpp-control` | Drive STOP, expiry and heartbeat parity | PASS |
| `cpp-expr-run` | Export face contact sheet, frames and gestures | PASS |
| `cpp-expr-six` | All six expressions plus both gestures exported, nonempty | PASS |
| `cpp-expr-blink` | Idle blink · IDLE frames are not all identical | PASS |
| `cpp-sheet` | Contact sheet with all six expression labels | PASS |
| `cpp-gesture-timeline` | Exported gesture timeline passes the checker | PASS |
| `builtin-wave` | Built-in mode, fixture 'wave' replayed over HTTP | PASS |
| `builtin-smile` | Built-in mode, fixture 'smile' replayed over HTTP | PASS |
| `builtin-explicit-stop` | Built-in mode, fixture 'explicit-stop' replayed over HTTP | PASS |
| `builtin-negated-motion` | Built-in mode, fixture 'negated-motion' replayed over HTTP | PASS |
| `builtin-project-question` | Built-in mode, fixture 'project-question' replayed over HTTP | PASS |
| `builtin-unknown-question` | Built-in mode, fixture 'unknown-question' replayed over HTTP | PASS |
| `builtin-chat-timeout-recovery` | Built-in mode, fixture 'chat-timeout-recovery' replayed over HTTP | PASS |
| `builtin-link-loss-recovery` | Built-in mode, fixture 'link-loss-recovery' replayed over HTTP | PASS |
| `builtin-startup` | Built-in mode startup is simulated, stopped, offline chat | PASS |
| `builtin-stop-button` | Built-in mode · Stop button stops motion before the watchdog | PASS |
| `builtin-ambiguous` | Built-in mode · ambiguous Arabic text asks for clarification, sends nothing | PASS |
| `loop-blackbox` | Black-box checks against the real simulator (fresh) | PASS |
| `loop-connect` | Loopback mode · demo connects to the simulator | PASS |
| `loop-wave` | Loopback mode · wave accepted, wheels stopped | PASS |
| `loop-ambiguous` | Loopback mode · ambiguous text sends no command | PASS |
| `loop-fallback` | Loopback mode · chat fallback, then recovery | PASS |
| `loop-stop-typed` | Loopback mode · typed STOP | PASS |
| `loop-stop-button` | Loopback mode · Stop button | PASS |
| `loop-outage` | Loopback mode · simulator outage and recovery | PASS |
| `loop-link-loss` | Loopback mode · heartbeat loss stops motion, recovery does not resume it | PASS |
| `dash-sample-states` | Dashboard sample mode cycles through every sample state | PASS |
| `dash-sample-limits` | Dashboard sample speeds stay within the v1 protocol limits | PASS |
| `dash-live` | Dashboard live mode · connected, disconnected, recovered | PASS |
