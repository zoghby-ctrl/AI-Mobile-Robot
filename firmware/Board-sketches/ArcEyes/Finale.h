#pragma once
// Local, raised-chassis performance. A fresh USB exchange for each finite step.
namespace Finale {
constexpr auto ch=RMT_CHANNEL_1;
int step=0, joint=-1;
bool active=false,prompt=false,seen=false;
uint32_t opened=0,start=0;
char expected[36],buf[36];
size_t n=0;
bool clearPins(){return !digitalRead(16)&&!digitalRead(33)&&!digitalRead(32);}
bool safe(){
  return outputOK&&!connected&&!Wheels::fault&&!Wheels::verified&&
    !Wheels::active&&Wheels::idleLow()&&clearPins()&&millis()>=2500;
}
void halt(){
  Wheels::stop();
  if(joint>=0){
    digitalWrite(joint,LOW);
    gpio_matrix_out(joint,SIG_GPIO_OUT_IDX,false,false);
    if(rmt_tx_stop(ch)!=ESP_OK) Wheels::fault=true;
    joint=-1;
  }
  active=prompt=false;
}
void abortRun(){
  halt(); step=3; quietFace();
  Serial.println("FINALE STOP");
}
bool gesture(int pin){
  rmt_config_t cfg=RMT_DEFAULT_CONFIG_TX(gpio_num_t(pin),ch);
  cfg.clk_div=80;
  cfg.tx_config.idle_output_en=true;
  cfg.tx_config.idle_level=RMT_IDLE_LEVEL_LOW;
  cfg.tx_config.loop_en=false;
  joint=pin;
  if(rmt_config(&cfg)!=ESP_OK||rmt_tx_stop(ch)!=ESP_OK) return false;
  if(gpio_set_direction(gpio_num_t(pin),GPIO_MODE_INPUT_OUTPUT)!=ESP_OK)return false;
  rmt_item32_t seq[61]={};
  for(int i=0;i<60;i++){
    int s=pin==16?12:6, x=i%(4*s);
    int shift=x<s?x:x<3*s?2*s-x:x-4*s;
    int width=i>=48?1500:1500+shift*50/s;
    seq[i].level0=1; seq[i].duration0=width; seq[i].duration1=20000-width;
  }
  if(rmt_fill_tx_items(ch,seq,61,0)!=ESP_OK||!safe())return false;
  return rmt_tx_start(ch,true)==ESP_OK;
}
void tick(){
  if(prompt && millis()-opened>=650) {abortRun();return;}
  if(!active)return;
  if(Wheels::fault||Serial.available()){abortRun();return;}
  if(step==0){
    if(enableLevels()==3)seen=true;
    if(Wheels::active)return;
  }else{
    if(digitalRead(joint))seen=true;
    if(millis()-start<1200)return;
  }
  halt();
  if(!safe()||!seen){abortRun();return;}
  Serial.printf("FINALE END %d LOW\n",step);
  ++step;
}
void handle(char c){
  if(c=='!'){abortRun();return;}
  if(prompt){
    if(c!='\n'){
      if(n>=sizeof(buf)-1||c<' '||c>'~'){abortRun();return;}
      buf[n++]=c; return;
    }
    prompt=false;
    if(n!=strlen(expected)||memcmp(buf,expected,n)||millis()-opened>=650||
       Serial.available()||!safe()){abortRun();return;}
    preview=-1; seen=false; start=millis();
    bool ok=step==0?Wheels::benchForward(opened):gesture(step==1?33:16);
    if(!ok){abortRun();return;}
    active=true;
    showEye(step==0?2:3);
    Serial.printf("FINALE START %d\n",step);return;
  }
  if(c=='~'){
    Serial.printf("FINALE 1 %d %s\n",step,safe()?"LOW":"LOCKED");return;
  }
  if(c>='0'&&c<='3'&&!connected&&outputOK){
    preview=-1; showEye(c-'0'); return;
  }
  if(c!='#'||step>=3||!safe()||Serial.available()){abortRun();return;}
  unsigned long token=esp_random();
  snprintf(expected,sizeof expected,"RAISED SHOW %d %08lX",step,token);
  opened=millis();n=0;prompt=true;
  Serial.printf("FINALE TOKEN %d %08lX\n",step,token);
}
}
