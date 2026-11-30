"""Canonical animation-only files retain the source rig's rest pose and own clips."""
import json
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
import struct

def canonical(src,dst):
    raw=src.read_bytes()
    size=struct.unpack_from('<I',raw,12)[0]
    data=json.loads(raw[20:20+size])
    aliases={'Neck':'neck','Spine':'Spine02','Spine1':'Spine01','Spine2':'Spine'}
    for node in data['nodes']:
        node['name']=aliases.get(node.get('name'),node.get('name',''))
    chunk=json.dumps(data,separators=(',',':')).encode()
    chunk+=b' '*((-len(chunk))%4)
    tail=raw[20+size:]
    dst.write_bytes(struct.pack('<4sII',b'glTF',2,20+len(chunk)+len(tail))+struct.pack('<I4s',len(chunk),b'JSON')+chunk+tail)


for person in json.loads((HERE/'people.json').read_text()):
    name=person['id']
    out=HERE/'runtime'/name
    if not (out/'rigged_fixed.glb').exists():
        continue
    inputs=out/'input'
    inputs.mkdir(exist_ok=True)
    for clip,action in [('idle','human_000090'),('rest','human_000093'),('walk','human_000089')]:
        canonical(HERE/name/(action+'.glb'),inputs/(clip+'.glb'))
    subprocess.run([sys.executable,str(HERE.parent/'npc_rebuild_20261122/build/clips.py'),str(out/'rigged_fixed.glb'),str(out/'anim_only'),*[str(inputs/(clip+'.glb'))+'='+clip for clip in ('idle','rest','walk')]],check=True)
