// Optional wired-only viewer for the AI Thinker ESP32-CAM, Arduino ESP32 2.0.17.
// Replaces the Wi-Fi sketch until you upload RobotCamera again. No radio/server.
// Only UART TX is needed after upload. Never connect adapter 5 V logic to ESP RX.
#include "esp_camera.h"

constexpr uint32_t VIDEO_BAUD = 1000000;
constexpr framesize_t VIDEO_SIZE = FRAMESIZE_CIF; // 400 x 296
constexpr int JPEG_QUALITY = 13;
static bool ready = false;

void setup() {
  Serial.begin(VIDEO_BAUD);
  camera_config_t cfg = {};
  cfg.ledc_channel = LEDC_CHANNEL_0;
  cfg.ledc_timer = LEDC_TIMER_0;
  cfg.pin_d0 = 5;
  cfg.pin_d1 = 18;
  cfg.pin_d2 = 19;
  cfg.pin_d3 = 21;
  cfg.pin_d4 = 36;
  cfg.pin_d5 = 39;
  cfg.pin_d6 = 34;
  cfg.pin_d7 = 35;
  cfg.pin_xclk = 0;
  cfg.pin_pclk = 22;
  cfg.pin_vsync = 25;
  cfg.pin_href = 23;
  cfg.pin_sccb_sda = 26;
  cfg.pin_sccb_scl = 27;
  cfg.pin_pwdn = 32;
  cfg.pin_reset = -1;
  cfg.xclk_freq_hz = 20000000;
  cfg.pixel_format = PIXFORMAT_JPEG;
  cfg.frame_size = VIDEO_SIZE;
  cfg.jpeg_quality = JPEG_QUALITY;
  const bool psram = psramFound();
  cfg.fb_location = psram ? CAMERA_FB_IN_PSRAM : CAMERA_FB_IN_DRAM;
  cfg.fb_count = psram ? 2 : 1;
  cfg.grab_mode = psram ? CAMERA_GRAB_LATEST : CAMERA_GRAB_WHEN_EMPTY;
  const esp_err_t err = esp_camera_init(&cfg);
  if (err != ESP_OK) {
    Serial.printf("Camera initialization failed 0x%x\n", err);
    return;
  }
  sensor_t *sensor = esp_camera_sensor_get();
  if (sensor) {
    sensor->set_gainceiling(sensor, GAINCEILING_8X);
    sensor->set_ae_level(sensor, 1);
  }
  ready = true;
}

// Drop incomplete frames before writing the ECUV header. No text in a live stream.
static unsigned badFrames = 0;
void cameraMiss() {
  if (++badFrames >= 5) {
    ready = false;
    esp_camera_deinit();
    Serial.println("No complete JPEG. Check power and ribbon, then reset.");
  }
  delay(20);
}

void loop() {
  if (!ready) { delay(500); return; }
  camera_fb_t *frame = esp_camera_fb_get();
  if (!frame) { cameraMiss(); return; }
  if (frame->format == PIXFORMAT_JPEG && frame->len >= 4 && frame->len <= 524288 &&
      frame->buf[0] == 0xff && frame->buf[1] == 0xd8 &&
      frame->buf[frame->len-2] == 0xff && frame->buf[frame->len-1] == 0xd9) {
    badFrames = 0;
    // ECUV followed by a little-endian byte count and exactly one JPEG.
    const uint32_t length = frame->len;
    Serial.write(reinterpret_cast<const uint8_t*>("ECUV"), 4);
    Serial.write(reinterpret_cast<const uint8_t*>(&length), 4);
    Serial.write(frame->buf, length);
  } else {
    esp_camera_fb_return(frame);
    cameraMiss();
    return;
  }
  esp_camera_fb_return(frame);
  delay(1);
}
