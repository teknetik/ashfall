"""Ruins of materials handling, a mess at the Fans camp, and the wind-cut south ridge."""
import math
import sys
from pathlib import Path

from mathutils import Vector
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import author as kit
from author import part, box, bar, lathe, pipe, path, foot, plate, steel, teal, rubber, stone, bone, ivory, oxide, rust, olive, rock, TAU, cos, sin, pi
from exploration import wood, copper, ochre, brass


def conveyor():
    # The carrying run ascends from the sand to the surviving head pulley. The return hangs loose.
    def deck(x):
        return 1.80 + .253 * x
    for x in [-3.75, .25, 4.18]:
        for y in [-.90, .90]:
            foot(x, y, .11)
            bar("Trestle column", (x,y,.11), (x,y,deck(x)), .17,.16,rust,collision=True)
        bar("Trestle cross head", (x,-1.05,deck(x)), (x,1.05,deck(x)), .18,.21)
        if x>0:
            bar("Cross brace", (x,-.88,.22), (x,.88,deck(x)-.10), .09,.085,oxide)
    for y in [-.92,.92]:
        for off in [0,.63]:
            bar("Longitudinal angle", (-4.55,y,deck(-4.55)+off), (4.55,y,deck(4.55)+off), .13,.13,rust,collision=True)
        for j in range(9):
            a,b=-4.5+j,-3.5+j
            bar("Lattice diagonal", (a,y,deck(a)+.63*(j%2)),(b,y,deck(b)+.63*((j+1)%2)),.082,.077,steel)
    for i in range(12):
        x=-4.4+.8*i
        z=deck(x)+.65
        pipe("Roller shaft",(x,-.93,z),(x,.93,z),.066,steel)
        pipe("Idler drum",(x,-.77,z),(x,.77,z),.19 if i in (0,11) else .109,rubber,24)
        for y in [-.90,.90]:
            box("Pressed bearing block",(x,y,z),(.26,.13,.24),teal,fine=True)
    def carrying_run(x):
        return deck(x)+.77
    def belt(name,points,width=.70):
        verts=[]
        for x,z,twist in points:
            verts.extend([(x,-width,z+.05+twist),(x,0,z),(x,width,z+.06-twist)])
        faces=[(i*3+j,(i+1)*3+j,(i+1)*3+j+1,i*3+j+1) for i in range(len(points)-1) for j in [0,1]]
        # Close the two runs at their edges; the torn end exposes a dark cross-section.
        n=len(verts)
        verts += [(x,y,z-.031) for x,y,z in verts]
        underside=[tuple(v+n for v in reversed(face)) for face in faces]
        edge=[0,1,2]+list(range(5,n,3))+[n-2,n-3]+list(range(n-6,0,-3))
        seam=[(a,a+n,b+n,b) for a,b in zip(edge,edge[1:]+edge[:1])]
        part(name,verts,faces+underside+seam,rubber)
    belt("Cupped carrying belt",[(x,carrying_run(x)-.032*sin(pi*i/3)**2,0) for i in range(34) for x in [-4.41+i*8.81/33]])
    belt("Torn return hanging from head",[(4.40,3.49,0),(4.56,3.40,0),(4.64,3.25,0),(4.51,3.13,0),
          (3.68,2.80,.05),(2.79,2.29,.16),(2.22,1.63,.27),(2.02,.89,.20),(1.93,.33,.27)])
    for j in range(8):
        x=1.93+(j%3)*.035;y=-.66+j*.177;z=.32-y*.35
        bar("Frayed belt carcass",(x,y,z),(x-.08,y-.04,.05+(j%3)*.045),.04,.024,rubber,fine=True)
    for x in [1.34,2.55,3.87,4.42]:
        bar("Walkway stanchion",(x,1.27,deck(x)+.41),(x,1.27,deck(x)+1.31),.046,.050,oxide)
    path("Buckled handrail",[(1.19,1.30,3.29),(1.47,1.27,3.47),(2.55,1.27,3.76),(3.87,1.27,4.09),(4.48,1.27,4.24)],.031,oxide)
    for j in range(22):
        x=1.25+j*.155
        box("Service walkway tread",(x,1.09,deck(x)+.45),(.126,.44,.044),steel)
    plate("LINE 4",3.38,-.997,deck(3.38)+.32,1.10,.37,teal)


def hopper():
    # A folded four-plate hopper with an open mouth and a stuck sliding discharge gate.
    rings=[(.85,.43,.34),(1.15,.43,.34),(2.22,1.45,1.11),(2.72,1.45,1.11)]
    for side in range(4):
        v=[]
        for z,a,b in rings:
            q=[(-a,-b),(a,-b),(a,b),(-a,b)]
            for k in [side,(side+1)%4]:
                v.append((*q[k],z+(0.075 if side==1 and k==2 else 0)))
        faces=[(j,j+1,j+3,j+2) for j in [0,2,4]]
        outer=list(v)
        v += [(x*.981,y*.981,z) for x,y,z in outer]
        inner=[tuple(k+8 for k in reversed(f)) for f in faces]
        edge=[0,1,3,5,7,6,4,2]
        rim=[(a,a+8,b+8,b) for a,b in zip(edge,edge[1:]+edge[:1])]
        part("Welded hopper cheek",v,faces+inner+rim,oxide if side in (1,2) else ochre,collision=True)
        a,b=outer[-2],outer[-1]
        bar("Rolled mouth lip",a,b,.077,.088,rust)
        for j in [2,4]:
            bar("Cheek weld",v[j],v[j+2],.047,.038,steel,fine=True)
    for x in [-1.31,1.31]:
        for y in [-.96,.96]:
            foot(x,y,.10)
            bar("Angle leg",(x,y,.10),(x,y,2.32),.12,.12,steel,collision=True)
        bar("Cross rail",(x,-.98,.78),(x,.98,.78),.07,.09,teal)
    box("Choked throat",(0,0,.89),(.81,.62,.05),rubber)
    box("Slide gate",(.26,0,.82),(1.30,.80,.055),steel)
    path("Gate pull",[(.87,-.23,.82),(1.04,-.22,.83),(1.05,.22,.83),(.87,.23,.82)],.036,rust)
    plate("H  04",0,-1.157,2.48,.47,.22,steel)
    for i in range(25):
        a=i*2.4;r=.16*math.sqrt(i);x=.12+r*cos(a);y=.21+r*sin(a)
        h=.20*(1.13-r)+.036*sin(i*2.46);w=.13+.035*cos(i)
        verts=[(x+w*cos(t),y+w*.77*sin(t),-.05) for t in [a+j*TAU/6 for j in range(6)]]
        verts += [(x+.67*w*cos(t),y+.59*w*sin(t),h+.03*sin(t+i)) for t in [a+j*TAU/6 for j in range(6)]]
        verts.append((x-.033,y+.021,h+.039))
        sides=[(j,(j+1)%6,(j+1)%6+6,j+6) for j in range(6)]
        part("Spilled aggregate",verts,sides+[(6+j,6+(j+1)%6,12) for j in range(6)],rock,fine=i>13)


def arch():
    # Unequal piers, a heavy abutment and a slanted, undercut window carved through one bed.
    rings=[(-5.2,.1,-1.05,1.65,1.83),(-5.1,.03,.41,2.09,1.53),(-4.62,.11,1.92,1.53,1.28),
           (-3.85,.25,3.14,1.18,1.02),(-2.74,.39,3.92,1.01,.87),(-1.44,.34,4.37,.96,.82),
           (.04,.47,4.43,.89,.69),(1.50,.51,4.15,1.03,.64),(2.86,.29,3.77,1.15,.82),
           (3.87,.01,3.08,1.51,1.19),(4.45,-.16,2.14,1.74,1.36),(4.83,-.25,.76,2.08,1.52),
           (5.28,-.41,-1.03,2.19,1.88)]
    n=22;verts=[]
    for i,(x,y,z,depth,half) in enumerate(rings):
        prev=rings[max(0,i-1)];nxt=rings[min(i+1,len(rings)-1)]
        normal=Vector((prev[2]-nxt[2],0,nxt[0]-prev[0])).normalized()
        for j in range(n):
            t=TAU*j/n;c=cos(t);s=sin(t)
            bed=1+.13*sin(3*t+.51*i)+.085*cos(7*t+.29*i)+.037*sin(5*t-i)
            verts.append(Vector((x,y,z))+Vector((0,1,0))*depth*math.copysign(abs(c)**.78,c)*bed+
                         normal*half*math.copysign(abs(s)**.72,s)*bed)
    # Winding points outwards at the crown (+Y face).
    faces=[]
    for i in range(len(rings)-1):
        for j in range(n):
            a=i*n+j;b=i*n+(j+1)%n
            faces.extend([(a,b,a+n),(b,b+n,a+n)])
    part("Wind window",verts,faces,rock,collision=True)
    # Differential erosion exposes flatter shelves on the thicker east abutment.
    for x,y,z,l,w,h,tilt in [(4.92,.15,2.60,3.75,2.91,.76,-.08),
                               (4.03,.20,3.12,4.13,2.75,.73,-.13),
                               (-4.94,.20,1.22,3.70,3.04,.60,.11)]:
        kit.windstone(x,y,l,w,h,tilt,x*.64)
        obj=list(kit.kit.objects)[-1]
        obj.location.z=z+.40
    for x,y,l,w,h,b,s in [(-5.65,.3,4.4,3.0,2.0,.22,2),(5.35,-.25,5.3,3.8,1.87,-.28,1.1),
                           (-4.83,-1.9,2.84,1.83,.85,.23,4.3),(4.16,1.86,3.61,2.0,.76,.10,5.24),
                           (.56,-.20,1.13,.77,.33,-.43,3.2)]:
        kit.windstone(x,y,l,w,h,b,s)


def relay_cooler():
    # Ceramic bushings and a parted bank of radiators on an oil-filled transformer.
    for x in [-1.2,1.2]:
        for y in [-.68,.68]:
            foot(x,y,.16)
        bar("Transformer skid",(x,-.88,.24),(x,.88,.24),.22,.19)
    box("Oil tank",(0,0,1.20),(2.81,1.19,1.85),teal,collision=True)
    box("Tank lid",(0,0,2.16),(2.91,1.28,.15),steel)
    for x in [-.88,0,.88]:
        lathe("Bushing insulator",(x,0,2.22),(0,0,1),[(0,.23),(.08,.23),(.10,.13)]+
              [(h,r) for j in range(5) for h,r in [(.13+j*.112,.126),(.145+j*.112,.223),(.19+j*.112,.137)]]+
              [(.72,.109),(.77,.089)],ivory,22)
        pipe("Copper terminal",(x,0,2.97),(x,0,3.14),.056,copper)
    for side in [-1,1]:
        y=side*.78
        for z in [.63,1.85]:
            pipe("Oil header",(-1.23,y,z),(1.23,y,z),.085,steel)
            for x in [-1.17,1.17]:
                pipe("Manifold throat",(x,side*.54,z),(x,y,z),.096,teal)
        for j in range(15):
            if side<0 and j in (3,4,5): continue
            x=-1.12+j*.16
            verts=[(x-.025,y,.59),(x-.025,y+side*.34,.76),(x-.025,y+side*.34,1.71),(x-.025,y,1.88),
                   (x+.025,y,.59),(x+.025,y+side*.34,.76),(x+.025,y+side*.34,1.71),(x+.025,y,1.88)]
            faces=[(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)]
            if side<0:faces=[tuple(reversed(f)) for f in faces]
            part("Pressed radiator fin",verts,faces,olive)
    plate("RELAY   /   OIL",.2,-1.16,1.36,.86,.21,steel)


def galley():
    # A sawn open pressure vessel is the canopy. Its thick flanged ring is still visible at the west end.
    axis_y=0; axis_z=1.06
    def shell_point(x,angle,r):
        return (x,axis_y+r*cos(angle),axis_z+r*sin(angle))
    def sheet(name,a,b,x0,x1,r,thickness,mat):
        n=max(3,math.ceil(abs(b-a)/.14))
        vs=[shell_point(x,a+(b-a)*j/n,r+d) for j in range(n+1) for x,d in [(x0,0),(x1,0),(x1,thickness),(x0,thickness)]]
        faces=[(3,2,1,0)]
        faces.extend((j*4+k,j*4+(k+1)%4,(j+1)*4+(k+1)%4,(j+1)*4+k) for j in range(n) for k in range(4))
        faces.append(tuple(range(len(vs)-4,len(vs))))
        part(name,vs,faces,mat,collision=True)
    for i,(lo,hi) in enumerate([(-3.19,-1.35),(-1.34,.14),(.15,1.67),(1.68,3.06)]):
        sheet("Rolled shell plate",-.90,2.57 if i!=1 else 2.37,lo,hi,1.64,.055,bone if i%2==0 else teal)
        sheet("Circumferential seam",-.90,2.54,lo-.022,lo+.026,1.691,.039,rust)
    sheet("Pressure flange",-.93,2.63,-3.33,-3.18,1.49,.30,steel)
    for i in range(16):
        a=-.83+i*.215
        p=shell_point(-3.344,a,1.71)
        pipe("Flange studs",p,(p[0]-.049,p[1],p[2]),.035,rust,6,fine=True)
    for x in [-2.93,2.75]:
        for y in [-1.35,1.15]:
            foot(x,y,.13)
        bar("Front rack post",(x,-1.35,.16),(x,-1.35,1.96),.109,.111,steel,collision=True)
        bar("Shell saddle",(x,-1.49,.26),(x,1.51,.26),.19,.18,oxide)
    for x in [-2.18,.30,2.13]:
        for y in [-.46,.63]:
            bar("Galley table leg",(x,y,-.22),(x,y,.94),.087,.091,steel)
    box("Cooktop",(-1.42,.06,1.01),(2.09,1.16,.17),steel,collision=True)
    for i in range(6):
        box("Counter plank",(1.17,-.46+i*.20,.96),(2.52,.184,.144),wood,collision=True)
    for x,y,r in [(-1.74,.12,.33),(-.95,.03,.237)]:
        lathe("Cooking pot",(x,y,1.099),(0,0,1),[(0,r*.65),(.10,r*.92),(.32,r),(.38,r),(.39,r*.91),(.14,r*.81)],steel,28)
        lathe("Fitted lid",(x,y,1.47),(0,0,1),[(0,r*1.02),(.034,r),(.096,.047)],bone,28)
        path("Folded lid bail",[(x-.09,y,1.54),(x-.09,y,1.62),(x+.09,y,1.62),(x+.09,y,1.54)],.015,rubber,fine=True)
        for side in [-1,1]:
            path("Pan ear",[(x+side*r*.95,y-.07,1.38),(x+side*(r+.09),y-.07,1.39),
                 (x+side*(r+.09),y+.07,1.39),(x+side*r*.95,y+.07,1.38)],.019,steel,fine=True)
    path("Range flue",[(-2.30,.53,.79),(-2.47,.67,1.12),(-2.47,.68,2.17),(-2.47,.68,2.79),(-2.47,.68,3.28)],.114,oxide)
    lathe("Flue cowl",(-2.47,.68,3.21),(0,0,1),[(0,.14),(.04,.23),(.17,.05)],steel,24)
    # Cups and a worn chopping board on the serving edge remain legible at standing height.
    box("End-grain chopping block",(.84,-.20,1.084),(.70,.39,.085),wood)
    for x in [1.62,1.88]:
        lathe("Mess cup",(x,-.29,1.04),(0,0,1),[(0,.078),(.027,.10),(.17,.103),(.18,.098),(.175,.083),(.031,.075)],bone,20)
    for x in [-1.32,.18,1.72]:
        for j in range(7):
            a=-.7+j*.51
            p=shell_point(x,a,1.707)
            q=shell_point(x,a,1.755)
            pipe("Shell rivet",p,q,.030,steel,8,fine=True)
    plate("MESS",2.73,-1.41,1.64,.77,.31,olive)


def enamelware():
    for x in [-.92,.92]:
        for y in [-.40,.40]:
            bar("Trestle foot",(x,y,-.27),(x*.92,y*.90,1.48),.091,.09,wood,collision=True)
    for z in [.47,1.03,1.48]:
        for i in range(4):
            box("Draining slat",(0,-.32+i*.214,z),(2.08,.174,.074),wood,collision=True)
    for x in [-.75,-.53,-.31,-.09,.13]:
        platebase=(x,0,1.75)
        lathe("Stacked enamel plate",platebase,(.93,0,.36),[(0,.069),(.012,.16),(.046,.251),(.063,.267),(.077,.258),(.037,.13)],bone,30)
        bar("Plate peg",(x-.06,-.22,1.52),(x-.13,-.20,1.76),.027,.031,rust,fine=True)
    for x,y,z in [(.52,-.16,1.53),(.74,.16,1.53),(-.53,-.12,1.073),(-.22,.16,1.073),(.29,-.05,1.073)]:
        r=.103
        lathe("Enamel mug",(x,y,z),(0,0,1),[(0,.076),(.026,.094),(.165,r),(.177,r*.96),(.170,r*.88),(.028,r*.79)],teal,24)
        path("Mug handle",[(x+r*.9,y,z+.14),(x+.157,y,z+.147),(x+.169,y,z+.111),
             (x+.158,y,z+.065),(x+.095,y,z+.055)],.013,bone)
    box("Rimmed service tray",(.46,0,.52),(.64,.51,.055),steel)
    for y in [-.24,.24]: box("Tray folded edge",(.46,y,.56),(.65,.032,.064),steel)
    for x in [.145,.775]: box("Tray folded end",(x,0,.56),(.032,.50,.064),steel)


if __name__=="__main__":
    destination=Path(sys.argv[-1]) if "--" in sys.argv else kit.OUT
    kit.build_collection([("ReaperConveyor",conveyor),("TransferHopper",hopper),("WindWindow",arch),
                          ("RelayOilCooler",relay_cooler),("FansCampGalley",galley),("EnamelRack",enamelware)],
                         HERE/"Reclamation.blend",destination)
