"""Make the editable source self-contained; geometry, controls and portable GLB are unchanged."""
import bpy,json,os
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
bpy.context.window.scene=bpy.data.scenes['RH_SOURCE']
before=[{'image':i.name,'path':i.filepath,'packed':bool(i.packed_file)} for i in bpy.data.images if i.source=='FILE' and i.size[0]>0]
bpy.ops.file.make_paths_relative()
bpy.ops.file.pack_all()
images=[i for i in bpy.data.images if i.source=='FILE' and i.size[0]>0]
missing=[i.name for i in images if not i.packed_file]
if missing:raise RuntimeError(('Images failed to pack',missing))
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'road-hauler-r2.blend'))
(ROOT/'review/packed-source.json').write_text(json.dumps({'pid':os.getpid(),'unit':os.environ.get('RH_UNIT'),'packedImages':len(images),'before':before,'missing':missing,'status':'Saved self-contained source; verify packed images and mechanics in a fresh process'},indent=2))
print('RH_PACKED_SOURCE',len(images),flush=True)
