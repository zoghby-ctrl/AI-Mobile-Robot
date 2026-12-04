
#include "display_adapter.h"

#if OLED_DISPLAY_ENABLED

#include <cstring>

DisplayAdapter::DisplayAdapter()
    : oled_(U8G2_R0,
            OLED_CS_PIN,
            OLED_DC_PIN,
            OLED_RESET_PIN),
      currentFace_(FACE_NEUTRAL),
      dirty_(true),
      lastUpdate_(0) {

    status_[0] = '\0';
}

void DisplayAdapter::begin() {
    oled_.begin();
    oled_.setFont(u8g2_font_6x10_tf);
    dirty_ = true;
}

void DisplayAdapter::setFace(Face face) {
    if (currentFace_ != face) {
        currentFace_ = face;
        dirty_ = true;
    }
}

void DisplayAdapter::setStatus(const char* text) {
    const char* value = text ? text : "";

    if (strncmp(status_, value, sizeof(status_)) != 0) {
        strncpy(status_, value, sizeof(status_) - 1);
        status_[sizeof(status_) - 1] = '\0';
        dirty_ = true;
    }
}

void DisplayAdapter::update() {
    if (!dirty_)
        return;

    unsigned long now = millis();

    if (now - lastUpdate_ < 40)
        return;

    render();

    lastUpdate_ = now;
    dirty_ = false;
}

void DisplayAdapter::render() {
    oled_.clearBuffer();

    int centerX = OLED_WIDTH / 2;
    int centerY = 25;

    oled_.drawCircle(centerX, centerY, 20);

    oled_.drawDisc(centerX - 7, centerY - 5, 2);
    oled_.drawDisc(centerX + 7, centerY - 5, 2);

    if (currentFace_ == FACE_HAPPY) {
        oled_.drawLine(
            centerX - 8,
            centerY + 8,
            centerX,
            centerY + 12
        );

        oled_.drawLine(
            centerX,
            centerY + 12,
            centerX + 8,
            centerY + 8
        );
    } else {
        oled_.drawLine(
            centerX - 7,
            centerY + 10,
            centerX + 7,
            centerY + 10
        );
    }

    oled_.drawStr(0, 60, status_);

    oled_.sendBuffer();
}

#endif
