import sys,bpy,json
from pathlib import Path
h=Path(__file__).resolve().parent;sys.path.insert(0,str(h))
import utility_geometry as G
bpy.ops.wm.open_mainfile(filepath=str(h/'cistern-lane.blend'))
for col in list(bpy.data.collections):
 if col.name.startswith('Boundary_LOD'):
  for o in list(col.objects):bpy.data.objects.remove(o,do_unlink=True)
  bpy.data.collections.remove(col)
rows=[x for x in json.loads((h/'blender-models.json').read_text()) if x['building']!='Boundary']
for lod in [0,1]:rows.append(G.boundary(lod))
(h/'blender-models.json').write_text(json.dumps(rows,indent=2))
bpy.ops.wm.save_as_mainfile(filepath=str(h/'cistern-lane.blend'))
