"""Isolated original Freight source draft; run only by the released scene owner.

Uses Karaveen's new original construction helpers, not a copied saved district.
"""
import json,random,sys
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[1]
sys.path.insert(0,str(R/'art/ward_area5_karaveen_20261128'))
import author_karaveen as A
import bpy
OUT=H/'staged-models'
def gantry(lod):
    name='UnloadingGantry';col,stone,frame,patch=A.start(name,lod)
    for x in [65,72]:
        for z in [43,47]:
            A.box(stone,(x-.24,0,z-.24),(x+.24,.18,z+.24),'VH_AshlarRough')
            A.box(frame,(x-.095,.12,z-.095),(x+.095,4.7,z+.095),'VH_Steel')
            frame.tube([(x,.2,z),(x+(.7 if x==65 else -.7),4.45,z)],.045,'VH_Steel',8)
    for z in [43,47]:A.box(frame,(64.7,4.5,z-.09),(72.3,4.7,z+.09),'VH_Steel')
    for x in [65,72]:frame.tube([(x,4.5,43),(x,4.5,47)],.06,'VH_Steel',8)
    A.box(frame,(68.4,4.35,42.7),(68.6,4.5,47.3),'VH_PaintedSteel')
    A.box(patch,(68.3,4.08,44.5),(68.7,4.35,45.0),'WS_ContainerRust')
    frame.tube([(68.5,4.09,44.75),(68.5,2.8,44.75)],.025,'VH_Steel',8)
    frame.tube([(68.5,2.8,44.75),(68.5,2.65,44.9),(68.5,2.8,45.0)],.035,'VH_Steel',8)
    extras=[A.cloth(col,name+'_patchcanvas_LOD'+str(lod),64.8,72.2,42.8,44.0,4.8,'WS_ClothIndigo',lod)]
    return A.finish(name,lod,col,[stone,frame,patch],extras)
def apron(lod):
    name='FreightApron';col,stone,frame,patch=A.start(name,lod)
    A.box(patch,(60,-2.2,36),(92,0,68),'VH_Sand',0)
    A.box(patch,(77.9,-2.2,32),(82.1,.012,68),'VH_PodiumSlab',0)
    A.box(patch,(58,0,51.9),(77.9,.012,56.1),'VH_PodiumSlab',0)
    for x,z,w,h in [(73.1,58,1.2,8),(82.7,41,1.2,16),(64,42,10,1)]:A.box(stone,(x,0,z),(x+w,.02,z+h),'VH_AshlarRough',.006)
    return A.finish(name,lod,col,[stone,frame,patch])
def main():
    OUT.mkdir(exist_ok=True);A.OUT=OUT
    for o in list(bpy.data.objects):bpy.data.objects.remove(o,do_unlink=True)
    rows=[]
    for lod in [0,1]:
        rows.append(A.shed('NorthStores',62,58,73,66,5.1,'east',lod))
        rows.append(A.shed('DispatchShed',84,41,91,57,4.65,'west',lod))
        rows.extend([gantry(lod),apron(lod)])
    bpy.ops.wm.save_as_mainfile(filepath=str(H/'freight.blend'))
    (H/'model-audit.json').write_text(json.dumps(rows,indent=2));print('RESULT '+json.dumps(rows),flush=True)
if __name__=='__main__':main()
