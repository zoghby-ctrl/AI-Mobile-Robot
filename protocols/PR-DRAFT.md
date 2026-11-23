# Define v1 command validation and shared laptop protocol fixtures

**Local draft only: no PR has been opened.** Replace the issue placeholder after the repository/issue URL is supplied. The workspace is an unborn `master` repository with no remote, commits or `main`; it cannot currently provide the required latest-main base or `feat/<issue-number>-protocol` branch. Do not present this as a review against upstream main until that base has been obtained and the changes reconciled with it.

Closes #<issue-number>

Missing action arguments in the supplied v1 draft could pass validation. Add required arguments per action and reject arguments belonging to other actions while preserving original action names and numeric constraints. Following the user's audit requirement, restrict the gesture enum to wave/greeting/none; point is now a schema violation (400). Keep reserved look/speak shapes in v1 and reject their execution in this demo (409).

Document the laptop loopback HTTP contract, Unix ingress checks, monotonic remaining TTL, heartbeat watchdog, sequence restart rules and immediate stop override. Share deterministic JSON cases with exact responses and telemetry so simulator, controller and integration owners can distinguish malformed JSON/commands (400), valid but rejected runtime commands (409), and accepted stops (200).

## Scope and diff

All additions are under `protocols/`:

- `robot-messages.schema.json`: supplied Draft 2020-12 properties plus descriptions and seven action conditionals requiring relevant arguments and forbidding unrelated ones.
- `fixtures/scenarios.json`: five scenarios, 54 replay steps with injected clocks, syntax validity, explicit acceptance/reason/status metadata, complete expected state and explicit field-by-field state changes. All nine required cases are tagged and enforced by verification.
- `README.md`: endpoint examples, units, runtime precedence, timers, restart semantics, review decisions and local run instructions.
- `contract.mjs` and `verify.mjs`: hardware-free executable oracle and independent schema checks.
- `audit.mjs`: repeatable file-scope, whitespace, credential-pattern and original-draft constraint checks.
- `package.json`, `package-lock.json`, `.gitignore`: protocol-local validator and reproducible setup; installed packages and cache excluded.

No shared dependency, hardware transport, wiring or other module is changed. Since upstream is unavailable, these are new local files rather than a verified diff against main.

## Commands and observed results

Run on 21 November 2026. Commands below ran from the repository root unless `cd protocols` is shown.

| Command | Observed result |
| --- | --- |
| `git status --short` / `git remote -v` | Initially no tracked or untracked source and no configured remote |
| `git log -5 --oneline` | Failed: current branch `master` has no commits |
| `npm.cmd install --prefix protocols --ignore-scripts --no-audit --no-fund` | Failed: npm attempted to read a root package.json that does not exist |
| `cd protocols; npm.cmd install --ignore-scripts --no-audit --no-fund --cache .npm-cache` | Sandbox network attempt failed with EACCES; retry with approved execution access succeeded, adding 5 packages |
| `cd protocols; npm.cmd test` | Sandbox attempt failed with Node EPERM resolving `C:\Users\hp`; retry with approved execution access passed: 54 fixture steps and 146 independent schema checks |
| `cd protocols; npm.cmd ci --ignore-scripts --no-audit --no-fund --cache .npm-cache` | Passed with approved execution access: 5 packages installed from lockfile |

The initial inline baseline comparison passed before the audit correction. The current reproducible audit checks all **13** properties against supplied `C:\Users\hp\Downloads\robot-messages.schema (1).json`, allowing only descriptions and the requested gesture-enum restriction; action names and numeric constraints are unchanged. The file-scope and whitespace check includes every reviewable source file, with installed packages, cache and local audit evidence excluded from Git.

After the clean install, `cd protocols; npm.cmd test` passed again with approved execution access: **54 fixture steps; 146 independent schema checks (Draft 2020-12)**. No real HTTP server or physical device was exercised: replay validates the protocol artifact and oracle, and downstream modules must implement and replay it themselves.

### Final audit commands and exact output

Run from `protocols/` in PowerShell, using approved execution access because the sandbox blocks Node path resolution:

```powershell
npm.cmd test
```

```text
> robot-protocol-contract@1.0.0 test
> node verify.mjs

PASS: 54 fixture steps; 149 independent schema checks (Draft 2020-12).
```

```powershell
npm.cmd run audit -- --draft "C:\Users\hp\Downloads\robot-messages.schema (1).json"
```

```text
> robot-protocol-contract@1.0.0 audit
> node audit.mjs --draft C:\Users\hp\Downloads\robot-messages.schema (1).json

PASS: 10 reviewable files, all inside protocols/; no trailing whitespace, credential-pattern matches or sensitive asset types.
PASS: all 13 draft properties audited; action names and numeric limits unchanged. Gesture enum restricted to wave/greeting/none as requested.
```

Both commands exited 0. Credential-pattern scanning supplements review of the source/JSON-only file list; it is not proof against every possible secret format. No keys, weights or private recordings were added. No files outside protocols/ were edited by this work; no reversion was necessary.

`git status` reports unborn master, protocols/ untracked, and nothing staged. `git diff` and `git diff --cached` have no output because untracked additions are not included. The local ignored `.audit/` directory contains full Git status/diff output and a separate full proposed-additions patch produced with `git diff --no-index -- NUL <path>` for each reviewable file. That patch compares additions against empty files; it is not a diff against upstream main. The patch is review evidence, not a source file for the PR.

## Review requests and assumptions

Review requests have **not** been sent: repository, issue and owner identities are pending. Request simulator, controller/firmware and integration owner review of the shared examples, plus lead review before merge. Do not merge automatically.

Owners must agree to the documented choices: cross-action argument exclusion, both look angles required, freshness/heartbeat checks limited to motion, velocity replacement rather than simultaneous axes, automatic stops preserving last_action, sequence reset only on simulator restart, and deterministic rejection precedence. The three-value gesture enum is an explicit user requirement. No session identifier or multi-sender behavior is added in v1. Keep board/pin and physical transport decisions for bring-up.

Deadline: Sunday, 22 November 2026, 20:00 Cairo time.
