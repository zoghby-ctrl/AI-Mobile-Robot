// INMP441 (L/R at GND for left), Arduino-ESP32 core 2.0.17 on the classic ESP32.
#include <driver/i2s.h>
constexpr i2s_port_t port = I2S_NUM_0;
bool ready = false;

void setup() {
  Serial.begin(115200);
  i2s_config_t config = {};
  config.mode = static_cast<i2s_mode_t>(I2S_MODE_MASTER | I2S_MODE_RX);
  config.sample_rate = 16000;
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
  ready = i2s_driver_install(port, &config, 0, nullptr) == ESP_OK
       && i2s_set_pin(port, &pins) == ESP_OK;
  Serial.println(ready ? "INMP441 level test: speak near the port." : "I2S setup failed.");
}

void loop() {
  if (!ready) { delay(100); return; }
  int32_t samples[256];
  int32_t peak = 0;
  for (int block = 0; block < 12; ++block) {
    size_t bytes = 0;
    if (i2s_read(port, samples, sizeof(samples), &bytes, pdMS_TO_TICKS(100)) != ESP_OK || !bytes) {
      Serial.println("I2S read timeout");
      return;
    }
    for (size_t i = 0; i < bytes / sizeof(samples[0]); ++i) {
      int32_t value = samples[i] >> 8;
      peak = max(peak, abs(value));
    }
  }
  Serial.printf("Peak amplitude: %ld\n", static_cast<long>(peak));
}
