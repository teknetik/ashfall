"""A striated slab caught between two sandstone walls, and its fallen predecessors."""
import math
import random
from mathutils import Vector
from author import part,TAU
import author as kit
from north_cut_banks import rock,spine


def boulder(name,origin,scale,heading,seed,solid=True):
    # An offset basal fracture and two independent shoulder planes keep the block seated on its facets.
    rng=random.Random(seed)
    n=15;rings=[(-1,.73),(-.72,.91),(-.29,.983),(.24,.98),(.68,.81),(.87,.61),(1,.25)]
    vs=[];faces=[];theta=[TAU*(i+rng.uniform(-.29,.29))/n for i in range(n)]
    cuts=[rng.uniform(.85,1.07) for i in range(n)]
    s,c=math.sin(heading),math.cos(heading)
    for k,(z,r) in enumerate(rings):
        for i,ang in enumerate(theta):
            rad=r*(cuts[i]+.065*math.sin(3*ang+k*.89+seed))
            x=scale[0]*(math.cos(ang)*rad+.093*z)
            y=scale[1]*(math.sin(ang)*rad-.13*z+.034*math.sin(ang*2))
            dz=scale[2]*(z+.10*math.cos(2*ang+seed)+.11*math.sin(4*ang+seed)*r)
            vs.append((origin[0]+c*x-s*y,origin[1]+s*x+c*y,origin[2]+dz+.087*x))
    faces.append(tuple(reversed(range(n))))
    for k in range(len(rings)-1):
        for j in range(n):
            a=k*n+j;b=k*n+(j+1)%n
            faces.extend(((a,b,b+n),(a,b+n,a+n)))
    faces.append(tuple(range((len(rings)-1)*n,len(rings)*n)))
    obj=part(name,vs,faces,rock,collision=solid)
    for f in obj.data.polygons:
        # Project the upper beds in XY and carry the dip uninterrupted through the flanks.
        for k in f.loop_indices:
            x,y,z=vs[obj.data.loops[k].vertex_index]
            phase=z*.31+.014*x+.04*math.sin(.57*y+seed)
            uv=(.16*x+.057*y,phase+.12*y*abs(f.normal.z)**6)
            obj.data.uv_layers.active.data[k].uv=uv


def suspended_slab():
    kit.kit["collision_ratio"]=.62
    boulder("Jammed tabular chockstone",(spine(2.65)-.10,2.65,3.38),(3.81,1.32,.77),.18,39)
    # The up-slope end is shingled with fragments behind the larger bearing.
    boulder("Crushed bearing at the east end",(spine(2.65)+2.57,3.15,3.48),(.70,.61,.29),-.22,56)


def spill():
    kit.kit["collision_ratio"]=.32
    rng=random.Random(2431)
    for i,(x,y,rx,ry,h,angle) in enumerate([
        (-.91,.32,.916,.55,.361,.37),(.28,.41,.543,.482,.23,1.17),(-1.62,.97,.379,.412,.201,-.12),
        (.71,-.03,.391,.231,.15,-.41),(-.58,-.46,.35,.24,.11,.26),(-1.33,-.29,.24,.273,.10,-.31)]):
        boulder("Fallen cross bed",(x,y,h*.44),(rx,ry,h),angle,643+i)
    for i in range(26):
        x=rng.uniform(-2.35,1.51);y=rng.uniform(-1.05,1.34)
        r=rng.uniform(.045,.137)
        boulder("Spalled pebble",(x,y,.21*r),(r*.83,r*1.34,r*.49),rng.random()*TAU,24+i,False)
