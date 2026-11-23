"""Quick look at a fitted OBJ on the body in the neutral pose (workbench, textured): views back, three-quarter back-left,
left, front, with the carrier, the vest or nothing. Usage: blender.sh look.py -- <item> [armour=carrier|vest|none] [tag=]
[views=back,q_bl,left,front] [obj=<item>_fit]"""
import sys; sys.path.insert(0, '/home/teknetik/code/ao2-packs/art/back_loadout_20261122/blender')
import blib as B
import bpy, math
from mathutils import Vector
H = B.H
A = sys.argv[sys.argv.index('--') + 1:]; ITEM = A[0]; OPT = dict(a.split('=', 1) for a in A[1:] if '=' in a)
ARM = OPT.get('armour', 'carrier'); VIEWS = OPT.get('views', 'back,q_bl,left,front').split(',')


def rodin_material(item):
    objs = H.import_glb(B.RODIN / item / 'model.glb'); mat = next(o for o in objs if o.type == 'MESH').data.materials[0]
    mat.use_fake_user = True
    for o in objs: bpy.data.objects.remove(o, do_unlink=True)
    return mat


arm, body = H.load_hero(); H.set_pose(arm, body, 'neutral')
if ARM != 'none': B.load_armour(arm, B.CARRIER if ARM == 'carrier' else B.VEST)
objs = []
for it in ITEM.split('+'):
    o = H.import_obj(B.WORK / f"{OPT.get('obj', it + '_fit')}.obj", it)
    o.data.materials.clear(); o.data.materials.append(rodin_material(it)); objs.append(o)
sc = bpy.context.scene; sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.light = 'STUDIO'
sc.display.shading.color_type = 'TEXTURE'; sc.render.resolution_x, sc.render.resolution_y = 420, 560
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
lo, hi = H.eval_bounds(objs); c = (lo + hi) / 2; size = max(hi.z - lo.z, 0.5) * 1.35
paths = []
for v in VIEWS:
    p = B.REND / 'look' / f"{ITEM}_{ARM}{OPT.get('tag', '')}_{v}.png"; p.parent.mkdir(exist_ok=True)
    paths.append(H.shot(cam, p, c, size, v, lens=60))
H.sheet(paths, B.REND / 'look' / f"{ITEM}_{ARM}{OPT.get('tag', '')}.jpg")
