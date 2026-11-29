"""Hand-placed food and growing clusters; all coordinates in saved Unity world metres."""
import json,random,math
from pathlib import Path
H=Path(__file__).resolve().parent;r=random.Random(281128)
d={'stalls':[{'name':'COURT KITCHEN','subtitle':'SOUP / BEANS / FLATBREAD','p':[-5,0,-69.7],'yaw':0,'scale':.9,'sign':'kitchen'}, {'name':'EAST LANE GREENS','subtitle':'HERBS / TEA / FRESH LEAVES','p':[7.65,0,-58.5],'yaw':90,'scale':.9,'sign':'greens'}, {'name':'GROWERS TABLE','subtitle':'TOMATOES / ONIONS / BEANS','p':[25,0,-69.7],'yaw':0,'scale':.9,'sign':'growers'}],'props':[],'climbers':[],'patches':[]}
def prop(name,kit,id,x,z,y=0,scale=1,yaw=0):d['props'].append(dict(name=name,kit=kit,id=id,p=[x,y,z],scale=scale,yaw=yaw))
# Dense, deliberately grouped edible planting at sheltered thresholds and communal working corners.
for x,z in [(-14.8,-55.3),(-13.7,-55.1),(-3.1,-55.2),(-3.15,-56.2),(-15.25,-69.6),(-14.9,-70.6),(16.6,-57.8),(6.9,-55.4),(7.4,-54.9),(7.0,-62),(7.0,-63),(-24.65,-55.1),(-24.8,-56.2),(-24.7,-73.2),(-24.7,-74.2),(23.3,-62),(24.3,-61.8),(38.6,-62),(39,-62.8),(30.5,-71.4),(31.5,-71.4),(34.7,-71.4),(21.4,-63),(21.5,-64),(45.3,-62),(45.2,-63.2),(57.1,-61),(57.1,-62.1),(65.3,-62.1),(81.4,-67),(92,-69.7),(107.5,-70.7)]:
 prop('edible threshold planting','hydro',r.choice(['pot_basil','pot_mint','pot_chard']),x,z,scale=r.uniform(.95,1.3),yaw=r.uniform(0,360))
# Leafy planted containers broaden the green silhouettes beyond the small edible pots.
for x,z,yaw,s in [(-14.5,-54.85,0,1.2),(-3.1,-54.8,0,1.1),(-14.9,-71.1,0,1.1),(13.8,-57.6,90,1.1),(7.1,-55.6,90,1.15),(7.1,-61.7,90,1.15),(-24.7,-55.7,90,1.2),(-24.8,-73.7,90,1.15),(24,-61.7,0,1.2),(38.9,-61.7,0,1.2),(31,-71.4,0,1.2),(34,-71.4,0,1.1),(45.3,-62.7,90,1.2),(57.2,-61.5,90,1.2),(65.5,-61.8,0,1.1),(93,-70,0,1.1)]:
 prop('reclaimed planted trough','street','planter_short_planted',x,z,scale=s,yaw=yaw)
# Raised herb shelves: freestanding timber is authored in Unity; pots sit on measured shelf tops.
for x,z,yaw in [(-15.6,-56.3,90),(15.2,-57.6,0),(6.5,-57,90),(32.6,-71.5,0),(39.6,-59,90)]:
 for tier in range(2):
  for k in [-1,0,1]:
   a=math.radians(yaw);dx=k*.43*math.cos(a);dz=-k*.43*math.sin(a)
   prop('shelf herbs','hydro',['pot_mint','pot_basil','pot_chard'][(tier+k)%3],x+dx,z+dz,y=.6125+tier*.68,scale=.8,yaw=r.uniform(0,360))
# Stock and meals occupy counter tops, not the pedestrian lane.
for stall in d['stalls']:
 x,_,z=stall['p'];a=math.radians(stall['yaw']);s=stall['scale']
 def local(lx,lz,y):return x+s*(lx*math.cos(a)+lz*math.sin(a)),z+s*(-lx*math.sin(a)+lz*math.cos(a)),s*y
 for k,id in enumerate(['basket_tomato','basket_beans','basket_herbs']):
  px,pz,py=local(-1.1+k*1.05,.81,1.1);prop('food counter '+id,'hydro',id,px,pz,py,scale=1.15,yaw=stall['yaw'])
 for k,id in enumerate(['crate_onion','crate_lettuce','crate_tomato']):
  px,pz,py=local(-1.1+k*1.05,-.91,1.275);prop('shelved harvest '+id,'hydro',id,px,pz,py,scale=1.02,yaw=stall['yaw'])
 for lx,lz,id in [(-1.1,-.9,'sack_tied_a'),(0,-.9,'basket_lidded'),(1.1,-.9,'bucket_wood')]:
  px,pz,py=local(lx,lz,0);prop('stall provision '+id,'street',id,px,pz,scale=.8,yaw=stall['yaw'])
 px,pz,py=local(.55,.58,1.1);prop('kitchen stock pot','street','pot_enamel',px,pz,py,scale=.8)
# Climbing succulent/leaf layers trail from planters and trellises, with uneven branching rather than wallpaper.
for x,z,n,height in [(-15.99,-55.5,[1,0,0],4.9),(-2.01,-63.4,[-1,0,0],4.7),(6.01,-56.7,[1,0,0],4.3),(-24.01,-73.7,[-1,0,0],4.8),(31,-71.99,[0,0,1],4.8),(39.99,-59,[1,0,0],4.6),(23,-61.01,[0,0,-1],3.8)]:
 for i in range(14):
  y=.25+i*height/14;t=.19*math.sin(i*.8)
  d['climbers'].append(dict(p=[x+(t if n[2] else .025*n[0]),y,z+(t if n[0] else .025*n[2])],normal=n,scale=r.uniform(.85,1.25),yaw=r.uniform(-50,50)))
# Hand-repaired facade areas below and between windows; no doors are covered.
for x,z,y,w,h,yaw in [(6.09,-64.8,2.7,1.4,1.0,90),(6.09,-72.2,4.2,1.25,1.6,90),(-24.09,-68,3.3,1.1,1.5,90),(-15.9,-69.7,2.4,1.1,.8,90),(-2.1,-63.3,3,1.1,1,90),(28,-71.91,3.2,1.6,1.0,0),(33,-71.91,5.8,1.2,1.6,0),(25,-61.09,3.2,1.5,.9,0),(39.91,-58,3.3,1.25,1.2,90)]:
 d['patches'].append(dict(p=[x,y,z],w=w,h=h,yaw=yaw))
(H/'layout.json').write_text(json.dumps(d,indent=2))
print({k:len(v) for k,v in d.items()})
