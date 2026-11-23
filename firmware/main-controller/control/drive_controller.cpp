#include "drive_controller.hpp"

DriveController::DriveController(const Clock& clock, DriveOutput& output, DriveConfig config): clock_(clock), output_(output), config_(config) {// the intialization of each will come there functions as from config_ it will give you the config  for parameter

    output_.setSpeeds(0.0, 0.0); // this is intializatin for fake motors that this will be 0 also
} // this is constructor of the drive controller

DriveState DriveController::state() const {
    return state_; // return the same type as the return funciton 
}

StopReason DriveController::lastStopReason() const {
    return last_stop_reason_;
}

void DriveController::stopWheels(StopReason reason) {
    state_ = DriveState::stopped;
    last_stop_reason_ = reason;
    output_.setSpeeds(0.0, 0.0);
}

void DriveController::onHeartbeat() {
    heartbeat_seen_ = true;
    last_heartbeat_ms_ = clock_.nowMs();
}

bool DriveController::heartbeatHealthy() const {
    if (!heartbeat_seen_) return false;
    int64_t silence_ms = clock_.nowMs() - last_heartbeat_ms_;// يحسب الوقت حتى تعدي 1000 ميلي ثانيه لو حصل كده = expired
    return silence_ms <= config_.heartbeat_timeout_ms; // check if "is the silence 1000 ms or less?" If yes, healthy.
    /* 
    I used <= because your task says motion is accepted 
    if a heartbeat was seen within the last 1,000 ms, so exactly 1000 still counts.
    */
}

double DriveController::clampValue(double value, double limit) const {
    if (value != value) return 0.0; // means if the requested value was not number = 0.0
    if (value > limit) return limit; // if requested value more than limit so tell him the limit (speed)
    if (value < -limit) return -limit; // if requested value more than limit so tell him the limit (angle of turning)
    return value;
}

void DriveController::onCommand(const Command& command) {
    if (command.type == CommandType::Stop) {
        stopWheels(StopReason::ExplicitStop);
        return;
    }
//// corner cases
    if (has_seq_ && command.seq <= last_seq_) return;// if last old or reapaeted seq  will be ignored
    if (hazard_) return;
    if (!heartbeatHealthy()) return;
    if (command.ttl_remaining_ms <= 0) return;

    has_seq_ = true;
    last_seq_ = command.seq;
    command_expires_at_ms_ = clock_.nowMs() + command.ttl_remaining_ms; // now is 1000 + 500 (500 decreases)
    state_ = DriveState::Moving;

    if (command.type == CommandType::Move) {
        output_.setSpeeds(
            clampValue(command.linear_mps, config_.max_linear_mps), 0.0); // the move ment of the robot and its max , no angular move
    } else {
        output_.setSpeeds(
            0.0, clampValue(command.angular_rps, config_.max_angular_rps));
            // no move forward and the limit and move of the angular move 
    }
}

void DriveController::setHazard(bool active) {
    hazard_ = active;
    if (active && state_ == DriveState::Moving) {
        stopWheels(StopReason::Hazard);
    }
}

void DriveController::update() {
    if (state_ != DriveState::Moving) return;

    if (hazard_) {
        stopWheels(StopReason::Hazard);
    } else if (!heartbeatHealthy()) { // no more heart beats
        stopWheels(StopReason::HeartbeatLost);
    } else if (clock_.nowMs() >= command_expires_at_ms_) {
        stopWheels(StopReason::CommandExpired); // it saves the exact moment the comand expires  and the now keeps incrementing while the expire doesnt move 
    }
}