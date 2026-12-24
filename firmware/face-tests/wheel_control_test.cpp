// Desktop only. Test routing and timing decisions, never physical voltages or inertia.
#if defined(ARDUINO) || defined(ESP_PLATFORM) || defined(NDEBUG)
#error Run via run_wheel_test.py on a desktop with assertions enabled
#endif
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <cassert>

constexpr int RMT_CHANNEL_0=0, RMT_IDLE_LEVEL_LOW=0, ESP_OK=0, LOW=0;
constexpr int SIG_GPIO_OUT_IDX=0, RMT_SIG_OUT0_IDX=1;
using gpio_num_t=int;
struct rmt_item32_t { int level0, duration0, level1, duration1; };
struct rmt_config_t {
    int clk_div;
    struct { int idle_level; bool idle_output_en, loop_en; } tx_config;
};
rmt_config_t RMT_DEFAULT_CONFIG_TX(int,int) { return {}; }
uint32_t nowMs, started, lengthUs;
bool running, failStart, routed[40], latch[40];
uint32_t millis() { return nowMs; }
uint32_t esp_random() { static uint32_t n=123; return ++n; }
void digitalWrite(int p,int v) { latch[p]=v!=0; }
void gpio_matrix_out(int p,int signal,bool inv,bool oeInv) {
    assert(!inv && !oeInv);
    routed[p]=signal==RMT_SIG_OUT0_IDX;
}
bool digitalRead(int p) {
    if (!routed[p]) return latch[p];
    uint64_t us=uint64_t(nowMs-started)*1000;
    return running && us<lengthUs && us%4000<1500;
}
int rmt_config(rmt_config_t *cfg) {
    assert(cfg->clk_div==80 && cfg->tx_config.idle_level==LOW);
    assert(cfg->tx_config.idle_output_en && !cfg->tx_config.loop_en);
    return ESP_OK;
}
int rmt_tx_stop(int) { running=false; return ESP_OK; }
int rmt_fill_tx_items(int,const rmt_item32_t *items,int n,int offset) {
    assert(n==26 && offset==0 && items[n-1].duration0==0);
    lengthUs=0;
    for (int k=0;k<n-1;k++) {
        const auto &s=items[k];
        assert(s.level0==1 && s.duration0==1500 && s.level1==0 && s.duration1==2500);
        lengthUs+=s.duration0+s.duration1;
    }
    assert(lengthUs==100000);
    return ESP_OK;
}
int rmt_tx_start(int,bool) {
    if (failStart) return -1;
    started=nowMs;
    running=true;
    return ESP_OK;
}
#include "Motion.h"

namespace installed {
constexpr int GPIO_MODE_INPUT_OUTPUT_OD=3, GPIO_MODE_INPUT_OUTPUT=2, OUTPUT=2, HIGH=1;
bool enConfigured=true;
int enBefore=0, enHigh=0;
int enableLevels() { return (digitalRead(18)<<1)|int(digitalRead(23)); }
void checkEnables() { enHigh |= enableLevels(); }
int gpio_set_direction(int,int) { return ESP_OK; }
void pinMode(int,int) {}
#include "../Board-sketches/ArcEyes/Wheels.h"
bool outputOK=true,connected=false;
int preview=-1,face=0,testRange=800;
void showEye(int i) { face=i; }
void quietFace() {face=-1;}
int pings=0;
int distanceMm(){++pings;return testRange;}
struct Host {
    int available(){return 0;}
    void println(const char*){}
    void printf(const char*,...){}
} Serial;
#include "../Board-sketches/ArcEyes/Bench.h"
void benchTest() {
    using namespace Bench;
    nowMs+=3000;
    assert(ready());
    auto send=[](){
        char packet[48]={};
        memcpy(packet,Bench::expected,sizeof packet);
        for(char *p=packet;*p;p++) Bench::handle(*p);
        Bench::handle('\n');
    };
    handle('@');
    nowMs+=650;
    tick(); send();
    assert(!moving && !spent && !running);
    int gaps[]={-3,10,599,4001};
    for(int gap:gaps) {
        testRange=gap;
        handle('@'); send();
        assert(!spent && !moving && !running && !Wheels::verified);
    }
    testRange=800;
    connected=true; handle('@'); assert(!prompt);
    connected=false; handle('@'); handle('!'); assert(!prompt);
    handle('@'); send();
    assert(moving && spent && running && face==1 && !Wheels::verified);
    assert(digitalRead(5)&&digitalRead(21)&&digitalRead(18)&&digitalRead(23));
    nowMs+=100;
    Wheels::tick(); tick();
    assert(!moving && !running && face==0 && Wheels::idleLow());
    handle('@'); send();
    assert(!running && !prompt && !Wheels::verified);
    puts("PASS bench test: sonar rejects, timeout, stop, one pulse, blue eyes, no replay");
    spent=false; // fresh boot for the isolated channel test
    const int before=pings;
    testRange=-2;
    nowMs+=1500;
    handle('#');
    nowMs+=651;
    tick(); send();
    assert(!running && !spent && !prompt);
    for(int side=0;side<2;side++){
        if (side==1) {handle('@'); assert(!prompt);}
        handle('#'); assert(prompt);
        send();
        assert(running && !Wheels::verified && moving);
        for (int p=0;p<40;p++) {
            bool selected=side==0?(p==5||p==18):(p==21||p==23);
            assert(digitalRead(p)==selected);
        }
        tick();
        nowMs+=100;
        Wheels::tick(); tick();
        assert(!running && !moving && Wheels::idleLow() && pings==before);
        assert(nextSide==side+1 && spent==(side==1));
        nowMs+=1500;
    }
    handle('#'); assert(!prompt);
    puts("PASS stand: no sonar reads, independent A and B, one pulse each and no replays");
    nextSide=0; spent=false;
    handle('#'); send();
    latch[23]=true;
    tick();
    assert(!running && spent && Wheels::fault);
    puts("PASS stand: unexpected second enable stops test and locks");
    Wheels::fault=false;
}
void test() {
    using namespace Wheels;
    nowMs=2000;
    tick();
    assert(!strcmp(status(),"DRIVER_CHECK"));
    for(auto name:names) assert(!prepare(name));
    assert(!running && idleLow());
    puts("PASS driver qualification required, all four commands denied");
    benchTest();
    verified=true;
    const int expected[][2]={{5,21},{17,22},{17,21},{5,22}};
    for(int i=0;i<4;i++) {
        nowMs+=1000;
        assert(prepare(names[i]));
        char packet[38];
        snprintf(packet,sizeof packet,"GO %s %08lX",names[i],(unsigned long)nonce);
        assert(consume(packet)==i && consume(packet)==-1);
        assert(fire(i) && active && !prepare(names[i]));
        for (int p=0;p<40;p++)
            assert(digitalRead(p)==(p==18||p==23||p==expected[i][0]||p==expected[i][1]));
        if (i==1) { nowMs+=20; stop(); }
        else { nowMs+=100; assert(!enableLevels()); tick(); }
        assert(idleLow() && !running && !active && !fault && !prepare(names[i]));
    }
    nowMs+=1000;
    assert(prepare("BACKWARD"));
    nowMs+=650;
    tick();
    assert(pending==-1 && !fire(1));
    assert(prepare("LEFT"));
    stop();
    assert(pending==-1);
    enBefore=1;
    tick();
    enBefore=0;
    assert(fault && !prepare("RIGHT"));
    puts("PASS installed wheel logic: routing, expiry, stop, cool-down, fault latch");
}
}

namespace RobotMic { void close() {} }
void quietFace() {}
struct Peer {
    bool up;
    bool connected() { return up; }
    void stop() { up=false; }
} peer;
bool preview,connected,identified;
size_t used;
uint32_t lastHost,packetStart;
#include "connection.inc"

void locked() {
    assert(!running && Motion::pinsLow() && !Motion::group);
    assert(Motion::pending==-1 && Motion::active==-1);
    for (bool r:routed) assert(!r);
}
char token[48];
void prepare(int action) {
    assert(Motion::prepare(Motion::actions[action])==action);
    snprintf(token,sizeof token,"GO %s %08lX",Motion::actions[action],(unsigned long)Motion::nonce);
}
void pulse(int action) {
    nowMs+=500;
    connected=identified=peer.up=true;
    lastHost=nowMs;
    assert(Motion::arm(2));
    prepare(action);
    assert(Motion::consume(token)==action);
    assert(Motion::fire(action));
    const int expected[][2]={{5,21},{17,22},{17,21},{5,22}};
    for (int p=0;p<40;p++) {
        bool high=p==18 || p==23 || p==expected[action-3][0] || p==expected[action-3][1];
        assert(digitalRead(p)==high);
    }
}
int main() {
    installed::test();
    nowMs=0;
    Motion::begin();
    nowMs=600;
    assert(!Motion::fault && Motion::prepare("BACKWARD")==-1);
    locked();
    puts("PASS startup locked");
    for(int i=3;i<=6;i++) {
        pulse(i);
        nowMs+=96;
        assert(digitalRead(18) && digitalRead(23));
        nowMs+=4;
        assert(Motion::pinsLow()); // finite sequence, before CPU tick
        Motion::tick();
        assert(Motion::active==-1 && Motion::prepare("BACKWARD")==-1);
        Motion::stop();
        locked();
        printf("PASS %s pin routing, 100 ms sequence, cooldown\n",Motion::actions[i]);
    }
    pulse(4);
    nowMs+=20;
    assert(digitalRead(18));
    peer.up=false;
    pollPeer();
    locked();
    assert(!connected && !identified);
    nowMs+=500;
    assert(Motion::arm(2) && Motion::consume(token)==-1);
    prepare(4);
    nowMs+=650;
    assert(Motion::consume(token)==-1);
    Motion::stop();
    locked();
    puts("PASS reported disconnect during reverse at 20 ms, stale and expired tokens denied");
    pulse(4);
    nowMs+=100;
    assert(Motion::pinsLow());
    Motion::tick();
    nowMs+=800;
    pollPeer();
    assert(!connected);
    locked();
    puts("PASS silent connection: sequence ended by 100 ms, lock at 900 ms");
    nowMs+=500;
    assert(Motion::arm(2));
    prepare(4);
    failStart=true;
    assert(Motion::consume(token)==4 && !Motion::fire(4));
    assert(Motion::fault && !Motion::arm(2));
    locked();
    puts("PASS transmitter failure leaves outputs low and locked");
}
