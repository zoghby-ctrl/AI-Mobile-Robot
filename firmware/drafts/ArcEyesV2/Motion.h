#pragma once
#include <driver/rmt.h>
#include <soc/gpio_sig_map.h>

// Every energized signal is fed by the SAME finite RMT transmission.
// For the L298N, remove both EN links and fit independent external pulldowns
// to driver ground. Software cannot enforce a safe state on an unpowered MCU.
namespace Motion {
constexpr uint8_t servo[] = {16,32,33};
constexpr uint8_t in[] = {5,17,21,22};
constexpr uint8_t enable[] = {18,23};
constexpr uint8_t directions[][2] = {{0,2},{1,3},{1,2},{0,3}};
constexpr const char* actions[] = {"HEAD","ARMLEFT","WAVE","FORWARD","BACKWARD","LEFT","RIGHT"};
constexpr auto tx = RMT_CHANNEL_0;
int active=-1, pending=-1, group=0;
bool fault=false;
uint32_t startMs, stoppedMs, issuedMs, armedMs, nonce;
uint32_t duration(int i) { return i<3 ? 1200 : 100; }

void low(int pin) {
  digitalWrite(pin,LOW);
  gpio_matrix_out(pin,SIG_GPIO_OUT_IDX,false,false);
}
void clearPins() {
  for (int p:enable) low(p);
  for (int p:in) low(p);
  for (int p:servo) low(p);
}
void stop(bool lock=true) {
  pending=-1;
  if (active>=0) {
    clearPins();
    if (rmt_tx_stop(tx)!=ESP_OK) fault=true;
    stoppedMs=millis();
    active=-1;
  }
  if (lock || fault) group=0;
}
bool pinsLow() {
  for (int p:enable) if (digitalRead(p)) return false;
  for (int p:in) if (digitalRead(p)) return false;
  for (int p:servo) if (digitalRead(p)) return false;
  return true;
}
void begin() {
  rmt_config_t cfg = RMT_DEFAULT_CONFIG_TX(gpio_num_t(servo[0]),tx);
  cfg.clk_div=80;
  cfg.tx_config.idle_level=RMT_IDLE_LEVEL_LOW;
  cfg.tx_config.idle_output_en=true;
  cfg.tx_config.loop_en=false;
  fault=rmt_config(&cfg)!=ESP_OK || rmt_tx_stop(tx)!=ESP_OK;
  clearPins();
  stoppedMs=millis();
}
void tick() {
  uint32_t now=millis();
  if (group && now-armedMs>=30000) stop();
  if (pending>=0 && now-issuedMs>=650) pending=-1;
  if (active>=0 && now-startMs>=duration(active)) stop(false);
  if (active<0 && !fault && !pinsLow()) { fault=true; clearPins(); stop(); }
}
const char* status() {
  return fault?"FAULT":active>=0?"BUSY":group==1?"SERVOS":group==2?"WHEELS":"LOCKED";
}
bool arm(int g) {
  stop();
  if (fault || !pinsLow()) return false;
  armedMs=millis();
  group=g;
  return true;
}
bool permitted(int i) {
  return i>=0 && i<7 && !fault && active<0 && millis()-stoppedMs>=500 &&
         group==(i<3?1:2) && millis()-armedMs<30000 && pinsLow();
}
int prepare(const char *action) {
  pending=-1;
  for (int i=0;i<7;i++) {
    if (!strcmp(action,actions[i]) && permitted(i)) {
      nonce=esp_random();
      issuedMs=millis();
      pending=i;
      break;
    }
  }
  return pending;
}
int consume(const char* line) {
  int i=pending;
  pending=-1;
  if (!permitted(i) || millis()-issuedMs>=650) return -1;
  char expected[36];
  snprintf(expected,sizeof(expected),"GO %s %08lX",actions[i],(unsigned long)nonce);
  return !strcmp(line,expected)?i:-1;
}
int widthAt(int i,int n) {
  if (n>=48) return 1500;
  int step=i==0?12:6, t=n%(4*step);
  int offset=t<step?t:t<3*step?2*step-t:t-4*step;
  return 1500+offset*50/step;
}
void route(int p) { gpio_matrix_out(p,RMT_SIG_OUT0_IDX+tx,false,false); }
bool fire(int i) {
  if (!permitted(i) || millis()-issuedMs>=650) return false;
  rmt_item32_t seq[61]={};
  int frames=i<3?60:25;
  for(int n=0;n<frames;n++) {
    int width=i<3?widthAt(i,n):1500;
    seq[n].level0=1;
    seq[n].duration0=width;
    seq[n].duration1=(i<3?20000:4000)-width;
  }
  // Final zero item terminates in hardware even if Wi-Fi or the loop stalls.
  if (rmt_fill_tx_items(tx,seq,frames+1,0)!=ESP_OK) { fault=true;stop();return false; }
  if(i<3) route(servo[i]);
  else {
    for (int n:directions[i-3]) route(in[n]);
    for (int p:enable) route(p);
  }
  active=i;
  startMs=armedMs=millis();
  if(rmt_tx_start(tx,true)!=ESP_OK) { fault=true;stop();return false; }
  return true;
}
}
