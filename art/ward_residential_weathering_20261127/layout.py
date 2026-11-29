"""Deterministic accumulated weathering around the inhabited south block."""
import json,random,math,struct
from pathlib import Path
H=Path(__file__).resolve().parent;r=random.Random(271128)
d={'drifts':[],'plants':[],'props':[],'decals':[]}
def add(category,**x):d[category].append(x)
def decal(name,p,size,normal,mat,fade=.6,tile=-1):add('decals',name=name,p=p,size=size,normal=normal,mat=mat,fade=fade,tile=tile)
def line(name,start,end,n,doors=(),heavy=False):
 dx,dz=end[0]-start[0],end[1]-start[1];ln=math.hypot(dx,dz);dx/=ln;dz/=ln;t=.35
 while t<ln-.3:
  if any(abs(t-v)<1.55 for v in doors):t+=.65;continue
  if r.random()<(.87 if heavy else .64):
   p=[round(start[0]+dx*t,3),-.008,round(start[1]+dz*t,3)];piece=r.choice(['Run_L','Run_M','Run_M'] if heavy else ['Run_S','Run_M','Run_Low']);scale=r.uniform(.75,1.15)
   add('drifts',name=name,p=p,piece=piece,yaw=math.degrees(math.atan2(n[0],n[1])),scale=scale)
  t+=r.uniform(.85,1.55)
 # Broken feathered ground films: never an even continuous outline.
 for t in [ln*.22,ln*.62,ln*.84]:
  if any(abs(t-v)<1.85 for v in doors):continue
  decal(name+' sand film',[start[0]+dx*t+n[0]*.3,.015,start[1]+dz*t+n[1]*.3],[r.uniform(1.7,2.8),.9],[0,-1,0],'sand_sheet',.42)
 # Uneven dust/splash skirts connect the loose deposits to the masonry.
 for t in [ln*.16,ln*.49,ln*.79]:
  if any(abs(t-v)<1.6 for v in doors):continue
  decal(name+' weathered foot',[start[0]+dx*t,.37,start[1]+dz*t],[min(4.2,ln*.25),.85],[-n[0],0,-n[1]],'wall_skirt',.72)
for args in [
 ('west outside',(-24.05,-54),(-24.05,-80),(-1,0),(5,18),True),
 ('east outside',(6.05,-80),(6.05,-54),(1,0),(6,19),False),
 ('rear',(-24,-80.05),(6,-80.05),(0,-1),(15,),True),
 ('west courtyard',(-15.99,-72),(-15.99,-54),(1,0),(2.5,7,14),False),
 ('east courtyard',(-2.01,-54),(-2.01,-72),(-1,0),(4,12,16),True),
 ('rear courtyard',(-16,-71.99),(-2,-71.99),(0,1),(3,10.5),False),
 ('terrace west',(-29.98,-85),(-29.98,-45),(1,0),(),False),
 ('terrace east',(15.98,-45),(15.98,-85),(-1,0),(),True),
 ('terrace rear',(-29.5,-85.98),(15.5,-85.98),(0,1),(),False),
 ('front west',(-24,-53.99),(-16,-53.99),(0,1),(),False),
 ('front east',(-2,-53.99),(6,-53.99),(0,1),(),False),
 ('west portal apron',(-27.98,-44),(-27.98,-34),(1,0),(),False),
 ('east portal apron',(13.98,-44),(13.98,-34),(-1,0),(),False),
]:line(*args)
# Accumulation in sheltered corners, with open worn paths between pockets.
for x,z,yaw in [(-15.98,-71.98,0),(-2.02,-71.98,270),(-29.95,-85.95,0),(15.95,-85.95,270),(-24.08,-80.08,180),(6.08,-80.08,90)]:
 add('drifts',name='corner accumulation',piece='Corner_L',p=[x,-.008,z],yaw=yaw,scale=r.uniform(1.1,1.4))
for name,p,yaw,scale in [
 ('rear repair crates',[-19,.015,-80.5],0,.65),('east service stock',[6.9,.015,-65.6],-5,.75),
 ('west discard point',[-24.65,.015,-69.4],80,.75),('courtyard refuse',[-2.55,.015,-60.5],10,.85)]:
 prop={'rear repair crates':'crate_wood','east service stock':'drum_steel_blue','west discard point':'bin_galv_rust','courtyard refuse':'bin_galv'}[name]
 add('props',name=name,id=prop,p=p,yaw=yaw,scale=scale,kit='street')
for name,kit,id,p,yaw,scale in [
 ('parts saved for repair','street','crate_wood_deep',[6.9,.015,-67],0,.7),
 ('discarded wheel','street','tyre',[7.05,.015,-68.1],10,.85),
 ('old rim','street','rim_a',[6.8,.015,-68.9],0,.85),
 ('repair tool box','simready','red_metal_toolbox',[6.75,.015,-64.6],25,.85),
 ('barrow awaiting repair','simready','wheelbarrow',[7.05,.015,-62.8],-10,.85),
 ('garden shovel','simready','shovel',[-14.9,.015,-70.6],35,.8),
 ('rear salvage crate','street','crate_long',[-17.8,.015,-80.45],0,.6),
 ('worn fuel tin','street','oil_tin',[-18.25,.015,-80.6],70,.9),
 ('empty jerrycan','street','jerrycan_green',[-24.55,.015,-70.2],20,.8),
 ('west wall broom','street','broom',[-24.4,.015,-68.2],90,.9),
 ('refuse dustpan','street','dustpan',[-3.05,.015,-60.6],60,.8),
 ('discarded carton','street','carton',[-3.25,.015,-60.0],25,.65),
 ('communal cooking pot','street','pot_enamel',[-13.8,.015,-70.65],10,.8),
 ('old churn','street','churn',[-24.6,.015,-77.1],40,.85),
 ('rear salvage skip','street','scrap_skip',[-3.6,.015,-80.75],0,.65),
 ('covered repair stock','street','tarp_stack',[-6.2,.015,-80.6],12,.85),
 ('bagged recovered material','street','sack_tied_b',[-7.5,.015,-80.5],-15,1.0),
 ('west stored shelving','street','rack',[-24.65,.015,-60.5],90,.7),
 ('west spare container','street','tote_blue',[-24.6,.015,-61.5],15,.85),
 ('east bag of scraps','street','sack_tied_a',[6.75,.015,-72],35,1.1),
 ('approach packing case','street','crate_yellow',[13.4,.015,-46.4],-10,.65),
 ('west approach container','street','tote_blue',[-27.3,.015,-46.5],25,.75),
]:add('props',name=name,kit=kit,id=id,p=p,yaw=yaw,scale=scale)
# Hand-sized windblown litter catches against feet, containers and sheltered returns.
for cx,cz in [(-15.6,-70.2),(-2.8,-60.6),(-2.5,-67),(-24.5,-69.7),(6.8,-68),(7,-61),(-19,-80.5),(-7,-80.6),(-29.4,-83.8),(15.3,-81),(-27.4,-45.7),(13.3,-45.9)]:
 for i in range(r.randint(4,7)):
  add('props',name='wind-caught litter',kit='street',id=r.choice(['paper_a','paper_b','paper_c','paper_d','paper_ball','card_flat_a','card_flat_b','tin_a','tin_b','rag']),p=[cx+r.uniform(-.4,.4),.006,cz+r.uniform(-.4,.4)],yaw=r.uniform(0,360),scale=r.uniform(.7,1.15))
 decal('grounded refuse / scuffs',[cx,.015,cz],[1.5,1.2],[0,-1,0],'weather',.4,1)
# Rooted weed tufts in pavement joints and broken wall feet, away from through routes.
for x,z in [(-15.9,-56.5),(-15.9,-59.4),(-15.85,-66.9),(-15.8,-70),(-2.15,-56.7),(-2.15,-59.9),(-2.2,-65.9),(-2.2,-71.5),(-12.1,-71.85),(-6.9,-71.85),(-24.15,-56.7),(-24.16,-62),(-24.15,-74),(6.2,-56.7),(6.2,-60.6),(6.2,-70),(6.15,-77),(-21.2,-80.2),(-12,-80.2),(-3.5,-80.2),(-29.8,-58),(-29.8,-75),(15.75,-60),(15.7,-78),(-26.9,-44.6),(13.25,-45.5)]:
 for i in range(r.randint(1,3)):
  add('plants',name='joint weeds',kind=r.choice(['grass','weed','creeper']),p=[x+r.uniform(-.06,.06),-.02,z+r.uniform(-.16,.16)],normal=[0,1,0],yaw=r.uniform(0,360),scale=r.uniform(.5,.8))
# Creeping succulent growth emerges from mortar cracks; greener in sheltered wet pockets.
for name,x,z,n in [('west damp return',-16.005,-71.4,[1,0,0]),('east damp return',-1.995,-71.4,[-1,0,0]),('east downpipe',6.005,-78.8,[1,0,0]),('west sheltered crack',-24.005,-76.5,[-1,0,0])]:
 for i in range(7):
  add('plants',name=name,kind='creeper',p=[x,.12+i*.27,z+r.uniform(-.35,.35)],normal=n,yaw=r.uniform(-65,65),scale=r.uniform(.75,1.15))
 decal(name+' seep stain',[x,.85,z],[.9,1.8],[-v for v in n],'weather',.58,3)
# Reuse existing lore-compatible public papers, with faded offset layers at human height.
for name,p,n,mat in [
 ('courtyard water notice',[-2.005,1.55,-63.0],[1,0,0],'Aquifer maintenance notice'),
 ('courtyard deliveries',[-11.5,1.5,-71.995],[0,0,-1],'Karaveen delivery notice'),
 ('old courtyard notice',[-11.85,1.35,-71.997],[0,0,-1],'Warden recruitment paper'),
 ('east lane delivery note',[6.005,1.6,-66.7],[-1,0,0],'Karaveen delivery notice'),
 ('west lane maintenance',[-24.005,1.5,-67.2],[1,0,0],'Aquifer maintenance notice'),
 ('west portal notices',[-25.4,1.65,-43.995],[0,0,-1],'Warden recruitment paper'),
 ('east portal notices',[13.1,1.65,-45.005],[0,0,1],'Karaveen delivery notice'),
]:decal(name,p,[.62,.82],n,'notice:'+mat,r.uniform(.65,.85))
decal('faded repair graffiti',[6.01,1.25,-70.5],[1.6,.85],[-1,0,0],'notice:Factory orders graffiti',.33)
# Carl: objects need not hug the walls. Give the open space actual use and let
# windblown deposits cross its edges; retain the central route and child loops.
for name,id,p,yaw,scale in [
 ('communal courtyard table','picnic_table',[-5.6,.015,-64.1],18,.85),
 ('shared repair crate','crate_wood',[-5.8,.015,-66.5],-12,.65),
 ('shared parts container','tote_blue',[-4.7,.015,-66.15],35,.7),
 ('east lane off-wall stock','crate_long',[8,.015,-74.5],-22,.7),
 ('west lane salvaged drum','drum_red',[-25.3,.015,-64.7],15,.8),
 ('rear off-wall bundled stock','tarp_stack',[-12.6,.015,-81.4],-17,.75),
]:add('props',name=name,kit='street',id=id,p=p,yaw=yaw,scale=scale)
for cx,cz in [(-6.5,-62.5),(-7.3,-67.7),(-11.5,-55.9),(8.2,-70.8),(-25.9,-73.3),(-17.6,-81.8)]:
 for i in range(3):
  add('props',name='loose windblown litter',kit='street',id=r.choice(['paper_a','paper_c','paper_ball','card_flat_b','tin_b','rag']),p=[cx+r.uniform(-.65,.65),.006,cz+r.uniform(-.65,.65)],yaw=r.uniform(0,360),scale=r.uniform(.75,1.1))
 decal('open paving scuff',[cx,.015,cz],[2.4,1.7],[0,-1,0],'weather',.38,2)
for x,z in [(-7.4,-60.8),(-5.4,-68.2),(-12,-55.5),(8.2,-71.5),(-25.8,-72.5),(-16.8,-81.7)]:
 add('plants',name='open paving joint growth',kind=r.choice(['grass','weed']),p=[x,-.02,z],normal=[0,1,0],yaw=r.uniform(0,360),scale=r.uniform(.45,.7))
for x,z,yaw in [(-5.8,-69.3,25),(8.15,-77.5,20),(-25.8,-75,110),(-14.5,-81.6,-20),(-27,-48.3,55),(12.7,-48.6,-25)]:
 add('drifts',name='open windblown tongue',piece='Sheet',p=[x,-.008,z],yaw=yaw,scale=1.4)
 decal('open sand fan',[x,.015,z],[3.3,2.1],[0,-1,0],'sand_sheet',.52)
# New imagegen papers retain their original alpha and aspect ratios. Place the
# main prints on solid piers/between openings, with older notices behind them.
for name,p,n,art,h in [
 ('new courtyard swap',[-11.5,1.58,-71.995],[0,0,-1],'swap',1.1),
 ('courtyard water conservation',[-2.005,1.62,-63.2],[1,0,0],'water',1.15),
 ('west courtyard repair advert',[-16.005,1.9,-63.2],[-1,0,0],'repair',1.15),
 ('east approach trade broadside',[13.1,1.65,-43.995],[0,0,-1],'karaveen',1.25),
 ('west approach water notice',[-25.4,1.65,-43.995],[0,0,-1],'water',1.2),
 ('west front community paper',[-20,1.6,-53.995],[0,0,-1],'swap',1.15),
 ('east front repair paper',[2.1,1.6,-53.995],[0,0,-1],'repair',1.15),
 ('east lane repair broadside',[6.005,1.6,-66.9],[-1,0,0],'repair',1.1),
 ('west lane Karaveen paper',[-24.005,1.6,-67.0],[1,0,0],'karaveen',1.15),
]:
 w,pxh=struct.unpack('>II',(H/'posters'/(art+'.png')).read_bytes()[16:24])
 decal(name,p,[h*w/pxh,h],n,'generated:'+art,.94)
(H/'layout.json').write_text(json.dumps(d,indent=1)+'\n');print({k:len(v) for k,v in d.items()})
