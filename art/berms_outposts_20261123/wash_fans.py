"""Pleated fan palms rooted in the alluvium behind the North Wash culvert."""
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import author as kit
from author import part
from washes import limb, bark, dead, heart

surface="BO_WashFan"
kit.mats[surface]=bpy.data.materials.new(surface)
kit.mats[surface].diffuse_color=(.42,.52,.34,1)
UP=Vector((0,0,1))


def skin(name,verts,faces,uvs,region,fine=False,smooth=False):
    obj=part(name,verts,faces,surface,fine=fine,smooth=smooth)
    uv=obj.data.uv_layers.active.data
    left,top=region
    for loop in obj.data.loops:
        u,v=uvs[loop.vertex_index]
        uv[loop.index].uv=((left+.012+.976*u)*.5,1-(top+.012+.976*v)*.5)
    return obj


def fan(origin,heading,elevation,length,width,seed,old=False):
    rng=random.Random(seed)
    outward=Vector((math.cos(heading),math.sin(heading),0))
    across=Vector((-outward.y,outward.x,0))
    axis=outward*math.cos(elevation)+UP*math.sin(elevation)
    normal=across.cross(axis).normalized()
    # A stiff petiole gives way to a spreading accordion. The outside rays droop first.
    root=Vector(origin)
    wrist=root+axis*length*.36
    wrist.z+=.047*length
    limb("Fan petiole",[(*root,.030*length),(*root.lerp(wrist,.5),.022*length),(*wrist,.013*length)],seed,mat=dead if old else bark)
    points=[];faces=[];uv=[]
    blades=19
    for blade in range(blades):
        f0=(blade/blades-.5)*2
        f1=((blade+1)/blades-.5)*2
        phase=seed*.213
        tip_length=rng.uniform(.90,1.02)-(0.18 if old and blade%8==1 else 0)
        start=len(points)
        for i,t in enumerate((0,.34,.66,.87,1.0)):
            for j,frac in enumerate((f0,(f0+f1)/2,f1)):
                # Neighbouring panels share the inner pleat; the outer cuts open to narrow ribbons.
                k=frac if t<=.66 else frac+((f0+f1)*.5-frac)*((t-.66)/.34)**1.55*.90
                a=k*width
                ray=axis*math.cos(a)+across*math.sin(a)
                span=length*.81*t*(1-.165*abs(k)**1.8)
                if i>2:span*=1+(tip_length-1)*(t-.66)/.34
                v=wrist+ray*span
                v+=normal*(.045*length*math.sin(math.pi*t*.87)*(1 if j==1 else -.25))
                v.z-=length*(.11+(.20 if old else .035)+.18*abs(k))*(t**2.7)
                v+=across*(.032*length*math.sin(phase+frac*3)*t*t)
                points.append(v)
                uv.append(((j/2+.10*math.sin(phase))* .80+.10,t))
            if i:
                for j in range(2):
                    a0=start+(i-1)*3+j
                    faces.append((a0,a0+1,a0+4,a0+3))
    return skin("Dry hanging fan" if old else "Pleated waxy fan",points,faces,uv,(int(old),0))


def drupe(name,p,radius,seed):
    verts=[];uv=[];faces=[]
    rings,steps=12,20
    for i in range(rings+1):
        angle=math.pi*i/rings
        z=math.cos(angle)
        for j in range(steps+1):
            a=math.tau*j/steps
            r=radius*(.82-.11*z)*max(.002,math.sin(angle))*(1+.032*math.sin(3*a+seed))
            verts.append((p.x+r*math.cos(a),p.y+r*math.sin(a),p.z+radius*z))
            uv.append((j/steps,i/rings))
    for i in range(rings):
        for j in range(steps):
            a=i*(steps+1)+j
            faces.append((a,a+steps+1,a+steps+2,a+1))
    skin(name,verts,faces,uv,(0,1),smooth=True)


def split_fruit(p,radius,angle,seed):
    # The shell lies on its broad side. Its torn lip exposes a seed seated in a shallow cup.
    p=Vector(p)
    along=Vector((math.cos(angle),math.sin(angle),.13)).normalized()
    side=Vector((-math.sin(angle),math.cos(angle),-.14)).normalized()
    vertical=along.cross(side).normalized()
    n=36
    def point(a,r,z):
        return p+radius*(along*(1.12*math.cos(a)*r)+side*(.80*math.sin(a)*r)+vertical*z)
    shell=[];uv=[];faces=[]
    for row in range(7):
        h=row/6
        for j in range(n+1):
            a=j*math.tau/n
            torn=.055*math.sin(5*a+seed)+.034*math.sin(11*a)
            shell.append(point(a,max(.005,math.sin(h*math.pi/2)),.57-.57*math.cos(h*math.pi/2)+torn*h**4))
            uv.append((j/n,1-h*.69))
            if row and j:
                k=row*(n+1)+j
                faces.append((k-n-2,k-n-1,k,k-1))
    skin("Split skin",shell,faces,uv,(0,1),smooth=True)
    flesh=[];uv=[];faces=[]
    for k,(r,h) in enumerate([(1,.57),(.92,.59),(.73,.56),(.42,.38),(.34,.33)]):
        for j in range(n):
            a=math.tau*j/n
            torn=(.055*math.sin(5*a+seed)+.034*math.sin(11*a))*r**6
            flesh.append(point(a,r,h+torn))
            uv.append((.5+.49*r*math.cos(a),.5+.49*r*math.sin(a)))
            if k:
                q=(k-1)*n+j
                nxt=(k-1)*n+(j+1)%n
                faces.append((q,nxt,nxt+n,q+n))
    skin("Exposed fibrous flesh",flesh,faces,uv,(1,1),smooth=True)
    # An oval, dimpled kernel carries the longitudinal groove of the seed.
    verts=[];faces=[]
    for k in range(9):
        t=k*math.pi/8
        for j in range(16):
            a=math.tau*j/16
            f=max(.005,math.sin(t))
            notch=.18*math.exp(-((math.sin(a))/.25)**2) if math.cos(a)>.5 else 0
            v=p+radius*(along*.51*math.cos(t)+side*.245*f*math.sin(a)+vertical*(.45+(.22-notch)*f*math.cos(a)))
            verts.append(v)
            if k:
                q=(k-1)*16+j;nxt=(k-1)*16+(j+1)%16
                faces.append((q,q+16,nxt+16,nxt))
    part("Dimpled brown kernel",verts,faces,bark,smooth=True)



def bunch(base,scale,seed):
    rng=random.Random(seed)
    root=Vector(base);d=Vector((.15,-.20,-.69))*scale
    elbow=root+Vector((.22,-.21,.10))*scale
    end=elbow+d
    limb("Hanging fruit stem",[(*root,.024*scale),(*elbow,.023*scale),(*end,.011*scale)],seed,mat=dead)
    for i in range(11):
        a=i*2.39996+seed
        fork=elbow.lerp(end,.15+.80*i/11)
        tip=fork+Vector((.16*math.cos(a),.16*math.sin(a),-.16))*scale
        limb("Fruit pedicel",[(*fork,.012*scale),(*tip,.007*scale)],seed+i,mat=dead)
        r=rng.uniform(.060,.085)*scale
        drupe("Amber fruit",tip-UP*(r*.82),r,i+seed)


def trunk(rings,seed,leafsize,count):
    limb("Fibrous palm trunk",rings,seed,collision=True)
    rng=random.Random(seed)
    # Remains of broken leaf bases spiral up the exposed stem.
    centres=list(map(lambda row:Vector(row[:3]),rings))
    distances=[0]
    for a,b in zip(centres,centres[1:]):distances.append(distances[-1]+(b-a).length)
    points=[];faces=[]
    for i in range(int(distances[-1]*22)):
        h=.11+i/22
        if h>distances[-1]-.11:break
        k=next(j for j in range(len(distances)-1) if h<=distances[j+1])
        t=(h-distances[k])/(distances[k+1]-distances[k])
        c=centres[k].lerp(centres[k+1],t)
        r=rings[k][3]*(1-t)+rings[k+1][3]*t
        a=i*2.39996
        e=Vector((math.cos(a),math.sin(a),0));s=UP.cross(e)
        idx=len(points)
        points.extend([c+e*r*.83-s*r*.61,c+e*(r+.018)-UP*.035,c+e*r*.83+s*r*.61,
                       c+e*(r+.065*leafsize)+UP*(.14*leafsize)+s*r*.08])
        faces.extend([(idx,idx+1,idx+3),(idx+1,idx+2,idx+3)])
    part("Old petiole heels",points,faces,dead)
    crown=centres[-1]
    for i in range(count):
        t=i/(count-1)
        old=t<.28
        angle=i*2.39996+seed+rng.uniform(-.16,.16)
        pitch=math.radians(-65+144*t+rng.uniform(-5,5))
        root=crown-UP*(1-t)*.31*leafsize
        fan(root,angle,pitch,leafsize*(.72+.30*math.sin(math.pi*t))*
            rng.uniform(.91,1.08),rng.uniform(.81,1.09),seed*53+i,old)
    return crown


def stand():
    crown=trunk([(.0,0,-.50,.34),(-.04,.07,.13,.35),(.09,.07,1.23,.25),
        (.39,.03,2.69,.204),(.81,-.13,3.83,.19),(1.02,-.26,4.48,.18)],27,1.94,30)
    bunch(crown+Vector((.08,-.13,-.44)),1.35,15)
    bunch(crown+Vector((-.23,.02,-.40)),1.12,4)
    trunk([(-.56,.36,-.51,.23),(-.62,.43,.14,.24),(-.71,.58,1.10,.176),
        (-1.13,.68,2.12,.141),(-1.35,.61,2.75,.131)],13,1.48,23)


def seedlings():
    for x,y,r,seed in [(0,0,.88,8),(.74,.33,.48,19),(-.37,.56,.29,11)]:
        crown=Vector((x,y,.13*r))
        limb("Seedling butt",[(*Vector((x,y,-.35)),.14*r),(*crown,.11*r)],seed,collision=True)
        for i in range(8):
            fan(crown,i*2.39996+seed,math.radians(16+i*8),r*(.9+.15*math.sin(i)),.58+i*.025,seed*9+i,i==0)


def windfall():
    pts=[(-.49,.17,-.07,.043),(-.35,.06,.12,.036),(.01,-.10,.133,.023),(.42,-.18,.042,.014)]
    limb("Broken fruit stem",pts,29,mat=dead,collision=True)
    for i,(x,y,r) in enumerate([(-.35,.035,.10),(-.18,-.08,.086),(.06,-.04,.101),(.29,-.14,.085),(.14,.12,.087)]):
        drupe("Bruised windfall",Vector((x,y,r*.85)),r,i+61)
        limb("Short fruit stalk",[(x,y,r*1.79,.010),(x+.014,y-.011,r*1.93,.007)],i,mat=dead,fine=True)
    split_fruit((-.155,-.30,.017),.13,.36,4)
    split_fruit((.114,-.31,.018),.105,-.48,17)
    fan((.10,.11,.032),.59,.16,.79,.91,15,True)


if __name__=="__main__":
    destination=Path(sys.argv[-1]) if "--" in sys.argv else kit.OUT
    kit.build_collection([("WashFanPalms",stand),("WashFanSeedlings",seedlings),("WashFanWindfall",windfall)],
                         HERE/"WashFans.blend",destination)
