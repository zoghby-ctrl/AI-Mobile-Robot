#pragma once

#include "expressions.hpp"
#include <array>
#include <filesystem>
#include <fstream>
#include <stdexcept>
#include <string>

namespace expr {

// Store the actual PBM source pixels. No second renderer or system clock.
class ContactSheet {
public:
    void sample(const std::string& name, int ms, const Canvas& frame) {
        if (ms == 0) {
            if (count_ >= labels_.size() || name != labels_[count_])
                throw std::runtime_error("Unexpected expression label: " + name);
            faces_[count_++] = frame;
        }
        if (name == "IDLE") {
            for (std::size_t i = 0; i < times_.size(); ++i)
                if (ms == times_[i]) blink_[i] = frame;
        }
    }

    void write(const std::filesystem::path& path) const {
        verify();
        std::ofstream svg(path, std::ios::binary);
        svg.exceptions(std::ios::failbit | std::ios::badbit);
        svg << R"(<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 674" width="900" height="674"
     role="img" aria-labelledby="title description">
<title id="title">ECU Robot Lab · Expression preview</title>
<desc id="description">Six monochrome expressions and three stages of an idle blink, sampled from the same 128 by 64 frames as the PBM exports.</desc>
<rect width="900" height="674" fill="#0a1012"/>
<g font-family="monospace" fill="#dcecec">
<text x="34" y="46" font-size="23" font-weight="bold">ECU Robot Lab</text>
<text x="866" y="46" font-size="15" text-anchor="end" fill="#a9c2c6">EXPRESSION PREVIEW · 128 × 64</text>
<path d="M34 435H866" stroke="#385054"/>
<text x="34" y="469" font-size="18" fill="#7ef4b8">IDLE BLINK</text>
)";
        for (std::size_t i = 0; i < faces_.size(); ++i)
            tile(svg, i % 3, 76 + (i / 3) * 176, labels_[i], faces_[i]);
        for (std::size_t i = 0; i < blink_.size(); ++i)
            tile(svg, i, 490, std::to_string(times_[i]) + " ms", blink_[i]);
        svg << "</g>\n</svg>\n";
        svg.close();
    }

private:
    static constexpr std::array<const char*, 6> labels_{
        "IDLE", "HAPPY", "THINKING", "CONFUSED", "ALERT", "SAD"};
    static constexpr std::array<int, 3> times_{1400, 1500, 1700};
    std::array<Canvas, 6> faces_{};
    std::array<Canvas, 3> blink_{};
    std::size_t count_ = 0;

    void verify() const {
        if (count_ != labels_.size()) throw std::runtime_error("Missing expression");
        for (std::size_t i = 0; i < count_; ++i) {
            if (faces_[i].buf == Canvas{}.buf)
                throw std::runtime_error(std::string("Empty frame: ") + labels_[i]);
            for (std::size_t j = 0; j < i; ++j)
                if (faces_[j].buf == faces_[i].buf)
                    throw std::runtime_error(std::string("Duplicate frame: ") + labels_[i]);
        }
        if (blink_[0].buf != faces_[0].buf || blink_[2].buf != faces_[0].buf ||
            blink_[1].buf == faces_[0].buf)
            throw std::runtime_error("Idle did not blink and reopen on schedule");
        for (int x : {LEFT_EYE_X, RIGHT_EYE_X})
            if (blink_[0].getPixel(x, EYE_Y) || !blink_[1].getPixel(x, EYE_Y))
                throw std::runtime_error("Missing idle eye transition");
    }

    static void tile(std::ostream& svg, std::size_t column, std::size_t y,
                     const std::string& caption, const Canvas& frame) {
        svg << "<g transform=\"translate(" << 34 + 288 * column << " " << y << ")\">\n"
            << "<rect width=\"256\" height=\"128\" rx=\"10\" fill=\"#102327\"/>\n"
            << "<text x=\"128\" y=\"152\" text-anchor=\"middle\" font-size=\"15\">"
            << caption << "</text>\n"
            << "<path fill=\"#7ef4b8\" shape-rendering=\"crispEdges\" transform=\"scale(2)\" d=\"";
        // One subpath per horizontal run of lit pixels.
        for (int row = 0; row < Canvas::HEIGHT; ++row) {
            for (int x = 0; x < Canvas::WIDTH;) {
                if (!frame.getPixel(x, row)) { ++x; continue; }
                const int start = x;
                while (x < Canvas::WIDTH && frame.getPixel(x, row)) ++x;
                svg << 'M' << start << ' ' << row << 'H' << x << "v1H" << start << 'Z';
            }
        }
        svg << "\"/>\n</g>\n";
    }
};

} // namespace expr
