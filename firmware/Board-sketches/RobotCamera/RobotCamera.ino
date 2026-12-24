#include "esp_camera.h"
#include <WiFi.h>
#include <Preferences.h>
#include <esp_system.h>

//
// WARNING!!! PSRAM IC required for UXGA resolution and high JPEG quality
//            Ensure ESP32 Wrover Module or other board with PSRAM is selected
//            Partial images will be transmitted if image exceeds buffer size
//
//            You must select partition scheme from the board menu that has at least 3MB APP space.
//            Face Recognition is DISABLED for ESP32 and ESP32-S2, because it takes up from 15
//            seconds to process single frame. Face Detection is ENABLED if PSRAM is enabled as well

// ===================
// Select camera model
// ===================
//#define CAMERA_MODEL_WROVER_KIT // Has PSRAM
//#define CAMERA_MODEL_ESP_EYE // Has PSRAM
//#define CAMERA_MODEL_ESP32S3_EYE // Has PSRAM
//#define CAMERA_MODEL_M5STACK_PSRAM // Has PSRAM
//#define CAMERA_MODEL_M5STACK_V2_PSRAM // M5Camera version B Has PSRAM
//#define CAMERA_MODEL_M5STACK_WIDE // Has PSRAM
//#define CAMERA_MODEL_M5STACK_ESP32CAM // No PSRAM
//#define CAMERA_MODEL_M5STACK_UNITCAM // No PSRAM
#define CAMERA_MODEL_AI_THINKER // Has PSRAM
//#define CAMERA_MODEL_TTGO_T_JOURNAL // No PSRAM
//#define CAMERA_MODEL_XIAO_ESP32S3 // Has PSRAM
// ** Espressif Internal Boards **
//#define CAMERA_MODEL_ESP32_CAM_BOARD
//#define CAMERA_MODEL_ESP32S2_CAM_BOARD
//#define CAMERA_MODEL_ESP32S3_CAM_LCD
//#define CAMERA_MODEL_DFRobot_FireBeetle2_ESP32S3 // Has PSRAM
//#define CAMERA_MODEL_DFRobot_Romeo_ESP32S3 // Has PSRAM
#include "camera_pins.h"

// Standalone network. Generate one password per board and keep it in NVS.
bool cameraReady = false;
bool startRobotNetwork() {
  Preferences settings;
  if (!settings.begin("robot-camera", false)) return false;
  String password = settings.getString("ap-pass", "");
  if (password.length() != 12) {
    const char alphabet[] = "ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnpqrstuvwxyz23456789";
    password = "";
    for (int i = 0; i < 12; ++i) password += alphabet[esp_random() % (sizeof(alphabet)-1)];
    if (password.length() != 12 || !settings.putString("ap-pass", password)) {
      settings.end();
      return false;
    }
  }
  settings.end();
  uint8_t mac[6];
  if (esp_efuse_mac_get_default(mac) != ESP_OK) return false;
  char ssid[28];
  // The first three MAC bytes can be identical across an entire batch.
  snprintf(ssid, sizeof(ssid), "ECU-RobotCam-%02X%02X%02X", mac[3], mac[4], mac[5]);
  if (!WiFi.softAP(ssid, password.c_str())) return false;
  return true;
}

bool startCameraServer();
void setupLedFlash(int pin);

void setup() {
  Serial.begin(115200);
  Serial.println();

  camera_config_t config = {};
  config.ledc_channel = LEDC_CHANNEL_0;
  config.ledc_timer = LEDC_TIMER_0;
  config.pin_d0 = Y2_GPIO_NUM;
  config.pin_d1 = Y3_GPIO_NUM;
  config.pin_d2 = Y4_GPIO_NUM;
  config.pin_d3 = Y5_GPIO_NUM;
  config.pin_d4 = Y6_GPIO_NUM;
  config.pin_d5 = Y7_GPIO_NUM;
  config.pin_d6 = Y8_GPIO_NUM;
  config.pin_d7 = Y9_GPIO_NUM;
  config.pin_xclk = XCLK_GPIO_NUM;
  config.pin_pclk = PCLK_GPIO_NUM;
  config.pin_vsync = VSYNC_GPIO_NUM;
  config.pin_href = HREF_GPIO_NUM;
  config.pin_sccb_sda = SIOD_GPIO_NUM;
  config.pin_sccb_scl = SIOC_GPIO_NUM;
  config.pin_pwdn = PWDN_GPIO_NUM;
  config.pin_reset = RESET_GPIO_NUM;
  config.xclk_freq_hz = 20000000;
  config.frame_size = FRAMESIZE_UXGA;
  config.pixel_format = PIXFORMAT_JPEG; // for streaming
  //config.pixel_format = PIXFORMAT_RGB565; // for face detection/recognition
  config.grab_mode = CAMERA_GRAB_WHEN_EMPTY;
  config.fb_location = CAMERA_FB_IN_PSRAM;
  config.jpeg_quality = 12;
  config.fb_count = 1;

  // if PSRAM IC present, init with UXGA resolution and higher JPEG quality
  //                      for larger pre-allocated frame buffer.
  if(config.pixel_format == PIXFORMAT_JPEG){
    if(psramFound()){
      config.jpeg_quality = 10;
      config.fb_count = 2;
      config.grab_mode = CAMERA_GRAB_LATEST;
    } else {
      // Limit the frame size when PSRAM is not available
      config.frame_size = FRAMESIZE_SVGA;
      config.fb_location = CAMERA_FB_IN_DRAM;
    }
  } else {
    // Best option for face detection/recognition
    config.frame_size = FRAMESIZE_240X240;
#if CONFIG_IDF_TARGET_ESP32S3
    config.fb_count = 2;
#endif
  }

#if defined(CAMERA_MODEL_ESP_EYE)
  pinMode(13, INPUT_PULLUP);
  pinMode(14, INPUT_PULLUP);
#endif

  // camera init
  esp_err_t err = esp_camera_init(&config);
  if (err != ESP_OK) {
    Serial.printf("Camera init failed with error 0x%x\n", err);
    return;
  }

  sensor_t * s = esp_camera_sensor_get();
  if (!s) {
    Serial.println("Camera sensor unavailable. Check ribbon and reset.");
    return;
  }
  // initial sensors are flipped vertically and colors are a bit saturated
  if (s->id.PID == OV3660_PID) {
    s->set_vflip(s, 1); // flip it back
    s->set_brightness(s, 1); // up the brightness just a bit
    s->set_saturation(s, -2); // lower the saturation
  }
  // drop down frame size for higher initial frame rate
  if(config.pixel_format == PIXFORMAT_JPEG){
    if (s->set_framesize(s, FRAMESIZE_QVGA) != 0) {
      Serial.println("Camera QVGA setup failed.");
      return;
    }
  }

#if defined(CAMERA_MODEL_M5STACK_WIDE) || defined(CAMERA_MODEL_M5STACK_ESP32CAM)
  s->set_vflip(s, 1);
  s->set_hmirror(s, 1);
#endif

#if defined(CAMERA_MODEL_ESP32S3_EYE)
  s->set_vflip(s, 1);
#endif

  // A working AP does not establish that the sensor delivers JPEGs.
  bool valid = false;
  for (int attempt = 0; attempt < 3 && !valid; ++attempt) {
    camera_fb_t *fb = esp_camera_fb_get();
    if (fb) {
      valid = fb->format == PIXFORMAT_JPEG && fb->len >= 4 &&
              fb->buf[0] == 0xff && fb->buf[1] == 0xd8 &&
              fb->buf[fb->len-2] == 0xff && fb->buf[fb->len-1] == 0xd9;
      if (valid) Serial.printf("JPEG check OK %ux%u, %u bytes\n",
                               unsigned(fb->width), unsigned(fb->height), unsigned(fb->len));
      esp_camera_fb_return(fb);
    }
    if (!valid) delay(100);
  }
  if (!valid) {
    Serial.println("No complete JPEG. Check power and camera ribbon, then reset.");
    return;
  }

// Setup LED FLash if LED pin is defined in camera_pins.h
#if defined(LED_GPIO_NUM)
  setupLedFlash(LED_GPIO_NUM);
#endif

  if (!WiFi.mode(WIFI_AP) || !startRobotNetwork()) {
    WiFi.mode(WIFI_OFF);
    Serial.println("Camera Wi-Fi setup failed. Check power and restart.");
    return;
  }
  if (!startCameraServer()) {
    WiFi.mode(WIFI_OFF);
    Serial.println("Camera HTTP setup failed. Check configuration and restart.");
    return;
  }

  cameraReady = true;
  Serial.printf("Wi-Fi: %s. Send P over USB to show credentials. Keep the log private.\n",
                WiFi.softAPSSID().c_str());
  Serial.print("Camera Ready! Use 'http://");
  Serial.print(WiFi.softAPIP());
  Serial.println("' to connect");
  Serial.println("Still /capture | Stream http://192.168.4.1:81/stream");
}

void loop() {
  // Do not write the password to normal boot logs.
  if (cameraReady && Serial.available() && Serial.read() == 'P') {
    Preferences settings;
    if (settings.begin("robot-camera", true)) {
      Serial.printf("Wi-Fi: %s\nPassword: %s\n", WiFi.softAPSSID().c_str(),
                    settings.getString("ap-pass", "").c_str());
      settings.end();
    } else {
      Serial.println("Cannot read saved password. Check NVS and restart.");
    }
  }
  delay(20);
}
