#pragma once

#include "display_config.h"

#if OLED_DISPLAY_ENABLED

#include <U8g2lib.h>

class DisplayAdapter {
public:
    enum Face {
        FACE_NEUTRAL,
        FACE_HAPPY
    };

    DisplayAdapter();

    void begin();
    void setFace(Face face);
    // Store up to 31 bytes. Passing nullptr clears the text.
    void setStatus(const char* text);
    // An updated frame is sent over SPI before this call returns.
    void update();

private:
    void render();

    U8G2_SSD1309_128X64_NONAME0_F_4W_HW_SPI oled_;

    Face currentFace_;
    char status_[32];

    bool dirty_;
    unsigned long lastUpdate_;
};

#else

class DisplayAdapter {
public:
    enum Face {
        FACE_NEUTRAL,
        FACE_HAPPY
    };

    void begin() {}
    void setFace(Face) {}
    void setStatus(const char*) {}
    void update() {}
};

#endif
