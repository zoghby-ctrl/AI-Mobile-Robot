// Separate display board: Arduino Uno R3 + 28-pin parallel 2.4" ST7789V shield.
// USB control or optional receive-only ARC eye signal on A5 (SCL).
#include <MCUFRIEND_kbv.h>
#include "EyeReceiver.h"
#include "eyes.h"

MCUFRIEND_kbv panel;
constexpr uint16_t ink[] = {0x1eff, 0x37b2, 0xfda4, 0xa55f};
constexpr char modes[] = "ILTS";  // idle, listening, thinking, speaking
uint16_t detected;
uint8_t previous[64];
uint8_t mode, lastMode = 255, rotation = 1;
bool testing, cycling, inverted;
uint32_t started, lastFrame;
EyeReceiver receiver;
volatile uint8_t pendingEye = 255;
bool linked;
uint32_t lastEye;
// Read-only A5 diagnostic. V returns statistics since the previous V request.
// ADC units are 1/256 of AVcc. One sample takes about 104 us.
volatile uint8_t vMin=255, vMax=0;
volatile uint16_t vTotal=0, vHigh=0, vRises=0, vPeriod=0, vWidth=0, vMatches=0;

ISR(ADC_vect) {
  uint8_t level=ADCH;
  if (level<vMin) vMin=level;
  if (level>vMax) vMax=level;
  if (vTotal<65535) {
    ++vTotal;
    if (level>=105) ++vHigh;
  }
  bool wasHigh=receiver.high;
  uint16_t elapsed=receiver.period;
  uint8_t code = receiver.sample(level);
  if (!wasHigh && receiver.high) {
    vPeriod=elapsed+1;
    vWidth=receiver.width;
    if (vRises<65535) ++vRises;
  }
  if (code < 4) {
    pendingEye=code;
    if (vMatches<65535) ++vMatches;
  }
}

void reportSignal() {
  noInterrupts();
  uint8_t lo=vMin, hi=vMax;
  uint16_t total=vTotal, above=vHigh, rises=vRises, period=vPeriod, width=vWidth, hits=vMatches;
  vMin=255;
  vMax=0;
  vTotal=vHigh=vRises=vPeriod=vWidth=vMatches=0;
  interrupts();
  Serial.print(F("A5 min=")); Serial.print(lo);
  Serial.print(F(" max=")); Serial.print(hi);
  Serial.print(F(" n=")); Serial.print(total);
  Serial.print(F(" high=")); Serial.print(above);
  Serial.print(F(" rises=")); Serial.print(rises);
  Serial.print(F(" period=")); Serial.print(period);
  Serial.print(F(" width=")); Serial.print(width);
  Serial.print(F(" hits=")); Serial.println(hits);
}

void startReceiver() {
  pinMode(A5, INPUT);  // Never enable a 5 V pull-up. No Wire/I2C on this pin.
  DIDR0 |= _BV(ADC5D);
  ADMUX = _BV(REFS0) | _BV(ADLAR) | 5;
  ADCSRB = 0;
  ADCSRA = _BV(ADEN) | _BV(ADSC) | _BV(ADATE) | _BV(ADIE) |
           _BV(ADIF) | _BV(ADPS2) | _BV(ADPS1) | _BV(ADPS0);
}

void identify() {
  Serial.print(F("RD4FACE 1 ID=0x"));
  Serial.print(detected, HEX);
  Serial.print(F(" driver=0x7789 rotation="));
  Serial.print(rotation);
  Serial.print(F(" face="));
  Serial.print(testing ? 'O' : cycling ? 'A' : modes[mode]);
  Serial.println(linked ? F(" A5=active") : F(" A5=waiting"));
}

void selectFace(uint8_t next, bool preview = false) {
  if (testing) {
    panel.fillScreen(TFT_BLACK);
    memset(previous, 255, sizeof(previous));
  }
  mode = next;
  testing = false;
  cycling = preview;
  started = millis();
  lastFrame = started - 95;
}

void testCard() {
  testing = true;
  cycling = false;
  const uint16_t bars[] = {TFT_RED, TFT_GREEN, TFT_BLUE, TFT_WHITE};
  panel.fillScreen(TFT_BLACK);
  for (uint8_t i = 0; i < 4; ++i) panel.fillRect(i * 80, 0, 80, 160, bars[i]);
  panel.setTextSize(3);
  panel.setTextColor(TFT_WHITE);
  panel.setCursor(34, 188);
  panel.print(F("RD4  /  320x240"));
  Serial.print(F("FACE RGBW readback"));
  for (uint8_t i = 0; i < 4; ++i) {
    Serial.print(' ');
    Serial.print(panel.readPixel(i * 80 + 40, 80), HEX);
  }
  Serial.println();
  started = millis();
}

// Render 3x horizontal spans. Identical bands require no TFT writes.
void frame(uint8_t state, uint8_t index) {
  uint16_t pos = pgm_read_word(faceStartOffsets + state * 24 + index);
  uint8_t y = 0;
  while (y < 64) {
    uint8_t h = pgm_read_byte(faceRuns + pos++);
    uint8_t row = pgm_read_byte(faceRuns + pos++);
    bool dirty = state != lastMode;
    for (uint8_t i = y; i < y + h; ++i) {
      if (previous[i] != row) dirty = true;
      previous[i] = row;
    }
    if (dirty) {
      const uint8_t *p = rowSpans + pgm_read_word(rowOffsets + row);
      uint8_t count = pgm_read_byte(p++);
      int16_t x = 0;
      while (count--) {
        int16_t left = 3 * pgm_read_byte(p++) - 32;
        int16_t right = 3 * pgm_read_byte(p++) - 32;
        if (left > x) panel.fillRect(x, 24 + 3*y, left - x, 3*h, TFT_BLACK);
        panel.fillRect(left, 24 + 3*y, right - left, 3*h, ink[state]);
        x = right;
      }
      if (x < 320) panel.fillRect(x, 24 + 3*y, 320 - x, 3*h, TFT_BLACK);
    }
    y += h;
  }
  lastMode = state;
}

void setup() {
  Serial.begin(115200);
  detected = panel.readID();
  panel.begin(0x7789);  // ID printed on the red 320 x 240 shield
  panel.setRotation(rotation);
  panel.fillScreen(TFT_BLACK);
  selectFace(0);
  frame(0, 0);
  startReceiver();
  identify();
}

void loop() {
  while (Serial.available()) {
    char c = Serial.read();
    const char *match = c ? strchr(modes, c) : nullptr;
    if (match) selectFace(match - modes);
    else if (c == '?') identify();
    else if (c == 'V') reportSignal();
    else if (c == 'O') testCard();
    else if (c == 'A') selectFace(0, true);
    else if (c == '!') selectFace(0);
    else if (c == 'R') {
      rotation = 4 - rotation;
      panel.setRotation(rotation);
      panel.fillScreen(TFT_BLACK);
      lastMode = 255;
      selectFace(0);
    } else if (c == 'N') {
      inverted = !inverted;
      panel.invertDisplay(inverted);
    }
  }
  uint32_t now = millis();
  noInterrupts();
  uint8_t next = pendingEye;
  pendingEye = 255;
  interrupts();
  if (next < 4) {
    linked = true;
    lastEye = now;
    if (next != mode || cycling || testing) selectFace(next);
  } else if (linked && now - lastEye > 450) {
    linked = false;
    selectFace(0);
  }
  if (testing) {
    if (now - started >= 3200) selectFace(0);
    return;
  }
  if (now - lastFrame < 95) return;
  lastFrame = now;
  if (!linked && !cycling && mode && now - started >= 120000) {
    selectFace(0);
    return;
  }
  uint32_t tick = (now - started) / 95;
  frame(cycling ? (tick / 24) % 4 : mode, tick % 24);
}
