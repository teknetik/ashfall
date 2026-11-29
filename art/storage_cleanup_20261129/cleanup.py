"""User-authorized consolidation. Preserve source/evidence; remove retired players and old checkouts."""
from pathlib import Path
import datetime,fcntl,hashlib,json,os,shutil,stat,subprocess
R=Path('/home/teknetik/code/ao2')
OUT=R/'art/storage_cleanup_20261129'
STATE=Path('/home/teknetik/.local/state/ward-programme')
WT=Path('/home/teknetik/.gemini/antigravity/worktrees/4723482c-10cf-4151-b1c3-ca1b7d4e3de0')
INSTALLED=R/'unity/AthenHill/Builds/batch-final-20261127'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def save(name,d):
 (OUT/name).write_text(json.dumps(d,indent=2)+'\n')
def no_users(roots):
 for p in Path('/proc').iterdir():
  if not p.name.isdigit():continue
  try:exe_path=Path(os.readlink(p/'exe'));exe=exe_path.name
  except OSError:exe_path=None;exe=''
  # A user running the retained installed player does not use any cleanup target.
  if exe in {'Unity','blender','blender.bin','AthenHill.x86_64'} and exe_path!=INSTALLED/'AthenHill.x86_64':raise RuntimeError('Another engine process active '+p.name)
  try:cwd=Path(os.readlink(p/'cwd'))
  except OSError:continue
  if any(cwd.is_relative_to(root) for root in roots):raise RuntimeError('Process uses cleanup target '+p.name)
def verify_package():
 manifest=json.loads((R/'unity/evidence/vehicle_delivery/20261128/installed-package-manifest.json').read_text())
 expected=manifest['entries'];actual={}
 for p in [INSTALLED,*sorted(INSTALLED.rglob('*'))]:
  rel=str(p.relative_to(INSTALLED));mode=oct(stat.S_IMODE(p.lstat().st_mode))
  if p.is_symlink():row=dict(type='symlink',mode=mode,target=os.readlink(p))
  elif p.is_dir():row=dict(type='directory',mode=mode)
  else:row=dict(type='file',mode=mode,bytes=p.stat().st_size,sha256=sha(p))
  actual[rel]=row
 errors=[dict(path=k,expected=expected.get(k),actual=actual.get(k)) for k in sorted(expected.keys()|actual.keys()) if expected.get(k)!=actual.get(k)]
 record=dict(timeUTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),build='yard-mule-r12',manifest='unity/evidence/vehicle_delivery/20261128/installed-package-manifest.json',files=manifest['files'],passed=not errors,errors=errors)
 save('installed-package-verification.json',record)
 assert not errors, 'Current installed package mismatch'
 print('Installed package verified:346 files/modes/links',flush=True)
 frozen=json.loads((R/'unity/evidence/vehicle_delivery/20261128/source-final-freeze.json').read_text())['files']
 changed=[x['path'] for x in frozen if not (R/x['path']).is_file() or sha(R/x['path'])!=x['sha256']]
 save('source-verification.json',dict(checked=len(frozen),changed=changed,documentationExcluded=['AGENTS.md']))
 assert not [p for p in changed if p!='AGENTS.md'], 'Current source differs from qualified R12 source'
 print('Qualified source verified',len(frozen),'files; documentation changes',changed,flush=True)
def main():
 locks=[]
 for n in ['blender-1.lock','unity.lock']:
  f=(STATE/n).open('a+');fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB);locks.append(f)
 no_users([WT])
 verify_package()
 players=sorted({p.parent for p in STATE.rglob('AthenHill.x86_64') if (p.parent/'AthenHill_Data').is_dir()})
 records=[]
 for p in players:
  assert p.is_relative_to(STATE) and p.resolve()==p and p!=STATE and not p.is_symlink()
  assert p!=INSTALLED and not R.is_relative_to(p)
  files=[]
  for f in sorted(p.rglob('*')):
   if f.is_symlink():files.append(dict(path=str(f.relative_to(p)),type='symlink',target=os.readlink(f)))
   elif f.is_file():files.append(dict(path=str(f.relative_to(p)),bytes=f.stat().st_size))
  records.append(dict(path=str(p),allocatedBytes=int(subprocess.check_output(['du','-sx','--block-size=1',str(p)],text=True).split()[0]),fileInventory=files,runtimeSha256=sha(p/'AthenHill_Data/Managed/AthenHill.Runtime.dll') if (p/'AthenHill_Data/Managed/AthenHill.Runtime.dll').exists() else None,reason='Superseded generated runnable player; all current source/assets/evidence retained'))
 save('retired-player-inventory.json',records)
 no_users(players+[WT])
 completed=[]
 for row in records:
  shutil.rmtree(row['path']);completed.append(row['path']);save('retired-players-removed.json',completed)
  print('Removed retired player',row['path'],flush=True)
 worktrees=[]
 for p in sorted(WT.iterdir()):
  if not p.is_dir():continue
  assert not subprocess.check_output(['git','-C',str(p),'status','--porcelain=v1','-uno']).strip()
  assert not subprocess.check_output(['git','-C',str(p),'ls-files','--others','--ignored','--exclude-standard','-z']).strip(b'\0')
  untracked=[os.fsdecode(x) for x in subprocess.check_output(['git','-C',str(p),'ls-files','--others','--exclude-standard','-z']).split(b'\0') if x]
  for name in untracked:assert (R/name).is_file() and sha(p/name)==sha(R/name),name
  commits=subprocess.check_output(['git','-C',str(p),'log','--format=%H','codex/ward-residential-greybox..HEAD'],text=True).splitlines()
  assert commits==['b4c46e713beeaf6fb547fbe55199f7b7f86e6025']
  assert (R/'art/deep_sites_20261126/CONTRACT.md').read_bytes()==subprocess.check_output(['git','-C',str(p),'show','HEAD:art/deep_sites_20261126/CONTRACT.md'])
  worktrees.append(dict(path=str(p),branch=subprocess.check_output(['git','-C',str(p),'branch','--show-current'],text=True).strip(),head=commits[0],trackedChanges=0,ignoredFiles=0,untrackedPreservedIdentically=untracked,allocatedBytes=int(subprocess.check_output(['du','-sx','--block-size=1',str(p)],text=True).split()[0])))
 save('worktree-removal-inventory.json',worktrees)
 for row in worktrees:
  no_users([Path(row['path'])])
  subprocess.run(['git','worktree','remove','--force',row['path']],cwd=R,check=True)
  print('Removed old worktree',row['path'],flush=True)
 save('cleanup-actions-complete.json',dict(finishedUtc=datetime.datetime.now(datetime.timezone.utc).isoformat(),retiredPlayers=len(records),worktrees=len(worktrees),nominalAllocatedBytes=sum(x['allocatedBytes'] for x in records+worktrees),diskAfter=dict(zip(['total','used','free'],shutil.disk_usage(R))),installedBuildRetained=str(INSTALLED),sourceEvidenceRecoveryRetained=True,gitCommitsOrBranchesDeleted=False))
 print('Cleanup complete',len(records),'retired players and',len(worktrees),'old worktrees',flush=True)
if __name__=='__main__':main()
