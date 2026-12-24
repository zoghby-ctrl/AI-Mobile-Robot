// Classic ESP32-WROOM, Arduino-ESP32 2.0.17. RD6 USB gestures, short wheel pulses and on-demand range.
// Isolate wheel and servo power for upload. Software cannot control pins during reset.
#include <Arduino.h>
#include <driver/rmt.h>
#include <esp_system.h>
#include <soc/gpio_sig_map.h>

constexpr uint8_t pins[] = {16, 32, 33};
constexpr const char *names[] = {"HEAD", "LEFT", "WAVE", "FORWARD", "BACKWARD", "TURNLEFT", "TURNRIGHT",
                                 "STEP", "PIVOT"};
constexpr uint8_t motors[] = {5,17,21,22}; // IN1..4, channel A left
constexpr uint8_t pairs[][2] = {{0,2},{1,3},{1,2},{0,3},{0,2},{0,3}};
constexpr int trig=14, echo=35;  // Divider midpoint. The old microphone SD must be disconnected.
constexpr int firstAuto = 7;
constexpr uint32_t driveMs(int action) { return action >= firstAuto ? 100 : 240; }
constexpr uint8_t quietPins[] = {5, 17, 21, 22, 4, 19, 14, 18, 23, 25, 26, 27};
constexpr int count = 60;
constexpr uint32_t durationMs = count * 20;
constexpr uint32_t tokenMs = 1800;
volatile uint32_t edges[3];
uint32_t baseline[3], started, issued, stoppedAt, packetAt, completed, lastPing;
uint32_t bootId;
int active = -1, pending = -1;
bool fault, discard;
char line[40], expected[40];
size_t used;

void IRAM_ATTR rise0() { ++edges[0]; }
void IRAM_ATTR rise1() { ++edges[1]; }
void IRAM_ATTR rise2() { ++edges[2]; }

static void groundPin(int i) {
  // Set the GPIO latch before disconnecting the peripheral from the pad.
  digitalWrite(pins[i], LOW);
  gpio_matrix_out(pins[i], SIG_GPIO_OUT_IDX, false, false);
}

static void stopDrive() {
  for (int n=0; n<4; ++n) {
    digitalWrite(motors[n], LOW);
    gpio_matrix_out(motors[n], SIG_GPIO_OUT_IDX, false, false);
    if (rmt_tx_stop(rmt_channel_t(n+3)) != ESP_OK) fault = true;
  }
}

static void halt() {
  pending = -1;
  if (active >= 3) {
    stopDrive();
    active = -1;
    stoppedAt = millis();
  } else if (active >= 0) {
    groundPin(active);
    if (rmt_tx_stop(rmt_channel_t(active)) != ESP_OK) fault = true;
    baseline[active] = edges[active];
    stoppedAt = millis();
    active = -1;
  }
  for (int i = 0; i < 3; ++i) groundPin(i);
}

static void fail() {
  halt();
  if (!fault) Serial.println("FAULT unexpected servo signal or pulse count");
  fault = true;
}

static void tick() {
  uint32_t now = millis();
  if (pending >= 0 && now - issued >= tokenMs) pending = -1;
  if (used && now - packetAt >= 500) {
    used = 0;
    pending = -1;
    discard = true;
  }
  if (fault) return;
  for (int i = 0; i < 3; ++i) {
    if (i != active && (digitalRead(pins[i]) || edges[i] != baseline[i])) {
      fail();
      return;
    }
  }
  if (active < 0) return;
  if (active >= 3) {
    if (now - started < driveMs(active)) return;
    int i = active;
    halt();
    if (fault) { Serial.println("FAULT drive stop"); return; }
    ++completed;
    Serial.printf("DONE %s stopped\n", names[i]);
    return;
  }
  uint32_t seen = edges[active] - baseline[active];
  if (seen > count) { fail(); return; }
  if (now - started < durationMs) return;
  int i = active;
  halt();
  if (fault || seen != count) { fail(); return; }
  ++completed;
  Serial.printf("DONE %s edges=%lu low=1\n", names[i], (unsigned long)seen);
}

static void showStatus() {
  Serial.printf("RD6 USB state=%s drive=%s edges=%lu,%lu,%lu levels=%d%d%d done=%lu up=%lu boot=%08lX sonar=14/35\n",
    fault ? "FAULT" : active >= 0 ? "BUSY" : pending >= 0 ? "PENDING" : "IDLE",
    fault ? "fault" : active >= 3 ? "busy" : "locked",
    (unsigned long)edges[0], (unsigned long)edges[1], (unsigned long)edges[2],
    digitalRead(16), digitalRead(32), digitalRead(33),
    (unsigned long)completed, (unsigned long)millis(), (unsigned long)bootId);
}

// Stay within the existing RD4 1450..1550 us bench range. Ramp out and
// back instead of switching abruptly between endpoints. End at neutral.
static int widthAt(int joint, int frame) {
  int step = joint == 0 ? 12 : 6;
  if (frame >= 48) return 1500;
  int t = frame % (4 * step);
  int offset = t < step ? t : t < 3 * step ? 2 * step - t : t - 4 * step;
  return 1500 + offset * 50 / step;
}

static void pulse(int i) {
  rmt_item32_t items[count + 1] = {};  // final zero ends transmission in hardware
  for (int n = 0; n < count; ++n) {
    int width = widthAt(i, n);
    items[n].level0 = 1;
    items[n].duration0 = width;
    items[n].duration1 = 20000 - width;
  }
  auto ch = rmt_channel_t(i);
  if (rmt_fill_tx_items(ch, items, count + 1, 0) != ESP_OK) { fail(); return; }
  active = i;
  started = millis();
  gpio_matrix_out(pins[i], RMT_SIG_OUT0_IDX + i, false, false);
  if (rmt_tx_start(ch, true) != ESP_OK) { fail(); return; }
  Serial.printf("PULSE %s 1200\n", names[i]);
}

// Report the trigger pad and both phases of the echo separately. A valid
// trigger readback at the ESP32 cannot prove that it arrived at the module.
static int rangeMm(bool diagnostic) {
  if (millis() - lastPing < 75) {
    if (diagnostic) Serial.println("SONAR wait");
    return -1;
  }
  lastPing = millis();
  if (digitalRead(echo)) {
    if (diagnostic) Serial.println("SONAR G35=high-before-trigger");
    return -1;
  }
  if (digitalRead(trig)) {
    if (diagnostic) Serial.println("SONAR G14=high-before-trigger");
    return -1;
  }
  delayMicroseconds(5);
  digitalWrite(trig, HIGH);
  delayMicroseconds(8);
  bool high = digitalRead(trig);
  delayMicroseconds(12);
  digitalWrite(trig, LOW);
  uint32_t sent = micros();
  if (!high || digitalRead(trig)) {
    if (diagnostic) Serial.println("SONAR G14=readback-failed");
    return -1;
  }
  while (!digitalRead(echo)) {
    if (micros() - sent > 30000) {
      if (diagnostic) Serial.println("SONAR G14=010 G35=no-rise");
      return -1;
    }
  }
  uint32_t rise = micros();
  while (digitalRead(echo)) {
    if (micros() - rise > 45000) {
      if (diagnostic) Serial.println("SONAR G14=010 G35=no-fall");
      return -1;
    }
  }
  uint32_t us = micros() - rise;
  if (diagnostic) {
    Serial.printf("SONAR G14=010 G35=rise:%luus width:%luus\n",
                  (unsigned long)(rise - sent), (unsigned long)us);
  }
  if (us < 117 || us > 23323) return -1;
  return (us * 343UL + 1000) / 2000;
}

// Each output has its own finite RMT sequence, including on USB loss.
static void drive(int i) {
  if (i >= firstAuto) {
    // Automatic steps require a new front echo even if the laptop saw a clear path.
    // The host spaces pings and limits the total steps, pivot count and session time.
    int mm = rangeMm(false);
    if (mm < 600 || (i == firstAuto ? mm < 1000 : mm >= 1000) ||
        millis() - issued >= 350 || Serial.available()) {
      Serial.println("DENIED front reading, timing or pending input");
      return;
    }
  }
  rmt_item32_t items[count+1] = {};
  for (int n=0; n<driveMs(i)/4; ++n) {
    items[n].level0=1;
    items[n].duration0=1500;
    items[n].duration1=2500;
  }
  active = i;
  for (int n : pairs[i-3]) {
    if (rmt_fill_tx_items(rmt_channel_t(n+3),items,count+1,0)!=ESP_OK) { fail(); return; }
  }
  started=millis();
  for (int n : pairs[i-3]) {
    gpio_matrix_out(motors[n], RMT_SIG_OUT0_IDX+n+3, false, false);
    if (rmt_tx_start(rmt_channel_t(n+3),true)!=ESP_OK) { fail(); return; }
  }
  Serial.printf("PULSE %s %lu\n", names[i], (unsigned long)driveMs(i));
}

static void packet() {
  int requested = pending;
  pending = -1;  // consume once, including on malformed or expired input
  if (!strcmp(line,"SONAR") && !fault && active < 0) {
    rangeMm(true);
    return;
  }
  if (!strcmp(line,"RANGE") && !fault && active < 0) {
    int mm = rangeMm(false);
    if (mm < 0) Serial.println("RANGE no valid echo");
    else Serial.printf("RANGE %d.%d cm\n", mm/10, mm%10);
    return;
  }
  if (fault || active >= 0 || millis() - stoppedAt < 500) {
    Serial.println("DENIED unavailable"); return;
  }
  if (requested >= 0 && millis() - issued < tokenMs && !strcmp(line, expected)) {
    if (requested < 3) pulse(requested);
    else drive(requested);
    return;
  }
  for (int i = 0; i < sizeof(names)/sizeof(names[0]); ++i) {
    if (!strncmp(line, "PREP ", 5) && !strcmp(line + 5, names[i])) {
      snprintf(expected, sizeof(expected), "GO %s %08lX", names[i], (unsigned long)esp_random());
      pending = i;
      issued = millis();
      Serial.printf("TOKEN %s\n", expected + 3);
      return;
    }
  }
  Serial.println("DENIED invalid or expired");
}

static void command(char c) {
  if (c == '!') {
    halt();
    used = 0;
    discard = false;
    Serial.println("STOP outputs low");
  } else if (c == '?') {
    pending = -1;
    if (used) { discard = true; used = 0; }
    showStatus();
  } else if (c == '\n') {
    if (used && !discard && active < 0) {
      line[used] = 0;
      packet();
    }
    used = 0;
    discard = false;
  } else if (active >= 0 || c < ' ' || c > '~' || used >= sizeof(line) - 1) {
    pending = -1;
    used = 0;
    discard = true;
  } else if (!discard) {
    if (!used) packetAt = millis();
    line[used++] = c;
  }
}

void setup() {
  for (auto pin : pins) {
    pinMode(pin, OUTPUT);
    digitalWrite(pin, LOW);
  }
  for (auto pin : quietPins) {
    pinMode(pin, OUTPUT);
    digitalWrite(pin, LOW);
  }
  pinMode(echo, INPUT);
  for (int i = 0; i < 7; ++i) {
    auto ch = rmt_channel_t(i);
    rmt_config_t cfg = RMT_DEFAULT_CONFIG_TX(gpio_num_t(i<3 ? pins[i] : motors[i-3]), ch);
    cfg.clk_div = 80;
    cfg.tx_config.idle_level = RMT_IDLE_LEVEL_LOW;
    cfg.tx_config.idle_output_en = true;
    cfg.tx_config.loop_en = false;
    if (rmt_config(&cfg) != ESP_OK || rmt_tx_stop(ch) != ESP_OK) fault = true;
    if (i<3) groundPin(i);
  }
  stopDrive();
  attachInterrupt(16, rise0, RISING);
  attachInterrupt(32, rise1, RISING);
  attachInterrupt(33, rise2, RISING);
  Serial.begin(115200);
  bootId = esp_random();
  stoppedAt = millis();
  showStatus();
}

void loop() {
  tick();
  for (int n = 0; n < 32 && Serial.available(); ++n) {
    tick();
    command(Serial.read());
  }
  delay(1);
}
