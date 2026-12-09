# Issue #58: Run the final offline regression from a clean checkout

Copied from https://github.com/zoghby-ctrl/AI-Mobile-Robot/issues/58 for reference.

- Labels: `area:integration`, `phase:2`, `safety`
- Milestone: Round 2 Software (Final), due 13 December 2026
- Status when copied: Todo

## Round 2 Software (Final)

**Deadline**

Due Saturday, 12 December 2026 at 8:00 PM Cairo time.

**Working setup.** The deliverable and its checks run on a laptop using local software, the simulator or generated fixtures.

## Checkpoint

Deliver the software test evidence for the release package.

Earlier clean-checkout checks verified Round 1. A final regression run should cover the revised simulator paths, face and gesture previews, and failure recovery using the combined build.

## What to build

- Use the current Python demo, simulator and black-box checks from a clean checkout. Add a small test runner or checklist for the final scenario fixtures and report the tested commit and exact commands.
- Exercise both built-in and loopback demo modes. Check fallback, ambiguous text, STOP, link loss and recovery. Confirm sample dashboard and vision states and use the module checks for the previews and generated audio.
- Record pass, fail or pending per case with reproducible output. File focused findings against the relevant final-round work and attach the verified report to the release owner.

## Done when

An independent teammate can rerun the required laptop checks and repeat the final demo from the recorded commit. Every claim has an observed output or an explicit pending result.

## How this fits with the other issues

Use the existing work or fixtures from #31, #45, #48, #49, #53, #54, #55, #56, #57.

## Files and pull request

- This issue owns `pc/qa/final_round/**`. Start from the latest `main` on `feat/<issue-number>-offline-release-qa` and open one PR to `main`. Put `Closes #58` in the PR description.
- Follow CONTRIBUTING.md and request lead review. Include the exact test commands and results. Coordinate shared changes with the file owners.

## Prompt to paste into your AI coding tool

I am implementing this laptop-only AI-Mobile-Robot issue. Read CONTRIBUTING.md and use the full issue for scope and acceptance. Stay within my assigned paths and provide the diff for my review. Act as an independent release tester. Reuse the repo's current QA runner, v1 fixtures and the final demo cases, then add only the checks needed for the new paths. Test from a clean checkout with local fixtures and both simulator modes. Record exact commands, commit, environment, observed output and a clear verdict for each case. Report any failing path with the smallest reproducible example.
