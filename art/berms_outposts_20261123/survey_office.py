"""The chart room, optical level and core archive. Dimensions are metres; the front is -Y."""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import author as kit
from author import part, box, bar, lathe, pipe, path, foot, plate, steel, teal, rubber, stone, bone, ivory, oxide, rust, olive, rock, TAU, cos, sin, pi
from exploration import wood, brass, ochre, copper
from outer_ring import glass

plaster="WeatheredPlaster"
chart="BO_WaystationChart"
masonry="VH_AshlarRough"
lens="SS_FestoonBulb"
for name,rgb in [(chart,(.75,.70,.51)),(plaster,(.57,.49,.37)),(masonry,(.47,.39,.31)),(lens,(.91,.78,.58))]:
    mat=bpy.data.materials.new(name);mat.diffuse_color=(*rgb,1);kit.mats[name]=mat


def room():
    # A level screed and two low threshold ramps give the player a continuous path through the room.
    zfloor=.23
    box("Mineral floor slab",(0,0,-.17),(6.16,4.60,.80),stone,collision=True)
    for x,width,y,front in [(-1.55,1.68,-2.29,True),(1.76,1.42,2.29,False)]:
        out=-1 if front else 1
        yend=y+out*1.32
        v=[(x-width*.5,y,zfloor),(x+width*.5,y,zfloor),(x+width*.5,yend,-.38),(x-width*.5,yend,-.38),
           (x-width*.5,y,-.76),(x+width*.5,y,-.76),(x+width*.5,yend,-.76),(x-width*.5,yend,-.76)]
        f=[(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)]
        if front:f=[tuple(reversed(i)) for i in f]
        part("Reclaimed threshold ramp",v,f,stone,collision=True)
    # The map faces the front door from a full-height back wall. The east end is open above the sill.
    for x in [-3.05,3.05]:
        box("End plinth",(x,0,.49),(.24,4.54,.62),masonry,collision=True)
        for y in [-2.19,0,2.19]:
            bar("End mullion",(x,y,.66),(x,y,2.97),.14,.14,steel,collision=True)
        for y in [-1.09,1.09]:
            box("Deep window sill",(x,y,1.27),(.35,2.07,.13),wood,collision=True)
        box("Under-sill render",(x,0,1.03),(.17,4.42,.42),plaster,collision=True)
        for j in range(3):
            z=2.31+j*.196
            box("Raked sun louvre",(x,0,z),(.32,4.45,.043),olive,rotation=Matrix.Rotation(.32*(1 if x>0 else -1),3,'Y'))
    def facade_run(x0,x1,y,h,finish):
        w=x1-x0;c=(x1+x0)*.5
        box("Rubble wall foot",(c,y,.51),(w,.26,.61),masonry,collision=True)
        box("Plastered infill",(c,y,(h+.79)/2),(w,.18,h-.79),finish,collision=True)
        box("Drip cap",(c,y,h+.035),(w+.045,.28,.075),rust)
    facade_run(-3.06,-2.40,-2.17,2.97,plaster)
    facade_run(-.70,3.06,-2.17,1.19,plaster)
    facade_run(-3.06,1.00,2.17,2.96,plaster)
    facade_run(2.53,3.06,2.17,2.97,plaster)
    for y,xs in [(-2.16,[-3.04,-2.40,-.70,1.42,3.04]),(2.16,[-3.04,1.00,2.53,3.04])]:
        for x in xs:
            bar("Portal upright",(x,y,.24),(x,y,3.03),.13,.14,steel,collision=True)
        bar("Portal top chord",(-3.14,y,2.98),(3.14,y,2.98),.17,.19,steel,collision=True)
    for y,x,w in [(-2.19,-1.55,1.82),(2.17,1.76,1.52)]:
        box("Head jamb",(x,y,2.76),(w,.19,.14),wood,collision=True)
    # The folded-open sheet door rests against the left interior. The clear opening is 1.56 m.
    box("Parked sliding door",(-2.89,-.83,1.54),(.076,2.23,2.52),teal,collision=True)
    for y in [-1.86,.15]:
        bar("Door strap rail",(-2.83,y,.39),(-2.83,y,2.68),.056,.057,steel)
    for z in [.46,2.61]:
        bar("Door crossrail",(-2.84,-1.90,z),(-2.84,.22,z),.06,.07,steel)
    # A sawtooth monitor: a low front roof and a deeper, higher rear roof with a glazed daylight strip.
    for y1,z1,y2,z2 in [(-2.62,2.92,.38,3.29),(.33,3.88,2.60,3.02)]:
        angle=math.atan2(z2-z1,y2-y1);length=math.hypot(z2-z1,y2-y1)
        for j in range(5):
            x=-2.75+j*1.38
            box("Folded roof pan",(x,(y1+y2)/2,(z1+z2)/2),(1.377,length,.085),bone if j not in (0,4) else teal,
                rotation=Matrix.Rotation(angle,3,'X'),collision=True)
            bar("Standing roof seam",(x-.67,y1,z1+.068),(x-.67,y2,z2+.068),.056,.075,steel)
        for x in [-2.98,0,2.98]:
            bar("Inclined rafter",(x,y1,z1-.12),(x,y2,z2-.12),.11,.18,wood)
    for x in [-2.85,-1.44,0,1.44,2.85]:
        bar("Clerestory frame",(x,.38,3.17),(x,.38,3.86),.064,.081,teal)
    for x in [-2.12,-.72,.72,2.12]:
        box("Clerestory lite",(x,.37,3.55),(1.32,.05,.48),glass)
    for x in [-3.05,3.05]:
        for y in [-1.95,1.98]:
            bar("Knee brace",(x,y,2.41),(x,y*.71,2.98),.086,.086,wood)
    # Stand the actual trail sheet off the wall on plywood and pin all four corners.
    mx,my,mz=-.93,2.054,1.76; ww,hh=2.31,1.534
    box("Map backing",(mx,my,mz),(ww+.15,.093,hh+.14),wood)
    vs=[];nx=24;ny=10
    for j in range(ny+1):
        v=j/ny
        for i in range(nx+1):
            u=i/nx
            curl=.017*sin(pi*v)*sin(pi*u)+.026*abs(sin(3*pi*u))*sin(pi*v)+.013*v*v*cos(4*pi*u)
            vs.append((mx+(u-.5)*ww,my-.058-curl,mz+(v-.5)*hh))
    faces=[(j*(nx+1)+i,j*(nx+1)+i+1,(j+1)*(nx+1)+i+1,(j+1)*(nx+1)+i) for j in range(ny) for i in range(nx)]
    sheet=part("Warden field sheet 04",vs,faces,chart,smooth=True)
    for loop in sheet.data.loops:
        j,i=divmod(loop.vertex_index,nx+1)
        sheet.data.uv_layers.active.data[loop.index].uv=(i/nx,j/ny)
    for x in [-1.55,-.31]:
        box("Lamp wall cleat",(x,2.05,2.78),(.11,.13,.16),steel)
        path("Bent lamp arm",[(x,1.99,2.78),(x,1.65,2.84),(x,1.42,2.84),(x,1.39,2.76)],.029,brass)
    box("Reading lamp hood",(mx,1.40,2.75),(1.62,.21,.116),olive)
    lathe("Reading lamp diffuser",(-1.67,1.405,2.696),(1,0,0),[(0,.040),(.035,.054),(1.42,.054),(1.47,.039)],lens,16)
    path("Lamp supply",[(.37,2.061,1.19),(.37,2.056,2.78),(.28,2.044,2.85),(-.32,2.044,2.85)],.018,rubber,fine=True)
    for sx in [-1,1]:
        for sz in [-1,1]:
            x=mx+sx*(ww*.5-.065);z=mz+sz*(hh*.5-.061)
            pipe("Chart pin",(x,my-.046,z),(x,my-.091,z),.021,brass,12,fine=True)
    for x in [-1.95,.05]:
        bar("Reading shelf bracket",(x,1.97,.89),(x,1.64,1.12),.043,.044,steel)
    box("Reading shelf",(mx,1.80,1.13),(2.38,.42,.064),wood,collision=True)
    for i in range(3):
        pipe("Rolled survey sheet",(-.75,1.76-i*.087,1.204),(-.09-i*.04,1.76-i*.087,1.204),.044,bone,18)
    plate("SURVEY   OFFICE",-.03,-2.29,2.72,2.38,.33,teal)
    for x in [-1.05,.98]:
        bar("Sign hanger",(x,-2.25,2.85),(x,-2.20,2.98),.038,.04,steel)
    box("Wired glass pane",(2.29,-2.14,2.09),(1.09,.04,1.46),glass)
    # Roof rainwater is directed to one end by a half-round gutter and an elbow drop.
    path("Downpipe",[(3.36,2.47,3.03),(3.31,2.49,2.83),(3.18,2.47,2.70),(3.18,2.47,.62),
         (3.26,2.56,.40),(3.46,2.65,.29)],.071,oxide)
    pipe("Rain gutter",(-3.44,2.55,3.01),(3.36,2.55,2.98),.078,rust)


def optical_level():
    for j in range(3):
        a=TAU*j/3+.19
        tip=Vector((.83*cos(a),.83*sin(a),-.18));head=Vector((.15*cos(a),.15*sin(a),1.36))
        perp=Vector((-sin(a),cos(a),0))
        bar("Telescoping shoe",tip,tip.lerp(head,.66),.060,.066,steel,collision=True)
        for d in [-.054,.054]:
            bar("Ash tripod cheek",tip.lerp(head,.29)+perp*d,head+perp*d,.056,.056,wood)
        for t in [.32,.57,.95]:
            p=tip.lerp(head,t)
            bar("Clamp strap",p-perp*.08,p+perp*.08,.067,.063,ochre)
    lathe("Levelling base",(0,0,1.34),(0,0,1),[(0,.25),(.095,.24),(.12,.13),(.22,.15)],steel,24)
    for i in range(3):
        a=i*TAU/3
        pipe("Levelling screw",(.16*cos(a),.16*sin(a),1.43),(.16*cos(a),.16*sin(a),1.52),.045,brass,12)
    box("Optical carriage",(0,0,1.60),(.25,.25,.18),ochre,collision=True)
    lathe("Optical barrel",(0,-.32,1.73),(0,1,0),[(0,.157),(.059,.163),(.083,.137),(.43,.12),(.52,.094),(.60,.085)],teal,32)
    pipe("Objective bezel",(0,-.35,1.73),(0,-.312,1.73),.161,rubber,28)
    pipe("Objective glass",(0,-.354,1.73),(0,-.357,1.73),.122,glass,28)
    pipe("Eyecup",(0,.28,1.73),(0,.35,1.73),.085,rubber,24)
    for i in range(2):
        pipe("Focus wheel",(.093+i*.035,0,1.67),(.138+i*.035,0,1.67),.075,steel if i==0 else brass,24)


def core_archive():
    for x in [-1.45,1.45]:
        for y in [-.45,.45]:
            foot(x,y,.09)
            bar("Archive post",(x,y,.11),(x,y,2.08),.093,.105,steel,collision=True)
    for z in [.41,.91,1.41]:
        box("Tray bed",(0,0,z),(3.04,1.03,.078),wood,collision=True)
        for i in range(3):
            x=-1.0+i
            for y in [-.42,.42]:
                box("Core tray rim",(x,y,z+.122),(.95,.058,.17),wood)
            for end in [-.47,.47]:
                box("Core tray cheek",(x+end,0,z+.12),(.046,.82,.16),wood)
            for j in range(4):
                y=-.30+j*.20
                for k,(a,b) in enumerate([(-.42,-.12),(-.10,.16),(.18,.40)]):
                    if i==2 and j==2 and k==1: continue
                    r=.083-.006*((j+i+k)%3)
                    pipe("Bore core",(x+a,y,z+r+.045),(x+b,y,z+r+.045),r,rock if (i+k)%3 else stone,14)
    for x in [-1.45,1.45]:
        bar("Awning bearer",(x,-.71,2.09),(x,.67,2.23),.09,.11,teal)
    box("Sun hood",(0,0,2.16),(3.32,1.52,.083),olive,rotation=Matrix.Rotation(.10,3,'X'),collision=True)
    plate("CORE  /  SAMPLES",0,-.49,1.57,1.02,.195,steel)


if __name__=="__main__":
    destination=Path(sys.argv[-1]) if "--" in sys.argv else kit.OUT
    kit.build_collection([("SurveyOffice",room),("OpticalLevel",optical_level),("CoreArchive",core_archive)],
                         HERE/"SurveyOffice.blend",destination)
