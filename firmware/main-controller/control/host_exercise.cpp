#include <iostream>
#include <string>
#include "drive_controller.hpp"
#include "fake_drive_output.hpp"

using namespace std;

int g_failures = 0;

const char* toText(DriveState s) {
    switch (s) {
        case DriveState::Stopped: return "Stopped";
        case DriveState::Moving:  return "Moving";
    }
    return "Unknown";
}

const char* toText(StopReason r) {
    switch (r) {
        case StopReason::Startup:        return "Startup";
        case StopReason::ExplicitStop:   return "ExplicitStop";
        case StopReason::CommandExpired: return "CommandExpired";
        case StopReason::HeartbeatLost:  return "HeartbeatLost";
        case StopReason::Hazard:         return "Hazard";
    }
    return "Unknown";
}

void show(const string& label, const DriveController& controller,
          const FakeDriveOutput& motor) {
    const SpeedRecord& last = motor.history.back();
    cout << label
         << " | state=" << toText(controller.state())
         << " | moving=" << (controller.isMoving() ? "yes" : "no")
         << " | last stop reason=" << toText(controller.lastStopReason())
         << " | wheels=(" << last.linear_mps << ", " << last.angular_rps << ")"
         << endl;
}

void check(bool ok, const string& what) {
    cout << (ok ? "  PASS: " : "  FAIL: ") << what << endl;
    if (!ok) ++g_failures;
}

// A heartbeat that arrives late, before update(), must not hide the timeout.
void lateHeartbeatCheck() {
    cout << "Check A: late heartbeat does not hide a timeout" << endl;
    FakeClock clock;
    FakeDriveOutput motor;
    DriveController controller(clock, motor);

    controller.onHeartbeat();
    controller.onCommand({CommandType::Move, 1, 2000, 0.2, 0.0});
    check(controller.state() == DriveState::Moving, "2000 ms move accepted");

    clock.advance(1001);       // heartbeat gap longer than 1000 ms
    controller.onHeartbeat();  // new heartbeat arrives before the next update

    check(motor.isStopped(), "wheels are zero");
    check(controller.state() == DriveState::Stopped, "state is Stopped");
    check(controller.lastStopReason() == StopReason::HeartbeatLost,
          "reason is HeartbeatLost");

    clock.advance(100);
    controller.update();
    check(controller.state() == DriveState::Stopped && motor.isStopped(),
          "stays stopped with no new command");

    controller.onCommand({CommandType::Move, 1, 2000, 0.2, 0.0});
    check(motor.isStopped(), "old seq is refused");

    controller.onCommand({CommandType::Move, 2, 2000, 0.2, 0.0});
    check(controller.isMoving() && !motor.isStopped(),
          "fresh valid command restarts motion");
}

// Exactly 1000 ms of silence is expired, and reconnecting works afterwards.
void exactCutoffCheck() {
    cout << "Check B: heartbeat cutoff at exactly 1000 ms" << endl;
    FakeClock clock;
    FakeDriveOutput motor;
    DriveController controller(clock, motor);

    controller.onHeartbeat();
    controller.onCommand({CommandType::Move, 1, 2000, 0.2, 0.0});

    clock.advance(999);
    controller.update();
    check(controller.state() == DriveState::Moving,
          "999 ms after heartbeat: still moving");

    clock.advance(1);  // exactly 1000 ms
    controller.onCommand({CommandType::Move, 2, 2000, 0.1, 0.0});
    check(motor.isStopped() &&
              controller.lastStopReason() == StopReason::HeartbeatLost,
          "1000 ms: previous move stopped and second move refused immediately");

    controller.onHeartbeat();
    controller.onCommand({CommandType::Move, 2, 2000, 0.1, 0.0});
    check(controller.isMoving() && motor.history.back().linear_mps == 0.1,
          "reconnect: fresh heartbeat + command accepted");
}

// An accepted zero-speed command is reported as stationary.
void zeroSpeedCheck() {
    cout << "Check C: zero-speed move is reported as stationary" << endl;
    FakeClock clock;
    FakeDriveOutput motor;
    DriveController controller(clock, motor);

    controller.onHeartbeat();
    controller.onCommand({CommandType::Move, 1, 500, 0.0, 0.0});
    check(motor.isStopped(), "zero-speed move writes zero to the motor");
    check(!controller.isMoving(), "isMoving() is false");
    check(controller.commandedLinearMps() == 0.0 &&
              controller.commandedAngularRps() == 0.0,
          "commanded speeds are zero");

    controller.onCommand({CommandType::Move, 2, 500, 0.2, 0.0});
    check(controller.isMoving(), "non-zero move: isMoving() is true");

    controller.onCommand({CommandType::Stop, 0, 0, 0.0, 0.0});
    check(!controller.isMoving() && controller.commandedLinearMps() == 0.0,
          "stop: isMoving() is false and speeds are zero");
}

void expiryOnHeartbeatCheck() {
    cout << "Check D: command expiry on heartbeat arrival" << endl;
    FakeClock clock;
    FakeDriveOutput motor;
    DriveController controller(clock, motor);

    controller.onHeartbeat();
    controller.onCommand({CommandType::Move, 1, 500, 0.2, 0.0});
    check(controller.isMoving(), "500 ms move accepted");

    clock.advance(500);
    controller.onHeartbeat();
    check(motor.isStopped() && !controller.isMoving() &&
              controller.lastStopReason() == StopReason::CommandExpired,
          "500 ms: heartbeat stops the expired move immediately");
}

// Selected v1 drive steps from protocols/fixtures/scenarios.json. The caller
// owns schema validation and converts Unix age to a remaining TTL at ingress.
struct ParityTrial {
    FakeClock clock;
    FakeDriveOutput motor;
    DriveController drive{clock, motor};

    void expect(const string& step, double linear, double angular) const {
        if (motor.history.empty()) {
            check(false, step + " produced no motor output");
            return;
        }
        const auto& output = motor.history.back();
        cout << "  " << step << " @ " << clock.nowMs() << " ms"
             << " | expected=(" << linear << ", " << angular << ")"
             << " | command=(" << drive.commandedLinearMps() << ", "
             << drive.commandedAngularRps() << ")"
             << " | output=(" << output.linear_mps << ", " << output.angular_rps << ")\n";
        check(drive.commandedLinearMps() == linear && drive.commandedAngularRps() == angular &&
              output.linear_mps == linear && output.angular_rps == angular &&
              drive.isMoving() == (linear != 0.0 || angular != 0.0),
              step);
    }

    void advance(int ms) {
        clock.advance(ms);
        drive.update();  // Sample immediately afterwards, without a new request.
    }
};

void stopParityCheck() {
    cout << "Check E: v1 STOP and timeout parity\n";
    const int previousFailures = g_failures;
    ParityTrial stop;
    stop.expect("startup telemetry", 0, 0);
    check(stop.motor.history.size() == 1 &&
              stop.drive.state() == DriveState::Stopped &&
              stop.drive.lastStopReason() == StopReason::Startup,
          "startup writes one zero output and reports Startup");
    stop.drive.onHeartbeat();
    stop.drive.onCommand({CommandType::Turn, 4, 1000, 0, -0.8});
    stop.expect("valid turn", 0, -0.8);
    const auto beforeStop = stop.motor.history.size();
    stop.drive.onCommand({CommandType::Stop, 0, 0, 0, 0});
    stop.expect("stale low-seq stop while moving", 0, 0);
    check(stop.motor.history.size() == beforeStop + 1 &&
              stop.drive.state() == DriveState::Stopped &&
              stop.drive.lastStopReason() == StopReason::ExplicitStop,
          "STOP immediately writes a new zero output and reports ExplicitStop");
    stop.advance(1000);
    stop.drive.onCommand({CommandType::Stop, 99, 0, 0, 0});
    stop.drive.onHeartbeat();
    stop.drive.onCommand({CommandType::Move, 4, 1000, 0.1, 0});
    stop.expect("reconnect duplicate rejected", 0, 0);
    stop.drive.onCommand({CommandType::Move, 5, 1000, -0.25, 0});
    stop.expect("next seq succeeds despite stop seq 99", -0.25, 0);

    ParityTrial ttl;
    ttl.drive.onHeartbeat();
    ttl.drive.onCommand({CommandType::Turn, 1, 1000 - 800, 0, 0.4});
    ttl.advance(199);
    ttl.expect("aged turn before deadline", 0, 0.4);
    ttl.advance(1);
    ttl.expect("exact monotonic deadline halts both speeds", 0, 0);
    check(ttl.drive.lastStopReason() == StopReason::CommandExpired, "command expired");

    ParityTrial link;
    link.drive.onHeartbeat();
    link.drive.onCommand({CommandType::Move, 1, 2000, 0.1, 0});
    link.advance(999);
    link.expect("heartbeat healthy at 999 ms", 0.1, 0);
    link.advance(1);
    link.expect("heartbeat loss at 1000 ms halts movement", 0, 0);
    check(link.drive.lastStopReason() == StopReason::HeartbeatLost, "heartbeat expired");
    link.advance(1);
    link.drive.onHeartbeat();
    link.expect("heartbeat alone leaves output stopped", 0, 0);
    link.advance(1);
    link.expect("no latent movement", 0, 0);
    link.drive.onCommand({CommandType::Move, 2, 1000, 0.1, 0});
    link.expect("fresh command after recovery", 0.1, 0);

    cout << (g_failures == previousFailures ? "V1 STOP PARITY PASSED" : "V1 STOP PARITY FAILED")
         << endl;
}

int main() {
    FakeClock clock;
    FakeDriveOutput motor;
    DriveController controller(clock, motor);

    show("1. startup      ", controller, motor);

    controller.onHeartbeat();
    controller.onCommand({CommandType::Move, 1, 500, 0.2, 0.0});
    show("2. valid move   ", controller, motor);

    controller.onCommand({CommandType::Move, 1, 500, 0.1, 0.0});
    show("3. replay       ", controller, motor);

    clock.advance(500);
    controller.update();
    show("4. expired      ", controller, motor);

    controller.onCommand({CommandType::Move, 2, 500, 0.2, 0.0});
    show("5. new move     ", controller, motor);

    controller.onCommand({CommandType::Stop, 0, 0, 0.0, 0.0});
    show("6. stop         ", controller, motor);

    controller.onCommand({CommandType::Move, 2, 500, 0.2, 0.0});
    show("7. old seq      ", controller, motor);

    controller.onCommand({CommandType::Move, 3, 500, 0.15, 0.0});
    show("8. new seq      ", controller, motor);

    controller.onHeartbeat();
    controller.onCommand({CommandType::Move, 4, 2000, 0.2, 0.0});
    show("9. hb + move    ", controller, motor);

    clock.advance(1100);
    controller.update();
    show("10. hb lost     ", controller, motor);

    controller.onCommand({CommandType::Move, 5, 2000, 0.1, 0.0});
    show("11. no hb       ", controller, motor);

    controller.onHeartbeat();
    controller.onCommand({CommandType::Move, 5, 2000, 0.1, 0.0});
    show("12. recovered   ", controller, motor);

    controller.setHazard(true);
    show("13. hazard on   ", controller, motor);

    controller.onCommand({CommandType::Move, 6, 500, 0.1, 0.0});
    show("14. move+hazard ", controller, motor);

    controller.setHazard(false);
    controller.onCommand({CommandType::Move, 6, 500, 0.1, 0.0});
    show("15. hazard off  ", controller, motor);

    cout << endl;
    lateHeartbeatCheck();
    exactCutoffCheck();
    zeroSpeedCheck();
    expiryOnHeartbeatCheck();
    stopParityCheck();

    cout << endl
         << (g_failures == 0 ? "ALL CHECKS PASSED" : "SOME CHECKS FAILED")
         << endl;
    return g_failures == 0 ? 0 : 1;
}
