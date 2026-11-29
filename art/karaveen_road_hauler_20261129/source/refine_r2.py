"""Scoped mesh refinements matching build_hauler.py; fresh reopen QA follows in another process."""
import bpy,sys,json,math,os
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/'source'))
import export_hauler
export_hauler.apply_pose(export_hauler.pose(1),1)
col=bpy.data.collections['Road Hauler 02'];tyres=[];labels=[]
for o in col.objects:
    if o.type!='MESH':continue
    if o.name.startswith('RH_tyre'):
        hub=bpy.data.objects['RH_'+o['component_id']].matrix_world.translation.copy();inv=o.matrix_world.inverted();count=0
        for v in o.data.vertices:
            world=o.matrix_world@v.co;d=world-hub;r=math.hypot(d.x,d.z)
            if abs(r-.31)<1e-4:
                d.x*=.435/r;d.z*=.435/r;v.co=inv@(hub+d);count+=1
        if count!=168:raise RuntimeError(('Unexpected bead vertices',o.name,count))
        o.data.update();tyres.append({'part':o.name,'verticesChanged':count,'beadRadius':.435})
    if o.name.startswith('RH_isolation_label'):
        m=o.matrix_world.copy();m.translation+=Vector((-.38,0,-.04));o.matrix_world=m;o.scale*=.065/.07;labels.append(o.name)
if len(tyres)!=6 or len(labels)!=2:raise RuntimeError((len(tyres),labels))
bpy.context.view_layer.update()
(ROOT/'review/bead-label-refinement.json').write_text(json.dumps({'pid':os.getpid(),'unit':os.environ.get('RH_UNIT'),'tyres':tyres,'labels':labels,'status':'Source refined; fresh reopen/mechanical/export/render checks pending'},indent=2))
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'road-hauler-r2.blend'))
print('RH_BEAD_LABEL_REFINED',len(tyres),len(labels),flush=True)
