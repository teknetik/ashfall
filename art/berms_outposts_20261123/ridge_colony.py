"""Mud-built chambers on the South Ridge arch and a fallen chamber showing its grass lining."""
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import author as kit
from author import TAU, part, path

clay="WFD_Sand"
earth="TR_Timber"
straw="TR_TimberFresh"
for name,colour in [(clay,(.55,.42,.28)),(earth,(.21,.15,.10)),(straw,(.61,.48,.28))]:
    kit.mats[name]=bpy.data.materials.new(name)
    kit.mats[name].diffuse_color=(*colour,1)


def chamber(origin,scale,bearing,tilt,seed,broken=False,short_mouth=False):
    rng=random.Random(seed)
    depth=Vector((math.sin(bearing),-math.cos(bearing),-.13)).normalized()
    cross=Vector((-depth.y,depth.x,0)).normalized()
    up=cross.cross(depth).normalized()
    if up.z<0:up=-up
    origin=Vector(origin)
    # Both faces of the hollow wall continue through a rolled entrance lip.
    sections=[(-.204,.071,.077,.059),(-.174,.133,.130,.047),(-.108,.172,.156,.027),
              (.012,.180,.153,.004),(.103,.162,.137,.002),(.158,.131,.108,.014),
              (.212,.091,.077,.038),(.255,.064,.057,.047),(.270,.062,.054,.043)]
    if short_mouth:sections=sections[:6]
    def point(d,w,h,centre,a):
        wav=1+.034*math.sin(a*3+seed)+.028*math.sin(a*7-d*27)+.016*math.cos(a*13+d*41)
        x=w*math.cos(a)*wav
        z=h*math.sin(a)*wav+centre+tilt*x+.010*math.cos(3*a+seed+d*19)
        return origin+scale*(depth*d+cross*x+up*z)
    count=42
    profiles=sections+[(d-.004,max(.018,w-.019),max(.018,h-.019),zc)
                       for d,w,h,zc in reversed(sections)]
    vv=[point(*section,TAU*j/count) for section in profiles for j in range(count)]
    faces=[]
    for k in range(len(profiles)-1):
        layer=min(k,len(profiles)-2-k)
        for j in range(count):
            a=TAU*(j+.5)/count
            if broken and layer>=2 and math.sin(a) > .33+.22*math.sin(3*a+layer*.6)-layer*.07:
                continue
            faces.append((k*count+j,k*count+(j+1)%count,(k+1)*count+(j+1)%count,(k+1)*count+j))
    faces.append(tuple(reversed(range(count))))
    faces.append(tuple(range((len(profiles)-1)*count,len(profiles)*count)))
    if broken:
        # Bridge the exposed wall thickness at each newly fractured edge.
        boundary={}
        for face in faces:
            for a,b in zip(face,face[1:]+face[:1]):
                edge=tuple(sorted((a,b)))
                if edge in boundary:boundary.pop(edge)
                else:boundary[edge]=(a,b)
        def inner(v):return (len(profiles)-1-v//count)*count+v%count
        for a,b in boundary.values():
            if max(a,b)>=len(sections)*count:continue
            if tuple(sorted((inner(a),inner(b)))) in boundary:
                faces.append((b,a,inner(a),inner(b)))
    obj=part("Fractured chamber wall" if broken else "Hollow pellet chamber",vv,faces,clay,collision=True)
    obj.data.materials.append(kit.mats[earth])
    for face in obj.data.polygons:
        if min(face.vertices)//count>=len(sections):face.material_index=1
    # Overlapping mud pellets follow the curvature, with smaller additions toward the mouth.
    pellets=[];patches=[]
    courses=[]
    for k in range(1,len(sections)-1):
        previous,current=sections[k-1:k+1]
        steps=max(1,round((current[0]-previous[0])/.026))
        for row in range(steps):
            t=(row+1)/steps
            courses.append((k,[a+(b-a)*t for a,b in zip(previous,current)]))
    for course,(k,(d,w,h,zc)) in enumerate(courses):
        how_many=round(32*(w/.17))
        for j in range(how_many):
            a=TAU*(j+.44*(course%2)+rng.uniform(-.25,.25))/how_many
            if broken and k>=2 and math.sin(a)>.24+.22*math.sin(3*a+k*.6)-k*.07:continue
            seat=point(d+rng.uniform(-.006,.006),w,h,zc,a)
            normal=(cross*math.cos(a)+up*math.sin(a)).normalized()
            tangent=(-cross*math.sin(a)+up*math.cos(a)).normalized()
            halfw=scale*rng.uniform(.013,.025)
            halfd=scale*rng.uniform(.014,.023)
            height=scale*rng.uniform(.0016,.0043)
            start=len(pellets)
            for m in range(8):
                b=TAU*m/8
                pellets.append(seat+tangent*halfw*(math.cos(b)+.22*math.sin(b))
                               +depth*halfd*math.sin(b)-normal*.003)
            pellets.extend([seat+normal*height+tangent*halfw*.37,seat+normal*height-tangent*halfw*.37])
            facets=[(m,(m+1)%8,8 if m in (0,1,6,7) else 9) for m in range(8)]
            facets.extend([(2,9,8),(6,8,9)])
            for face in facets:
                ia,ib,ic=[start+q for q in face]
                if (pellets[ib]-pellets[ia]).cross(pellets[ic]-pellets[ia]).dot(normal)<0:
                    ib,ic=ic,ib
                patches.append((ia,ib,ic))
    part("Pressed rows of mud pellets",pellets,patches,clay,smooth=True,fine=True)
    if broken:
        for i in range(23):
            phi=rng.uniform(-2.9,-.25)
            points=[]
            for m in range(10):
                d=-.14+.28*m/9
                a=phi+.29*math.sin(m*.54+i)
                points.append(point(d,.120,.095,.023,a))
            path("Dry blade in the lining",points,.0027*scale,straw,fine=i%2==0)


def colony():
    kit.kit["collision_ratio"]=.24
    # Ceiling positions measured by ray casting the original WindWindow mesh in Blender.
    # The collection's mounting point is (-1.8,-.10,2.60) in the arch's Blender coordinates.
    for index,(x,y,z,dx,dz,size,yaw) in enumerate([
        (-2.47,-.12,2.955,.71,-.67,1.04,-.18),
        (-2.12,-.04,3.2166,.39,-.90,1.03,.16),
        (-1.80,-.13,3.3340,.39,-.90,1.07,-.02),
        (-1.49,-.02,3.5140,.42,-.84,.88,.20),
        (-1.19,-.11,3.5841,.09,-.92,.91,-.12)]):
        origin=(x+1.8+dx*.064,y+.10-.014,z-2.60+dz*.064)
        chamber(origin,size,yaw,dx*.31,67+index,short_mouth=index==1)

    # A fork of dry wood caught in the lowest chamber offers two bearing points for the feet.
    path("Embedded fork",[(-.626,-.168,.227),(-.641,-.261,.241),(-.656,-.348,.252),
         (-.682,-.428,.258),(-.705,-.491,.246)],.009,earth)
    path("Perching fork",[(-.649,-.316,.246),(-.660,-.361,.253),(-.674,-.423,.264),
         (-.665,-.455,.259),(-.656,-.481,.256)],.0061,earth)
    path("Worn fork tip",[(-.690,-.454,.254),(-.720,-.466,.259),(-.737,-.480,.264)],.0038,straw)


def fallen():
    kit.kit["collision_ratio"]=.35
    chamber((0,0,.118),.95,-.46,-.26,72,broken=True)
    for i,(x,y,z) in enumerate([(.16,-.13,.03),(.22,-.06,.022),(.18,.19,.018),(-.17,-.21,.017)]):
        rng=random.Random(540+i)
        vv=[(x+.046*math.cos(j*TAU/6)*rng.uniform(.8,1.4),
             y+.033*math.sin(j*TAU/6)*rng.uniform(.8,1.3),z+rng.uniform(-.012,.011)) for j in range(6)]
        vv.extend((px,py,pz-.015) for px,py,pz in vv[:])
        fs=[tuple(range(6)),tuple(reversed(range(6,12)))]
        fs.extend((j,j+6,(j+1)%6+6,(j+1)%6) for j in range(6))
        part("Detached clay flake",vv,fs,clay,collision=True)


if __name__=="__main__":
    destination=Path(sys.argv[-1]) if "--" in sys.argv else kit.OUT
    from ridge_birds import bird
    kit.build_collection([("MudNestColony",colony),("FallenNestShell",fallen),
                          ("PerchedRidgeBird",bird),("FlyingRidgeBird",lambda:bird(True))],
                         HERE/"RidgeColony.blend",destination)
