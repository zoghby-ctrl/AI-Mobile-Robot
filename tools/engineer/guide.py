"""A4 bench book for the single-board controller."""
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics as pm
from reportlab.pdfbase.ttfonts import TTFont

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "firmware/main-controller/ECU-Wiring-Direct.pdf"
OUT.parent.mkdir(exist_ok=True, parents=True)
for font, name in (("R","segoeui"),("B","segoeuib"),("M","consola"),("K","consolab")):
    pm.registerFont(TTFont(font, "C:/Windows/Fonts/"+name+".ttf"))
W,H=A4
c=Canvas(str(OUT),pagesize=A4)
c.setTitle("RobotDirect | ESP32-WROOM assembly and wiring")
c.setAuthor("ECU Robot Lab")
ink="#18191A"; orange="#FF671B"; hot="#B73A00"; slate="#4D565C"; light="#F3F4F4"; edge="#DADFE0"; pale="#FFF0E6"; white="#FFFFFF"
def box(x,y,w,h,col,r=0):
    c.setFillColor(HexColor(col))
    c.roundRect(x,H-y-h,w,h,r,fill=1,stroke=0)
def line(x,y,X,Y,col=edge,width=1):
    c.setStrokeColor(HexColor(col));c.setLineWidth(width);c.line(x,H-y,X,H-Y)
def t(x,y,s,size=10,font="R",col=ink,wide=None):
    if wide and pm.stringWidth(s,font,size)>wide+.25:raise ValueError((s,pm.stringWidth(s,font,size),wide))
    c.setFillColor(HexColor(col));c.setFont(font,size);c.drawString(x,H-y,s)
def p(x,y,s,w=500,size=10,font="R",col=ink,lead=None):
    lead=lead or size*1.4
    row=""
    for word in s.split():
        test=(row+" "+word).strip()
        if pm.stringWidth(test,font,size)>w:
            t(x,y,row,size,font,col,w);row=word;y+=lead
        else:row=test
    t(x,y,row,size,font,col,w)
    return y+lead
def head(n,tag,title,sub):
    box(36,29,26,22,orange,6)
    for x in (44,51):box(x,35,3,9,white,1.4)
    t(71,44,"ECU ROBOT LAB",11,"B")
    t(258,44,"ROBOTDIRECT    /    01",9.6,"K",slate)
    t(435,44,tag,9.6,"K",hot)
    line(36,62,559,62)
    t(36,100,title,26,"B",ink,523)
    p(36,121,sub,522,10.5,"R",slate)
    line(36,793,559,793)
    t(36,811,"MAIN CONTROLLER     /     15 DEC 2026     /     38-PIN ESP32-WROOM",8.5,"K",slate)
    t(518,811,f"0{n} / 03",9,"K",hot)
def h(y,s):
    box(36,y-11,4,14,orange)
    t(49,y,s,13,"B")
def node(x,y,w,title,detail,dark=False):
    box(x,y,w,50,ink if dark else light,6)
    t(x+12,y+20,title,10.6,"B",white if dark else ink,w-21)
    t(x+12,y+37,detail,9.2,"R","#F3F3F3" if dark else slate,w-20)
def arrow(x,y,X):
    line(x,y,X-5,y,orange,1.6)
    line(X-9,y-3,X-5,y,orange,1.6);line(X-9,y+3,X-5,y,orange,1.6)
def call(y,title,text,height):
    box(36,y,523,height,pale,6);t(49,y+18,title,10.6,"B",hot)
    end=p(49,y+34,text,494,9.7,"R",ink,13)
    assert end<y+height+5,(title,end,y+height)
def link(x,y,label,url):
    t(x,y,label,8.7,"B",hot)
    width=pm.stringWidth(label,"B",8.7)
    line(x,y+2,x+width,y+2,orange,.5)
    c.linkURL(url,(x,H-y-4,x+width,H-y+10),relative=0,thickness=0)
def row(y,name,text,height,bg=light):
    box(36,y,523,height,bg,4)
    t(47,y+16,name,9.7,"B",ink,123)
    end=p(177,y+16,text,369,9.5,"R",ink,12.6)
    assert end<=y+height+5,(name,end,y+height)
head(1,"01   /   POWER","Power and audio","One stationary robot, four positional MG90S servos and one chest speaker. This revision replaces the older wiring. Omit both BTS drivers and the PCA9685. Insulate the unused wheel motor leads.")
h(171,"Three supply paths")
node(36,189,147,"Protected DC source","Fuse, switch, distribution",True)
node(214,189,158,"Large buck · MD-22","Verify actual board first")
node(403,189,156,"Servo distribution","Pan, tilt, left, right")
node(214,252,158,"Small buck · LM2596","Measure 5.0 V at load")
node(403,252,156,"5 V accessories","HC-SR04 + one amp")
node(36,315,147,"Laptop USB","Data and board power",True)
node(214,315,158,"WROOM DevKit","VIN / 5V stays open")
node(403,315,156,"DevKit 3V3","INMP441 + 3.3 V OLED")
arrow(183,214,214);line(194,214,194,277,orange,1.6);arrow(194,277,214);arrow(183,340,214)
for y in (214,277,340):arrow(372,y,403)
call(381,"Common ground. Keep the two positive outputs separate.",
     "Join supply returns, DevKit GND, sensor GND and amplifier input ground at a low-impedance reference. Run servo returns directly to the large buck distribution. Keep high current out of the DevKit and breadboard. Never connect an amplifier speaker output to ground.",74)
h(487,"Set up with all loads disconnected")
row(501,"01   Source","Verify both buck part numbers and full input range against the actual protected pack, including full charge. Size the fuse, wire, connectors and switches to the load and wire ratings. Start with a current-limited bench supply.",55)
row(560,"02   Servo rail","For confirmed Tower Pro MG90S units, start at the published 4.8 V. Verify the actual servo ratings, peak demand and converter cooling. Provide a reachable servo power cut-off. Measure sag at the farthest servo. Never force a stall.",55)
row(619,"03   Logic rail","Check 5.0 V on the LM2596 with a meter before attaching accessories. Confirm current and temperature during sound playback. Use USB alone on the DevKit. Verify its 3.3 V regulator can supply both peripheral boards.",55)
h(700,"Chest speaker   /   fit one amplifier")
p(36,720,"Start with the wired PAM8403. Laptop headphone left to IN L, sleeve to audio GND. Select mono output and begin muted. Connect the 4 Ω / 3 W speaker across L+ and L- only. Leave R+ and R- separate and open. The XH-A158 is a Bluetooth alternative if its markings and speaker rating match. Pair it with the laptop and omit the analogue cable. No ESP32 speaker GPIO is needed.",518,10,"R",ink,14)
c.showPage()
head(2,"02   /   SIGNALS","Wire by GPIO number","Check the board label and orientation before terminating wires. This plan assumes a classic ESP32-WROOM DevKit with GPIO16 and GPIO17 available. Do not use a WROVER or S3 pinout.")
h(168,"Four direct PWM signals   /   50 Hz")
box(36,182,523,24,ink,4)
for x,name in [(47,"JOINT"),(205,"SIGNAL"),(307,"TEST"),(400,"CONNECTOR")]: t(x,198,name,9.1,"K",white)
for i,(name,gpio) in enumerate([("Head pan",16),("Head tilt",17),("Left shoulder",32),("Right shoulder",33)]):
    y=207+i*26
    box(36,y,523,25,light if i%2==0 else "#FAFAF9")
    t(47,y+17,name,10.3,"B"); t(205,y+17,"GPIO"+str(gpio),10.4,"K",hot)
    t(307,y+17,"@"+str(i)+"c",10.4,"K");t(400,y+17,"Signal / servo "+str(i),9.8,"R",slate)
p(36,329,"Use the robot’s left and right. Check the plug order on each servo. Route V+ and return to the large buck. Fit a 10 kΩ pull-down per signal. Confirm each servo accepts 3.3 V logic. If required, use a compatible non-inverting buffer with a defined low state at startup.",522,9.8,"R",slate,13.2)
h(391,"Display and microphone")
row(405,"SSD1309   /   SPI","Default 128 × 64 panel. D0 / CLK → 18, D1 / MOSI → 23, CS → 27, DC → 26, RES → 25. Use verified 3.3 V VCC and common GND.",43)
row(452,"SSD1309   /   I²C","Alternative only. Set ROBOT_OLED_I2C to 1 for an I²C panel. SDA → 21, SCL → 22, reset → 25 if exposed. 3V3 and GND. Pull-ups to 3V3 only. Check address 0x3C or 0x3D and the module jumpers.",56)
row(512,"INMP441   /   I²S","VDD → 3V3. GND and L/R → GND for left channel. SCK / BCLK → 4, WS → 19, SD / DOUT → 35. Keep the sound port clear and away from speaker vibration.",44)
h(586,"HC-SR04   /   protect the ECHO input")
p(36,606,"VCC to the small buck’s 5 V output. GND to common ground. TRIG from GPIO14. Check the module accepts a 3.3 V trigger. GPIO34 and GPIO35 are inputs only.",518,10,"R",ink,13.5)
box(36,642,523,87,light,6)
t(54,677,"ECHO",10.6,"K");line(84,673,132,673,ink,1.4)
box(132,662,72,22,ink,4);t(148,677,"2.2 kΩ",10,"K",white)
line(204,673,399,673,ink,1.4)
box(256,669,8,8,orange,4);line(260,677,260,697,ink,1.4)
line(260,697,297,697,ink,1.4);box(297,686,72,22,ink,4);t(312,701,"3.3 kΩ",10,"K",white)
line(369,697,399,697,ink,1.4);t(408,701,"GND",10.6,"K")
t(408,677,"GPIO34",11,"K",hot)
t(226,658,"3.0 V nominal",8.8,"B",hot)
t(54,717,"1% resistors",9.1,"R",slate)
p(36,750,"Check the pulse at the junction before connecting GPIO34. A 5 V ECHO pulse gives about 3.0 V with these values. A scope can verify the pulse level. Never wire ECHO directly to an ESP32 input.",520,10,"B",ink,14)
c.showPage()
head(3,"03   /   CHECKOUT","Flash and verify","Extract the entire ZIP first. The only file to upload is RobotDirect/RobotDirect.ino. It contains all display frames, the range sensor, microphone interface and four servo outputs.")
h(162,"Arduino IDE   /   ESP32 Dev Module")
p(36,182,"Install esp32 by Espressif Systems 2.0.17 and U8g2 2.36.19. Select the DevKit port, confirm the display setting on page 2 and upload with servo power disconnected. Open Serial Monitor at 115200 baud, 8N1, with Newline selected. Confirm the RobotDirect startup message.",522,10.1,"R",ink,14.2)
row(234,"01   Display","Send A to cycle eyes. Send I for idle, L to listen, T to think or S to speak. Check the screen returns to idle. These letters set the face only.",43)
row(281,"02   Range and mic","Move a flat target in front of the sensor. Check reported distance changes. D toggles the distance overlay. Speech should change the mic peak. A ready status alone cannot establish microphone quality.",55)
row(340,"03   Servo check","Support all joints. With the servo rail off, scope each output for 50 Hz and 1,500 µs at centre. Power down, connect one unloaded servo without a horn, then apply its verified rail. Send the matching centre code on page 2.",55)
row(399,"04   Trim and stop","For channel 0, @0l and @0r select 1,450 and 1,550 µs. Substitute 1, 2 or 3 for the other joints. One channel runs at a time for about 1.5 s. Send ! to release PWM. Cut servo power directly if a joint binds or fails to stop.",55)
h(481,"USB and audio   /   close Serial Monitor first")
p(36,501,"One program may own the port at a time. With servo power off and volume low, the optional Windows check records five seconds in memory and plays it back. Replace COM5 with the actual DevKit port.",519,10,"R",ink,14)
box(36,539,523,45,ink,5)
t(49,557,"py -3 -m pip install pyserial",10.1,"M",white)
t(49,573,"py -3 Optional-PC\\ListenCheck.py COM5",10.1,"M",white)
p(36,603,"For offline AI on the team laptop, start Ollama and run scripts/windows/Start-Robot-USB.cmd --port COM5 from the project root. The INMP441 sends five-second clips over USB. Whisper transcribes them. Reviewed replies or Qwen Instruct answer. Laptop speech feeds the amplifier. Ctrl+C ends the session. Generated text cannot drive servos.",518,9.7,"R",ink,13)
h(672,"Record before handover")
t(36,692,"DevKit / port  _____________________    OLED mode  ___________    Servo rail under load  ______ V",9.6)
t(36,712,"LM2596 under load  ______ V     Four centres checked  _____     Mic / audio  _____     Initials  ______",9.6)
t(36,735,"Build checks passed for SPI and I²C. The engineer must verify physical fit, power, travel and sound.",9.4,"B",hot,524)
link(36,758,"ESP32 pinout","https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32/esp32-devkitc/user_guide.html")
link(122,758,"Servo power","https://learn.adafruit.com/using-servos-with-circuitpython/hardware")
link(202,758,"MG90S","https://towerpro.com.tw/product/mg90s-3/")
link(260,758,"HC-SR04","https://learn.adafruit.com/ultrasonic-sonar-distance-sensors/pinouts")
link(326,758,"INMP441","https://invensense.tdk.com/wp-content/uploads/2015/02/INMP441.pdf")
link(393,758,"LM2596","https://www.ti.com/product/LM2596")
link(453,758,"PAM8403","https://www.diodes.com/datasheet/download/PAM8403.pdf")
c.showPage()
c.save()
