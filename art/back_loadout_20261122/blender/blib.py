"""Back loadout fit (22-23 Nov 2026): shared helpers. Reuses the hero armour helpers (hlib, read only from the main
checkout) and adds what packs need. Blender 5.2 headless through the shared single CPU slot only:
    ~/.local/state/ward-programme/showcase-phase2-20261120/blender.sh <script.py> -- <args>
Blender space: Z up, the hero faces -Y, his left is +X, metres, soles at z = 0 (1.88 m in the file)."""
import sys, json, math
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, '/home/teknetik/code/ao2/art/hero_base_20261120/armour/blender')
import bpy, bmesh
from mathutils import Vector, Matrix
import hlib as H

BL = Path('/home/teknetik/code/ao2-packs/art/back_loadout_20261122')
RODIN = BL / 'rodin'; OUT = BL / 'out'; WORK = BL / 'work'; REND = BL / 'renders'
for d in (OUT, WORK, REND): d.mkdir(parents=True, exist_ok=True)
# the torso pieces as they ship now (art/field_vest_fix_20261122/README.md: both re-done 22 Nov)
CARRIER = Path('/home/teknetik/code/ao2/art/field_vest_fix_20261122/out/TS_WardenCarrier.glb')
VEST = Path('/home/teknetik/code/ao2/art/field_vest_fix_20261122/out/TS_FieldVest.glb')
PACKS = ['field_backpack', 'frame_pack', 'warden_patrol_pack', 'warden_assault_ruck']
BELT = 'webbing_belt'
MODULES = ['belt_holster', 'belt_med_pouch', 'belt_cell_pouch', 'molle_ifak_pouch', 'molle_mag_pouch', 'molle_utility_pouch',
           'pack_rifle_scabbard']


def log(*a): print('BLOAD', *a, flush=True)


def import_src(item, name=None):
    """A Rodin source as one object, transforms applied (glTF Y-up -> Blender Z-up by the importer), centred."""
    return H.import_piece(RODIN / item / 'model.glb', name or item)


def load_armour(arm, path):
    """A skinned armour GLB bound to `arm` (its own armature copy dropped)."""
    objs = H.import_glb(path); got = None
    for o in objs:
        if o.type == 'MESH':
            for m in o.modifiers:
                if m.type == 'ARMATURE': m.object = arm
            mw = o.matrix_world.copy(); o.parent = arm; o.matrix_world = mw; got = o
    for o in objs:
        if o.type == 'ARMATURE': bpy.data.objects.remove(o, do_unlink=True)
    return got


def frozen(o, name):
    """Copy of an (armature-deformed) object frozen in the current pose, world space baked in."""
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    me.transform(o.matrix_world)
    c = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(c); c.hide_render = True
    return c


# ------------------------------------------------------------------------------------------------- fitting targets
TORSO = H.TORSO


def torso_proxy(body):
    """The posed body without the arms (as art/hero_base_20261120/armour/blender/fit_torso.py): the nearest surface
    under an armpit must be the rib cage, not the inside of the upper arm."""
    p = body.copy(); p.data = body.data.copy(); p.name = 'torso_proxy'; bpy.context.collection.objects.link(p)
    names = {g.index: g.name.lower() for g in p.vertex_groups}
    def armw(v):
        return sum(g.weight for g in v.groups if ('arm' in names[g.group] or 'hand' in names[g.group] or
                   names[g.group].startswith(('thumb', 'index', 'middle', 'ring', 'pinky'))) and 'shoulder' not in names[g.group])
    isarm = [armw(v) > 0.5 for v in p.data.vertices]
    bm = bmesh.new(); bm.from_mesh(p.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if sum(isarm[v.index] for v in f.verts) >= 2], context='FACES')
    bm.to_mesh(p.data); bm.free()
    for m in list(p.modifiers): p.modifiers.remove(m)
    p.parent = None; p.matrix_world = body.matrix_world.copy(); p.hide_render = True
    return p


def no_head(tp):
    """The torso proxy without neck and head (art/field_vest_fix_20261122/carrier/refit.py)."""
    q = tp.copy(); q.data = tp.data.copy(); q.name = 'no_head'; bpy.context.collection.objects.link(q)
    ids = {g.index for g in q.vertex_groups if g.name in ('neck', 'Head')}
    high = [sum(g.weight for g in v.groups if g.group in ids) > 0.4 for v in q.data.vertices]
    bm = bmesh.new(); bm.from_mesh(q.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if any(high[v.index] for v in f.verts)], context='FACES')
    bm.to_mesh(q.data); bm.free(); q.hide_render = True; return q


def hull_bvh(objs):
    """One BVH over several meshes (world space): the body proxy plus the armour the pack must clear."""
    from mathutils.bvhtree import BVHTree
    bm = bmesh.new()
    for o in objs:
        t = bmesh.new(); t.from_mesh(o.data); t.transform(o.matrix_world); me = bpy.data.meshes.new('tmp'); t.to_mesh(me); t.free()
        bm.from_mesh(me); bpy.data.meshes.remove(me)
    bm.normal_update(); bvh = BVHTree.FromBMesh(bm); bm.free(); return bvh


def outer_r(bvh, a, d, limit):
    """Distance from a along d to the OUTERMOST crossing of the hull within `limit` (None if no crossing)."""
    o = a.copy(); r = None; tr = 0.0
    for _ in range(12):
        hit = bvh.ray_cast(o, d, limit - tr)
        if hit[0] is None: break
        tr += (hit[0] - o).length; r = tr; o = hit[0] + d * 1e-4; tr += 1e-4
        if tr >= limit: break
    return r


def setup(pose='neutral', with_belt=False):
    """Hero posed; frozen body, its arm-less proxy, the armour hull (proxy without head + carrier + vest [+ belt])."""
    arm, body = H.load_hero(); H.set_pose(arm, body, pose)
    posed = H.posed_copy(body, 'body_posed'); tp = torso_proxy(posed); nh = no_head(tp)
    car = load_armour(arm, CARRIER); vest = load_armour(arm, VEST)
    cf = frozen(car, 'carrier_frozen'); vf = frozen(vest, 'vest_frozen')
    for o in (car, vest): bpy.data.objects.remove(o, do_unlink=True)
    extra = []
    if with_belt and (WORK / 'webbing_belt_fit.obj').exists():
        extra.append(H.import_obj(WORK / 'webbing_belt_fit.obj', 'belt_fit')); extra[-1].hide_render = True
    return dict(arm=arm, body=body, posed=posed, tp=tp, nh=nh, carrier=cf, vest=vf, extra=extra, mats=H.pose_mats(arm))
