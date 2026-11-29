import bpy,bmesh,sys,json
from pathlib import Path
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent
bpy.ops.wm.open_mainfile(filepath=str(H/'residential-finish.blend'))
a=bpy.data.objects['Residential_Fittings_LOD0'];b=bpy.data.objects['Residential_Masonry_LOD0']
sys.path.append(str(H.parents[1]/'.claude/skills/scenario-blender-expert/scripts'));import bx_audit
bm=bx_audit._welded(b,True,.000062)[0];bm.normal_update();tree=BVHTree.FromBMesh(bm)
am=bx_audit._welded(a,True,.000062)[0];am.normal_update()
for f in am.faces:
 c=f.calc_center_median();n=f.normal
 for loc,hn,idx,d in tree.find_nearest_range(c,.00001):
  if n.dot(hn)>.999 and ((c-loc)-(c-loc).dot(hn)*hn).length<.0000001:print('COPLANAR',f.index,'Unity',[-c.x,c.z,-c.y],'normal',list(n),'material',a.data.materials[f.material_index].name,flush=True)
bm.free()

tree2=BVHTree.FromBMesh(am)
bm=bx_audit._welded(b,True,.000062)[0]
for f in bm.faces:
 c=f.calc_center_median();n=f.normal
 for loc,hn,idx,d in tree2.find_nearest_range(c,.00001):
  if n.dot(hn)>.999 and ((c-loc)-(c-loc).dot(hn)*hn).length<.0000001:print('REVERSE_COPLANAR',f.index,'Unity',[-c.x,c.z,-c.y],'normal',list(n),'material',b.data.materials[f.material_index].name,'other',idx,list(loc),'othermat',a.data.materials[am.faces[idx].material_index].name,flush=True)
bm.free();am.free()
