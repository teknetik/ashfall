import bpy,sys,json
from pathlib import Path
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent
bpy.ops.wm.open_mainfile(filepath=str(H/'residential-finish.blend'))
meshes=[bpy.data.objects['Residential_'+part+'_LOD1'] for part in ['Masonry','Trim']]
o=bpy.data.objects['Residential_Fittings_LOD1'];out=[]
for other in meshes:
 m=other.data;tree=BVHTree.FromPolygons([v.co for v in m.vertices],[list(p.vertices) for p in m.polygons])
 for f in o.data.polygons:
  for loc,n,i,d in tree.find_nearest_range(f.center,.00001):
   if f.normal.dot(n)<.999:continue
   g=m.polygons[i]
   out.append({'a':o.name,'b':other.name,'center':list(f.center),'normal':list(f.normal),'aMat':o.data.materials[f.material_index].name,'bMat':m.materials[g.material_index].name,'av':[list(o.data.vertices[k].co) for k in f.vertices],'bv':[list(m.vertices[k].co) for k in g.vertices]})
(H/'review/seam-pairs-lod1.json').write_text(json.dumps(out,indent=1))
print(json.dumps(out[:12]))
