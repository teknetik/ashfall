"""Generate original dock workers and Rodin-rig them, keeping the paid tasks resumable."""
from pathlib import Path
import sys,json,urllib.request,hashlib
import fal_client as F
H=Path(__file__).resolve().parent.parent
def save(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,indent=2))
def fetch(url,p):
    if p.exists():return
    p.parent.mkdir(parents=True,exist_ok=True)
    with urllib.request.urlopen(url,timeout=600) as r:p.with_suffix('.download').write_bytes(r.read())
    p.with_suffix('.download').replace(p)
def main(cmd,name=None):
    if cmd=='catalog':
        res=F.job('catalog:human:20261128','hyper3d/rigging/animations',{'category':'human'},0.)
        save(H/'rodin-animation-catalog.json',res)
        print('CATALOG_READY',len(res['animations']),flush=True);return
    if cmd=='model':
        paths=[H/f'concept/{name}/panel_{view}.png' for view in ['front','side','back']]
        body={'image_urls':[F.uri(p) for p in paths],'tier':'Gen-2.5-High','quality_mesh_option':'150K Triangle','material':'PBR','TAPose':True,'geometry_file_format':'glb','seed':28110 if name=='loader' else 28111,'addons':{'high_pack':True},'texture_delight':True,'preview_render':True}
        d=H/'rodin'/name/'v1';d.mkdir(parents=True,exist_ok=True)
        record={k:v for k,v in body.items() if k!='image_urls'}
        record['input_images']=[{'path':str(p.relative_to(H)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in paths]
        save(d/'request-options.json',record)
        res=F.job(f'model:{name}:v1','fal-ai/hyper3d/rodin/v2.5',body,1.20)
        save(d/'result.json',res);fetch(res['model_mesh']['url'],d/'model.glb')
        for i,t in enumerate(res.get('textures',[])):fetch(t['url'],d/(f'provider_texture_{i}'+Path(t.get('file_name','texture.png')).suffix))
        print('MODEL_READY',name,d/'model.glb',flush=True);return
    if cmd=='rig':
        url=json.loads((H/f'rodin/{name}/v1/result.json').read_text())['model_mesh']['url']
        body={'model_url':url,'bone_template':'human','skinning_method':'core','animation_presets':['human_000090','human_000093','human_000089','human_000049'],'in_place':True,'geometry_file_format':'glb'}
        d=H/'rig'/name/'v1';d.mkdir(parents=True,exist_ok=True);save(d/'request.json',body)
        res=F.job(f'rig:{name}:v1','hyper3d/rigging',body,.40)
        save(d/'result.json',res)
        fetch(res['rigged_character_glb']['url'],d/'rigged.glb');fetch(res['model_mesh']['url'],d/'all-clips.glb')
        for clip in res.get('animations',[]):fetch(clip['animation_glb']['url'],d/(clip['action_id']+'.glb'))
        print('RODIN_RIG_READY',name,flush=True);return
    raise ValueError(cmd)
if __name__=='__main__':main(*sys.argv[1:])
