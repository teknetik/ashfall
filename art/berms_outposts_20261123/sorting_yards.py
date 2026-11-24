"""Northgate's mineral tram and the sorting line in the wash. Original static environment models."""
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Matrix,Vector
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import author as kit
from author import part,box,bar,pipe,path,lathe,plate,foot,steel,teal,bone,oxide,olive,rust,rubber,ivory,rock,TAU,cos,sin,pi
from exploration import ochre,wood,brass


def rail(name,a,b):
    """Rolled light rail with a flange, narrow web and rounded railhead, along a sloping segment."""
    start,end=Vector(a),Vector(b);side=(end-start).cross(Vector((0,0,1))).normalized()
    profile=[(-.084,0),(.084,0),(.082,.023),(.021,.039),(.016,.144),(.042,.156),(.043,.182),
             (.031,.194),(-.031,.194),(-.043,.182),(-.042,.156),(-.016,.144),(-.021,.039),(-.082,.023)]
    pts=[p+side*u+Vector((0,0,v)) for p in [start,end] for u,v in profile]
    n=len(profile)
    faces=[tuple(range(n)),tuple(reversed(range(n,2*n)))]
    faces.extend((j,j+n,(j+1)%n+n,(j+1)%n) for j in range(n))
    part(name,pts,faces,rust,collision=True)


def hopper_car():
    for y in [-.665,.665]:
        rail("Stranded rail",(-2.42,y,-.17),(2.44,y,-.17))
    for x in [-2.19,-1.48,-.66,.08,.89,1.66,2.31]:
        box("Half-buried sleeper",(x,0,-.19),(.21,1.88,.15),wood)
    for x in [-1.09,1.09]:
        pipe("Axle",(x,-.78,.405),(x,.78,.405),.092,steel,20)
        for side in [-1,1]:
            y=side*.63
            lathe("Flanged wheel",(x,y-.115*side,.405),(0,side,0),
                  [(0,.157),(.022,.418),(.068,.418),(.076,.389),(.189,.376),(.202,.332),(.170,.232),(.224,.152)],steel,32)
            lathe("Grease cap",(x,y+.10*side,.405),(0,side,0),[(0,.14),(.084,.13),(.102,.093)],rust,22)
    for y in [-.58,.58]:
        bar("Car underframe",(-1.67,y,.65),(1.66,y,.65),.23,.17,steel,collision=True)
        for x in [-1.03,1.03]:
            box("Axlebox hanger",(x,y,.52),(.33,.19,.28),olive)
    for x in [-1.62,0,1.62]:
        bar("Cross bearer",(x,-.81,.68),(x,.81,.68),.18,.17)
    # Five-sided open tipping tub. The rim has been rolled over and one corner crushed inwards.
    before=set(kit.kit.objects)
    stations=[(-1.54,.46,.76),(-1.43,.71,1.49),(-1.78,.91,2.05)]
    def shell(i,j,inside=False):
        a,w,z=stations[i];l=-a
        if inside:w-=.055;l-=.055
        x,y=[(-l,-w),(l,-w),(l,w),(-l,w)][j]
        if j==1 and i==2:x-=.17;y+=.18;z-=.18
        return (x,y,z+(.057 if inside and i==0 else 0))
    for j in range(4):
        q=(j+1)%4
        v=[shell(i,k,inside) for inside in [False,True] for i in range(3) for k in [j,q]]
        faces=[(0,1,3,2),(2,3,5,4),(8,9,7,6),(10,11,9,8),(4,5,11,10),(0,6,7,1)]
        part("Pressed ore tub side",v,faces,teal if j in [2,3] else ochre,collision=True)
        bar("Rolled tub rim",v[4],v[5],.083,.079,rust)
        bar("Corner angle",v[0],v[4],.096,.092,oxide)
        for k in range(1,7):
            p=Vector(v[2]).lerp(Vector(v[3]),k/7)
            n=Vector((0,-1,0) if j==0 else (1,0,0) if j==1 else (0,1,0) if j==2 else (-1,0,0))
            pipe("Rivet head",p+n*.005,p+n*.042,.031,steel,8,fine=True)
    box("Tub floor",(0,0,.80),(3.03,.86,.10),oxide,collision=True)
    for x in [-.98,.97]:
        for side in [-1,1]:
            bar("Tub reinforcement",(x,side*.47,.79),(x,side*.915,2.05),.088,.10,rust)
    plate("N G   12",.10,-.86,1.70,.85,.23,steel)
    tilt=Matrix.Rotation(math.radians(21),4,'X')
    pivot=Vector((0,.38,.76))
    m=Matrix.Translation(pivot)@tilt@Matrix.Translation(-pivot)
    bpy.context.view_layer.update()
    for o in set(kit.kit.objects)-before:
        o.matrix_world=m@o.matrix_world
    for x in [-1.48,1.49]:
        pipe("Tipping trunnion",(x-.105,.38,.78),(x+.105,.38,.78),.173,oxide)
        for side in [-1,1]:
            bar("Tipping saddle",(x,side*.62,.69),(x,.38,.82),.16,.14,steel)
    path("Loose pull bar",[(-1.48,-.22,.67),(-1.91,-.26,.56),(-2.16,-.22,.28),(-2.27,-.31,.14)],.052,rust)


def buffer():
    for i in range(8):
        x=-2.81+i*.81
        sag=.25*min(1,max(0,(-1.48-x)/1.71))
        box("Splayed tie",(x,.036*sin(i),-.06+.027*cos(i)-sag),(.27,2.04-.09*(i%3),.25),wood,
            rotation=Matrix.Rotation(.037*sin(i*2.13),3,'Z'),collision=True)
        for y in [-.67,.67]:
            box("Base plate",(x,y,.068-sag),(.20,.28,.036),steel,fine=True)
            for s in [-1,1]:
                pipe("Chair bolt",(x,y+s*.11,.067-sag),(x,y+s*.11,.114-sag),.025,rust,6,fine=True)
    for y in [-.67,.67]:
        rail("Sunken run in rail",(-3.19,y,-.17),(-1.48,y,.084))
        rail("Run in rail",(-1.48,y,.084),(1.56,y,.084))
        rail("Bent rail head",(1.58,y,.084),(2.98,y+.12,.17))
        bar("Buffer rake",(-.30,y,.23),(1.66,y,1.33),.18,.17,oxide,collision=True)
        bar("Back anchor",(2.89,y,.28),(1.66,y,1.33),.19,.16,steel)
    box("Timber buffer beam",(1.65,0,1.22),(.36,2.18,.43),wood,collision=True)
    for y in [-.75,.75]:
        lathe("Buffer pad",(1.50,y,1.23),(-1,0,0),[(0,.15),(.18,.13),(.215,.26),(.27,.27),(.30,.23)],steel,24)
    plate("END   11",1.65,-1.12,1.20,.67,.18,ochre)


def screen():
    # A rotating perforated cylinder with a yellow drive band, a stripped half-panel and exposed internal lifters.
    def drum(x,angle,r):
        return (x,r*cos(angle),2.06+.115*x+r*sin(angle))
    for x in [-2.12,2.12]:
        for y in [-.90,.90]:
            foot(x,y,.12)
            bar("Bearing pedestal",(x,y,.13),(x,y*.82,1.39+.115*x),.20,.19,teal,collision=True)
        bar("Pedestal head",(x,-.87,1.40+.115*x),(x,.87,1.40+.115*x),.22,.20)
        for y in [-.61,.61]:
            lathe("Support roller",(x-.22,y,1.38+.115*x),(1,0,.115),[(0,.16),(.048,.19),(.37,.19),(.41,.15)],steel,24)
    def band(name,x0,x1,r,t,mat):
        n=42;v=[]
        for i in range(n):
            a=TAU*i/n
            v.extend([drum(x0,a,r),drum(x1,a,r),drum(x1,a,r+t),drum(x0,a,r+t)])
        f=[(i*4+k,i*4+(k+1)%4,((i+1)%n)*4+(k+1)%4,((i+1)%n)*4+k) for i in range(n) for k in range(4)]
        part(name,v,f,mat,collision=True)
    for j,x in enumerate([-2.64,-2.08,-1.20,0,1.20,2.08,2.61]):
        band("Reinforcing hoop",x-.064,x+.064,.851,.082,ochre if j in [1,5] else rust)
    # Open hexagonal-ish apertures cut through the mesh, keeping the skyline visible through the drum.
    cols,rows=18,22;v=[];f=[]
    for col in range(cols):
        for row in range(rows):
            if col in [7,8,9,10] and row in [6,7,8,9,10,11,12]:continue
            x0=-2.60+col*5.2/cols;x1=x0+5.2/cols
            a0=TAU*row/rows;a1=TAU*(row+1)/rows
            xc=(x0+x1)*.5;ac=(a0+a1)*.5
            outer=[(x0,a0),(x1,a0),(x1,a1),(x0,a1)]
            inner=[(xc+(x-xc)*.73,ac+(a-ac)*.72) for x,a in outer]
            idx=len(v)
            v.extend(drum(x,a,.86) for x,a in outer+inner)
            v.extend(drum(x,a,.844) for x,a in outer+inner)
            for k in range(4):
                q=(k+1)%4
                f.append((idx+4+k,idx+4+q,idx+q,idx+k))
                f.append((idx+8+k,idx+8+q,idx+12+q,idx+12+k))
                f.append((idx+4+q,idx+4+k,idx+12+k,idx+12+q))
    part("Punched sorting screen",v,f,oxide)
    for j in range(8):
        a=TAU*j/8
        bar("Internal flight",drum(-2.60,a,.77),drum(2.58,a+.13,.77),.138,.069,rust)
    for j in range(34):
        a=TAU*j/34
        bar("Ring gear tooth",drum(2.02,a,.95),drum(2.17,a,.95),.081,.079,steel,fine=True)
    lathe("Geared drive",(1.65,-1.09,1.20),(1,0,0),[(0,.27),(.065,.34),(.54,.34),(.62,.25)],teal,24,collision=True)
    for i in range(5):
        pipe("Gearcase cooling ring",(1.76+i*.08,-1.09,1.20),(1.78+i*.08,-1.09,1.20),.366,steel,24)
    box("Grouted drive base",(1.91,-1.10,-.06),(1.07,1.08,1.20),kit.stone,collision=True)
    box("Drive shoe",(1.94,-1.06,.72),(.87,.87,.37),rust,collision=True)
    plate("SCREEN   /   3",0,-.96,1.10,1.13,.24,teal)
    bar("Lower stringer",(-2.13,-.84,1.04),(2.13,-.84,1.04),.108,.117,rust)
    for x in [-.42,.42]:bar("Number board cleat",(x,-.93,1.08),(x,-.84,1.04),.043,.044,steel)


def launder():
    for x in [-2.20,.08,2.27]:
        for y in [-.67,.67]:
            foot(x,y,.11)
            bar("Trough leg",(x,y,.11),(x,y,.575-.09*x),.109,.12,oxide,collision=True)
        bar("Transverse beam",(x,-.78,.55-.09*x),(x,.78,.55-.09*x),.14,.13,steel)
    def bed(x,y):return .66-.092*x+.034*abs(y)
    xs=[-2.76,-1.29,.45,2.78]
    for j,(a,b) in enumerate(zip(xs,xs[1:])):
        for y1,y2,h1,h2 in [(-.70,.70,0,0),(-.86,-.70,.42,0),(.70,.85,0,.42)]:
            v=[(a,y1,bed(a,y1)+h1),(b,y1,bed(b,y1)+h1),(b,y2,bed(b,y2)+h2),(a,y2,bed(a,y2)+h2)]
            v+=[(x,y,z-.049) for x,y,z in v]
            part("Sloping launder pan",v,[(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)],
                 teal if j==0 else oxide,collision=True)
    for i in range(13):
        x=-2.46+i*.39
        a=(x-.13,-.69,bed(x-.13,-.69)+.043)
        b=(x+.13,.68,bed(x+.13,.68)+.043)
        bar("Classifier riffle",a,b,.059,.115,rust)
    for y in [-.85,.85]:
        bar("Folded pan rim",(-2.76,y,bed(-2.76,y)+.42),(2.78,y,bed(2.78,y)+.42),.061,.075,steel)
    rng=random.Random(78)
    for i in range(67):
        x=rng.uniform(-2.55,2.49);y=rng.uniform(-.64,.60);z=bed(x,y)+.005
        radius=rng.uniform(.035,.12);height=radius*rng.uniform(.5,1.2);phase=rng.random()*TAU
        vs=[(x+radius*cos(phase+j*TAU/5),y+radius*.68*sin(phase+j*TAU/5),z) for j in range(5)]
        vs += [(x+.57*radius*cos(phase+j*TAU/5+.23),y+.45*radius*sin(phase+j*TAU/5+.23),z+height) for j in range(5)]
        faces=[(j,(j+1)%5,(j+1)%5+5,j+5) for j in range(5)]+[(5,6,7,8,9)]
        part("Stranded concentrate",vs,faces,rock if i%6 else brass,fine=i>25)


if __name__=="__main__":
    destination=Path(sys.argv[-1]) if "--" in sys.argv else kit.OUT
    kit.build_collection([("TipperWagon",hopper_car),("TramStop",buffer),("RotaryScreen",screen),("WashLaunder",launder)],
                         HERE/"SortingYards.blend",destination)
