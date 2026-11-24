"""The rail weighbridge, chamfered weigh house and office equipment at Northgate."""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector,Matrix

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import author as kit
from author import bar,box,ivory,label,lathe,part,path,pipe,rubber,rust,steel,teal
from exploration import brass,ochre,wood
from sorting_yards import rail

concrete,roof,paint,glass="DP_Concrete","WS_Corrugated","WG_BonePaint","WS_ClearGlass"
for name,rgb in [(concrete,(.47,.44,.36)),(roof,(.36,.40,.38)),(glass,(.64,.71,.66))]:
    kit.mats[name]=bpy.data.materials.new(name)
    kit.mats[name].diffuse_color=(*rgb,1)


def deck():
    # The east run-in rises out of the original wagon rails. A small gap isolates the live platform.
    for x,w in [(-3.70,1.58),(3.20,1.69)]:
        box("Approach foundation",(x,0,-.236),(w,2.23,.52),concrete,collision=True)
    box("Pit",(0,0,-.193),(4.93,2.41,.54),concrete,collision=True)
    box("Shadow in the deck joint",(0,0,.078),(4.79,2.30,.028),rubber)
    for y in (-1.08,1.08):
        box("Live platform rim",(0,y,.130),(4.57,.095,.085),rust,collision=True)
    for i in range(19):
        x=(i-9)*.241
        box("Weigh table plank",(x,0,.119),(.229,2.08,.087),wood,collision=True)
        for y in (-.93,.93):
            pipe("Countersunk spike",(x,y,.162),(x,y,.168),.018,steel,8,fine=True)
    for y in (-.665,.665):
        for x1,x2,z1,z2 in [(-5.43,-2.33,-.151,.023),(-2.285,2.285,.023,.023),(2.33,4.10,.023,-.170)]:
            rail("Independent weighing rail",(x1,y,z1),(x2,y,z2))
        for x in (-1.93,-1.21,-.48,.24,.96,1.68):
            box("Flanged rail chair",(x,y,.154),(.163,.259,.02),steel)
    for y in (-1.37,1.37):
        for x in (-2.55,2.55):
            box("Corner block",(x,y,-.102),(.46,.28,.48),concrete,collision=True)
            box("Warning stripe",(x,y,.144),(.33,.19,.016),ochre)
    # A covered draw-rod trench leads toward the weighman's scale.
    for i in range(5):
        box("Rod trench lid",(.34,-1.31-i*.39,.108),(.36,.365,.038),steel)
    for x in (-1.98,2.02):
        bar("End plate",(x,-1.06,.17),(x,1.06,.17),.069,.021,steel)


PLAN=[(-1.51,-1.56),(1.51,-1.56),(2.04,-1.03),(2.04,1.03),
      (1.51,1.56),(-1.51,1.56),(-2.04,1.03),(-2.04,-1.03)]


def sheet(name,plan,z0,z1,material,solid=True):
    n=len(plan)
    verts=[(x,y,z) for z in (z0,z1) for x,y in plan]
    faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]
    faces += [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    part(name,verts,faces,material,collision=solid)


def hip(name,lower,top,z0,z1,material):
    pts=[(x,y,z0) for x,y in lower]+[(x,y,z1) for x,y in top]
    n=len(lower)
    for j in range(n):
        k=(j+1)%n
        part(name,pts,[(j,k,n+k,n+j)],material,collision=True)
        underside=[(x,y,z-.062) for x,y,z in (pts[j],pts[k],pts[n+k],pts[n+j])]
        part("Roof lining",underside,[(3,2,1,0)],wood)
        bar("Hip rafter",underside[0],underside[3],.074,.097,ochre)
        bar("Standing roof seam",pts[j],pts[j+n],.034,.049,steel)
    sheet("Top cap",top,z1-.045,z1+.012,material)


def house():
    floor=.276
    sheet("Cast octagonal plinth",[(x*1.037,y*1.045) for x,y in PLAN],-.55,.23,concrete)
    sheet("Boarded floor",PLAN,.23,floor,wood)
    # A short broad ramp gives access at the scale house's cut-off eastern end.
    verts=[(x,y,z) for x,z in [(1.99,.276),(3.31,-.055)] for y in (-.91,.91)]
    verts += [(x,y,-.51) for x,y,z in verts]
    part("Side entrance ramp",verts,[(0,2,3,1),(4,5,7,6),(0,4,6,2),(1,3,7,5),(2,6,7,3),(0,1,5,4)],concrete,collision=True)
    for x,y in PLAN:
        box("Timber corner post",(x,y,1.55),(.135,.135,2.58),ochre,collision=True)
        box("Post shoe",(x,y,.402),(.159,.159,.246),steel)
    for i in range(8):
        a,b=Vector(PLAN[i]),Vector(PLAN[(i+1)%8]);t=(b-a).normalized();normal=Vector((t.y,-t.x))
        def beam(name,p,q,z,w,h,material,solid=False):
            centre=(p+q)/2
            box(name,(centre.x,centre.y,z),((q-p).length,w,h),material,
                rotation=Matrix.Rotation(math.atan2(t.y,t.x),3,'Z'),collision=solid)
        beam("Upper fascia",a,b,2.727,.177,.213,paint,True)
        if i==2:continue
        # Lap siding occupies the lower bays. The long serving window has an open shutter.
        beam("Panel backing",a,b,.733,.104,.92,wood,True)
        for j in range(6):
            z=.371+j*.145
            beam("Lap board",a+normal*.055,b+normal*.055,z,.049,.140,teal if j!=1 else wood)
        beam("Painted window ledge",a,b,1.207,.204,.10,ochre,True)
        if i==0:continue
        divisions=max(1,round((b-a).length/.63))
        for j in range(divisions):
            p=a.lerp(b,j/divisions)+t*.047
            q=a.lerp(b,(j+1)/divisions)-t*.047
            if i==5 and j==0:
                for l in range(5):
                    beam("Boarded corner",p,q,1.38+l*.262,.072,.24,wood,True)
            else:
                beam("Old window",p,q,1.929,.023,1.32,glass,True)
            beam("Window mullion",p-t*.038,p,1.929,.101,1.39,ochre)
        beam("Window head",a,b,2.614,.108,.077,ochre)
    box("Serving counter",(0,-1.54,1.234),(3.11,.55,.095),wood,collision=True)
    for x in (-1.16,1.16):
        bar("Counter bracket",(x,-1.80,1.188),(x,-1.58,.94),.060,.067,steel)
    # Lifted shutter projects above the counter and casts a distinct shadow at the hatch.
    for i in range(8):
        x=-1.277+i*.365
        bar("Shutter planking",(x,-1.548,2.607),(x,-2.230,2.478),.348,.043,teal)
    for x in (-1.39,1.39):
        bar("Shutter stay",(x,-1.61,2.04),(x,-2.16,2.49),.033,.040,brass)
    box("Station fascia",(0,-1.660,2.756),(2.74,.066,.316),teal)
    label("NORTHGATE",(0,-1.699,2.772),1.94,ivory)
    box("Hatch tablet",(-.91,-1.638,.777),(.91,.030,.257),ochre)
    label("WEIGH  11",(-.91,-1.658,.779),.75,steel)
    low=[(x*1.13,y*1.15) for x,y in PLAN]
    top=[(x*.41,y*.40) for x,y in PLAN]
    hip("Hipped zinc roof",low,top,2.872,3.512,roof)
    for i in range(8):
        a,b=low[i],low[(i+1)%8]
        bar("Folded eave",(*a,2.864),(*b,2.864),.059,.081,rust)
    # Raised roof lantern: slatted clerestory, pitched metal cap and a short ridge acorn.
    for i in range(8):
        a,b=top[i],top[(i+1)%8]
        bar("Lantern corner",(*a,3.48),(*a,3.95),.073,.075,ochre)
        for j in range(4):
            bar("Vent slat",(*a,3.57+j*.091),(*b,3.57+j*.091),.071,.050,teal)
    hip("Lantern cap",[(x*1.17,y*1.19) for x,y in top],[(x*.16,y*.14) for x,y in top],3.958,4.26,roof)
    lathe("Ridge acorn",(0,0,4.263),(0,0,1),[(0,.078),(.037,.105),(.089,.104),(.174,.038),(.194,.024)],brass,24)
    # The clerk can read the ticket in the shade of the raised shutter.
    bulb="SS_FestoonBulb"
    kit.mats[bulb]=bpy.data.materials.new(bulb)
    kit.mats[bulb].diffuse_color=(.93,.83,.68,1)
    path("Counter light arm",[(.68,-1.65,2.61),(.68,-1.92,2.56),(.68,-1.97,2.48),(.68,-1.97,2.35)],.023,steel)
    aim=(-.39,.78,-.98)
    lathe("Brass lamp socket",(.68,-1.97,2.35),aim,[(0,.037),(.072,.054)],brass,24)
    lathe("Enamel shade",(.68,-1.97,2.35),aim,[(.053,.049),(.096,.092),(.158,.147),(.168,.149)],teal,32)
    lathe("Clerk's lamp lens",(.68,-1.97,2.35),aim,[(.167,.135),(.178,.125),(.189,.082)],bulb,32)
    for x in (-1.32,-.28):
        pipe("Latch eye",(x,-1.641,1.542),(x,-1.69,1.542),.026,brass,10,fine=True)


if __name__=="__main__":
    from northgate_scales import scale,press,weights
    destination=Path(sys.argv[-1]) if "--" in sys.argv else kit.OUT
    kit.build_collection([("NorthgateWeighDeck",deck),("NorthgateScaleHouse",house),("TramBeamScale",scale),
                          ("WagonTicketPress",press),("TestWeightSet",weights)],HERE/"NorthgateScales.blend",destination)
