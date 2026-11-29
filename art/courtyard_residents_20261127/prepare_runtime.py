"""Canonical names and animation-only GLBs for existing Ward importers. No original file is changed."""
import json,struct,subprocess,sys
from pathlib import Path
from PIL import Image
H=Path(__file__).resolve().parent
RENAME={'Neck':'neck','Spine':'Spine02','Spine1':'Spine01','Spine2':'Spine'}
CLIPS={'grower':{'idle':'human_000090','rest':'human_000000','walk':'human_000089'},
       'mender':{'idle':'human_000093','rest':'human_000000','walk':'human_000089'},
       'child_a':{'idle':'human_000025','play':'human_000030','walk':'human_000089'},
       'child_b':{'idle':'human_000025','play':'human_000007','walk':'human_000089'}}
def canonical(src,dst):
    b=src.read_bytes();n=struct.unpack('<I',b[12:16])[0];j=json.loads(b[20:20+n]);rest=b[20+n:]
    for node in j.get('nodes',[]):
        if node.get('name') in RENAME:node['name']=RENAME[node['name']]
    js=json.dumps(j,separators=(',',':')).encode();js+=b' '*((-len(js))%4)
    dst.write_bytes(struct.pack('<4sII',b'glTF',2,20+len(js)+len(rest))+struct.pack('<I4s',len(js),b'JSON')+js+rest)
def main(n):
    src=H/(f'production/rig/{n}-relaxed' if n in ('mender','grower') else f'production/rig/{n}')
    out=H/'runtime'/n;inp=out/'input';inp.mkdir(parents=True,exist_ok=True)
    canonical(src/'rigged.glb',inp/'rigged.glb')
    for label,action in CLIPS[n].items():canonical(src/(action+'.glb'),inp/(label+'.glb'))
    tex=out/'tex';tex.mkdir(exist_ok=True)
    for file,size in [('base.png',2048),('normal.png',1024),('orm.png',1024)]:
        image=Image.open(H/'production/textures'/n/file).convert('RGB');image.resize((size,size),Image.Resampling.LANCZOS).save(tex/file)
    print('RUNTIME_INPUTS_READY',n,flush=True)
if __name__=='__main__':main(sys.argv[1])
