"""Dusk-opening wash trumpets, dry fruit and a seed bed in the south wash."""
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import author as kit
from author import part,TAU
from washes import limb,bark,heart
from exploration import ochre

surface="BO_DuskCorolla"
kit.mats[surface]=bpy.data.materials.new(surface)
kit.mats[surface].diffuse_color=(.73,.55,.67,1)
UP=Vector((0,0,1))


def painted(name,vertices,faces,coords,cell,fine=False,smooth=True):
    obj=part(name,vertices,faces,surface,fine=fine,smooth=smooth)
    uv=obj.data.uv_layers.active.data
    for loop in obj.data.loops:
        u,v=coords[loop.vertex_index]
        uv[loop.index].uv=((cell[0]+.015+.97*u)/2,1-(cell[1]+.015+.97*v)/2)
    return obj


def leaf(base,heading,length,width,lift,seed):
    rng=random.Random(seed)
    along=Vector((math.cos(heading),math.sin(heading),0))
    cross=Vector((-along.y,along.x,0))
    vs=[];uv=[];faces=[]
    for i in range(13):
        t=i/12
        halfwidth=width*(.028+.972*math.sin(math.pi*t**.81)**.83)
        centre=Vector(base)+along*t*length
        centre+=cross*(.08*length*math.sin(math.pi*t)*math.sin(seed+.5))
        centre.z+=length*(lift*t+.28*math.sin(math.pi*t)-.68*t*t)
        for j in range(5):
            f=(j-2)/2
            p=centre+cross*(f*halfwidth*(1+.038*math.sin(i*1.7+seed)))
            p.z+=abs(f)*halfwidth*.38-f*f*.017*t+.003*rng.uniform(-1,1)
            vs.append(p);uv.append((j/4,t))
        if i:
            for j in range(4):
                a=(i-1)*5+j
                faces.append((a,a+5,a+6,a+1))
    painted("Blue-grey lance leaf",vs,faces,uv,(1,0))


def rosette(origin,span,seed):
    rng=random.Random(seed);origin=Vector(origin)
    for i in range(14):
        ang=i*2.39996+rng.uniform(-.11,.11)
        size=rng.uniform(.72,1.03)*span*(1-.032*i)
        leaf(origin+UP*.005*i,ang,size,size*rng.uniform(.109,.149),.73+.020*i,seed+i)
    limb("Old root collar",[(origin.x,origin.y,origin.z-.185,.053*span),
          (origin.x,origin.y,origin.z+.025,.10*span),(origin.x,origin.y,origin.z+.112,.062*span)],seed,
          mat=bark,collision=True)


def bud(p,axis,length,seed,dry=False):
    p=Vector(p);axis=Vector(axis).normalized()
    u=axis.cross(Vector((0,1,0))).normalized();v=axis.cross(u)
    rows=[(0,.11),(.14,.18),(.40,.20),(.71,.125),(.94,.055),(1,.013)]
    n=30;vs=[];uv=[];faces=[]
    for z,r in rows:
        for j in range(n+1):
            a=TAU*j/n
            ridge=1+.18*math.cos(5*a+z*3)
            vs.append(p+length*(z*axis+r*ridge*(u*math.cos(a)+v*math.sin(a))));uv.append((j/n,z))
    for i in range(len(rows)-1):
        for j in range(n):
            a=i*(n+1)+j;faces.append((a,a+1,a+n+2,a+n+1))
    painted("Ribbed seed case" if dry else "Twisted flower bud",vs,faces,uv,(0,1) if dry else (1,0))


def flowering_plant():
    rosette((0,0,.035),.60,63)
    limb("Main flowering stem",[(0,0,-.04,.037),(-.112,.046,.25,.031),(-.127,.052,.475,.022),
         (-.045,.014,.685,.015),(0,0,.865,.013)],63,mat=heart,collision=True)
    for i,(a,b) in enumerate([((-.105,.047,.31),(-.36,.16,.55)),((-.115,.047,.475),(.16,.16,.713))]):
        mid=Vector(a).lerp(Vector(b),.59)+UP*.044
        limb("Bud pedicel",[(*a,.016),(*mid,.011),(*b,.007)],112+i,mat=heart)
        bud(b,(.34*(-1 if i==0 else 1),.16,.92),.155+i*.036,131+i)
        leaf(a,1.15+i*3.02,.25,.034,1.02,78+i)
    root=Vector((0,0,.855));axis=Vector((.24,-.22,.945)).normalized()
    u=axis.cross(Vector((0,1,0))).normalized();v=axis.cross(u)
    def radial(a):return u*math.cos(a)+v*math.sin(a)
    before=set(kit.kit.objects)
    # Five joined lobes flare from a deep tube. Each lobe shades into separate undulating petal margins.
    for petal in range(5):
        vs=[];uv=[];faces=[];cols=13
        for i in range(15):
            t=i/14
            radius=.016+.022*t+.21*t**2.45
            for j in range(cols):
                f=(j/(cols-1)-.5)*2
                angle=(petal+f*.514)*TAU/5+.12*t
                edge=.5+.5*math.cos(math.pi*f)
                r=radius*(1+.130*edge*t**2-.058*abs(f)*t)
                h=.20*t+.032*math.sin(math.pi*t)-.075*t**3+.052*edge*t**4
                h+=.010*math.sin(7*f+petal)*t**4
                vs.append(root+axis*h+radial(angle)*r)
                uv.append((j/(cols-1),t))
            if i:
                for j in range(cols-1):
                    k=(i-1)*cols+j
                    faces.append((k,k+cols,k+cols+1,k+1))
        painted("Pleated corolla lobe",vs,faces,uv,(0,0))
    for j in range(5):
        a=j*TAU/5+.4
        p=root+radial(a)*.007
        q=root+axis*(.17+.009*math.sin(a))+radial(a)*.035
        limb("Pale filament",[(*p,.0031),(*q,.0023)],102+j,mat="WG_BonePaint",fine=True)
        kit.lathe("Ochre anther",q,radial(a)+axis*.22,[(0,.003),(.006,.006),(.015,.006),(.022,.002)],ochre,10,fine=True)
    from trumpet_fold import folded_bud
    kit.kit["corolla_base"]=tuple(root)
    kit.kit["corolla_axis"]=tuple(axis)
    for obj in set(kit.kit.objects)-before:
        obj["motion_group"]="Corolla"
        folded_bud(obj,root,axis)


def spent_capsule(base, direction, length, spread, seed):
    """Five curled valves open away from a central column and expose the retained seeds."""
    base=Vector(base)
    axis=Vector(direction).normalized()
    across=axis.cross(Vector((0,1,0))).normalized()
    side=axis.cross(across)
    rng=random.Random(seed)
    for valve in range(5):
        vertices=[];faces=[];coords=[]
        bearing=valve*TAU/5+.09*rng.random()
        for i in range(11):
            t=i/10
            shell=.06+.25*math.sin(math.pi*t)**.83
            flare=spread*t*t
            for j in range(7):
                s=(j-3)/3
                angle=bearing+s*.55*(1-.8*t**4)
                radial=math.cos(angle)*across+math.sin(angle)*side
                p=base+length*(axis*(t-.39*flare)+radial*(shell+.47*flare-.024*s*s))
                vertices.append(p);coords.append((j/6,t))
            if i:
                for j in range(6):
                    a=(i-1)*7+j
                    faces.append((a,a+1,a+8,a+7))
        painted("Split seed-case valve",vertices,faces,coords,(0,1))
    tip=base+axis*(length*.77)
    limb("Seed-bearing column",[(*base,.011),(*tip,.008)],seed,mat=heart)
    for i in range(14):
        h=.25+.44*i/13
        a=i*2.39996
        radial=math.cos(a)*across+math.sin(a)*side
        p=base+axis*(length*h)+radial*.013
        seed_grain(p,radial+axis*.19,.029+rng.random()*.008)


def seed_grain(p,axis,length):
    axis=Vector(axis).normalized()
    across=axis.cross(UP).normalized()
    side=axis.cross(across)
    vs=[];uv=[];faces=[]
    for k,r in enumerate((.02,.24,.31,.24,.015)):
        for i in range(11):
            a=TAU*i/10
            vs.append(p+length*(axis*(k/4)+across*math.cos(a)*r+side*math.sin(a)*r*.52))
            uv.append((i/10,k/4))
        if k:
            for j in range(10):
                a=(k-1)*11+j
                faces.append((a,a+1,a+12,a+11))
    painted("Flattened dark seed",vs,faces,uv,(1,1),fine=True)


def fruiting_plant():
    rosette((0,0,.032),.41,113)
    crown=Vector((-.054,.018,.377))
    limb("Dry fruiting stalk",[(0,0,-.045,.025),(.039,.011,.149,.021),(*crown,.014)],131,mat=bark,collision=True)
    for i,(az,height,reach) in enumerate(((.58,.22,.12),(2.87,.33,.18),(5.13,.18,.16))):
        outward=Vector((math.cos(az),math.sin(az),0))
        tip=crown+outward*reach+UP*height
        bend=crown+outward*reach*.20+UP*height*.54
        limb("Fork below a capsule",[(*crown,.012),(*bend,.009),(*tip,.006)],132+i,mat=heart)
        if i==2:
            bud(tip,outward*.67+UP*.63,.157,55,True)
        else:
            spent_capsule(tip,outward*(.5-.15*i)+UP*.76,.183+.026*i,.79+.64*i,63+i)


def seed_rosettes():
    rosette((0,0,.032),.39,92)
    rosette((.30,.30,.025),.229,183)
    rosette((-.30,-.17,.018),.151,209)


if __name__=="__main__":
    dest=Path(sys.argv[-1]) if "--" in sys.argv else kit.OUT
    kit.build_collection([("WashTrumpet",flowering_plant),("WashSeedCapsules",fruiting_plant),
                          ("WashSeedlings",seed_rosettes)],HERE/"WashTrumpets.blend",dest)
