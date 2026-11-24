"""Wind-cut bedding, a walk-in alcove and loose gypsum at the Northgate wash pillar."""
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import author as kit
from author import part,rock,TAU
mineral="BO_PillarGypsum"
kit.mats[mineral]=bpy.data.materials.new(mineral)
kit.mats[mineral].diffuse_color=(.70,.68,.55,1)

def spur():
    # Cross-sections follow the measured southeast face, where the old basin rises towards the northwest.
    # The lower beds split into two shoulders; the roof bed continues over the gap as a deep, ragged ledge.
    kit.kit["collision_ratio"]=.23
    def bedding(name,knots,salt,vein_row=None):
        n=64
        rng=random.Random(salt)
        phases=[rng.uniform(0,TAU) for _ in range(6)]
        points=[];faces=[]
        for cx,cy,z,rx,ry in knots:
            for j in range(n):
                a=TAU*j/n
                co,si=math.cos(a),math.sin(a)
                wear=.075*math.sin(3*a+phases[0])+.040*math.cos(7*a+phases[1])+.012*math.sin(14*a+z*.5+phases[2])
                r=1+wear
                x=cx+rx*math.copysign(abs(co)**.88,co)*r
                y=cy+ry*math.copysign(abs(si)**.85,si)*r
                # Gentle bed dip and differential erosion tie the ledge, haunches and scree together.
                zz=z+.081*x+.068*y+(.044*math.sin(2*a+phases[3])+.022*math.cos(6*a+phases[4]))*min(rx,2.1)
                points.append((x,y,zz))
        for i in range(len(knots)-1):
            for j in range(n):
                a=i*n+j;b=i*n+(j+1)%n
                faces.append((a,b,b+n,a+n))
        faces.extend([tuple(reversed(range(n))),tuple(range(len(points)-n,len(points)))])
        out=part(name,points,faces,rock,collision=True)
        if vein_row is not None:
            out.data.materials.append(kit.mats[mineral])
            for face in out.data.polygons[vein_row*n:(vein_row+1)*n]:
                face.material_index=1
    bedding("Scoured west pier",[(-2.83,-.66,-1.76,1.47,1.89),(-2.93,-.60,-.59,1.54,1.79),
             (-2.98,-.50,-.21,1.23,1.52),(-2.85,-.25,.43,1.15,1.29),(-2.85,-.10,.54,1.24,1.36),
             (-2.74,.0,.62,1.22,1.25),(-2.66,.02,.89,.99,1.12),(-2.49,.06,1.35,1.17,1.13),
             (-2.39,.12,1.78,1.29,1.36),(-2.30,.14,1.99,1.22,1.29)],41,5)
    bedding("Offset east haunch",[(2.85,-.12,-1.72,1.82,1.82),(2.70,-.05,-.78,1.74,1.75),
             (2.69,.11,-.53,1.51,1.49),(2.77,.30,-.31,1.42,1.37),(2.90,.40,.07,1.38,1.46),
             (2.79,.48,.18,1.48,1.48),(2.71,.56,.27,1.36,1.24),(2.61,.64,.77,1.28,1.30),
             (2.54,.62,1.46,1.47,1.34),(2.48,.57,1.86,1.66,1.50)],19,5)
    # The sinuous underface roofs the pocket. The back of the raft disappears into the parent hillside.
    bedding("Sheltering sandstone bed",[(.14,.41,1.61,3.31,1.53),(.10,.37,1.74,3.79,1.82),
             (.09,.24,1.89,4.24,2.17),(.17,.29,2.01,4.31,2.23),(.24,.36,2.13,4.15,2.12),
             (.23,.41,2.39,4.25,2.17),(.26,.54,2.57,4.16,2.08),(.22,.71,2.79,3.88,1.91),
             (.19,.82,2.91,3.55,1.63)],75)
    bedding("Weathered crown",[(.26,1.11,2.66,3.40,1.60),(.16,1.24,2.85,3.61,1.76),
             (.10,1.37,3.06,3.40,1.71),(.06,1.53,3.36,2.87,1.56),(.06,1.66,3.44,2.58,1.42),
             (.08,1.78,3.55,2.09,1.21)],63)
    # The worked face ends against a darker, recessed bed. Its foot lies behind the standing ledge.
    # The front edge wanders with the bedding, leaving a shelf and a shadow fissure at the back.
    bedding("Inner bed at back of shelter",[(.27,2.93,-.57,2.98,1.84),(.18,2.98,-.14,2.91,1.82),
             (.24,2.97,.16,2.72,1.50),(.13,3.09,.53,2.51,1.46),(.03,3.00,.61,2.58,1.54),
             (-.08,3.08,.67,2.61,1.56),(-.18,3.21,.88,2.44,1.38),(-.27,3.14,1.18,2.40,1.45),
             (-.32,3.25,1.42,2.43,1.55),(-.23,3.28,1.61,2.58,1.60),(-.16,3.25,1.98,2.75,1.77)],118,4)
    bedding("Fretted bedding at the heel",[(.98,1.52,-.60,1.82,.88),(.91,1.59,-.11,1.81,.86),
             (.84,1.74,.21,1.52,.72),(.78,1.81,.26,1.61,.77),(.60,1.94,.37,1.31,.68),
             (.44,2.07,.43,1.09,.61)],146)
    bedding("Detached toe at the outer shoulder",[(-3.82,-.42,-1.66,1.68,1.56),(-4.02,-.47,-1.00,1.56,1.36),
             (-4.10,-.31,-.69,1.38,1.17),(-4.09,-.23,-.61,1.43,1.22),
             (-3.88,-.09,-.36,1.16,.98),(-3.80,.09,-.21,.99,.85)],104)

    # Fit overlapping, broken beds to the slope beneath the lip. Heights below are samples from
    # the game's ground mesh, on a half-metre grid around the pocket. The leading stones taper into sand.
    heights=[[-1.22,-1.04,-1.09,-1.10,-.81,-.95,-.95,-.57,-.83],
             [-1.01,-.82,-.70,-.56,-.43,-.34,-.25,-.14,-.24],
             [-.69,-.47,-.26,-.10,0,.18,.29,.30,.36],
             [-.32,-.09,.13,.30,.41,.59,.71,.72,.79],
             [.08,.30,.47,.63,.79,.92,1.03,1.14,1.14],
             [.50,.64,.74,.88,1.19,1.28,1.37,1.63,1.48],
             [.81,.93,1.03,1.29,1.61,1.71,1.89,2.12,1.97]]
    def hillside(x,y):
        gx=max(0,min(7.999,2*(x+2)));gy=max(0,min(5.999,2*(y+1)))
        i,j=int(gx),int(gy);u,v=gx-i,gy-j
        return ((1-u)*heights[j][i]+u*heights[j][i+1])*(1-v)+((1-u)*heights[j+1][i]+u*heights[j+1][i+1])*v
    rng=random.Random(316)
    for row in range(4):
        # Cross joints stagger from bed to bed. Small overlaps hide the grid at the contact face.
        cuts=[-2.04]+sorted(rng.uniform(i-.22,i+.22) for i in (-.98,.18,1.16))+[2.04]
        for left,right in zip(cuts,cuts[1:]):
            vs=[];faces=[];cols=13
            front=-.79+row*.57+rng.uniform(-.12,.08)
            for cross,relief in [(-.05,-.19),(-.02,.08),(0,.18),(.12,.20),(.45,.15),(.74,-.10)]:
                for j in range(cols):
                    t=j/(cols-1)
                    x=left-.02+(right-left+.04)*t+.04*math.sin(cross*4+left)
                    y=front+cross+.13*math.sin(2.8*x+.8*row)+.036*math.cos(9*x)
                    wear=.065*math.sin(11*x+row)*(.45+.55*math.sin(math.pi*t))
                    vs.append((x,y,hillside(x,y)+relief+wear))
            for k in range(5):
                for j in range(cols-1):
                    a=k*cols+j
                    faces.append((a,a+1,a+1+cols,a+cols))
            faces.extend([tuple(k*cols for k in range(6)),tuple(k*cols+cols-1 for k in reversed(range(6)))])
            part("Jointed sandstone pavement",vs,faces,rock,collision=True)



def gypsum():
    # Shallow swallowtail twins grow from the same fracture. Each blade has a broad cleavage face and a bevelled edge.
    rng=random.Random(258)
    for i,(dx,dy,length,span,lean,az) in enumerate([
            (-.29,.07,.405,.075,42,-54),(-.20,.02,.52,.086,26,-46),(-.138,.03,.44,.068,46,-17),
            (-.05,.055,.684,.107,13,-7),(.02,.016,.48,.078,28,29),(.094,0,.571,.101,39,47),
            (.201,.04,.36,.053,52,69),(.265,.05,.27,.057,71,62),(.309,.04,.19,.043,64,77)]):
        angle=math.radians(az)
        tilt=math.radians(lean)
        along=Vector((math.sin(angle)*math.sin(tilt),-.46*math.cos(angle)*math.sin(tilt),math.cos(tilt))).normalized()
        cross=along.cross(Vector((0,-1,.16))).normalized()
        face=cross.cross(along).normalized()
        origin=Vector((dx,dy,.032+.026*math.cos(i)))
        outline=[(-.55,.018),(-.69,.15),(-.75,.84),(-.28,1.0),(.26,.932),(.58,.994),(.77,.806),(.59,.118),(.42,0)]
        verts=[];faces=[]
        for bevel,depth in [(.83,-.31),(1,-.16),(1,.15),(.83,.31)]:
            for x,h in outline:
                verts.append(origin+cross*x*bevel*span+along*(h*length)+face*span*depth)
        n=len(outline)
        faces.append(tuple(range(n-1,-1,-1)))
        for k in range(3):
            faces.extend((k*n+j,k*n+(j+1)%n,(k+1)*n+(j+1)%n,(k+1)*n+j) for j in range(n))
        faces.append(tuple(range(3*n,4*n)))
        obj=part("Gypsum twin",verts,[face[::-1] for face in faces],mineral,collision=length>.47)
        uv=obj.data.uv_layers.active.data
        scale=rng.uniform(.163,.176)
        for poly in obj.data.polygons:
            for idx in poly.loop_indices:
                pt=verts[obj.data.loops[idx].vertex_index]-origin
                uv[idx].uv=(.5+pt.dot(cross)/scale,pt.dot(along)/length)
    # The blades share a shallow projecting shelf that disappears into the rock face on its rear edge.
    n=28
    rings=[]
    for scale,z in [(.72,-.155),(1,-.048),(.99,-.015),(.89,.025)]:
        for j in range(n):
            a=TAU*j/n
            r=1+.08*math.sin(5*a)+.03*math.cos(7*a)
            rings.append((.53*scale*r*math.cos(a),.14+.37*scale*r*math.sin(a),z+.018*math.sin(2*a)))
    faces=[(k*n+i,k*n+(i+1)%n,(k+1)*n+(i+1)%n,(k+1)*n+i) for k in range(3) for i in range(n)]
    faces.extend([tuple(reversed(range(n))),tuple(range(3*n,4*n))])
    shelf=part("Crystal-bearing shelf",rings,faces,rock,collision=True)
    shelf.data.materials.append(kit.mats[mineral])
    for poly in shelf.data.polygons[n:2*n]:poly.material_index=1
    # Several detached shards show the thin cleavage edge in front of the seam.
    for i in range(7):
        x=-.34+i*.116+rng.uniform(-.021,.021);y=rng.uniform(-.21,-.11);long=rng.uniform(.052,.119)
        verts=[(x-long,y,.007),(x-.010,y-.022,.006),(x+long,y+.006,.008),(x,y+.036,.008),(x+.004,y+.017,.022)]
        part("Cleavage flake",verts,[(0,1,4),(1,2,4),(2,3,4),(3,0,4),(3,2,1,0)],mineral,fine=True)


def vein_block():
    # A roof fragment sheared across the seam. The white layer is exposed through the whole broken edge.
    def fragment(cx,cy,length,width,height,bearing,phase):
        outline=[(-.92,-.29),(-.56,-.72),(.04,-.80),(.65,-.66),(.95,-.16),
                 (.90,.36),(.39,.71),(-.03,.64),(-.64,.72),(-.97,.21)]
        n=len(outline)
        layers=[(-.19,.76),(.09,1.0),(.40,.974),(.48,.981),(.82,.87),(.98,.72)]
        verts=[]
        for frac,sc in layers:
            for j,(ox,oy) in enumerate(outline):
                xx=ox*sc*length*.56
                yy=oy*sc*width*.64
                xx,yy=xx*math.cos(bearing)-yy*math.sin(bearing),xx*math.sin(bearing)+yy*math.cos(bearing)
                zz=height*(frac+(.076*ox+.043*oy)+.024*math.cos(phase+j*2))
                verts.append((cx+xx,cy+yy,zz))
        for k,mat in enumerate((rock,rock,mineral,rock,rock)):
            part("Gypsum seam" if mat==mineral else "Fractured bedding",verts[k*n:(k+2)*n],
                 [(j,(j+1)%n,(j+1)%n+n,j+n) for j in range(n)],mat,collision=True)
        part("Weathered upper face",verts[-n:],[tuple(range(n))],rock,collision=True)
    fragment(0,.06,1.51,.92,.458,.14,.8)
    fragment(.89,-.14,.81,.59,.267,-.76,3.1)
    fragment(-.56,-.53,.51,.36,.161,.48,4.2)
    fragment(.31,-.71,.30,.19,.081,.34,2.6)


def tafoni():
    # A row of adjoining weather pits is cut into a sloping sandstone face. Woolly hollows have narrow raised lips.
    kit.kit["collision_ratio"]=.065
    rng=random.Random(348)
    holes=[]
    for row,count in enumerate((5,6,4)):
        for i in range(count):
            u=(i+.5)/count+rng.uniform(-.021,.021)
            v=.22+row*.24+rng.uniform(-.048,.04)
            holes.append((u,v,rng.uniform(.058,.091),rng.uniform(.099,.150),rng.uniform(.12,.22)))
    nx,ny=81,43
    vertices=[];faces=[]
    for k in range(ny):
        v=k/(ny-1)
        for i in range(nx):
            u=i/(nx-1)
            h=(.80+.094*math.sin(5*u)+.05*math.cos(12*u))*(.54+.46*math.sin(math.pi*u)**.46)
            x=(u-.5)*(2.62-.17*v)+.05*math.sin(v*5+u*5)
            lip=0
            for a,b,w,d,depth in holes:
                xx=(u-a)/w;vv=(v-b)/d
                r=math.hypot(xx+.16*vv,vv)*(1+.055*math.sin(xx*3.4+vv*4.7))
                lip=max(lip,depth*math.exp(-r**4*1.8))
            y=-.56+.55*v+.083*math.cos(4*u)+.045*math.sin(21*u+v*4)+lip
            z=-.11+v*h+.027*math.cos(u*11+v*5)
            vertices.append((x,y,z))
            if i and k:
                a=k*nx+i;faces.append((a-nx-1,a-nx,a,a-1))
    # The rounded back continues to grade and the end caps close the shelf.
    back=len(vertices)
    for level in range(3):
        for i in range(nx):
            x,y,z=vertices[(ny-1)*nx+i]
            vertices.append((x*(1-.055*level),y+(.18,.60,.75)[level],(z+.051,z-.27,-.18)[level]))
    for k in range(3):
        front=(ny-1)*nx if not k else back+(k-1)*nx
        rear=back+k*nx
        for i in range(nx-1):faces.append((front+i,front+i+1,rear+i+1,rear+i))
    for i in (0,nx-1):
        border=[k*nx+i for k in range(ny)]+[back+k*nx+i for k in range(3)]
        faces.append(tuple(border if i==0 else reversed(border)))
    part("Honeycomb-weathered sandstone",vertices,faces,rock,collision=True,smooth=True)


if __name__=="__main__":
    from pillar_marker import field_board
    dest=Path(sys.argv[-1]) if "--" in sys.argv else kit.OUT
    kit.build_collection([("WashPillarOverhang",spur),("GypsumRosette",gypsum),
                          ("FracturedVeinBlock",vein_block),("TafoniShelf",tafoni),("PillarFieldBoard",field_board)],HERE/"WashPillar.blend",dest)
