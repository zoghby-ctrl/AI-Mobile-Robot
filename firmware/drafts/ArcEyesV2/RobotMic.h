#pragma once
#include <driver/i2s.h>

// INMP441, L/R grounded. Open only during an explicit five-second listen.
// One frame = 100 ms of mono signed LE PCM. No microphone data in flash.
namespace RobotMic {
constexpr auto port=I2S_NUM_0;
constexpr int samples=1600;
int16_t pcm[samples];
int32_t words[2*160];
bool installed=false;
int remaining=0;
uint32_t since, lastBlock;
void close() {
  remaining=0;
  if (!installed) return;
  i2s_driver_uninstall(port);
  installed=false;
  pinMode(4,OUTPUT);digitalWrite(4,LOW);
  pinMode(19,OUTPUT);digitalWrite(19,LOW);
  memset(pcm,0,sizeof(pcm));
  memset(words,0,sizeof(words));
}
bool readBlock() {
  for(int n=0;n<samples;n+=160) {
    size_t got=0;
    if (i2s_read(port,words,sizeof(words),&got,pdMS_TO_TICKS(60))!=ESP_OK ||
        got!=sizeof(words)) return false;
    for (int j=0;j<160;j++) {
      // Original robot used slot A. Scale 24-bit I2S data with ~24 dB gain.
      int32_t v=words[2*j]>>12;
      pcm[n+j]=v>32767?32767:v< -32768?-32768:v;
    }
  }
  return true;
}
bool begin() {
  close();
  i2s_config_t cfg={};
  cfg.mode=i2s_mode_t(I2S_MODE_MASTER|I2S_MODE_RX);
  cfg.sample_rate=16000;
  cfg.bits_per_sample=I2S_BITS_PER_SAMPLE_32BIT;
  cfg.channel_format=I2S_CHANNEL_FMT_RIGHT_LEFT;
  cfg.communication_format=I2S_COMM_FORMAT_STAND_I2S;
  cfg.intr_alloc_flags=ESP_INTR_FLAG_LEVEL1;
  cfg.dma_buf_count=12;
  cfg.dma_buf_len=160;
  i2s_pin_config_t pins={};
  pins.mck_io_num=pins.data_out_num=I2S_PIN_NO_CHANGE;
  pins.bck_io_num=4;
  pins.ws_io_num=19;
  pins.data_in_num=34;
  if (i2s_driver_install(port,&cfg,0,nullptr)!=ESP_OK) return false;
  installed=true;
  if (i2s_set_pin(port,&pins)!=ESP_OK || !readBlock()) {close();return false;}
  remaining=50;
  lastBlock=since=millis();
  return true;
}
void tick() {
  if (installed && (millis()-since>7500 || millis()-lastBlock>750)) close();
}
}
