"""Validate the distant model independently of the close model's review."""
import bpy,json,sys
from pathlib import Path
H=Path(__file__).resolve().parent
bpy.ops.wm.open_mainfile(filepath=str(H/'residential-finish.blend'))
sys.path.append(str(H.parents[1]/'.claude/skills/scenario-blender-expert/scripts'))
import bx_audit
objects=[o for o in bpy.data.collections['Residential_LOD1'].objects if o.type=='MESH']
r=bx_audit.deliverable(objects,profile='game',eps=.00001,tol=.002,gap=.02,ground=-2.4)
(H/'review/delivery-audit-lod1.json').write_text(json.dumps(r,indent=1))
print('LOD1_AUDIT '+json.dumps({'passed':r['pass'],'errors':r['errors']}),flush=True)
if not r['pass']:raise RuntimeError('Distant residential mesh audit failed')
