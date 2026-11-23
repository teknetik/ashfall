# phase3/art/render.py: review pictures of a family from its export/<family>.blend (procedural materials) or, with
# --glb, from the exported GLB (the baked runtime materials, as Unity gets them).
#   SH/blender.sh art/armour_crafting_20261122/phase3/art/render.py -- --family vest [--glb] [--samples 48]
# Writes <family>/review/<tag>grid.png (every loose part and fixture laid out on a grid, children in place on their
# parents: the stock with its plate inside it, the vest with its cracked plate and rivets) and <tag>close_<node>.png
# (about 0.3 m, the bench camera's 40 degrees down) for the hero parts. contact.sh joins them into a contact sheet.
import sys, os, math, json
import bpy
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
fam = argv[argv.index('--family') + 1]
glb = '--glb' in argv
samples = int(argv[argv.index('--samples') + 1]) if '--samples' in argv else 48
HERE = os.path.dirname(os.path.abspath(__file__))
out = os.path.join(HERE, fam, 'review'); os.makedirs(out, exist_ok=True)
tag = 'glb_' if glb else 'src_'
if glb:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=os.path.join(HERE, fam, 'export', fam + '.glb'))
else:
    bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, fam, 'export', fam + '.blend'))
sc = bpy.context.scene
parts = [o for o in sc.objects if o.type == 'MESH' and o.name.startswith(fam + '_')]
names = {o.name for o in parts}


def top(o):
    p = o.parent
    while p is not None and p.name not in names:
        p = p.parent
    return p is None


def bounds(objs):
    pts = []
    for o in objs:
        pts += [o.matrix_world @ Vector(c) for c in o.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return lo, hi


def subtree(o):
    return [o] + [c for c in o.children_recursive if c.type == 'MESH']


roots = sorted([o for o in parts if top(o)], key=lambda o: o.name)
# one of each kind of repeated part is enough on the grid (16 rivets, 4 + 4)
seen, show = set(), []
for o in roots:
    key = o.name.rstrip('0123456789').rstrip('_')
    if key.endswith('rivet') and key in seen:
        o.hide_render = True
        for c in o.children_recursive:
            c.hide_render = True
        continue
    seen.add(key); show.append(o)
# lay them out: rows by size, every part moved so its bounds' min corner is at its cell
cells, x, y, row_h, maxw = [], 0.0, 0.0, 0.0, 1.05
for o in sorted(show, key=lambda o: -(bounds(subtree(o))[1] - bounds(subtree(o))[0]).x):
    lo, hi = bounds(subtree(o)); w = hi.x - lo.x + 0.04; d = hi.y - lo.y + 0.04
    if x + w > maxw:
        x = 0.0; y -= row_h; row_h = 0.0
    shift = Vector((x - lo.x, y - hi.y, -lo.z))
    o.matrix_world = Matrix.Translation(shift) @ o.matrix_world
    x += w; row_h = max(row_h, d)
bpy.context.view_layer.update()
lo, hi = bounds([c for o in show for c in subtree(o)])
centre = (lo + hi) / 2

# studio: grey floor, a warm key, a cool fill, an even sky
for o in [o for o in sc.objects if o.type in ('LIGHT', 'CAMERA')]:
    bpy.data.objects.remove(o, do_unlink=True)
bpy.ops.mesh.primitive_plane_add(size=20, location=(centre.x, centre.y, -0.0005))
fl = bpy.context.active_object
fm = bpy.data.materials.new('floor'); fm.use_nodes = True
fm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.09, 0.09, 0.085, 1)
fm.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.8
fl.data.materials.append(fm)
w = sc.world or bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.5, 0.52, 0.55, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.6


def light(name, kind, loc, rot, energy, colour, size=1.0):
    d = bpy.data.lights.new(name, kind); d.energy = energy; d.color = colour
    if kind == 'AREA':
        d.size = size
    if kind == 'SUN':
        d.angle = math.radians(8)
    o = bpy.data.objects.new(name, d); sc.collection.objects.link(o)
    o.location = loc; o.rotation_euler = [math.radians(a) for a in rot]
    return o


light('key', 'SUN', (0, 0, 3), (40, 10, 30), 3.2, (1.0, 0.92, 0.82))
light('fill', 'SUN', (0, 0, 3), (55, -10, 210), 0.9, (0.75, 0.85, 1.0))
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = samples; sc.cycles.use_denoising = True
sc.view_settings.view_transform = 'AgX'
sc.render.image_settings.file_format = 'PNG'


def shoot(path, target, dist, elev=40, az=-90, lens=35, res=(1600, 1000), ortho=None):
    cam_d = bpy.data.cameras.new('cam'); cam_d.lens = lens; cam_d.clip_start = 0.005
    if ortho:
        cam_d.type = 'ORTHO'; cam_d.ortho_scale = ortho
    cam = bpy.data.objects.new('cam', cam_d); sc.collection.objects.link(cam); sc.camera = cam
    e, a = math.radians(elev), math.radians(az)
    cam.location = Vector(target) + Vector((math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e))) * dist
    d = Vector(target) - cam.location
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam, do_unlink=True)
    print('wrote', path, flush=True)


span = max(hi.x - lo.x, hi.y - lo.y)
shoot(os.path.join(out, tag + 'grid.png'), centre, 3.0, elev=58, az=-90, ortho=span * 1.08, res=(1800, int(1800 * min(1.0, (hi.y - lo.y + .1) / (hi.x - lo.x + .1)) + 200)))
heroes = json.load(open(os.path.join(HERE, fam, 'heroes.json')))
for node in heroes:
    o = sc.objects.get(node)
    if not o:
        print('no hero', node); continue
    l2, h2 = bounds(subtree(o)); c2 = (l2 + h2) / 2; size = (h2 - l2).length
    shoot(os.path.join(out, tag + 'close_%s.png' % node), c2, max(0.12, size * 1.25), elev=40, az=-75, lens=35, res=(1200, 900))
