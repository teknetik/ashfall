from pathlib import Path
import json,hashlib,os,math
ref=Path('/home/teknetik/.local/state/ward-programme/first-robot/r4-shop-corridor-design/survey.py')
s=ref.read_text().split("case=root/")[0].replace("root=Path.home()/'code/ao2-first-companion'","root=Path('/home/teknetik/code/ao2')").replace("reference=here.parent/'rescue-r2'","reference=Path('/home/teknetik/.local/state/ward-programme/first-robot/rescue-r2')")
g={'__file__':str(ref),'__name__':'geometry_only'};exec(compile(s,'current-shop-geometry','exec'),g)
np=g['np'];out=Path('/home/teknetik/code/ao2/unity/evidence/combined_delivery/20261130/native-pip-20261130T100236')
h=out/'earned-save-history/1796036177092084524-b743c0a604ae'
live=json.loads((h/'vehicle-state.json').read_text());v=live['vehicle'];centre=np.array(v['position'])[[0,2]];front=np.array(v['forward'])[[0,2]];front/=np.linalg.norm(front);side=front[::-1]*[1,-1]
def world(a,b):return centre+a*side+b*front
entry=np.array(live['robotRescue']['player'])[[0,2]];slot=np.array(live['mission']['cargoSockets'][2]['approachPosition'])[[0,2]];stand=np.array(live['robotRescue']['stand'])[[0,2]]+[-.69,.12];corner=world(-1.3,-2.1)
polys=[(n,p) for n,k,p,_,lo,hi,_,_ in g['g']['polys'] if n!='COL_Ground' and hi>.08 and lo<1.8];polys.append(('stock Mule body envelope',np.array([world(*x) for x in [(-.64,-1.57),(.64,-1.57),(.64,1.57),(-.64,1.57)]])))
def distance(pt,poly):
 e=np.roll(poly,-1,axis=0)-poly;keep=np.linalg.norm(e,axis=1)>1e-8;e=e[keep];d=pt-poly[keep];cross=e[:,0]*d[:,1]-e[:,1]*d[:,0]
 if all(cross>=-1e-9) or all(cross<=1e-9):return 0.
 t=np.clip(np.sum(d*e,axis=1)/np.sum(e*e,axis=1),0,1);return float(np.min(np.linalg.norm(d-e*t[:,None],axis=1)))
def survey(points):
 rows=[]
 for a,b in zip(points,points[1:]):
  for t in np.linspace(0,1,math.ceil(np.linalg.norm(b-a)/.03)+1):
   p=a+(b-a)*t;near=min((distance(p,poly),name) for name,poly in polys if poly.min(0)[0]-3<p[0]<poly.max(0)[0]+3 and poly.min(0)[1]-3<p[1]<poly.max(0)[1]+3);rows.append((near[0],near[1],p.tolist()))
 low=min(rows);return dict(route=[p.tolist() for p in points],samples=len(rows),minCentreToSolid=low[0],nearest=low[1],at=low[2])
r=dict(sceneSha256=hashlib.sha256((g['root']/'unity/AthenHill/Assets/AthenHill/Scenes/AthenHill.unity').read_bytes()).hexdigest(),source=str(h),capsuleRadius=.35,skin=.03,exitToSocket=survey([entry,corner,slot]),socketToStand=survey([slot,corner,stand]),scope='Static centre-line clearance only; retains original precise foot targets and dynamic contact checks.')
Path('/home/teknetik/code/ao2/art/combined_delivery_20261130/native-v7/foot-geometry.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r))
