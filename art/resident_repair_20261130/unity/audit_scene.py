"""Fail if this pedestrian repair changed original world records outside the saved roster."""
import hashlib
import json
from pathlib import Path
import re

ROOT=Path('/home/teknetik/code/ao2')
before=Path.home()/'.local/state/ward-programme/resident-repair-20261130/scene-before.unity'
after=ROOT/'unity/AthenHill/Assets/AthenHill/Scenes/AthenHill.unity'
def records(path):
    return {i:(int(t),body) for t,i,body in re.findall(r'^--- !u!(\d+) &(\d+)(?: stripped)?\n(.*?)(?=^--- !u!|\Z)',path.read_text(),re.M|re.S)}
a,b=records(before),records(after)
names={i:re.search(r'^  m_Name: (.*)',v,re.M).group(1).strip('"') for i,(t,v) in a.items() if t==1 and re.search(r'^  m_Name: (.*)',v,re.M)}
parents={};transforms={}
for i,(t,v) in a.items():
    if t==4:
        go=re.search(r'm_GameObject: \{fileID: (\d+)\}',v);parent=re.search(r'm_Father: \{fileID: (\d+)\}',v)
        if go:transforms[i]=go[1]
        if parent:parents[i]=parent[1]
root=next(i for i,n in names.items() if n=='Ward residents (20261129)')
top=next(t for t,g in transforms.items() if g==root)
def inside(t):
    while t in parents:
        if t==top:return True
        t=parents[t]
    return False
gameobjects={g for t,g in transforms.items() if inside(t)}
allowed=set(gameobjects)
for i,(t,v) in a.items():
    go=re.search(r'm_GameObject: \{fileID: (\d+)\}',v)
    if go and go[1] in gameobjects:allowed.add(i)
changed=[i for i in a.keys()&b.keys() if a[i]!=b[i]]
outside=[i for i in changed if i not in allowed]
added=sorted(b.keys()-a.keys());removed=sorted(a.keys()-b.keys())
assert not outside and not removed,(outside,removed)
for i in added:
    kind,body=b[i];go=re.search(r'm_GameObject: \{fileID: (\d+)\}',body)
    assert kind==111 and go and go[1] in gameobjects,(i,kind)
assert 'WardWalker Sel(Clone)' not in after.read_text()
actors=[]
for i in allowed:
    if 'AthenHill.Runtime::AthenHill.ResidentRoutine' not in b[i][1]:continue
    reference=re.search(r'actor: \{fileID: (\d+)\}',b[i][1]).group(1)
    source=re.search(r'animationSource: \{fileID: (\d+)\}',b[reference][1]).group(1)
    assert source!='0' and 'm_CullingType: 0' in b[source][1],reference
    actors.append(reference)
assert len(actors)==29,len(actors)
report=dict(passed=True,beforeRecords=len(a),afterRecords=len(b),changedWithinResidentHierarchy=len(changed),
    changedOutsideResidentHierarchy=outside,originalRecordsRemoved=removed,addedAnimationComponents=added,
    savedResidentsWithAlwaysAnimatedLegacyRig=len(actors),
    beforeSha256=hashlib.sha256(before.read_bytes()).hexdigest(),afterSha256=hashlib.sha256(after.read_bytes()).hexdigest())
path=ROOT/'unity/evidence/resident_repair/20261130/scene-delta.json';path.write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report))
