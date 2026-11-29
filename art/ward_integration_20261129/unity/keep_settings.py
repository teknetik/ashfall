from pathlib import Path
import sys,json,shutil,hashlib
REPO=Path(__file__).resolve().parents[3]
STATE=Path.home()/'.local/state/ward-programme/integration-20261129'
action,key=sys.argv[1:];folder=STATE/'settings'/key
paths=['unity/AthenHill/ProjectSettings/DynamicsManager.asset','unity/AthenHill/ProjectSettings/ProjectSettings.asset','unity/AthenHill/Assets/Settings/UniversalRenderPipelineGlobalSettings.asset','unity/AthenHill/Assets/Settings/UniversalRenderPipelineGlobalSettings.asset.meta']
paths += ['unity/AthenHill/Assets/Resources/'+n for n in ['PerformanceTestRunInfo.json','PerformanceTestRunInfo.json.meta','PerformanceTestRunSettings.json','PerformanceTestRunSettings.json.meta']]
if action=='save':
    folder.mkdir(parents=True,exist_ok=False);record={}
    for rel in paths:
        p=REPO/rel;record[rel]={'exists':p.exists()}
        if p.exists():
            out=folder/rel;out.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,out);record[rel]['sha256']=hashlib.sha256(p.read_bytes()).hexdigest()
    scene=REPO/'unity/AthenHill/Assets/AthenHill/Scenes/AthenHill.unity';shutil.copy2(scene,folder/'scene-before.unity')
    (folder/'manifest.json').write_text(json.dumps(record,indent=2))
elif action=='restore':
    if not (folder/'manifest.json').exists():raise SystemExit(0)
    record=json.loads((folder/'manifest.json').read_text());changed=[]
    for rel,row in record.items():
        p=REPO/rel
        if row['exists']:
            if not p.exists() or hashlib.sha256(p.read_bytes()).hexdigest()!=row['sha256']:shutil.copy2(folder/rel,p);changed.append(rel)
        elif p.exists() and 'PerformanceTestRun' in p.name:p.unlink();changed.append(rel)
    (folder/'restored.json').write_text(json.dumps({'changed':changed,'sceneAutomaticallyRestored':False},indent=2))
else:raise ValueError(action)
