import bpy,sys,json
from pathlib import Path
from mathutils.bvhtree import BVHTree
from mathutils import Vector
H=Path(__file__).resolve().parent
bpy.ops.wm.open_mainfile(filepath=str(H/'residential-finish.blend'))
out={}
for name in ['Residential_Room_LOD0','Residential_Trim_LOD0']:
 o=bpy.data.objects[name];m=o.data;v=[v.co for v in m.vertices];polys=[list(p.vertices) for p in m.polygons];tree=BVHTree.FromPolygons(v,polys)
 pairs=[]
 for f in m.polygons:
  for loc,n,i,d in tree.find_nearest_range(f.center,.00001):
   if i<=f.index or f.normal.dot(n)<.999:continue
   g=m.polygons[i]
   if set(f.vertices).intersection(g.vertices):continue
   pairs.append({'a':f.index,'b':i,'center':list(f.center),'normal':list(f.normal),'av':[list(v[k]) for k in f.vertices],'bv':[list(v[k]) for k in g.vertices]})
 out[name]=pairs
(H/'review/seam-pairs.json').write_text(json.dumps(out,indent=1))
print(json.dumps(out))
