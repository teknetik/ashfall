"""Works supported yard and graded service roads, authored source geometry.

No runtime generation. The road centre is an explicit mesh edge, so its height
matches the declared grade. Exact mitered X/Z footprints are exported for the
attribute-preserving terrain cutter; rectangular diagonal cuts are unsuitable.
"""
import json,math,random,sys
from pathlib import Path
import bpy
from mathutils import Vector
H=Path(__file__).resolve().parent;R=H.parents[1]
sys.path.insert(0,str(H));import author_works as A
W=A.W;Part=A.Part
OUT=H/'staged-models'
layout=json.loads((H/'layout-draft.json').read_text())
EXTERNAL=layout['routes'][:3]
JOIN_POINTS=[Vector((126,-42)),Vector((132,-42)),Vector((134.5,-42))]
def miter(points,width):
    ps=[Vector(p) for p in points];result=[];half=width/2
    for i,p in enumerate(ps):
        a=Vector((ps[max(0,i-1)].x,ps[max(0,i-1)].z));b=Vector((p.x,p.z));c=Vector((ps[min(len(ps)-1,i+1)].x,ps[min(len(ps)-1,i+1)].z))
        before=(b-a).normalized() if i else (c-b).normalized();after=(c-b).normalized() if i<len(ps)-1 else before
        n0=Vector((-before.y,before.x));n1=Vector((-after.y,after.x));n=(n0+n1).normalized();factor=half/max(.3,n.dot(n1));offset=n*factor
        result.append((Vector((p.x+offset.x,p.y,p.z+offset.y)),p.copy(),Vector((p.x-offset.x,p.y,p.z-offset.y))))
    return result
def block(part,top,material,bottom=-2.4):
    # Existing kit expects the lower ring clockwise when viewed from above.
    lo=[(p.x,bottom,p.z) for p in top];hi=[tuple(p+Vector((0,.02,0))) for p in top]
    bid=part.new_block(tint=(.5,.5,.5),erode=0)
    part.hexa(lo+hi,material,bid)
def start(name,lod):
    W.set_state(lod,random.Random('works-ground-'+name),'WorksGround'+name);W.reset_materials();W.WEAR['ground_y']=1.2
    c=bpy.data.collections.new('WorksGround_'+name+'_LOD'+str(lod));bpy.context.scene.collection.children.link(c)
    return c,Part(name+'_Surface_LOD'+str(lod),False),Part(name+'_Retaining_LOD'+str(lod)),Part(name+'_Rail_LOD'+str(lod),False)
def finish(name,lod,col,parts):
    A.finalize_parts(parts);objects=[p.build(col,ground_y=1.2,macro=.10,splash=.3) for p in parts if p.bm.faces]
    cleanup={o.name:A.clean(o) for o in objects};A.export(objects,OUT/(name+'_LOD'+str(lod)+'.glb'))
    return {'name':name,'lod':lod,'triangles':A.tri_count(objects),'cleanup':cleanup}
def roads(lod):
    name='WorksRoads';col,surface,retaining,rail=start(name,lod)
    polygons=[]
    for route in EXTERNAL:
        rings=miter(route['points'],route['clear_width_m'])
        if route['name'].startswith('Courts'):
            # The joining roads share one grading plane. Independent transverse
            # levels otherwise raise the main route by 107mm where they overlap.
            for ring in rings[-2:]:
                for point in ring:point.y=1.8+.1125*min(0,point.x-126)
        for k,(a,b) in enumerate(zip(rings,rings[1:])):
            # Each half has the precise centreline as an edge. Side retaining
            # fabric descends under the existing terrain, giving physical support.
            for i,j in [(0,1),(1,2)]:block(surface,[a[i],a[j],b[j],b[i]],'VH_PodiumSlab')
            polygon=[[p.x,p.z] for p in [a[0],a[2],b[2],b[0]]]
            polygons.append({'route':route['name'],'segment':k,'polygon_xz':polygon})
            length=(b[1]-a[1]).length;count=max(1,math.ceil(length/2))
            for side in [0,2]:
                for n in range(count):
                    p=a[side].lerp(b[side],n/count);q=a[side].lerp(b[side],(n+1)/count);mid=(p+q)/2
                    # Open junctions: no cross-rail through either joining route.
                    if mid.x<110.8 or any((Vector((mid.x,mid.z))-join).length<5.6 for join in JOIN_POINTS):continue
                    rail.tube([p+Vector((0,.02,0)),p+Vector((0,1.07,0))],.035,'VH_Steel',8 if lod==0 else 6)
                    for h in [.46,1.04]:rail.tube([p+Vector((0,h,0)),q+Vector((0,h,0))],.027,'VH_PaintedSteel',8 if lod==0 else 6)
    (H/'ground-footprints.json').write_text(json.dumps({'yard':{'rect_xz':[126,-62,144,-40],'y':1.2},'roadPolygons':polygons,'routes':EXTERNAL,'supportBottomY':-2.4},indent=2))
    return finish(name,lod,col,[surface,retaining,rail])
def yard(lod):
    name='WorksYard';col,surface,retaining,rail=start(name,lod)
    A.box(surface,(126,-2.4,-62),(144,1.216,-40),'VH_Sand',0)
    # Paving bands stop short of one another, avoiding coplanar road junctions.
    A.box(surface,(135.7,1.216,-61.0),(137.7,1.24,-48.5),'VH_PodiumSlab',0)
    A.box(surface,(128.8,1.216,-54),(135.7,1.24,-51.7),'VH_PodiumSlab',0)
    A.box(surface,(137.7,1.216,-50.5),(142,1.24,-48.5),'VH_PodiumSlab',0)
    # Broken external shoulder parapets; important passages remain completely open.
    for x0,x1 in [(126,130),(132,135),(138,144)]:
        A.box(retaining,(x0,1.2,-62),(x1,1.65,-61.76),'VH_AshlarRough')
    for z0,z1 in [(-61,-57),(-55,-51),(-49,-45)]:
        for x in [126.05,143.95]:
            for z in [z0,z1]:rail.tube([(x,1.2,z),(x,2.3,z)],.04,'VH_Steel',8)
            for h in [1.75,2.27]:rail.tube([(x,h,z0),(x,h,z1)],.027,'VH_PaintedSteel',8)
    return finish(name,lod,col,[surface,retaining,rail])
def main():
    OUT.mkdir(exist_ok=True)
    if any(c.name.startswith('WorksGround_') for c in bpy.data.collections):raise RuntimeError('Works ground already authored; explicitly review before replacing owned collections')
    rows=[]
    for lod in [0,1]:rows.extend([roads(lod),yard(lod)])
    cols={c for c in bpy.data.collections if c.name.startswith('WorksGround_')};bpy.data.libraries.write(str(H/'works-ground-source.blend'),cols)
    (H/'ground-model-audit.json').write_text(json.dumps(rows,indent=2));print('RESULT '+json.dumps(rows),flush=True)
if __name__=='__main__':main()
