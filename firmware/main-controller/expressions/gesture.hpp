/**
 * gesture.hpp  –  symbolic arm-gesture timeline with fake servo output.
 *
 * Supported gestures:  NONE, WAVE, GREETING.
 *
 * Design decisions
 *   • Gestures are represented as ordered sequences of GestureKeyframe values.
 *     Each keyframe specifies a symbolic servo "target" (a named angle alias,
 *     not a raw microsecond pulse) and a hold duration.
 *   • The clock is injectable (same Clock type as FaceRenderer) so the preview
 *     can run in simulated time without wall-clock delays.
 *   • Servo output goes to a ServoSink callback (default: prints to stdout).
 *     On the MCU this will be replaced by ledc_set_duty / pwm_write without
 *     changing this header.
 *   • update() is non-blocking: it advances the keyframe index from the clock
 *     and fires the sink only when the target changes.
 *   • Gestures always end by appending NEUTRAL so the arm returns to rest.
 *   • Raw GPIO numbers, PWM frequencies, and actual degree limits are NOT
 *     hard-coded here.  See TODO-HW items below.
 *   • "point" is reserved – see canvas.hpp.
 *
 * Open measurements
 *   TODO-HW-9   Measure physical servo travel (degrees) for NEUTRAL, LOW,
 *               MID, HIGH, UP positions on the mounted arm.
 *   TODO-HW-10  Record PWM pulse widths (µs) for each symbolic position.
 *   TODO-HW-11  Confirm GPIO / LEDC channel assignments after pin mapping doc.
 *   TODO-HW-12  Confirm whether the wave arc should be 2-keyframe or 3-keyframe
 *               (depends on arm length vs collision clearance).
 */

#pragma once
#include <array>
#include <cstdint>
#include <functional>
#include <string>
#include <utility>
#include <vector>

namespace expr {

// ---------------------------------------------------------------------------
// Symbolic servo positions  (physical values unknown until measured – TODO-HW-9)
// ---------------------------------------------------------------------------
enum class ServoPos : uint8_t {
    NEUTRAL  = 0,   // resting / end-of-gesture position
    LOW      = 1,   // arm angled slightly down
    MID      = 2,   // arm horizontal
    HIGH     = 3,   // arm angled up
    UP       = 4,   // arm near vertical
};

inline const char* servoPosName(ServoPos p) {
    switch (p) {
        case ServoPos::NEUTRAL: return "NEUTRAL";
        case ServoPos::LOW:     return "LOW";
        case ServoPos::MID:     return "MID";
        case ServoPos::HIGH:    return "HIGH";
        case ServoPos::UP:      return "UP";
    }
    return "?";
}

// ---------------------------------------------------------------------------
// Gesture identifiers
// ---------------------------------------------------------------------------
enum class Gesture { NONE, WAVE, GREETING };

inline const char* gestureName(Gesture g) {
    switch (g) {
        case Gesture::NONE:     return "NONE";
        case Gesture::WAVE:     return "WAVE";
        case Gesture::GREETING: return "GREETING";
    }
    return "UNKNOWN";
}

// ---------------------------------------------------------------------------
// Keyframe
// ---------------------------------------------------------------------------
struct GestureKeyframe {
    ServoPos target;        ///< symbolic servo position
    float    hold_s;        ///< seconds to hold this position
};

// ---------------------------------------------------------------------------
// Pre-built keyframe sequences
// ---------------------------------------------------------------------------
namespace sequences {

/** Wave: MID → HIGH → MID → HIGH → MID → NEUTRAL (two oscillations). */
inline std::vector<GestureKeyframe> wave() {
    return {
        { ServoPos::MID,     0.10f },
        { ServoPos::HIGH,    0.20f },
        { ServoPos::MID,     0.20f },
        { ServoPos::HIGH,    0.20f },
        { ServoPos::MID,     0.20f },
        { ServoPos::NEUTRAL, 0.30f },  // always return to neutral
    };
}

/** Greeting: raise arm slowly, hold, lower to neutral. */
inline std::vector<GestureKeyframe> greeting() {
    return {
        { ServoPos::LOW,     0.15f },
        { ServoPos::MID,     0.15f },
        { ServoPos::HIGH,    0.15f },
        { ServoPos::UP,      0.60f },  // hold raised
        { ServoPos::HIGH,    0.15f },
        { ServoPos::MID,     0.15f },
        { ServoPos::NEUTRAL, 0.20f },  // always return to neutral
    };
}

/** None: single keyframe at neutral – servo idles without movement. */
inline std::vector<GestureKeyframe> none() {
    return { { ServoPos::NEUTRAL, 1.0f } };
}

} // namespace sequences

// ---------------------------------------------------------------------------
// Servo sink callback type
// ---------------------------------------------------------------------------
/// Called whenever the symbolic target changes.
/// Default implementation prints to stdout for preview inspection.
using ServoSink = std::function<void(ServoPos pos, float time_s)>;

// ---------------------------------------------------------------------------
// GestureController
// ---------------------------------------------------------------------------
class GestureController {
public:
    using Clock = std::function<float()>;

    /**
     * Construct with an injectable clock and an optional ServoSink.
     * If sink is null, a default stdout sink is installed.
     */
    explicit GestureController(Clock clk, ServoSink sink = nullptr)
        : clock_(std::move(clk))
        , sink_(sink ? std::move(sink) : defaultSink())
    {
        loadSequence(sequences::none());
    }

    // ---- public API (non-blocking) ----------------------------------------

    /** Start a new gesture.  Replaces any in-progress gesture immediately. */
    void setGesture(Gesture g) {
        currentGesture_ = g;
        switch (g) {
            case Gesture::WAVE:     loadSequence(sequences::wave());     break;
            case Gesture::GREETING: loadSequence(sequences::greeting()); break;
            default:                loadSequence(sequences::none());     break;
        }
    }

    Gesture  currentGesture() const { return currentGesture_; }
    bool     running()        const { return !done_; }
    ServoPos currentTarget()  const {
        // When the gesture has finished (done_), idx_ == frames_.size().
        // Return the last keyframe's target (always NEUTRAL for all built-in sequences).
        if (done_ && !frames_.empty()) return frames_.back().target;
        if (idx_ < frames_.size())    return frames_[idx_].target;
        return ServoPos::NEUTRAL;
    }

    /**
     * Advance state from the clock.  Non-blocking.
     * Returns true while the gesture is still running.
     */
    bool update() {
        if (done_) return false;
        float now = clock_();
        while (idx_ < frames_.size()) {
            float deadline = startT_ + frames_[idx_].hold_s;
            if (now >= deadline) {
                ++idx_;
                if (idx_ < frames_.size()) {
                    startT_ = deadline;
                    fireTarget(frames_[idx_].target, deadline);
                } else {
                    done_ = true;
                    return false;
                }
            } else {
                break;
            }
        }
        return !done_;
    }

    /**
     * Timeline entry: used by the preview to record what happened.
     */
    struct TimelineEntry {
        float      time_s;
        Gesture    gesture;
        ServoPos   target;
        std::string note;
    };
    const std::vector<TimelineEntry>& timeline() const { return timeline_; }

private:
    Clock      clock_;
    ServoSink  sink_;
    Gesture    currentGesture_ = Gesture::NONE;
    std::vector<GestureKeyframe> frames_;
    size_t     idx_   = 0;
    float      startT_= 0.0f;
    bool       done_  = true;

    std::vector<TimelineEntry> timeline_;

    void loadSequence(std::vector<GestureKeyframe> seq) {
        frames_ = std::move(seq);
        idx_    = 0;
        done_   = frames_.empty();
        startT_ = clock_();
        if (!done_) fireTarget(frames_[0].target, startT_);
    }

    void fireTarget(ServoPos p, float t) {
        sink_(p, t);
        timeline_.push_back({ t, currentGesture_, p,
                               std::string(gestureName(currentGesture_))
                               + " → " + servoPosName(p) });
    }

    static ServoSink defaultSink() {
        return [](ServoPos p, float t) {
            // Fake servo output: just print the symbolic command.
            // Replace with pwm_write(SERVO_PIN, angle_us_for(p)) on the MCU.
            (void)p; (void)t; // suppress unused-variable warning in silent mode
        };
    }
};

} // namespace expr
