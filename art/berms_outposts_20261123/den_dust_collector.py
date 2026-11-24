"""The cyclone separator that once collected dust at the end of the wash conveyor."""
import math
import sys
from pathlib import Path
from mathutils import Vector
import bpy

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import author as kit
from author import bar,box,foot,ivory,label,lathe,part,path,pipe,rubber,rust,steel,teal
from exploration import brass,ochre,wood

TAU=math.tau


def sector(name,x,y,rings,start,span,mat,segments,solid=False):
    verts=[]
    for z,r in rings:
        for i in range(segments+1):
            a=start+span*i/segments
            verts.append((x+r*math.cos(a),y+r*math.sin(a),z))
    stride=segments+1
    faces=[(j*stride+i,j*stride+i+1,(j+1)*stride+i+1,(j+1)*stride+i)
           for j in range(len(rings)-1) for i in range(segments)]
    obj=part(name,verts,faces,mat,smooth=True,collision=solid)
    for face in obj.data.polygons:
        j,i=divmod(face.index,segments)
        for loop,(k,l) in zip(face.loop_indices,[(i,j),(i+1,j),(i+1,j+1),(i,j+1)]):
            obj.data.uv_layers.active.data[loop].uv=(k*span*rings[l][1]/segments,rings[l][0])
    return obj


def tower():
    for x in (-1.10,1.10):
        for y in (-1.09,1.09):
            foot(x,y,.14)
            box("Riveted standard",(x,y,2.11),(.16,.16,3.88),teal,collision=True)
            for z in (1.10,2.48,3.60):
                box("Fish plate",(x,y-.085,z),(.184,.027,.29),rust)
                for h in (-.087,.087):
                    pipe("Plate rivet",(x,y-.102,z+h),(x,y-.13,z+h),.026,steel,8,fine=True)
        bar("East or west face tie",(x,-1.11,3.76),(x,1.11,3.76),.16,.18,rust,collision=True)
        bar("Frame diagonal",(x,-1.09,.27),(x,1.09,3.66),.073,.08,rust)
    for y in (-1.09,1.09):
        bar("Front or rear tie",(-1.10,y,3.76),(1.10,y,3.76),.16,.18,steel,collision=True)
    bar("Back diagonal",(-1.10,1.09,.25),(1.10,1.09,3.65),.082,.083,rust)
    for sx in (-1,1):
        for sy in (-1,1):
            bar("Diagonal vessel saddle",(sx*1.08,sy*1.08,3.72),(sx*.756,sy*.756,3.84),.26,.13,rust,collision=True)
            bar("Saddle knee",(sx*1.08,sy*1.08,3.20),(sx*.808,sy*.808,3.76),.113,.12,steel)
    # The separated sheets preserve their rolled edges. Two upper sheets retain their pale topcoat.
    for i in range(9):
        a=i*TAU/9
        span=TAU/9-.003
        sector("Rolled cone segment",0,0,[(1.65,.219),(1.78,.237),(3.74,1.12),(3.84,1.13)],a,span,
               teal if i not in (0,4,5) else rust,7,True)
        sector("Cylinder stave",0,0,[(3.84,1.13),(5.41,1.13),(5.49,1.111)],a,span,
               ivory if i in (1,5) else teal,7,True)
        sector("Rolled vertical seam",0,0,[(3.84,1.146),(5.46,1.146)],a-.012,.021,rust,2)
        for z in (3.98,4.26,4.54,4.82,5.10,5.36):
            c,s=math.cos(a),math.sin(a)
            pipe("Seam rivet",(1.13*c,1.13*s,z),(1.161*c,1.161*s,z),.023,steel,8,fine=True)
    for z,r in [(1.68,.252),(2.61,.640),(3.80,1.176),(4.91,1.157),(5.48,1.166)]:
        sector("External band",0,0,[(z-.034,r-.025),(z-.028,r),(z+.028,r),(z+.035,r-.025)],0,TAU,rust,56)
    sector("Conical head",0,0,[(5.48,1.113),(5.64,.965),(5.80,.38)],0,TAU,teal,52,True)
    # Open exhaust elbow. Separate inner wall and lip leave the broken end hollow against the sky.
    curve=[]
    for j in range(10):
        a=j*math.pi/18
        curve.append((-.72*(1-math.cos(a)),0,5.80+.72*math.sin(a)))
    curve.extend([(-1.03,0,6.52),(-1.42,.04,6.51)])
    n=28
    for radius,mat,inside in [(.355,ivory,False),(.325,steel,True)]:
        vs=[];faces=[]
        for i,centre in enumerate(curve):
            p=Vector(centre)
            direction=(Vector(curve[min(len(curve)-1,i+1)])-Vector(curve[max(0,i-1)])).normalized()
            y=Vector((0,1,0));v=direction.cross(y).normalized()
            for j in range(n):
                a=j*TAU/n
                lip=.08*math.sin(a*4+.5)+.039*math.cos(a*7) if i==len(curve)-1 else 0
                vs.append(p+radius*(y*math.cos(a)+v*math.sin(a))+direction*lip)
        for i in range(len(curve)-1):
            for j in range(n):
                face=(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j)
                faces.append(tuple(reversed(face)) if inside else face)
        part("Outer exhaust" if not inside else "Sooted exhaust lining",vs,faces,mat,smooth=True,collision=not inside)
    for j in (2,5,8):
        p=Vector(curve[j])
        d=(Vector(curve[j+1])-Vector(curve[j-1])).normalized()
        # A hollow sleeve encircles each crimped joint.
        y=Vector((0,1,0));v=d.cross(y).normalized()
        vs=[p+d*offset+r*(y*math.cos(i*TAU/n)+v*math.sin(i*TAU/n))
            for offset,r in [(-.030,.354),(-.025,.373),(.025,.373),(.030,.354)] for i in range(n)]
        part("Exhaust seam",vs,[(k*n+i,k*n+(i+1)%n,(k+1)*n+(i+1)%n,(k+1)*n+i)
             for k in range(3) for i in range(n)],rust,smooth=True)
    box("Tangential receiver",(.62,.85,4.94),(1.53,.58,.67),teal,collision=True)
    for x in (.98,1.37):
        box("Intake flange",(x,.85,4.94),(.074,.69,.78),rust)
    lathe("Rotary discharge",(0,0,1.48),(0,0,1),[(0,.195),(.060,.26),(.17,.23),(.23,.235)],steel,36,collision=True)
    for x in (-.34,.34):
        pipe("Airlock bearing",(x*.56,0,1.58),(x,0,1.58),.072,brass,16)
    box("Front plate",(0,-1.14,4.39),(.91,.044,.41),ochre)
    label("DUST  04",(0,-1.17,4.39),.73,steel)
    for x in (-.37,.37):
        for z in (4.24,4.54):
            pipe("Maker plate pin",(x,-1.163,z),(x,-1.181,z),.020,steel,8)
    # The cleanout hatch sits on the cone, slightly inclined to match its slope.
    for z,r in [(2.38,.512),(2.48,.559)]:
        path("Inspection handle",[(-.123,-r,z),(-.12,-r-.118,z+.028),(.12,-r-.118,z+.028),(.123,-r,z)],.016,brass)


if __name__=="__main__":
    destination=Path(sys.argv[-1]) if "--" in sys.argv else kit.OUT
    from den_dust_fittings import takeoff,skip
    kit.build_collection([("DenDustCyclone",tower),("HopperDustHood",takeoff),("CollectorSkip",skip)],
                         HERE/"DenDustLine.blend",destination)
