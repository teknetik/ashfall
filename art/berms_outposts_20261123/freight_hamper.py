"""Open wicker pannier with two removable rush pads for the ceramic cargo."""
import math
from mathutils import Vector

from author import TAU,part,path,bar
from exploration import wood
from washes import heart,dead


def freight_hamper(coir_ring):
    # Each splint shifts inside then outside the next stake. A small gap shows the weave from inside.
    stakes=32
    def section(a,h):
        x=math.cos(a);y=math.sin(a);f=.85+.15*h/.52
        return Vector((.53*f*math.copysign(abs(x)**.70,x),
                       .348*f*math.copysign(abs(y)**.70,y),h))
    def normal(a,h):
        tangent=section(a+.002,h)-section(a-.002,h)
        return Vector((tangent.y,-tangent.x,0)).normalized()
    def band(name,points,thick,wide,material,radial,solid=False):
        vertices=[];faces=[]
        for i,p in enumerate(points):
            outward=radial[i]
            tangent=(points[min(len(points)-1,i+1)]-points[max(0,i-1)]).normalized()
            cross=tangent.cross(outward).normalized()
            for side,depth in ((-1,-1),(-1,1),(1,1),(1,-1)):
                vertices.append(p+wide*side*cross+thick*depth*outward)
            if i:
                for j in range(4):
                    a=4*(i-1)+j;b=4*(i-1)+(j+1)%4
                    faces.append((a,b,b+4,a+4))
        faces.extend([(3,2,1,0),tuple(range(len(vertices)-4,len(vertices)))])
        return part(name,vertices,faces,material,collision=solid)
    for row in range(12):
        a0=.008*(row%2);h=.038+row*.039
        angles=[a0+i*TAU/(stakes*2) for i in range(stakes*2+1)]
        normals=[normal(a,h) for a in angles]
        points=[section(a,h+.004*math.cos(3*a+.3*row))+n*.012*math.cos(a*stakes/2+math.pi*row)
                for a,n in zip(angles,normals)]
        band("Woven willow course",points,.0035,.017,heart if row%4 else dead,normals)
    for i in range(stakes):
        a=i*TAU/stakes
        heights=[.012+j*.041 for j in range(13)]
        band("Upright willow splint",[section(a,h) for h in heights],.005,.013,
             wood,[normal(a,h) for h in heights],solid=i%3==0)
    for h,r in ((.018,.017),(.503,.021)):
        vs=[];faces=[]
        for i in range(104):
            a=i*TAU/104
            n=normal(a,h);centre=section(a,h)
            for j in range(10):
                theta=TAU*j/10
                vs.append(centre+r*(n*math.cos(theta)+Vector((0,0,math.sin(theta)))))
        for i in range(104):
            for j in range(10):
                faces.append((i*10+j,((i+1)%104)*10+j,((i+1)%104)*10+(j+1)%10,i*10+(j+1)%10))
        part("Continuous bound willow rim",vs,faces,wood,smooth=True)
    for base_angle in (.72,2.61,3.99,5.72):
        for offset in (-.035,0,.035):
            a=base_angle+offset
            n=normal(a,.503);centre=section(a,.503)
            path("Rim splice binding",[centre+.024*(n*math.cos(j*TAU/12)+Vector((0,0,math.sin(j*TAU/12)))) for j in range(13)],.004,heart,True)
    # Four skids and an interlaced base support the load with a light collision floor.
    for i in range(-4,5):
        y=i*.063
        length=.85*(1-.22*(abs(y)/.26)**2)
        bar("Floor splint",(-length/2,y,.031),(length/2,y,.031),.062,.021,heart,collision=True)
    for x in (-.34,-.11,.11,.34):
        bar("Basket base skid",(x,-.224,-.02),(x,.224,-.02),.054,.043,wood,collision=True)
    # A braided handhold on each end. Sparse bindings show where the older rim was repaired.
    for sign in (-1,1):
        pts=[]
        for j in range(19):
            a=j*math.pi/18
            pts.append((sign*(.525+.026*math.sin(a)),.135*math.cos(a),.493+.113*math.sin(a)))
        path("Carrying bow",pts,.017,wood)
        for j in range(4,15):
            p=Vector(pts[j])
            path("Handhold whipping",[(p.x-.016,p.y,p.z-.008),(p.x+.014,p.y,p.z-.010),
                                        (p.x+.019,p.y,p.z+.007),(p.x-.010,p.y,p.z+.018)],.004,heart,True)
    # Circular cushions keep the two narrow jug feet apart during travel.
    for x in (-.215,.215):
        coir_ring((x,0,.106),.165,21)
        coir_ring((x,0,.069),.176,65)
