"""Compare serialized existing scene records against the actual population handoff.
Reports every changed existing record; geometry/actor removals fail. No scene writes.
"""
from pathlib import Path
import re,json,hashlib,difflib,sys
ROOT=Path(__file__).resolve().parents[3]
STATE=Path.home()/'.local/state/ward-programme/road-hauler-20261129'
REL='unity/AthenHill/Assets/AthenHill/Scenes/AthenHill.unity'
def records(path):
    data=path.read_text();marks=list(re.finditer(r'^--- !u!(\d+) &(-?\d+).*\n',data,re.M))
    return {m[2]:(int(m[1]),data[m.end():marks[i+1].start() if i+1<len(marks)else len(data)])for i,m in enumerate(marks)}
a,b=records(STATE/'source-before'/REL),records(ROOT/REL)
changed=[]
for key,(kind,body)in a.items():
    if key not in b:continue
    other=b[key][1]
    if body!=other:
        name=re.search(r'^  m_Name: (.*)',body,re.M)
        changed.append(dict(fileId=key,classId=kind,name=name[1]if name else None,diff=list(difflib.unified_diff(body.splitlines(),other.splitlines(),n=2))))
removed=[dict(fileId=k,classId=a[k][0])for k in a.keys()-b.keys()]
# Component data changes must be reviewed; no existing transforms/renderers/colliders may move.
protected={4,20,21,23,33,54,65,81,95,108,137,154,195,224}
approvedMule=[]
if '--mule-r2' in sys.argv:
    for key in ['1708792341','2010463625']:
        old,new=a[key][1],b[key][1]
        pattern=r'(?m)^  m_Materials:\n(?:  - .*\n)*'
        x,y=re.search(pattern,old),re.search(pattern,new)
        assert x and y and x[0].count('  - ')==y[0].count('  - ')==1
        assert re.sub(pattern,'  m_Materials: APPROVED_R2_MATERIAL\n',old)==re.sub(pattern,'  m_Materials: APPROVED_R2_MATERIAL\n',new),('Unexpected parked renderer change',key)
        approvedMule.append(key)
    key='1645252687';old,new=a[key][1],b[key][1];pattern=r'(?m)^  m_Children:\n(?:  - .*\n)*'
    x,y=re.search(pattern,old),re.search(pattern,new);assert x and y
    before,after=x[0].splitlines()[1:],y[0].splitlines()[1:]
    assert after[:len(before)]==before and len(after)==len(before)+1
    assert re.sub(pattern,'  m_Children: APPROVED_ONE_OPTICS_CHILD\n',old)==re.sub(pattern,'  m_Children: APPROVED_ONE_OPTICS_CHILD\n',new)
    approvedMule.append(key)
report=dict(baseline='Population source handoff f117260aabd59beaefb4d30c7c0f2a46eebeac678ec4996fbf4a0fc4a81ee639',currentSha256=hashlib.sha256((ROOT/REL).read_bytes()).hexdigest(),existingRecords=len(a),newRecords=len(b.keys()-a.keys()),removed=removed,changed=changed,approvedMuleR2Records=approvedMule,protectedChanged=[r['fileId']for r in changed if r['classId']in protected and r['fileId']not in approvedMule],passed=not removed and not any(r['classId']in protected and r['fileId']not in approvedMule for r in changed),scope='Exact existing YAML records; new vehicle and source code/native behavior require separate checks')
p=ROOT/'art/karaveen_road_hauler_20261129/review/scene-preservation.json';p.write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items()if k!='changed'},indent=2));print('Changed existing',[(r['fileId'],r['classId'],r['name'])for r in changed])

if not report['passed']:raise SystemExit(2)
