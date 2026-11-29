"""Stable source-only Freight cargo/rest/wear placements; no scene writes."""
import json,random,struct
from pathlib import Path
H=Path(__file__).resolve().parent;r=random.Random(281206)
d={k:[] for k in ['props','drifts','plants','decals']}
def prop(name, id, x, z, yaw=0, scale=1, kit='street', y=0.015, support=None):
    v = dict(name=name, id=id, p=[x, y, z], yaw=yaw, scale=scale, kit=kit)
    if support:
        v['support'] = support
    d['props'].append(v)

def plant(name, kind, x, z, scale=0.8, y=-0.015, normal=[0, 1, 0]):
    d['plants'].append(dict(name=name, kind=kind, p=[x, y, z], scale=scale, normal=normal, yaw=r.uniform(0, 360)))

def decal(name, x, y, z, size, normal, mat, fade=0.65, tile=-1):
    d['decals'].append(dict(name=name, p=[x, y, z], size=size, normal=normal, mat=mat, fade=fade, tile=tile))
for row in [
 ('dispatch canister pallet','CanisterPallet',89.5,43,0,.8,'wardlife'),
 ('dispatch returned pallet','CanisterPallet',89.5,49,0,.8,'wardlife'),
 ('dispatch sorting shelf','crate_long',89.3,55.7,0,.85),
 ('dispatch blue drum','drum_blue',88,55.8,0,.85),
 ('dispatch weighbridge','FloorScale',86.8,46,0,.8,'wardlife'),
 ('dispatch table','workbench_trolley',87.8,52.7,90,1.0,'simready'),
 ('dispatch toolbox','toolbox',87.8,52.7,0,.8,'street',.015,'dispatch table'),
 ('stores front tally','TallyDesk',74.3,65.6,90,.85,'wardlife'),
 ('stores back pallet','CanisterPallet',64,64.5,0,.8,'wardlife'),
 ('stores back wooden crates','crate_long',67,64.5,0,.9),
 ('stores backed sacks','sack_tied_a',70.5,64.5,0,.9),
 ('stores side red drum','drum_red',63.2,59.5,0,.9),
 ('stores rest stool','stool_wood',70.9,61.4,0,.85),
 ('gantry waiting canister','CanisterPallet',69.6,48.8,0,.8,'wardlife'),
 ('gantry waiting crate','crate_wood',66.2,48.6,0,.9),
 ('gantry lashed stock','tarp_stack',63.3,44.9,0,.9),
 ('gantry spare pail','bucket_wood',64.5,41.8,0,.85),
 ('gantry work seat','stool_wood',73.6,48.2,0,.85),
 ('outbound handcart','handcart',86.4,38.3,90,.9),
 ('outbound wood case','crate_long',89.5,38.1,0,.8),
 ('open sorting table','workbench_trolley',65.4,38.8,90,1.0,'simready'),
 ('open sorting tools','toolbox',65.4,38.8,0,.8,'street',.015,'open sorting table'),
 ('open stock stool','stool_wood',67.7,38.8,0,.85),
 ('open salvage bin','bin_galv_rust',61.2,38,0,.9),
 ('outbound sack','sack_tied_b',71,38.1,0,.9),
 ('front shelter planter','planter_short_planted',83.4,41,0,.85),
 ('rear stores planted pot','pot_clay_planted',73.7,66.2,0,.9),
 ('freight wait bench','bench_painted',76.1,58.1,90,.95),
 ('freight wait planted vessel','pot_clay_planted_grass',76.2,59.7,0,.95),
 ('freight water reserve','tub_wood',75.6,67,0,.9),
]:prop(*row)
clusters=[(65.2,39.8),(71,38.1),(63.5,45),(69.5,48.8),(76,58),(89.5,43),(89.5,55),(63.2,59.5)]
for j,(x,z) in enumerate(clusters):
 for i in range(4):prop('caught freight litter '+str(j)+' '+str(i),r.choice(['paper_a','tin_a','card_flat_b','rag']),x+r.uniform(-.55,.55),z+r.uniform(-.45,.45),r.uniform(0,360),r.uniform(.6,.9))
 decal('cargo work scuffs '+str(j),x,.017,z,[2.4,1.7],[0,-1,0],'weather',.45,1)
 for i in range(3):plant('freight joint '+str(j)+' '+str(i),r.choice(['weed','grass','creeper']),x+r.uniform(-.8,.8),z+r.uniform(-.7,.7),r.uniform(.65,.95))
for j,(x,z) in enumerate([(62,58),(73,58),(62,66),(73,66),(84,41),(91,41),(84,57),(91,57),(65,43),(72,43),(65,47),(72,47),(60.2,37),(60.2,64),(91.8,62),(87,67.8)]):
 for i in range(2):plant('freight footing '+str(j)+' '+str(i),r.choice(['grass','creeper','weed']),x+r.uniform(-.12,.12),z+r.uniform(-.12,.12),r.uniform(.65,.95))
for j,(a,b,z,yaw) in enumerate([(62,73,66,0),(84,91,57,0),(84,91,41,180)]):
 x=a+.3
 while x<b-.2:
  d['drifts'].append(dict(name='stores deposit '+str(j)+' '+str(round(x,2)),piece=r.choice(['Run_S','Run_M','Run_Low']),p=[x,-.006,z],yaw=yaw,scale=r.uniform(.75,1.05)));x+=r.uniform(1.2,1.8)
for j,(x,z) in enumerate([(65,40),(69,49),(75.5,59),(89,39),(61.5,61),(89,63)]):d['drifts'].append(dict(name='yard sand tongue '+str(j),piece='Sheet',p=[x,-.006,z],yaw=r.uniform(0,360),scale=1.05))
for name,x,y,z,n,mat in [('freight dispatch notice',91.01,1.7,53,[-1,0,0],'karaveen'),('stores repair rota',62.01,1.7,62,[-1,0,0],'repair'),('freight water reserve notice',72.99,1.7,64,[1,0,0],'water')]:
 w,h=struct.unpack('>II',(H.parent/'ward_residential_weathering_20261127/posters'/(mat+'.png')).read_bytes()[16:24]);decal(name,x,y,z,[1.05*w/h,1.05],n,'generated:'+mat,.85)
for rows in d.values():assert len({a['name'] for a in rows})==len(rows)
(H/'layout.json').write_text(json.dumps(d,indent=2));print({k:len(v) for k,v in d.items()})
