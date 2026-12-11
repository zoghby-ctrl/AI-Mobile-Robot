# Final offline regression (issue #58)

One command runs the whole laptop-only regression from a clean checkout and writes a report with the tested commit, exact commands, environment, observed output and a PASS / FAIL / PENDING verdict for every case. It reuses the repo's existing checks and adds only what the final round needs. Python 3.11+ and the standard library are enough. Node.js 18+, a C++17 compiler (g++, clang++ or CMake) and `pytest` unlock the optional groups; if one is missing, its cases are reported as PENDING, never as passed.

## Run

Commit your work first, because a dirty tree is a failure unless you pass `--allow-dirty`. From the repository root:

```powershell
python pc/qa/final_round/run_final_regression.py
```

POSIX shell:

```sh
python3 pc/qa/final_round/run_final_regression.py
```

Options: `--skip-live` (no servers), `--strict` (PENDING makes the exit code 1), `--out DIR`. Exit code 0 means no FAIL, 1 means at least one FAIL. The run takes about two minutes. Reports go to `pc/qa/final_round/reports/final-regression-<time>/report.md` and `report.json`. That folder is ignored by Git. Attach `report.md` to the PR and send it to the release owner.

## What is covered

| Group | Cases |
| --- | --- |
| Setup | Tested commit recorded, working tree clean. |
| Existing checks | Demo, simulator, black-box (fixture and real simulator), Q&A, intent, dashboard, vision, gesture checker, speech input and output, protocol contract (`npm ci`, `npm test`), C++ drive controller. |
| Built-in mode | Startup, every case in `pc/demo_scenarios/scenarios.json` replayed over the demo's HTTP API (wave, smile, typed STOP, ambiguous text, project and unknown questions, chat fallback and recovery, link loss and recovery), Stop button, ambiguous text. |
| Loopback mode | Real simulator on a free port plus `pc.demo --simulator-port`: connect, wave, ambiguous text, chat fallback and recovery, typed STOP, Stop button, simulator outage and recovery, heartbeat loss and recovery. |
| Dashboard and vision | Sample frames all appear, sample speeds stay within the v1 limits, live mode connected, disconnected and recovered. Vision OK, STALE and ABSENT states. |
| Expressions and audio | C++ preview builds, six expressions and both gestures exported, idle blink frames differ, gesture timeline accepted. Generated audio success, synthesis failure and playback failure. |
| New final-round paths | #45 preflight, #49 contact sheet, #53 vision recovery, #55 STOP parity, #56 link errors. Each is PENDING until its files land in the checkout, then the runner uses its tests or asks for a case to be added. |

## Reading a verdict

- **PASS**: the command or observation matched. The report shows the output tail.
- **FAIL**: something observed differs from the contract. The report lists the smallest reproduction. File it against the final-round issue that owns the path.
- **PENDING**: not verified, with the reason (missing tool, work not merged, or no git).

The runner never edits files outside `pc/qa/final_round/`, builds into a temporary folder and stops every server it starts.

`npm run audit` is deliberately not part of the run. It is the protocol PR's scope check and fails on any branch that changes files outside `protocols/`.
