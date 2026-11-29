import bpy,json,sys
from pathlib import Path
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import utility_geometry as U
bpy.ops.wm.open_mainfile(filepath=str(H/'seed-court.blend'))
for col in list(bpy.data.collections):
 if col.name.startswith('Utility_LOD'):
  for o in list(col.objects):bpy.data.objects.remove(o,do_unlink=True)
  bpy.data.collections.remove(col)
rows=[j for j in json.loads((H/'blender-models.json').read_text()) if j['building']!='Utility']
for lod in [0,1]:rows.append(U.utility(lod))
(H/'blender-models.json').write_text(json.dumps(rows,indent=2));bpy.ops.wm.save_as_mainfile(filepath=str(H/'seed-court.blend'))
