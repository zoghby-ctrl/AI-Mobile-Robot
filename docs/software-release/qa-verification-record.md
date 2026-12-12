# Release verification

**61 passed · 0 failed · 0 pending** on 12 December 2026 in a clean Windows 11 checkout of [`096314b`](https://github.com/zoghby-ctrl/AI-Mobile-Robot/commit/096314bc185fa71a85aa1d8730e5c782a00900dd). Python 3.12.10, Node.js 24.18.0, CMake 4.3.0-rc2 and MSVC 19.38. A separate [Ubuntu run on the integration PR](https://github.com/zoghby-ctrl/AI-Mobile-Robot/actions/runs/48904085849) also passed 61/61.

The two incoming pull requests were checked together. The initial dashboard sample exceeded the v1 speed range. The previous release guide also described an earlier checkout, gave the wrong last command after a smile and skipped a moving state in the link-loss rehearsal. The [updated walkthrough](README.md#typed-demo-walkthrough) covers those transitions.

## Reproduce

Follow the [manifest](release-manifest.md) and [test setup](../../pc/qa/final_round/README.md), then run the exact command used for this report.

```sh
python pc/qa/final_round/run_final_regression.py --strict
```

The local runner writes `report.md` and `report.json` with full commands and observed output under `pc/qa/final_round/reports/`. The table below preserves case IDs, names and outcomes from the Windows JSON report. Machine paths and temporary ports are omitted. A single case can cover multiple tests.

## Additional observations

| Check | Evidence |
| --- | --- |
| [Startup #45](https://github.com/zoghby-ctrl/AI-Mobile-Robot/issues/45) | [Integration #76](https://github.com/zoghby-ctrl/AI-Mobile-Robot/pull/76) checks bundled assets and loopback startup, including a busy port. |
| [Rehearsal #57](https://github.com/zoghby-ctrl/AI-Mobile-Robot/pull/72) | The updated [browser view](robot-lab.png) was checked at 1440 × 900, 1280 × 720 and 390 × 844. Desktop checks covered view controls, wave, smile, clarification, fallback, both explicit stops and reconnection. |
| [Regression #58](https://github.com/zoghby-ctrl/AI-Mobile-Robot/pull/73) | The integrated runner passed its nine self-tests. The demo returned 13 unit tests, 8 scenarios and 6/6 fixture checks. |
| [Release guide #59](https://github.com/zoghby-ctrl/AI-Mobile-Robot/pull/74) | Clean local checkout and independent CI run complete. An independent teammate walkthrough and lead approval have yet to be recorded. |
| [Face preview #49](https://github.com/zoghby-ctrl/AI-Mobile-Robot/pull/75) | Standalone CTest passed 1/1 and the combined host build passed 2/2. Two exports of the [sheet](expressions.svg) matched byte for byte with 295 PBMs per export. |
| [Board builds](../../firmware/README.md#build) | RobotController compiled for SPI and I²C, and RobotCamera compiled for AI Thinker. These checks did not upload sketches. |
| [Speech](../../pc/robot_voice/README.md) | Eleven voice tests and four browser serial tests passed with simulated devices. Local speech files passed seven integrity checks. |

The physical drive is disconnected by design. These checks establish no measured stopping time, power margin, joint clearance, microphone quality or camera performance. A live model reply and cloud service were outside the automated suite.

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
