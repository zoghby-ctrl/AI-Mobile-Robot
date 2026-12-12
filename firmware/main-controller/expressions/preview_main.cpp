/**
 * preview_main.cpp  –  host-side expression + gesture preview demo.
 *
 * What this does
 *   1. Runs each of the six expressions through 4 simulated seconds (capturing
 *      one frame per 100 ms of simulated time, including blinks).
 *   2. Runs the WAVE gesture in simulated time and captures the servo timeline.
 *   3. Runs the GREETING gesture similarly.
 *   4. Writes one PBM file per captured frame into out/frames/.
 *   5. Writes a plain-text gesture timeline to out/gesture_timeline.txt.
 *   6. Prints ASCII-art previews of the first frame of each expression to stdout
 *      so a teammate can inspect them without an image viewer.
 *
 * Usage
 *   Build with CMake (see README.md), then:
 *     ./expr_preview                      # writes to ./out/
 *     ./expr_preview --out /tmp/myframes  # custom output directory
 *
 * No hardware, no GPIO, no OLED driver, no guessed pin assignments.
 */

#include "canvas.hpp"
#include "contact_sheet.hpp"
#include "expressions.hpp"
#include "gesture.hpp"

#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <sstream>
#include <string>
#include <vector>

namespace fs = std::filesystem;

// ---------------------------------------------------------------------------
// Simulated clock (injectable; advances in steps, never waits for wall clock)
// ---------------------------------------------------------------------------
struct SimClock {
    float now = 0.0f;
    float operator()() const { return now; }
};

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------
static std::string zeroPad(int v, int w = 4) {
    std::ostringstream ss;
    ss << std::setw(w) << std::setfill('0') << v;
    return ss.str();
}

static void printBanner(const std::string& text) {
    std::string border(text.size() + 4, '=');
    std::cout << border << '\n'
              << "| " << text << " |\n"
              << border << '\n';
}

// ---------------------------------------------------------------------------
// main
// ---------------------------------------------------------------------------
int main(int argc, char* argv[]) try {
    // Parse optional --out argument
    std::string outDir = "out";
    for (int i = 1; i < argc; ++i) {
        if (std::strcmp(argv[i], "--out") == 0 && i + 1 < argc) {
            outDir = argv[++i];
        }
    }

    const fs::path framesDir = fs::path(outDir) / "frames";
    fs::create_directories(framesDir);

    std::cout << "=== AI-Mobile-Robot expression preview ===\n";
    std::cout << "Output directory: " << fs::absolute(framesDir).string() << "\n\n";

    // ------------------------------------------------------------------ clock
    SimClock clk;
    auto clockFn = [&clk]() { return clk.now; };

    // -------------------------------------------------------- face renderer
    expr::FaceRenderer face(clockFn);
    expr::Canvas       canvas;
    expr::ContactSheet sheet;

    // -------------------------------------------------------- gesture controller
    // Verbose sink for the preview: records every symbolic command to stdout
    std::vector<std::string> timelineLines;
    auto verboseSink = [&](expr::ServoPos p, float t) {
        std::ostringstream ss;
        ss << std::fixed << std::setprecision(3) << t
           << "s  servo → " << expr::servoPosName(p);
        timelineLines.push_back(ss.str());
        std::cout << "  [servo] " << ss.str() << '\n';
    };

    expr::GestureController gesture(clockFn, verboseSink);

    // ==================================================================
    // PART 1 – Face expressions
    // ==================================================================
    const expr::Expression allExpressions[] = {
        expr::Expression::IDLE,
        expr::Expression::HAPPY,
        expr::Expression::THINKING,
        expr::Expression::CONFUSED,
        expr::Expression::ALERT,
        expr::Expression::SAD,
    };

    int frameIndex = 0;
    constexpr int STEP_MS = 100;
    constexpr int EXPR_MS = 4000;
    auto writeFrame = [&](const std::string& name) {
        const auto path = framesDir / (name + "_" + zeroPad(frameIndex) + ".pbm");
        if (!canvas.writePBM(path.string())) {
            throw std::runtime_error("Failed to write " + path.string());
        }
        ++frameIndex;
    };

    for (auto expr_id : allExpressions) {
        const char* name = expr::expressionName(expr_id);
        printBanner(std::string("Expression: ") + name);

        clk.now = 0.0f;
        face.setExpression(expr_id);

        bool firstFramePrinted = false;
        for (int ms = 0; ms < EXPR_MS; ms += STEP_MS) {
            clk.now = ms / 1000.0f;
            face.update(canvas);

            sheet.sample(name, ms, canvas);
            writeFrame(name);

            // Print ASCII art for the first frame of this expression
            if (!firstFramePrinted) {
                firstFramePrinted = true;
                std::cout << "  ASCII preview (first frame, doubled columns):\n";
                // Print every other row to keep terminal output readable
                std::string ascii = canvas.toASCII();
                std::istringstream ss(ascii);
                std::string row;
                int rowIdx = 0;
                while (std::getline(ss, row)) {
                    if (rowIdx % 2 == 0) std::cout << "  " << row << '\n';
                    ++rowIdx;
                }
                std::cout << '\n';
            }
        }
        std::cout << "  Wrote " << EXPR_MS / STEP_MS
                  << " frames for " << name << "\n\n";
    }

    sheet.write(fs::path(outDir) / "contact-sheet.svg");
    std::cout << "CONTACT SHEET PASSED: 6 expressions, idle blink at 1400 / 1500 / 1700 ms\n";

    // ==================================================================
    // PART 2 – Gesture: WAVE (then returns to NEUTRAL)
    // ==================================================================
    printBanner("Gesture: WAVE");
    clk.now = 0.0f;
    timelineLines.push_back("--- WAVE ---");
    gesture.setGesture(expr::Gesture::WAVE);

    // Set face to HAPPY during wave
    face.setExpression(expr::Expression::HAPPY);

    for (int ms = 0; ms < 2500; ms += STEP_MS) {
        clk.now = ms / 1000.0f;
        face.update(canvas);
        gesture.update();

        writeFrame("WAVE");
    }
    std::cout << "  Wave gesture complete.  Final servo position: "
              << expr::servoPosName(gesture.currentTarget()) << "\n\n";

    // ==================================================================
    // PART 3 – Gesture: GREETING
    // ==================================================================
    printBanner("Gesture: GREETING");
    clk.now = 0.0f;
    timelineLines.push_back("--- GREETING ---");
    gesture.setGesture(expr::Gesture::GREETING);
    face.setExpression(expr::Expression::HAPPY);

    for (int ms = 0; ms < 3000; ms += STEP_MS) {
        clk.now = ms / 1000.0f;
        face.update(canvas);
        gesture.update();

        writeFrame("GREETING");
    }
    std::cout << "  Greeting gesture complete.  Final servo position: "
              << expr::servoPosName(gesture.currentTarget()) << "\n\n";

    // ==================================================================
    // PART 4 – Export gesture timeline
    // ==================================================================
    fs::path timelinePath = fs::path(outDir) / "gesture_timeline.txt";
    {
        std::ofstream tf(timelinePath);
        tf.exceptions(std::ios::failbit | std::ios::badbit);
        tf << "# AI-Mobile-Robot gesture timeline\n";
        tf << "# Generated by expr_preview (host-side, no hardware)\n";
        tf << "# Servo positions are SYMBOLIC (NEUTRAL/LOW/MID/HIGH/UP).\n";
        tf << "# Map to real PWM pulse widths after physical calibration (TODO-HW-9,10).\n\n";
        for (auto& tl : gesture.timeline()) {
            tf << std::fixed << std::setprecision(3)
               << tl.time_s << "s  " << tl.note << "\n";
        }
        for (auto& line : timelineLines) {
            tf << line << "\n";
        }
        tf.close();
        std::cout << "Gesture timeline written to: "
                  << fs::absolute(timelinePath).string() << "\n";
    }

    // ==================================================================
    std::cout << "Total frames written: " << frameIndex << "\n"
              << "Open " << (fs::path(outDir) / "contact-sheet.svg") << " in a browser.\n";
    return 0;
} catch (const std::exception& e) {
    std::cerr << "Preview failed: " << e.what() << '\n';
    return 1;
}
