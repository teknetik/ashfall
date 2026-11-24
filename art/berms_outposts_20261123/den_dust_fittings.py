"""A missing extraction hood and a roll-out collector beneath the wash cyclone."""
import math
from mathutils import Vector
from author import bar,box,ivory,label,lathe,part,path,pipe,rubber,rust,steel,teal
from exploration import brass,ochre,wood

UP=Vector((0,0,1))


def oblong(name,centres,sizes,material,closed=True,solid=False):
    line=[Vector(p) for p in centres]
    pts=[]
    for i,(p,(w,h)) in enumerate(zip(line,sizes)):
        direction=(line[min(i+1,len(line)-1)]-line[max(i-1,0)]).normalized()
        side=UP.cross(direction)
        if side.length<.01:side=Vector((1,0,0))
        side.normalize()
        up=direction.cross(side)
        for u,v in ((-1,-1),(1,-1),(1,1),(-1,1)):
            pts.append(p+side*u*w/2+up*v*h/2)
    faces=[(i*4+j,i*4+(j+1)%4,i*4+4+(j+1)%4,i*4+4+j)
           for i in range(len(line)-1) for j in range(4)]
    if closed:faces.extend([(3,2,1,0),tuple(range(len(pts)-4,len(pts)))])
    part(name,pts,faces,material,collision=solid)


def takeoff():
    # Coordinates run from the cyclone flange to the far lip of the installed H 04 hopper.
    route=[(1.357,.85,4.94),(2.03,.85,4.94),(2.34,.91,4.93),(2.62,1.09,4.91),
           (2.87,1.39,4.87),(3.14,1.77,4.82),(3.46,2.25,4.69),(3.62,2.49,4.53)]
    oblong("Folded steel extraction trunk",route,[(.58,.67)]*len(route),teal,solid=True)
    for i in (1,3,5,6):
        p=Vector(route[i]);d=(Vector(route[i+1])-Vector(route[i-1])).normalized()
        oblong("Riveted flange",[p-d*.038,p+d*.038],[(.657,.748)]*2,rust)
        side=UP.cross(d).normalized()
        for s in (-1,1):
            for t in (-1,1):
                v=p+side*s*.301+UP*t*.326
                pipe("Flange stud",v-d*.061,v+d*.062,.018,steel,8,fine=True)
    # The wide side-draft opening faces the charge entering the hopper. The underside stays open.
    corner=[(3.29,2.28,4.55),(3.81,2.04,4.55),(4.01,2.59,4.55),(3.49,2.82,4.55)]
    mouth=[(3.13,2.14,3.59),(4.69,1.50,3.78),(5.24,2.84,3.78),(3.59,3.54,3.59)]
    verts=corner+mouth
    centre=Vector((3.87,2.53,4.1))
    inner=[]
    for p in verts:
        q=Vector(p)
        q.x+=(centre.x-q.x)*.045
        q.y+=(centre.y-q.y)*.045
        inner.append(q)
    verts+=inner
    for i in range(4):
        j=(i+1)%4
        faces=[(i,i+4,j+4,j),(i+8,j+8,j+12,i+12),(i+4,i+12,j+12,j+4)]
        part("Sheet-metal bell mouth",verts,faces,ochre if i==1 else rust,collision=True)
        bar("Hem on skirt",mouth[i],mouth[j],.061,.061,steel)
    for x,y,mx,my in [(2.70,1.99,3.13,2.14),(2.00,3.85,3.59,3.54)]:
        box("Steel shoe",(x,y,-.07),(.316,.316,.43),rust,collision=True)
        bar("Hood standard",(x,y,.14),(x,y,3.62),.093,.093,teal,collision=True)
        bar("Hood cantilever",(x,y,3.58),(mx,my,3.59),.104,.094,steel)
        bar("Knee brace",(x,y,3.02),(mx,my,3.57),.068,.074,rust)
    bar("Lateral stay",(2.70,1.99,3.01),(2.00,3.85,3.54),.051,.054,steel)


def skip():
    # A low four-caster skip rolls between the legs of the separator.
    for x in (-.43,.43):
        for y in (-.36,.36):
            lathe("Cast wheel",(x-.052,y,.159),(1,0,0),[(0,.112),(.013,.145),(.031,.155),(.077,.155),(.095,.139)],rubber,24)
            pipe("Hub",(x-.073,y,.159),(x+.072,y,.159),.054,brass,12)
            for side in (-1,1):
                bar("Fork plate",(x+side*.067,y,.158),(x+side*.067,y+.048,.294),.024,.049,steel)
    box("Underpan",(0,0,.314),(1.11,.91,.092),steel,collision=True)
    rings=[(.36,.51,.41),(.57,.56,.43),(1.005,.590,.472)]
    for i in range(4):
        verts=[]
        for z,wx,wy in rings:
            corners=[(-wx,-wy),(wx,-wy),(wx,wy),(-wx,wy)]
            for j in (i,(i+1)%4):verts.append((*corners[j],z))
        verts += [(x*.967,y*.967,z) for x,y,z in verts]
        part("Galvanised bin side",verts,[(0,1,3,2),(2,3,5,4),(6,8,9,7),(8,10,11,9),(4,5,11,10)],teal,collision=True)
        bar("Folded rim",verts[4],verts[5],.036,.042,steel)
        bar("Repaired bin corner",verts[0],verts[4],.045,.046,rust)
    # Fine pale dust lies in a shallow asymmetric cone directly below the rotary discharge.
    mat="BermsVarietyRock"
    verts=[(-.074,.069,.984)]
    n=42
    for ring in range(1,8):
        t=ring/7
        for i in range(n):
            a=math.tau*i/n
            x=(-.074*(1-t)+.55*t*math.copysign(abs(math.cos(a))**.48,math.cos(a)))
            y=(.069*(1-t)+.43*t*math.copysign(abs(math.sin(a))**.48,math.sin(a)))
            verts.append((x,y,.979-.214*t**.72+.019*t*math.sin(a*8+t*5)+.011*math.sin(a*3)))
    faces=[(0,1+i,1+(i+1)%n) for i in range(n)]
    for k in range(6):
        for i in range(n):
            a=1+k*n+i;b=1+k*n+(i+1)%n
            faces.append((a,a+n,b+n,b))
    part("Heap of collected fines",verts,faces,mat,smooth=True)
    path("Tubular pull rail",[(-.40,-.44,.79),(-.40,-.60,.93),(-.35,-.63,.99),
         (.35,-.63,.99),(.40,-.60,.93),(.40,-.44,.79)],.027,rust)
    box("Tare plate",(0,-.462,.690),(.48,.035,.164),ochre)
    label("TARE   28",(0,-.486,.691),.40,steel)
