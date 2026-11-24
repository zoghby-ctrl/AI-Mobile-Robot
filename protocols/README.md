# Version 1 laptop protocol

This directory is the shared contract for simulator, desktop/controller and integration owners before hardware connection. `robot-messages.schema.json` defines syntax; `fixtures/scenarios.json` defines responses and state transitions. `contract.mjs` is a deterministic fixture oracle with injected clocks, not a simulator server or firmware implementation. Movement is simulated only. Review is due **Sunday, 22 November 2026 at 20:00 Africa/Cairo**; the lead must review before merge.

## Local HTTP interface

Bind to `127.0.0.1`; default simulator port is **8765**, configurable by its implementation. Examples use `http://127.0.0.1:8765`. This is the laptop demo transport. Decide physical ESP32 transport during integration. No board, pin, sensor, encoder, battery, audio or camera decisions belong to this API.

| Endpoint | Request | Success |
| --- | --- | --- |
| `POST /heartbeat` | `Content-Type: application/json`, exactly `{}` | HTTP 200, `{"accepted":true,"reason":null}` |
| `POST /command` | JSON v1 command envelope from the schema | HTTP 200, same acknowledgement |
| `GET /status` | No request body | HTTP 200, status object below |

Startup telemetry (all keys required in the response):

```json
{"simulated":true,"heartbeat_ok":false,"moving":false,"linear_mps":0.0,"angular_rps":0.0,"last_action":null,"last_seq":null,"emotion":"idle"}
```

`last_action` is the most recently accepted action, including stop. `last_seq` tracks only accepted non-stop commands. Watchdog/TTL stops retain both fields; they do not fabricate command actions. `moving` means either commanded speed is nonzero. This status object intentionally uses the issue's exact fields, with no telemetry version/sequence/timestamp envelope added from the older draft README. It reports simulated commanded state, not measured hardware state.

## Command syntax, units and supported subset

Every command requires `version: 1`, integer `seq >= 0`, integer `timestamp_ms >= 0`, integer `expires_ms` from **1 through 2000**, and `action`. No extra properties are permitted. `timestamp_ms` is Unix milliseconds; `expires_ms` is a relative lifetime in milliseconds. Optional `confidence` is a unitless number from 0 through 1, with no demo rejection threshold.

Only the action's listed arguments may appear, alongside envelope fields and optional confidence. A missing argument is invalid, even when zero might seem a useful default. Bounds are inclusive. Zero speeds are valid.

| Action | Required arguments | Demo behavior |
| --- | --- | --- |
| `stop` | None | Immediately zero both speeds; preserve `last_seq` |
| `move` | `linear_mps`: -0.25 through 0.25 metres/second | Replace velocity with `(linear_mps, 0)` |
| `turn` | `angular_rps`: -0.8 through 0.8 radians/second | Replace velocity with `(0, angular_rps)` |
| `gesture` | `gesture`: `wave`, `greeting`, `none` | Accept these three values; other gestures invalid |
| `set_emotion` | `emotion`: `idle`, `happy`, `thinking`, `confused`, `alert`, `sad` | Update emotion |
| `look` | `pan_deg`: -60 through 60 degrees, `tilt_deg`: -30 through 30 degrees | Reserved; runtime rejection |
| `speak` | `text`: string, at most 240 characters | Reserved; runtime rejection |

The supplied draft's action names and numeric limits are preserved. Following the audit requirement, the gesture enum is restricted to `wave`, `greeting` and `none`; the draft's `point` value now returns HTTP 400 `invalid_command`. `look` requires both angles; `speak` retains the draft's allowance for an empty string. The cross-action exclusions and required look angles are review decisions below. There is no raw PWM command. The remaining actions `look` and `speak` are reserved for later.

## Runtime order and clocks

At each ingress, apply due watchdog/TTL transitions first, then:

1. Parse JSON. Malformed JSON returns HTTP 400 with `invalid_json`.
2. Validate heartbeat body or command schema. Failure returns HTTP 400 with `invalid_heartbeat` or `invalid_command`. Unknown actions, missing arguments, extra fields and out-of-range values are syntax failures. Even stop must pass the entire schema.
3. A valid stop immediately sets both speeds to zero, sets `moving=false`, clears the active motion deadline and records `last_action="stop"`. Accept it regardless of Unix age, future timestamp, heartbeat or sequence, and never advance `last_seq`.
4. Reject reserved actions `look` and `speak` with HTTP 409, `unsupported_action`.
5. For supported non-stop commands, require `seq > last_seq` when `last_seq` is not null. Equal and lower values return HTTP 409, `duplicate_seq`.
6. For **move and turn**, reject `timestamp_ms > unix_now_ms` with `future_command`. Compute `remaining_ms = expires_ms - (unix_now_ms - timestamp_ms)`; reject `remaining_ms <= 0` with `expired_command`. Require a heartbeat age strictly less than 1000 ms or return `heartbeat_timeout`. These are HTTP 409 runtime failures, even though their JSON passes the schema.
7. Apply accepted non-stop action and update `last_action` and `last_seq`. For motion, replace the velocity pair and set `motion_deadline = monotonic_now_ms + remaining_ms`.

All POST rejections use `{"accepted":false,"reason":"reason-code"}`. The order above resolves overlapping failures: a duplicate stale move reports `duplicate_seq`. Rejection never updates sequence, action, emotion, heartbeat or motion deadline. Time passing can independently stop motion before a rejected request is evaluated. A valid heartbeat updates only heartbeat health and its receive time; it never resets sequence or restarts motion.

The PC stamps commands with Unix milliseconds (for example `Date.now()`) at send time. The receiving simulator/controller samples Unix and monotonic clocks together at ingress, uses Unix time once to determine remaining TTL, then schedules the stop against its monotonic clock. Never compare a Unix timestamp directly with a monotonic timestamp, and never recalculate accepted motion expiry from wall time. Later wall clock jumps cannot extend or shorten that deadline. There is no future timestamp tolerance in this demo.

The simulator/controller must enforce timers even with no incoming requests: zero both speeds as soon as motion TTL expires or heartbeat age reaches **1000 ms**. Check due timers before handling simultaneous requests, so a heartbeat arriving at the expiry boundary cannot revive old motion. An accepted zero-speed move/turn also zeros the other velocity. Gestures and emotion changes neither change the velocity pair nor extend the motion deadline. A new motion command is required after heartbeat recovery or TTL expiry.

Send PC heartbeats from an independent timer at roughly **250 ms**, including while waiting on planner/model work; do not couple them to inference completion. The 1000 ms watchdog is a simulation setting, not an approved hardware watchdog. For this pass, freshness and heartbeat gates apply only to move/turn. Supported gestures/emotions remain subject to sequence checks, including while disconnected; they cannot start or refresh motion. Owners must review this explicit interpretation before extending it to hardware.

## Sequence reset and sender restart

One demo sender owns the nonnegative sequence stream. Read `/status` and use a value greater than `last_seq` (`0` is allowed when null). Gaps are allowed; rejected requests and stops consume no sequence. On sender restart or heartbeat reconnection, read status and continue above the existing sequence. Do not reset sequence on stop, expiry, disconnect or heartbeat recovery. Simulator process restart creates a new session with the exact startup state and `last_seq=null`. No reset endpoint, wraparound or multi-sender arbitration is defined. After restart, delayed traffic cannot be separated by session ID in v1; retain motion age checks and review session identity before physical deployment.

## Shared fixtures and replay

`fixtures/scenarios.json` is the common input for every module. Each scenario starts in startup state; its steps share state. Each step supplies method, path, JSON `body` (or malformed `raw_body`), fixed `unix_ms` and `monotonic_ms`, expected HTTP status, exact response body, and complete expected `/status` after the step. Every step explicitly includes `expected.accepted`, `expected.reason` (null on success), and `expected.state_changes`: each changed field has `from` and `to` values; `{}` means no state change since the preceding step or startup. These three fields are fixture metadata, not additional wire-response fields. For GET, accepted means the status request succeeded. Command steps carry `schema_valid` separately from runtime acceptance. GET bodies are telemetry; POST bodies are acknowledgements. Fixed clocks make stale/duplicate and timer behavior deterministic. Do not send these historic timestamps to a live server and expect acceptance. Production implementations need their own autonomous timers; the replay oracle advances due timers when the injected clock advances.

Coverage includes heartbeat, stop, wave, move, turn, emotion, unknown action, missing speed/gesture, out-of-range speed, stale/future/duplicate commands, reserved actions, malformed JSON, stop overrides, sequence reuse/restart, exact watchdog/TTL boundaries and wall clock jumps. The fixture oracle has no network or hardware dependency.

Requirements: Node.js 18 or newer and npm. All package metadata, lockfile, dependencies, fixtures and scripts stay under `protocols/`:

```sh
cd protocols
npm ci
npm test
npm run audit
```

Ajv validates Draft 2020-12. The checks compare each fixture's exact acknowledgement and state to the oracle and independently exercise required fields and original draft bounds. They do not certify a simulator/controller that has not yet implemented this contract.

Commit `package-lock.json` alongside `package.json` so `npm ci` can recreate the exact dependencies. The protocol `.gitignore` ignores only `node_modules/`; keep local caches and generated review artifacts outside the reviewable source files. `npm ci` performs the clean dependency install itself.

The audit uses the first locally available common base from `origin/main` or `main`, resolved with `git merge-base`. It scope-checks the changes from that merge base to HEAD, staged changes, unstaged changes and untracked files. Rename detection is disabled so both old and new paths are checked. Pre-existing files elsewhere on main do not fail scope validation. Content checks cover all tracked/unignored files under `protocols/`, require the schema, fixtures, documentation, scripts and lockfile, and reject tracked `node_modules/`. A checkout with commits but no common main base fails with an explicit diagnostic; an unborn repository reports that only local changes were checked and that PR scope against main remains unverified. The audit never fetches, stages or writes Git state.

Run the audit regression checks without creating commits or changing Git state:

```sh
node --test audit.test.mjs
```

Once the simulator owner runs a local server, basic HTTP probes are:

```sh
curl http://127.0.0.1:8765/status
curl -H "Content-Type: application/json" -d "{}" http://127.0.0.1:8765/heartbeat
```

For live command examples, copy a command body from the shared fixtures, set `timestamp_ms` to current Unix milliseconds, and set `seq` beyond `/status.last_seq`. For stop, keep the complete envelope even though freshness and sequence are bypassed. Use an independent heartbeat sender for motion; the single curl heartbeat is only a probe. No simulator is supplied in this protocol PR.

## Required review

Request review from simulator, controller/firmware and integration owners, plus the project lead. Each owner should replay the same fixtures and confirm response codes and state transitions before hardware connection. Record actual review requests and approvals in the PR; this document does not imply they occurred.

Decisions for review: reject unrelated action arguments; require both reserved look angles; apply motion freshness/heartbeat gates only to move/turn; replace rather than combine linear and angular speeds; retain last_action on automatic stops; reset sequence only on simulator restart; and use the rejection precedence above. The three-value gesture enum follows the user's audit requirement. No changes to shared files or dependencies are needed. Any later shared change must be agreed in the issue and submitted by its file owner. Keep keys, weights and private recordings out of Git. Wait for lead review before merging.

Conditional validation follows the [JSON Schema conditional validation reference](https://json-schema.org/understanding-json-schema/reference/conditionals).
