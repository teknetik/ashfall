"""Original broken north-wall remnants and supported shared district apron.

Owner executes through serial capped Blender MCP. The existing collapse west
of X-42.3 and all core conduit/pylons/homes/dock are left alone.
"""
import json,random,sys
from pathlib import Path
import bpy
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H))
import author_growers as G

def make(lod):
    name='NorthSharedApron';col,stone,frame,surface=G.start(name,lod)
    G.box(surface,(-41.5,-2.4,44.7),(20,.016,48),'VH_Sand',0)
    rng=random.Random('old-north-broken-wall')
    spans=[(-40.8,-37.4,.7),(-34,-30.1,1.4),(-24.2,-21.1,.8),
           (-12.2,-9.1,.5),(-4.2,-1.0,1.1),(5.1,8.0,.7),(13.1,16.4,1.4)]
    for index,(x0,x1,height) in enumerate(spans):
        y=.005;course=0
        while y<height-.05:
            top=min(y+.34,height);x=x0+(.28 if course%2 else 0)
            while x<x1-.12:
                end=min(x+rng.uniform(.65,1.08),x1)
                cap=top-(rng.uniform(.04,.20) if top>=height-.05 else 0)
                if cap>y+.04:
                    G.box(stone,(x+.008,y,44.24+rng.uniform(-.035,.035)),
                          (end-.008,cap,44.76+rng.uniform(-.035,.035)),
                          'VH_AshlarRough',.012 if lod==0 else .006)
                x=end
            y+=.35;course+=1
        # Fallen pieces stay close to remnants, clear of the shared Z47.4 lane.
        for k in range(2):
            x=x0+rng.uniform(.2,x1-x0-.4);z=45.0+rng.uniform(-.1,.2)
            G.box(stone,(x,0,z),(x+.34,rng.uniform(.12,.24),z+.27),'VH_AshlarRough',.018)
        if index%2==0:
            frame.tube([(x1-.08,.05,44.49),(x1-.04,min(1.2,height+.25),44.52)],.018,'VH_Steel',6)
    return G.finish(name,lod,col,[stone,frame,surface])

def main():
    if any(c.name.startswith('GrowersDraft_NorthSharedApron') for c in bpy.data.collections):
        raise RuntimeError('North transition already authored; review owned collection first')
    rows=[make(lod) for lod in [0,1]]
    cols={c for c in bpy.data.collections if c.name.startswith('GrowersDraft_NorthSharedApron')}
    bpy.data.libraries.write(str(H/'north-transition-source.blend'),cols)
    (H/'north-transition-audit.json').write_text(json.dumps(rows,indent=2))
    print('RESULT '+json.dumps(rows),flush=True)

if __name__=='__main__':main()
