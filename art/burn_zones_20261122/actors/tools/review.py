"""Cycles reviews of the shipped files (CPU, 16 samples): blender.sh review.py -- JOB [...]
Jobs: line | hound | gun | blade | strips:NAME  (writes review/*.png)"""
import bpy, sys
import numpy as np
from pathlib import Path
from mathutils import Vector
H = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(H / 'tools'))
import studio
from runtime import Shipped, CLIPS, OUT

REV = H / 'review'
OSSA = sorted((H.parents[1] / 'npc_rebuild_20261122/build/out/ossa').glob('*.glb'))
cache, mats = {}, {}


def mat(name):
    if name in mats:
        return mats[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.use_backface_culling = True
    n, l = m.node_tree.nodes, m.node_tree.links
    b = next(x for x in n if x.type == 'BSDF_PRINCIPLED')

    def tex(kind, data):
        p = OUT / f'Textures/{name}_{kind}.png'
        if not p.exists():
            return None
        t = n.new('ShaderNodeTexImage')
        t.image = bpy.data.images.load(str(p), check_existing=True)
        t.image.colorspace_settings.name = 'Non-Color' if data else 'sRGB'
        if kind == 'Mask':
            t.image.alpha_mode = 'CHANNEL_PACKED'
        return t
    l.new(tex('BaseMap', False).outputs[0], b.inputs['Base Color'])
    nm = n.new('ShaderNodeNormalMap'); nm.uv_map = 'UVMap'
    l.new(tex('Normal', True).outputs[0], nm.inputs['Color'])
    l.new(nm.outputs[0], b.inputs['Normal'])
    k = tex('Mask', True)
    sep = n.new('ShaderNodeSeparateColor'); l.new(k.outputs[0], sep.inputs[0]); l.new(sep.outputs[0], b.inputs['Metallic'])
    inv = n.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1
    l.new(k.outputs[1], inv.inputs[1]); l.new(inv.outputs[0], b.inputs['Roughness'])
    e = tex('Emission', False)
    if e:
        l.new(e.outputs[0], b.inputs['Emission Color'])
        b.inputs['Emission Strength'].default_value = .35
    mats[name] = m
    return m


def put(name, clip='idle', u=0., at=(0, 0), yaw=0., lod=0, frame=None):
    s = cache.get(name) or cache.setdefault(name, Shipped(name))
    key = name, clip
    if key not in cache:
        cache[key] = s.clip(clip)
    _, q, t, fps = cache[key]
    f = int(round(u * (len(q) - 1))) if frame is None else frame
    made = []
    a = np.radians(yaw)
    Rz = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
    for P, N, d in s.posed(q[f], t[f], lod):
        P = (P[:, [0, 2, 1]] * [1, -1, 1]) @ Rz.T + [at[0], at[1], 0]
        N = (N[:, [0, 2, 1]] * [1, -1, 1]) @ Rz.T
        me = bpy.data.meshes.new(d['node'])
        me.from_pydata(P.tolist(), [], d['I'].tolist())
        me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
        uv = d['UV'][d['I'].ravel()].copy(); uv[:, 1] = 1 - uv[:, 1]
        me.uv_layers.new(name='UVMap').data.foreach_set('uv', uv.astype(np.float32).ravel())
        me.normals_split_custom_set_from_vertices(N.tolist())
        me.materials.append(mat(d['tex']))
        o = bpy.data.objects.new(d['node'], me)
        bpy.context.collection.objects.link(o)
        made.append(o)
    return made


def clear(objs):
    for o in objs:
        me = o.data
        bpy.data.objects.remove(o)
        bpy.data.meshes.remove(me)


def ossa(at):
    if not OSSA:
        return
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(OSSA[0]))
    for o in set(bpy.data.objects) - before:
        if o.name.startswith(('char1_lod1', 'Icosphere')):
            o.hide_render = True
        if not o.parent:
            o.location.x += at[0]; o.location.y += at[1]


def turn(name, size):
    objs = [o for i, yaw in enumerate((0, 90, 180, 270)) for o in put(name, at=((i - 1.5) * size, 0), yaw=yaw)]
    return objs


def job(which):
    studio.reset()
    cache_clear = [k for k in mats]
    for k in cache_clear:
        mats.pop(k)
    if which == 'line':
        studio.studio(marker=(-2.25, .2), cards=(2.2, .2))
        put('ScavengerGun', at=(-1.5, 0), yaw=8); put('ScavengerBlade', at=(-.5, .05))
        put('CinderHound', at=(.5, -.2), yaw=24)
        ossa((1.5, .1))
        studio.look((0, -5.2, 1.65), (0, 0, .85), 40)
        studio.shot(REV / 'lineup.png', 1280, 720)
        studio.look((.4, -3.05, 1.65), (-.2, 0, .7), 32)
        studio.shot(REV / 'lineup_3m.png', 1280, 720)
        return
    if which.startswith('strips:'):
        name = which[7:]
        studio.studio(marker=None, cards=None)
        studio.box('white', (-5.9, .5, .1), (.2, .02, .2), studio.material('w', (.9, .9, .9)))
        studio.box('grey', (5.9, .5, .1), (.2, .02, .2), studio.material('g', (.18, .18, .18)))
        dog = name == 'CinderHound'
        for c in CLIPS[name]:
            step = 1.75 if dog else 1.5
            n = 7 if dog else 8
            objs = [o for i in range(n) for o in put(name, c, i / (n - 1), at=((i - (n - 1) / 2) * step, 0), yaw=-90 if dog else -62, lod=1)]
            studio.look((0, -14, 1.0 if dog else 1.65), (0, 0, .5 if dog else .9), ortho=n * step + .4)
            studio.shot(REV / f'strip_{name}_{c}.png', 1280, 190 if dog else 290)
            clear(objs)
        return
    name = dict(hound='CinderHound', gun='ScavengerGun', blade='ScavengerBlade')[which]
    dog = which == 'hound'
    studio.studio(marker=(-3.3 if dog else -2.4, .3), cards=(3.2 if dog else 2.3, .3))
    objs = turn(name, 1.55 if dog else 1.1)
    studio.look((0, -7.5, 1.65), (0, 0, .6 if dog else .85), ortho=6.9 if dog else 5.0)
    studio.shot(REV / f'{name}_turnaround.png', 1280, 480 if dog else 620)
    clear(objs)
    for o in list(bpy.data.objects):
        if o.name.startswith(('marker', 'white', 'grey')):
            o.location.x *= .33
            o.location.y += .9
    if dog:
        o = put(name, 'attack', .3, yaw=14)
        studio.look((.1, -2.0, .85), (0, -.35, .45), 55); studio.shot(REV / f'{name}_snarl.png', 900, 700)
        studio.look((.0, -12, 1.65), (0, 0, .4), 120); studio.shot(REV / f'{name}_12m.png', 900, 600)
        clear(o)
        o = put(name, 'idle', 0, yaw=0)
        studio.look((.42, -1.6, .78), (0, -.55, .58), 85); studio.shot(REV / f'{name}_face.png', 800, 800)
        clear(o)
        o = put(name, 'run', .02, yaw=50)
        studio.look((0, -3.0, 1.65), (0, 0, .4), 45); studio.shot(REV / f'{name}_3m.png', 900, 600)
        return
    gun = which == 'gun'
    o = put(name, 'idle', 0)
    studio.look((.3, -1.25, 1.66), (0, -.1, 1.52 if gun else 1.45), 75); studio.shot(REV / f'{name}_face.png', 700, 700)
    clear(o)
    o = put(name, 'aim' if gun else 'idle', 0)
    t = (-.1, -.3, 1.36) if gun else (-.12, -.3, .92)
    studio.look((-1.3, -1.0, t[2] + .12), t, 55); studio.shot(REV / f'{name}_grip_r.png', 700, 700)
    studio.look((1.15, -1.05, t[2] - .12), t, 55); studio.shot(REV / f'{name}_grip_l.png', 700, 700)
    studio.look((.7, -3.0, 1.65), (0, -.15, .98), 48); studio.shot(REV / f'{name}_3m.png', 700, 800)


for a in sys.argv[sys.argv.index('--') + 1:]:
    cache.clear()
    job(a)
    print('REVIEW OK', a, flush=True)
