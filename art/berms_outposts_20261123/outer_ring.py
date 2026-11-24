"""The north dunes survey wreck, fallen goods Tube and mesa roost. All are static salvage scenery."""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector, Matrix
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import author as kit
from author import part,box,bar,lathe,pipe,path,foot,plate,steel,teal,rubber,stone,bone,ivory,oxide,rust,olive,TAU,cos,sin,pi
from exploration import copper,brass,ochre,wood,indigo

glass,cell,ceramic="WS_Glass","RT_SolarCell","RT_Ceramic"
for name,rgb in [(glass,(.052,.085,.092)),(cell,(.068,.12,.19)),(ceramic,(.69,.64,.49))]:
    mat=bpy.data.materials.new(name);mat.diffuse_color=(*rgb,1);kit.mats[name]=mat

def hull(name,sections,mat,collision=False):
    # Rounded rectangular stations, useful for sheet-metal pressed hulls.
    verts=[]
    for z,cy,dx,dy,chamfer in sections:
        corners=[(-dx+chamfer,-dy),(dx-chamfer,-dy),(dx,-dy+chamfer),(dx,dy-chamfer),
                 (dx-chamfer,dy),(-dx+chamfer,dy),(-dx,dy-chamfer),(-dx,-dy+chamfer)]
        verts.extend((x,cy+y,z) for x,y in corners)
    faces=[tuple(reversed(range(8)))]
    for j in range(len(sections)-1):
        faces.extend((j*8+k,j*8+(k+1)%8,(j+1)*8+(k+1)%8,(j+1)*8+k) for k in range(8))
    faces.append(tuple(range(len(verts)-8,len(verts))))
    return part(name,verts,faces,mat,collision=collision)

def crawler():
    hull("Recovery hull",[(-.18,0,1.15,2.49,.28),(.66,0,1.35,2.82,.40),(1.24,.12,1.47,2.62,.32)],ochre,True)
    hull("Front cab",[(1.24,-.81,1.37,1.54,.27),(1.58,-.91,1.34,1.41,.26),(2.67,-.66,1.10,1.02,.20),
         (2.74,-.65,1.12,1.02,.24)],bone,True)
    front=[(-1.02,-2.325,1.66),(1.02,-2.325,1.66),(.84,-1.743,2.58),(-.84,-1.743,2.58)]
    part("Windscreen",front,[(0,1,2,3)],glass)
    for j in range(4):bar("Windscreen seal",front[j],front[(j+1)%4],.067,.06,rubber)
    bar("Windshield centre post",(0,-2.34,1.64),(0,-1.754,2.60),.083,.065,bone)
    # Wipers, a branching fracture and the folded mirrors establish front and scale.
    def windshield(x,z):
        return (x,-2.34+.633*(z-1.66),z)
    for x in [-.58,.53]:
        path("Wiper arm",[windshield(x,1.67),windshield(x-.13,1.87),windshield(x-.31,2.0)],.018,steel,fine=True)
        bar("Wiper blade",windshield(x-.57,1.93),windshield(x-.13,2.05),.025,.030,rubber,fine=True)
    for points in [[(.56,2.32),(.61,2.25),(.59,2.20),(.78,2.02),(.84,1.91)],
                   [(.60,2.24),(.49,2.26),(.34,2.18)],[(.61,2.25),(.77,2.34),(.83,2.49)]]:
        path("Glass fracture",[windshield(x,z) for x,z in points],.007,bone,fine=True)
    for side in [-1,1]:
        path("Mirror arm",[(side*1.29,-1.82,1.94),(side*1.53,-1.87,1.98),(side*1.68,-1.93,2.23)],.034,steel)
        box("Mirror case",(side*1.68,-1.93,2.32),(.22,.092,.27),olive)
        box("Mirror glass",(side*1.68,-1.874,2.32),(.16,.018,.20),glass)
        path("Grab handle",[(side*1.32,-.68,1.52),(side*1.43,-.65,1.49),
             (side*1.43,-.27,1.49),(side*1.32,-.23,1.52)],.026,steel)
        verts=[(side*1.336,-1.92,1.62),(side*1.336,-.04,1.62),(side*1.129,.11,2.55),(side*1.129,-1.42,2.55)]
        part("Side glass",verts,[(0,1,2,3) if side>0 else (3,2,1,0)],glass)
        for k in range(4):bar("Window frame",verts[k],verts[(k+1)%4],.063,.06,rubber)
        for z in [1.39,1.49]:
            bar("Body rub rail",(side*1.365,-2.05,z),(side*1.365,.30,z),.05,.05,teal)
    for x in [-1.45,1.45]:
        for y in [-1.65,-.81,0,.81,1.65]:
            lathe("Bogie wheel",(x-.14,y,.44),(1,0,0),[(0,.34),(.034,.44),(.28,.44),(.315,.34)],rust,20)
            pipe("Pressed wheel hub",(x-.18,y,.44),(x+.19,y,.44),.22,steel,16)
        # One continuous perimeter with rolled idler ends and individual central cleats.
        pts=[]
        for j in range(15):
            a=-pi/2+j*pi/14
            pts.append((1.65+.48*cos(a),.44+.48*sin(a)))
        pts += [(1.65-i*3.30/13,.92-.034*sin(i*pi/13)) for i in range(1,13)]
        for j in range(15):
            a=pi/2+j*pi/14
            pts.append((-1.65+.48*cos(a),.44+.48*sin(a)))
        pts += [(-1.65+i*3.30/13,-.04) for i in range(1,13)]
        for j,(y,z) in enumerate(pts):
            b,c=pts[(j+1)%len(pts)]
            angle=math.atan2(c-z,b-y)
            box("Grouser shoe",(x,(y+b)/2,(z+c)/2),(.57,math.hypot(c-z,b-y)+.013,.083),steel,
                rotation=Matrix.Rotation(angle,3,'X'),collision=j%4==0)
            box("Grouser ridge",(x,(y+b)/2-.043*sin(angle),(z+c)/2+.043*cos(angle)),(.51,.056,.048),rust,
                rotation=Matrix.Rotation(angle,3,'X'),fine=True)
    for y in [.95,1.48,2.02]:
        box("Engine louver",(0,y,1.33),(2.03,.37,.12),teal)
        for j in range(12):
            box("Engine slot",(-.91+j*.166,y,1.398),(.071,.28,.023),rubber,fine=True)
    for x in [-.88,.88]:
        box("Front worklight",(x,-2.51,1.31),(.40,.21,.24),steel)
        box("Ribbed lens",(x,-2.626,1.32),(.315,.023,.145),ceramic)
    lathe("Survey turret",(.13,-.49,2.72),(0,0,1),[(0,.45),(.11,.47),(.17,.28),(.45,.28)],teal,30)
    box("Optical bar",(.13,-.49,3.22),(1.48,.37,.30),bone)
    for x in [-.38,.13,.64]:
        lathe("Lens bezel",(x,-.68,3.22),(0,-1,0),[(0,.116),(.09,.116),(.10,.095)],steel,20)
        pipe("Rangefinder optic",(x,-.782,3.22),(x,-.791,3.22),.083,glass,20)
    for x in [-1.15,1.15]:
        bar("Equipment rail",(x,.55,1.66),(x,2.48,1.66),.062,.068,steel)
        for y in [.62,2.39]:bar("Rail bracket",(x,y,1.27),(x,y,1.67),.071,.067,steel)
    plate("SURVEY   17",0,-2.69,1.23,1.10,.24,teal)
    for x in [-.89,.89]:
        path("Recovery eye",[(x-.11,-2.59,.80),(x-.11,-2.78,.72),(x,-2.84,.70),
             (x+.11,-2.78,.72),(x+.11,-2.59,.80)],.040,rust)
    # Roll into the lee dune. This bakes the grounded attitude into all three exported mesh groups.
    transform=Matrix.Translation((0,0,-.19)) @ Matrix.Rotation(.109,4,'Y') @ Matrix.Rotation(-.078,4,'X')
    bpy.context.view_layer.update()
    for o in kit.kit.objects:o.matrix_world=transform@o.matrix_world

def ring_sector(name,cy,cz,profile,a0,a1,mat,n=32,collision=False):
    vs=[(r*cos(a0+(a1-a0)*i/n),cy+y,cz+r*sin(a0+(a1-a0)*i/n))
        for y,r in profile for i in range(n+1)]
    faces=[];m=len(profile)
    for k in range(m):
        v=(k+1)%m
        faces.extend((k*(n+1)+i,v*(n+1)+i,v*(n+1)+i+1,k*(n+1)+i+1) for i in range(n))
    faces.extend([tuple(k*(n+1) for k in range(m)),tuple(reversed([(k+1)*(n+1)-1 for k in range(m)]))])
    return part(name,vs,faces,mat,collision=collision)

def tube_collar():
    # Concentric bands are a visible cross-section of the split goods conduit.
    z=1.28
    for y in [-.78,.78]:
        ring_sector("Cast clamping flange",y,z,[(-.12,1.43),(-.12,1.99),(-.06,2.05),(.12,2.05),(.15,1.43)],
                    -.51*pi,1.16*pi,oxide,48,True)
    for j in range(11):
        a=(-.50+j*.145)*pi
        ring_sector("Liner ceramic",0,z,[(-.71,1.42),(-.72,1.56),(.72,1.56),(.71,1.42)],
                    a,a+.137*pi,ceramic,7,True)
        if j not in (4,7,8):
            ring_sector("Outer jacket",0,z,[(-.66,1.77),(-.66,1.94),(.66,1.94),(.66,1.77)],
                        a,a+.143*pi,teal if j%3 else bone,6)
    for y in [-.53,-.33,-.13,.08,.27,.47]:
        ring_sector("Induction winding",y,z,[(-.057,1.59),(-.057,1.73),(.057,1.73),(.057,1.59)],
                    -.49*pi,1.15*pi,copper,42)
    for j in range(19):
        a=(-.47+j*.084)*pi
        x=1.85*cos(a);h=z+1.85*sin(a)
        pipe("Clamping stud",(x,-.93,h),(x,-1.0,h),.075,steel,6,fine=True)
    for x in [-1.35,1.35]:
        box("Spalled sleeper",(x,0,-.14),(.85,2.42,1.01),stone,collision=True)
    for x,yy in [(1.93,.44),(1.72,.70),(1.59,.34)]:
        path("Torn supply loom",[(x,yy,1.64),(x+.36,yy+.18,1.49),(x+.76,yy+.16,.71),
             (x+.92,yy+.28,.21),(x+1.37,yy+.33,.08)],.058,rubber)

def capsule():
    # Split shell and raised lid leave the textile-wrapped load visible.
    for y in [-1.32,1.32]:
        box("Transit cradle",(0,y,-.073),(1.62,.38,.72),stone,collision=True)
        for x in [-.66,.66]:bar("Cradle cheek",(x,y,.22),(x*1.18,y,.70),.16,.16,olive)
    for y in [-2.06,2.06]:
        lathe("End shield",(0,y,1.00),(0,1 if y<0 else -1,0),[(0,.67),(.09,.84),(.21,.88),(.28,.76)],teal,32,collision=True)
    ring_sector("Cargo pod belly",0,1.00,[(-1.86,.76),(-1.86,.84),(1.86,.84),(1.86,.76)],
                .91*pi,2.06*pi,bone,24,True)
    for y in [-1.25,.05,1.27]:
        ring_sector("Troughed retaining band",y,1.00,[(-.065,.83),(-.065,.87),(.065,.87),(.065,.83)],
                    .90*pi,2.06*pi,steel,21)
    for j,y in enumerate([-1.11,-.20,.78,1.32]):
        parcel=box("Sealed transit bundle",(0,y,.99),(1.19,.70 if j<3 else .30,.66),indigo if j%2 else wood)
        bevel=parcel.modifiers.new("Rolled bundle corners","BEVEL")
        bevel.width=.095 if j%2 else .032
        bevel.segments=3
        parcel.modifiers.new("Parcel normals","WEIGHTED_NORMAL")
        for sign in [-1,1]:
            bar("Transit corner batten",(sign*.54,y-.31 if j<3 else y-.11,.72),
                (sign*.54,y-.31 if j<3 else y-.11,1.27),.052,.062,brass,fine=True)
        for x in [-.42,.42]:
            box("Freight band",(x,y,1.00),(.068,.72 if j<3 else .32,.69),ochre)
    lid=ring_sector("Unlatched shell door",0,1.0,[(-1.86,.77),(-1.86,.83),(1.86,.83),(1.86,.77)],.08*pi,.88*pi,bone,20)
    pivot=Vector((-.77,0,1.30))
    lid.data.transform(Matrix.Translation(pivot) @ Matrix.Rotation(-1.29,4,'Y') @ Matrix.Translation(-pivot))
    for y in [-1.38,.93]:pipe("Lid hinge",(-.77,y,1.30),(-.77,y+.38,1.30),.095,rust,16)
    plate("GOODS",0,-2.095,.99,.81,.27,steel)

def solar_fan():
    for x,y in [(-1.30,-.81),(1.30,-.81),(0,1.36)]:
        foot(x,y)
        bar("Azimuth tripod",(x,y,.23),(x*.11,y*.11,2.33),.13,.17,teal,collision=True)
        bar("Tripod ground brace",(x,y,.31),(0,0,.30),.086,.091,rust)
    lathe("Tilt motor",(0,0,2.25),(0,0,1),[(0,.35),(.13,.40),(.19,.30),(.44,.29),(.51,.37)],steel,24)
    for j in range(7):
        if j==2:continue
        a=j*TAU/7
        along=Vector((cos(a),sin(a),0));side=Vector((-sin(a),cos(a),0));centre=Vector((0,0,2.78))
        def panel(u,v):
            radius=.31+u*2.13
            h= (-1.25 if j==5 else .74)*u+(.15 if j!=5 else -.19)*sin(u*pi)
            return centre+along*radius+side*(v*(.13+.63*u))+Vector((0,0,h))
        vs=[panel(k/5,v) for k in range(6) for v in [-1,1]]
        faces=[(2*k,2*k+2,2*k+3,2*k+1) for k in range(5)]
        part("Articulated collector back",vs,faces,steel,collision=True)
        part("Collector underside",vs,[tuple(reversed(f)) for f in faces],teal)
        for k in range(5):
            for m in [-1,0]:
                u0,u1=k/5+.012,(k+1)/5-.012;v0,v1=m+.04,m+.96
                vs=[panel(u,v)+Vector((0,0,.028)) for u,v in [(u0,v0),(u1,v0),(u1,v1),(u0,v1)]]
                part("Segmented solar cell",vs,[(0,1,2,3)],cell)
        for v in [-1,1]:
            bar("Collector edge",panel(0,v),panel(1,v),.040,.048,bone)
        bar("Rocker",centre-Vector((0,0,.56)),panel(.58,0)-Vector((0,0,.14)),.10,.105,olive)
    lathe("Collector hub",(0,0,2.71),(0,0,1),[(0,.42),(.17,.45),(.23,.37)],bone)

if __name__=="__main__":
    destination=Path(sys.argv[-1]) if "--" in sys.argv else kit.OUT
    kit.build_collection([("DuneSurveyCrawler",crawler),("SplitTubeCollar",tube_collar),
                          ("GoodsCapsule",capsule),("MesaCollector",solar_fan)],HERE/"OuterRing.blend",destination)
