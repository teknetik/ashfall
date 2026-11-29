"""Verify the unrelated dirty tree and existing serialized scene objects remain intact."""
import difflib,hashlib,json,re,subprocess
from pathlib import Path
R=Path(__file__).resolve().parents[2];S=Path.home()/'.local/state/ward-programme/next-area-20261127';E=R/'unity/evidence/next_area/20261127'
def docs(path):
 text=Path(path).read_text();return {int(m[2]):dict(type=int(m[1]),text=m[3]) for m in re.finditer(r'^--- !u!(\d+) &(-?\d+)([^\n]*\n.*?)(?=^--- !u!|\Z)',text,re.M|re.S)}
a=docs(S/'scene-before-next-area.unity');b=docs(R/'unity/AthenHill/Assets/AthenHill/Scenes/AthenHill.unity');changed=[i for i in a.keys()&b.keys() if a[i]!=b[i]]
expected={9223372036854775807:'scene root list',1851674839:'landmark children',1317304772:'city light circuit',189710951:'temporary east collider',751889608:'one basin mesh reference',747227300:'light-budget lamp list',8336493725822091113:'two boundary LOD mesh overrides'}
protected=json.loads((S/'protected-initial.json').read_text());bad=[]
intentional=json.loads((S/'intentional-documentation.json').read_text()) if (S/'intentional-documentation.json').exists() else {}
for path,digest in protected.items():
 if path=='unity/AthenHill/Assets/AthenHill/Scenes/AthenHill.unity':continue
 if path in intentional:
  assert hashlib.sha256((R/path).read_bytes()).hexdigest()==intentional[path]['sha256']
  continue
 p=R/path
 if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest()!=digest:bad.append(path)
oldlines=(S/'initial-status.txt').read_text().splitlines();now=subprocess.check_output(['git','status','--porcelain=v1','-uall'],cwd=R,text=True).splitlines();oldpaths={s[3:] for s in oldlines};nowpaths={s[3:] for s in now}
report=dict(passed=not bad and not (a.keys()-b.keys()) and not(set(changed)-expected.keys()) and not(oldpaths-nowpaths),protectedFiles=len(protected)-1-len(intentional),intentionalDocumentationUpdates=intentional,changedProtectedFiles=bad,removedOldSceneDocuments=sorted(a.keys()-b.keys()),addedSceneDocuments=len(b.keys()-a.keys()),changedExistingSceneDocuments=[dict(id=i,type=b[i]['type'],purpose=expected.get(i,'UNEXPECTED')) for i in changed],missingPreexistingDirtyEntries=sorted(oldpaths-nowpaths))
(E/'preservation-audit.json').write_text(json.dumps(report,indent=2))
(E/'scene-existing-records.diff').write_text(''.join(line for i in sorted(changed) for line in difflib.unified_diff(a[i]['text'].splitlines(True),b[i]['text'].splitlines(True),fromfile='before/'+str(i),tofile='after/'+str(i))))
print(json.dumps(report,indent=1));assert report['passed']
