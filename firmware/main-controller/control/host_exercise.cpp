#include <iostream>
#include <string>
#include "drive_controller.hpp"
#include "fake_drive_output.hpp"

using namespace std;

const char* toText(DriveState s) {
    switch (s) {
        case DriveState::stopped: return "Stopped";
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
         << " | last stop reason=" << toText(controller.lastStopReason())
         << " | wheels=(" << last.linear_mps << ", " << last.angular_rps << ")"
         << endl;
}

int main() {
    FakeClock clock;
    FakeDriveOutput motor;
    DriveController controller(clock, motor);

    show("1. startup     ", controller, motor);

    controller.onHeartbeat();
    controller.onCommand({CommandType::Move, 1, 500, 0.2, 0.0});
    show("2. valid move  ", controller, motor);
    controller.onCommand({CommandType::Move, 1, 500, 0.1, 0.0});
    show("3. replay      ", controller, motor);

    clock.advance(500);
    controller.update();
    show("4. expired     ", controller, motor);
        controller.onCommand({CommandType::Move, 2, 500, 0.2, 0.0});
    show("5. new move    ", controller, motor);

    controller.onCommand({CommandType::Stop, 0, 0, 0.0, 0.0});
    show("6. stop        ", controller, motor);

    controller.onCommand({CommandType::Move, 2, 500, 0.2, 0.0});
    show("7. old seq     ", controller, motor);

    controller.onCommand({CommandType::Move, 3, 500, 0.15, 0.0});
    show("8. new seq     ", controller, motor);

      controller.onHeartbeat();
        controller.onCommand({CommandType::Move, 4, 2000, 0.2, 0.0});
        show("9. hb + move   ", controller, motor);
    
        clock.advance(1100);
        controller.update();
        show("10. hb lost    ", controller, motor);
    
        controller.onCommand({CommandType::Move, 5, 2000, 0.1, 0.0});
        show("11. no hb      ", controller, motor);
    
        controller.onHeartbeat();
        controller.onCommand({CommandType::Move, 5, 2000, 0.1, 0.0});
        show("12. recovered  ", controller, motor);
        
        controller.setHazard(true);
            show("13. hazard on  ", controller, motor);
        
            controller.onCommand({CommandType::Move, 6, 500, 0.1, 0.0});
            show("14. move+hazard", controller, motor);
        
            controller.setHazard(false);
            controller.onCommand({CommandType::Move, 6, 500, 0.1, 0.0});
            show("15. hazard off ", controller, motor);

    return 0;
}