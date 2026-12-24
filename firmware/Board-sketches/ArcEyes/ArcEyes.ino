// ARC eyes and manual wheel control, classic ESP32-WROOM, Arduino-ESP32 2.0.17.
// Driver commissioning is separate from the flash upload. No motion on boot.
#include <Arduino.h>
#include <WiFi.h>
#include <Preferences.h>
#include <driver/gpio.h>
#include <esp_system.h>
#include <soc/gpio_sig_map.h>

constexpr int trig=14, echo=35, channel=0;
constexpr gpio_num_t facePin=GPIO_NUM_27;
constexpr uint8_t quiet[] = {5,17,21,22,16,32,33,4,19,25,26,14,27};
// Install with all external power isolated.
// The two external pull-downs must work before setup and after power loss.
constexpr gpio_num_t ena=GPIO_NUM_18, enb=GPIO_NUM_23;
constexpr uint64_t enMask=(1ULL<<ena)|(1ULL<<enb);
uint32_t enSamples;
uint8_t enBefore, enHigh;
bool enConfigured;

uint8_t enableLevels() {
  return (gpio_get_level(ena)<<1) | gpio_get_level(enb);
}

void startEnableCheck() {
  // One passive sample window at application entry. No internal pull or HIGH
  // test pulse. This cannot see the ROM boot interval or measure resistance.
  gpio_config_t cfg={};
  cfg.pin_bit_mask=enMask;
  cfg.mode=GPIO_MODE_INPUT;
  cfg.pull_up_en=GPIO_PULLUP_DISABLE;
  cfg.pull_down_en=GPIO_PULLDOWN_DISABLE;
  cfg.intr_type=GPIO_INTR_DISABLE;
  if (gpio_config(&cfg)!=ESP_OK) return;
  delayMicroseconds(40);
  for (int i=0;i<64;++i) {
    enBefore |= enableLevels();
    delayMicroseconds(2);
  }
  // Bare pins can float. Bias LOW and refuse to drive against a persistent HIGH.
  cfg.pull_down_en=GPIO_PULLDOWN_ENABLE;
  if (gpio_config(&cfg)!=ESP_OK) return;
  delayMicroseconds(40);
  if (enableLevels() || gpio_set_level(ena,0)!=ESP_OK || gpio_set_level(enb,0)!=ESP_OK) return;
  cfg.mode=GPIO_MODE_INPUT_OUTPUT_OD;
  enConfigured=gpio_config(&cfg)==ESP_OK;
}

void checkEnables() {
  enHigh |= enableLevels();
  ++enSamples;
}

void reportEnables() {
  checkEnables();
  uint8_t now=enableLevels();
  Serial.printf("ARC EN G18=%u G23=%u entry=%u%u high=%u%u samples=%lu mode=%s\n",
    now>>1,now&1,enBefore>>1,enBefore&1,enHigh>>1,enHigh&1,(unsigned long)enSamples,
    !enConfigured || enBefore || enHigh || now ? "CHECK" : "LOW_ONLY");
}
#include "Wheels.h"
WiFiServer server(8247, 1);
WiFiClient peer;
Preferences prefs;
String key;
char ssid[26], line[38];
size_t used;
bool paired, outputOK, connected, identified;
uint32_t lastHost, lastPing;
volatile uint32_t rises,falls,edgeAt,widthUs,periodUs;
int preview=-1;
uint32_t previewAt;
char faceCode='-';
const char codes[]="ILTS";

void IRAM_ATTR eyeEdge() {
  const uint32_t now=micros();
  if (GPIO.in & (1UL<<27)) {
    periodUs=now-edgeAt;
    edgeAt=now;
    ++rises;
  } else {
    widthUs=now-edgeAt;
    ++falls;
  }
}

void reportEye() {
  Serial.printf("G27 face=%c pad=%d rises=%lu falls=%lu period=%lu width=%lu duty=%lu\n",
       faceCode,gpio_get_level(facePin),(unsigned long)rises,(unsigned long)falls,
       (unsigned long)periodUs,(unsigned long)widthUs,(unsigned long)ledcRead(channel));
}

void showEye(int index) {
  faceCode=codes[index];
  ledcWrite(channel,(4096U*3*(index+1)+12)/25);
}

void quietFace() {
  preview=-1;
  faceCode='-';
  if (outputOK) ledcWrite(channel, 0);
}

void disconnectPeer() {
  Wheels::stop();
  quietFace();
  peer.stop();
  connected = identified = false;
  used = 0;
}

bool startAP() {
  if (key.length() != 20 || !WiFi.softAP(ssid, key.c_str(), 6, false, 1)) return false;
  server.begin();
  return bool(server);
}

void pairUSB() {
  if (!outputOK) return;
  if (key.length() != 20) {
    const char alphabet[] = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789";
    key = "";
    for (uint8_t i=0; i<20; ++i) key += alphabet[esp_random() & 31];
    if (prefs.putString("psk", key) != 20) {
      key = "";
      Serial.println("Pairing failed to save");
      return;
    }
  }
  if (!paired) paired = startAP();
  if (paired) Serial.printf("Private Wi-Fi %s | password %s | 192.168.4.1\n", ssid, key.c_str());
  else Serial.println("AP unavailable");
}

// Use the existing divider. A failed reading inhibits forward and turn requests.
int distanceMm() {
  if (millis()-lastPing < 80) return -1;
  lastPing = millis();
  if (digitalRead(echo)) return -2;
  digitalWrite(trig, HIGH);
  delayMicroseconds(15);
  digitalWrite(trig, LOW);
  uint32_t t=micros();
  while (!digitalRead(echo)) {
    if (micros()-t > 30000) return -3;
  }
  t = micros();
  while (digitalRead(echo)) {
    if (micros()-t > 45000) return -4;
  }
  uint32_t width = micros()-t;
  if (width<117 || width>23323) return -5;
  return (width*343UL+1000)/2000;
}
void range() {
  int mm=distanceMm();
  const char *reasons[]={"","wait","high","no-rise","no-fall","invalid"};
  if (mm<0) peer.printf("RANGE %s\n",reasons[-mm]);
  else peer.printf("RANGE %d\n",mm);
}

#include "Finale.h"

void request() {
  if (strncmp(line,"GO ",3)) Wheels::cancel();
  if (!strcmp(line,"ARC?")) {
    Wheels::stop();
    identified = true;
    peer.println("ARC EYES 1");
  } else if (!identified) {
    disconnectPeer(); return;
  } else if (!strcmp(line,"PING")) {
    peer.println("OK");
  } else if (!strcmp(line,"STOP")) {
    Wheels::stop();
    peer.println("STOPPED");
  } else if (!strcmp(line,"WHEELS")) {
    peer.printf("WHEELS %s\n",Wheels::status());
  } else if (Wheels::active) {
    Wheels::stop();
    peer.println("DENIED busy");
  } else if (!strncmp(line,"PREP ",5)) {
    if (!Wheels::prepare(line+5)) peer.printf("DENIED %s\n",Wheels::status());
    else peer.printf("TOKEN %s %08lX\n",line+5,(unsigned long)Wheels::nonce);
  } else if (!strncmp(line,"GO ",3)) {
    int i=Wheels::consume(line);
    if (i<0) peer.println("DENIED locked");
    else if (i!=1 && distanceMm()<600) peer.println("DENIED front range");
    else if (!peer.connected() || peer.available() || Serial.available() || !Wheels::fire(i))
      peer.println("DENIED input or timing");
    else peer.println("PULSE 100");
  } else if (!strcmp(line,"RANGE")) {
    range();
  } else if (used == 6 && !strncmp(line,"FACE ",5)) {
    const char *p = strchr(codes, line[5]);
    if (!p) { disconnectPeer(); return; }
    // 25 ms period. Idle, listen, think, speak = 3, 6, 9, 12 ms high.
    showEye(p-codes);
    peer.printf("FACE %c\n", line[5]);
  } else {
    disconnectPeer(); return;
  }
  lastHost = millis();
}

void setup() {
  startEnableCheck();
  for (auto pin : quiet) {
    pinMode(pin, OUTPUT);
    digitalWrite(pin, LOW);
  }
  pinMode(echo, INPUT);
  Serial.begin(115200);
  reportEnables();
  Wheels::tick();
  if (!ledcSetup(channel, 40, 12)) return;
  ledcWrite(channel, 0);
  ledcAttachPin(facePin, channel);
  // Low or released with weak internal 3.3 V pull-up. A5 never drives back.
  if (gpio_set_direction(facePin, GPIO_MODE_INPUT_OUTPUT_OD) != ESP_OK ||
      gpio_set_pull_mode(facePin, GPIO_PULLUP_ONLY) != ESP_OK) return;
  // Listen on the physical pad, then explicitly route high speed channel 0.
  attachInterrupt(27,eyeEdge,CHANGE);
  gpio_matrix_out(facePin,LEDC_HS_SIG_OUT0_IDX+channel,false,false);
  WiFi.persistent(false);
  // Enable the radio entropy source without advertising an unpaired AP.
  if (!WiFi.mode(WIFI_STA) || !prefs.begin("arc-eyes", false)) return;
  WiFi.disconnect(false);
  snprintf(ssid, sizeof(ssid), "ARC-Eyes-%06X", (unsigned)(ESP.getEfuseMac() & 0xffffff));
  key = prefs.getString("psk", "");
  Wheels::verified=false; // No network motion during the showcase.
  Serial.printf("ARC WHEELS 1 %s\n",Wheels::status());
  paired = startAP();
  outputOK = true;
  Serial.println("ARC EYES 1 | G27 monitor | D preview | ? read pad | P private Wi-Fi | X forget");
}

void loop() {
  Wheels::tick();
  Finale::tick();
  if (Finale::active) {delay(1);return;}
  if (Serial.available()) {
    Wheels::stop();
    char c=Serial.read();
    if(Finale::prompt||c=='~'||c=='#'||(c>='0'&&c<='3')){
      Finale::handle(c);return;
    }
    if(c=='W') Serial.printf("ARC WHEELS 1 %s\n",Wheels::status());
    if(c=='E')reportEnables();
    if(!outputOK)return;
    if (c=='?') reportEye();
    if (c=='!') disconnectPeer();
    if (c=='D' && !connected) {
      preview=0; previewAt=millis(); showEye(0);
    }
    if (c=='P') pairUSB();
    if (c=='X') {
      disconnectPeer();
      if (paired) { server.end(); WiFi.softAPdisconnect(true); }
      paired=false;
      prefs.remove("psk"); key="";
      Serial.println("Pairing cleared");
    }
  }
  if (!outputOK) {delay(100);return;}
  if (preview>=0 && millis()-previewAt>=1800) {
    previewAt=millis();
    if (++preview>=5) quietFace();
    else showEye(preview%4);
  }
  if (connected && (!peer.connected() || millis()-lastHost >= (Wheels::pending>=0?650U:4500U))) disconnectPeer();
  if (paired && server.hasClient()) {
    WiFiClient next=server.available();
    if (connected || Finale::prompt || Finale::active || Finale::step>0) next.stop();
    else {
      quietFace();
      peer=next;
      peer.setNoDelay(true);
      lastHost=millis();
      connected=true;
    }
  }
  for (int i=0; i<32 && connected && peer.available(); ++i) {
    int c=peer.read();
    if (c=='\n') {
      line[used]=0;
      request();
      used=0;
    } else if (c<32 || c>126 || used>=sizeof(line)-1) disconnectPeer();
    else line[used++]=char(c);
  }
  delay(1);
}
