"""Resumable provider comparison. Same original mesh per person; no POST is retried after ambiguity."""
import argparse,fcntl,hashlib,importlib.util,json,time,urllib.request
from pathlib import Path
import sys
H=Path(__file__).resolve().parents[1];sys.path.insert(0,str(H));import fal_run as F
spec=importlib.util.spec_from_file_location('meshy_project_runner',H.parents[1]/'art/npc_rebuild_20261122/meshy_run.py')
M=importlib.util.module_from_spec(spec);spec.loader.exec_module(M)
OUT=H/'comparison';HEIGHT={'mender':1.78,'child_a':1.23}
RODIN_CLIPS=['human_000091','human_000089','human_000030','human_000000']
MESHY_CLIPS={'mender':[0,28],'child_a':[0,417]}

def save(path,value):
    temp=path.with_suffix('.new');temp.write_text(json.dumps(value,indent=1));temp.replace(path)

def fetch(url,path):
    if path.exists():return
    temp=path.with_suffix('.download')
    with urllib.request.urlopen(url,timeout=600) as r:temp.write_bytes(r.read())
    temp.replace(path)

def task(d,label,kind,body,cost):
    p=d/(label+'-task.json')
    with open(str(p)+'.lock','a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        if p.exists():r=json.loads(p.read_text())
        else:
            r={'state':'booked','kind':kind,'expected_credits':cost,'options':body,'time':time.strftime('%FT%T'),'balance_before':M.call('GET','balance')}
            save(p,r)
            # A crash or an uncertain response leaves booked/uncertain on disk. Never send that call again.
            try:
                answer=M.call('POST',kind,body);r.update(task_id=answer['result'],state='submitted');save(p,r)
            except BaseException:
                r['state']='uncertain';save(p,r);raise
        if 'task_id' not in r:raise RuntimeError(f'{p}: no task id; inspect provider task list before doing anything else')
    for _ in range(180):
        t=M.call('GET',kind+'/'+r['task_id']);save(d/(label+'-response.json'),t)
        print(label,r['task_id'],t['status'],t.get('progress'),flush=True)
        if t['status']=='SUCCEEDED':
            r.update(state='done',reported_credits=t.get('consumed_credits'));save(p,r);return t,r['task_id']
        if t['status'] in ['FAILED','CANCELED','EXPIRED']:
            r.update(state=t['status'],error=t.get('task_error'));save(p,r);raise RuntimeError(str(r))
        time.sleep(10)
    raise RuntimeError('Still running; resume the saved task')

def run(name,provider):
    d=OUT/provider/name;d.mkdir(parents=True,exist_ok=True)
    source=H/f'rodin/{name}/v1/model.glb'
    record={'source':str(source.relative_to(H)),'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'height_m':HEIGHT[name],'provider':provider}
    save(d/'source.json',record)
    url=json.loads((source.parent/'result.json').read_text())['model_mesh']['url']
    if provider=='rodin':
        catalog=json.loads((OUT/'rodin-animation-catalog.json').read_text())['animations']
        assert set(RODIN_CLIPS)<={a['animation_id'] for a in catalog}
        body={'model_url':url,'bone_template':'human','skinning_method':'core','animation_presets':RODIN_CLIPS,'in_place':True,'geometry_file_format':'glb'}
        save(d/'request.json',body)
        res=F.job(f'comparison:rodin:{name}:v1','hyper3d/rigging',body,.4)
        save(d/'result.json',res)
        fetch(res['model_mesh']['url'],d/'all-clips.glb')
        if res.get('rigged_character_glb'):fetch(res['rigged_character_glb']['url'],d/'rigged.glb')
        for a in res.get('animations',[]):fetch(a['animation_glb']['url'],d/(a['action_id']+'.glb'))
    else:
        catalog=json.loads((OUT/'meshy-animation-catalog.json').read_text());ids=MESHY_CLIPS[name]
        assert set(ids)<={a['action_id'] for a in catalog}
        res,rid=task(d,'rig','rigging',{'model_url':url,'height_meters':HEIGHT[name],'include_fingers':True},5)
        fetch(res['result']['rigged_character_glb_url'],d/'rigged.glb')
        for k,u in res['result'].get('basic_animations',{}).items():
            if u and k.endswith('_glb_url') and 'armature' not in k:fetch(u,d/(k.replace('_glb_url','')+'.glb'))
        res,_=task(d,'extra-clips','animations',{'rig_task_id':rid,'action_ids':ids,'post_process':{'operation_type':'change_fps','fps':30}},len(ids)*3)
        fetch(res['result']['animation_glb_url'],d/'extra-clips.glb')
    print('COMPARISON_READY',provider,name,flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('provider',choices=['rodin','meshy']);p.add_argument('person',choices=list(HEIGHT));a=p.parse_args();run(a.person,a.provider)
