"""Supported Growers terrace and open core/Freight links; owned source only."""
import json,random,sys
from pathlib import Path
import bpy
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H));import author_growers as G
def make(lod):
    col,stone,frame,surface=G.start('GrowersGround',lod)
    # The southwest notch retains the existing collapsed-wall rubble.
    G.box(surface,(-44,-2.4,49.2),(24,.016,72),'VH_Sand',0)
    G.box(surface,(-41.5,-2.4,48),(24,.016,49.2),'VH_Sand',0)
    # T-junctions meet without coplanar overlap. Existing steel/conduit above
    # the core opening is preserved by the separate scoped Unity operation.
    G.box(surface,(20,-2.4,44),(24,.030,72),'VH_PodiumSlab',0)
    G.box(surface,(-44,.016,52),(20,.030,56),'VH_PodiumSlab',0)
    G.box(surface,(24,-2.4,52),(58,.030,56),'VH_PodiumSlab',0)
    # Small reclaimed slab islands at the two nursery approaches.
    for x in [-37,-26]:
        for i in range(3):G.box(stone,(x-.75,.016,50.8+i*.38),(x+.75,.035,51.15+i*.38),'VH_AshlarRough',.006)
    # Low outside remnants show the retained terrace; internal streets stay open.
    for x0,x1 in [(-43.8,-40.5),(-34,-29),(-18,-14),(0,4),(17,19.7)]:
        G.box(stone,(x0,0,71.8),(x1,.42,72.02),'VH_AshlarRough',.008)
    return G.finish('GrowersGround',lod,col,[stone,frame,surface])
def main():
    if any(c.name.startswith('GrowersDraft_GrowersGround') for c in bpy.data.collections):raise RuntimeError('Growers ground already exists; review before replacing owned collection')
    (H/'staged-models').mkdir(exist_ok=True)
    rows=[make(lod) for lod in [0,1]]
    cols={c for c in bpy.data.collections if c.name.startswith('GrowersDraft_GrowersGround')};bpy.data.libraries.write(str(H/'growers-ground-source.blend'),cols)
    (H/'ground-model-audit.json').write_text(json.dumps(rows,indent=2));print('RESULT '+json.dumps(rows),flush=True)
if __name__=='__main__':main()
