"""Generate the P13 external Uno bench carrier and a 1:1 paper template, in mm.
Run with Python, NumPy and SciPy. Origin is the plate center, USB on the left.
"""
from collections import Counter
from pathlib import Path
import struct
import numpy as np
from scipy.spatial import Delaunay

OUT = Path(__file__).resolve().parent
# Arduino A000066, UNO-TH_Rev3e.brd, plain/hole. Coordinates relative to PCB center.
UNO = [(x-34.29, y-26.67) for x,y in ((66.04,35.56),(66.04,7.62),(15.24,50.8),(13.97,2.54))]
CLAMP = [(x,y) for x in (-15,15) for y in (-7,7)]
BAR = [(0,-7),(0,7)]


def ring(x,y,r,n=40):
    t = np.arange(n) * (2*np.pi/n)
    return np.c_[x+r*np.cos(t), y+r*np.sin(t)]


def rect(w,h,r):
    return np.vstack([ring(x*(w/2-r), y*(h/2-r), r, 40)[j*10:j*10+11] if j<3
                      else ring(x*(w/2-r), y*(h/2-r), r, 40)[list(range(30,40))+[0]]
                      for j,(x,y) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1)))])


def mesh(name, outside, holes, thickness):
    # Each closed ring is CCW. Small chamfers on the back receive flat screw heads.
    faces = []
    def cap(rings,z):
        points = np.vstack(rings)
        for tri in Delaunay(points).simplices:
            a,b,c = points[tri]
            p = (a+b+c)/3
            if any(np.all((np.roll(q,-1,0)-q)[:,0]*(p-q)[:,1] -
                          (np.roll(q,-1,0)-q)[:,1]*(p-q)[:,0] >= -1e-8) for q in rings[1:]):
                continue
            vertices = np.c_[points[tri], [z]*3]
            faces.append(vertices if z else vertices[::-1])
    def wall(start, end, a, b, inner):
        bottom,top = (np.c_[p,np.full(len(p),z)] for p,z in [(start,a),(end,b)])
        for i in range(len(start)):
            for f in ([bottom[i-1],bottom[i],top[i]],[top[i],top[i-1],bottom[i-1]]):
                faces.append(f[::-1] if inner else f)
    wall(outside,outside,0,thickness,False)
    bottom, top = [outside], [outside]
    for x,y,r,extra in holes:
        entry, bore = ring(x,y,r+extra), ring(x,y,r)
        bottom.append(entry)
        top.append(bore)
        if extra:
            wall(entry,bore,0,extra,True)
        wall(bore,bore,extra,thickness,True)
    cap(bottom,0)
    cap(top,thickness)
    shape = np.array(faces).round(5).astype('<f4')
    v = shape.astype(float)
    edges = Counter((tuple(a),tuple(b)) for f in shape for a,b in zip(f,np.roll(f,-1,0)))
    assert all(n==1 and edges[b,a]==1 for (a,b),n in edges.items())
    normal = np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0])
    area = np.linalg.norm(normal, axis=1)
    assert area.min()>1e-7
    volume = (normal*v[:,0]).sum()/6
    assert volume > 0
    print(name,len(shape),"triangles, closed,",round(volume/1000,2),"cm3")
    records = np.zeros(len(shape), dtype=[("normal","<f4",3),("points","<f4",(3,3)),("attribute","<u2")])
    records["normal"] = normal / area[:,None]
    records["points"] = shape
    (OUT/name).write_bytes(struct.pack("<80sI",b"RD6 carrier in mm",len(shape))+records.tobytes())


def template():
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297">',
           '<rect width="210" height="297" fill="white"/>',
           '<g font-family="Arial,sans-serif" fill="#123047">']
    def label(x,y,t,size=3.5,bold=False):
        svg.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{700 if bold else 400}">{t}</text>')
    def box(x,y,w,h,r,color,style=""):
        svg.append(f'<rect x="{x-w/2}" y="{y-h/2}" width="{w}" height="{h}" rx="{r}" fill="none" stroke="{color}" stroke-width=".3" {style}/>')
    def holes(cx,cy,points,r,color):
        for a,b in points:
            x,y = cx+a,cy-b
            svg.append(f'<g stroke="{color}" stroke-width=".25" fill="none"><circle cx="{x}" cy="{y}" r="{r}"/><path d="M{x-2.3} {y}h4.6M{x} {y-2.3}v4.6"/></g>')
    label(16,18,"RD6    /    FACE MOUNT                                    FIT CHECK    01",3.8,True)
    label(16,33,"Uno R3 + 2.4 in TFT",8,True)
    label(16,42,"Print A4 at 100% scale. Check the 50 mm line below before comparing parts.")
    label(16,57,"01    FRONT PLATE",4,True)
    label(16,64,"View from the screen side with the Uno USB socket to the left.")
    box(105,104,76,58,4,"#172839")
    for y,r in ((104,10),(86,5),(122,5)):
        svg.append(f'<circle cx="105" cy="{y}" r="{r}" fill="none" stroke="#738596" stroke-width=".25"/>')
    box(105,104,68.58,53.34,0,"#118279",'stroke-dasharray="2 1"')
    holes(105,104,UNO,1.6,"#118279")
    holes(105,104,CLAMP,1.75,"#bf511d")
    label(23,103,"USB side  →",3.5,True)
    label(150,92,"Green",3.4,True)
    label(150,98,"Uno holes")
    label(150,112,"Orange",3.4,True)
    label(150,118,"Clamp screws")
    label(16,147,"02    TWO BACKING STRIPS",4,True)
    label(16,154,"Center both strips behind P13. The bolts must pass freely through the old window.")
    for x in (90,120):
        box(x,190,11,50.8,2,"#172839")
        holes(x,190,BAR,1.75,"#bf511d")
    label(16,182,"Strip length 50.8 mm")
    label(16,189,"Width 11 mm")
    label(140,182,"30 mm between strips")
    label(140,189,"measured at centers")
    label(140,196,"14 mm hole pitch")
    label(16,232,"03    DRY FIT ONLY",4,True)
    label(16,240,"Check all four Uno mounting holes and the shield clearance over the USB socket.")
    label(16,247,"Keep power disconnected. Leave room for the cable and verify rear clearance.")
    label(16,254,"Do not drill the mask. Use the empty OLED opening for the four clamp bolts.")
    svg.append('<path d="M16 267v6M16 270h50M66 267v6" fill="none" stroke="#172839" stroke-width=".4"/>')
    label(71,271,"50 mm",3.5,True)
    label(16,286,"Prototype   /   Dimensions in mm   /   Confirm fit before printing the carrier.",3.1)
    (OUT/"fit-check.svg").write_text("\n".join(svg+["</g></svg>"]), encoding="utf-8")


if __name__ == "__main__":
    # 3 mm plate. A 1.45 mm deep 90 degree recess opens onto the mask side.
    mesh("front-carrier.stl",rect(76,58,4),
         [(x,y,1.6,1.45) for x,y in UNO]+[(x,y,1.75,0) for x,y in CLAMP]+
         [(0,0,10,0),(0,18,5,0),(0,-18,5,0)],3)
    mesh("backing-strip.stl",rect(11,50.8,2),[(x,y,1.75,0) for x,y in BAR],3)
    template()
