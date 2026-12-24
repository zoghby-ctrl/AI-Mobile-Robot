// ARC Wi-Fi v2, classic ESP32-WROOM, Arduino-ESP32 2.0.17.
// No default motion. Keep all actuator power isolated during upload and checks.
#include <Arduino.h>
#include <WiFi.h>
#include <Preferences.h>
#include <driver/gpio.h>
#include <esp_system.h>
#include "Motion.h"
#include "RobotMic.h"

constexpr int trig=14, echo=35, channel=0;
constexpr gpio_num_t facePin=GPIO_NUM_27;
constexpr uint8_t quiet[] = {5,17,21,22,16,32,33,4,19,18,23,25,26,14,27};
WiFiServer server(8247, 1);
WiFiClient peer;
Preferences prefs;
String key;
char ssid[26], line[40];
size_t used;
bool paired, outputOK, connected, identified;
uint32_t lastHost, lastPing, packetStart;
bool preview;
uint32_t previewStart;

void quietFace() {
  if (outputOK) ledcWrite(channel, 0);
}

void disconnectPeer() {
  Motion::stop();
  RobotMic::close();
  preview=false;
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

int rangeMm() {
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

void setFace(int index) {
  ledcWrite(channel,(4096U*3*(1+index)+12)/25);
}

void request() {
  if (strncmp(line,"GO ",3)) Motion::pending=-1;
  if (!strcmp(line,"ARC?")) {
    Motion::stop();
    RobotMic::close();
    identified = true;
    peer.println("ARC EYES 2");
  } else if (!identified) {
    disconnectPeer(); return;
  } else if (!strcmp(line,"PING")) {
    peer.println("OK");
  } else if (!strcmp(line,"STOP")) {
    Motion::stop();
    RobotMic::close();
    setFace(0);
    peer.println("STOPPED");
  } else if (!strcmp(line,"STATUS")) {
    peer.printf("STATE %s MIC=%d\n",Motion::status(),RobotMic::installed);
  } else if (!strcmp(line,"NEXT") && RobotMic::installed) {
    if (!RobotMic::readBlock() ||
        peer.write((uint8_t*)RobotMic::pcm,sizeof(RobotMic::pcm))!=sizeof(RobotMic::pcm)) {
      disconnectPeer();return;
    }
    RobotMic::lastBlock=millis();
    if (--RobotMic::remaining==0) { RobotMic::close();setFace(2); }
  } else if (RobotMic::installed || Motion::active>=0) {
    disconnectPeer();return;
  } else if (!strcmp(line,"MIC")) {
    Motion::stop();
    bool ok=RobotMic::begin();
    setFace(ok?1:0);
    peer.println(ok?"PCM 16000 50 3200":"MIC ERROR");
  } else if (!strcmp(line,"ARM SERVOS") || !strcmp(line,"ARM WHEELS")) {
    bool ok=Motion::arm(line[4]=='S'?1:2);
    peer.println(ok?"ARMED":"DENIED fault");
  } else if (!strncmp(line,"PREP ",5)) {
    int i=Motion::prepare(line+5);
    if (i<0) peer.println("DENIED locked or busy");
    else peer.printf("TOKEN %s %08lX\n",Motion::actions[i],(unsigned long)Motion::nonce);
  } else if (!strncmp(line,"GO ",3)) {
    int i=Motion::consume(line);
    if (i<0) {Motion::stop();peer.println("DENIED expired");}
    else if (i>=3 && i!=4 && rangeMm()<600) {
      Motion::stop();peer.println("DENIED front range");
    } else if (!peer.connected() || peer.available() || Serial.available() ||
               !Motion::fire(i)) {
      Motion::stop();peer.println("DENIED input or timing");
    } else peer.printf("PULSE %lu\n",(unsigned long)Motion::duration(i));
  } else if (!strcmp(line,"RANGE")) {
    int mm=rangeMm();
    const char* reasons[]={"","wait","high","no-rise","no-fall","invalid"};
    if (mm<0) peer.printf("RANGE %s\n",reasons[-mm]);
    else peer.printf("RANGE %d\n",mm);
  } else if (used == 6 && !strncmp(line,"FACE ",5)) {
    const char *codes = "ILTS";
    const char *p = strchr(codes, line[5]);
    if (!p) { disconnectPeer(); return; }
    // 25 ms period. Idle, listen, think, speak = 3, 6, 9, 12 ms high.
    setFace(p-codes);
    peer.printf("FACE %c\n", line[5]);
  } else {
    disconnectPeer(); return;
  }
  lastHost = millis();
}

void setup() {
  for (auto pin : quiet) {
    pinMode(pin, OUTPUT);
    digitalWrite(pin, LOW);
  }
  pinMode(echo, INPUT);
  pinMode(34,INPUT);
  Motion::begin();
  Serial.begin(115200);
  if (!ledcSetup(channel, 40, 12)) return;
  ledcWrite(channel, 0);
  ledcAttachPin(facePin, channel);
  // Low or released with weak internal 3.3 V pull-up. A5 never drives back.
  if (gpio_set_direction(facePin, GPIO_MODE_OUTPUT_OD) != ESP_OK ||
      gpio_set_pull_mode(facePin, GPIO_PULLUP_ONLY) != ESP_OK) return;
  WiFi.persistent(false);
  // Enable the radio entropy source without advertising an unpaired AP.
  if (!WiFi.mode(WIFI_STA) || !prefs.begin("arc-eyes", false)) return;
  WiFi.disconnect(false);
  snprintf(ssid, sizeof(ssid), "ARC-Eyes-%06X", (unsigned)(ESP.getEfuseMac() & 0xffffff));
  key = prefs.getString("psk", "");
  paired = startAP();
  outputOK = true;
  Serial.println("ARC EYES 2 | G27 eyes | MIC=34 | sonar=14/35 | USB ? status, ! lock");
}

void loop() {
  Motion::tick();
  RobotMic::tick();
  if (!outputOK) { delay(100); return; }
  if (Serial.available()) {
    char c=Serial.read();
    if (c=='!') {disconnectPeer();Serial.println("STOPPED");}
    if (c=='?') Serial.printf("ARC EYES 2 %s low=%d mic=34 echo=35 eye=27\n",
        Motion::status(),Motion::pinsLow());
    if (c=='D' && !connected) {preview=true;previewStart=millis();}
    if (c=='P') pairUSB();
    if (c=='X') {
      disconnectPeer();
      if (paired) { server.end(); WiFi.softAPdisconnect(true); }
      paired=false;
      prefs.remove("psk"); key="";
      Serial.println("Pairing cleared");
    }
  }
  if (preview) {
    int stage=(millis()-previewStart)/1500;
    if (stage>=4) {preview=false;quietFace();}
    else setFace(stage);
  }
  if (connected && (!peer.connected() || millis()-lastHost >= (Motion::group?900:4500)
       || (used && millis()-packetStart>350))) disconnectPeer();
  if (paired && server.hasClient()) {
    WiFiClient next=server.available();
    if (connected) next.stop();
    else {
      preview=false;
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
    else {
      if (!used) packetStart=millis();
      line[used++]=char(c);
    }
  }
  delay(1);
}
