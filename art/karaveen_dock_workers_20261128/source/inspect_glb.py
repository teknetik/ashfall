"""Non-rendering GLB structure/rig audit. Raw source preserved; no local GPU needed."""
from pathlib import Path
import json,struct,sys,math
H=Path(__file__).resolve().parent.parent
REQUIRED=['Hips','Spine','Spine1','Spine2','Neck','Head','LeftShoulder','LeftArm','LeftForeArm','LeftHand','RightShoulder','RightArm','RightForeArm','RightHand','LeftUpLeg','LeftLeg','LeftFoot','RightUpLeg','RightLeg','RightFoot']
def read(path):
    raw=Path(path).read_bytes();magic,v,size=struct.unpack_from('<4sII',raw)
    assert magic==b'glTF' and v==2 and size==len(raw)
    n=struct.unpack_from('<I',raw,12)[0];return json.loads(raw[20:20+n])
def audit(path):
    d=read(path);skins=d.get('skins',[])
    report={'path':str(path),'bytes':Path(path).stat().st_size,'meshes':len(d.get('meshes',[])),'materials':len(d.get('materials',[])),'images':len(d.get('images',[])),'skins':len(skins),'joint_names':[[d['nodes'][i].get('name') for i in s['joints']] for s in skins], 'root_nodes':[d['nodes'][i].get('name') for i in d['scenes'][d.get('scene',0)]['nodes']]}
    primitives=[p for m in d.get('meshes',[]) for p in m['primitives']]
    report['triangles']=sum(d['accessors'][p['indices']]['count']//3 for p in primitives if p.get('mode',4)==4 and 'indices' in p)
    report['position_bounds']=[{'min':d['accessors'][p['attributes']['POSITION']].get('min'),'max':d['accessors'][p['attributes']['POSITION']].get('max')} for p in primitives]
    report['skinned_primitives']=sum('JOINTS_0' in p['attributes'] and 'WEIGHTS_0' in p['attributes'] for p in primitives)
    report['animations']=[{'name':a.get('name'),'channels':len(a['channels']),'duration':max(d['accessors'][s['input']]['max'][0] for s in a['samplers'])-min(d['accessors'][s['input']]['min'][0] for s in a['samplers'])} for a in d.get('animations',[])]
    names={n for group in report['joint_names'] for n in group};report['missing_required']=sorted(set(REQUIRED)-names)
    report['passed']=bool(skins) and not report['missing_required'] and report['skinned_primitives']>0
    return report
if __name__=='__main__':
    for name in sys.argv[1:]:
        base=H/'rig'/name/'v1';report=audit(base/'rigged.glb')
        report['clip_reports']={p.stem:audit(p) for p in base.glob('human_*.glb')}
        out=H/'review'/f'{name}-raw-rig.json';out.write_text(json.dumps(report,indent=2))
        print('RIG_AUDIT',name,{k:report[k] for k in ['passed','triangles','skins','skinned_primitives','missing_required']},len(report['joint_names'][0]),'joints')
