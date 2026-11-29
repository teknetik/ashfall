import json,sys
from pathlib import Path
from production_rig import H,fetch,F
n=sys.argv[1];d=H/'production/rig'/(n+'-relaxed');d.mkdir(parents=True,exist_ok=True)
url=json.loads((H/f'rodin/{n}/v1/result.json').read_text())['model_mesh']['url']
body=dict(model_url=url,bone_template='human',skinning_method='core',animation_presets=['human_000090','human_000092','human_000093','human_000089','human_000000'],in_place=True,geometry_file_format='glb')
(d/'request.json').write_text(json.dumps(body,indent=1))
r=F.job(f'production:rig:{n}:relaxed-v2','hyper3d/rigging',body,.4);(d/'result.json').write_text(json.dumps(r,indent=1))
fetch(r['rigged_character_glb']['url'],d/'rigged.glb')
for a in r['animations']:fetch(a['animation_glb']['url'],d/(a['action_id']+'.glb'))
print('RELAXED_RIG_READY',n,flush=True)
