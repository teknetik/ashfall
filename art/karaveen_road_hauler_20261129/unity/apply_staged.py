"""Guarded single-writer source application after NPC handoff, verified package/source recovery and compilation."""
from pathlib import Path
import hashlib,json,shutil,datetime
ROOT=Path(__file__).resolve().parent
REPO=ROOT.parents[2]
ART=ROOT.parent
ASSETS=REPO/'unity/AthenHill/Assets/AthenHill'
STATE=Path.home()/'.local/state/ward-programme/road-hauler-20261129'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
compiled=json.loads((ART/'review/staged-compile.json').read_text())
assert len(compiled['results'])==3 and all(r['passed'] for r in compiled['results']), 'Candidate compilation must pass first'
for name,want in compiled['candidateFiles'].items():assert sha(ROOT/name)==want,('Candidate changed after compile',name)
recovery=json.loads((ART/'review/installed-recovery.json').read_text());assert recovery['status']=='verified' and recovery['identity']['label']=='ground-r5'
freeze=json.loads((REPO/'unity/evidence/population/20261129/source-freeze.json').read_text())
for rel,want in freeze['files'].items():assert sha(REPO/rel)==want,('NPC source changed after handoff',rel)
controller=json.loads((ROOT/'controller-stage.json').read_text());driver=json.loads((ROOT/'driver-stage.json').read_text());qa=json.loads((ROOT/'qa-stage.json').read_text());save=json.loads((ROOT/'save-stage.json').read_text());session=json.loads((ROOT/'session-stage.json').read_text())
modified={
 'YardMuleVehicle.cs':('Scripts/KaraveenVehicles/YardMuleVehicle.cs',controller['baseSha256']),
 'YardMuleDriverPose.cs':('Scripts/KaraveenVehicles/YardMuleDriverPose.cs',driver['baseSha256']),
 'KaraveenVehicleQa.cs':('Scripts/KaraveenVehicles/KaraveenVehicleQa.cs',qa['baseSha256']),
 'WardSaveData.cs':('Scripts/Save/WardSaveData.cs',save['files']['WardSaveData.cs']['baseSha256']),
 'WardSaveGame.cs':('Scripts/Save/WardSaveGame.cs',save['files']['WardSaveGame.cs']['baseSha256']),
 'GameSession.cs':('Scripts/GameSession.cs',session['baseSha256'])}
new={name:'Scripts/KaraveenVehicles/'+name for name in ['KaraveenVehicleSaves.cs','RoadHaulerMechanisms.cs','RoadHaulerService.cs','RoadHaulerLights.cs']}
new.update({name:'Editor/'+name for name in ['RoadHaulerAuthor20261129.cs','RoadHaulerDriverAnchorCalibration.cs','RoadHaulerDriverAnimationAuthor.cs','RoadHaulerRouteSurvey.cs','RoadHaulerRuntimeAssets.cs']})
new['RoadHaulerVehicleTests.cs']='Tests/Editor/RoadHaulerVehicleTests.cs'
for name,(relative,want) in modified.items():assert sha(ASSETS/relative)==want,('Current source differs; merge explicitly',relative)
for name,relative in new.items():assert not (ASSETS/relative).exists(),('New destination already exists',relative)
model=ASSETS/'Art/RoadHauler20261129/Models/RoadHauler02.glb';assert not model.exists()
backup=STATE/'source-before';rows=[]
for name,(relative,want) in modified.items():
    p=ASSETS/relative;rel=p.relative_to(REPO);out=backup/rel;out.parent.mkdir(parents=True,exist_ok=True)
    if out.exists():assert sha(out)==want
    else:shutil.copy2(p,out)
    meta=Path(str(p)+'.meta')
    if meta.exists():shutil.copy2(meta,Path(str(out)+'.meta'))
    rows.append({'path':str(rel),'beforeSha256':want,'afterSha256':sha(ROOT/name),'kind':'modified'})
for name,relative in new.items():rows.append({'path':str((ASSETS/relative).relative_to(REPO)),'afterSha256':sha(ROOT/name),'kind':'new'})
manifest={'atUtc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':'prepared; source writes follow','sceneBeforeSha256':freeze['files']['unity/AthenHill/Assets/AthenHill/Scenes/AthenHill.unity'],'files':rows}
(ART/'review/source-application.json').write_text(json.dumps(manifest,indent=2))
for name,(relative,_) in modified.items():shutil.copy2(ROOT/name,ASSETS/relative)
for name,relative in new.items():
    dest=ASSETS/relative;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(ROOT/name,dest)
model.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(ART/'export/road-hauler-r2.glb',model)
assert sha(model)==sha(ART/'export/road-hauler-r2.glb')
manifest.update(status='applied source and own portable model; no Unity job/scene mutation/build/promotion yet',model={'path':str(model.relative_to(REPO)),'sha256':sha(model)})
(ART/'review/source-application.json').write_text(json.dumps(manifest,indent=2))
print('RH_STAGED_APPLIED',len(modified),'modified',len(new),'new; current scene untouched',flush=True)
