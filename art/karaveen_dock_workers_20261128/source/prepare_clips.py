"""Animation-only copies from EACH worker's own Rodin rig, with a verified identical joint rest pose."""
from pathlib import Path
import json,struct,sys
from strip_clip import strip
H=Path(__file__).resolve().parent.parent
CLIPS={'idle':'human_000090','idle_alt':'human_000093','walk':'human_000089','carry_run':'human_000049'}
def read(p):
    b=Path(p).read_bytes();n=struct.unpack_from('<I',b,12)[0];return json.loads(b[20:20+n]),b[20+n:]
def write(p,j,tail):
    data=json.dumps(j,separators=(',',':')).encode();data+=b' '*((-len(data))%4)
    p.write_bytes(struct.pack('<4sII',b'glTF',2,20+len(data)+len(tail))+struct.pack('<I4s',len(data),b'JSON')+data+tail)
def run(name):
    out=H/'runtime'/name;built,_=read(out/'worker.glb');build=json.loads((out/'build.json').read_text())
    B={n['name']:n for n in built['nodes'] if 'name' in n};arm_name=build['armature_name']
    reports=[]
    for label,clip in CLIPS.items():
        dest=out/'animations'/f'{label}.glb';dest.parent.mkdir(exist_ok=True)
        strip(H/'rig'/name/'v1'/f'{clip}.glb',dest)
        d,tail=read(dest)
        # Source rig's armature root receives the runtime object's unique name; joint names stay Rodin's.
        skinless_joints=set(build['bone_names'])
        for n in d['nodes']:
            if n.get('name') in ['SmartRigArmature','Armature']:n['name']=arm_name
        used={d['nodes'][c['target']['node']].get('name') for a in d['animations'] for c in a['channels']}
        missing=sorted(n for n in used if n not in B)
        moved=[]
        for node in d['nodes']:
            n=node.get('name')
            if n not in skinless_joints or n not in B:continue
            for prop,default in [('translation',[0,0,0]),('rotation',[0,0,0,1]),('scale',[1,1,1])]:
                # Quaternions q/-q are the same rest orientation.
                a=node.get(prop,default);b=B[n].get(prop,default)
                error=max(abs(x-y) for x,y in zip(a,b))
                if prop=='rotation':error=min(error,max(abs(x+y) for x,y in zip(a,b)))
                if error>.002:moved.append((n,prop,error))
        assert not missing and not moved,(label,missing,moved[:8])
        d['animations'][0]['name']=label;write(dest,d,tail)
        reports.append({'clip':label,'source_action':clip,'channels':len(d['animations'][0]['channels']),'missing':missing,'rest_differences':moved,'passed':True})
    (out/'clip-check.json').write_text(json.dumps({'passed':all(r['passed'] for r in reports),'clips':reports},indent=2))
    print('WORKER_CLIPS_READY',name,len(reports),'bind checks pass')
if __name__=='__main__':
    for n in sys.argv[1:]:run(n)
