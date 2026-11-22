"""Weather clean SimReady props for Ward: new atlas, baked colour/ORM/normal, runtime LODs.

  blender.sh weather_props.py -- [ids...]                all picks, or the ids given
  blender.sh weather_props.py -- --test FILE.glb PRESET TRIS NAME     any GLB, into test/

Input  ../simready_assets_20261122/assets/<id>/<id>_LOD0.glb (the branch's layout).
Output build/<id>/<id>.glb (LOD0-2, one material) and a before/after render.
"""
import bpy, os, sys, math
from mathutils import Vector

H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
from picks import PICKS, REPAINT
#          sun fade, grime, edge wear, rust, sand   edge colour (linear)
PRESET = {'paint':    (.35, .75, .85, .55, .75, (.20, .18, .16)),
          'steel':    (.10, .70, .55, .70, .70, (.28, .26, .24)),
          'plastic':  (.45, .70, .30, .00, .75, (.22, .20, .17)),
          'wood':     (.40, .65, .50, .00, .70, (.25, .19, .13)),
          'concrete': (.40, 1.0, 1.0, .15, .90, (.30, .25, .19))}

def node(t, kind, props=None, inputs=None):
    n = t.nodes.new('ShaderNode' + kind)
    for k, v in (props or {}).items(): setattr(n, k, v)
    for k, v in (inputs or {}).items(): put(t, n.inputs[k], v)
    return n

def put(t, sock, v):
    if isinstance(v, bpy.types.NodeSocket): t.links.new(v, sock)
    else: sock.default_value = v

def weather(mat, preset, height, repaint=()):
    """Returns (colour, orm, output, original surface socket) for one source material."""
    fade, grime, wear, rust, sand, edge = PRESET[preset]
    mat.use_nodes = True; t = mat.node_tree
    p = next((n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'), None) or node(t, 'BsdfPrincipled')
    out = next((n for n in t.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output), None) or node(t, 'OutputMaterial')
    def src(name):
        s = p.inputs[name]
        if s.is_linked: return s.links[0].from_socket
        return tuple(s.default_value) if name == 'Base Color' else s.default_value
    def m(op, a, b=0.0): return node(t, 'Math', {'operation': op, 'use_clamp': True}, {0: a, 1: b}).outputs[0]
    def rng(x, lo, hi): return node(t, 'MapRange', None, {'Value': x, 'From Min': lo, 'From Max': hi}).outputs[0]
    def mix(f, a, b): return node(t, 'Mix', {'data_type': 'RGBA'}, {0: f, 6: a, 7: b}).outputs[2]
    co = node(t, 'NewGeometry')
    pos = co.outputs['Position']
    def noise(scale, detail=6.0): return node(t, 'TexNoise', None, {'Vector': pos, 'Scale': scale, 'Detail': detail}).outputs[0]
    up = node(t, 'SeparateXYZ', None, {'Vector': co.outputs['Normal']}).outputs[2]
    z = node(t, 'SeparateXYZ', None, {'Vector': pos}).outputs[2]
    k = 1 / max(.25, min(height, 1.5))
    big, mid, fine = noise(2.5 * k), noise(9 * k), noise(45 * k)
    ao = node(t, 'AmbientOcclusion', {'samples': 8}, {'Distance': min(.12, height * .15)}).outputs['AO']
    bevel = node(t, 'Bevel', {'samples': 6}, {'Radius': min(.008, height * .012)}).outputs[0]
    same = node(t, 'VectorMath', {'operation': 'DOT_PRODUCT'}, {0: bevel, 1: co.outputs['Normal']}).outputs['Value']
    base = src('Base Color')
    for key, rgb, amount in repaint:
        if key in mat.name.lower():
            base = mix(amount, base, (*[(v / 255) ** 2.2 for v in rgb], 1))
            if amount >= 1:                                  # printed text also lives in these three maps
                for name, flat in (('Normal', None), ('Roughness', .55), ('Metallic', 0.0)):
                    for l in list(p.inputs[name].links): t.links.remove(l)
                    if flat is not None: p.inputs[name].default_value = flat
            break
    bleached = node(t, 'HueSaturation', None, {'Color': base, 'Saturation': .55, 'Value': 1.08}).outputs[0]
    c = mix(m('MULTIPLY', rng(big, .25, .7), fade), base, bleached)
    c = mix(m('MULTIPLY', rng(mid, .45, .75), grime * .45), c, (.09, .065, .045, 1))
    c = mix(m('MULTIPLY', rng(ao, .9, .4), grime), c, (.045, .032, .024, 1))
    near = m('MAXIMUM', rng(ao, .97, .7), m('MAXIMUM', rng(same, .998, .95), rng(big, .58, .66)))   # recesses, arrises, a few patches
    ru = m('MULTIPLY', m('MULTIPLY', m('MULTIPLY', rng(mid, .50, .54), rng(noise(110 * k), .47, .52)), near), rust)
    c = mix(ru, c, mix(fine, (.11, .045, .018, 1), (.035, .018, .011, 1)))
    ed = m('MULTIPLY', m('MULTIPLY', rng(same, .985, .93), rng(fine, .38, .58)), wear)
    c = mix(ed, c, (*edge, 1))
    runs = node(t, 'Mapping', None, {'Vector': pos, 'Scale': (14 * k, 14 * k, .8 * k)}).outputs[0]
    runs = node(t, 'TexNoise', None, {'Vector': runs, 'Scale': 1.6, 'Detail': 5.0}).outputs[0]
    c = mix(m('MULTIPLY', rng(runs, .53, .68), grime * .6), c, (.05, .036, .026, 1))
    spot = (6, .56, .575) if preset == 'concrete' else (22, .64, .655)
    chip = m('MULTIPLY', m('MULTIPLY', rng(noise(spot[0] * k, 12.0), spot[1], spot[2]), rng(big, .42, .56)), wear)
    c = mix(m('MULTIPLY', chip, .85), c, mix(rng(fine, .45, .6), (*edge, 1), (.06, .03, .018, 1)))
    foot = m('MULTIPLY', rng(z, height * .22, 0.0), rng(mid, .3, .6))
    sa = m('MULTIPLY', m('MAXIMUM', foot, m('MULTIPLY', rng(up, .55, .95), rng(big, .35, .65))), sand)
    c = mix(sa, c, mix(fine, (.25, .15, .075, 1), (.40, .27, .15, 1)))
    dirt = m('MAXIMUM', sa, ru)
    ro = m('MAXIMUM', src('Roughness'), m('MAXIMUM', m('MULTIPLY', dirt, .95), .88 if preset == 'concrete' else .45))
    me = m('MULTIPLY', src('Metallic'), m('SUBTRACT', 1.0, dirt))
    orm = node(t, 'CombineColor', None, {0: rng(ao, 0.0, 1.0), 1: ro, 2: me}).outputs[0]
    return c, orm, out, p.outputs[0]

def select(objs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]

def decimated(o, target):
    o.data.calc_loop_triangles(); n = len(o.data.loop_triangles)
    if n <= target: return
    mod = o.modifiers.new('dec', 'DECIMATE'); mod.ratio = target / n; mod.use_collapse_triangulate = True
    select([o]); bpy.ops.object.modifier_apply(modifier=mod.name)

def process(path, name, preset, budget, outdir):
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene
    s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'; s.cycles.samples = 8
    s.render.threads_mode = 'FIXED'; s.render.threads = 8; s.view_settings.view_transform = 'Standard'
    bpy.ops.import_scene.gltf(filepath=path); bpy.context.view_layer.update()
    ms = [o for o in s.objects if o.type == 'MESH']
    for o in ms:
        w = o.matrix_world.copy(); o.parent = None; o.data = o.data.copy(); o.data.transform(w); o.matrix_world.identity()
        if not o.data.materials: o.data.materials.append(bpy.data.materials.new('plain'))
        if not o.data.uv_layers: o.data.uv_layers.new(name='UVMap')
        o.data.uv_layers[0].name = 'UVMap'
    select(ms)
    if len(ms) > 1: bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    low = min(v.co.z for v in o.data.vertices)
    for v in o.data.vertices: v.co.z -= low
    before = o.copy(); before.data = o.data.copy(); s.collection.objects.link(before)
    for i, mat in enumerate(before.data.materials):
        if mat: before.data.materials[i] = mat.copy()
    before.hide_render = True
    decimated(o, budget)
    uv = o.data.uv_layers
    src = uv[0].name; uv.new(name='SRBake'); uv.active = uv['SRBake']; uv[src].active_render = True
    select([o]); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=.004); bpy.ops.object.mode_set(mode='OBJECT')
    size = max(o.dimensions); px = 2048 if size >= .75 else 1024
    os.makedirs(outdir, exist_ok=True)
    W = {m: weather(m, preset, max(.02, o.dimensions.z), REPAINT.get(name, ())) for m in set(o.data.materials) if m}
    maps = {}
    for what in ('BaseMap', 'ORM', 'Normal'):
        im = bpy.data.images.new(f'SR_{name}_{what}', px, px)
        if what != 'BaseMap': im.colorspace_settings.name = 'Non-Color'
        for mat, (c, orm, out, surf) in W.items():
            t = mat.node_tree
            if what == 'Normal': put(t, out.inputs['Surface'], surf)
            else:
                em = node(t, 'Emission', None, {'Color': c if what == 'BaseMap' else orm})
                put(t, out.inputs['Surface'], em.outputs[0])
            tn = node(t, 'TexImage', {'image': im})
            for n in t.nodes: n.select = False
            tn.select = True; t.nodes.active = tn
        select([o]); bpy.ops.object.bake(type='NORMAL' if what == 'Normal' else 'EMIT', margin=8)
        im.filepath_raw = f'{outdir}/SR_{name}_{what}.png'; im.file_format = 'PNG'; im.save(); maps[what] = im
    mat = bpy.data.materials.new(f'SR_{name}'); mat.use_nodes = True; t = mat.node_tree
    p = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED')
    put(t, p.inputs['Base Color'], node(t, 'TexImage', {'image': maps['BaseMap']}).outputs[0])
    sep = node(t, 'SeparateColor', None, {'Color': node(t, 'TexImage', {'image': maps['ORM']}).outputs[0]})
    put(t, p.inputs['Roughness'], sep.outputs[1]); put(t, p.inputs['Metallic'], sep.outputs[2])
    put(t, p.inputs['Normal'], node(t, 'NormalMap', None, {'Color': node(t, 'TexImage', {'image': maps['Normal']}).outputs[0]}).outputs[0])
    for n in [l.name for l in uv if l.name != 'SRBake']: uv.remove(uv[n])
    uv['SRBake'].active_render = True
    o.data.materials.clear(); o.data.materials.append(mat)
    for f in o.data.polygons: f.material_index = 0
    o.name = f'{name}_LOD0'; lods = [o]
    for i, r in ((1, .35), (2, .10)):
        d = o.copy(); d.data = o.data.copy(); s.collection.objects.link(d); d.name = f'{name}_LOD{i}'
        o.data.calc_loop_triangles(); decimated(d, max(60, int(len(o.data.loop_triangles) * r))); lods.append(d)
    for i, d in enumerate(lods):
        d.data.name = f'{name}_LOD{i}'
        while d.data.color_attributes: d.data.color_attributes.remove(d.data.color_attributes[0])   # glTFast multiplies them in
    select(lods); bpy.ops.export_scene.gltf(filepath=f'{outdir}/{name}.glb', use_selection=True, export_image_format='JPEG', export_jpeg_quality=92)
    for d in lods[1:]: d.hide_render = True
    before.hide_render = False
    gap = max(o.dimensions.x, o.dimensions.y) * .68; before.location.x = -gap; o.location.x = gap
    w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True
    bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (.62, .68, .8, 1); bg.inputs[1].default_value = .5
    sd = bpy.data.lights.new('s', 'SUN'); sd.energy = 3.5; sd.color = (1, .92, .78)
    so = bpy.data.objects.new('s', sd); s.collection.objects.link(so); so.rotation_euler = (.75, 0, -.6)
    cd = bpy.data.cameras.new('c'); cd.lens = 55; cam = bpy.data.objects.new('c', cd); s.collection.objects.link(cam); s.camera = cam
    at = Vector((0, 0, o.dimensions.z / 2)); reach = max(gap * 2 + size, o.dimensions.z * 1.6)
    cam.location = at + Vector((.12, -1, .32)).normalized() * reach * 1.65
    cam.rotation_euler = (at - cam.location).to_track_quat('-Z', 'Y').to_euler(); cd.clip_start = .01
    s.render.resolution_x, s.render.resolution_y = 1100, 600; s.cycles.samples = 20; s.cycles.use_denoising = True
    s.render.filepath = f'{outdir}/{name}_before_after.png'; bpy.ops.render.render(write_still=True)
    tris = []
    for d in lods: d.data.calc_loop_triangles(); tris.append(len(d.data.loop_triangles))
    print('WEATHERED', name, preset, 'tris', tris, 'px', px)

if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    if a[:1] == ['--test']:
        process(a[1], a[4], a[2], int(a[3]), f'{H}/test')
    else:
        missing = []
        for k in (a or PICKS):
            f = f'{H}/../simready_assets_20261122/assets/{k}/{k}_LOD0.glb'
            if not os.path.exists(f): missing.append(k); continue
            process(f, k, PICKS[k][1], PICKS[k][0], f'{H}/build/{k}')
        if missing: raise SystemExit('no model file for: ' + ', '.join(missing))
