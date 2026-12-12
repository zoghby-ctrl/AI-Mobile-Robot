/**
 * canvas.hpp  –  monochrome 1-bpp bitmap canvas for off-device preview.
 *
 * Purpose
 *   Provides a simple, header-only monochrome canvas whose width and height are
 *   compile-time constants (default 128 × 64 to match the provisional SSD1306 /
 *   SH1106 layout).  The same pixel-drawing API will be reused on the target MCU
 *   once the OLED driver is chosen; the only difference will be that flush()
 *   copies the buffer to I²C instead of writing a PBM file.
 *
 * Open measurements (fill these in before wiring the real driver)
 *   TODO-HW-1  Confirm panel width/height (128 × 64 vs 128 × 32).
 *   TODO-HW-2  Confirm I²C address (0x3C vs 0x3D) from OLED board markings.
 *   TODO-HW-3  Confirm pixel-on polarity (1 = lit or 1 = dark for chosen panel).
 *   TODO-HW-4  Measure physical pixel pitch and eye-socket diameter to tune
 *              eye radii and brow offset in expressions.hpp.
 *
 * NOTE: The "point" type (single-pixel primitive) is reserved for a future
 *       vector-stroke API.  Do not add it here until the MCU font metrics are
 *       known.
 */

#pragma once
#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <fstream>
#include <string>

namespace expr {

/**
 * MonoCanvas<W,H>
 *   A flat 1-bpp frame buffer.  Row-major, bit 7 of byte 0 is pixel (0,0).
 *   On-pixel value = 1 (lit).  Matches SSD1306 horizontal addressing with the
 *   MSB-first convention used by most Arduino libraries.
 *
 *   W and H must both be multiples of 8 for byte-aligned rows.
 */
template <int W = 128, int H = 64>
class MonoCanvas {
    static_assert(W > 0 && W % 8 == 0, "W must be a positive multiple of 8");
    static_assert(H > 0,               "H must be positive");

public:
    static constexpr int WIDTH      = W;
    static constexpr int HEIGHT     = H;
    static constexpr int ROW_BYTES  = W / 8;
    static constexpr int TOTAL_BYTES = ROW_BYTES * H;

    // ------------------------------------------------------------------ state
    std::array<uint8_t, TOTAL_BYTES> buf{};

    // -------------------------------------------------------- basic primitives

    void clear(bool fill = false) {
        std::memset(buf.data(), fill ? 0xFF : 0x00, TOTAL_BYTES);
    }

    /** Set pixel (x,y) to value v (true = lit). Silently clips. */
    void setPixel(int x, int y, bool v = true) {
        if (x < 0 || x >= W || y < 0 || y >= H) return;
        int  byte_idx = y * ROW_BYTES + (x / 8);
        int  bit      = 7 - (x % 8);        // MSB-first
        if (v) buf[byte_idx] |=  (1u << bit);
        else   buf[byte_idx] &= ~(1u << bit);
    }

    bool getPixel(int x, int y) const {
        if (x < 0 || x >= W || y < 0 || y >= H) return false;
        return (buf[y * ROW_BYTES + (x / 8)] >> (7 - (x % 8))) & 1u;
    }

    // --------------------------------------------------- geometric primitives

    /** Horizontal line. */
    void hline(int x0, int x1, int y, bool v = true) {
        if (x0 > x1) { int t = x0; x0 = x1; x1 = t; }
        for (int x = x0; x <= x1; ++x) setPixel(x, y, v);
    }

    /** Vertical line. */
    void vline(int x, int y0, int y1, bool v = true) {
        if (y0 > y1) { int t = y0; y0 = y1; y1 = t; }
        for (int y = y0; y <= y1; ++y) setPixel(x, y, v);
    }

    /** Bresenham line. */
    void line(int x0, int y0, int x1, int y1, bool v = true) {
        int dx = x1 - x0, dy = y1 - y0;
        int sx = dx >= 0 ? 1 : -1, sy = dy >= 0 ? 1 : -1;
        dx = dx >= 0 ? dx : -dx;
        dy = dy >= 0 ? dy : -dy;
        int err = dx - dy;
        while (true) {
            setPixel(x0, y0, v);
            if (x0 == x1 && y0 == y1) break;
            int e2 = 2 * err;
            if (e2 > -dy) { err -= dy; x0 += sx; }
            if (e2 <  dx) { err += dx; y0 += sy; }
        }
    }

    /** Unfilled rectangle. */
    void rect(int x0, int y0, int x1, int y1, bool v = true) {
        hline(x0, x1, y0, v); hline(x0, x1, y1, v);
        vline(x0, y0, y1, v); vline(x1, y0, y1, v);
    }

    /** Filled rectangle. */
    void fillRect(int x0, int y0, int x1, int y1, bool v = true) {
        if (x0 > x1) { int t = x0; x0 = x1; x1 = t; }
        if (y0 > y1) { int t = y0; y0 = y1; y1 = t; }
        for (int y = y0; y <= y1; ++y) hline(x0, x1, y, v);
    }

    /** Midpoint circle algorithm – outline only. */
    void circle(int cx, int cy, int r, bool v = true) {
        if (r <= 0) { setPixel(cx, cy, v); return; }
        int x = r, y = 0, err = 0;
        while (x >= y) {
            setPixel(cx + x, cy + y, v); setPixel(cx - x, cy + y, v);
            setPixel(cx + x, cy - y, v); setPixel(cx - x, cy - y, v);
            setPixel(cx + y, cy + x, v); setPixel(cx - y, cy + x, v);
            setPixel(cx + y, cy - x, v); setPixel(cx - y, cy - x, v);
            ++y;
            err += 1 + 2 * y;
            if (2 * (err - x) + 1 > 0) { --x; err += 1 - 2 * x; }
        }
    }

    /** Filled circle. */
    void fillCircle(int cx, int cy, int r, bool v = true) {
        for (int y = -r; y <= r; ++y) {
            int half = static_cast<int>(
                std::sqrt(static_cast<double>(r * r - y * y)) + 0.5);
            hline(cx - half, cx + half, cy + y, v);
        }
    }

    // -------------------------------------------------------- arc (eye shape)
    /**
     * Draw an arc from angle_start to angle_end (degrees, clockwise from top).
     * Used for curved eye / mouth shapes without floating-point on the MCU path.
     * Step controls angular resolution.
     */
    void arc(int cx, int cy, int r,
             float deg_start, float deg_end,
             bool v = true, float step_deg = 4.0f) {
        const float pi = 3.14159265f;
        auto toRad = [&](float d){ return d * pi / 180.0f; };
        for (float d = deg_start; d <= deg_end; d += step_deg) {
            float rad = toRad(d);
            int px = cx + static_cast<int>(std::lround(r * std::sin(rad)));
            int py = cy - static_cast<int>(std::lround(r * std::cos(rad)));
            setPixel(px, py, v);
        }
    }

    // ------------------------------------------------- export / serialisation

    /**
     * Write a plain PBM file (P1 / ASCII).  Readable by GIMP, ImageMagick,
     * feh, and most image viewers.  Black = pixel-on (lit).
     * Returns true on success.
     */
    bool writePBM(const std::string& path) const {
        std::ofstream f(path);
        if (!f) return false;
        f << "P1\n# monochrome canvas " << W << "x" << H << "\n"
          << W << " " << H << "\n";
        for (int y = 0; y < H; ++y) {
            for (int x = 0; x < W; ++x) {
                f << (getPixel(x, y) ? '1' : '0');
                if (x < W - 1) f << ' ';
            }
            f << '\n';
        }
        f.close();
        return f.good();
    }

    /**
     * Write a binary PBM (P4).  Much smaller; suitable for a quick image check
     * with `convert` or `eog`.
     */
    bool writePBM_binary(const std::string& path) const {
        std::ofstream f(path, std::ios::binary);
        if (!f) return false;
        f << "P4\n" << W << " " << H << "\n";
        f.write(reinterpret_cast<const char*>(buf.data()),
                static_cast<std::streamsize>(TOTAL_BYTES));
        f.close();
        return f.good();
    }

    /**
     * Render as a 2-character-per-pixel ASCII art string for quick terminal
     * inspection without an image viewer.
     */
    std::string toASCII(char on = '#', char off = '.') const {
        std::string out;
        out.reserve(static_cast<size_t>((W * 2 + 1) * H));
        for (int y = 0; y < H; ++y) {
            for (int x = 0; x < W; ++x) {
                char c = getPixel(x, y) ? on : off;
                out += c; out += c;        // doubled for legibility
            }
            out += '\n';
        }
        return out;
    }
};

// Convenience alias used by all other translation units.
using Canvas = MonoCanvas<128, 64>;

} // namespace expr
