"""Karaveen wheel repair tools, sized to the carriage's missing 1.60 m wheel."""
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import author as kit
from author import part, box, bar, pipe, path, lathe, steel, rust, rubber, ivory, teal, TAU, cos, sin, pi
from exploration import brass, ochre, wood, wheel

fresh = "TR_TimberFresh"
material = bpy.data.materials.new(fresh)
material.diffuse_color=(.61,.45,.27,1)
kit.mats[fresh]=material


def truing_frame():
    # The recovered carriage wheel rests on a bench axle above the ground.
    for y in [-.76,.76]:
        box("Splayed frame sleeper",(0,y,-.13),(1.13,.24,.55),wood,collision=True)
    for side in [-1,1]:
        x=side*.37
        for y in [-.76,.76]:
            bar("A-frame leg",(x*1.2,y,.11),(x,0,1.26),.14,.145,wood,collision=True)
        bar("Lower stretcher",(x,-.77,.30),(x,.77,.30),.10,.12,ochre)
        box("Saddle block",(x,0,1.23),(.23,.25,.21),steel)
        lathe("Adjuster nut",(x+side*.11,0,1.27),(side,0,0),[(0,.099),(.067,.099)],brass,6)
    pipe("Truing axle",(-.59,0,1.27),(.59,0,1.27),.081,steel)
    before=set(kit.kit.objects)
    wheel(0,0,1.27,.8)
    rim=next(o for o in set(kit.kit.objects)-before if o.name.startswith("Deep wheel rim"))
    for f in rim.data.polygons:
        f.use_smooth=f.index//40 in (1,2,3)
    # Two broken spokes expose the bowed region that is being trued.
    spokes=sorted([o for o in set(kit.kit.objects)-before if o.name.startswith("Swept load spoke")],key=lambda o:o.name)
    for obj in spokes[4:6]:
        bpy.data.objects.remove(obj,do_unlink=True)
    start=Vector((0,-.12,1.26));tip=Vector((.048,-.37,1.25))
    bar("Sheared spoke remnant",start,tip,.09,.12,wood)
    for i in range(4):
        bar("Riven end grain",tip+Vector((.014*i-.026,0,.007*i)),tip+Vector((.014*i-.030,-.053-.027*(i%2),.019-.01*i)),.015,.010,fresh,fine=True)
    # A spring pointer references the rim edge. Yellow witness marks are beside the defect.
    bar("Pointer post",(.40,-.58,.24),(.40,-.68,1.65),.043,.056,steel)
    path("Spring feeler",[(.40,-.67,1.59),(.32,-.71,1.61),(.19,-.725,1.59),(.157,-.727,1.58)],.015,brass)
    for a in [pi-.20,pi+.24]:
        bar("Painted witness mark",(.134,.668*cos(a),1.27+.668*sin(a)),(.134,.743*cos(a),1.27+.743*sin(a)),.019,.008,ivory,fine=True)


def rounded_blank(name, a, b, widths, material):
    a,b=Vector(a),Vector(b)
    direction=b-a
    rotation=direction.to_track_quat('Z','Y').to_matrix()
    verts=[]
    for t,w,h in widths:
        outline=[(-w*.77,-h),(.72*w,-h),(w,-.53*h),(w,.58*h),(.65*w,h),(-.72*w,h),(-w,.58*h),(-w,-.55*h)]
        verts.extend(a+rotation@Vector((x,y,t*direction.length)) for x,y in outline)
    faces=[tuple(reversed(range(8)))]
    for i in range(len(widths)-1):
        faces.extend((8*i+j,8*i+(j+1)%8,8*(i+1)+(j+1)%8,8*(i+1)+j) for j in range(8))
    faces.append(tuple(range(len(verts)-8,len(verts))))
    part(name,verts,faces,material)


def shave_horse():
    # Foot pressure on the swinging frame clamps the spoke against the ramp.
    for x in [-.81,.74]:
        for side in [-1,1]:
            bar("Mortised trestle leg",(x*1.17,.40*side,-.29),(x,.19*side,.65),.105,.14,wood,collision=True)
        bar("Trestle bearer",(x,-.31,.61),(x,.31,.61),.13,.14,wood)
    box("Horse bed",(0,0,.68),(2.24,.51,.15),wood,collision=True)
    for i in range(3):
        box("Worn seat plank",(-.73,-.15+.15*i,.785),(.70,.132,.068),wood)
    angle=math.atan2(.33,1.12)
    box("Raised shaving bed",(.28,0,.925),(math.hypot(1.12,.33),.41,.085),wood,
        rotation=Matrix.Rotation(-angle,3,'Y'),collision=True)
    box("Bed riser",(.64,0,.92),(.18,.33,.34),wood)
    for y in [-.32,.32]:
        bar("Swinging treadle cheek",(.05,y,.24),(.48,y,1.34),.10,.065,teal)
        lathe("Pivot washer",(.25,y,.74),(0,1 if y>0 else -1,0),[(0,.077),(.027,.077)],brass,18)
    pipe("Through pin",(.25,-.40,.74),(.25,.40,.74),.034,steel)
    box("Foot treadle",(.064,0,.275),(.27,.81,.067),wood)
    box("Clamping head",(.46,0,1.155),(.20,.71,.10),wood)
    spec=[(0,.045,.047),(.12,.071,.063),(.31,.051,.049),(.80,.045,.041),(1,.034,.037)]
    rounded_blank("Part-cut wheel spoke",(-.14,.055,.880),(.84,.06,1.172),spec,fresh)
    for i in range(3):
        y=.55+i*.12
        rounded_blank("Rough spoke stock",(-.63,y,-.011),(.31+.13*(i%2),y+.026,.073),
                      [(0,.048,.063),(.18,.069,.067),(.89,.052,.061),(1,.043,.055)],fresh)
    # A set-down spokeshave with two wooden handles and a brass cap iron.
    box("Spokeshave stock",(-.33,-.077,.79),(.11,.214,.065),steel)
    for sign in [-1,1]:
        a=(-.33,-.077+.106*sign,.79);b=(-.34,-.077+.216*sign,.81)
        rounded_blank("Spokeshave grip",a,b,[(0,.015,.02),(.3,.025,.027),(.78,.027,.03),(1,.012,.016)],wood)
    box("Shave cap iron",(-.317,-.077,.826),(.057,.104,.018),brass)
    rng=random.Random(883)
    for j in range(20):
        x=rng.uniform(-.19,1.06);y=-rng.uniform(.35,.79)
        turns=rng.uniform(.7,1.9);radius=rng.uniform(.025,.052)
        verts=[]
        for k in range(19):
            t=k/18;a=t*TAU*turns
            p=(x+t*.15,y+radius*cos(a),.019+radius*(1+sin(a)))
            verts.extend([(p[0]-.011,p[1],p[2]),(p[0]+.011,p[1],p[2])])
        faces=[(2*k,2*k+2,2*k+3,2*k+1) for k in range(18)]
        part("Curled wood shaving",verts,faces+[tuple(reversed(f)) for f in faces],fresh,fine=True)


if __name__=="__main__":
    target=Path(sys.argv[sys.argv.index("--")+1]) if "--" in sys.argv else kit.OUT
    kit.build_collection([("WheelTruingFrame",truing_frame),("SpokeShavingHorse",shave_horse)],HERE/"Wheelwright.blend",target)
