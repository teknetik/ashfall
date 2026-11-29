"""CPU search to reject obviously blocked candidate layouts before Unity access.
Conservative dated box bounds only. Exact mesh/ground/swept/actor checks still required.
"""
import json,math
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent.parent
REPO=ROOT.parent.parent
rows=json.loads((REPO/'unity/evidence/karaveen_ground_repair/20261129/after-colliders.json').read_text())
obstacles=[r for r in rows if r['type'] not in ['WheelCollider','MeshCollider'] and r['center'][1]+r['size'][1]/2>.60]
centres=np.array([r['center'] for r in obstacles]);sizes=np.array([r['size'] for r in obstacles]);mins=centres-sizes/2;maxs=centres+sizes/2
boxes=[(0,1.17,0,1.36,.52,4.57),(0,2.50,2.75,1.40,.98,1.65),(0,2.45,-2.45,1.40,.90,2.03),(-1.56,2.60,3.60,.10,.24,.18),(1.56,2.60,3.60,.10,.24,.18)]
lanes=json.loads((REPO/'art/ward_population_20261129/lanes.json').read_text())
segments=[(np.array(a)[[0,2]],np.array(b)[[0,2]]) for lane in lanes for a,b in zip(lane['points'],lane['points'][1:]) if a[0]>50 and b[0]>50 and a[1]<.6 and b[1]<.6]

def blocked(x,z):
 for bx,by,bz,hx,hy,hz in boxes:
  lo=np.array([x+bx-hx,by-hy,z+bz-hz]);hi=np.array([x+bx+hx,by+hy,z+bz+hz])
  if np.any(np.all((lo<maxs)&(hi>mins),axis=1)):return True
 return False

def lane_conflict(x,z):
 # Segment vs expanded parked body footprint (axis-aligned, +Z nose).
 lo=np.array([x-1.36-.35,z-4.57-.35]);hi=np.array([x+1.36+.35,z+4.57+.35])
 for a,b in segments:
  d=b-a;t0,t1=0.,1.
  for i in range(2):
   if abs(d[i])<1e-8:
    if a[i]<lo[i] or a[i]>hi[i]:t1=-1;break
   else:
    u,v=sorted(((lo[i]-a[i])/d[i],(hi[i]-a[i])/d[i]));t0=max(t0,u);t1=min(t1,v)
  if t0<=t1:return True
 return False

candidates=[];strips=[]
for x in np.arange(60,101,.25):
 good=[]
 for z in np.arange(-26,29,.25):
  free=not blocked(x,z);good.append((float(z),free))
  if free and not lane_conflict(x,z):candidates.append([float(x),float(z)])
 runs=[];start=None
 for z,free in good+[(29.,False)]:
  if free and start is None:start=z
  elif not free and start is not None:
   runs.append((z-.25-start,start,z-.25));start=None
 if runs:
  length,a,b=max(runs);strips.append({'x':float(x),'centre_travel_m':length,'z_min':a,'z_max':b})
report={'scope':'Dated box AABB exclusion plus centreline segment exclusion padded .35m; no support/mesh/passing-lane/steered sweep qualification','candidate_count':len(candidates),'parking_candidates':candidates,'longest_clear_straight_strips':sorted(strips,key=lambda s:-s['centre_travel_m'])}
(ROOT/'review/parking-candidates.json').write_text(json.dumps(report,indent=2))
print(json.dumps({'candidate_count':len(candidates),'longest_strips':report['longest_clear_straight_strips'][:15],'sample_parking':candidates[::max(1,len(candidates)//20)]},indent=2))
