"""Blender-authored wash vegetation, driftwood and the old aquifer pump."""
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector, Matrix
HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import author as kit
from author import part, box, bar, pipe, path, foot, lathe, plate, steel, teal, rust, oxide, bone, olive, ivory, stone, TAU, cos, sin, pi

bark,heart,leaf,dead="WH_RootBark","TR_TimberFresh","HP_Succulent","TR_Timber"
for name,rgb in [(bark,(.32,.27,.18)),(heart,(.56,.47,.34)),(leaf,(.30,.41,.31)),(dead,(.47,.36,.22))]:
    m=bpy.data.materials.new(name);m.diffuse_color=(*rgb,1);kit.mats[name]=m

def limb(name,rings,seed,mat=bark,collision=False,fine=False):
    """Tapered, fluted longitudinal grain; radius varies continuously around the crotch."""
    pts=[Vector(p[:3]) for p in rings];n=12
    vs=[];dist=[0];ref=Vector((0,1,0))
    for i,(p,ring) in enumerate(zip(pts,rings)):
        v=(pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]).normalized()
        u=ref.cross(v)
        if u.length<.05: u=Vector((1,0,0)).cross(v)
        u.normalize();w=v.cross(u);ref=w
        if i: dist.append(dist[-1]+(pts[i]-pts[i-1]).length)
        for j in range(n):
            a=TAU*j/n
            r=ring[3]*(1+.11*sin(a*5+seed)+.055*cos(a*3+seed+i*.42))
            vs.append(p+r*(cos(a)*u+sin(a)*w))
    faces=[tuple(reversed(range(n)))]
    faces.extend((k*n+j,k*n+(j+1)%n,(k+1)*n+(j+1)%n,(k+1)*n+j)
                 for k in range(len(pts)-1) for j in range(n))
    faces.append(tuple(range(len(vs)-n,len(vs))))
    obj=part(name,vs,faces,mat,smooth=True,fine=fine,collision=collision)
    for f in list(obj.data.polygons)[1:-1]:
        i,j=divmod(f.index-1,n)
        circumference=max(.25,rings[i][3]*TAU)
        for loop,uv in zip(f.loop_indices,[(j/n*circumference,dist[i]),((j+1)/n*circumference,dist[i]),
                                            ((j+1)/n*circumference,dist[i+1]),(j/n*circumference,dist[i+1])]):
            obj.data.uv_layers.active.data[loop].uv=uv
    return obj

def twigs(start,heading,length,seed):
    rng=random.Random(seed)
    tip=Vector(start);d=Vector(heading).normalized();ortho=Vector((-d.y,d.x,.35)).normalized()
    for i in range(4):
        base=tip.copy()
        tip=base+d*length*(.24+rng.random()*.13)+ortho*length*(rng.random()-.45)*.17
        side=base+(d*.47+ortho*(-1 if i%2 else 1)*.62+Vector((0,0,.34)))*length*.45
        limb("Sun-bleached twig",[(*base,.026/(1+i*.35)),(*tip,.012/(1+i*.4))],seed+i,fine=True)
        limb("Broken fork",[(*base,.020/(1+i*.4)),(*side,.005)],seed+i+5,fine=True)

def snag():
    limb("Scoured trunk",[(0,0,-.8,.47),(-.10,-.03,.14,.48),(-.20,.05,.77,.31),
         (.05,.12,1.36,.28),(.46,.20,1.98,.22),(.79,.22,2.44,.14),
         (.91,.15,2.90,.078),(1.17,.26,3.29,.061)],1,collision=True)
    branches=[
        [(-.12,.08,.98,.26),(-.69,.20,1.52,.198),(-1.29,.30,1.72,.132),(-1.70,.57,2.11,.095),(-2.06,.62,2.27,.049)],
        [(-.50,.16,1.40,.18),(-.91,-.39,1.92,.11),(-1.01,-.52,2.48,.068),(-1.36,-.43,2.87,.034)],
        [(.23,.15,1.72,.18),(.85,-.13,1.85,.138),(1.52,-.27,1.80,.093),(2.08,-.21,2.13,.065),(2.58,-.28,2.18,.028)],
        [(.65,.25,2.28,.124),(.74,.72,2.55,.095),(.62,1.03,2.91,.061),(.82,1.22,3.10,.033)],
        [(-1.38,.37,1.80,.079),(-1.67,.02,1.97,.058),(-2.22,-.10,1.89,.045)],
        [(1.62,-.25,1.87,.073),(1.94,-.65,2.19,.051),(2.12,-.78,2.63,.029)],
    ]
    for i,seg in enumerate(branches):
        limb("Wind-split bough",seg,i+3,collision=i in (0,2))
        tip=Vector(seg[-1][:3]);d=tip-Vector(seg[-2][:3]);twigs(tip,d,.66,i+19)
    for i in range(7):
        a=i*TAU/7+.19
        limb("Exposed root buttress",[(0,0,.46,.23),(.43*cos(a),.43*sin(a),.12,.18),
             (1.04*cos(a+.11),1.04*sin(a+.11),.07,.10),(1.72*cos(a-.07),1.72*sin(a-.07),-.20,.055)],i)
    for j in range(5):
        a=j*TAU/5
        limb("Splintered crown",[(1.17+.039*cos(a),.26+.039*sin(a),3.27,.027),
             (1.20+.038*cos(a),.27+.042*sin(a),3.32+.10*(j%3),.006)],j,mat=heart,fine=True)

def drift():
    limb("Flood-thrown bole",[(-2.80,-.32,-.09,.18),(-2.22,-.20,.26,.29),(-1.19,-.26,.38,.26),
         (-.18,.04,.30,.27),(.78,.05,.29,.19),(1.60,.20,.48,.13),(2.39,.37,.50,.066)],7,collision=True)
    for i in range(9):
        a=i*TAU/9
        limb("Upended root fan",[(-2.12,-.18,.24,.17),(-2.36,-.18+.30*cos(a),.33+.30*sin(a),.108),
             (-2.67+.05*cos(a),-.18+.65*cos(a),.40+.62*sin(a),.072),
             (-2.84-.19*cos(a),-.18+.89*cos(a+.20),.37+.94*sin(a+.1),.029)],8+i)
    for j,seg in enumerate([
        [(-.95,-.23,.35,.15),(-.77,-.63,.53,.12),(-.41,-1.03,.82,.072),(.05,-1.28,1.04,.036)],
        [(.44,.06,.31,.13),(.80,.52,.65,.094),(1.04,.74,1.18,.045)],
        [(1.12,.10,.37,.11),(1.59,-.15,.56,.072),(1.88,-.45,.51,.032)]
    ]): limb("Snapped side limb",seg,j+1,collision=j==0)
    for j in range(4):
        limb("Flame of bare heartwood",[(2.15,.33+.027*j,.48,.041),(2.55+.1*cos(j),.36+.03*j,.46+.06*j,.006)],j,mat=heart,fine=True)

def rosette(x,y,scale,seed,stalk=False):
    rng=random.Random(seed)
    limb("Root crown",[(x,y,-.40,scale*.13),(x,y,.11*scale,.13*scale),(x,y,.26*scale,.081*scale)],seed,
         mat=dead,collision=True)
    for i in range(37):
        angle=i*2.39996+rng.uniform(-.11,.11)
        height=scale*(.28+.59*i/37+rng.random()*.15)
        reach=scale*(.90-.63*i/37)*rng.uniform(.90,1.12)
        width=scale*rng.uniform(.042,.087)
        vv=[]
        for k in range(8):
            t=k/7
            rr=.053*scale+reach*(.47*t+.53*t*t)
            z=.12*scale+height*(sin(t*pi*.7)*(.91+.09*t))
            folded=width*(.13+.87*sin(pi*(.85*t+.1))**.64)*(1-t*.84)
            for j in [-1,0,1]:
                bend=.11*sin(t*pi+seed)
                vv.append((x+rr*cos(angle+bend)-j*folded*sin(angle),
                           y+rr*sin(angle+bend)+j*folded*cos(angle),
                           z+(1-abs(j))*.38*folded))
        faces=[(k*3+j,k*3+j+3,k*3+j+4,k*3+j+1) for k in range(7) for j in range(2)]
        m=dead if i<6 else leaf
        part("Keeled blade",vv,faces,m,smooth=True)
        part("Blade underside",vv,[tuple(reversed(f)) for f in faces],m,smooth=True)
    if stalk:
        limb("Spent flowering stalk",[(x,y,.15,.059),(x+.05,y,.87,.047),(x+.06,y+.04,1.51,.038),
             (x+.17,y+.06,2.18,.025),(x+.25,y+.06,2.58,.015)],seed,mat=dead)
        for k in range(15):
            z=1.36+k*.077;a=k*2.399;w=(1-k/18)*.27
            base=(x+.055+.11*(k/15),y+.04,z)
            tip=(base[0]+w*cos(a),base[1]+w*sin(a),z+.14)
            limb("Seed fork",[(*base,.021),(*tip,.012)],k,mat=dead)
            lathe("Dry seed capsule",tip,(cos(a)*.4,sin(a)*.4,1),[(0,.018),(.050,.046),(.112,.035),(.147,.009)],dead,8)

def bloom():
    rosette(0,0,1.16,3,True)
    rosette(.71,.37,.62,11)
    rosette(-.61,-.32,.45,12)

def nurse():
    # Juvenile rosettes collect on the sheltered side of a partly buried ledge.
    kit.windstone(-.49,.41,2.28,1.48,.49,.21,6)
    for x,y,s,k in [(.52,-.21,.71,9),(-.28,-.63,.48,15),(1.09,.10,.43,21),(.20,.31,.35,28)]:
        rosette(x,y,s,k)

def windpump():
    # A lightly braced multiblade wind wheel drives the reciprocating rod through a rocker.
    for x in [-1.14,1.14]:
        for y in [-1.13,1.13]:
            foot(x,y)
            bar("Tower leg",(x,y,.24),(x*.22,y*.22,5.96),.115,.13,olive,collision=True)
    for k in range(4):
        h=.46+k*1.30
        span=1.12*(1-(h-.24)/5.72*.78)
        nextspan=span-.19
        for side in [-1,1]:
            bar("Frame girt",(-span,side*span,h),(span,side*span,h),.059,.07,steel)
            bar("Frame girt",(side*span,-span,h),(side*span,span,h),.059,.07,steel)
            bar("Frame bracing",(-side*span,side*span,h),(side*nextspan,side*nextspan,h+1.30),.052,.052,rust)
            bar("Frame bracing",(side*span,side*span,h),(side*nextspan,-side*nextspan,h+1.30),.052,.052,rust)
    for k in range(15):
        h=.34+k*.33;span=1.12*(1-(h-.24)/5.72*.78)
        bar("Access rung",(-.22,-span,h),(.22,-span,h),.042,.044,steel,fine=True)
    for x in [-.22,.22]:bar("Ladder rail",(x,-1.16,.21),(x,-.36,5.33),.053,.055,steel)
    z=6.48
    lathe("Gear head",(0,0,5.86),(0,0,1),[(0,.31),(.19,.31),(.22,.41),(.55,.41),(.75,.28)],teal)
    pipe("Rotor shaft",(0,.18,z),(0,-.71,z),.139,steel)
    fixed=set(kit.kit.objects)
    for radius in [.66,1.98]:
        path("Windwheel tie ring",[(radius*cos(a*TAU/60),-.54,z+radius*sin(a*TAU/60)) for a in range(61)],.030,rust)
    for j in range(18):
        a=j*TAU/18
        bar("Wheel spoke",(0,-.55,z),(1.98*cos(a),-.55,z+1.98*sin(a)),.055,.065,steel)
        if j in (2,3,11):continue
        vs=[]
        for k in range(6):
            r=.70+.25*k
            for t in range(5):
                theta=a+(t/4-.28)*TAU/18*.82
                vs.append((r*cos(theta),-.64+.18*sin(t*pi/8)+.09*k/5,z+r*sin(theta)))
        faces=[(5*k+t,5*k+t+5,5*k+t+6,5*k+t+1) for k in range(5) for t in range(4)]
        mat=bone if j%5 else oxide
        part("Cupped windwheel vane",vs,faces,mat)
        part("Vane reverse",vs,[tuple(reversed(f)) for f in faces],mat)
    # The hub, rear crank and wheel share a shaft through the fixed gear head.
    lathe("Front hub cap",(0,-.54,z),(0,-1,0),[(0,.25),(.17,.25),(.22,.20),(.25,.11)],oxide)
    pipe("Rear spindle",(0,.22,z),(0,.53,z),.11,steel)
    lathe("Crank boss",(0,.47,z),(0,1,0),[(0,.17),(.09,.17),(.12,.13)],oxide)
    bar("Crank throw",(0,.53,z-.078),(0,.53,z+.25),.115,.088,oxide)
    pipe("Crank pin",(0,.51,z+.24),(0,.72,z+.24),.065,bone)
    for obj in set(kit.kit.objects)-fixed:obj["motion_group"]="Wheel"
    fixed=set(kit.kit.objects)
    # 240 mm throw, 1.20 m eye-to-eye. The lower wrist runs in a fixed guide.
    wrist=z+.24-1.20
    bar("Forged pitman",(0,.635,wrist+.05),(0,.635,z+.19),.078,.076,bone)
    for h in (wrist,z+.24):
        lathe("Rod eye",(0,.575,h),(0,1,0),[(0,.078),(.014,.106),(.111,.106),(.124,.079)],oxide,24)
        pipe("Eye keeper",(0,.697,h),(0,.721,h),.058,steel,16)
    for obj in set(kit.kit.objects)-fixed:obj["motion_group"]="Link"
    fixed=set(kit.kit.objects)
    pipe("Polished pump stem",(0,0,.09),(0,0,wrist),.055,bone)
    bar("Crosshead bridge",(0,0,wrist),(0,.635,wrist),.096,.105,teal)
    lathe("Rod collar",(0,0,wrist-.22),(0,0,1),[(0,.077),(.054,.077),(.067,.064)],oxide,24)
    pipe("Wrist pin",(0,.547,wrist),(0,.725,wrist),.048,steel,16)
    for obj in set(kit.kit.objects)-fixed:obj["motion_group"]="Slide"
    for h in (1.30,4.90):
        lathe("Guide bushing",(0,0,h),(0,0,1),[(0,.099),(.04,.14),(.10,.14),(.13,.099)],steel,24)
        span=1.12*(1-(h-.24)/5.72*.78)
        bar("Guide stay",(-span,span,h),(0,0,h+.06),.054,.064,olive)
    for x in [-.10,.10]:bar("Tail boom",(x,.10,z-.12),(x*.40,2.35,z+.12),.065,.085,rust)
    vv=[(0,1.63,z+.02),(0,2.19,z+.73),(0,2.95,z+.88),(0,2.74,z-.18),(0,2.08,z-.27)]
    part("Tail rudder",vv,[(0,1,2,3,4)],teal);part("Tail reverse",vv,[(4,3,2,1,0)],teal)
    lathe("Wellhead",(0,0,-.62),(0,0,1),[(0,.57),(.88,.57),(.91,.65),(1.03,.65),(1.07,.38),(1.32,.38)],oxide,32,collision=True)
    path("Delivery elbow",[(0,0,.37),(.54,0,.37),(.79,0,.34),(.93,0,.21),(1.03,0,-.2)],.15,teal)

def lamp():
    bulb="SS_FestoonBulb"
    mat=bpy.data.materials.new(bulb);mat.diffuse_color=(.98,.82,.61,1);kit.mats[bulb]=mat
    for j in range(3):
        a=j*TAU/3
        bar("Folding tripod leg",(.35*cos(a),.35*sin(a),-.22),(.066*cos(a),.066*sin(a),.65),.064,.058,olive,collision=True)
        bar("Tripod spreader",(.25*cos(a),.25*sin(a),.19),(0,0,.33),.039,.039,steel)
    lathe("Stand",(0,0,.24),(0,0,1),[(0,.071),(.38,.071),(.44,.093),(.49,.093),(.51,.056),(1.05,.056)],steel,16)
    lathe("Ballast and socket",(0,0,1.25),(0,0,1),[(0,.095),(.07,.19),(.18,.19),(.21,.153)],teal)
    lathe("Frosted lamp barrel",(0,0,1.45),(0,0,1),[(0,.112),(.045,.14),(.265,.14),(.327,.112)],bulb,24)
    for j in range(8):
        a=j*TAU/8
        path("Wire lamp cage",[(.14*cos(a),.14*sin(a),1.43),(.175*cos(a),.175*sin(a),1.49),
             (.175*cos(a),.175*sin(a),1.74),(.137*cos(a),.137*sin(a),1.79)],.012,steel)
    for h in [1.53,1.70]:
        path("Cage hoop",[(.175*cos(j*TAU/24),.175*sin(j*TAU/24),h) for j in range(25)],.010,steel,fine=True)
    lathe("Lamp hood",(0,0,1.77),(0,0,1),[(0,.235),(.044,.239),(.09,.15),(.13,.085)],olive,24)
    path("Carry bail",[(-.15,0,1.80),(-.16,0,1.98),(-.105,0,2.05),(.105,0,2.05),(.16,0,1.98),(.15,0,1.80)],.019,rust)
    box("Cell pack",(.13,.02,.37),(.225,.23,.36),teal)
    path("Power lead",[(.15,.03,.52),(.19,.03,.71),(.13,.01,.92),(.07,.01,1.14),(.1,.01,1.36)],.021,kit.rubber)

if __name__=="__main__":
    destination=Path(sys.argv[-1]) if "--" in sys.argv else kit.OUT
    kit.build_collection([("WashSnag",snag),("Floodwood",drift),("SpentRosettes",bloom),
        ("NurseLedge",nurse),("AquiferWindpump",windpump),("FieldLamp",lamp)],HERE/"Washlands.blend",destination)
