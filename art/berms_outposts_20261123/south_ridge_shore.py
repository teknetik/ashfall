"""Bedding planes exposed behind the South Ridge arch, in metres."""
import math
import random
import sys
from pathlib import Path

import bpy

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import author as kit
from author import part, rock, TAU

shale="BO_ShoreShale"
kit.mats[shale]=bpy.data.materials.new(shale)
kit.mats[shale].diffuse_color=(.57,.45,.31,1)


def bedding(name, center, radii, top, dip, yaw, tile, seed, *, portion=0, displace=(0,0,0)):
    """One erosion surface with jointed strata. Both sides of a split share the original bed coordinates."""
    kit.kit["collision_ratio"]=.04
    cx,cy=center
    rx,ry=radii
    ca,sa=math.cos(yaw),math.sin(yaw)
    nx,ny=(36,38) if tile==3 else (18,18)
    xy=[]; uvs=[]
    def position(x,y,z):
        return (cx+ca*x-sa*y+displace[0],cy+sa*x+ca*y+displace[1],z+displace[2])
    for j in range(ny+1):
        v=j/ny
        fracture=.45+.055*math.sin(v*11)+.042*math.cos(19*v)+.020*math.sin(37*v)
        for i in range(nx+1):
            u0=i/nx
            u=u0*fracture if portion<0 else fracture+u0*(1-fracture) if portion>0 else u0
            x,y=2*u-1,2*v-1
            # Round off exposed corners; facets and joints keep the outcrop asymmetric.
            sx=rx*x*(1-.29*abs(y)**3+.072*math.sin(seed+y*6)+.036*math.sin(12*y+seed))
            sy=ry*y*(1-.22*abs(x)**4+.065*math.sin(x*4+seed)+.027*math.sin(13*x+seed))
            dz=.043*math.sin(3*x+seed)*math.cos(2*y-seed)+.017*math.sin(7*x+3*y)+.014*math.cos(9*y-2*x)
            if tile==3:
                phase=TAU*((1-v)*9.7+1.1*u+.68*math.sin(5*u+1-v)+.34)
                dz+=.077*((1+math.cos(phase))*.5)**2
            xy.append((sx,sy,top+dip*sy+.078*sx+dz))
            uvs.append((u,v))
    verts=[position(*p) for p in xy]
    faces=[]
    for j in range(ny):
        for i in range(nx):
            k=j*(nx+1)+i
            faces.extend([(k,k+1,k+nx+2),(k,k+nx+2,k+nx+1)])
    surf=part(name+' exposed face',verts,faces,rock if tile is None else shale,collision=True,smooth=True)
    if tile is not None:
        for l in surf.data.loops:
            u,v=uvs[l.vertex_index]
            surf.data.uv_layers.active.data[l.index].uv=((tile%2+.008+.984*u)/2,
                                                        ((1-tile//2)+.008+.984*v)/2)
    # Perimeter ordered counterclockwise on the bedding face, with alternate courses set back.
    boundary=(list(range(nx+1))+[j*(nx+1)+nx for j in range(1,ny+1)]
              +[ny*(nx+1)+i for i in range(nx-1,-1,-1)]+[j*(nx+1) for j in range(ny-1,0,-1)])
    n=len(boundary)
    rings=[]
    profiles=[(1,0),(.992,.055),(1.020,.104),(.977,.148),(1.010,.225),
              (.969,.274),(1.045,.332),(1.018,.445),(1.066,.61),(1.085,1.0)]
    for level,(reach,depth) in enumerate(profiles):
        for k,bi in enumerate(boundary):
            sx,sy,z=xy[bi]
            # Keep the parting plane open between the matching fragments.
            # A few courses pinch out along strike. Lower beds recede under the ledge.
            kangle=k*TAU/n
            taper=.66+.34*math.sin(1.6*kangle+seed)+.24*math.cos(3*kangle-seed+level*.33)
            f=(reach-1)*taper + .023*math.sin(2*kangle+level*.58)*math.sin(math.pi*depth)
            cut=(portion<0 and bi%(nx+1)==nx) or (portion>0 and bi%(nx+1)==0)
            wiggle=.007*math.sin(k*.91+seed)*min(level,3)
            edge_x=sx+(0 if cut else sx*f+wiggle)
            edge_y=sy+(0 if cut else sy*f*.67)
            thickness=max(.49,z+.39)
            variation=.055*math.sin(2*kangle+seed+level*.31)*math.sin(math.pi*depth)
            zz=z-(depth+variation)*thickness
            rings.append(position(edge_x,edge_y,zz))
    sidefaces=[(level*n+j,(level+1)*n+j,(level+1)*n+(j+1)%n,level*n+(j+1)%n)
               for level in range(len(profiles)-1) for j in range(n)]
    sides=part(name+' laminated edge',rings,sidefaces,shale,collision=True)
    sides.data.materials.append(kit.mats[rock])
    # Map the exposed edges to barren stone at the margin of the fan impression.
    for poly in sides.data.polygons:
        row,k=divmod(poly.index,n)
        if row>=6 or tile is None:
            poly.material_index=1
            continue
        x0=.507+.103*(k%11)/11
        x1=x0+.103/11
        v0=.938-row*.012;v1=v0-.012
        for li,uv in zip(poly.loop_indices,[(x0,v0),(x0,v1),(x1,v1),(x1,v0)]):
            sides.data.uv_layers.active.data[li].uv=uv


def chipped_edges(cx,cy,length,width,seed):
    rng=random.Random(seed)
    for i in range(11):
        x=cx+rng.uniform(-length/2,length/2)
        y=cy+rng.uniform(-width/2,width/2)
        a=rng.uniform(0,TAU)
        w=rng.uniform(.083,.29);h=w*rng.uniform(.28,.54)
        pts=[]
        for rad,z in ((1,-.19),(.96,.052),(.78,.083+rng.uniform(0,.044))):
            for j in range(6):
                t=j*TAU/6+a
                dx=w*rad*math.cos(t)
                dy=h*rad*math.sin(t)
                pts.append((x+dx*math.cos(a)-dy*math.sin(a),y+dx*math.sin(a)+dy*math.cos(a),z+.19*dy))
        side=[(j//6*6+j%6,j//6*6+(j+1)%6,j//6*6+(j+1)%6+6,j+6) for j in range(12)]
        side.append(tuple(range(12,18)))
        flake=part('Detached shale chip',pts,side,shale)
        for uv in flake.data.uv_layers.active.data:
            uv.uv=(.53+(uv.uv.x%1)*.055,.93+(uv.uv.y%1)*.055)


def frond_ledge():
    bedding('Undercut backing',(-.47,.97),(2.21,.86),.58,.38,-.13,None,2.02)
    bedding('Carbon frond',(0,-.10),(1.56,1.15),.74,.48,-.11,0,1.53)
    bedding('Low toe',(-1.21,-.81),(.85,.47),.14,.10,-.18,None,3.77)
    chipped_edges(.16,-1.32,3.5,.58,144)


def paired_fans():
    data=('Fan leaf',(0,0),(1.46,1.06),.50,.31,.10,1,2.21)
    bedding(*data,portion=-1,displace=(-.091,-.08,.043))
    bedding(*data,portion=1,displace=(.096,.066,-.005))
    chipped_edges(.18,-1.15,2.7,.74,245)


def ripple_steps():
    # The beds descend toward the walk through the arch.
    bedding('Upper rippled ledge',(-.57,1.18),(2.13,.79),.57,.23,-.19,3,4.29)
    bedding('Middle ripple cast',(.01,.06),(2.27,.96),.35,.16,-.23,3,2.36)
    bedding('Lower ripple tongue',(.58,-1.06),(1.76,.72),.115,.13,-.18,3,1.27)
    chipped_edges(.32,-1.76,3.11,.62,827)


def burrow_cast():
    bedding('Channelled siltstone',(.12,0),(1.21,.82),.44,.38,.16,2,5.63)
    bedding('Detached toe',(-.88,-.47),(.57,.34),.10,.14,.21,None,1.83)
    chipped_edges(-.09,-.95,1.88,.76,661)


if __name__=='__main__':
    kit.build_collection([('CarbonFrondLedge',frond_ledge),('SplitFanLeaf',paired_fans),
                          ('AncientRippleSteps',ripple_steps),('BurrowCast',burrow_cast)],
                         HERE/'SouthRidgeShore.blend',kit.OUT)
