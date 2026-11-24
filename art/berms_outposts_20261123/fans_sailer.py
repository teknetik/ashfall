"""A dismantled wind-sailer and its steering runner in the West Fans repair shed."""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import author as kit
from author import bar, box, label, lathe, part, path, pipe, steel, teal, rust, bone, rubber, ivory
from exploration import wood, ochre, madder, brass


def runner(origin, length, width, loose=False):
    """Laminated runner with a swept-up toe and a replaceable metal shoe."""
    x, y, z = origin
    stations = [(-.50,.10,.32),(-.46,.55,.24),(-.39,.86,.096),(-.26,1,.022),
                (.12,1,0),(.40,.88,.013),(.50,.64,.046)]
    if loose:
        stations[0] = (-.50,.20,.16)
    for name, bottom, top, mat in [('Iron wear shoe',0,.022,steel),
                                    ('Ash laminations',.022,.089,wood),('Painted ski cap',.089,.10,ochre)]:
        vertices=[]
        for along,spread,lift in stations:
            half=spread*width*.5
            for dx,dz in [(-half,bottom),(half,bottom),(half,top),(-half,top)]:
                vertices.append((x+dx,y+along*length,z+lift+dz))
        faces=[(0,1,2,3)]
        for j in range(len(stations)-1):
            for a in range(4):
                i=j*4+a
                k=j*4+(a+1)%4
                faces.append((i,i+4,k+4,k))
        faces.append(tuple(range(len(vertices)-1,len(vertices)-5,-1)))
        part(name,vertices,faces,mat,collision=mat==wood)
    for along in (-.26,.08,.34):
        for side in (-1,1):
            yy=y+length*along
            zz=z+.118+max(0,along-.15)*.045
            pipe("Countersunk ski bolt",(x+side*width*.27,yy,zz-.018),
                 (x+side*width*.27,yy,zz),.015,steel,10,fine=True)


def pivot_eye(name, center, width, radius, bore):
    # The removed pin is displayed on the parts tray. The four rings leave a continuous through-bore.
    cx,cy,cz=center
    n=20
    vertices=[]
    for dx,r in [(-width/2,bore),(-width/2,radius),(width/2,radius),(width/2,bore)]:
        for i in range(n):
            a=i*math.tau/n
            vertices.append((cx+dx,cy+r*math.cos(a),cz+r*math.sin(a)))
    faces=[]
    for j in range(4):
        for i in range(n):
            k=(i+1)%n
            q=(j+1)%4
            faces.append((j*n+i,q*n+i,q*n+k,j*n+k))
    part(name,vertices,[tuple(reversed(f)) for f in faces],steel)


def cradle(y, half, height):
    for side in (-1,1):
        bar("Trestle foot",(side*(half+.13),y,-.38),(side*(half-.04),y,height-.04),.107,.12,wood,collision=True)
    box("Cradle crosshead",(0,y,height-.045),(half*2+.18,.16,.12),wood,collision=True)
    for side in (-1,1):
        bar("Padded cradle chock",(side*.14,y,height),(side*.43,y,height+.18),.146,.138,rubber)


def cockpit_shell():
    # The cockpit is hollow. Both sides of the rolled skin and its open rim are modelled.
    sections=[(-2.05,.049,1.13,1.17),(-1.85,.25,.93,1.23),(-1.41,.40,.82,1.27),
              (-.80,.53,.73,1.25),(-.21,.58,.71,1.19),(.44,.57,.71,1.16),
              (1.02,.49,.76,1.19),(1.44,.35,.82,1.24),(1.58,.28,.88,1.22)]
    vertices=[]
    for y,w,b,t in sections:
        vertices.extend([(x,y,z) for x,z in [(-w,t),(-w*.94,t-.095),(-w*.62,b+.081),
                        (0,b),(w*.62,b+.081),(w*.94,t-.095),(w,t)]])
    faces=[(7*j+i,7*(j+1)+i,7*(j+1)+i+1,7*j+i+1)
           for j in range(len(sections)-1) for i in range(6)]
    hull=part("Pressed hull skin",vertices,faces,ochre)
    hull.data.materials.append(kit.mats[teal])
    for poly in hull.data.polygons:
        if poly.index%6 in (2,3):
            poly.material_index=1
    interior=[]
    for j,(y,w,b,t) in enumerate(sections):
        for x,yy,z in vertices[7*j:7*j+7]:
            interior.append((x*.962,yy,z+.025*(1-abs(x)/w)))
    part("Interior hull lining",interior,[tuple(reversed(f)) for f in faces],teal,collision=True)
    for index,flip in [(0,False),(len(sections)-1,True)]:
        rim=vertices[index*7:index*7+7]
        face=tuple(range(7)) if not flip else tuple(reversed(range(7)))
        part("Riveted end bulkhead",rim,[face],teal,collision=True)
    for side in (-1,1):
        pts=[(side*w,y,t) for y,w,b,t in sections]
        path("Rolled gunwale",pts,.035,steel)
        for y,w,b,t in sections[2:-1]:
            pipe("Gunwale rivet",(side*(w-.012),y,t-.09),(side*(w+.016),y,t-.09),.021,brass,10,fine=True)
    for start,end,name in [(0,3,"Foredeck"),(6,8,"Aft locker")]:
        verts=[]
        for y,w,b,t in sections[start:end+1]:
            verts.extend([(-w,y,t),(0,y,t+.06),(w,y,t)])
        fs=[(j*3+k,j*3+k+1,j*3+k+4,j*3+k+3) for j in range(end-start) for k in (0,1)]
        part(name,verts,fs,ochre,collision=True)
    for j in (3,5,6):
        y,w,b,t=sections[j]
        path("Formed cockpit rib",[(-w*.94,y,t-.025),(-w*.58,y,b+.12),(0,y,b+.045),
             (w*.58,y,b+.12),(w*.94,y,t-.025)],.026,steel)
    for x in (-.23,-.115,0,.115,.23):
        box("Cockpit floorboard",(x,.02,.832),(.102,1.35,.046),wood)
    for k in range(4):
        box("Slatted seat",(0,.29+k*.105,1.014),(.83,.090,.055),wood,collision=k==0)
    for x in (-.31,.31):
        bar("Seat bracket",(x,.34,.83),(x,.43,1.005),.055,.073,teal)
        bar("Seat upright",(x,.65,.83),(x,.84,1.31),.052,.07,steel)
    for j in range(2):
        box("Seat back",(0,.797+j*.025,1.17+j*.095),(.74,.049,.078),wood)
    box("Locker lid",(0,1.29,1.285),(.53,.40,.037),teal)
    for x in (-.18,.18):
        box("Locker hinge",(x,1.44,1.307),(.11,.069,.016),brass)
    for side in (-1,1):
        box("Hull number plate",(side*.578,.10,1.085),(.026,.62,.145),teal)
        lettering=label("F  /  07",(side*.596,.10,1.086),.45,ivory)
        lettering.rotation_euler.z=side*math.pi/2


def sail_bundle():
    # The unshipped sail is concertina-folded along its boom. Exposed ridges cast their own shadows.
    y0,y1=-1.76,1.38
    def axis(y):
        t=(y-y0)/(y1-y0)
        return Vector((-.39+.19*t,y,1.50+.39*t))
    pipe("Unstepped alloy spar",axis(y0-.18),axis(y1+.20),.054,bone,22,collision=True)
    for y in (-1.55,.94):
        p=axis(y)
        for s in (-1,1):
            bar("Spar crutch",(p.x+s*.20,y,1.17),p+Vector((s*.06,0,-.02)),.051,.053,teal)
    rings=34
    sides=32
    vertices=[]
    for j in range(rings):
        t=j/(rings-1)
        y=y0+(y1-y0)*t
        center=axis(y)
        envelope=.075+.092*math.sin(math.pi*t)**.48
        for k in range(sides):
            a=k*math.tau/sides
            r=envelope*(.95+.14*math.cos(8*a+2*t)+.07*math.sin(3*a+11*t)+.045*math.cos(14*t))
            vertices.append(center+Vector((r*math.cos(a),0,.85*r*math.sin(a))))
    fs=[(j*sides+k,j*sides+(k+1)%sides,(j+1)*sides+(k+1)%sides,(j+1)*sides+k)
        for j in range(rings-1) for k in range(sides)]
    sail=part("Furled madder sail",vertices,[tuple(reversed(f)) for f in fs],madder,smooth=True)
    sail.data.materials.append(kit.mats[bone])
    for f in sail.data.polygons:
        if f.index//sides in (4,5,26):
            f.material_index=1
    for y in (-1.40,-.40,.68,1.15):
        t=(y-y0)/(y1-y0)
        r=(.075+.092*math.sin(math.pi*t)**.48)*1.16
        c=axis(y)
        path("Canvas sail tie",[c+Vector((r*math.cos(k*math.tau/24),.022*math.sin(k*math.tau/24),
             r*.85*math.sin(k*math.tau/24))) for k in range(25)],.015,wood)
        path("Loose tie ends",[c+Vector((r,0,0)),c+Vector((r+.02,.022,-.08)),
             c+Vector((r+.01,.05,-.18))],.011,wood)


def sailer():
    cockpit_shell()
    cradle(-1.04,.68,.69)
    cradle(.91,.65,.72)
    for side in (-1,1):
        x=side*1.06
        runner((x,.76,.265),1.92,.21)
        for y in (.32,1.04):
            bar("Runner outrigger",(side*.31,y,.86),(x,y+.04,.47),.079,.10,teal,collision=True)
            box("Suspension shoe",(x,y+.04,.414),(.17,.25,.09),steel)
        pipe("Outrigger tie",(side*.35,-.36,.74),(x,.32,.49),.031,steel)
    # The front runner has been removed. Leave its fork and steering link exposed above the crib.
    lathe("Steering bearing",(0,-1.52,.94),(0,0,1),[(0,.108),(.32,.108),(.36,.138)],teal,20)
    pipe("Steering stem",(0,-1.52,.58),(0,-1.52,1.37),.052,steel)
    for side in (-1,1):
        bar("Fork cheek",(side*.036,-1.52,.68),(side*.109,-1.53,.42),.049,.086,rust)
        pivot_eye("Fork eye",(side*.111,-1.53,.404),.054,.062,.026)
    bar("Steering tiller",(0,-1.52,1.35),(.22,-.60,1.36),.067,.075,wood)
    lathe("Mast socket",(.13,-.99,1.27),(0,0,1),[(0,.14),(.05,.14),(.22,.095)],teal,24)
    pipe("Socket interior",(.13,-.99,1.486),(.13,-.99,1.493),.064,rubber,20)
    sail_bundle()


def runner_jig():
    for y in (-.67,.67):
        for s in (-1,1):
            bar("Jig leg",(s*.43,y,-.33),(s*.28,y,.78),.088,.11,wood,collision=True)
        box("End bearer",(0,y,.77),(.87,.13,.11),teal,collision=True)
    for x in (-.25,.25):
        bar("Fixture rail",(x,-.90,.79),(x,.9,.79),.095,.105,wood)
    runner((0,0,.834),1.94,.257,loose=True)
    for x in (-.071,.071):
        box("Runner pivot heel",(x,.19,.99),(.043,.13,.09),steel)
        pivot_eye("Runner pivot eye",(x,.19,1.072),.043,.069,.026)
    for y in (-.44,.55):
        for x in (-.208,.208):
            pipe("Clamp spindle",(x,y,.748),(x,y,1.03),.019,steel,12)
            pipe("Clamp nut",(x,y,1.01),(x,y,1.06),.046,brass,6)
        box("Bridge clamp",(0,y,.995),(.48,.061,.036),teal)
    # The replacement strip follows the old runner's sweep. Two bolt holes are visible at the toe.
    pts=[(.29,-.94,1.08),(.29,-.83,.998),(.29,-.60,.893),(.29,-.30,.858),(.29,.74,.86)]
    verts=[(x+dx,y,z) for x,y,z in pts for dx in (-.041,.041)]
    part("Bent replacement shoe",verts,[(2*j,2*j+1,2*j+3,2*j+2) for j in range(4)],steel)
    for y,z in [(-.82,1.002),(.64,.866)]:
        pipe("Strip bolt recess",(.29,y,z),(.29,y,z+.004),.015,rubber,10)
    box("Parts tray",(-.34,.13,.859),(.22,.42,.04),teal)
    pipe("Removed pivot pin",(-.36,.02,.899),(-.36,.25,.899),.029,brass,14)


def clamp_lamp():
    bulb="SS_FestoonBulb"
    if bulb not in kit.mats:
        kit.mats[bulb]=bpy.data.materials.new(bulb)
        kit.mats[bulb].diffuse_color=(.98,.82,.61,1)
    # The saddle straddles the 110 mm service arch tie. A short flex lies along the beam.
    for y in (-.086,.086):
        box("Clamp jaw",(0,y,.558),(.17,.032,.201),teal,collision=True)
    box("Saddle bridge",(0,0,.672),(.17,.206,.036),teal,collision=True)
    pipe("Clamp spindle",(0,-.14,.532),(0,-.040,.532),.024,steel,16)
    bar("T handle",(-.078,-.143,.532),(.078,-.143,.532),.015,.018,brass)
    pipe("Swivel stem",(0,0,.281),(0,0,.473),.043,steel,18)
    center=Vector((0,0,.135))
    axis=Vector((1.41,3.25,-1.10)).normalized()
    horizontal=axis.cross(Vector((0,0,1))).normalized()
    vertical=horizontal.cross(axis).normalized()
    for side in (-1,1):
        p=center+horizontal*side*.155
        bar("Swivel yoke",p,(p.x,p.y,.313),.035,.047,teal)
        pipe("Yoke boss",p-horizontal*.034,p+horizontal*.034,.044,brass,16)
    bar("Yoke bridge",(-.147,.06,.306),(.147,-.06,.306),.046,.037,teal)
    lathe("Pressed enamel reflector",center-axis*.149,axis,
          [(0,.069),(.041,.095),(.12,.103),(.21,.139),(.31,.191),(.345,.193)],teal,40,collision=True)
    for t in (.03,.06,.09):
        p=center-axis*.149+axis*t
        lathe("Cooling fin",p,axis,[(0,.101),(.012,.103)],steel,24)
    face=center+axis*.202
    lathe("Reflector rim",face,axis,[(0,.193),(.018,.197),(.026,.181)],bone,40)
    lathe("Frosted task lens",face+axis*.029,axis,[(0,.158),(.015,.143),(.031,.069)],bulb,36)
    for offset in (-.082,0,.082):
        span=math.sqrt(.18**2-offset**2)
        for u,v in [(horizontal,vertical),(vertical,horizontal)]:
            path("Wire lens guard",[face+u*offset-v*span+axis*.024,
                 face+u*offset+axis*.071,face+u*offset+v*span+axis*.024],.0065,steel)
    path("Lamp flex",[center-axis*.148,(-.124,-.139,.225),(-.22,-.128,.343),
         (-.20,-.06,.497),(-.17,.035,.63),(-.29,.011,.621),(-.69,.011,.617)],.013,rubber)

if __name__=="__main__":
    destination=Path(sys.argv[-1]) if "--" in sys.argv else kit.OUT
    kit.build_collection([("FansWindSailer",sailer),("SteeringRunnerJig",runner_jig),
                          ("BeamInspectionLamp",clamp_lamp)],
                         HERE/"FansSailer.blend",destination)
