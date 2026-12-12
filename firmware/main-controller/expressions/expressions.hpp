/**
 * expressions.hpp  –  face expression renderer (host-side preview).
 *
 * Supported expressions:  IDLE, HAPPY, THINKING, CONFUSED, ALERT, SAD.
 *
 * Design decisions
 *   • All geometry is in pixel coordinates on a 128×64 canvas.
 *     Actual physical dimensions are unknown until the panel is mounted;
 *     see TODO-HW items in canvas.hpp and in the README.
 *   • Blink and transition timestamps are driven by an injectable
 *     std::function<float()> clock (seconds).  On the MCU this will be
 *     millis()/1000.0f; in the preview it is a fake advancing counter.
 *   • update() is non-blocking: it reads the clock and advances internal
 *     state without sleeping.
 *   • "point" primitive is reserved – see canvas.hpp.
 *   • The right eye x-centre is recorded in RIGHT_EYE_X so it can serve as
 *     the arm-wave anchor once the mount offset is measured.
 *
 * Open measurements (fill in after physical inspection)
 *   TODO-HW-5  Eye radius: measure the printed eye socket on the face plate.
 *              Current value EYE_R = 10 is provisional.
 *   TODO-HW-6  Brow offset: how many pixels above the eye centre is "natural"?
 *              Current value BROW_OFFSET = 14 is provisional.
 *   TODO-HW-7  Confirm that the panel y-axis runs top-to-bottom (SSD1306 default).
 *   TODO-HW-8  Add a mount-measured x-shift if the face is not centred on the OLED.
 */

#pragma once
#include "canvas.hpp"
#include <cmath>
#include <functional>
#include <utility>

namespace expr {

// ---------------------------------------------------------------------------
// Expression identifiers
// ---------------------------------------------------------------------------
enum class Expression {
    IDLE,
    HAPPY,
    THINKING,
    CONFUSED,
    ALERT,
    SAD
};

/** Human-readable name for logging / timeline export. */
inline const char* expressionName(Expression e) {
    switch (e) {
        case Expression::IDLE:      return "IDLE";
        case Expression::HAPPY:     return "HAPPY";
        case Expression::THINKING:  return "THINKING";
        case Expression::CONFUSED:  return "CONFUSED";
        case Expression::ALERT:     return "ALERT";
        case Expression::SAD:       return "SAD";
    }
    return "UNKNOWN";
}

// ---------------------------------------------------------------------------
// Face geometry constants (provisional – see TODO-HW items above)
// ---------------------------------------------------------------------------

// Canvas dimensions assumed by the renderer.
static constexpr int FACE_W = Canvas::WIDTH;   // 128
static constexpr int FACE_H = Canvas::HEIGHT;  // 64

// Eye centres (horizontal mirror about x=64)
static constexpr int LEFT_EYE_X   = 40;
static constexpr int RIGHT_EYE_X  = 88;   // reserved as wave anchor
static constexpr int EYE_Y        = 30;
static constexpr int EYE_R        = 10;   // TODO-HW-5

// Brow geometry
static constexpr int BROW_OFFSET  = 14;   // pixels above eye centre TODO-HW-6
static constexpr int BROW_HALF    = 8;    // half-width of brow stroke

// Mouth region
static constexpr int MOUTH_CX     = 64;
static constexpr int MOUTH_CY     = 50;
static constexpr int MOUTH_R      = 10;

// Transition / blink timing (seconds)
static constexpr float BLINK_INTERVAL = 3.5f;   // seconds between blinks
static constexpr float BLINK_DURATION = 0.12f;  // eye closed duration
static constexpr float TRANSITION_T   = 0.25f;  // cross-fade time (unused in PBM export but tracked)

// ---------------------------------------------------------------------------
// Blinking state
// ---------------------------------------------------------------------------
struct BlinkState {
    float nextBlink = 1.5f;  // time of next blink start
    float closeUntil = 0.0f; // time when eyes re-open
    bool  closed = false;

    void update(float now) {
        if (!closed && now >= nextBlink) {
            closed     = true;
            closeUntil = now + BLINK_DURATION;
            nextBlink  = closeUntil + BLINK_INTERVAL;
        }
        if (closed && now >= closeUntil) {
            closed = false;
        }
    }
};

// ---------------------------------------------------------------------------
// Face renderer
// ---------------------------------------------------------------------------
class FaceRenderer {
public:
    using Clock = std::function<float()>;   // injectable; returns seconds

    explicit FaceRenderer(Clock clk) : clock_(std::move(clk)) {}

    // ---- public API (non-blocking) ----------------------------------------

    /** Request a new expression.  Transition begins immediately. */
    void setExpression(Expression e) {
        prev_      = current_;
        current_   = e;
        trans_start_ = clock_();
    }

    Expression current()  const { return current_; }
    float      blendT()   const { return blend_t_; }   // 0→1 during transition

    /**
     * Advance internal state from the clock and render one frame to `c`.
     * Non-blocking: returns immediately.
     */
    void update(Canvas& c) {
        float now = clock_();
        blink_.update(now);

        // Transition blend
        float elapsed = now - trans_start_;
        blend_t_ = (elapsed >= TRANSITION_T) ? 1.0f
                 : elapsed / TRANSITION_T;

        c.clear();
        drawFace(c, current_, blink_.closed);
    }

    // ---- static drawing helpers (public so tests can call them) -----------

    static void drawEyes(Canvas& c, Expression e, bool closed) {
        drawOneEye(c, LEFT_EYE_X,  EYE_Y, e, closed, false);
        drawOneEye(c, RIGHT_EYE_X, EYE_Y, e, closed, true);
    }

    static void drawBrows(Canvas& c, Expression e) {
        int lx = LEFT_EYE_X,  rx = RIGHT_EYE_X;
        int by = EYE_Y - BROW_OFFSET;

        switch (e) {
            case Expression::HAPPY:
                // gentle upward curve (arc approximated by a slight line tilt)
                c.line(lx - BROW_HALF, by,     lx + BROW_HALF, by - 2, true);
                c.line(rx - BROW_HALF, by - 2, rx + BROW_HALF, by,     true);
                break;

            case Expression::SAD:
                // inner edge raised, outer edge lowered
                c.line(lx - BROW_HALF, by,     lx + BROW_HALF, by - 4, true);
                c.line(rx - BROW_HALF, by - 4, rx + BROW_HALF, by,     true);
                break;

            case Expression::CONFUSED:
                // left brow flat, right brow raised at outer edge
                c.line(lx - BROW_HALF, by, lx + BROW_HALF, by,     true);
                c.line(rx - BROW_HALF, by - 4, rx + BROW_HALF, by, true);
                break;

            case Expression::ALERT:
                // both brows lifted and wide
                c.line(lx - BROW_HALF, by - 4, lx + BROW_HALF, by - 4, true);
                c.line(rx - BROW_HALF, by - 4, rx + BROW_HALF, by - 4, true);
                break;

            case Expression::THINKING:
                // right brow raised (pondering), left flat
                c.line(lx - BROW_HALF, by,     lx + BROW_HALF, by,     true);
                c.line(rx - BROW_HALF, by - 5, rx + BROW_HALF, by - 2, true);
                break;

            default: // IDLE
                c.line(lx - BROW_HALF, by, lx + BROW_HALF, by, true);
                c.line(rx - BROW_HALF, by, rx + BROW_HALF, by, true);
                break;
        }
    }

    static void drawMouth(Canvas& c, Expression e) {
        int cx = MOUTH_CX, cy = MOUTH_CY, r = MOUTH_R;

        switch (e) {
            case Expression::HAPPY:
                // smile – bottom arc (90° → 270° from top = lower semicircle)
                c.arc(cx, cy, r, 90.0f, 270.0f, true, 5.0f);
                break;

            case Expression::SAD:
                // frown – top arc inverted
                c.arc(cx, cy + 6, r, 270.0f, 450.0f, true, 5.0f);
                break;

            case Expression::CONFUSED:
                // wavy/tilted line
                c.line(cx - r, cy + 2, cx, cy - 2, true);
                c.line(cx,     cy - 2, cx + r, cy + 2, true);
                break;

            case Expression::ALERT:
                // small open "O"
                c.circle(cx, cy + 2, 5, true);
                break;

            case Expression::THINKING:
                // small dot to the side (thinking bubble hint)
                c.fillCircle(cx + 10, cy, 2, true);
                break;

            default: // IDLE
                c.hline(cx - r + 2, cx + r - 2, cy, true);
                break;
        }
    }

private:
    Clock      clock_;
    Expression current_    = Expression::IDLE;
    Expression prev_       = Expression::IDLE;
    float      trans_start_= 0.0f;
    float      blend_t_    = 1.0f;
    BlinkState blink_;

    static void drawFace(Canvas& c, Expression e, bool eyesClosed) {
        drawBrows(c, e);
        drawEyes(c, e, eyesClosed);
        drawMouth(c, e);
    }

    static void drawOneEye(Canvas& c, int cx, int cy,
                           Expression e, bool closed, bool isRight) {
        if (closed) {
            // blink: horizontal slit
            c.hline(cx - EYE_R + 2, cx + EYE_R - 2, cy, true);
            return;
        }

        switch (e) {
            case Expression::HAPPY:
                // half-circle (top closed) – looks like ^_^
                c.arc(cx, cy, EYE_R, 270.0f, 450.0f, true, 4.0f);
                break;

            case Expression::ALERT:
                // wide open: full circle + filled inner
                c.circle(cx, cy, EYE_R, true);
                c.fillCircle(cx, cy, EYE_R / 2, true);
                break;

            case Expression::SAD:
                // regular circle, slightly shifted down
                c.circle(cx, cy + 2, EYE_R - 2, true);
                break;

            case Expression::CONFUSED:
                // regular left, slightly squinted right
                if (isRight) {
                    c.arc(cx, cy, EYE_R, 25.0f, 335.0f, true, 4.0f);
                } else {
                    c.circle(cx, cy, EYE_R, true);
                }
                break;

            case Expression::THINKING:
                // right eye slightly squinted upward
                if (isRight) {
                    c.arc(cx, cy, EYE_R, 15.0f, 345.0f, true, 4.0f);
                } else {
                    c.circle(cx, cy, EYE_R, true);
                }
                break;

            default:  // IDLE
                c.circle(cx, cy, EYE_R, true);
                break;
        }
    }
};

} // namespace expr
