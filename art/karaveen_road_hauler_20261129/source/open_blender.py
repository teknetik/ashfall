import bpy, addon_utils, os, json
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parent.parent
resume=os.environ.get('RH_RESUME')
if resume:
    path=Path(resume).resolve()
    if path.parent!=ROOT:raise RuntimeError('Resume is restricted to this isolated asset programme')
    bpy.ops.wm.open_mainfile(filepath=str(path))
addon_utils.enable('blender_mcp',default_set=False,persistent=False)
bpy.ops.blendermcp.start_server()
(ROOT/'review/live-process.json').write_text(json.dumps({'startedUtc':datetime.now(timezone.utc).isoformat(),'pid':os.getpid(),'unit':os.environ.get('RH_UNIT'),'blender':bpy.app.version_string,'status':'running; isolated asset only'},indent=2))
print('ROAD_HAULER_MCP_READY',bpy.app.version_string,os.getpid(),flush=True)
