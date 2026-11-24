"""Silicified timber of the western wash. Faces and growth rings continue across the breaks."""
import math
from mathutils import Vector,Matrix
import bpy
import author as kit
from author import TAU,part
mat="BO_SilicifiedWood"
if mat not in kit.mats:
    kit.mats[mat]=bpy.data.materials.new(mat)
    kit.mats[mat].diffuse_color=(.48,.30,.21,1)


def section(name,centre,axis,r0,r1,length,seed,*,sector=(0,1),root=0,matrix=None,
            transverse=(.3,.88),tilt=.0):
    # Tube frame follows the reference axis. One common angular origin registers both ends.
    d=Vector(axis).normalized()
    up=Vector((0,0,1))
    if abs(up.dot(d))>.94:up=Vector((0,1,0))
    e=up.cross(d).normalized();f=d.cross(e).normalized()
    origin=Vector(centre)
    def radius(t,a):
        neutral=(1-t)*r0+t*r1
        lobe=.033*math.cos(3*a+seed)+.028*math.sin(7*a+seed+.6*t)+.016*math.cos(15*a+seed-.6*t)
        flute=(.014*math.cos(35*a+2*t+seed)+.013*math.sin(17*a+.3*math.sin(4*t)))
        buttress=root*(1-t)**2*max(0,math.cos(5*a+seed+.26*math.sin(3*a)))**4
        return neutral*(1+lobe+flute+buttress)
    def end_warp(angle,break_id):
        # Two sides of one break use the identical 3-D fracture instead of flat saw cuts.
        return (.059*math.sin(3*angle+break_id)+.061*math.cos(6*angle-break_id)
                +.032*math.cos(9*angle+1.6*break_id)+.018*math.sin(15*angle+break_id))
    def warp(t,a,rho):
        return ((1-t)*end_warp(a,transverse[0])+t*end_warp(a,transverse[1]))*rho
    def point(t,a,rho=1):
        r=radius(t,a)*rho
        return origin+d*(t*length+warp(t,a,rho)+tilt*rho*math.cos(a))+e*(r*math.cos(a)+.035*math.sin(math.pi*t))+f*(r*.93*math.sin(a)+.046*math.sin(math.pi*t))
    def uv_end(a,rho):
        return .25+.225*rho*math.cos(a),.50+.445*rho*math.sin(a)
    vs=[];uv=[];faces=[];smooth=[]
    def vertex(p,coord):
        vs.append(matrix@p if matrix is not None else p);uv.append(coord);return len(vs)-1
    def face(indices,rounded=False):
        faces.append(tuple(indices));smooth.append(rounded)
    a0,a1=[TAU*x for x in sector]
    n=max(14,round((72 if r0>.4 else 36)*(sector[1]-sector[0])))
    levels=11 if r0>.4 else 7
    def angle(i):return a0+(a1-a0)*i/n
    for k in range(levels+1):
        t=k/levels
        for i in range(n+1):
            a=angle(i)
            vertex(point(t,a),(.506+.488*t,.009+.982*i/n))
            if k and i:
                index=k*(n+1)+i
                face((index-n-2,index-n-1,index,index-1),True)
    for t in (0,1):
        base=len(vs);vertex(point(t,0,0),(.25,.50))
        layers=(.14,.33,.54,.75,.923,1.)
        for k,rho in enumerate(layers):
            for i in range(n+1):
                a=angle(i)
                p=point(t,a,rho)
                # Fracture facets catch light obliquely across the mineralized annual bands.
                p+=d*(.035*math.sin(6*a+transverse[t])+.021*math.cos(3*a+10*rho))*rho*(1-rho)
                end=vertex(p,uv_end(a,rho))
                if i:
                    poly=(base,end-1,end) if k==0 else (end-n-2,end-1,end,end-n-1)
                    face(poly if t else reversed(poly),False)
    if sector!=(0,1):
        for side,a in enumerate((a0,a1)):
            base=len(vs)
            for k in range(levels+1):
                t=k/levels
                for i in range(9):
                    rho=i/8
                    idx=vertex(point(t,a,rho),(.506+.488*t,.32+.25*rho))
                    if k and i:
                        poly=(idx-10,idx-9,idx,idx-1)
                        face(reversed(poly) if side else poly)
    o=part(name,vs,faces,mat,collision=True)
    for poly,mode in zip(o.data.polygons,smooth):
        poly.use_smooth=mode
        for l in poly.loop_indices:
            o.data.uv_layers.active.data[l].uv=uv[o.data.loops[l].vertex_index]
    return o


def fallen_bole():
    kit.kit["collision_ratio"]=.054
    # Eccentric, slightly rising bole. The cross break left an open handspan before the downstream length.
    section("Proximal fossil bole",(-2.23,.05,.51),(1,.05,.057),.659,.626,2.40,.81,transverse=(2.2,1.61),tilt=.099)
    section("Shifted length",(.49,.29,.577),(1,.03,-.04),.626,.502,1.96,.81,transverse=(1.61,3.12),tilt=.099)
    section("Buried branch collar",(-1.66,.33,.80),(-.39,.68,.37),.256,.187,.68,2.17,transverse=(.4,4.1))


def standing_stump():
    kit.kit["collision_ratio"]=.08
    section("Flared stone stump",(.028,-.033,-.221),(.083,-.197,1),.748,.542,1.62,2.81,
            root=.61,transverse=(.1,2.68),tilt=.167)
    for a,l,r,z in ((.23,1.44,.32,.16),(1.51,1.2,.243,.13),(2.72,1.13,.26,.11),(4.08,1.45,.30,.14),(5.28,1.12,.24,.1)):
        v=Vector((math.cos(a),math.sin(a),0))
        section("Mineralized root",v*.36+Vector((0,0,z)),v+Vector((0,0,-.16)),r,.075,l,
                3.24+a,transverse=(a,.8),tilt=.044)


def broken_round():
    kit.kit["collision_ratio"]=.08
    # Adjacent wedge volumes each expose a lengthwise split as well as a matching ring face.
    for a,b,x,y,roll,yaw in [(0,.361,-.39,.42,-.39,-.26),
                              (.368,.74,.39,-.22,.59,.32),
                              (.749,.997,.62,.57,.33,-.56)]:
        rot=Matrix.Rotation(yaw,3,'Z')@Matrix.Rotation(roll,3,'X')
        piece=section("Radially split segment",(0,0,0),(1,0,0),.55,.52,.73,.81,sector=(a,b),
                transverse=(3.12,5.5),tilt=.095,
                matrix=Matrix.Translation(Vector((x,y,0)))@rot.to_4x4())
        piece.location.z=-min(v.co.z for v in piece.data.vertices)-.048


def quartz_knot():
    """A branch hollow lined with silica. Only the loose interior crystals use the near visual level."""
    import random
    rng=random.Random(9021);kit.kit["collision_ratio"]=.11
    silica="BO_QuartzDruse"
    if silica not in kit.mats:
        kit.mats[silica]=bpy.data.materials.new(silica)
        kit.mats[silica].diffuse_color=(.78,.73,.66,1)
    d=Vector((.09,-.935,.342)).normalized()
    e=Vector((0,0,1)).cross(d).normalized();f=d.cross(e)
    o=Vector((-.031,.41,.327))
    # A sloping shelf of mineral fill runs back into the original hollow.
    contour=[(-.23,.35),(-.19,.55),(.05,.563),(.32,.51),(.62,.49),(.70,.444),(.71,.376),
             (.684,.351),(.659,.326),(.631,.298),(.599,.295),(.554,.293),(.458,.268),
             (.352,.223),(.283,.163),(.244,.088),(.225,.012)]
    def ripple(a):return 1+.085*math.sin(3*a+.71)+.029*math.sin(7*a)+.022*math.cos(13*a+1)
    def point(depth,r,a):
        rr=r*ripple(a)
        j=.031*math.sin(4*a+.3)+.021*math.cos(9*a+1)
        return o+d*(depth+j*min(1,r/.22))+rr*(math.cos(a)*e+math.sin(a)*f)
    n=64;vs=[];faces=[];uv=[];mats=[]
    for k,(depth,r) in enumerate(contour):
        for j in range(n+1):
            a=TAU*j/n
            vs.append(point(depth,r,a))
            uv.append((.51+.48*(depth+.23)/.94,.006+.986*j/n) if k<5 else
                      (.25+.225*r/.49*math.cos(a),.5+.44*r/.49*math.sin(a)))
        if not k:continue
        for j in range(n):
            v=(k-1)*(n+1)+j
            faces.append((v,v+1,v+n+2,v+n+1))
            mats.append(1 if k in (8,10,14,15,16) else 0)
    faces.append(tuple(range(n-1,-1,-1)));mats.append(0)
    faces.append(tuple(range((len(contour)-1)*(n+1),(len(contour)-1)*(n+1)+n)));mats.append(1)
    wall=part("Fractured knot and mineral-lined hollow",vs,faces,mat,collision=True)
    wall.data.materials.append(kit.mats[silica])
    for face,m in zip(wall.data.polygons,mats):
        face.material_index=m
        for l in face.loop_indices:
            wall.data.uv_layers.active.data[l].uv=uv[wall.data.loops[l].vertex_index]
    tips=[];fs=[]
    for i in range(160):
        k=rng.randrange(11,16)
        w=rng.random()
        z0,r0=contour[k];z1,r1=contour[k+1];a=rng.uniform(0,TAU)
        p=point(z0*(1-w)+z1*w,r0*(1-w)+r1*w,a)
        inward=-(math.cos(a)*e+math.sin(a)*f)
        axis=(inward*rng.uniform(.31,.79)+d*rng.uniform(.38,.94)+e*rng.uniform(-.18,.18)).normalized()
        u=axis.cross(e).normalized();v=axis.cross(u)
        rad=rng.uniform(.010,.031);length=rad*rng.uniform(1.4,2.90)
        start=len(tips);spin=rng.uniform(0,TAU)
        for dep,rr in ((-.011,.84*rad),(.65*length,rad)):
            for j in range(6):
                t=spin+j*TAU/6
                tips.append(p+axis*dep+rr*(u*math.cos(t)+v*math.sin(t)))
        tip=len(tips);tips.append(p+axis*length+.1*rad*v)
        for j in range(6):
            q=(j+1)%6
            fs.extend(((start+j,start+q,start+6+q,start+6+j),(start+6+j,start+6+q,tip)))
    part("Quartz points growing into the void",tips,fs,silica)
