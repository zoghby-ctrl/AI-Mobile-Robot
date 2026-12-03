# Commit message

Add intent regression tests and reject quoted commands

Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01UeZrbcz3YQRPUEMbPaGjQX

# Pull request

Title: Add intent regression tests and reject quoted commands

Closes #50

## What changed?
- Added a decision table with full result checks, command-routing checks and voice fixture transcript checks.
- Quoted commands now ask for clarification instead of running.
- `لو سمحت` and `من فضلك` are accepted around a supported command.
- A supported command joined with `وبعدين`, and `اعمل الحركة دي`, ask for clarification.
- Added `pc/intent/README.md` listing which examples may reach the simulator.

## How did you check it?
- `python -m pytest pc/intent -q`
- `python -m pytest pc/intent pc/demo pc/voice -q`
- `python -m unittest discover -s pc/demo -p "test_*.py" -v`
- `python pc/qa/blackbox_check.py --use-fixture`

Results: PASTE YOUR LAPTOP RESULTS HERE

## Hardware / interface assumptions
Laptop only. The result shape and v1 actions are unchanged.

## Safety impact
- [ ] No change to motion, power, or safety behavior
- [ ] Safety-related change; relevant owner reviewed

This changes STOP wording: quoted STOP and "X then STOP" do not run STOP; polite STOP now does. Please tick the second box once the owner has reviewed it.

## Checklist
- [ ] I understand and can explain this change
- [ ] No secrets, private recordings, model weights, or generated files are included
- [ ] Docs/protocol updated if an interface changed (no interface change)

## Open points for the lead
- Should "wave, then stop" stop immediately instead of asking?
- Expected results were not checked against issues #24 and #46.

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01UeZrbcz3YQRPUEMbPaGjQX

# Message to the demo and QA owners

I added the intent fixtures for #50. The command and no-command examples are in `pc/intent/README.md`, and the tests are in `pc/intent/tests/test_regressions.py` (on branch `feat/50-intent-regressions`). Please check the examples before the final rehearsal. "Wave, then stop" currently asks for clarification and does not stop.
