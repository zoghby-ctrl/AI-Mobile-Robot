#include "display_adapter.h"

namespace {
DisplayAdapter display;
constexpr unsigned long kFaceIntervalMs = 2000;
unsigned long lastChangeMs = 0;
bool happy = false;
}

void setup() {
    display.begin();
    display.setStatus("Neutral");
    lastChangeMs = millis();
}

void loop() {
    const unsigned long now = millis();
    if (now - lastChangeMs >= kFaceIntervalMs) {
        lastChangeMs = now;
        happy = !happy;
        display.setFace(happy ? DisplayAdapter::FACE_HAPPY : DisplayAdapter::FACE_NEUTRAL);
        display.setStatus(happy ? "Happy" : "Neutral");
    }

    display.update();
}
