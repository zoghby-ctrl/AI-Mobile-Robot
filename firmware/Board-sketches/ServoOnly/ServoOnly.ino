// Classic ESP32-WROOM, Arduino-ESP32 2.0.17. No display, network or drive commands.
// Isolate wheel and servo power for upload. Software cannot control pins during reset.
#include <Arduino.h>
#include <driver/rmt.h>
#include <esp_system.h>
#include <soc/gpio_sig_map.h>

constexpr uint8_t pins[] = {16, 32, 33};
constexpr const char *names[] = {"HEAD", "LEFT", "WAVE"};
constexpr uint8_t quietPins[] = {5, 17, 21, 22, 4, 19, 14, 18, 23, 25, 26, 27};
constexpr int count = 60;
constexpr uint32_t durationMs = count * 20;
constexpr uint32_t tokenMs = 1800;
volatile uint32_t edges[3];
uint32_t baseline[3], started, issued, stoppedAt, packetAt, completed;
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

static void halt() {
  pending = -1;
  if (active >= 0) {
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
  Serial.printf("RD5 USB state=%s drive=disabled edges=%lu,%lu,%lu levels=%d%d%d done=%lu up=%lu\n",
    fault ? "FAULT" : active >= 0 ? "BUSY" : pending >= 0 ? "PENDING" : "IDLE",
    (unsigned long)edges[0], (unsigned long)edges[1], (unsigned long)edges[2],
    digitalRead(16), digitalRead(32), digitalRead(33),
    (unsigned long)completed, (unsigned long)millis());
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

static void packet() {
  int requested = pending;
  pending = -1;  // consume once, including on malformed or expired input
  if (fault || active >= 0 || millis() - stoppedAt < 500) {
    Serial.println("DENIED unavailable"); return;
  }
  if (requested >= 0 && millis() - issued < tokenMs && !strcmp(line, expected)) {
    pulse(requested);
    return;
  }
  for (int i = 0; i < 3; ++i) {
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
  for (int i = 0; i < 3; ++i) {
    auto ch = rmt_channel_t(i);
    rmt_config_t cfg = RMT_DEFAULT_CONFIG_TX(gpio_num_t(pins[i]), ch);
    cfg.clk_div = 80;
    cfg.tx_config.idle_level = RMT_IDLE_LEVEL_LOW;
    cfg.tx_config.idle_output_en = true;
    cfg.tx_config.loop_en = false;
    if (rmt_config(&cfg) != ESP_OK || rmt_tx_stop(ch) != ESP_OK) fault = true;
    groundPin(i);
  }
  attachInterrupt(16, rise0, RISING);
  attachInterrupt(32, rise1, RISING);
  attachInterrupt(33, rise2, RISING);
  Serial.begin(115200);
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
