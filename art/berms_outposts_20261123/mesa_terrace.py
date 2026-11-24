"""A walk-up maintenance terrace and a sighting table for the existing mesa collector."""
import math
import random
import sys
from pathlib import Path

from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import author as kit
from author import bar, box, part, pipe, lathe, path, foot, label, plate, steel, rust, teal, bone, stone, ivory, TAU, cos, sin, pi
from exploration import wood, ochre, brass


def terrace():
    deck=1.55
    # The five-sided prow follows the lip of the mesa. The ramp arrives from the back at grade.
    outline=[(-2.32,-1.75),(2.32,-1.75),(2.32,1.38),(1.17,2.27),(-1.45,2.27),(-2.32,1.47)]
    for x,y in [(-2.01,-1.47),(2.01,-1.47),(-1.98,1.19),(1.98,1.16)]:
        foot(x,y,.13)
        bar("Trestle upright",(x,y,.14),(x,y,deck-.11),.15,.16,teal,collision=True)
        toward=1 if y<0 else -1
        bar("Trestle haunch",(x,y,.64),(x,y+.63*toward,deck-.20),.105,.105,rust)
    for x in [-2.0,0,2.0]:
        bar("Longitudinal deck bearer",(x,-1.72,deck-.21),(x,1.52,deck-.21),.14,.19,steel)
    for a,b in zip(outline,outline[1:]+outline[:1]):
        bar("Rim channel",(*a,deck-.16),(*b,deck-.16),.125,.17,steel,collision=True)
    # Slab edges have a few broken corners and sunken nail heads. Keep a continuous walking surface.
    rng=random.Random(241)
    for j in range(20):
        y=-1.75+(j+.5)*.2005
        front=max(0,(y-1.37)/.90)
        x0=-2.30+.85*front;x1=2.30-1.15*front
        z=deck-.010*rng.random()
        defect=.11 if j in (1,13,17) else .027
        xy=[(x0,y-.096),(x1-defect,y-.096),(x1,y-.096+defect*.62),(x1,y+.095),
            (x0+.031,y+.095),(x0,y+.051)]
        vs=[(x,yy,z-.10) for x,yy in xy]+[(x,yy,z) for x,yy in xy]
        n=len(xy)
        faces=[tuple(reversed(range(n))),tuple(range(n,n*2))]+[(k,(k+1)%n,(k+1)%n+n,k+n) for k in range(n)]
        part("Weathered deck board",vs,faces,wood,collision=True)
        for x in [x0+.18,x1-.18]:
            pipe("Countersunk nail",(x,y,z),(x,y,z+.003),.014,steel,8,fine=True)
    # The approach was built to move collector parts. A long straight ramp avoids a lip at either end.
    rx=-.47;half=.81;start=-7.80;end=-1.74
    zs=-.36;span=end-start
    for side in [-1,1]:
        bar("Ramp stringer",(rx+side*.73,start,zs-.069),(rx+side*.73,end,deck-.077),.13,.16,rust,collision=True)
    for x in [rx-.65,rx+.65]:
        bar("Ramp centre prop",(x,-4.68,-.38),(x,-4.68,.53),.13,.15,wood,collision=True)
    for j in range(27):
        ya=start+span*j/27;yb=start+span*(j+1)/27
        za=zs+(deck-zs)*j/27;zb=zs+(deck-zs)*(j+1)/27
        up=[(rx-half,ya,za),(rx+half,ya,za),(rx+half,yb,zb),(rx-half,yb,zb)]
        vs=up+[(x,y,z-.09) for x,y,z in up]
        faces=[(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)]
        part("Ramp tread",vs,faces,wood,collision=True)
        if j%4==0 and j>4:
            bar("Low grip strip",(rx-half+.13,ya+.035,za+.014),(rx+half-.13,ya+.035,za+.014),.021,.028,ochre)
    # Low toe-boards and two rails frame the outlook, with an opening only at the ramp.
    def railing(a,b,posts=1):
        va,vb=Vector(a),Vector(b)
        for j in range(posts):
            x,y,z=va.lerp(vb,j/posts)
            bar("Guard post",(x,y,z-.16),(x,y,z+.98),.074,.081,teal,collision=True)
            box("Post cap",(x,y,z+.99),(.091,.095,.032),rust)
        for h,r in [(.48,.025),(.96,.039)]:
            pipe("Tubular guardrail",va+Vector((0,0,h)),vb+Vector((0,0,h)),r,rust if h<.5 else steel,12,collision=True)
        bar("Toe board",va+Vector((0,0,.067)),vb+Vector((0,0,.067)),.055,.106,ochre)
    rails=[(rx+half,-1.75),*outline[1:],outline[0],(rx-half,-1.75)]
    for a,b in zip(rails,rails[1:]):
        railing((*a,deck),(*b,deck),max(1,math.ceil(math.dist(a,b)/2.25)))
    for sign in [-1,1]:
        x=rx+sign*half
        railing((x,start+.71,zs+(deck-zs)*.71/span),(x,end,deck),3)
    plate("MESA   /   SURVEY",1.35,-1.825,deck-.19,1.04,.22,teal)


def alidade():
    # A stationary survey compass has a worn compass rose and simple folding sights.
    for x in [-.34,.34]:
        for y in [-.28,.28]:
            box("Pedestal shoe",(x,y,-.002),(.16,.16,.042),rust)
            bar("Cast pedestal leg",(x,y,.014),(x*.34,y*.34,.86),.077,.078,teal,collision=True)
    lathe("Sighting table",(0,0,.84),(0,0,1),[(0,.21),(.071,.27),(.103,.476),(.150,.486),(.171,.452)],brass,48,collision=True)
    lathe("Compass face",(0,0,1.009),(0,0,1),[(0,.442),(.009,.442)],bone,52)
    for j in range(48):
        a=j*TAU/48
        r=.366 if j%4==0 else .398
        bar("Azimuth graduation",(r*cos(a),r*sin(a),1.024),(.426*cos(a),.426*sin(a),1.024),.008,.012,steel,fine=j%4!=0)
    bar("Alidade rule",(-.32,0,1.045),(.34,0,1.045),.036,.069,teal)
    lathe("Axle cap",(0,0,1.048),(0,0,1),[(0,.068),(.025,.068),(.047,.043)],brass,18)
    for x,w in [(-.29,.053),(.30,.082)]:
        for y in [-w,w]:
            bar("Sight jaw",(x,y,1.063),(x,y,1.20),.017,.016,steel)
        bar("Sight bridge",(x,-w,1.198),(x,w,1.198),.016,.016,steel)
    for r,x,y,text in [(0,0,.29,'N'),(pi/2,-.29,0,'W'),(pi,0,-.29,'S'),(-pi/2,.29,0,'E')]:
        o=label(text,(x,y,1.022),.062,steel)
        o.rotation_euler=(0,0,r)


if __name__=="__main__":
    target=Path(sys.argv[sys.argv.index("--")+1]) if "--" in sys.argv else kit.OUT
    kit.build_collection([("MesaSurveyTerrace",terrace),("SightingTable",alidade)],HERE/"MesaTerrace.blend",target)
