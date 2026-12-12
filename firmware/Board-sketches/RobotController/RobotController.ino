// ESP32-WROOM-32 DevKit, Arduino-ESP32 2.0.17. Assembly checkout.
#include <Wire.h>
#include <U8g2lib.h>
#include <driver/i2s.h>
#include "face_frames.h"

#ifndef ROBOT_OLED_I2C
#define ROBOT_OLED_I2C 0   // 1 only for an I2C-configured display
#endif
#if ROBOT_OLED_I2C
U8G2_SSD1309_128X64_NONAME0_F_HW_I2C oled(U8G2_R0, 25, 22, 21);
#else
U8G2_SSD1309_128X64_NONAME0_F_4W_SW_SPI oled(U8G2_R0, 18, 23, 27, 26, 25);
#endif
constexpr uint8_t pcaAddress = 0x40;
constexpr i2s_port_t port = I2S_NUM_0;
constexpr uint8_t trig = 14, echo = 34;
constexpr size_t audioRate = 8000;
constexpr size_t audioBytes = 5 * audioRate;
constexpr unsigned long faceTimeoutMs = 120000;
uint8_t selected = 0;
bool servosReady, micReady, oledReady = true;
unsigned long lastReport;

bool writeRegister(uint8_t reg, uint8_t value) {
  Wire.beginTransmission(pcaAddress);
  Wire.write(reg);
  Wire.write(value);
  return Wire.endTransmission() == 0;
}

// At 50 Hz one frame lasts 20 ms. Zero disables just this channel.
bool setPulse(uint8_t channel, uint16_t microseconds) {
  uint16_t ticks = (uint32_t(microseconds) * 4096 + 10000) / 20000;
  Wire.beginTransmission(pcaAddress);
  Wire.write(uint8_t(0x06 + 4 * channel));  // LEDn_ON_L
  Wire.write(uint8_t(0));
  Wire.write(uint8_t(0));
  Wire.write(uint8_t(ticks));
  Wire.write(uint8_t(microseconds ? ticks >> 8 : 0x10));  // Full OFF
  return Wire.endTransmission() == 0;
}

bool initializeServos() {
  if (!Wire.begin(21, 22, 100000)) return false;
  if (!writeRegister(0x00, 0x30)) return false;  // Sleep, auto-increment on
  if (!writeRegister(0xFE, 121)) return false;   // 50 Hz, nominal 25 MHz clock
  if (!writeRegister(0x01, 0x04)) return false;  // Non-inverted totem-pole
  for (uint8_t ch = 0; ch < 16; ++ch) {
    if (!setPulse(ch, 0)) return false;
  }
  if (!writeRegister(0x00, 0x20)) return false;  // Wake
  delay(2);
  return true;
}


// Attempt each channel even after an I2C error. Never print during a binary frame.
bool releaseServos() {
  bool ok = true;
  for (uint8_t ch = 0; ch < 4; ++ch) {
    if (!setPulse(ch, 0)) ok = false;
  }
  return ok;
}

void reportServoFault() {
  servosReady = false;
  Serial.println("PCA communication fault. Cut servo rail and inspect wiring.");
}

bool initMic() {
  i2s_config_t config = {};
  config.mode = static_cast<i2s_mode_t>(I2S_MODE_MASTER | I2S_MODE_RX);
  config.sample_rate = 2 * audioRate;
  config.bits_per_sample = I2S_BITS_PER_SAMPLE_32BIT;
  config.channel_format = I2S_CHANNEL_FMT_ONLY_LEFT;
  config.communication_format = I2S_COMM_FORMAT_STAND_I2S;
  config.intr_alloc_flags = ESP_INTR_FLAG_LEVEL1;
  config.dma_buf_count = 4;
  config.dma_buf_len = 256;
  i2s_pin_config_t pins = {};
  pins.mck_io_num = I2S_PIN_NO_CHANGE;
  pins.bck_io_num = 4;
  pins.ws_io_num = 19;
  pins.data_out_num = I2S_PIN_NO_CHANGE;
  pins.data_in_num = 35;
  if (i2s_driver_install(port, &config, 0, nullptr) != ESP_OK) return false;
  if (i2s_set_pin(port, &pins) == ESP_OK) return true;
  i2s_driver_uninstall(port);
  return false;
}

uint8_t faceMode = 0;
bool previewCycle = false, showRange = false;
unsigned long faceStart, lastFrame;
char latestRange[28] = "Range: waiting";

void setFace(uint8_t mode) {
  faceMode = mode;
  previewCycle = false;
  faceStart = millis();
}

void animateFace() {
  unsigned long now = millis();
  if (!oledReady || now - lastFrame < 90) return;
  // Recover from a laptop disconnect while listening, thinking or speaking.
  if (!previewCycle && faceMode && now - faceStart >= faceTimeoutMs) setFace(0);
  lastFrame = now;
  unsigned long frame = (now - faceStart) / 95;
  uint8_t mode = previewCycle ? (frame / 24) % 4 : faceMode;
  oled.clearBuffer();
  oled.drawXBMP(0, 0, 128, 64, eyeFrames[mode][frame % 24]);
  if (showRange) {
    oled.setFont(u8g2_font_6x12_tf);
    oled.drawStr(2, 63, latestRange);
  }
  oled.sendBuffer();
}

// B requests exactly five seconds of 8 kHz G.711 mu-law audio over the
// existing 115200 baud USB UART. Keep binary payload and diagnostics separate.
uint8_t encodeMuLaw(int sample) {
  const int sign = sample < 0 ? 0x80 : 0;
  int magnitude = min(abs(sample), 32635) + 132;
  int exponent = 7;
  for (int mask = 0x4000; exponent && !(magnitude & mask); mask >>= 1) --exponent;
  return ~(sign | (exponent << 4) | ((magnitude >> (exponent + 3)) & 15));
}

void captureVoice() {
  if (!micReady) {
    setFace(0);
    Serial.println("MIC_UNAVAILABLE");
    return;
  }
  setFace(1);
  int32_t samples[256];
  uint8_t encoded[128];
  size_t bytes = 0;
  // Discard old DMA blocks from idle time.
  for (int j = 0; j < 10; ++j) {
    if (i2s_read(port, samples, sizeof(samples), &bytes, 0) != ESP_OK || !bytes) break;
  }
  Serial.printf("ECU_AUDIO_MULAW_%u %u\r\n", audioRate, audioBytes);
  const unsigned long start = millis();
  bool good = true, releaseFailed = false;
  for (size_t sent = 0; sent < audioBytes;) {
    // A release request must not wait for the entire five-second capture.
    // Discard other bench commands so a queued trim cannot move a servo later.
    while (Serial.available()) {
      const int key = Serial.read();
      if (key == '!' && servosReady && !releaseServos()) releaseFailed = true;
      if (key == 'I') good = false;
    }
    const size_t wanted = min(sizeof(encoded), audioBytes - sent);
    const size_t required = wanted * 2 * sizeof(int32_t);
    bytes = 0;
    if (!good || millis() - start > 6000 ||
        i2s_read(port, samples, required, &bytes, pdMS_TO_TICKS(100)) != ESP_OK ||
        bytes != required) {
      // Preserve the frame boundary but stop retrying a failed I2S read.
      memset(encoded, 0xFF, wanted);
      good = false;
    } else {
      for (size_t i = 0; i < wanted; ++i) {
        int a = samples[2*i] >> 15, b = samples[2*i+1] >> 15;
        encoded[i] = encodeMuLaw((a + b) / 2);
      }
    }
    Serial.write(encoded, wanted);
    sent += wanted;
    if (good) animateFace();
  }
  Serial.println(good ? "ECU_AUDIO_OK" : "ECU_AUDIO_FAULT");
  if (releaseFailed) reportServoFault();
  setFace(good ? 2 : 0);
}

void command(char c) {
  if (c == 'B') { captureVoice(); return; }
  const char* modes = "ILTS";
  const char* match = c ? strchr(modes, c) : nullptr;
  if (match) { setFace(match - modes); return; }
  if (c == 'A') { previewCycle = true; faceStart = millis(); return; }
  if (c == 'D') { showRange = !showRange; return; }
  if (c >= '0' && c <= '3') {
    selected = c - '0';
    Serial.printf("Selected CH%u\n", selected);
    return;
  }
  if (!servosReady) return;
  bool ok;
  if (c == '!') {
    ok = releaseServos();
  } else if (c == 'c' || c == 'l' || c == 'r' || c == 'x') {
    const int pulse = c == 'c' ? 1500 : c == 'l' ? 1450 : c == 'r' ? 1550 : 0;
    ok = setPulse(selected,pulse);
  } else return;
  if (!ok) reportServoFault();
}

void setup() {
  // Absorb UART bursts while a full OLED buffer is being transferred.
  Serial.setTxBufferSize(2048);
  Serial.begin(115200);
  pinMode(trig, OUTPUT);
  digitalWrite(trig, LOW);
  pinMode(echo, INPUT);
  servosReady = initializeServos();  // starts Wire and disables every PWM channel
#if ROBOT_OLED_I2C
  // Release reset before probing modules that expose the reset pin.
  pinMode(25, OUTPUT);
  digitalWrite(25, LOW);
  delay(10);
  digitalWrite(25, HIGH);
  delay(30);
  uint8_t addr;
  for (addr = 0x3C; addr <= 0x3D; ++addr) {
    Wire.beginTransmission(addr);
    if (Wire.endTransmission() == 0) break;
  }
  oledReady = addr <= 0x3D;
  if (oledReady) oled.setI2CAddress(addr << 1);
  else Serial.println("OLED missing at 0x3C/0x3D. Check I2C mode, reset and wiring.");
#endif
  if (oledReady) oled.begin();
  micReady = initMic();
  Serial.printf("PCA %s; mic I2S %s. 0 pan, 1 tilt, 2 left, 3 right. c centre, l/r trim, x release, ! release all.\n",
                servosReady ? "ready" : "fault", micReady ? "ready" : "fault");
}

void loop() {
  while (Serial.available()) command(Serial.read());
  animateFace();
  if (millis() - lastReport < 500) return;
  lastReport = millis();
  digitalWrite(trig, HIGH);
  delayMicroseconds(10);
  digitalWrite(trig, LOW);
  unsigned long us = pulseIn(echo, HIGH, 30000);
  if (us) snprintf(latestRange, sizeof(latestRange), "Range %.1f cm", us * 0.01715);
  else snprintf(latestRange, sizeof(latestRange), "Range: no echo");
  long peak = -1;
  if (micReady) {
    int32_t buf[256];
    size_t count = 0;
    if (i2s_read(port, buf, sizeof(buf), &count, pdMS_TO_TICKS(25)) == ESP_OK && count) {
      peak = 0;
      for (size_t i = 0; i < count / sizeof(buf[0]); i++) peak = max(peak, labs(buf[i] >> 8));
    }
  }
  Serial.printf("%s  |  mic peak %ld\n", latestRange, peak);
}
