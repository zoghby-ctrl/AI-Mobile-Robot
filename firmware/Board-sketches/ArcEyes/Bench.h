#pragma once
// USB-only raised-wheel checkout. No persistent or wireless permission.
// One local, fresh operator confirmation per test. Never queue or retry a move.
namespace Bench {
bool spent=false, moving=false, prompt=false;
// Stand-only checkout: one channel per physical keypress. No remote entry.
int nextSide=0;
bool stand=false, seen=false;
uint32_t opened=0, blueAt=0;
char expected[48], input[48];
size_t used=0;
bool ready() {
  return outputOK && !connected && !spent && !moving && !Wheels::active &&
    !Wheels::verified && !Wheels::fault && Wheels::idleLow() && millis()>=2500;
}
void cancel() { prompt=false; used=0; }
void tick() {
  if (moving && stand && Wheels::active) {
    int levels=enableLevels();
    int selected=nextSide==0 ? 2 : 1;
    if (levels & selected) seen=true;
    if (levels & (3-selected)) {
      Wheels::fault=true;
      Wheels::stop();
    }
  }
  if (prompt && (!ready() || millis()-opened>=650)) cancel();
  if (moving && !Wheels::active) {
    moving=false;
    showEye(0);
    blueAt=millis();
    if (stand) {
      bool ok=seen && !Wheels::fault && Wheels::idleLow() && millis()-Wheels::started>=100;
      Serial.printf("STAND END %c %s\n",'A'+nextSide, ok?"LOW":"CHECK");
      nextSide++;
      spent=!ok || nextSide>=2;
      return;
    }
    Serial.println(!Wheels::fault && Wheels::idleLow() ?
      "BENCH END LOW" : "BENCH END CHECK");
  }
  if (blueAt && millis()-blueAt>750) {
    if (!connected && preview<0) quietFace();
    blueAt=0;
  }
}
void execute() {
  bool valid=prompt && used==strlen(expected) && !memcmp(input,expected,used);
  cancel();
  if (!valid || !ready() || millis()-opened>=650 || Serial.available()) {
    Serial.println("BENCH DENIED"); return;
  }
  int mm=0;
  if (stand) {
    if (nextSide>=2 || millis()-Wheels::stopped<1000) {
      Serial.println("STAND LOCKED"); return;
    }
  } else {
    mm=distanceMm();
    if (mm<600 || mm>4000) { Serial.printf("BENCH RANGE %d\n",mm); return; }
  }
  Wheels::tick();
  if (!ready() || Serial.available() || millis()-opened>=650) {
    Serial.println("BENCH DENIED"); return;
  }
  spent=true;
  // The caller has attested to the wired driver checks for this one pulse.
  // Restore the default lock before servicing any network input.
  seen=false;
  moving=Wheels::benchForward(opened, stand?nextSide:-1);
  if (!moving) { Serial.println("BENCH DENIED"); return; }
  preview=-1;
  showEye(1);
  if (stand) Serial.printf("STAND START %c 100\n",'A'+nextSide);
  else Serial.printf("BENCH START 100 %d\n",mm);
}
bool handle(char c) {
  if (c=='!') { cancel(); return false; }
  if (prompt) {
    if (c=='\n') execute();
    else if (c<' ' || c>'~' || used>=sizeof(input)-1) cancel();
    else input[used++]=c;
    return true;
  }
  if (c=='B') {
    Serial.printf("BENCH 1 %s\n",spent?"SPENT":ready()?"READY":"LOCKED");
    return true;
  }
  if (c=='U') {
    if (ready()) Serial.printf("BENCH RANGE %d\n",distanceMm());
    else Serial.println("BENCH LOCKED");
    return true;
  }
  if (c=='~') {
    Serial.printf("STAND 1 %s\n",!ready()?"LOCKED":nextSide==0?"A":"B");
    return true;
  }
  if (c!='@' && c!='#') return false;
  if (nextSide && c=='@') { Serial.println("BENCH LOCKED"); return true; }
  if (!ready() || Serial.available()) { Serial.println("BENCH LOCKED"); return true; }
  stand=c=='#';
  unsigned long token=esp_random();
  if (stand) snprintf(expected,sizeof expected,"RAISED ISOLATED %c %08lX",'A'+nextSide,token);
  else snprintf(expected,sizeof expected,"CHECKED RAISED FORWARD %08lX",token);
  opened=millis(); used=0; prompt=true;
  if (stand) Serial.printf("STAND TOKEN %c %08lX\n",'A'+nextSide,token);
  else Serial.printf("BENCH TOKEN %08lX\n",token);
  return true;
}
}
