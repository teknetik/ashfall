"""Owned static-open derivatives; original sealed gate source/assets stay intact.

Reuse the measured original construction. Swing each leaf/hardware about its
actual hinge before adding the fixed transom/grille/threshold. Store the drop
bar separately in the yard dressing, rather than leaving it across an open gate.
"""
import inspect,json,math,sys
from pathlib import Path
import bpy
from mathutils import Matrix,Vector
H=Path(__file__).resolve().parent;R=H.parents[1]
sys.path.insert(0,str(R/'art/west_gate_arches_20261001'))
import author_gate_arches as G
source=inspect.getsource(G.build_gate)
a=source.index('    # ---- drop bar (both leaves), jamb pockets')
b=source.index('    # ---- transom and head grille',a)
source=source[:a]+'''    # Both leaves are retained in the open position, 96 degrees outwards.
    # Accumulators here contain only leaves and their hardware, in Unity axes.
    for accumulator in [leaves, iron]:
        visited=set()
        for seed in list(accumulator.bm.verts):
            if seed in visited:continue
            component=[];pending=[seed];visited.add(seed)
            while pending:
                vertex=pending.pop();component.append(vertex)
                for edge in vertex.link_edges:
                    other=edge.other_vert(vertex)
                    if other not in visited:visited.add(other);pending.append(other)
            # Hardware can straddle the closed meeting line. Rotate every
            # connected piece rigidly; splitting a face by vertex sign stretches
            # that face across the clear opening even when its vertices are clear.
            s=1 if sum(v.co.z for v in component)>=0 else -1
            pivot=Vector((PIN_X,0,s*LEAF_Z[1]))
            rotation=Matrix.Rotation(math.radians(-96*s),3,'Y')
            for vertex in component:vertex.co=pivot+rotation@(vertex.co-pivot)
'''+source[b:]
env=G.__dict__.copy();exec(compile(source,'open-gate-derivative','exec'),env)
OUT=H/'staged-models';OUT.mkdir(exist_ok=True)
rows=[]
for key in ['A','B']:
    for lod in [0,1,2]:
        for o in list(bpy.data.objects):bpy.data.objects.remove(o,do_unlink=True)
        for mesh in list(bpy.data.meshes):
            if mesh.users==0:bpy.data.meshes.remove(mesh)
        G.wm.reset_materials()
        obs=env['build_gate'](key,lod,bpy.context.scene.collection)
        keep=[o for o in obs if '_Leaves_' in o.name or '_Iron_' in o.name]
        for o in obs:
            if o not in keep:bpy.data.objects.remove(o,do_unlink=True)
        G.wm.export(keep,OUT/('OpenGate'+key+'_LOD'+str(lod)+'.glb'))
        rows.append({'key':key,'lod':lod,'triangles':G.tris(keep[0])+G.tris(keep[1]),'hingeX':G.PIN_X,'hingeZ':G.LEAF_Z[1],'openDegrees':96})
(H/'open-gates-audit.json').write_text(json.dumps(rows,indent=2))
print('RESULT '+json.dumps(rows),flush=True)
