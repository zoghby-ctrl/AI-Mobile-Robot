#pragma once
// Classic ESP32 only. RMT limits the pulse even if the Wi-Fi task stalls.
// Never drive a vehicle whose enable wiring has not been checked at the L298N.
#include <driver/rmt.h>
namespace Wheels {
constexpr uint8_t dir[] = {5,17,21,22};
constexpr uint8_t en[] = {18,23};
constexpr const char *names[] = {"FORWARD","BACKWARD","LEFT","RIGHT"};
constexpr uint8_t pairs[][2] = {{5,21},{17,22},{17,21},{5,22}};
constexpr auto tx=RMT_CHANNEL_0;
bool verified=false, fault=false, active=false, initialized=false;
int pending=-1;
uint32_t issued=0, nonce=0, started=0, stopped=0;

bool idleLow() {
  if (!enConfigured || enBefore || enHigh || enableLevels()) return false;
  for (int p:dir) if (digitalRead(p)) return false;
  return true;
}
void cancel() { pending=-1; }
void stop() {
  cancel();
  if (!active) return;
  for (int p:en) {
    digitalWrite(p,LOW);
    gpio_matrix_out(p,SIG_GPIO_OUT_IDX,false,false);
    if (gpio_set_direction(gpio_num_t(p),GPIO_MODE_INPUT_OUTPUT_OD)!=ESP_OK) fault=true;
  }
  for (int p:dir) digitalWrite(p,LOW);
  if (rmt_tx_stop(tx)!=ESP_OK) fault=true;
  active=false;
  stopped=millis();
  if (!idleLow()) fault=true;
}
void tick() {
  if (active && millis()-started>=100) stop();
  if (!active) {
    checkEnables();
    if (!idleLow()) {fault=true; cancel();}
  }
  if (pending>=0 && millis()-issued>=650) cancel();
}
const char *status() {
  if (fault) return "FAULT";
  if (active) return "BUSY";
  if (!verified) return "DRIVER_CHECK";
  return pending<0 ? "LOCKED" : "PENDING";
}
bool eligible() {
  return verified && !fault && !active && millis()-stopped>=1000 && idleLow();
}
int lookup(const char *s) {
  for (int i=0;i<4;i++) if (!strcmp(s,names[i])) return i;
  return -1;
}
bool prepare(const char *s) {
  cancel();
  int i=lookup(s);
  if (i<0 || !eligible()) return false;
  pending=i;
  issued=millis();
  nonce=esp_random();
  return true;
}
int consume(const char *s) {
  int i=pending;
  cancel();
  if (i<0 || !eligible() || millis()-issued>=650) return -1;
  char expected[38];
  snprintf(expected,sizeof expected,"GO %s %08lX",names[i],(unsigned long)nonce);
  return strcmp(s,expected)==0?i:-1;
}
bool fail() { fault=true; stop(); return false; }
bool fire(int i, int channelOnly=-1) {
  if (i<0 || i>3 || !eligible() || millis()-issued>=650 ||
      channelOnly < -1 || channelOnly>1 || (channelOnly>=0 && i!=0)) return false;
  if (!initialized) {
    // Configure the peripheral on IN1 with both enables held LOW.
    rmt_config_t cfg=RMT_DEFAULT_CONFIG_TX(gpio_num_t(dir[0]),tx);
    cfg.clk_div=80;
    cfg.tx_config.idle_level=RMT_IDLE_LEVEL_LOW;
    cfg.tx_config.idle_output_en=true;
    cfg.tx_config.loop_en=false;
    bool ok=rmt_config(&cfg)==ESP_OK && rmt_tx_stop(tx)==ESP_OK;
    pinMode(dir[0],OUTPUT);
    digitalWrite(dir[0],LOW);
    gpio_matrix_out(dir[0],SIG_GPIO_OUT_IDX,false,false);
    if (!ok || !idleLow()) return fail();
    initialized=true;
  }
  rmt_item32_t seq[26]={};
  for (int n=0;n<25;n++) {
    seq[n].level0=1; seq[n].duration0=1500; seq[n].duration1=2500;
  }
  if (rmt_fill_tx_items(tx,seq,26,0)!=ESP_OK) return fail();
  if (!eligible() || millis()-issued>=650) return false;
  active=true;
  started=millis();
  for (int side=0;side<2;side++) {
    if (channelOnly>=0 && side!=channelOnly) continue;
    int p=en[side];
    if (gpio_set_direction(gpio_num_t(p),GPIO_MODE_INPUT_OUTPUT)!=ESP_OK) return fail();
    gpio_matrix_out(p,RMT_SIG_OUT0_IDX+tx,false,false);
  }
  if (enableLevels()) return fail();
  for (int side=0;side<2;side++)
    if (channelOnly<0 || side==channelOnly) digitalWrite(pairs[i][side],HIGH);
  if (rmt_tx_start(tx,true)!=ESP_OK) return fail();
  return true;
}
bool benchForward(uint32_t stamp,int channelOnly=-1) {
  if (verified || pending>=0 || millis()-stamp>=650) return false;
  issued=stamp;
  verified=true;
  bool ok=fire(0,channelOnly);
  verified=false;
  return ok;
}
}
