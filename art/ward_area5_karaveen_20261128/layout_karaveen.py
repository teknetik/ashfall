"""Stable named arrival/trade/rest clusters. No Assets or scene writes."""
import json,math,random,struct
from pathlib import Path
H=Path(__file__).resolve().parent;r=random.Random(281205)
d={k:[] for k in ['props','drifts','plants','decals']}
def prop(name,id,x,z,yaw=0,scale=1,kit='street',y=.015,support=None):
    v=dict(name=name,id=id,p=[x,y,z],yaw=yaw,scale=scale,kit=kit)
    if support:v['support']=support
    d['props'].append(v)
def plant(name,kind,x,z,scale=.8,y=-.015,normal=[0,1,0]):d['plants'].append(dict(name=name,kind=kind,p=[x,y,z],scale=scale,normal=normal,yaw=r.uniform(0,360)))
def decal(name,x,y,z,size,normal,mat,fade=.65,tile=-1):d['decals'].append(dict(name=name,p=[x,y,z],size=size,normal=normal,mat=mat,fade=fade,tile=tile))
for row in [
 ('arrival tally table','picnic_table',71.5,5.9,90,.75),
 ('delivery ledger basket','basket_flat',71.5,5.9,0,.75,'street',.02,'arrival tally table'),
 ('arrival tally stool','stool_wood',73.8,5.9,15,.9),
 ('awaiting porter crate','crate_long',67,6.0,0,.8),
 ('awaiting porter sack','sack_tied_a',66.5,7.4,0,.9),
 ('north trade stock','handcart',63,17.1,90,.85),
 ('spare cloth bundle','tarp_stack',67,20.5,0,.85),
 ('cloth display basket','basket_lidded',70.6,20.7,0,.85),
 ('trade water cask','drum_blue',74,23.2,0,.85),
 ('trade sheltered case','crate_wood',63.1,27.7,0,.95),
 ('trade iron case','crate_red',66.4,27.7,0,.9),
 ('trade rations sack','sack_tied_b',69.4,27.5,0,.95),
 ('trade display table','picnic_table',71.2,25.0,90,.70),
 ('trade pottery basket','basket_flat',71.2,25,0,.9,'street',.015,'trade display table'),
 ('packing rear stock 1','crate_long',64.5,-23.9,0,.85),
 ('packing rear stock 2','crate_wood',67.8,-23.8,0,.9),
 ('packing rear stock 3','sack_tied_a',70.3,-23.9,0,.9),
 ('packing worktable','workbench_trolley',68.6,-20.8,90,1.0,'simready'),
 ('packing small case','toolbox',68.6,-20.8,0,.8,'street',.015,'packing worktable'),
 ('packing sorter stool','stool_wood',70.8,-20.8,0,.85),
 ('packing broom','broom',62.8,-23.5,0,.9),
 ('packing outdoor stock','tarp_stack',63.3,-12.2,0,.9),
 ('packing shoulder basket','basket_lidded',64.6,-12.4,0,.95),
 ('waiting load handcart','handcart',73.5,-11.3,0,.85),
 ('repair bench','workbench_trolley',93.3,-16.7,0,1.1,'simready'),
 ('repair red tools','red_metal_toolbox',93.3,-16.7,0,.7,'simready',.015,'repair bench'),
 ('repair oil drum','drum_steel_blue',94.5,-21.5,0,.85),
 ('repair spare drum','drum_red',93,-21.5,0,.85),
 ('repair removed wheel','tyre',91,-21.6,0,.9),
 ('repair scrap case','crate_wood',94.6,-10.5,0,.85),
 ('repair parts bins','toolbox',94.6,-10.5,0,.9,'street',.015,'repair scrap case'),
 ('repair pail','bucket_wood',89.5,-21.6,0,.85),
 ('shade rest bench','bench_painted',90.4,26.6,0,.95),
 ('shade rest table','picnic_table',90.6,22.8,0,.8),
 ('shade clay jug','pot_clay',90.6,22.8,0,.75,'street',.015,'shade rest table'),
 ('shade seat 1','stool_wood',88.3,22.8,20,.9),
 ('shade seat 2','stool_wood',93,22.8,-20,.9),
 ('shade shared stores','basket_lidded',94.4,26.6,0,.8),
 ('shade planted vessel','pot_clay_planted',86.1,27.5,0,.95),
 ('shade planted herbs','planter_short_planted',94.7,17.6,0,.9),
 ('arrival drinking reserve','tub_wood',85.9,7,0,.95),
 ('reserve green can','jerrycan_green',87,7.1,0,.85),
 ('loading queue bench','bench_painted',84.8,3.8,90,.9),
 ('trade threshold planting','pot_clay_planted',75.7,21.3,0,.85),
 ('packing threshold planting','pot_clay_planted_grass',74.5,-14,0,.9),
 ('broken remnant planted case','planter_short_planted',72.9,-7.8,0,.8),
 ('arrival refuse sorting','bin_galv_rust',60.5,-5.7,0,.95),
 ('arrival flattened carton','carton',60.7,-7,5,.8),
 ('east salvage bundle','tarp_stack',97,-4.3,0,.9),
]:prop(*row)
# Small plants occupy work islands, damp post feet and open paving joints.
clusters=[(67,6.7),(86,6.8),(64,-12.5),(73.2,-7.6),(88.8,-21.7),(96,-9.5),(64,20.2),(86,27.4),(95,18),(92,-2),(61,-6)]
for j,(cx,cz) in enumerate(clusters):
    for i in range(4):prop('caught trade litter '+str(j)+' '+str(i),r.choice(['paper_a','tin_a','card_flat_b','rag']),cx+r.uniform(-.6,.6),cz+r.uniform(-.4,.4),r.uniform(0,360),r.uniform(.65,.95))
    decal('localized work scuff '+str(j),cx,.015,cz,[2.1,1.6],[0,-1,0],'weather',.45,1)
    for i in range(3):plant('open joint '+str(j)+' '+str(i),r.choice(['weed','grass','creeper']),cx+r.uniform(-.8,.8),cz+r.uniform(-.8,.8),r.uniform(.55,.9))
for j,(x,z) in enumerate([(62,-24),(75,-24),(62,-15),(75,-15),(62,22),(76,22),(62,29),(76,29),(87,-23),(96,-23),(87,-9),(96,-9),(85.5,17),(95.5,17),(85.5,28),(95.5,28),(98,-23),(98,-10),(98,8),(98,26)]):
    for i in range(2):plant('foundation growth '+str(j)+' '+str(i),r.choice(['weed','creeper','grass']),x+r.uniform(-.15,.15),z+r.uniform(-.18,.18),r.uniform(.65,1.05))
for j,(a,b,z,yaw) in enumerate([(62,75,-25,0),(62,76,29,180),(87,96,-23,0),(65,68,-7,180),(72,74,-7,180)]):
    x=a+.4
    while x<b-.2:
        d['drifts'].append(dict(name='shelter sand '+str(j)+' '+str(round(x,2)),piece=r.choice(['Run_S','Run_M','Run_Low']),p=[x,-.008,z],yaw=yaw,scale=r.uniform(.8,1.1)));x+=r.uniform(1.1,1.8)
for j,(x,z,yaw) in enumerate([(67,7,40),(86.6,7,15),(64,-12,80),(74,-8,-35),(96.5,-5,0),(84,24,70),(62,20,20),(96,29,-20),(60,-6,45),(93,3,30)]):
    d['drifts'].append(dict(name='open wind tongue '+str(j),piece='Sheet',p=[x,-.008,z],yaw=yaw,scale=r.uniform(.9,1.25)))
for j,(x,z,n) in enumerate([(62,-20,[-1,0,0]),(74.99,-21,[1,0,0]),(62,26,[-1,0,0]),(95.99,-16,[1,0,0])]):
    for i in range(4):plant('damp seam '+str(j)+' '+str(i),'creeper',x,z,.9,.12+i*.3,n)
    decal('damp seam trace '+str(j),x,1,z,[1.1,2],[-v for v in n],'weather',.45,3)
for name,x,y,z,n,mat in [('Karaveen delivery rota',74.99,1.7,-20,[1,0,0],'karaveen'),('packing appeal',62.005,1.7,-19,[-1,0,0],'repair'),('trade water notice',75.995,1.7,25,[1,0,0],'water'),('yard swap paper',72.8,1.1,-6.995,[0,0,-1],'swap'),('repair return notice',95.995,1.7,-12,[1,0,0],'repair')]:
    w,h=struct.unpack('>II',(H.parent/'ward_residential_weathering_20261127/posters'/(mat+'.png')).read_bytes()[16:24]);decal(name,x,y,z,[1.1*w/h,1.1],n,'generated:'+mat,.86)
for a in d.values():assert len({v['name'] for v in a})==len(a)
(H/'layout.json').write_text(json.dumps(d,indent=2));print({k:len(v) for k,v in d.items()})
