#pragma once

#include <cstdint>
#include "clock.hpp"
#include "command.hpp"
#include "drive_config.hpp"
#include "drive_output.hpp"
#include "drive_state.hpp"

using namespace std;

class DriveController {
public:
    DriveController(const Clock& clock, DriveOutput& output,
                    DriveConfig config = DriveConfig());

    void onHeartbeat();
    void onCommand(const Command& command);
    void setHazard(bool active);
    void update();

    // state() == Moving means "a command is active and the watchdog is armed".
    // Use isMoving() for the status "moving" value: it is false for an accepted
    // zero-speed command.
    DriveState state() const;
    StopReason lastStopReason() const;
    bool isMoving() const;
    double commandedLinearMps() const;
    double commandedAngularRps() const;

private:
    bool heartbeatHealthy(int64_t now_ms) const;
    void applyTimeouts(int64_t now_ms);
    void stopWheels(StopReason reason);
    double clampValue(double value, double limit) const;

    const Clock& clock_;
    DriveOutput& output_;
    DriveConfig config_;

    DriveState state_ = DriveState::Stopped;
    StopReason last_stop_reason_ = StopReason::Startup;

    bool heartbeat_seen_ = false;
    int64_t last_heartbeat_ms_ = 0;

    bool has_seq_ = false;
    int64_t last_seq_ = 0;

    int64_t command_expires_at_ms_ = 0;
    bool hazard_ = false;

    double commanded_linear_mps_ = 0.0;
    double commanded_angular_rps_ = 0.0;
};