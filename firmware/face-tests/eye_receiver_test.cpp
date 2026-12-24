// Desktop timing test for the same ADC decoder compiled into the Uno sketch.
#include <cassert>
#include <initializer_list>
#include "../Board-sketches/RobotFaceUno/EyeReceiver.h"

int main() {
    for (unsigned frame = 230; frame <= 250; ++frame) {
        EyeReceiver rx;
        for (int code : {0,1,2,3,1,0}) {
            unsigned hits = 0;
            for (int pulse = 0; pulse < 6; ++pulse) {
                unsigned width = (code+1)*3*frame/25;
                for (unsigned t=0; t<frame; ++t) {
                    int result = rx.sample(t < width ? 160 : 8);
                    if (result != 255 && pulse >= 2) {
                        assert(result==code);
                        hits++;
                    }
                }
            }
            assert(hits==4);
        }
    }
    EyeReceiver noise;
    for (int i = 0; i < 15000; ++i) {
        assert(noise.sample(i < 5000 ? 0 : i < 10000 ? 255 : (i % 80 < 40 ? 160 : 0)) == 255);
    }
}
