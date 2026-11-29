"""CPU-only presentation and GLB structure audit, after Blender releases the shared machine."""
from pathlib import Path
import json,struct,hashlib,subprocess
from PIL import Image,ImageOps,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parent.parent
review=ROOT/'review'
fontfile=subprocess.check_output(['fc-match','-f','%{file}','sans']).decode().strip()
font=ImageFont.truetype(fontfile,24)
sheet=Image.new('RGB',(1280,1000),(29,32,34))
draw=ImageDraw.Draw(sheet)
for i,(name,title) in enumerate([
 ('front_three_quarter','YARD MULE / ASSEMBLED'),('rear_three_quarter','CARGO BED / REPAIRED CHASSIS'),
 ('service','FRONT SERVICE ACCESS'),('battery_service','POWER CASSETTE / REAR EXTRACTION')]):
    im=Image.open(review/f'{name}.png').convert('RGB');im=ImageOps.contain(im,(640,458),Image.Resampling.LANCZOS)
    x=(i%2)*640;y=(i//2)*500
    sheet.paste(im,(x+(640-im.width)//2,y+42+(458-im.height)//2));draw.text((x+18,y+9),title,font=font,fill=(224,220,205))
sheet.save(review/'yard-mule-review.jpg',quality=94)

raw=(ROOT/'export/yard-mule-r1.glb').read_bytes()
magic,version,size=struct.unpack_from('<4sII',raw,0)
jlen,jtype=struct.unpack_from('<II',raw,12);doc=json.loads(raw[20:20+jlen])
triangles=sum(doc['accessors'][p['indices']]['count']//3 for m in doc['meshes'] for p in m['primitives'])
animations=[]
for a in doc.get('animations',[]):
    times=[doc['accessors'][s['input']] for s in a['samplers']]
    animations.append({'name':a.get('name'),'channels':len(a['channels']),'first_seconds':min(v['min'][0] for v in times),'last_seconds':max(v['max'][0] for v in times)})
report={'magic':magic.decode(),'version':version,'declared_bytes':size,'actual_bytes':len(raw),'nodes':len(doc['nodes']),'meshes':len(doc['meshes']),'triangles':triangles,'materials':len(doc['materials']),'embedded_images':sum('bufferView' in i for i in doc.get('images',[])),'external_image_uris':[i['uri'] for i in doc.get('images',[]) if 'uri' in i],'animations':animations,'sha256':hashlib.sha256(raw).hexdigest()}
report['passed']=magic==b'glTF' and version==2 and size==len(raw) and report['nodes']==106 and triangles==106336 and report['embedded_images']>0 and not report['external_image_uris'] and len(animations)==1 and animations[0]['channels']>0
(review/'glb-structure-check.json').write_text(json.dumps(report,indent=2))
assert report['passed'],report
print(json.dumps(report,indent=2))

checks={name:json.loads((review/name).read_text()) for name in ['mechanical-check.json','source-reopen-check.json','export-check.json','glb-structure-check.json']}
assert all(item['passed'] for item in checks.values()),'Delivery requires all saved checks to pass'
rig=json.loads((review/'rig-contract.json').read_text())
rig['status']='Passed source reopen, control response, bounded mechanical sweeps and GLB roundtrip checks. Unity integration is separate.'
rig['steering']='Ackermann: wheelbase2.04m, kingpin track1.38m, central limit24degrees; steering wheel480degree total sweep'
(review/'rig-contract.json').write_text(json.dumps(rig,indent=2))
parts=json.loads((ROOT/'export/parts.json').read_text());parts['rig_controls']=rig
(ROOT/'export/parts.json').write_text(json.dumps(parts,indent=2))
files=[ROOT/'yard-mule-r1.blend',ROOT/'README.md',ROOT/'PARTS.md']
files+=list((ROOT/'export').rglob('*'))+list((ROOT/'source').glob('*.py'))+[ROOT/'source/ANYMACHINE-LICENSE']
files+=[p for p in review.iterdir() if p.suffix.lower() in ['.json','.jpg','.gif','.mp4','.png']]
manifest={str(p.relative_to(ROOT)):{'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted(set(files)) if p.is_file()}
(ROOT/'delivery-manifest.json').write_text(json.dumps({'asset':'Karaveen Yard Mule r1','date':'2026-11-28','passed':True,'scope':'Blender/GLB asset prototype; no Unity integration','files':manifest},indent=2))
print('DELIVERY_MANIFEST',len(manifest),'files, all four saved check reports pass')
