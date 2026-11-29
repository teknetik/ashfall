"""Shared water/laundry use, household stores, scattered wear and original-alpha papers."""
import json,random,math,struct
from pathlib import Path
H=Path(__file__).resolve().parent;r=random.Random(281105)
d={k:[] for k in ['props','drifts','plants','decals']}
def prop(name,id,x,z,yaw=0,scale=1,kit='street',y=.015,support=None):
    row=dict(name=name,id=id,p=[x,y,z],yaw=yaw,scale=scale,kit=kit)
    if support:row['support']=support
    d['props'].append(row)
def plant(name,kind,x,z,scale=.7,y=-.015,normal=[0,1,0]):d['plants'].append(dict(name=name,kind=kind,p=[x,y,z],scale=scale,normal=normal,yaw=r.uniform(0,360)))
def decal(name,x,y,z,size,normal,mat,fade=.65,tile=-1):d['decals'].append(dict(name=name,p=[x,y,z],size=size,normal=normal,mat=mat,fade=fade,tile=tile))
for row in [
 ('communal folding table','picnic_table',78.2,-67.6,0,.8),
 ('folded cloth basket','basket_flat',78.2,-67.6,5,.85,'street',.015,'communal folding table'),
 ('neighbour seat','stool_wood',76.4,-68.2,15,.9),
 ('water queue bench','bench_painted',71.6,-68.8,0,.9),
 ('water churn','churn',69.5,-68.7,0,.85),('cistern pail','bucket_wood',69.8,-67.2,15,.8),
 ('sorting trolley','workbench_trolley',78.2,-76.2,90,.85,'simready'),
 ('wash enamel pot','pot_enamel',78.2,-76.2,0,.85,'street',.015,'sorting trolley'),
 ('shelter basket','basket_lidded',78.3,-71.4,0,.9),
 ('shelter washtub','tub_wood',78.2,-75,0,.8),
 ('wash stool','stool_low',78.3,-72,20,.9),('shelter broom','broom',80.8,-76.5,10,.9),
 ('water repair tools','toolbox',66.1,-68.2,0,.9),
 ('north herbs','pot_clay_planted',64.8,-61.7,0,.9),
 ('north grass pot','pot_clay_planted_grass',80.3,-61.7,10,.9),
 ('north step basket','basket_lidded',68.3,-61.7,0,.8),
 ('south doorway tub','tub_wood',65,-70.4,0,.8),
 ('south planter','planter_short_planted',72.2,-70.5,0,.75),
 ('south watering can','watering_can',73.4,-70.5,20,.85),
 ('south rear stored case','crate_long',70.8,-80.4,0,.65),
 ('south rear tied sack','sack_tied_a',71.8,-80.5,0,.8),
 ('east boundary blue tote','tote_blue',85.3,-68.3,0,.8),
 ('east saved case','crate_wood',85.2,-70,10,.75),
 ('east water cans','jerrycan_green',85.2,-70.8,0,.9),
 ('west refuse bin','bin_galv_rust',60.8,-73.8,0,.8),
 ('west loose carton','carton',61,-75,-15,.75),
 ('north rear domestic case','crate_red',80.2,-53.6,0,.7),
 ('north rear sack','sack_tied_b',78.8,-53.6,0,.8),
 ('south lane saved stock','tarp_stack',78.4,-80,0,.75),
 ('south stock toolbox','red_metal_toolbox',78.4,-80,0,.8,'simready',.015,'south lane saved stock'),
 ('north boundary old drum','drum_steel_blue',69.5,-45.6,0,.8),
 ('north boundary handcart','handcart',74,-46.4,5,.7),
]:prop(*row)
# Material caught by occupied islands rather than evenly lining every wall.
for cluster,(cx,cz) in enumerate([(65.9,-68.4),(70.8,-68.8),(78.5,-68.4),(80.8,-78.2),(85,-70),(60.9,-74.6),(79.2,-80),(69.6,-46.3)]):
    for i in range(4):prop('caught litter '+str(cluster)+'-'+str(i),r.choice(['paper_a','tin_a','card_flat_b','rag']),cx+r.uniform(-.5,.5),cz+r.uniform(-.4,.4),r.uniform(0,360),r.uniform(.6,.9))
    decal('localized use '+str(cluster),cx,.015,cz,[1.5,1.3],[0,-1,0],'weather',.4,1)
for x,z in [(64.1,-62),(80.9,-62),(64.1,-70.8),(73.05,-78.8),(64.1,-79.8),(85.8,-55),(85.8,-72),(85.8,-80),(63,-85.7),(80,-85.7),(69,-45.2),(60.4,-59),(60.4,-78),(67,-69.1),(70.8,-68.5),(78.8,-68.3),(80.8,-76.8)]:
    for i in range(r.randint(1,3)):plant('volunteer joint '+str(x)+' '+str(z)+' '+str(i),r.choice(['weed','grass','creeper']),x+r.uniform(-.08,.08),z+r.uniform(-.1,.1),r.uniform(.45,.72))
for x,z,n in [(73.01,-78.6,[1,0,0]),(80.99,-59,[1,0,0]),(60.34,-70,[1,0,0])]:
    for i in range(4):plant('damp mortar '+str(x)+' '+str(i),'creeper',x,z+r.uniform(-.15,.15),r.uniform(.65,.85),.15+i*.28,n)
    decal('damp trace '+str(x),x,.9,z,[.8,1.7],[-v for v in n],'weather',.45,3)
for name,a,b,n,holes in [
 ('north homes',(64,-61.04),(81,-61.04),(0,-1),(3.1,13.9)),
 ('south homes',(64,-70.96),(73,-70.96),(0,1),(3.1,5.9)),
 ('north rear',(64,-53.96),(81,-53.96),(0,1),(8.5,)),
 ('south rear',(64,-80.04),(73,-80.04),(0,-1),(4.5,)),
 ('east boundary',(85.98,-46),(85.98,-85),(-1,0),()),
 ('north boundary',(60.5,-45.02),(85.5,-45.02),(0,-1),()),
 ('south boundary',(60.5,-85.98),(85.5,-85.98),(0,1),()),
 ('shared boundary',(60.32,-54),(60.32,-80),(1,0),()),
]:
    dx,dz=b[0]-a[0],b[1]-a[1];ln=math.hypot(dx,dz);dx/=ln;dz/=ln;t=.5
    while t<ln-.4:
        if not any(abs(t-v)<1.65 for v in holes) and r.random()<.72:
            d['drifts'].append(dict(name=name+' deposit '+str(round(t,2)),p=[a[0]+t*dx,-.008,a[1]+t*dz],piece=r.choice(['Run_S','Run_M','Run_Low']),yaw=math.degrees(math.atan2(n[0],n[1])),scale=r.uniform(.7,1.05)))
        t+=r.uniform(1.3,2.1)
    for t in [.18*ln,.53*ln,.82*ln]:
        if any(abs(t-v)<1.8 for v in holes):continue
        decal(name+' film '+str(t),a[0]+t*dx+n[0]*.35,.015,a[1]+t*dz+n[1]*.35,[2.5,1],[0,-1,0],'sand_sheet',.35)
        decal(name+' contact '+str(t),a[0]+t*dx,.4,a[1]+t*dz,[3.4,.85],[-n[0],0,-n[1]],'wall_skirt',.55)
for i,(x,z,yaw,scale) in enumerate([(66.1,-68.9,15,.9),(71.2,-68.4,45,.9),(79,-68.6,-25,.9),(78.6,-78.4,10,.9),(84,-79.7,50,1),(61.5,-76.7,70,.8)]):
    d['drifts'].append(dict(name='open space wind tongue '+str(i),piece='Sheet',p=[x,-.008,z],yaw=yaw,scale=scale))
for name,x,y,z,n,mat in [
 ('water rota',72.1,1.6,-61.005,[0,0,1],'water'),
 ('shared swap',60.365,1.6,-67.2,[-1,0,0],'swap'),
 ('repair appeal',85.995,1.6,-64,[1,0,0],'repair'),
 ('south deliveries',72.2,1.6,-80.005,[0,0,1],'karaveen'),
 ('laundry water notice',65.1,1.6,-70.995,[0,0,-1],'water'),
]:decal(name,x,y,z,[.8,1.15],n,'generated:'+mat,.86)
decal('old aquifer paper',71.5,1.45,-61.003,[.4,.55],[0,0,1],'notice:Aquifer maintenance notice',.5)
decal('old delivery remnant',85.997,1.4,-64.65,[.4,.55],[1,0,0],'notice:Karaveen delivery notice',.5)
for paper in d['decals']:
    if paper['mat'].startswith('generated:'):
        w,h=struct.unpack('>II',(H.parent/'ward_residential_weathering_20261127/posters'/(paper['mat'].split(':')[1]+'.png')).read_bytes()[16:24]);paper['size'][0]=paper['size'][1]*w/h
assert len({p['name'] for p in d['props']})==len(d['props'])
(H/'layout.json').write_text(json.dumps(d,indent=2));print({k:len(v) for k,v in d.items()})
