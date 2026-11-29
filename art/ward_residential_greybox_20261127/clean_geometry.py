"""Remove coincident faces and loose construction vertices, preserving loop UVs."""
import bmesh

def clean(obj):
    bm=bmesh.new();bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.00007)
    seen={};remove=[]
    for f in bm.faces:
        key=tuple(sorted(tuple(round(c,5) for c in v.co) for v in f.verts))
        if key in seen or f.calc_area()<1e-12:remove.append(f)
        else:seen[key]=f
    if remove:bmesh.ops.delete(bm,geom=remove,context='FACES_ONLY')
    loose=[v for v in bm.verts if not v.link_faces]
    if loose:bmesh.ops.delete(bm,geom=loose,context='VERTS')
    bm.to_mesh(obj.data);obj.data.update();bm.free()
    return {'duplicate_faces_removed':len(remove),'loose_vertices_removed':len(loose)}
