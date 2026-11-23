"""Blender sources for the caravan, scrapper, relay and southern pump-house approaches."""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import author as kit
from author import (part, pipe, path, lathe, box, bar, label, plate, foot, steel, teal, oxide,
                    bone, ivory, rubber, rust, olive, stone, TAU, sin, cos, pi)

wood, madder, indigo, copper, ochre, brass = ("HY_Wood","WS_ClothMadder","WS_ClothIndigo",
                                             "BZ_Copper","WS_PaintOchre","TR_Brass")
for name,rgb in [(wood,(.33,.23,.13)),(madder,(.45,.14,.09)),(indigo,(.13,.17,.29)),
                 (copper,(.52,.26,.13)),(ochre,(.48,.33,.12)),(brass,(.52,.39,.18))]:
    mat=bpy.data.materials.new(name)
    mat.diffuse_color=(*rgb,1)
    kit.mats[name]=mat

def wheel(x,y,z,radius):
    """A hoop and recessed spoke wheel, open through the hub and rim."""
    n=40
    vv=[]
    for dx,r in [(-.12,radius-.16),(-.14,radius-.052),(-.087,radius),(.087,radius),(.14,radius-.052),(.12,radius-.16)]:
        vv.extend((x+dx,y+r*cos(i*TAU/n),z+r*sin(i*TAU/n)) for i in range(n))
    faces=[]
    for k in range(6):
        for i in range(n):
            j=(i+1)%n;v=(k+1)%6
            faces.append((k*n+i,k*n+j,v*n+j,v*n+i))
    part("Deep wheel rim",vv,faces,rubber,collision=True)
    for k in [-1,1]:
        path("Rolled rim",[(x+k*.123,y+(radius-.10)*cos(i*TAU/32),z+(radius-.10)*sin(i*TAU/32)) for i in range(33)],.035,ochre)
    pipe("Axle bush",(x-.18,y,z),(x+.18,y,z),radius*.21,steel,n=20)
    for j in range(8):
        a=j*TAU/8
        bar("Swept load spoke",(x,y+radius*.14*cos(a-.19),z+radius*.14*sin(a-.19)),
            (x,y+(radius-.12)*cos(a),z+(radius-.12)*sin(a)),.09,.12,wood)

def caravan():
    # Towable goods carriage. The forward left wheel has been removed onto cribbing.
    for x in [-.96,.96]:
        bar("Chassis rail",(x,-2.53,.81),(x,2.49,.81),.19,.25,steel,collision=True)
    for y in [-1.58,1.55]:
        pipe("Axle tube",(-1.31,y,.74),(1.31,y,.74),.10,steel)
        for x in [-1.34,1.34]:
            if x<0 and y<0: continue
            wheel(x,y,.74,.80)
    for j in range(3):
        box("Recovery crib",(-1.12,-1.59,-.17+.22*j),(.72,.66,.22),wood,collision=True)
    for j in range(7):
        box("Deck plank",(-1.08+.36*j,0,.99),(.345,5.11,.16),wood,collision=True)
    for x in [-1.23,1.23]:
        for y in [-2.43,-.89,.89,2.43]:
            bar("Side stake",(x,y,.88),(x*1.05,y,1.85),.075,.105,ochre)
        for h in [1.17,1.45]:
            box("Side plank",(x,0,h),(.09,4.96,.21),teal)
    for y in [-2.2,-.74,.75,2.22]:
        path("Bent canopy bow",[(1.21*cos(i*pi/18),y,1.72+1.37*sin(i*pi/18)) for i in range(19)],.047,brass)
    for course in range(3):
        # A torn flap hangs down at the empty end of the wagon.
        ny,na=8,22
        vs=[]
        for j in range(ny+1):
            t=j/ny;y=-2.22+(course+t)*1.48
            for i in range(na+1):
                a=i*pi/na
                lift=1.75+1.39*sin(a)-.13*sin(t*pi)*(.50+sin(a))
                if course==0 and t<.3 and i>15:
                    lift-=.24*(1-t/.3)*(i-15)/7
                vs.append((1.24*cos(a),y,lift))
        faces=[(j*(na+1)+i,(j+1)*(na+1)+i,(j+1)*(na+1)+i+1,j*(na+1)+i+1)
               for j in range(ny) for i in range(na) if not (course==0 and j<2 and i<5-j)]
        mat=[madder,indigo,madder][course]
        part("Dyed rain sheet",vs,faces,mat,smooth=True)
        part("Dyed sheet underside",vs,[tuple(reversed(f)) for f in faces],mat,smooth=True)
    for sign in [-1,1]:
        bar("Drawbar",(sign*.85,-2.42,.78),(sign*.17,-4.07,.42),.10,.12,ochre,collision=True)
    path("Tow eye",[(.155*cos(j*TAU/24),-4.18+.155*sin(j*TAU/24),.42) for j in range(25)],.040,steel)
    box("Tailgate",(0,2.47,1.29),(2.36,.11,.52),olive)
    for j in range(4):
        box("Laden goods case",(-.58+(j%2)*1.14,.81+(j//2)*.72,1.34),(1.05,.63,.54),wood)
    plate("KARAVEEN",0,-2.58,.96,1.44,.29,steel)

def scale():
    # A goods scale hangs from a portable braced timber frame over a suspended pan.
    for x in [-1.05,1.05]:
        for y in [-.64,.64]:
            bar("Bipod leg",(x,y,-.40),(x*.89,0,2.37),.135,.145,wood,collision=True)
    bar("Crossbeam",(-1.21,0,2.38),(1.21,0,2.38),.17,.22,wood)
    pipe("Indicator housing",(0,.09,1.99),(0,-.10,1.99),.30,ochre,36)
    pipe("Graduated face",(0,-.105,1.99),(0,-.117,1.99),.244,bone,36)
    for j in range(13):
        a=(.12+j/12*.77)*TAU
        pipe("Dial tick",(.204*cos(a),-.126,1.99+.204*sin(a)),(.23*cos(a),-.126,1.99+.23*sin(a)),.009,steel,6,fine=True)
    bar("Indicator needle",(0,-.136,1.99),(.14,-.136,2.11),.018,.023,oxide)
    pipe("Top stud",(0,0,2.23),(0,0,2.41),.047,steel)
    for a in [0,TAU/3,2*TAU/3]:
        pipe("Pan hanger",(0,0,1.75),(.54*cos(a),.54*sin(a),.79),.015,steel)
    lathe("Scale pan",(0,0,.65),(0,0,1),[(0,.22),(.024,.30),(.12,.55),(.14,.56)],brass,36)
    for x,y,w in [(-.65,-.76,.42),(-.29,-.80,.30),(-.51,-1.09,.22)]:
        lathe("Cast weight",(x,y,-.14),(0,0,1),[(0,w*.46),(.32,w*.46),(.35,w*.31)],steel,16,collision=True)
        path("Weight grip",[(x-w*.18,y,.20),(x-w*.18,y,.28),(x+w*.18,y,.28),(x+w*.18,y,.20)],.025,brass)

def turbine():
    # An open stator on a repair gantry. Some copper coils have already been extracted.
    for x in [-2.10,2.10]:
        for y in [-1.02,1.02]:
            foot(x,y)
            bar("A-frame hoist leg",(x,y,.23),(x*.96,0,3.59),.17,.23,ochre,collision=True)
        bar("Foot tie",(x,-1,.32),(x,1,.32),.10,.13,steel)
    for h in [3.51,3.78]:
        box("Hoist flange",(0,0,h),(4.76,.32,.068),rust)
    box("Gantry web",(0,0,3.65),(4.72,.095,.23),ochre)
    box("Trolley",(.42,0,3.43),(.43,.46,.27),olive)
    for i in range(11):
        a=(i%2)*pi/2
        path("Load chain link",[(.42+.053*cos(j*TAU/12)*cos(a),.053*cos(j*TAU/12)*sin(a),3.31-i*.081+.079*sin(j*TAU/12)) for j in range(13)],.014,steel,fine=True)
    for x in [-.71,1.54]:
        bar("Lift sling",(.42,0,2.51),(x,0,1.99),.049,.055,rubber)
    for x in [-.63,1.47]:
        foot(x,0,.20)
        box("Stator support",(x,0,.40),(.37,.76,.44),wood,collision=True)
    # Half-open barrel of stack laminations, its broken-away upper quadrant exposes the winding.
    x,y,z=.42,0,1.24
    for end in [-.91,.91]:
        vv=[];n=36
        for dx,r in [(-.08,.53),(-.08,.85),(.08,.85),(.08,.53)]:
            vv.extend((x+end+dx,y+r*cos(-.1+j/n*TAU*.80),z+r*sin(-.1+j/n*TAU*.80)) for j in range(n+1))
        faces=[(k*(n+1)+j,k*(n+1)+j+1,(k+1)%4*(n+1)+j+1,(k+1)%4*(n+1)+j) for k in range(4) for j in range(n)]
        part("Split casting",vv,faces,teal,collision=True)
    for j in range(11):
        a=.30+j*TAU/14
        yy=y+.65*cos(a);zz=z+.65*sin(a)
        pipe("Stator tooth",(x-.89,yy,zz),(x+.89,yy,zz),.115,steel)
        if j not in (1,4,7):
            turns=[(x-.81+i/100*1.62,yy+.14*cos(i*TAU/8),zz+.14*sin(i*TAU/8)) for i in range(101)]
            path("Exposed copper winding",turns,.037,copper)
    plate("MOTOR WORKS",-.90,-.18,3.57,1.68,.31,steel)

def sorting():
    # Three tilted material bins with different contents seen over the front lip.
    for x in [-1.56,1.56]:
        for y in [-.56,.56]:
            box("Bench trestle",(x,y,.37),(.12,.12,1.34),teal,collision=True)
    box("Sort deck",(0,0,.97),(3.39,1.32,.12),oxide,collision=True)
    for j,(text,mat) in enumerate([("Cu",copper),("Fe",steel),("Al",bone)]):
        x=(j-1)*1.08
        box("Bin rear",(x,.57,1.32),(1.05,.075,.59),olive)
        for dx in [-.50,.50]:
            box("Bin cheeks",(x+dx,0,1.25),(.045,1.16,.45),olive)
        box("Rolled bin lip",(x,-.56,1.16),(1.05,.065,.27),olive)
        label(text,(x,-.598,1.17),.27,ivory)
        for k in range(5):
            u=x-.34+(k%3)*.25;v=-.19+(k//3)*.31
            if j==0:
                path("Loop of copper",[(u+.10*cos(i*TAU/15),v+.11*sin(i*TAU/15),1.08+i*.001) for i in range(35)],.020,copper)
            elif j==1:
                box("Steel offcut",(u,v,1.08),(.16,.27,.095),mat,rotation=Matrix.Rotation(k*.84,3,'Z'))
            else:
                pipe("Aluminium sleeve",(u-.08,v,1.12),(u+.10,v+.073,1.12),.083,mat,n=10)

def dispatch():
    # Covered dead-letter pigeonholes with lipped dividers, tied packets and two empty bays.
    for x in [-1.83,1.83]:
        for y in [-.95,.87]:
            foot(x,y)
            bar("Dispatch pier",(x,y,.21),(x,y,2.83 if y<0 else 2.54),.12,.13,teal,collision=True)
    roof=box("Sheet metal hood",(0,-.08,2.82),(4.13,2.24,.14),ochre,rotation=Matrix.Rotation(-.145,3,'X'))
    box("Cabinet back",(0,.63,1.09),(3.54,.15,2.68),teal,collision=True)
    for j in range(4):
        box("Mail shelf",(0,.26,.95+j*.41),(3.49,.73,.058),wood)
        box("Shelf ticket strip",(0,-.102,.96+j*.41),(3.50,.037,.089),brass)
    for j in range(7):
        box("Pigeonhole divider",(-1.73+j*.577,.26,1.56),(.065,.73,1.26),oxide)
    for j,k in [(0,0),(2,0),(4,0),(5,1),(0,2),(3,2)]:
        x=-1.44+j*.577;z=1.095+k*.41
        box("Tied packet",(x,.17,z),(.41,.39,.19),bone,rotation=Matrix.Rotation(.03*(j-2),3,'Z'))
        box("Packet strap",(x-.06,.17,z),(.044,.41,.20),rust,fine=True)
    plate("DEAD LETTER OFFICE",0,-1.10,2.73,2.87,.32,steel)
    for x in [-1.01,1.01]:
        bar("Sign clip",(x,-1.10,2.76),(x,-1.10,3.0),.05,.05,rust)
    box("Sorting ledge",(0,-.17,.87),(3.55,.76,.11),wood,collision=True)

def semaphore():
    # Counterweighted route arms on a spindly triangulated foot. No working signal is implied.
    for x,y in [(-.93,-.65),(.95,-.65),(0,.97)]:
        foot(x,y)
        bar("Tapered mast",(x,y,.24),(x*.17,y*.17,5.62),.11,.13,olive,collision=True)
    for h in [1.6,2.9,4.19]:
        factor=1-(h-.24)/5.38*.83
        pts=[(-.93*factor,-.65*factor,h),(.95*factor,-.65*factor,h),(0,.97*factor,h)]
        for i,p in enumerate(pts):
            bar("Mast horizontal",p,pts[(i+1)%3],.07,.07,steel)
            q=pts[(i+1)%3];bar("Lattice diagonal",p,(q[0]*.79,q[1]*.79,h+1.16),.055,.06,rust)
    for j,(z,angle,mat) in enumerate([(5.34,.49,oxide),(4.41,2.96,ochre)]):
        p=Vector((0,-.30,z));d=Vector((cos(angle),0,sin(angle)));perp=Vector((-d.z,0,d.x))
        coords=[(-.47,-.12),(.20,-.14),(1.65,-.22),(2.16,-.12),(2.01,0),(2.16,.17),(1.68,.22),(.2,.14),(-.47,.12)]
        vs=[p+d*u+perp*v+Vector((0,y,0)) for y in [-.07,.07] for u,v in coords]
        n=len(coords)
        faces=[tuple(range(n)),tuple(reversed(range(n,2*n)))]+[(i,n+i,n+(i+1)%n,(i+1)%n) for i in range(n)]
        part("Route semaphore blade",vs,faces,mat)
        pipe("Arm swivel",(0,-.48,z),(0,.18,z),.145,steel,n=20)
        for u in [1.35,1.58]:
            a=p+d*u-perp*.19;b=p+d*u+perp*.19
            bar("Enamel signal bar",a+Vector((0,-.08,0)),b+Vector((0,-.08,0)),.094,.026,ivory)
        tip=p-d*.36
        path("Counterweight cable",[tip,(-.39,-.25,z-.25),(-.42,-.28,z-1.01)],.025,rubber)
        lathe("Signal weight",(-.42,-.28,z-1.44),(0,0,1),[(0,.13),(.40,.13),(.44,.09)],steel)
    plate("POST",0,-.54,2.84,.92,.33,teal)

def valve(x,y,z,angle=0):
    # Butterfly gearbox and three-spoke wheel face the walkway.
    box("Gearbox",(x,y+.25,z),(.31,.41,.29),teal,collision=True)
    pipe("Valve spindle",(x,y+.22,z),(x,y-.17,z),.057,brass)
    path("Cast handwheel",[(x+.34*cos(i*TAU/28),y-.17,z+.34*sin(i*TAU/28)) for i in range(29)],.039,oxide)
    for j in range(3):
        a=angle+j*TAU/3
        pipe("Wheel spoke",(x,y-.17,z),(x+.33*cos(a),y-.17,z+.33*sin(a)),.026,oxide)

def manifold():
    # A bypass around the broken south-wash pump. Relief loop and shut-offs sit over a cast sill.
    for x in [-1.83,0,1.83]:
        box("Frosted concrete sill",(x,0,-.17),(.63,1.12,1.16),stone,collision=True)
        box("Pipe shoe",(x,0,.54),(.30,.65,.33),steel)
    pipe("Delivery main",(-2.43,0,.89),(2.43,0,.89),.287,teal,32,collision=True)
    for x in [-2.31,-1.29,0,1.34,2.30]:
        pipe("Flange",(x-.049,0,.89),(x+.049,0,.89),.356,rust,32)
        for j in range(8):
            a=j*TAU/8;yy=.316*cos(a);zz=.89+.316*sin(a)
            pipe("Flange stud",(x-.067,yy,zz),(x+.062,yy,zz),.030,steel,6,fine=True)
    path("Bypass loop",[(-1.42,0,.92),(-1.42,0,1.95),(-1.35,0,2.12),(-1.20,0,2.19),
                        (1.18,0,2.19),(1.35,0,2.13),(1.42,0,1.96),(1.42,0,.92)],.122,bone)
    for x in [-1.42,1.42]: valve(x,-.30,1.52,x)
    pipe("Capillary stem",(0,-.12,1.10),(0,-.12,1.58),.037,copper)
    pipe("Pressure dial",(0,-.07,1.72),(0,-.21,1.72),.21,steel,32)
    pipe("Dial enamel",(0,-.212,1.72),(0,-.219,1.72),.18,bone,32)
    bar("Pressure pointer",(0,-.225,1.72),(-.08,-.225,1.83),.014,.020,oxide)
    path("Fractured tail",[(2.41,0,.89),(2.75,0,.85),(2.96,.08,.75),(3.29,.18,.46),(3.60,.24,.42)],.284,oxide)
    plate("BYPASS",0,-.35,.80,.86,.22,steel)

def gauge():
    # A dry staff gauge set into the mouth of a silted concrete race. The markings are physically spaced in metres.
    for x in [-.89,.89]:
        box("Flume wall",(x,0,.12),(.22,3.27,1.24),stone,collision=True)
        box("Coping rail",(x,0,.78),(.27,3.33,.12),oxide)
    box("Silt trap sill",(0,1.45,.03),(1.68,.31,.89),stone,collision=True)
    for j in range(8):
        bar("Trash screen bar",(-.68+j*.194,.44,.10),(-.68+j*.194,1.54,.80),.055,.049,steel)
    for z,y in [(.28,.72),(.58,1.22)]:
        bar("Screen strap",(-.76,y,z),(.76,y,z),.068,.063,rust)
    box("Staff gauge back",(-1.02,.56,1.11),(.37,.17,3.03),teal,collision=True)
    box("Gauge face",(-1.02,.46,1.34),(.24,.045,2.53),bone)
    for j in range(25):
        w=.18 if j%5==0 else .078
        box("Gauge graduation",(-1.11+w/2,.429,.15+j*.10),(w,.010,.022),oxide,fine=True)
    for h in [1,2]:
        label(str(h),(-.984,.426,.21+h),.082,steel)
    plate("SOUTH WASH",-.12,1.37,.52,.98,.20,olive)

if __name__=="__main__":
    destination=Path(sys.argv[-1]) if "--" in sys.argv else kit.OUT
    kit.build_collection([("KaraveenCarriage",caravan),("GoodsScale",scale),
                          ("StatorHoist",turbine),("ScrapSort",sorting),
                          ("DeadLetterOffice",dispatch),("PostSemaphore",semaphore),
                          ("PumpBypass",manifold),("FlumeGauge",gauge)],HERE/"FieldSites.blend",destination)
