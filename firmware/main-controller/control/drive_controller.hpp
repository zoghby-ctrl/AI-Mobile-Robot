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
DriveController(const Clock& clock,DriveOutput& output,DriveConfig config =DriveConfig());

    void onHeartbeat();
    void onCommand(const Command& command);
    void setHazard(bool active);
    void update();

    DriveState state() const;

    StopReason lastStopReason() const;

    private:
    bool heartbeatHealthy() const;
     void stopWheels(StopReason reason);
     double clampValue (double value,double limit) const;

     const Clock& clock_;

     DriveOutput &output_;

     DriveConfig config_;
// intialization
     DriveState state_=DriveState::stopped;
     StopReason last_stop_reason_= StopReason::Startup; 

     bool heartbeat_seen_=false;

     int64_t last_heartbeat_ms_=0;

   
    bool has_seq_ = false; //have i accepted any commands ?
    int64_t last_seq_ = 0;

    int64_t command_expires_at_ms_ = 0;
    bool hazard_ = false;

};