"""Presentation hardware for the square-grille CAD assembly (all dimensions in mm).

Parts in the source file keep their positions. Unmeasured modules are illustrative
envelopes, not fit-checked manufacturing drawings. No add-ons or external assets.
"""
import math
from math import sin, cos, pi
import bpy
from mathutils import Vector, Matrix

# Matching sRGB colour slots in studio.mjs.
COLORS = {
    11:"1359a7",12:"077964",13:"ce8a30",14:"be2730",15:"292f39",16:"e7e7d5",
    17:"416374",18:"ba652d",19:"ffce45",20:"35e794",21:"969da9",22:"613d8b",
    23:"243d68",24:"14697e",25:"815338",26:"488ced",27:"316041",28:"090d1b",
    29:"b6d7e8",30:"e55e1f",31:"fa4642",32:"343d50",33:"e6b360",34:"255ca8",
}
MATERIALS = {}
PARTS = ("Frame", "DevKit", "Camera", "OLED", "Microphone", "Pan", "Tilt",
         "Left shoulder", "Right shoulder", "Speaker", "Amplifier", "Sonar",
         "Servo regulator", "LM2596", "3S pack", "Harness", "Protection",
         "Running gear", "Head cover", "Torso cover", "Grille", "Arms",
         "Rear power cover", "Sonar mount", "Neck", "Carrier", "Head loom")
COLLECTIONS = {}
# Local axes for a board seen from above, in front, or from the rear.
TOP = Matrix.Identity(3)
FRONT = Matrix.Rotation(pi/2, 3, "X")
REAR = Matrix.Rotation(pi,3,"Z") @ FRONT


def classify(name):
    if "pivot washer" in name:
        return 21  # fixed to the outside face of an arm
    prefixes = (
        (1,("DevKit",)),(2,("ESP32-CAM","Camera flex","OV2640","Lens")),
        (3,("2.42","OLED package","OLED pixel","OLED |")),(4,("INMP441",)),
        (5,("Neck pan","Pan servo")),(6,("Neck tilt","Tilt servo")),
        (7,("Shoulder left",)),(8,("Shoulder right",)),
        (9,("Speaker",)),(11,("HC-SR04","Ultrasonic","Transducer mesh")),
        (17,("TT ","Kit motor","Moulded wheel","Recessed axle","Tyre","65 x 26")),
        (18,("P12","P13","P14","P15")),(19,("P05","P06")),
        (20,("P08","Grille mounting")),(21,("P10",)),(22,("P09",)),
        (23,("P03","MD-35")),(24,("P11","Opposite tilt")),(25,("P07",)),
        (26,("OLED connection",))
    )
    return next((n for n,starts in prefixes if name.startswith(starts)),0)


def register(obj, part, finish, joint=0):
    if part not in COLLECTIONS:
        c = bpy.data.collections.new("ECU %02d · %s" % (part,PARTS[part]))
        bpy.context.scene.collection.children.link(c)
        COLLECTIONS[part] = c
    COLLECTIONS[part].objects.link(obj)
    obj["component"] = part
    obj["surface"] = finish
    obj["joint"] = joint
    obj.data.materials.append(MATERIALS[finish])
    return obj


class Module:
    """Local XY is the component surface, with +Z facing the viewer."""
    def __init__(self, part, centre, basis=TOP, joint=0):
        self.part,self.centre,self.basis,self.joint = part,Vector(centre),basis,joint

    def mesh(self, name, pts, faces, mat, bevel=0, joint=None):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata([self.centre+self.basis @ Vector(p) for p in pts],[],faces)
        mesh.update()
        obj = bpy.data.objects.new(PARTS[self.part]+" / "+name,mesh)
        if bevel:
            mod = obj.modifiers.new("Edge radius", "BEVEL")
            mod.width, mod.segments, mod.limit_method = bevel, 2, "ANGLE"
        return register(obj,self.part,mat,self.joint if joint is None else joint)

    def box(self,x,y,z,w,h,d,mat=15,b=.06,name="Housing",joint=None):
        pts=[(x+i*w/2,y+j*h/2,z+k*d/2) for k in (-1,1)
             for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))]
        return self.mesh(name,pts,[(3,2,1,0),(4,5,6,7)]+
                         [(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)],mat,b,joint)

    def lathe(self,x,y,profile,mat,n=24,name="Turned part",joint=None):
        pts=[(x+r*cos(2*pi*i/n),y+r*sin(2*pi*i/n),z) for r,z in profile for i in range(n)]
        faces=[(k*n+i,k*n+(i+1)%n,(k+1)*n+(i+1)%n,(k+1)*n+i)
               for k in range(len(profile)-1) for i in range(n)]
        faces += [tuple(reversed(range(n))),tuple(range(len(pts)-n,len(pts)))]
        return self.mesh(name,pts,faces,mat,0,joint)

    def cyl(self,x,y,z,r,h,mat=5,n=20,b=.07,name="Pin",joint=None):
        a,c=z-h/2,z+h/2
        b=min(r*.22,b,h*.4)
        profile=[(r-b,a),(r,a+b),(r,c-b),(r-b,c)] if b else [(r,a),(r,c)]
        return self.lathe(x,y,profile,mat,n,name,joint)

    def text(self,x,y,z,s,size,mat=16):
        curve=bpy.data.curves.new("Silkscreen","FONT")
        curve.body,curve.size,curve.align_x,curve.align_y=s,size,"CENTER","CENTER"
        curve.resolution_u=2
        obj=bpy.data.objects.new("Legend / "+s,curve)
        obj.matrix_world=Matrix.Translation(self.centre+self.basis @ Vector((x,y,z))) @ self.basis.to_4x4()
        register(obj,self.part,mat,self.joint)

    def line(self,path,r,mat,name="Wire",smooth=True):
        curve=bpy.data.curves.new(name,'CURVE')
        curve.dimensions='3D'
        curve.resolution_u=5
        curve.bevel_depth,curve.bevel_resolution=r,1
        curve.use_fill_caps=True
        sp=curve.splines.new('BEZIER' if smooth else 'POLY')
        pts=sp.bezier_points if smooth else sp.points
        pts.add(len(path)-1)
        for pt,co in zip(pts,path):
            v=self.centre+self.basis @ Vector(co)
            if smooth:
                pt.co=v
                pt.handle_left_type=pt.handle_right_type='AUTO'
            else:
                pt.co=(*v,1)
        register(bpy.data.objects.new(PARTS[self.part]+" / "+name,curve),self.part,mat,self.joint)

    def pcb(self,w,h,mat=11,r=1.65):
        self.box(0,0,0,w,h,1.5,mat,.38,"PCB")
        for i in (-1,1):
            for j in (-1,1):
                x,y=i*(w/2-r-1),j*(h/2-r-1)
                self.cyl(x,y,.78,r,.1,33,20,0,"Annulus")
                self.cyl(x,y,.84,r*.66,.09,28,18,0,"Mounting hole")
        for i in (-1,1):
            self.box(0,i*(h/2-.48),.768,w-2,.1,.025,16,0,"Board edge")

    def ic(self,x,y,w,h,pins=4):
        self.box(x,y,1.46,w,h,1.32,28,.14,"IC package")
        self.cyl(x-w*.32,y+h*.3,2.14,.19,.05,21,12,0)
        for i in (-1,1):
            for j in range(pins):
                self.box(x+i*w*.5,y+h*((j+.5)/pins-.5),1.13,1.16,h*.52/pins,.5,5,0,"IC lead")

    def header(self,x,y,n,vertical=True,pitch=2.54):
        self.box(x,y,1.8,2.36 if vertical else n*pitch,n*pitch if vertical else 2.36,2.05,2,.14,"Header")
        for i in range(n):
            offset=(i-(n-1)/2)*pitch
            a,b=(x,y+offset) if vertical else (x+offset,y)
            self.box(a,b,2.1,.62,.62,9.6,33,.05,"Gold contact")
            self.cyl(a,b,-.8,.84,.25,5,10,0,"Solder pad")

    def passive(self,x,y,w=1.8,mat=25):
        self.box(x,y,1.11,w,.88,.65,mat,0,"SMD")
        for s in (-1,1):
            self.box(x+s*w*.44,y,1.12,.31,.9,.69,5,0,"End cap")

    def cap(self,x,y,r,h):
        self.cyl(x,y,1+h*.5,r,h,23,28,.3,"Electrolytic capacitor")
        self.cyl(x,y,1+h,r*.91,.25,5,28,.06,"Vent")
        for a,b in ((1,.04),(.04,1)):
            self.box(x,y,1.14+h,a*r*1.32,b*r,.04,15,0,"Vent cross")
        self.box(x,y-r*.991,1+h*.5,r*.45,.15,h*.88,21,0,"Polarity stripe")

    def terminal(self,x,y,c=12):
        self.box(x,y,5.25,7,10,9,c,.45,"Screw terminal")
        for dy in (-2.4,2.4):
            self.cyl(x,y+dy,9.75,1.94,.18,2,18,0)
            self.cyl(x,y+dy,9.86,1.56,.22,5,18,.04,"Clamp screw")
            self.box(x,y+dy,9.98,2.15,.38,.09,2,0,"Screw slot")
            self.box(x+math.copysign(3.5,x),y+dy,4.8,.15,3.65,3.55,2,.05,"Wire opening")


def control_and_head():
    m=Module(1,(0,20,139),REAR)
    m.pcb(28,53,15,1.12)
    for side in (-1,1):
        m.header(side*12.52,0,19)
        for i in range(19):
            y=(i-9)*2.54
            m.box(side*10.6,y,.79,.62,.24,.07,16,0,"Pin index")
        m.box(side*7.55,-19.9,1.71,4.9,3.7,1.88,5,.15,"Pushbutton")
        m.cyl(side*7.55,-19.9,2.93,1.23,1.15,2)
        m.text(side*7.5,-23.3,.81,"EN" if side<0 else "BOOT",1.38)
    m.box(0,13,1.26,18,25,1,27,.2,"WROOM module")
    for side in (-1,1):
        for i in range(14):
            m.box(side*9.1,1.4+i*1.27,1.24,1.6,.61,.86,33,0,"Castellation")
    m.box(0,10.18,2.77,16.44,17.77,2.18,5,.46,"RF shield")
    m.text(0,13,3.89,"ESPRESSIF",2.07,15)
    m.text(0,9.7,3.89,"ESP32-WROOM",1.66,15)
    m.text(0,5.4,3.89,"CE   FCC",2.35,15)
    m.line([(-7.7,19.6,1.85),(-7.7,24.3,1.85),(-4.6,24.3,1.85),
            (-4.6,21,1.85),(-1.6,21,1.85),(-1.6,24.3,1.85),
            (1.6,24.3,1.85),(1.6,21,1.85),(4.6,21,1.85),(4.6,24.3,1.85),(7.7,24.3,1.85)],.33,13,"Antenna",False)
    m.ic(0,-11.6,5,5,6)
    m.ic(6.7,-6,4.4,5,3)
    for i in range(5):
        m.passive(-7.3,-3.3-i*2.1,2.9)
        m.passive(6.8,-10.8-i*1.4,2.5,2)
    m.box(0,-24.7,2.2,7.8,5.75,2.95,5,.38,"USB socket")
    m.box(0,-27.62,2.2,6.65,.12,1.87,2,.02,"USB opening")
    m.box(-5.8,-15.9,1.17,2.2,1.4,1,31,.15,"Status LED")
    m.text(0,-2,.83,"DEVKIT",1.75)
    for side in (-1,1):
        for y in (-24,24):
            m.cyl(side*9,y,-2.5,1.48,4.6,13,8,.05,"Standoff")

    c=Module(2,(0,-8.4,281),TOP,1)
    c.box(0,0,.96,40.4,26.98,.5,15,.22,"Camera PCB")
    for s in (-1,1):
        c.header(-1,s*11.75,8,False)
        for i in range(7): c.passive(12+s*1.4,-6+1.8*i)
    c.box(-6,0,2.01,13.8,14.7,1.7,5,.26,"MicroSD slot")
    c.box(-13,0,2.04,.21,11,.95,2,0,"Socket opening")
    for k in range(4):
        c.box(-6.9,-4.2+k*2.8,2.9,6.6,1.1,.14,21,.02,"Card spring")
    c.ic(6.6,3.5,4.8,5.3,4)
    c.cyl(17.4,5.7,2.05,2.12,1.78,16,20)
    c.cyl(17.4,5.7,3,1.41,.3,19)
    c.text(5.8,-5.3,1.32,"ESP32-CAM",2.05)
    c.box(0,-10.2,1.85,12,3.25,1.4,16,.1,"FPC connector")
    c.box(0,-11.8,2.15,11.5,.8,1.03,2,0,"FPC latch")
    c.box(0,-17.6,1.92,7.7,11.5,.35,30,.1,"OV2640 flex")
    for j in range(10):
        c.box((j-4.5)*.65,-17.6,2.125,.22,11.2,.08,33,0,"Flex trace")
    c=Module(2,(0,-32,283),FRONT,1)
    c.box(0,0,.1,9,9,1.65,15,.3,"Sensor package")
    for i in range(4): c.cyl(0,0,2+i*.86,4.24,.34,15,40,.08,"Focus thread")
    c.lathe(0,0,[(3,6.16),(2.73,6.52),(2.12,6.74),(1.3,6.82)],28,48,"Objective")
    c.cyl(0,0,6.83,1.21,.08,24,36,0)
    c.cyl(0,0,6.89,.78,.06,28,32,0)
    c.cyl(-.97,1,6.91,.42,.08,29)
    c.cyl(.8,-.54,6.9,.19,.09,29)

    o=Module(3,(0,-27.7,260),FRONT,1)
    for i in (-1,1):
        for j in (-1,1):
            o.cyl(i*33,j*18,1.03,2.1,.52,33)
            o.cyl(i*33,j*18,1.34,1.19,.12,2)
        for k in range(9): o.passive((k-4)*3,i*18.9,2,28)
    o.text(-19,18.2,.88,"SSD1309",2.5)
    o.text(19,18.2,.88,"128 x 64",2.15)
    o.box(0,-18.5,1.2,19,3.5,.62,18,0,"Display flex")
    for i in range(27): o.box((i-13)*.65,-18.4,1.55,.21,3.4,.1,33,0,"Ribbon contact")
    Module(3,(0,-26.95,260),REAR,1).header(0,-17,7,False)

    m=Module(4,(26.5,-32.66,282),FRONT,1)
    m.box(0,0,.14,10.94,9.43,.27,22,.15,"Mic board")
    m.box(0,.07,.99,4.6,3.6,1.46,5,.2,"MEMS package")
    m.cyl(-.68,.1,1.73,.58,.15,13)
    m.cyl(-.68,.1,1.82,.36,.07,2)
    for x in (-4.34,4.34):
        for j in (-2.54,0,2.54):
            m.cyl(x,j,.3,.87,.13,33)
            m.cyl(x,j,.38,.5,.08,2)
    m.text(0,3.32,.31,"INMP441",1.52)
    m.passive(0,-3.2,2.35)

    m=Module(11,(0,-122.9,119),FRONT)
    m.box(0,0,0,45.46,19.94,.32,11,.13,"Blue PCB")
    m.text(0,7.74,.21,"HC-SR04",2.32)
    m.text(0,-7.4,.21,"V T E G",1.78)
    m.header(0,-9.1,4,False)
    m.box(0,1,1.26,7.9,3.7,2.1,5,.65,"Crystal oscillator")
    m.ic(0,-3.4,4.5,2.5,4)
    for x in (-13,13):
        m.lathe(x,0,[(7.6,9.7),(7.75,10.25),(6.53,10.4),(6.28,9.35)],5,44,"Transducer rim")
        m.cyl(x,0,10.48,6.08,.19,28,36,.02,"Acoustic mesh")
        for j in range(-8,9):
            h=math.sqrt(5.95**2-(j*.68)**2)
            for a in (0,1):
                m.box(x+(j*.68 if a else 0),j*.68 if not a else 0,10.6,
                      .13 if a else h*2,h*2 if a else .13,.075,21,0,"Mesh strand")
        for j in (-1,1):
            m.cyl(x*1.545,j*7.63,.27,1.27,.16,33)
            m.cyl(x*1.545,j*7.63,.37,.84,.1,15)


def motors_and_sound():
    # X,Y plane here spans depth and width of each servo. Z follows its spindle.
    for part,x,z,side,joint,horn in ((7,-56,183,-1,0,3),(8,56,183,1,0,2),
                                     (5,0,200.3,0,0,7),(6,18.8,229,1,7,1)):
        basis=Matrix.Rotation(side*pi/2,3,'Y')
        s=Module(part,(x,-3,z),basis,joint)
        s.box(0,5,-14.7,12.1,22.2,23.65,15,.77,"Servo housing")
        for i in (-1,1):
            s.box(i*6.1,5,-14.4,.29,17.4,15.8,23,.08,"Maker plate")
            for j in (-1,1):
                s.cyl(i*4.35,5+j*9.5,.09,.91,.28,5,10,.06,"Case screw")
                s.cyl(i*4.35,5+j*9.5,.26,.55,.08,2,6,0)
            s.cyl(0,5+i*13.55,-6.41,1.44,.17,28)
        s.box(0,5,-24.45,12.3,22.32,.82,2,.22,"Case seam")
        s.box(0,5,-3.32,12.22,22.29,.6,2,.23,"Gearbox seam")
        s.cyl(0,0,2.5,2.56,1.15,13,28,.1,"Brass spline")
        for j in range(16):
            a=2*pi*j/16
            s.cyl(2.55*cos(a),2.55*sin(a),2.69,.184,1.01,33,7,0,"Spline tooth",horn)
        s.cyl(0,0,5.98,1.95,.68,5,16,.13,"Horn screw",horn)
        s.box(0,0,6.34,2.82,.41,.11,2,0,"Horn screw slot",horn)
        s.box(0,5,-29.16,9.6,17.2,.43,23,.13,"Motor label")
        s.box(0,5,-29.44,8.6,3.8,.16,30,0,"Label stripe")
        for sign in (-1,1):
            axis=basis @ Matrix.Rotation(sign*pi/2,3,"Y")
            label=Module(part,s.centre+basis @ Vector((sign*6.28,5,-14.6)),axis,joint)
            label.text(0,2,0,"MG90S",3.91)
            label.box(0,-.65,.05,12.2,.62,.09,1,0,"Stripe")
            label.text(0,-3,0,"MICRO SERVO",1.55)
        # Short strain relief and three coloured leads.
        for k,colour in enumerate((25,14,1)):
            s.line([(k*1.37-1.37,15,-23),(k*1.37-1.37,18,-23),
                    (k*1.37-1.37,20,-26),(k*1.37-1.37,20,-33)],.54,colour)

    s=Module(9,(0,-47.5,148),FRONT)
    s.lathe(0,0,[(25,0),(24.5,.84),(22.3,1.08),(21,.82)],15,64,"Square driver lip")
    s.lathe(0,0,[(21,.94),(20.2,1.69),(19.2,1.94),(18,1.51),(17.2,.85)],4,64,"Suspension")
    s.lathe(0,0,[(17.25,.86),(15,.72),(10,.55),(7,.46)],32,64,"Cone")
    for i in range(4):
        r=10.6+i*1.66
        s.lathe(0,0,[(r,.86),(r+.22,1.13),(r+.51,.89)],15,60,"Cone rib")
    s.lathe(0,0,[(7,.72),(6,1.63),(4.5,2.38),(2.5,2.79),(.14,2.9)],2,56,"Dust cap")
    for x in (-22,22):
        for y in (-22,22):
            s.cyl(x,y,.33,2.26,.7,21,20,.11,"Frame fastener")
            s.cyl(x,y,.7,1.31,.09,28,6,0)
    for x in (-7,7): s.box(x,-20,-14,5.5,5,2,33,.28,"Spade")
    s.cyl(0,0,-23.5,16.9,1.65,21,48,.31,"Driver magnet")
    s.cyl(0,0,-24.41,13.85,.25,2,48,.1,"Driver label")

    a=Module(10,(-34,21,140),REAR)
    a.pcb(21,18,12,1)
    a.ic(0,.5,5.9,9.42,8)
    a.text(.1,.4,2.16,"PAM8403",1.26)
    a.text(0,6.91,.8,"AUDIO",1.8)
    for x in (-6.35,6.35):
        for j in range(5): a.passive(x,4.7-j*2.48,2.5,25 if j%2 else 2)
    for i in (-1,1): a.header(i*9.18,0,4,True,2.52)
    a.header(0,-7.45,3,False)


def power():
    big=Module(12,(0,-57,58))
    small=Module(13,(8,-19,58))
    for m,large,w,h in ((big,True,68,34),(small,False,44,23)):
        m.pcb(w,h,11 if large else 24)
        if large:
            for side in (-1,1): m.terminal(side*30,0)
        else:
            for i in (-1,1):
                for j in (-1,1):
                    m.cyl(i*19.3,j*8.9,.91,2.04,.28,5,18)
                    m.cyl(i*19.3,j*8.9,1.11,.94,.17,2,18)
        cx=-8 if large else -4
        m.box(cx,-h*.31,3.95,9.9,5.2,6.5,26,.41,"Multiturn trimmer")
        m.cyl(cx+2.8,-h*.31,7.47,1.42,.73,33)
        m.box(cx+2.8,-h*.31,7.9,2.25,.42,.22,25,0,"Trim slot")
        m.ic(-10.6 if large else -6.2,3.54,7.9,6.4,5)
        m.cap(-20.6 if large else -15.1,0,4.5 if large else 3.9,11.7)
        m.cap(20.6 if large else 15.1,0,4.5 if large else 3.9,11.7)
        if large:
            m.box(-6.2,10.8,2.4,19,7,3.6,21,.22,"Heatsink")
            for i in range(10): m.box(-14.7+1.9*i,10.8,9.1,.86,7,11.4,5,.16,"Cooling fin")
            m.lathe(7,2,[(8,1),(9,2),(9,8),(8,9),(4.6,9),(4,8),(4,1)],27,36,"Toroid")
            for i in range(25):
                a=i*2*pi/25
                m.line([(7+cos(a)*r,2+sin(a)*r,z) for r,z in
                        ((9.6,1.35),(9.6,8.4),(8.46,9.5),(4.6,9.5),(3.49,8.63),(3.49,1.33))],
                       .55,18 if i%2 else 13,"Copper winding",False)
            m.text(9.27,-12,.83,"SERVO DC-DC",2.44)
        else:
            m.cyl(5,1.2,3.95,5.8,6.4,15,24,.32,"Inductor")
            m.cyl(5,1.2,7.19,5.02,.21,32,24,.07)
            m.text(5,1.2,7.33,"330",2.8)
            m.text(7.2,-8.1,.85,"LM2596",2.47)
        for k in range(4): m.passive(-13 if not large else -18,-8+1.42*k,2)
        for sign in (-1,1):
            m.box(0,sign*(h/2-5),-7.23,w+5,8,3.08,2,.65,"Board rail")
            for i in (-1,1):
                m.cyl(i*(w/2-3),sign*(h/2-3),-3.36,2.58,5.2,15,12,.2,"Board spacer")

    pack=Module(14,(0,44,67.7))
    pack.box(0,0,0,80,54,29.7,23,4.2,"Insulated 3S pack")
    for i in (-1,0,1):
        for side in (-1,1):
            pack.box(side*39.3,i*17.2,0,2.55,16.12,24.7,34,1.2,"Wrapped cell outline")
    for i in (-1,1):
        pack.box(28*i,0,0,8.1,55.2,31.2,2,.94,"Retaining strap")
        pack.box(28*i,-4,15.75,9.5,11,1.92,21,.32,"Strap buckle")
        pack.box(28*i,-4,16.8,8.1,6,.37,4,.13,"Webbing")
    pack.box(0,0,14.86,40,32,.18,16,.076,"Label")
    pack.box(0,12,15.02,39.8,7.7,.15,30,.05,"Label header")
    pack.text(0,11.74,15.14,"ECU   /   POWER",3.6,2)
    pack.text(0,1.8,15.11,"3S",13.6,2)
    pack.text(0,-9,15.09,"LITHIUM PACK",3.77,2)
    pack.box(0,-27.11,0,31,.26,14,16,.1,"Side label")
    Module(14,(0,16.72,67.7),FRONT).text(0,0,.1,"3S",12,2)
    for j in range(4):
        pack.line([(40,j*1.8+6,5),(44,j*1.8+6,8),(41,j*1.8+4,19),
                   (33,j*1.8+4,21)],.58,14 if j==0 else 15,"Balance lead")
    pack.box(31,6.7,21,5.4,9.22,4.41,16,.41,"Balance plug")
    s=Module(16,(-35,-16,62))
    s.box(0,0,0,23,14.8,13,15,1.42,"Fuse holder")
    s.box(0,0,7,16,9,5,14,.93,"Fuse")
    s.text(0,0,9.6,"FUSE",3.6)
    s.box(0,20,2,21,17.3,16.5,2,1.2,"Switch body")
    s.box(0,20,11,15,11,5,14,.94,"Cut-off")
    s.text(0,20,13.59,"I   O",5.7)
    s.box(76,1,0,14,28,9,15,.4,"Distribution block")
    for i in range(4):
        for j in (72.8,79.2):
            s.cyl(j,i*6-8,4.55,2.33,.75,5,18)
            s.box(j,i*6-8,5.01,3,.68,.12,2,0,"Screw slot")
    # Schematic signal conditioning block beside the controller.
    s=Module(16,(31,20,134),REAR)
    s.pcb(18,26,27,1)
    for i in range(6):
        y=-8+i*3.3
        s.box(0,y,1.64,14,.38,.35,5,0,"Lead")
        s.box(0,y,1.71,7.8,2.11,1.98,26 if i<2 else 33,.45,"Resistor")
        for j,col in enumerate((25,15,14,13)):
            s.box(-2.54+j*1.56,y,1.74,.48,2.16,2.06,col,.1,"Resistor band")


def harness():
    m=Module(15,(0,0,0))
    # Illustrative cable paths only. Endpoints are connector groups, not a pinout.
    def bundle(mod,path,colors,axis=0,r=.58,spacing=1.32):
        for j,col in enumerate(colors):
            off=(j-(len(colors)-1)/2)*spacing
            mod.line([tuple(t+(off if k==axis else 0) for k,t in enumerate(p)) for p in path],r,col)
    bundle(m,[(-40,30,73),(-47,22,73),(-45,10,68),(-37,5,68)],(14,2),2,1.26,3)
    bundle(m,[(-36,-19,64),(-45,-31,63),(-43,-53,63),(-33,-57,63)],(14,2),2,1.04,2.5)
    bundle(m,[(-35,-22,63),(-29,-30,68),(-16,-29,67),(-11,-27,59)],(14,2),2,.9,2.1)
    bundle(m,[(33,-57,63),(45,-50,63),(44,-29,66),(41,-23,66)],(14,2),2,1,2.48)
    bundle(m,[(27,-27,59),(35,-37,66),(49,-29,77),(45,-7,95),(44,20,113),
              (44,29,146),(35,28,152),(-26,30,153),(-43,26,141)],(14,2),0,.75,1.66)
    bundle(m,[(-41,26,143),(-46,14,142),(-38,-8,133),(-28,-22,130),(-7,-34,128)],(14,15))
    bundle(m,[(0,-121,110),(1,-112,91),(-5,-100,84),(-6,-78,83),(-15,-40,89),
              (-20,-14,103),(-19,12,121),(-13,25,128)],(19,26,14,2),0,.58,1.43)
    bundle(m,[(40,-10,67),(46,6,81),(39,19,102),(30,26,130),(20,26,147),(13,25,155)],(14,2,19))
    for x in (-1,1):
        bundle(m,[(x*12.6,25,141),(x*24,28,159),(x*28,24,172),(x*23,17,183)],
               (1,14,25),2,.62,1.37)
    bundle(m,[(13,26,150),(7,31,159),(3,24,171),(0,17,175)],(1,14,25))
    bundle(m,[(-12,27,160),(-17,23,177),(-15,15,201),(-12,15,219),(-12,17,229)],(1,14,25))
    bundle(m,[(12,27,135),(21,29,160),(16,21,187),(12,12,213),(6,9,235)],
           (26,20,19,30,14,15),0,.48,1.09)
    n=Module(26,(0,0,0),TOP,1)
    bundle(n,[(6,9,235),(14,4,246),(25,-13,259),(27,-26,281)],(14,15,19,26,20),0,.42,1.03)
    bundle(n,[(4,9,235),(3,-7,246),(0,-20,243)],(30,2,19,26,20,14,16),0,.43,1.11)


def build():
    for idx, rgb in {**{1:'ff600e',2:'16181c',4:'17181b',5:'bcc0c6'},**COLORS}.items():
        m=bpy.data.materials.new("Lab %02d" % idx)
        m.diffuse_color=(*(pow(int(rgb[i:i+2],16)/255.,2.2) for i in (0,2,4)),1)
        m.metallic=.65 if idx in (5,13,18,21,33) else .04
        m.roughness=.32
        MATERIALS[idx]=m
    control_and_head()
    motors_and_sound()
    power()
    harness()
    bpy.context.view_layer.update()
