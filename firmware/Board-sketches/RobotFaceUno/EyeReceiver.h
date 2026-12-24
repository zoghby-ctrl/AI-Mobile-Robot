#pragma once
#include <stdint.h>

// A5 is input-only. ADC5 at 16 MHz / 128 / 13 samples the 40 Hz signal
// about 240 times per cycle. Require two matching frames and reject noise.
struct EyeReceiver {
  uint16_t period = 0, width = 0;
  uint8_t previous = 255;
  bool high = false;

  uint8_t sample(uint8_t level) {
    if (period < 400) ++period;
    if (high) {
      if (level > 50) return 255;
      high = false;
      width = period;
    } else if (level >= 105) {
      high = true;
      const uint16_t elapsed = period;
      period = 0;
      uint8_t code = 255;
      // Widths in samples for 3, 6, 9 and 12 ms, +/- about 0.8 ms.
      if (elapsed >= 222 && elapsed <= 258) {
        for (uint8_t i=0; i<4; ++i) {
          const uint8_t center = 29 * (i+1);
          if (width >= center-8 && width <= center+8) code = i;
        }
      }
      const bool matched = previous == code;
      previous = code;
      return matched ? code : 255;
    }
    return 255;
  }
};
