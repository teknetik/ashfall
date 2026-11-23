"""Look at the Rodin sources: bounds in Blender space, texture sizes, metallic statistics, and a textured workbench
render from four sides (-Y = glTF +Z, +X, +Y, -X) so the body side of each pack can be identified.
Usage: blender.sh inspect_src.py -- [items]"""
import sys; sys.path.insert(0, '/home/teknetik/code/ao2-packs/art/back_loadout_20261122/blender')
import blib as B
import bpy, json, math
import numpy as np
from mathutils import Vector
H = B.H
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
items = args or (B.PACKS + [B.BELT] + B.MODULES)
rec = {}
out = B.WORK / 'inspect'; out.mkdir(exist_ok=True)
for it in items:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    o = B.import_src(it)
    lo, hi = H.bounds(o)
    mat = o.data.materials[0]; imgs = {}
    for n in mat.node_tree.nodes:
        if n.type == 'TEX_IMAGE' and n.image:
            im = n.image; w, h = im.size; a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(h, w, 4)
            imgs[im.name] = dict(size=[w, h], mean=[round(float(x), 3) for x in a[..., :3].reshape(-1, 3).mean(0)],
                                 p90=[round(float(np.percentile(a[..., c], 90)), 3) for c in range(3)])
    rec[it] = dict(lo=[round(x, 3) for x in lo], hi=[round(x, 3) for x in hi], tris=H.tris(o), verts=len(o.data.vertices), images=imgs)
    B.log('SRC', it, json.dumps(rec[it]))
    sc = bpy.context.scene; sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.light = 'STUDIO'
    sc.display.shading.color_type = 'TEXTURE'; sc.render.resolution_x = sc.render.resolution_y = 360
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.type = 'ORTHO'; size = max(hi - lo) * 1.1; cam.data.ortho_scale = size
    paths = []
    for k, d in enumerate([(0, -1, 0), (1, 0, 0), (0, 1, 0), (-1, 0, 0)]):
        d = Vector(d); cam.location = d * 3
        cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
        p = out / f'{it}_{k}.png'; sc.render.filepath = str(p); bpy.ops.render.render(write_still=True); paths.append(p)
    H.sheet(paths, out / f'{it}.jpg')
(B.WORK / 'inspect.json').write_text(json.dumps(rec, indent=1))
