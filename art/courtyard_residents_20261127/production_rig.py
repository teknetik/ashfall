"""The selected Rodin route, funded from the same $15 fal cap; original comparison rigs remain separate."""
import json,sys,urllib.request
from pathlib import Path
import fal_run as F
H=Path(__file__).resolve().parent
PEOPLE={'grower':('v1',['human_000091','human_000089','human_000000']),
        'child_a':('v2',['human_000025','human_000089','human_000030']),
        'child_b':('v2',['human_000025','human_000089','human_000007','human_000030'])}
def fetch(url,path):
    if path.exists():return
    temp=path.with_suffix('.download');urllib.request.urlretrieve(url,temp);temp.replace(path)
def main(name):
    version,clips=PEOPLE[name];d=H/'production/rig'/name;d.mkdir(parents=True,exist_ok=True)
    url=json.loads((H/f'rodin/{name}/{version}/result.json').read_text())['model_mesh']['url']
    body=dict(model_url=url,bone_template='human',skinning_method='core',animation_presets=clips,in_place=True,geometry_file_format='glb')
    (d/'request.json').write_text(json.dumps(body,indent=1))
    result=F.job(f'production:rig:{name}:{version}','hyper3d/rigging',body,.4)
    (d/'result.json').write_text(json.dumps(result,indent=1))
    fetch(result['rigged_character_glb']['url'],d/'rigged.glb');fetch(result['model_mesh']['url'],d/'all-clips.glb')
    for a in result['animations']:fetch(a['animation_glb']['url'],d/(a['action_id']+'.glb'))
    print('PRODUCTION_RIG_READY',name,version,flush=True)
if __name__=='__main__':main(sys.argv[1])
