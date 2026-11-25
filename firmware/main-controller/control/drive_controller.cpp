#include "drive_controller.hpp"

DriveController::DriveController(const Clock& clock, DriveOutput& output,
                                 DriveConfig config)
    : clock_(clock), output_(output), config_(config) {
    output_.setSpeeds(0.0, 0.0);
}

DriveState DriveController::state() const {
    return state_;
}

StopReason DriveController::lastStopReason() const {
    return last_stop_reason_;
}

bool DriveController::isMoving() const {
    return state_ == DriveState::Moving &&
           (commanded_linear_mps_ != 0.0 || commanded_angular_rps_ != 0.0);
}

double DriveController::commandedLinearMps() const {
    return commanded_linear_mps_;
}

double DriveController::commandedAngularRps() const {
    return commanded_angular_rps_;
}

void DriveController::stopWheels(StopReason reason) {
    state_ = DriveState::Stopped;
    last_stop_reason_ = reason;
    commanded_linear_mps_ = 0.0;
    commanded_angular_rps_ = 0.0;
    output_.setSpeeds(0.0, 0.0);
}

void DriveController::onHeartbeat() {
    const int64_t now_ms = clock_.nowMs();
    // Check deadlines before refreshing the heartbeat timestamp.
    applyTimeouts(now_ms);
    heartbeat_seen_ = true;
    last_heartbeat_ms_ = now_ms;
}

bool DriveController::heartbeatHealthy(int64_t now_ms) const {
    if (!heartbeat_seen_) return false;
    const int64_t silence_ms = now_ms - last_heartbeat_ms_;
    // Exactly the timeout counts as expired (matches the protocol fixtures).
    return silence_ms < config_.heartbeat_timeout_ms;
}

double DriveController::clampValue(double value, double limit) const {
    if (value != value) return 0.0;
    if (value > limit) return limit;
    if (value < -limit) return -limit;
    return value;
}

void DriveController::onCommand(const Command& command) {
    const int64_t now_ms = clock_.nowMs();
    applyTimeouts(now_ms);

    if (command.type == CommandType::Stop) {
        stopWheels(StopReason::ExplicitStop);
        return;
    }

    if (has_seq_ && command.seq <= last_seq_) return;
    if (hazard_) return;
    if (!heartbeatHealthy(now_ms)) return;
    if (command.ttl_remaining_ms <= 0) return;

    has_seq_ = true;
    last_seq_ = command.seq;
    command_expires_at_ms_ = now_ms + command.ttl_remaining_ms;
    state_ = DriveState::Moving;

    double linear = 0.0;
    double angular = 0.0;
    if (command.type == CommandType::Move) {
        linear = clampValue(command.linear_mps, config_.max_linear_mps);
    } else {
        angular = clampValue(command.angular_rps, config_.max_angular_rps);
    }

    commanded_linear_mps_ = linear;
    commanded_angular_rps_ = angular;
    output_.setSpeeds(linear, angular);
}

void DriveController::setHazard(bool active) {
    hazard_ = active;
    if (active && state_ == DriveState::Moving) {
        stopWheels(StopReason::Hazard);
    }
}

void DriveController::update() {
    applyTimeouts(clock_.nowMs());
}

void DriveController::applyTimeouts(int64_t now_ms) {
    if (state_ != DriveState::Moving) return;

    if (hazard_) {
        stopWheels(StopReason::Hazard);
    } else if (!heartbeatHealthy(now_ms)) {
        stopWheels(StopReason::HeartbeatLost);
    } else if (now_ms >= command_expires_at_ms_) {
        stopWheels(StopReason::CommandExpired);
    }
}