# QA verification record

## 1. Author pre-check (not the teammate verification)

| Item | Value |
| --- | --- |
| Commit | `e5a01043ade8640dd21bd4c3f3e396e6d4d24301` |
| Environment | Linux sandbox, Python 3.12.3, Node 22.23.5, no internet, no pytest |
| Run on | 11 December 2026 |
| Re-run on the author's laptop | _Fill in: date, OS, Python version, result._ |

| Command | Result |
| --- | --- |
| `python -m unittest discover -s pc/demo -p "test_*.py" -v` | PASS, 5 tests |
| `python -m pc.demo_scenarios.validate` | PASS, 8 scenarios |
| `python pc/qa/blackbox_check.py --use-fixture` | PASS, 6/6 |
| `python -m unittest discover -s pc/simulator -v` | PASS, 18 tests |
| `python pc/simulator/demo.py` | PASS, `ALL CHECKS PASSED` |
| `python -m unittest discover -s pc/dashboard/tests -v` | PASS, 24 tests |
| `python -m unittest discover -s pc/vision/tests -t . -v` | PASS, 18 tests |
| `python -m pc.vision --duration 3` | PASS, `[OK]` lines at about 15 fps |
| `python -m unittest discover -s pc/agent -v` | PASS, 10 tests |
| `python pc/agent/demo_smoke.py` | PASS, fallback replies printed |
| `python -B -m unittest discover -s pc/voice/tts -p "test_*.py" -v` | PASS, 17 tests |
| `python -m unittest discover -s pc/gesture_check` | PASS, 6 tests |
| `node --test protocols/audit.test.mjs` | PASS, 14 of 14 |
| `node protocols/verify.mjs` | NOT RUN: `ajv` not installed (needs `npm ci` and internet) |
| `python -m pytest pc/intent -q` | NOT RUN: `pytest` not installed |
| `python -m pytest pc/voice/stt/tests -q` | NOT RUN: `pytest` not installed |
| Manual browser walkthrough | NOT RUN by the author in this check; see section 2 |

## 2. Teammate clean-checkout run

Follow the [release guide](README.md) from a fresh clone. Do not reuse an existing working copy.

| Item | Value |
| --- | --- |
| Teammate | _GitHub username_ |
| Date and OS | _ _ |
| Python version | _ _ |
| Commit checked out | _hash, must match the manifest_ |

| Step | Observed output | Pass or fail |
| --- | --- | --- |
| Three required checks | _ _ | _ _ |
| Typed step 1 (wave) | _ _ | _ _ |
| Typed step 2 (smile) | _ _ | _ _ |
| Typed step 3 (negated motion) | _ _ | _ _ |
| Typed step 4 (project question) | _ _ | _ _ |
| Typed step 5 (chat timeout and recovery) | _ _ | _ _ |
| Typed step 6 (link loss and reconnect) | _ _ | _ _ |
| Typed step 7 (explicit stop) | _ _ | _ _ |
| One recovery case from the guide (say which) | _ _ | _ _ |

Approved known issues: _None, or list each with the lead's approval link._

## 3. QA evidence links

| Issue | Checked PR | QA evidence |
| --- | --- | --- |
| #45 | _ _ | _ _ |
| #57 | _ _ | _ _ |
| #58 | _ _ | _ _ |
