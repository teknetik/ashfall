"""Final installed package/source check; historical baseline hashes remain in promotion record."""
import datetime,fcntl,importlib.util,json,os
from pathlib import Path
S=Path('/home/teknetik/.local/state/ward-programme/karaveen-20261128');R=Path('/home/teknetik/code/ao2')
def main():
 locks=[]
 for n in ('blender-1.lock','unity.lock'):
  f=(S.parent/n).open('a+');fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB);locks.append(f)
 for p in Path('/proc').iterdir():
  if not p.name.isdigit():continue
  try:name=Path(os.readlink(p/'exe')).name
  except OSError:continue
  if name in ('Unity','blender','blender.bin','AthenHill.x86_64'):raise RuntimeError('Engine/player active '+p.name)
 spec=importlib.util.spec_from_file_location('freeze',S/'verify-delivery-freeze.py');v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)
 out=S/'delivery-freeze-final.json';assert not out.exists()
 installed=R/'unity/AthenHill/Builds/batch-final-20261127'
 package=v.verify_package(installed,S/'districts-r3b-pre-profile-package.json');print('installed345',package['passed'],flush=True)
 frozen=json.loads((S/'districts-r3b-source-hashes.json').read_text());protected=json.loads((S/'protected-source.json').read_text())
 excluded={'AGENTS.md','unity/AthenHill/Assets/AthenHill/Scenes/AthenHill.unity'}
 changed=[k for k,h in frozen.items() if not(R/k).is_file() or v.sha(R/k)!=h]
 oldchanged=[k for k,h in protected.items() if k not in excluded and (not(R/k).is_file() or v.sha(R/k)!=h)]
 qa=json.loads((S/'installed-qa-source-freeze.json').read_text())['sources']
 qchanged=[r['path'] for r in qa if v.sha(Path(r['path']))!=r['sha256'] or v.sha(Path(r['archived']))!=r['sha256']]
 promotion=S/'districts-r3b-promotion.json';p=json.loads(promotion.read_text())
 assert p['candidateBefore']['passed'] and p['previousInstalled']['passed'] and p['installedAfter']['passed']
 record=dict(createdUtc=datetime.datetime.now(datetime.timezone.utc).isoformat(),scope='Post-installed-check byte hash of normal player and final source verification; baseline and prior installed byte proof retained in promotion/preflight rather than redundantly rehashed',installedPackage=package,sourceFreeze=dict(checked=len(frozen),changed=changed),protectedSource=dict(checked=len(protected)-len(excluded),changed=oldchanged,intentionallyExcluded=sorted(excluded)),installedQaSources=dict(checked=len(qa),changed=qchanged),sceneSha256=v.sha(R/'unity/AthenHill/Assets/AthenHill/Scenes/AthenHill.unity'),runtimeDllSha256=v.sha(installed/'AthenHill_Data/Managed/AthenHill.Runtime.dll'),agentsDocumentation=dict(beforeSha256=v.sha(S/'AGENTS-before-districts-delivery.md'),afterSha256=v.sha(R/'AGENTS.md')),promotionRecord=dict(path=str(promotion),sha256=v.sha(promotion),previousInstalledRoot=p['oldInstalledRoot']),passed=package['passed'] and not changed and not oldchanged and not qchanged)
 with out.open('x') as f:json.dump(record,f,indent=2);f.write('\n')
 print(json.dumps(dict(out=str(out),passed=record['passed'],sourceChecked=len(frozen),protectedChecked=record['protectedSource']['checked'])))
 raise SystemExit(0 if record['passed'] else 1)
if __name__=='__main__':main()
