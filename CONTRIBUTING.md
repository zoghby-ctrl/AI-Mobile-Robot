# Contributing

## Team rule

Everyone uses the shared GitHub repository for code, issues, documentation, and review. Do not push directly to `main`. Codespaces is optional; local VS Code plus GitHub Desktop or Git is the recommended setup. Firmware contributors should develop locally when flashing or using USB serial.

## A contribution in six steps

1. Choose or create an Issue with a clear owner and completion condition.
2. Create a branch such as `feat/42-head-pan` or `fix/57-command-timeout`.
3. Make a small, focused change and commit it with a descriptive message.
4. Push the branch and open a pull request to `main`.
5. Request one teammate review. Explain what changed and how it was checked.
6. Resolve feedback, merge, and delete the branch.

## Review expectations

- Keep each PR focused on one module or interface.
- Describe risks, hardware assumptions, and manual verification steps.
- Never approve your own PR.
- Changes to the message protocol, motor limits, watchdog, stop behavior, power handling, or safety need review from the relevant module owner and project lead.
- Do not include secrets, private audio/video, model files, or generated build outputs.

## AI-assisted coding

AI tools are welcome for explanation, implementation, and debugging. The contributor remains responsible for the code: understand it, be able to explain it, review the diff, and verify its behavior before opening a PR. Do not merge code that nobody on the team can explain.

## Branch naming

- `feat/<issue>-<short-name>` for a feature
- `fix/<issue>-<short-name>` for a correction
- `docs/<issue>-<short-name>` for documentation

## Interfaces first

Before independent modules are implemented, agree on `protocols/robot-messages.schema.json`, units, command expiry/timeout, servo angle limits, camera URL, audio chunk format, and stop semantics. Update the protocol docs when a message changes.
