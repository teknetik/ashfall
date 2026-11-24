"""A washed-out crossing and wind-shaped vegetation for the dry drainage lines."""
import math
import random
import sys
from pathlib import Path

from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import author as kit
from author import bar, box, part, pipe, rock, rust, steel, stone
from washes import bark, dead, leaf, limb

TAU = math.tau


def cobble(x, y, length, width, height, bearing, seed, solid):
    """Broad upstream face and a tilted bedding plane on one rounded stone."""
    rng = random.Random(seed)
    sections = 8
    offsets = [rng.uniform(-.095, .095) for _ in range(sections)]
    widths = [rng.uniform(.85, 1.13) for _ in range(sections)]
    verts = []
    for z, spread in [(-.38, .81), (.24, 1), (.76, .74)]:
        for j in range(sections):
            angle = TAU * j / sections + offsets[j]
            a = .5 * length * math.cos(angle) * spread * widths[j]
            b = .5 * width * math.sin(angle) * spread * widths[j]
            verts.append((x+a*math.cos(bearing)-b*math.sin(bearing),
                          y+a*math.sin(bearing)+b*math.cos(bearing),
                          height*(z+.14*math.cos(angle+.49)+rng.uniform(-.085,.085))))
    faces = [(i*sections+j, i*sections+(j+1)%sections,
              (i+1)*sections+(j+1)%sections, (i+1)*sections+j)
             for i in range(2) for j in range(sections)]
    crest=len(verts)
    verts.append((x-length*.09,y+width*.035,height*.94))
    faces.extend((2*sections+j,2*sections+(j+1)%sections,crest) for j in range(sections))
    part("Water-worn stone",verts,faces,rock,collision=solid)


def culvert():
    # The crowns survive above the road fill. A broken apron leaves the corrugations exposed.
    for index, x in enumerate((-.89, .89)):
        rings, sectors = 39, 32
        verts, faces = [], []
        for i in range(rings):
            along = i / (rings - 1)
            for j in range(sectors):
                angle = TAU * j / sectors
                y = -1.77 + 3.72 * along
                if index == 0:
                    y += .38 * (1 - along)**5 * math.cos(3 * angle + .5)
                radius = .805 + .043 * math.cos(i * math.pi / 2)
                flatten = 1 - (.17 if index == 0 else .04) * max(0, math.cos(angle))**2 * (1-along)**2
                verts.append((x + math.sin(angle) * radius, y, .47 + math.cos(angle) * radius * flatten))
        for i in range(rings-1):
            for j in range(sectors):
                a=i*sectors+j
                b=i*sectors+(j+1)%sectors
                faces.append((a,b,b+sectors,a+sectors))
        part("Galvanised corrugated bore",verts,faces,steel,collision=True)
        # The rolled cut edge and inner-facing shell are visible looking into the mouth.
        inside=[(x+(vx-x)*.976,vy,.47+(vz-.47)*.976) for vx,vy,vz in verts]
        part("Oxidised bore lining",inside,[tuple(reversed(f)) for f in faces],rust)
        rim=verts[:sectors]+inside[:sectors]
        part("Exposed culvert rim",rim,[(j,j+sectors,(j+1)%sectors+sectors,(j+1)%sectors) for j in range(sectors)],rust)
    rng=random.Random(715)
    for j in range(27):
        side=-1 if j%2 else 1
        y=rng.uniform(-1.6,1.9)
        x=side*rng.uniform(1.75,2.22)
        cobble(x,y,rng.uniform(.65,1.35),rng.uniform(.55,.95),rng.uniform(.36,.92),rng.uniform(-.5,.5),j, j%4==0)
    # Broken surfacing is supported by the two pipes, with hand-packed shoulders.
    for j,(x,y,dx,dy,z) in enumerate([(-.95,.40,1.78,2.72,1.23),(.77,.51,1.58,2.89,1.27),
                                        (.02,1.7,1.14,.91,1.25)]):
        vs=[(x+dx*a/2+rng.uniform(-.12,.12),y+dy*b/2+rng.uniform(-.14,.14),z+rng.uniform(-.04,.04))
            for a,b in [(-1,-1),(.64,-1),(1,-.64),(1,1),(-.77,1),(-1,.69)]]
        n=len(vs)
        top=[(a,b,c+.20+rng.uniform(-.028,.031)) for a,b,c in vs]
        part("Split mineral road cap",vs+top,[tuple(reversed(range(n))),tuple(range(n,2*n))]+
             [(k,(k+1)%n,(k+1)%n+n,k+n) for k in range(n)],stone,collision=True)


def debris_rack():
    # The debris tide line catches on the upstream face of a leaning pair of posts.
    for i,(x,y,h) in enumerate([(-1.47, .04,1.83),(1.12,-.12,1.47)]):
        bar("Washed-out stake",(x,y,-.62),(x+.18,y+.22,h),.16,.18,dead,collision=True)
        for z in [.77,1.12]:
            pipe("Staple loop",(x+.06,y+.03,z),(x+.15,y+.03,z+.022),.023,rust,8,fine=True)
    rng=random.Random(411)
    for i in range(12):
        a=Vector((rng.uniform(-1.7,-.4),rng.uniform(-.32,-.05),.21+i*.074))
        b=Vector((rng.uniform(.30,1.64),a.y+rng.uniform(-.19,.19),a.z+rng.uniform(-.20,.20)))
        middle=a.lerp(b,.54)+Vector((0,-.09,.05))
        r=rng.uniform(.026,.069)
        limb("Lodged dry branch",[(*a,r*.83),(*middle,r),(*b,r*.49)],i,bark)
        if i%3==0:
            tip=middle+Vector((.24,-.18,.31))
            limb("Fork caught in wire",[(*middle,r*.61),(*tip,r*.17)],i+14,dead)
    for i in range(39):
        x=rng.uniform(-1.29,1.04);z=rng.uniform(.47,1.05);y=rng.uniform(-.34,-.20)
        delta=rng.uniform(-.16,.33)
        verts=[(x,y,z),(x+.029,y-.009,z+.011),(x+delta+.024,y-.17,z-.23),
               (x+delta,y-.17,z-.23),(x+delta+.08,y-.13,z-.43)]
        part("Stranded reed ribbon",verts,[(0,1,2,3),(3,2,4),(3,2,1,0),(4,2,3)],dead,fine=i%3!=0)


def shrub(x,y,size,seed,main=False):
    # Woody saltbush with silvery folded blades. The longest leaders lie downwind.
    rng=random.Random(seed)
    foliage=[];faces=[]
    for k in range(13):
        theta=k*2.39996+rng.uniform(-.26,.26)
        drift=Vector((math.cos(theta)+.42,math.sin(theta)*.76,0))
        base=Vector((x+rng.uniform(-.09,.09)*size,y+rng.uniform(-.08,.08)*size,-.08))
        joint=base+drift*size*.25+Vector((0,0,size*rng.uniform(.23,.39)))
        tip=joint+drift*size*rng.uniform(.32,.62)+Vector((0,0,size*rng.uniform(.06,.32)))
        limb("Wind-trained leader",[(*base,.042*size),(*joint,.028*size),(*tip,.007*size)],seed+k,bark,collision=main and k==0)
        for j in range(5):
            start=joint.lerp(tip,j*.18)
            heading=theta+(-1 if j%2 else 1)*rng.uniform(.49,1.30)
            reach=rng.uniform(.12,.27)*size
            twig=start+Vector((math.cos(heading)*reach,math.sin(heading)*reach,reach*.69))
            pipe("Leaf-bearing spur",start,twig,max(.003,.009*size),dead,6,fine=j%2==1)
            for q in range(5):
                stem=start.lerp(twig,.18+.20*q)
                t=heading+(1 if q%2 else -1)*1.08
                side=Vector((-math.sin(t),math.cos(t),0))*size*rng.uniform(.018,.035)
                axis=Vector((math.cos(t),math.sin(t),.74))*size*rng.uniform(.067,.12)
                mid=stem+axis*.55
                v=[stem,mid+side,mid+Vector((0,0,.012*size)),mid-side,stem+axis,mid-Vector((0,0,.005*size))]
                n=len(foliage);foliage.extend(v)
                for a,b,c in [(0,2,1),(0,3,2),(1,2,4),(2,3,4),(0,1,5),(0,5,3),(1,4,5),(5,4,3)]:
                    faces.append((n+a,n+b,n+c))

    part("Folded saltbush leaves",foliage,faces,leaf,smooth=True)


def saltbush():
    for x,y,s,k in [(0,0,1.26,4),(.94,.47,.71,7),(-.76,.41,.48,8),(-.48,-.57,.55,11)]:
        shrub(x,y,s,k,main=k==4)


def scour_stones():
    # A gravel bar tapers at the downstream end. Larger imbricated stones point the same way.
    rng=random.Random(620)
    for i in range(42):
        t=rng.random()
        x=-2.4+4.8*t
        y=(rng.random()*2-1)*(.18+math.sin(math.pi*t)**.80*.83)
        size=.15+.58*(1-t)*rng.random()
        cobble(x,y,size*1.8,size*.94,size*rng.uniform(.29,.52),.27+rng.uniform(-.27,.27),i+2,i==0)


if __name__=="__main__":
    target=Path(sys.argv[sys.argv.index("--")+1]) if "--" in sys.argv else kit.OUT
    kit.build_collection([("WashCulvert",culvert),("FloodWrack",debris_rack),
                          ("Saltbush",saltbush),("ScourGravel",scour_stones)],HERE/"WashCrossing.blend",target)
