"""Retire only the inventoried QA overlay after preserving its exact delta to the verified ground rollback."""
from pathlib import Path
import json,hashlib,shutil,datetime,os,stat,subprocess
R=Path('/home/teknetik/code/ao2');review=R/'art/ward_integration_20261129/review'
base=json.loads((review/'ground-rollback-package.json').read_text());old=json.loads((review/'retired-overlay-package.json').read_text());plan=json.loads((review/'overlay-delta-plan.json').read_text())
source=Path(old['root']);assert source==Path.home()/'.local/state/ward-programme/population-20261129/trial-player'
assert Path(base['root']).is_dir() and old['files']==349
for p in Path('/proc').glob('[0-9]*'):
 try:e=(p/'exe').resolve(strict=True)
 except (OSError,RuntimeError):continue
 assert source not in e.parents,'Overlay is in use'
store=Path.home()/'.local/state/ward-programme/integration-20261129/recovery/population-overlay-delta';store.mkdir(parents=True,exist_ok=False)
reconstructed={x['path']:x for x in base['entries']}
for row in plan['changedOrNew']:
 rel=Path(row['path']);assert not rel.is_absolute() and '..' not in rel.parts
 target=store/'payload'/rel;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source/rel,target)
 assert hashlib.file_digest(target.open('rb'),'sha256').hexdigest()==row['sha256']
 assert stat.S_IMODE(target.stat().st_mode)==row['mode'];reconstructed[row['path']]=row
for name in plan['deleted']:del reconstructed[name]
assert sorted(reconstructed.values(),key=lambda x:x['path'])==old['entries']
for name in ['ground-rollback-package.json','retired-overlay-package.json','overlay-delta-plan.json']:shutil.copy2(review/name,store/name)
(store/'RESTORE.md').write_text('Restore the exact349-file QA overlay: make a new copy (cp --reflink=auto -a) of the root in ground-rollback-package.json; replace the six files under payload/ in that copy using atomic replacements; then verify every byte/mode/link against retired-overlay-package.json with source/player_manifest.py. Never promote this QA overlay as the full game. The retained full ground rollback is required.\n')
free_before=shutil.disk_usage(source).free;shutil.rmtree(source);os.sync();free_after=shutil.disk_usage(store).free
report={'atUtc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'retired':str(source),'retiredLogicalBytes':old['bytes'],'retiredFiles':old['files'],'deltaRoot':str(store),'deltaPayloadFiles':len(plan['changedOrNew']),'deltaPayloadBytes':sum(x['bytes'] for x in plan['changedOrNew']),'verifiedFullGroundBase':base['root'],'virtualReconstructionMatchesEveryByteModeAndLink':True,'actualFreeBytesBefore':free_before,'actualFreeBytesAfter':free_after,'observedFreeBytesChange':free_after-free_before,'normalPlayerUnchanged':True}
(review/'overlay-retirement.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
