"""Build and export the burn zone environment GLBs.

  blender.sh build.py [-- key ...]     key = a file stem, 'structures', 'scatter', 'moving', 'salvage' or 'pieces'
Writes Art/BurnZones/{Structures,Moving,Salvage,Pieces}/*.glb, environment/built.json (counts) and anchors.json.
"""
import sys, json, time, gc, traceback
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

import bpy
from bz_kit import *
import bz_cinder, bz_bloom, bz_props, bz_scatter

STRUCT = dict(cinderline=bz_cinder.STRUCTURES, bloomworks=bz_bloom.STRUCTURES)
want = set(sys.argv[sys.argv.index('--') + 1:]) if '--' in sys.argv else set()
rec_f, anc_f = HERE / 'built.json', HERE / 'anchors.json'
REC = json.loads(rec_f.read_text()) if want and rec_f.exists() else {}   # a full build starts clean
ANC = json.loads(anc_f.read_text()) if want and anc_f.exists() else {}


def wanted(stem, group):
    return not want or stem in want or group in want


def fresh():
    for coll in (bpy.data.objects, bpy.data.meshes, bpy.data.materials):
        for d in list(coll):
            coll.remove(d)


def tris(me):
    me.calc_loop_triangles()
    return len(me.loop_triangles)


def reduce(ob, limit):
    n = tris(ob.data)
    if n <= limit or limit < 4:
        return
    m = ob.modifiers.new('d', 'DECIMATE')
    m.ratio = limit / n
    m.use_collapse_triangulate = True
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    new = bpy.data.meshes.new_from_object(ev)
    old = ob.data
    ob.modifiers.clear()
    ob.data = new
    bpy.data.meshes.remove(old)


def export(folder, stem, extra):
    d = ART / folder
    d.mkdir(parents=True, exist_ok=True)
    path = d / f'{stem}.glb'
    bpy.ops.export_scene.gltf(filepath=str(path), export_format='GLB', export_yup=True, export_image_format='NONE',
                              export_materials='EXPORT', export_animations=False, export_tangents=False, export_normals=True,
                              export_texcoords=True, export_cameras=False, export_lights=False, export_extras=False,
                              export_skins=False, export_morph=False)
    info = dict(extra, tris={o.name: tris(o.data) for o in bpy.data.objects if o.data},
                materials={o.name: len(o.data.materials) for o in bpy.data.objects if o.data}, bytes=path.stat().st_size)
    REC[f'{folder}/{stem}'] = info
    print('BUILT', f'{folder}/{stem}', json.dumps(info['tris']), 'slots', max(info['materials'].values()), flush=True)


def vec(v):
    return [round(v.x, 3), round(v.y, 3), round(v.z, 3)]


def empty(name, p):
    ob = bpy.data.objects.new(name, None)
    ob.location = (-p.x, -p.z, p.y)
    bpy.context.collection.objects.link(ob)


def body_collider(node, B):
    """A box round the solid part of a node; low mounds stay walkable, the pole of the loom gets just the pole."""
    if node in ('c_crust', 'b_crust_a', 'b_residue', 'c_slag', 'b_slag'):
        return None
    C = Part('COL_Body', col=True)
    if node == 'c_wire':
        C.box((.18, 1.1, .94), (.17, 2.6, .17), None)
        return C
    g = min(v.y for v in B.v)
    use = [v for v in B.v if g + .08 < v.y < g + 1.7]
    lo = V([min(v[i] for v in use) for i in range(3)])
    hi = V([max(v[i] for v in use) for i in range(3)])
    c, s = (lo + hi) / 2, hi - lo
    limit = .62 if node == 'b_core' else 1.3     # the core sits at the end of its route
    C.box((c.x, (g + hi.y) / 2, c.z), (min(limit, s.x * .72), max(.2, hi.y - g), min(limit, s.z * .72)), None)
    return C


def note(stem, ctx):
    for k, v in ctx.anchors.items():
        ANC.setdefault(stem, {})[k] = [vec(q) for q in v] if isinstance(v, list) else vec(v)


def lods(folder, stem, z, at, base, fn):
    fresh()
    t0 = time.time()
    n0 = 0
    for lod in range(3):
        ctx = Ctx(z, at, base)
        p = Part(f'LOD{lod}', lod, seed=stem)
        C = Part('COL_Solids', col=True, seed=stem) if lod == 0 else None
        fn(p, C, ctx)
        if fn is bz_scatter.scatter:
            slots, keep = (11, 7, 4)[lod], (('Sand', 'Ash', 'Ember', 'Crystal', 'BloomCrust', 'BloomGlass'), ('Sand', 'Ash'), ('Sand', 'Ash'))[lod]
        else:
            slots, keep = (10, 6, 4)[lod], (('HotMetal', 'Ember', 'Crystal', 'Sheet'), ('HotMetal',), ('HotMetal',))[lod]
        p.consolidate(slots, keep)
        p.seams(key=stem)
        ob = p.to_object()
        n = tris(ob.data)
        if lod == 0:
            n0 = n
            note(stem, ctx)
            for k in ('FlareTip',):
                if k in ctx.anchors:
                    empty(k, ctx.anchors[k])
            if C.f:
                C.to_object()
        else:
            reduce(ob, int(n0 * (.30, .06)[lod - 1]))
        del p
    export(folder, stem, dict(seconds=round(time.time() - t0, 1), at=at, ground=base))
    gc.collect()


class FlatCtx(Ctx):
    """A node up on a deck: the floor is the origin plane."""

    def g(self, x, z):
        return 0.0


for zid, z in ZONES.items():
    for key, box in z['structures'].items():
        stem = f'{zid}_{key}'
        if wanted(stem, 'structures'):
            lods('Structures', stem, z, box['at'], box['ground'], STRUCT[zid][key])
    stem = f'{zid}_scatter'
    if wanted(stem, 'scatter'):
        lods('Structures', stem, z, [0, 0], z['ground'], bz_scatter.scatter)
    for hz in z['hazards']:
        if hz['kind'] not in ('span', 'overhead') or not wanted(hz['id'], 'moving'):
            continue
        fresh()
        ctx = Ctx(z, hz['at'], hz['ground'] + hz['y'])
        for name, part in (bz_props.span if hz['kind'] == 'span' else bz_props.overhead)(ctx, hz).items():
            part.consolidate(5, ('Concrete', 'Rubble', 'SteelHeat'))
            part.seams(key=hz['id'] + name)
            part.to_object(name)
        export('Moving', hz['id'], dict(at=hz['at'], ground=hz['ground'], y=hz['y']))
    for s in z['salvage']:
        if not wanted(s['id'], 'salvage'):
            continue
        fresh()
        ctx = (FlatCtx if s['y'] else Ctx)(z, s['at'], s['ground'] + s['y'])
        B, W, S = [Part(n, seed=s['id'] + n) for n in ('Body', 'Work', 'Spent')]
        pivot = V(bz_props.SALVAGE[s['id']](ctx, B, W, S))
        bz_props.dress(B, s['id'], 0)       # arm's-length detail on whatever was modelled
        bz_props.dress(W, s['id'], 1)
        if s['y']:      # up on the islands the only way in is from the span, to the west: turn the fronts to it
            turn = lambda q: V((q.z, q.y, -q.x))
            for part in (B, W, S):
                part.v = [turn(q) for q in part.v]
            pivot = turn(pivot)
        for part, n in ((B, 7), (W, 5), (S, 4)):
            part.consolidate(n, ('Copper', 'Crystal', 'SteelPaint', 'Worn') if part is W else ('Crystal', 'Ember', 'Worn'))
            part.seams(key=s['id'] + part.name)
        C = body_collider(s['id'], B)
        if C:
            C.to_object()
        B.to_object()
        W.to_object(origin=pivot)
        S.to_object()
        export('Salvage', s['id'], dict(at=s['at'], ground=s['ground'], y=s['y'], pivot=vec(V(pivot))))

for item, fn in bz_props.PIECES.items():
    if not wanted(item, 'pieces'):
        continue
    fresh()
    p = Part('Piece', seed=item)
    fn(p, V((0, 0, 0)), frame())
    lo = V([min(v[i] for v in p.v) for i in range(3)])
    hi = V([max(v[i] for v in p.v) for i in range(3)])
    mid = (lo + hi) / 2
    p.v = [v - mid for v in p.v]
    p.consolidate(4, ('Copper', 'Crystal', 'SteelPaint', 'BloomGlass', 'Slag'))
    p.to_object()
    export('Pieces', item, dict(size=vec(hi - lo)))

rec_f.write_text(json.dumps(REC, indent=1, sort_keys=True))
anc_f.write_text(json.dumps(ANC, indent=1, sort_keys=True))
print('BUILD DONE')
