"""Check protected starting files and all prior serialized scene documents."""
import difflib,hashlib,json,re
from pathlib import Path
R=Path(__file__).resolve().parents[2];S=Path.home()/'.local/state/ward-programme/area4-20261128';E=R/'unity/evidence/area4/20261128'
def docs(path):return {int(m[2]):dict(type=int(m[1]),text=m[3]) for m in re.finditer(r'^--- !u!(\d+) &(-?\d+)([^\n]*\n.*?)(?=^--- !u!|\Z)',Path(path).read_text(),re.M|re.S)}
a=docs(S/'scene-before-area4.unity');b=docs(R/'unity/AthenHill/Assets/AthenHill/Scenes/AthenHill.unity');changed=[i for i in a.keys()&b.keys() if a[i]!=b[i]]
expected={9223372036854775807:'scene root list',1851674839:'four development landmarks',1317304772:'city light circuit additions',747227300:'light-budget lamp additions',5318005487614333445:'Area 3 boundary instance - four mesh references',751889608:'one basin mesh reference',863233057:'Area 3 east collider disabled'}
protected=json.loads((S/'starting-dirty.json').read_text())|json.loads((S/'protected-assets.json').read_text());bad=[]
intentional=json.loads((S/'intentional-documentation.json').read_text()) if (S/'intentional-documentation.json').exists() else {}
for path,digest in protected.items():
 if path=='unity/AthenHill/Assets/AthenHill/Scenes/AthenHill.unity':continue
 if path in intentional:digest=intentional[path]
 p=R/path
 if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest()!=digest:bad.append(path)
report=dict(passed=not bad and not(a.keys()-b.keys()) and not(set(changed)-expected.keys()),protectedFiles=len(protected)-1,changedProtectedFiles=bad,removedOldSceneDocuments=sorted(a.keys()-b.keys()),addedSceneDocuments=len(b.keys()-a.keys()),changedExistingSceneDocuments=[dict(id=i,type=b[i]['type'],purpose=expected.get(i,'UNEXPECTED')) for i in changed],intentionalDocumentationUpdates=intentional)
(E/'preservation-audit.json').write_text(json.dumps(report,indent=2));(E/'scene-existing-records.diff').write_text(''.join(line for i in sorted(changed) for line in difflib.unified_diff(a[i]['text'].splitlines(True),b[i]['text'].splitlines(True),fromfile='before/'+str(i),tofile='after/'+str(i))))
print(json.dumps(report,indent=1));assert report['passed']
