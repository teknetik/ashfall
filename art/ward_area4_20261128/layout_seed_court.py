"""Seed propagation, potting and packing: deterministic stable-name catalogue placements."""
import json,random,math,struct
from pathlib import Path
H=Path(__file__).resolve().parent;r=random.Random(281204)
d={k:[] for k in ['props','drifts','plants','decals']}
def prop(name,id,x,z,yaw=0,scale=1,kit='street',y=.015,support=None):
 row=dict(name=name,id=id,p=[x,y,z],yaw=yaw,scale=scale,kit=kit)
 if support:row['support']=support
 d['props'].append(row)
def plant(name,kind,x,z,scale=.7,y=-.015,normal=[0,1,0]):d['plants'].append(dict(name=name,kind=kind,p=[x,y,z],scale=scale,normal=normal,yaw=r.uniform(0,360)))
def decal(name,x,y,z,size,normal,mat,fade=.65,tile=-1):d['decals'].append(dict(name=name,p=[x,y,z],size=size,normal=normal,mat=mat,fade=fade,tile=tile))
for row in [
 ('open packing table','picnic_table',93.6,-69.9,0,.72),
 ('packing basket','basket_flat',93.6,-69.9,0,.85,'street',.015,'open packing table'),
 ('packing seat','stool_wood',95.5,-69.9,20,.8),
 ('seed court bench','bench_painted',90,-66.4,90,.8),
 ('packed case','crate_wood',90.4,-70.2,8,.7),('packing sack','sack_tied_a',90.2,-71.3,0,.8),
 ('work counter clay pots','pot_clay',91.4,-78.3,0,.7,'street',.91),
 ('work counter watering can','watering_can',95.4,-78.3,15,.8,'street',.91),
 ('work counter toolbox','toolbox',93.6,-78.3,0,.75,'street',.91),
 ('low shelf seed basket','basket_flat',92.2,-78.75,0,.65,'street',1.56),
 ('upper shelf saved tin','tin_a',94.5,-78.75,0,.8,'street',2.18),
 ('potting floor sacks','sack_tied_b',90.7,-77.1,8,.8),
 ('potting spare pot','pot_clay',90.6,-75.9,0,.9),
 ('potting broom','broom',96.6,-77.5,-10,.9),
 ('potting seed case','crate_red',96.3,-76.7,0,.65),
 ('potting hand barrow','wheelbarrow',96.1,-74.4,180,.7,'simready'),
 ('garden pail','bucket_wood',96.7,-68.4,0,.8),
 ('garden spare hose can','jerrycan_green',96.8,-66,0,.8),
 ('north home planted pot','pot_clay_planted',91.6,-61.7,0,.75),
 ('north home grass pot','pot_clay_planted_grass',98.2,-61.7,0,.8),
 ('north rear basket','basket_lidded',92,-53.6,0,.8),
 ('north rear sack','sack_tied_b',98,-53.6,0,.75),
 ('east home rain tub','tub_wood',100.5,-71.9,0,.75),
 ('east home planter','planter_short_planted',100.4,-64.2,0,.65),
 ('east rear case','crate_long',107.4,-77.7,90,.5),
 ('rear repair stock','tarp_stack',98,-80.1,0,.6),
 ('rear metal toolbox','red_metal_toolbox',98,-80.1,0,.6,'simready',.015,'rear repair stock'),
 ('north boundary handcart','handcart',103.3,-46.3,10,.7),
 ('north saved drums','drum_steel_blue',97,-45.7,0,.8),
 ('shared boundary refuse','bin_galv_rust',86.9,-74,0,.75),
 ('shared boundary carton','carton',87.2,-75,-10,.65),
 ('south lane tote','tote_blue',98,-85.1,0,.7),
]:prop(*row)
# Sparse cultivated plants within the two beds; existing CC0 low growth geometry.
for bed,x in enumerate([91.4,94.4]):
 for i in range(4):
  for k in range(2):plant('propagation bed '+str(bed)+' '+str(i)+' '+str(k),'creeper' if bed==0 else 'weed',x+.65*k,-68.15+i*.65,.42,y=.52)
# Caught litter around work islands and storage, away from the main route.
clusters=[(90.1,-70.6),(96.9,-70.8),(90.7,-76.7),(96.5,-77.1),(100.4,-72),(99,-79.4),(86.9,-74.6),(104,-46.3)]
for cluster,(cx,cz) in enumerate(clusters):
 for i in range(4):prop('caught litter '+str(cluster)+'-'+str(i),r.choice(['paper_a','tin_a','card_flat_b','rag']),cx+r.uniform(-.35,.35),cz+r.uniform(-.3,.3),r.uniform(0,360),r.uniform(.6,.85))
 decal('localized use '+str(cluster),cx,.015,cz,[1.35,1.2],[0,-1,0],'weather',.4,1)
for x,z in [(91.1,-61.2),(98.9,-61.2),(91,-53.8),(99,-54),(100.9,-70.1),(100.9,-78.6),(107.1,-63),(107.1,-79),(90,-79),(97.2,-77.8),(97.2,-74),(86.4,-58),(86.4,-78),(109.8,-57),(109.8,-74),(109.8,-81),(92,-85.8),(105,-85.8),(97,-45.2),(103,-45.2)]:
 for i in range(r.randint(1,3)):plant('volunteer joint '+str(x)+' '+str(z)+' '+str(i),r.choice(['weed','grass','creeper']),x+r.uniform(-.08,.08),z+r.uniform(-.1,.1),r.uniform(.45,.68))
for x,z,n in [(100.99,-72,[1,0,0]),(97.01,-78.8,[1,0,0]),(86.34,-69,[1,0,0])]:
 for i in range(4):plant('damp mortar '+str(x)+' '+str(i),'creeper',x,z+r.uniform(-.15,.15),r.uniform(.6,.8),.15+i*.28,n)
 decal('damp trace '+str(x),x,.9,z,[.8,1.7],[-v for v in n],'weather',.45,3)
for name,a,b,n,holes in [
 ('north homes',(91,-61.04),(99,-61.04),(0,-1),(4,)),
 ('north rear',(91,-53.96),(99,-53.96),(0,1),(4,)),
 ('east homes',(100.96,-62),(100.96,-80),(-1,0),(4,13)),
 ('east rear',(107.04,-80),(107.04,-62),(1,0),()),
 ('potting front',(90,-72.96),(97,-72.96),(0,1),(3.5,)),
 ('potting west',(89.96,-79),(89.96,-73),(-1,0),()),
 ('potting east',(97.04,-73),(97.04,-79),(1,0),()),
 ('east boundary',(109.98,-46),(109.98,-85),(-1,0),()),
 ('north boundary',(86.5,-45.02),(109.5,-45.02),(0,-1),()),
 ('south boundary',(86.5,-85.98),(109.5,-85.98),(0,1),()),
 ('shared boundary',(86.32,-54),(86.32,-80),(1,0),()),
]:
 dx,dz=b[0]-a[0],b[1]-a[1];ln=math.hypot(dx,dz);dx/=ln;dz/=ln;t=.5
 while t<ln-.4:
  if not any(abs(t-v)<1.65 for v in holes) and r.random()<.68:
   d['drifts'].append(dict(name=name+' deposit '+str(round(t,2)),p=[a[0]+t*dx,-.008,a[1]+t*dz],piece=r.choice(['Run_S','Run_M','Run_Low']),yaw=math.degrees(math.atan2(n[0],n[1])),scale=r.uniform(.65,.95)))
  t+=r.uniform(1.3,2.2)
 for t in [.18*ln,.53*ln,.82*ln]:
  if any(abs(t-v)<1.8 for v in holes):continue
  decal(name+' film '+str(t),a[0]+t*dx+n[0]*.35,.015,a[1]+t*dz+n[1]*.35,[2.3,1],[0,-1,0],'sand_sheet',.35)
  decal(name+' contact '+str(t),a[0]+t*dx,.4,a[1]+t*dz,[3.1,.85],[-n[0],0,-n[1]],'wall_skirt',.55)
for i,(x,z,yaw,scale) in enumerate([(90.3,-70.7,15,.8),(96.7,-69.6,45,.85),(96.8,-77.1,-25,.65),(99.1,-79.3,10,.7),(108.8,-80,50,.7),(87.3,-76.6,70,.7)]):
 d['drifts'].append(dict(name='open space wind tongue '+str(i),piece='Sheet',p=[x,-.008,z],yaw=yaw,scale=scale))
for name,x,y,z,n,mat in [
 ('water rota',91.9,1.6,-61.005,[0,0,1],'water'),
 ('shared seed swap',86.365,1.6,-67.2,[-1,0,0],'swap'),
 ('repair appeal',109.995,1.6,-59,[1,0,0],'repair'),
 ('packing deliveries',96.3,1.6,-72.995,[0,0,-1],'karaveen'),
 ('seed house water notice',100.995,1.6,-72,[1,0,0],'water'),
]:decal(name,x,y,z,[.8,1.15],n,'generated:'+mat,.86)
decal('old aquifer paper',91.3,1.45,-61.003,[.4,.55],[0,0,1],'notice:Aquifer maintenance notice',.5)
decal('old delivery remnant',109.997,1.4,-59.65,[.4,.55],[1,0,0],'notice:Karaveen delivery notice',.5)
for paper in d['decals']:
 if paper['mat'].startswith('generated:'):
  w,h=struct.unpack('>II',(H.parent/'ward_residential_weathering_20261127/posters'/(paper['mat'].split(':')[1]+'.png')).read_bytes()[16:24]);paper['size'][0]=paper['size'][1]*w/h
assert all(len({p['name'] for p in v})==len(v) for v in d.values())
(H/'layout.json').write_text(json.dumps(d,indent=2));print({k:len(v) for k,v in d.items()})
