"""Purposeful repair-court clusters, used paving, deposits and public papers."""
import json,random,math,struct
from pathlib import Path
H=Path(__file__).resolve().parent;r=random.Random(271131)
d={k:[] for k in ['props','drifts','plants','decals']}
def prop(name,id,x,z,yaw=0,scale=1,kit='street',y=.015,support=None):
 row=dict(name=name,id=id,p=[x,y,z],yaw=yaw,scale=scale,kit=kit)
 if support:row['support']=support
 d['props'].append(row)
def plant(name,kind,x,z,scale=.7,y=-.015,normal=[0,1,0]):d['plants'].append(dict(name=name,kind=kind,p=[x,y,z],scale=scale,normal=normal,yaw=r.uniform(0,360)))
def decal(name,x,y,z,size,normal,mat,fade=.65,tile=-1):d['decals'].append(dict(name=name,p=[x,y,z],size=size,normal=normal,mat=mat,fade=fade,tile=tile))
# The square is occupied in two distinct islands, with pedestrian lines on both sides.
for row in [
 ('shared court table','picnic_table',29.7,-68.2,12,.85),
 ('neighbour stool','stool_wood',27.6,-69,20,1),('household basket','basket_lidded',29.2,-70.3,0,.9),
 ('repair island bench','workbench_trolley',36.0,-65.5,18,1,'simready'),
 ('island parts','stackable_parts_bin',37.6,-66.7,-10,.85,'simready'),
 ('repair island barrow','wheelbarrow',35.6,-68.3,35,.9,'simready'),
 ('salvaged rim','rim_a',37.6,-68.2,30,1),('saved tyre','tyre',38.6,-68.2,15,.9),
 ('island stock crate','crate_wood_deep',34.2,-67.2,-12,.8),
 ('forecourt cylinder','gas_cylinder',44.9,-71.6,0,1,'simready'),
 ('forecourt repair stock','tarp_stack',45,-73.8,-5,.9),('forecourt packing case','crate_long',44.9,-75.8,0,.75),
 ('north planted pot','pot_clay_planted',23,-62.1,0,1),('north grass pot','pot_clay_planted_grass',38.8,-62.1,15,.9),
 ('north doorway basket','basket_lidded',26.7,-61.7,0,.8),
 ('south planted box','planter_short_planted',23.5,-71.5,0,.9),('south tub','tub_wood',32.9,-71.2,0,.9),
 ('south watering can','watering_can',34.1,-71.3,35,.9),('south bench','bench_painted',28.8,-71.1,0,.9),
 ('west lane stock','crate_long',21.2,-76.7,90,.6),('west lane bin','bin_galv_rust',21.2,-70.5,0,.8),
 ('rear lane bins','bin_galv',40,-79.8,0,.9),('rear lane saved metal','drum_steel_blue',44.8,-80.3,0,.85),
 ('east lane spare crate','crate_wood',57.2,-69.2,10,.9),('east lane packing case','crate_long',57.1,-72.5,0,.8),
 ('bay workbench','workbench_trolley',53.7,-65.7,0,1,'simready'),
 ('bay shelving','wooden_shelving_worn',54.8,-74.9,0,1,'simready'),
 ('bay locker','storage_locker_double_bench_b01',54.8,-61.4,180,.9,'simready'),
 ('bay anvil','anvil',51.9,-71.4,20,1.7,'simready',.80),('bay parts bin','stackable_parts_bin',53.3,-73.6,10,.9,'simready'),
 ('bay toolbox','red_metal_toolbox',53.6,-65.6,0,.9,'simready',.015,'bay workbench'),
 ('bay lunch tin','metal_lunch_box',54.1,-65.7,15,1,'simready',.015,'bay workbench'),
 ('island toolbox','red_metal_toolbox',35.9,-65.4,25,.8,'simready',.015,'repair island bench'),
 ('lunch on table','pot_enamel',29.7,-68.2,0,.8,'street',.015,'shared court table'),
]:prop(*row)
# Larger ongoing jobs, stored parts and tools make the bay a working room.
for row in [
 ('bay saved crate','crate_wood_deep',50.7,-75.5,5,1.2),
 ('bay stacked case','crate_red',50.7,-75.5,-5,.9,'street',.015,'bay saved crate'),
 ('bay blue tote','tote_blue',52.4,-75.7,0,1),
 ('bay bagged spares','sack_tied_a',49.2,-75.8,-5,1),
 ('bay saved drum','drum_red',47.3,-74.8,0,.9),
 ('bay welding cylinder','gas_cylinder',54.3,-69.4,0,1,'simready'),
 ('bay tool cart','tool_cart',49.2,-70.9,0,1),
 ('bay welding shield','handheld_welding_shield',49.1,-70.8,15,.9,'simready',.015,'bay tool cart'),
 ('bay crowbar','crowbar',49.3,-70.9,40,.9,'simready',.015,'bay tool cart'),
 ('bay tool rack','rack',47.1,-70.9,90,.9),
 ('bay broom','broom',47.1,-72.9,0,1),
 ('bay spare parts','stackable_parts_bin',52.5,-71.1,-10,1,'simready'),
 ('bay small toolbox','toolbox',53.2,-73.5,0,.9,'street',.015,'bay parts bin'),
 ('bay caught paper','paper_ball',49.7,-72.6,15,1),
 ('bay discarded tin','tin_b',49.3,-72.2,25,.9),
 ('bay used rag','rag',52.6,-72.5,-10,1),
]:prop(*row)
decal('working-floor scuff',51.9,.05,-71.5,[4.1,3.2],[0,-1,0],'weather',.4,1)
decal('bay entry tracked dust',47,.05,-66,[2.3,2.8],[0,-1,0],'sand_sheet',.30)
# Selected cracks and damp corners have growth; the busy centre remains predominantly worn paving.
for x,z in [(22.05,-63),(39.9,-62),(22.1,-71.9),(38.8,-71.9),(21.7,-78),(39.2,-77.2),(45.9,-60.7),(45.9,-76.7),(56.1,-73.8),(56.1,-62.3),(59.8,-80.6),(59.8,-55.4),(18.6,-85.7),(21,-54.7),(29.8,-85.7),(48.7,-85.7),(57.7,-45.3),(31,-45.2),(16.4,-58.6),(16.4,-73.6),
            (26.8,-69.6),(32.2,-69.1),(34,-67.8),(37.9,-67),(45.1,-73)]:
 for i in range(r.randint(1,3)):plant('joint volunteers',r.choice(['weed','grass','creeper']),x+r.uniform(-.1,.1),z+r.uniform(-.15,.15),r.uniform(.45,.75))
for x,z,n in [(39.99,-60.3,[1,0,0]),(22.01,-78,[-1,0,0]),(55.99,-76.3,[1,0,0])]:
 for i in range(5):plant('growth from damp mortar','creeper',x,z+r.uniform(-.2,.2),r.uniform(.7,.95),.2+i*.27,n)
 decal('damp wall trace',x,.9,z,[.7,1.7],[-v for v in n],'weather',.5,3)
# Uneven deposits extend into the working square and the outside lanes as well as wall feet.
for name,a,b,n,holes in [
 ('north court',(22,-61.04),(40,-61.04),(0,-1),(3.1,14.9)),
 ('south court',(22,-71.96),(39,-71.96),(0,1),(3.1,13.9)),
 ('north rear',(22,-53.96),(40,-53.96),(0,1),(9,)),
 ('south rear',(22,-80.04),(39,-80.04),(0,-1),(8.5,)),
 ('workshop',(45.96,-60),(45.96,-77),(-1,0),(6,)),
 ('east boundary',(59.98,-46),(59.98,-85),(-1,0),()),
 ('south boundary',(17,-85.98),(59,-85.98),(0,1),()),
 ('north boundary',(17,-45.02),(59,-45.02),(0,-1),()),
 ('old shared wall',(16.32,-54),(16.32,-80),(1,0),()),
]:
 dx,dz=b[0]-a[0],b[1]-a[1];ln=math.hypot(dx,dz);dx/=ln;dz/=ln;t=.5
 while t<ln-.4:
  if not any(abs(t-v)<1.7 for v in holes) and r.random()<.7:
   d['drifts'].append(dict(name=name,p=[a[0]+t*dx,-.008,a[1]+t*dz],piece=r.choice(['Run_S','Run_M','Run_Low']),yaw=math.degrees(math.atan2(n[0],n[1])),scale=r.uniform(.8,1.2)))
  t+=r.uniform(1.3,2.1)
 for t in [.18*ln,.53*ln,.82*ln]:
  if any(abs(t-v)<1.8 for v in holes):continue
  decal(name+' sand film',a[0]+t*dx+n[0]*.35,.015,a[1]+t*dz+n[1]*.35,[2.7,1.1],[0,-1,0],'sand_sheet',.4)
  decal(name+' contact wear',a[0]+t*dx,.4,a[1]+t*dz,[3.6,.85],[-n[0],0,-n[1]],'wall_skirt',.6)
for x,z,yaw,scale in [(33.4,-68.8,-25,1.2),(26.5,-69.5,60,.9),(38.3,-68.9,-40,1),(44.7,-74,0,1),(58,-80,25,1.3),(19.9,-76,80,.9)]:
 d['drifts'].append(dict(name='wind tongue through used space',piece='Sheet',p=[x,-.008,z],yaw=yaw,scale=scale))
for cluster_id,(cx,cz) in enumerate([(37.9,-68.8),(34.3,-67.5),(26.8,-70),(21.1,-70.8),(44.8,-74.2),(57.2,-71.8),(40,-80),(19.7,-57)]):
 for i in range(4):prop('caught everyday rubbish '+str(cluster_id)+'-'+str(i),r.choice(['paper_a','tin_a','card_flat_a','rag']),cx+r.uniform(-.7,.7),cz+r.uniform(-.6,.6),r.uniform(0,360),r.uniform(.65,1))
 decal('localized scuffs and caught dust',cx,.015,cz,[1.7,1.3],[0,-1,0],'weather',.4,1)
for name,x,y,z,n,mat in [
 ('court swap paper',31,1.6,-61.005,[0,0,1],'swap'),
 ('repair bay public paper',45.995,1.6,-70.5,[1,0,0],'repair'),
 ('north water paper',40.005,1.6,-57.5,[-1,0,0],'water'),
 ('rear deliveries paper',34.75,1.6,-80.005,[0,0,1],'karaveen'),
 ('shared lane swap',16.365,1.6,-64.8,[-1,0,0],'swap'),
 ('boundary repair appeal',59.995,1.6,-69.8,[1,0,0],'repair'),
]:decal(name,x,y,z,[.85,1.2],n,'generated:'+mat,.88)
for x,z,n,mat in [(30.4,-61.003,[0,0,1],'Aquifer maintenance notice'),(45.997,-71.2,[1,0,0],'Karaveen delivery notice'),(34.2,-80.003,[0,0,1],'Warden recruitment paper')]:
 decal('remnant public paper',x,1.45,z,[.4,.55],n,'notice:'+mat,.52)
# Preserve each original imagegen paper's aspect ratio and torn alpha.
for paper in d['decals']:
 if paper['mat'].startswith('generated:'):
  w,h=struct.unpack('>II',(H.parent/'ward_residential_weathering_20261127/posters'/(paper['mat'].split(':')[1]+'.png')).read_bytes()[16:24])
  paper['size'][0]=paper['size'][1]*w/h
(H/'layout.json').write_text(json.dumps(d,indent=2));print({k:len(v) for k,v in d.items()})
