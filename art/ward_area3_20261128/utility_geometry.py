"""Outdoor water/laundry shelter and double-faced retaining walls; original Ward kit."""
import bpy,random,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from mathutils import Vector
import author_cistern_lane as A
from author_cistern_lane import W,Part,Frame,fill_wall,framebox,box,finalize_parts,clean,export,tri_count,H,OUT

def utility(lod):
    W.set_state(lod,random.Random(281103),'CisternUtility');W.reset_materials()
    col=bpy.data.collections.new('Utility_LOD'+str(lod));bpy.context.scene.collection.children.link(col)
    stone=Part('Utility_Stone_LOD'+str(lod));steel=Part('Utility_Steel_LOD'+str(lod),False)
    # A shared open-sided wash shelter; all posts have ground plates and braces.
    for x in [77,81]:
        for z in [-77,-70]:
            box(steel,(x-.14,0,z-.14),(x+.14,.045,z+.14),'VH_Steel')
            box(steel,(x-.045,.045,z-.045),(x+.045,3.08,z+.045),'VH_PaintedSteel')
            dz=.65 if z==-77 else -.65
            steel.tube([(x,2.42,z),(x,3.04,z+dz)],.035,'VH_Steel',8)
    for z in [-77,-73.5,-70]:box(steel,(76.9,2.99,z-.055),(81.1,3.10,z+.055),'VH_Steel')
    for i in range(8):
        z=-77.25+i*.95
        box(steel,(76.7,3.11,z),(81.3,3.16,z+.92),'VH_PaintedSteel' if i%3 else 'WS_CladTeal',.005)
        box(steel,(76.7,3.16,z+.02),(81.3,3.19,z+.04),'VH_Steel',.003)
    # Two genuinely hollow stone wash troughs, with pipe and tap hardware.
    for z in [-75.6,-72.1]:
        box(stone,(79.7,0,z-.85),(80.7,.12,z+.85),'VH_AshlarRough')
        box(stone,(79.7,.12,z-.85),(79.84,.85,z+.85),'VH_PodiumSlab')
        box(stone,(80.56,.12,z-.85),(80.7,.85,z+.85),'VH_PodiumSlab')
        for zz in [z-.85,z+.71]:box(stone,(79.84,.12,zz),(80.56,.85,zz+.14),'VH_PodiumSlab')
        steel.tube([(80.85,.2,z),(80.85,1.2,z),(80.4,1.2,z),(80.4,1.07,z)],.027,'VH_Steel',10)
        steel.tube([(80.73,1.2,z-.1),(80.73,1.2,z+.1)],.018,'VH_Brass',8)
    steel.tube([(80.85,.2,-76.4),(80.85,.2,-71.3)],.05,'VH_Steel',10,clamps=1)
    # Dressed raised pedestal, a compact service cistern and hoop-repaired tank.
    box(stone,(66.9,0,-68.9),(69.1,.45,-66.7),'VH_AshlarRough')
    steel.tube([(68,.45,-67.8),(68,2.45,-67.8)],.83,'VH_PaintedSteel',32 if lod==0 else 16)
    for y in [.55,1.35,2.35]:steel.tube([(68,y-.035,-67.8),(68,y+.035,-67.8)],.86,'VH_Steel',32 if lod==0 else 16)
    steel.tube([(68,2.45,-67.8),(68,2.56,-67.8)],.25,'VH_Steel',16)
    steel.tube([(68,.75,-67.8),(69.18,.75,-67.8),(69.18,.58,-67.8)],.045,'VH_Steel',10)
    finalize_parts([stone,steel]);objects=[p.build(col,ground_y=0,macro=.04) for p in [stone,steel]]
    # Garments hang beside the work surfaces, well above the pedestrian corridor.
    F=Frame((80.85,0,-76.8),(0,0,1),(-1,0,0))
    for i in range(3):
        ob=A.textile(F,'Utility_drying_'+str(i)+'_LOD'+str(lod),1.4+i*1.65,.9,1.0,2.65,['WS_ClothBone','WS_ClothIndigo','WS_ClothMadder'][i],kind='shirt' if i!=1 else 'trousers',lod=lod,depth=0)
        for c in list(ob.users_collection):c.objects.unlink(ob)
        col.objects.link(ob);objects.append(ob)
    # A continuous visible line between the shelter posts supports the garments.
    line=Part('Utility_Line_LOD'+str(lod),False);line.tube([(80.85,2.68,-76.9),(80.85,2.63,-73.5),(80.85,2.68,-70.1)],.008,'VH_Steel',6)
    line.tube([(81,2.68,-77),(80.85,2.68,-76.9)],.018,'VH_Steel',8);line.tube([(81,2.68,-70),(80.85,2.68,-70.1)],.018,'VH_Steel',8)
    line.finalize();objects.append(line.build(col,ground_y=0))
    cleanup={o.name:clean(o) for o in objects};export(objects,OUT/('Utility_LOD'+str(lod)+'.glb'))
    return dict(building='Utility',lod=lod,triangles=tri_count(objects),cleanup=cleanup)

def boundary(lod):
    W.set_state(lod,random.Random(281104),'CisternBoundary');W.reset_materials()
    col=bpy.data.collections.new('Boundary_LOD'+str(lod));bpy.context.scene.collection.children.link(col)
    p=Part('Boundary_Masonry_LOD'+str(lod));trim=Part('Boundary_Coping_LOD'+str(lod))
    for name,o,u,n,length in [('east',(86,0,-86),(0,0,1),(-1,0,0),41),('south',(60.3,0,-86),(1,0,0),(0,0,1),25.7),('north',(86,0,-45),(-1,0,0),(0,0,-1),25.7)]:
        F=Frame(o,u,n);courses=[i*.4 for i in range(8)]+[3]
        fill_wall(p,F,0,length,courses,[],key=name)
        fill_wall(p,Frame(Vector(o)-Vector(n)*.3,u,tuple(-v for v in n)),0,length,courses,[],key=name+'_back')
        framebox(trim,F,0,length,2.85,3,-.4,.15,'VH_PodiumSlab')
        framebox(trim,F,0,length,-2.4,0,-.3,0,'VH_AshlarRough',.005)
    # Area 2 already has a dressed eastern face; retain it without coplanar duplication.
    for z in [-85.1,-80.9,-53.1,-48.9]:box(trim,(59.925,0,z-.025),(60.365,3,z+.025),'VH_AshlarRough',.005)
    finalize_parts([p,trim]);objects=[q.build(col,ground_y=0,macro=.07) for q in [p,trim]]
    cleanup={o.name:clean(o) for o in objects};export(objects,OUT/('Boundary_LOD'+str(lod)+'.glb'))
    return dict(building='Boundary',lod=lod,triangles=tri_count(objects),cleanup=cleanup)

def main():
    for o in list(bpy.data.objects):bpy.data.objects.remove(o,do_unlink=True)
    rows=[]
    for spec in A.BUILDINGS:
        for lod in [0,1]:rows.append(A.make(*spec,lod))
    for lod in [0,1]:rows.extend([utility(lod),boundary(lod)])
    (H/'blender-models.json').write_text(json.dumps(rows,indent=2))
    bpy.ops.wm.save_as_mainfile(filepath=str(H/'cistern-lane.blend'))
    print('RESULT '+json.dumps(rows),flush=True)
if __name__=='__main__':main()
