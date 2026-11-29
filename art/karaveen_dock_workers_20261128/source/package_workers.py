"""Small CPU-only import contract, delivery hashes and review montage."""
from pathlib import Path
import hashlib,json,subprocess
from PIL import Image,ImageOps,ImageDraw,ImageFont
H=Path(__file__).resolve().parent.parent
contract={'scope':'Staged assets only; root owns Unity/native integration','coordinate_system':'glTF Y up, +Z forward; Blender preview faces-Y','workers':{}}
for n in ['loader','runner']:
    p=H/'runtime'/n;b=json.loads((p/'build.json').read_text())
    for path in [p/'clip-check.json',p/'runtime-check.json',H/'review'/f'{n}-deformation-check.json']:assert json.loads(path.read_text())['passed']
    contract['workers'][n]={'model':str((p/'worker.glb').relative_to(H)),'armature':b['armature_name'],'bones':b['bone_names'],'lods':b['lods'],'target_height_m':b['intended_height_m'],'uniform_visual_scale':b['unity_uniform_scale'],'visual_offset_after_scale':[0,b['unity_ground_offset_m'],0],'yaw_correction_degrees':0,'animations':{c:f'runtime/{n}/animations/{c}.glb' for c in ['idle','idle_alt','walk','carry_run']},'walk_native_speed_mps':1.8452243665233254/(31/30),'provider':'fal hyper3d/rigging (Rodin), not Meshy'}
(H/'worker-contract.json').write_text(json.dumps(contract,indent=2))
font=ImageFont.truetype(subprocess.check_output(['fc-match','-f','%{file}','sans']).decode(),24)
out=Image.new('RGB',(1536,550),(34,36,37));draw=ImageDraw.Draw(out)
for i,(name,title) in enumerate([('loader_front','LOADER / NEAR'),('loader_front_lod1','LOADER / FAR'),('runner_front','RUNNER / NEAR'),('runner_front_lod1','RUNNER / FAR')]):
    im=ImageOps.contain(Image.open(H/'review'/f'{name}.png').convert('RGB'),(384,500),Image.Resampling.LANCZOS)
    out.paste(im,(384*i+(384-im.width)//2,50+(500-im.height)//2));draw.text((384*i+12,14),title,font=font,fill=(228,221,204))
out.save(H/'review/workers-near-far.jpg',quality=92)
files=[p for p in H.rglob('*') if p.is_file() and p.suffix.lower() in ['.py','.md','.json','.png','.jpg','.webp','.glb','.blend','.txt'] and p.name!='delivery-manifest.json' and '__pycache__' not in str(p)]
manifest={str(p.relative_to(H)):{'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in files}
(H/'delivery-manifest.json').write_text(json.dumps({'passed':True,'files':manifest},indent=2))
print('WORKER_DELIVERY_READY',len(manifest),'files')
