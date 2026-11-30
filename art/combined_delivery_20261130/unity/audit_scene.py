"""Prove that appearance authoring changed only the ten selected resident subtrees."""
import hashlib
import json
from pathlib import Path
import re

ROOT=Path('/home/teknetik/code/ao2')
STATE=Path.home()/'.local/state/ward-programme/combined-20261130'
before=STATE/'scene-with-pip-before-people.unity'
after=ROOT/'unity/AthenHill/Assets/AthenHill/Scenes/AthenHill.unity'
slots={1000,1003,1006,1009,1012,1015,1018,1021,1024,1026}
def records(path):
    return {i:(int(t),body) for t,i,body in re.findall(r'^--- !u!(\d+) &(\d+)(?: stripped)?\n(.*?)(?=^--- !u!|\Z)',path.read_text(),re.M|re.S)}
def ref(text,key):
    match=re.search(r'\b'+re.escape(key)+r': \{fileID: (\d+)',text)
    return match[1] if match else None
a,b=records(before),records(after)
roots={ref(body,'m_GameObject') for _,body in a.values() if 'AthenHill.Runtime::AthenHill.ResidentRoutine' in body and int(re.search(r'^  identity: (\d+)',body,re.M)[1]) in slots}
assert len(roots)==10
def subtree(data):
    allowed=set(roots);parents={}
    for key,(kind,body) in data.items():
        if kind==4:parents[key]=(ref(body,'m_GameObject'),ref(body,'m_Father'))
    changed=True
    while changed:
        changed=False
        for key,(kind,body) in data.items():
            if key in allowed:continue
            go=ref(body,'m_GameObject');prefab=ref(body,'m_PrefabInstance')
            if ((go in allowed) or (prefab not in (None,'0') and prefab in allowed)
                or (kind==4 and parents[key][1] in allowed)
                or (kind==1001 and ref(body,'m_TransformParent') in allowed)):
                allowed.add(key);changed=True
                if kind==4 and go:allowed.add(go)
    return allowed
old_allowed,new_allowed=subtree(a),subtree(b)
changed=[key for key in a.keys()&b.keys() if a[key]!=b[key]]
removed=a.keys()-b.keys();added=b.keys()-a.keys()
diagnostics=dict(changedOutside=[key for key in changed if key not in old_allowed],removedOutside=sorted(removed-old_allowed),addedOutside=sorted(added-new_allowed))
(STATE/'scene-audit-diagnostics.json').write_text(json.dumps(diagnostics,indent=2)+'\n')
serialization_only=[]
for key in diagnostics['changedOutside']:
    # Unity normalizes two empty scalars in the additive Pip records and writes
    # the new rescue link after the existing session field on the cargo mission.
    # Permit those exact byte changes, with both references checked literally.
    assert key in {'2246112903','2246112901','1926802322'}, ('Unexpected outside record',key)
    normalize=lambda text:'\n'.join(line.rstrip() for line in text.splitlines())
    old=normalize(a[key][1]);new=normalize(b[key][1])
    if key=='1926802322':
        old=old.replace('  robotRescue: {fileID: 2246112903}\n  session: {fileID: 1607540210}',
                        '  session: {fileID: 1607540210}\n  robotRescue: {fileID: 2246112903}')
    assert a[key][0]==b[key][0] and old==new, ('Outside record has semantic changes',key)
    serialization_only.append(key)
assert removed<=old_allowed, 'Original world record removed'
assert added<=new_allowed, 'New record outside selected residents'
assert len(changed)>=10 and removed and added, 'All ten appearance replacements must be present'
# Identity, routine, network and home zone are untouched; only the actor link,
# height and stride speed may differ on each existing routine.
for key,(kind,body) in a.items():
    if 'AthenHill.Runtime::AthenHill.ResidentRoutine' not in body:continue
    clean=lambda text:re.sub(r'^  (actor|height|speed): .*\n','',text,flags=re.M)
    assert key in b and clean(body)==clean(b[key][1]), ('Resident routine changed',key)
report=dict(passed=True,beforeRecords=len(a),afterRecords=len(b),selectedResidentRoots=sorted(roots),changedWithinSelectedResidents=len(changed)-len(serialization_only),serializationOnlyPipRecords=serialization_only,removedWithinSelectedResidents=len(removed),addedWithinSelectedResidents=len(added),outsideSemanticChanges=0,beforeSha256=hashlib.sha256(before.read_bytes()).hexdigest(),afterSha256=hashlib.sha256(after.read_bytes()).hexdigest())
(ROOT/'unity/evidence/combined_delivery/20261130/scene-delta.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report))
