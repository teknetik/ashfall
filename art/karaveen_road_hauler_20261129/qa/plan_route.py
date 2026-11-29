"""CPU preliminary body-vs-dated-collider-bounds survey, not route qualification.
Uses road-r5 AABBs; missing/mesh containment/ground slopes and actor motion need Unity.
"""
from pathlib import Path
import json,math
ROOT=Path(__file__).resolve().parent.parent
REPO=ROOT.parent.parent
INPUT=REPO/'unity/evidence/karaveen_ground_repair/20261129/after-colliders.json'
rows=json.loads(INPUT.read_text())
# Cab is forward +Z in normalized Unity convention, source nose -X.
boxes=[('chassis',0,1.17,0,1.36,.52,4.57),('cab',0,2.50,2.75,1.40,.98,1.65),('cargo',0,2.45,-2.45,1.40,.90,2.03),('left_mirror',-1.56,2.60,3.60,.10,.24,.18),('right_mirror',1.56,2.60,3.60,.10,.24,.18)]
def overlaps(box,centre):
 _,bx,by,bz,hx,hy,hz=box;x,z=centre
 lo=[x+bx-hx,by-hy,z+bz-hz];hi=[x+bx+hx,by+hy,z+bz+hz]
 hits=[]
 for r in rows:
  if r['type']=='WheelCollider':continue
  # Terrain mesh AABB is not its physical surface; direct mesh/ground samples required later.
  if r['type']=='MeshCollider':continue
  c=r['center'];s=r['size'];rl=[c[i]-s[i]/2 for i in range(3)];rh=[c[i]+s[i]/2 for i in range(3)]
  if all(lo[i]<rh[i] and hi[i]>rl[i] for i in range(3)):hits.append(r['path'])
 return hits
samples=[]
for i in range(209):
 z=-4+i*.25;t=min(1,max(0,(z+4)/14));x=83-3*(3*t*t-2*t*t*t)
 hits={box[0]:overlaps(box,(x,z)) for box in boxes};hits={k:v for k,v in hits.items() if v}
 samples.append({'x':x,'z':z,'box_overlaps':hits})
report={'input':str(INPUT),'input_scope':'Dated ground-r5 collider AABBs, prior to population edits','samples':samples,'overlap_samples':sum(bool(s['box_overlaps']) for s in samples),'status':'preliminary CPU exclusion only; NOT qualified','limitations':['MeshCollider physical surfaces excluded, since large terrain AABBs are not solid volumes','No tyre support, grade, precise OBB or steering/rear-swing solve','No actor routes/current population state','Truck bounds provisional until actual Blender and GLB measurements']}
(ROOT/'review/preliminary-route.json').write_text(json.dumps(report,indent=2))
print(json.dumps({'samples':len(samples),'overlap_samples':report['overlap_samples'],'unique_blockers':sorted(set(p for s in samples for ps in s['box_overlaps'].values() for p in ps))},indent=2))
