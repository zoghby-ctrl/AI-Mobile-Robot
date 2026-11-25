# Drive safety controller (host build)

A small C++17 state machine that decides when the wheels may move. It runs on a laptop with a fake clock and a fake motor. It uses no Arduino libraries, Wi-Fi, GPIO or pin numbers.

## Build and run

From the repository root:


g++ -std=c++17 -Wall -Wextra firmware/main-controller/control/host_exercise.cpp firmware/main-controller/control/drive_controller.cpp -o ../host_exercise.exe
../host_exercise.exe


The program is saved outside the repository so no build output is committed. On Linux or Mac, use `-o ../host_exercise` and run `../host_exercise`. The program exits with code 0 only if every automated check passes.

## What the exercise shows

Each line prints the state, whether the robot is moving, the last stop reason and the last speeds written to the fake motor:

1. Startup: wheels at zero.
2. Valid move after a heartbeat.
3. Replayed `seq`: ignored.
4. Command expired: stop.
5. New move.
6. Explicit stop.
7. Old `seq` after a stop: ignored.
8. New `seq`: accepted.
9. Heartbeat and a new move.
10. Heartbeat lost: stop, even though the command had time left.
11. Command without a healthy heartbeat: refused.
12. Fresh heartbeat and command: motion resumes.
13. Fake hazard turns on: stop.
14. Move while the hazard is on: refused.
15. Hazard off and a valid command: motion resumes.

After these 15 lines, four automated checks print PASS or FAIL:

- Check A: a late heartbeat that arrives before `update()` does not hide a timeout. The wheels go to zero with `HeartbeatLost` and stay stopped until a fresh valid command arrives.
- Check B: a heartbeat exactly 1000 ms old is expired. The previous move stops immediately, a second move is refused, and reconnecting with a fresh heartbeat and command works.
- Check C: an accepted zero-speed move writes zero to the fake motor and is reported as stationary.
- Check D: a heartbeat arriving at the command deadline stops that command immediately.

## Rules

- Wheels start at zero.
- `Stop` takes effect immediately. It needs no heartbeat and does not change the sequence.
- A move or turn needs a healthy heartbeat (the last one is less than 1000 ms old; exactly 1000 ms counts as expired), no hazard, a `seq` bigger than the last accepted one, and time left on its TTL.
- Refused commands do not change the last accepted `seq`.
- An active command stops when its TTL runs out, when the heartbeat is lost, or when the hazard turns on.
- The controller checks motion expiry and heartbeat loss before it handles a new command or records a heartbeat.
- After any stop, only a new valid command with a healthy heartbeat can restart motion.
- Speeds are clamped to the limits in `drive_config.hpp`. A NaN speed becomes zero.
- `state() == Moving` means a command is active and the watchdog is armed. `isMoving()`, `commandedLinearMps()` and `commandedAngularRps()` are what integration should report as `moving` and the speeds. An accepted zero-speed command is stationary.

## Files

- `drive_output.hpp`: interface the controller uses to set wheel speeds.
- `fake_drive_output.hpp`: fake motor that records every requested speed.
- `clock.hpp`: monotonic clock interface and a fake clock.
- `command.hpp`: already parsed and validated command with `seq` and remaining TTL.
- `drive_config.hpp`: speed limits and heartbeat timeout.
- `drive_state.hpp`: states and stop reasons.
- `drive_controller.hpp` / `.cpp`: the controller.
- `host_exercise.cpp`: the demonstration program and automated checks.

## Boundary for a future motor adapter

The controller only talks to two interfaces:

- `DriveOutput::setSpeeds(linear_mps, angular_rps)`: a real adapter implements this and turns the speeds into motor commands.
- `Clock::nowMs()`: a real adapter provides a monotonic millisecond timer that never jumps backwards.

The adapter owns hardware, pins, driver libraries and transport. The simulator or transport layer owns HTTP, JSON parsing, Unix timestamps and computing the remaining TTL. It then calls `onCommand`, `onHeartbeat` and `setHazard`. Something must also call `update()` often, for example every loop or every 10 to 20 ms, so expiry and heartbeat loss are handled even when no messages arrive.

## Still to measure on the assembled robot

- The real speed and turn limits (0.25 m/s and 0.8 rad/s come from the schema, not from measurement).
- Whether the heartbeat timeout of 1000 ms and the 250 ms heartbeat period suit the real link.
- How quickly the motors actually stop after a zero command, and whether stopping needs a brake or a ramp.
- The smallest speed at which the wheels really move.
- How often `update()` can be called on the target.
- Which sensors raise the hazard flag, and how fast.
- That the target clock is monotonic.