"""Conservative source collision grid route search. Native driving remains acceptance."""
import json,math,heapq
from pathlib import Path
BASE=Path(__file__).resolve().parents[2]
j=json.loads((BASE/'unity/evidence/berms_journey/20261130/vehicle-navigation.json').read_text())
nx,nz=j['nx'],j['nz'];h=j['heights'];m=j['headings'];x0,z0,step=j['x0'],j['z0'],j['step']
ds=[(0,1),(1,1),(1,0),(1,-1),(0,-1),(-1,-1),(-1,0),(-1,1)]
def idx(x,z):return z*nx+x
def grid(p):return round((p[0]-x0)/step),round((p[1]-z0)/step)
def world(s):return [x0+s[0]*step,z0+s[1]*step]
def astar(a,b):
 a,b=grid(a),grid(b);pq=[];cost={};prev={}
 for d in range(8):
  if m[idx(*a)]&(1<<(d%4)):cost[(*a,d)]=0;heapq.heappush(pq,(math.dist(a,b)*step,0,(*a,d)))
 while pq:
  _,c,s=heapq.heappop(pq)
  if c!=cost[s]:continue
  x,z,d=s
  if (x,z)==b:
   route=[]
   while s in prev:route.append(s);s=prev[s]
   route.append(s);return list(reversed(route)),c,len(cost)
  for nd in ((d-1)%8,(d+1)%8):
   if m[idx(x,z)]&(1<<(nd%4)):
    t=(x,z,nd);nc=c+2
    if nc<cost.get(t,1e9):cost[t]=nc;prev[t]=s;heapq.heappush(pq,(nc+math.dist((x,z),b)*step,nc,t))
  dx,dz=ds[d]
  for rev in (1,-1):
   xx,zz=x+dx*rev,z+dz*rev
   if not (0<=xx<nx and 0<=zz<nz):continue
   ii=idx(xx,zz);i=idx(x,z);dd=math.hypot(dx,dz)*step
   if not m[ii]&(1<<(d%4)) or abs(h[ii]-h[i])/dd>.21:continue
   t=(xx,zz,d);nc=c+dd*(1 if rev==1 else 1.8)+abs(h[ii]-h[i])*2
   if nc<cost.get(t,1e9):cost[t]=nc;prev[t]=s;heapq.heappush(pq,(nc+math.dist((xx,zz),b)*step,nc,t))
 return None,None,len(cost)
def points(route):
 pts=[]
 for s in route:
  p=world(s)
  if not pts or pts[-1]!=p:pts.append(p)
 return pts
if __name__=='__main__':
 for a in [(-54,0),(-54,4),(-52,0),(-50,54),(-90,48),(-308,66)]:
  r,c,n=astar(a,(-512,-42));print(a,'to Pip:',len(r) if r else None,'cost',c,'visited',n)
  if r:(Path(__file__).parent/('route-grid-'+str(a[0])+'-'+str(a[1])+'.json')).write_text(json.dumps(dict(points=points(r)),indent=2))
